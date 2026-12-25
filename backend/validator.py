"""Conferências locais de NF-e/NFC-e. Não substitui a autorização da SEFAZ."""

import re
from decimal import Decimal, InvalidOperation

from lxml import etree

from schema_check import check_schema
from sefaz_knowledge_base import consultar_rejeicao
from signature import check_signature

NS = "http://www.portalfiscal.inf.br/nfe"
CENT = Decimal("0.01")


def _parser():
    return etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)


def parse_xml(text: str):
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("DTD e entidades não são permitidas em XML fiscal.")
    data = text.lstrip("\ufeff").encode("utf-8")
    return etree.fromstring(data, parser=_parser())


def _find(node, path):
    if node is None:
        return None
    return node.find("/".join(f"{{{NS}}}{p}" for p in path.split("/")))


def _text(node, path):
    found = _find(node, path)
    return (found.text or "").strip() if found is not None else ""


def _num(node, path):
    try:
        return Decimal(_text(node, path) or "0")
    except InvalidOperation:
        return Decimal("NaN")


def _char_value(c):
    return ord(c) - 48  # vale para dígitos e para o CNPJ alfanumérico


def _mod11(base, weights):
    rest = sum(_char_value(c) * w for c, w in zip(base, weights)) % 11
    return 0 if rest < 2 else 11 - rest


def valid_cnpj(value):
    if not re.fullmatch(r"[0-9A-Z]{12}[0-9]{2}", value) or len(set(value)) == 1:
        return False
    first = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    return (_mod11(value[:12], first) == int(value[12])
            and _mod11(value[:13], [6] + first) == int(value[13]))


def valid_cpf(value):
    if not re.fullmatch(r"\d{11}", value) or len(set(value)) == 1:
        return False
    return (_mod11(value[:9], range(10, 1, -1)) == int(value[9])
            and _mod11(value[:10], range(11, 1, -1)) == int(value[10]))


def key_check_digit(first43):
    weights = [(i % 8) + 2 for i in range(43)]
    return _mod11(first43[::-1], weights)


def validate(text: str, uf: str = "", explain_return: bool = True) -> dict:
    problems = []

    def add(code, cause, level="erro"):
        problems.append({**consultar_rejeicao(code), "causa": cause, "nivel": level,
                         "auto_fix_possivel": False})

    try:
        root = parse_xml(text)
    except (etree.XMLSyntaxError, ValueError) as exc:
        return {"status": "Rejeitado", "resumo": {}, "erros": [{
            "codigo": "XML", "titulo": "XML malformado", "categoria": "Estrutura",
            "causa": str(exc), "nivel": "erro", "auto_fix_possivel": True,
            "correcao_erp": "Tente o Auto-Fix (BOM, caracteres de controle e '&' solto). "
                            "Se persistir, exporte o XML novamente no ERP."}]}

    inf = root if root.tag == f"{{{NS}}}infNFe" else root.find(f".//{{{NS}}}infNFe")
    if inf is None:
        add("215", "Não há o grupo infNFe no namespace da NF-e. Envie o XML de uma NF-e ou NFC-e "
                   "(eventos, CT-e e NFS-e não são analisados).")
        return {"status": "Rejeitado", "erros": problems, "resumo": {}}

    parent = inf.getparent()
    nfe = parent if parent is not None and parent.tag == f"{{{NS}}}NFe" else None
    signed_state = "ausente"
    if nfe is None:
        add("215", "O grupo infNFe precisa estar dentro da tag NFe.")
    else:
        for where, message in check_schema(nfe):
            add("215", f"{where}: {message}" if where else message)
        emitter = _text(_find(inf, "emit"), "CNPJ")
        signed_state, signature_problems = check_signature(
            nfe, inf, emitter, _text(_find(inf, "ide"), "dhEmi"))
        for code, cause in signature_problems:
            add(code, cause)

    ide, emit, dest = _find(inf, "ide"), _find(inf, "emit"), _find(inf, "dest")
    total = _find(inf, "total/ICMSTot")
    items = inf.findall(f"{{{NS}}}det")
    for node, name in ((ide, "ide"), (emit, "emit"), (total, "total/ICMSTot")):
        if node is None:
            add("215", f"Grupo obrigatório ausente: {name}.")
    if not items:
        add("215", "A nota não tem nenhum item (det).")
    if ide is None or emit is None or total is None:
        return {"status": "Rejeitado", "erros": problems, "resumo": {}}

    model = _text(ide, "mod")
    if model not in ("55", "65"):
        add("215", f"Modelo '{model}' inválido. Use 55 (NF-e) ou 65 (NFC-e).")

    cnpj, cpf = _text(emit, "CNPJ"), _text(emit, "CPF")
    if cnpj and not valid_cnpj(cnpj):
        add("207", f"O CNPJ {cnpj} não passa no dígito verificador.")
    if not cnpj and not valid_cpf(cpf):
        add("207", "Emitente sem CNPJ ou CPF válido.")
    if not _text(emit, "IE"):
        add("209", "A tag emit/IE está vazia.")
    if _text(dest, "CNPJ") and not valid_cnpj(_text(dest, "CNPJ")):
        add("208", f"O CNPJ {_text(dest, 'CNPJ')} não passa no dígito verificador.")
    if _text(dest, "CPF") and not valid_cpf(_text(dest, "CPF")):
        add("237", f"O CPF {_text(dest, 'CPF')} não passa no dígito verificador.")

    key = (inf.get("Id") or "").removeprefix("NFe")
    if not re.fullmatch(r"\d{6}[0-9A-Z]{12}\d{26}", key):
        add("215", "O atributo Id de infNFe deve ser 'NFe' + chave de 44 posições.")
    else:
        if key_check_digit(key[:43]) != int(key[43]):
            add("253", f"O dígito final deveria ser {key_check_digit(key[:43])}, mas é {key[43]}.")
        date = _text(ide, "dhEmi")
        document = cnpj or cpf.zfill(14)
        parts = [
            ("cUF", key[0:2], _text(ide, "cUF")),
            ("ano/mês", key[2:6], date[2:4] + date[5:7]),
            ("CNPJ", key[6:20], document),
            ("modelo", key[20:22], model),
            ("série", key[22:25], _text(ide, "serie").zfill(3)),
            ("número", key[25:34], _text(ide, "nNF").zfill(9)),
            ("tpEmis", key[34], _text(ide, "tpEmis")),
            ("cNF", key[35:43], _text(ide, "cNF").zfill(8)),
            ("cDV", key[43], _text(ide, "cDV")),
        ]
        wrong = [f"{n} (chave {k}, nota {v})" for n, k, v in parts if k != v]
        if wrong:
            add("502", "Divergência em: " + "; ".join(wrong) + ".")

    crt = _text(emit, "CRT")
    direction, destination = _text(ide, "tpNF"), _text(ide, "idDest")
    sums = dict.fromkeys(("vProd", "vBC", "vICMS"), Decimal("0"))

    for det in items:
        n = det.get("nItem", "?")
        prod = _find(det, "prod")
        if prod is None:
            add("215", f"Item {n} sem o grupo prod.")
            continue
        value = _num(prod, "vProd")
        if value.is_nan():
            add("215", f"Item {n}: vProd não é um número.")
            continue
        if _text(prod, "indTot") != "0":
            sums["vProd"] += value
        for qty, unit, code in (("qCom", "vUnCom", "629"), ("qTrib", "vUnTrib", "630")):
            product = _num(prod, qty) * _num(prod, unit)
            if not product.is_nan() and abs(product - value) > CENT:
                add(code, f"Item {n}: {_text(prod, qty)} x {_text(prod, unit)} = "
                          f"{product.quantize(CENT)}, mas vProd é {value}.")
        ncm = _text(prod, "NCM")
        if not re.fullmatch(r"\d{8}|00", ncm):
            add("NCM", f"Item {n}: NCM '{ncm}'.")
        cfop = _text(prod, "CFOP")
        expected = {("0", "1"): "1", ("0", "2"): "2", ("0", "3"): "3",
                    ("1", "1"): "5", ("1", "2"): "6", ("1", "3"): "7"}.get((direction, destination))
        if expected and not cfop.startswith(expected):
            add("CFOP", f"Item {n}: CFOP {cfop}, mas a operação pede um CFOP iniciado em {expected}.",
                "alerta")

        icms = _find(det, "imposto/ICMS")
        if icms is not None and len(icms):
            group = icms[0]
            sums["vBC"] += _num(group, "vBC")
            sums["vICMS"] += _num(group, "vICMS")
            if crt in ("1", "4") and _text(group, "CST"):
                if etree.QName(group).localname not in ("ICMS02", "ICMS15", "ICMS53", "ICMS61"):
                    add("590", f"Item {n}: CST {_text(group, 'CST')} com CRT {crt}.")
            if crt in ("2", "3") and _text(group, "CSOSN"):
                add("591", f"Item {n}: CSOSN {_text(group, 'CSOSN')} com CRT {crt}.")

    for tag, code in (("vProd", "564"), ("vBC", "531"), ("vICMS", "532")):
        declared = _num(total, tag)
        if not declared.is_nan() and not sums[tag].is_nan() and abs(declared - sums[tag]) > CENT:
            add(code, f"Total informado: {declared}. Soma dos itens: {sums[tag]}.")

    v = {t: _num(total, t) for t in ("vProd", "vDesc", "vICMSDeson", "vST", "vFCPST", "vFrete",
                                     "vSeg", "vOutro", "vII", "vIPI", "vIPIDevol", "vNF")}
    services = _num(inf, "total/ISSQNtot/vServ")
    expected_total = (v["vProd"] - v["vDesc"] + v["vST"] + v["vFCPST"] + v["vFrete"] + v["vSeg"]
                      + v["vOutro"] + v["vII"] + v["vIPI"] + v["vIPIDevol"] + services)
    if not expected_total.is_nan() and not v["vNF"].is_nan():
        options = (expected_total, expected_total - v["vICMSDeson"])
        if all(abs(v["vNF"] - o) > CENT for o in options):
            add("610", f"vNF é {v['vNF']}, mas a soma dos valores dá {expected_total.quantize(CENT)}.")

    selected = {"SP": "35", "MG": "31", "RJ": "33", "RS": "43", "PR": "41", "SC": "42",
                "BA": "29", "GO": "52"}.get(uf)
    resumo = {"modelo": model, "numero": _text(ide, "nNF"), "serie": _text(ide, "serie"),
              "emitente": _text(emit, "xNome"), "valor": _text(total, "vNF"), "itens": len(items),
              "uf_divergente": bool(selected and selected != _text(ide, "cUF")),
              "assinatura": signed_state}
    rejected = any(p["nivel"] == "erro" for p in problems)
    result = {"status": "Rejeitado" if rejected else "Aprovado", "erros": problems, "resumo": resumo}
    status_code = root.findtext(f".//{{{NS}}}protNFe/{{{NS}}}infProt/{{{NS}}}cStat")
    if explain_return and status_code and status_code not in ("100", "150"):
        from rejection import explain  # importação tardia: rejection usa este módulo
        result["retorno_sefaz"] = explain(text, text)
        result["status"] = "Rejeitado"
    return result


def autofix(text: str) -> dict:
    """Só corrige codificação/sintaxe. Nunca altera valores ou tributos."""
    changes = []

    def apply(new, message):
        nonlocal text
        if new != text:
            text = new
            changes.append(message)

    apply(text.lstrip("\ufeff \t\r\n"), "Removidos BOM e espaços antes do início do XML.")
    apply(re.sub(r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]", "", text),
          "Removidos caracteres de controle ilegais.")
    apply(re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", text),
          "Escapado '&' solto como '&amp;'.")
    if "Signature" not in text:
        apply(re.sub(r">\s+<", "><", text).rstrip(),
              "Removidos espaços e quebras de linha entre as tags.")
    return {"xml_corrigido": text, "alteracoes": changes}
