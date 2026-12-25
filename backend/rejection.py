"""Explica uma rejeição já devolvida pela SEFAZ e aponta os campos da nota a conferir."""

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from sefaz_knowledge_base import SEFAZ_KNOWLEDGE_BASE
from validator import NS, parse_xml, validate

MAX_ITEMS = 20
AUTHORIZED = {"100", "150"}

# (palavras da mensagem, assunto, campos da nota, campos do item, onde arrumar no ERP)
# Caminhos relativos a infNFe; os do item são relativos a det. "*" é o grupo de imposto presente.
TOPICS = [
    (r"\bncm\b", "NCM do produto", [], ["prod/NCM", "prod/EXTIPI"],
     "Cadastro do produto, classificação fiscal (NCM). Confira na tabela NCM vigente."),
    (r"\bcest\b", "CEST", [], ["prod/CEST", "prod/NCM", "imposto/ICMS/*/CST", "imposto/ICMS/*/CSOSN"],
     "Cadastro do produto: preencha o CEST quando houver substituição tributária."),
    (r"\bgtin\b|\bean\b", "Código de barras (GTIN)", [], ["prod/cEAN", "prod/cEANTrib", "prod/NCM"],
     "Cadastro do produto: informe o GTIN válido ou 'SEM GTIN'."),
    (r"\bcfop\b", "CFOP", ["ide/tpNF", "ide/idDest", "ide/finNFe", "emit/enderEmit/UF", "dest/enderDest/UF"],
     ["prod/CFOP"], "Natureza da operação / regra fiscal. 5xxx dentro do estado, 6xxx fora, 7xxx exterior."),
    (r"\bcsosn\b|\bcst\b|simples nacional", "Tributação do ICMS", ["emit/CRT"],
     ["imposto/ICMS/*/orig", "imposto/ICMS/*/CST", "imposto/ICMS/*/CSOSN", "prod/CFOP"],
     "Regra de tributação do produto. CRT 1 ou 4 usa CSOSN; CRT 2 ou 3 usa CST."),
    (r"\bdifal\b|uf de destino|partilha|fundo de combate|\bfcp\b", "DIFAL / FCP da UF de destino",
     ["ide/idDest", "ide/indFinal", "dest/indIEDest", "dest/enderDest/UF"],
     ["imposto/ICMSUFDest/vBCUFDest", "imposto/ICMSUFDest/pICMSUFDest", "imposto/ICMSUFDest/pICMSInter",
      "imposto/ICMSUFDest/vICMSUFDest", "prod/CFOP"],
     "Alíquotas interestaduais e da UF de destino na regra fiscal."),
    (r"ibs|cbs|\bis\b|cclasstrib", "IBS / CBS (reforma tributária)", ["emit/CRT", "ide/finNFe"],
     ["imposto/IBSCBS/CST", "imposto/IBSCBS/cClassTrib", "imposto/IBSCBS/gIBSCBS/vBC",
      "imposto/IBSCBS/gIBSCBS/vIBS"], "Cadastro tributário de IBS/CBS (CST e cClassTrib) no ERP."),
    (r"ie do destinatario|destinatario.*\bie\b|\bie\b.*destinatario|contribuinte", "IE do destinatário",
     ["dest/CNPJ", "dest/CPF", "dest/indIEDest", "dest/IE", "dest/enderDest/UF", "ide/indFinal"], [],
     "Cadastro do cliente. Consulte o Sintegra/CCC e ajuste IE e indicador de contribuinte."),
    (r"destinatario", "Dados do destinatário",
     ["dest/CNPJ", "dest/CPF", "dest/xNome", "dest/IE", "dest/indIEDest", "dest/enderDest/cMun",
      "dest/enderDest/UF", "dest/enderDest/CEP"], [], "Cadastro do cliente."),
    (r"emitente|emissor", "Dados do emitente",
     ["emit/CNPJ", "emit/xNome", "emit/IE", "emit/IM", "emit/CRT", "emit/enderEmit/cMun",
      "emit/enderEmit/UF"], [], "Cadastro da empresa emitente. Confira também a situação na SEFAZ."),
    (r"municipio", "Código do município",
     ["ide/cMunFG", "emit/enderEmit/cMun", "emit/enderEmit/UF", "dest/enderDest/cMun",
      "dest/enderDest/UF"], [], "Cadastro de endereço: use o código IBGE do município."),
    (r"duplicidade", "Número já usado", ["ide/mod", "ide/serie", "ide/nNF", "ide/cNF", "ide/dhEmi"], [],
     "Consulte a chave na SEFAZ. Se a nota já foi autorizada, importe o protocolo no ERP; "
     "não gere outra. Se o conteúdo mudou, use o próximo número e ajuste a numeração da série."),
    (r"chave", "Chave de acesso",
     ["ide/cUF", "ide/dhEmi", "emit/CNPJ", "ide/mod", "ide/serie", "ide/nNF", "ide/tpEmis", "ide/cNF",
      "ide/cDV"], [], "Gere a nota novamente; confira série e numeração."),
    (r"data|emissao|prazo|horario", "Data e hora", ["ide/dhEmi", "ide/dhSaiEnt", "ide/tpEmis"], [],
     "Confira relógio, fuso horário e data do servidor do ERP."),
    (r"certificado|assinatura", "Certificado e assinatura", ["emit/CNPJ"], [],
     "Confira validade e CNPJ do certificado instalado no ERP. Não edite o XML depois de assinado."),
    (r"pagamento|\btpag\b|troco|duplicata|fatura|parcela|boleto", "Pagamento e cobrança",
     ["pag/detPag/tPag", "pag/detPag/vPag", "pag/vTroco", "cobr/fat/vLiq", "cobr/dup/vDup",
      "total/ICMSTot/vNF", "ide/finNFe"], [], "Condição e forma de pagamento do pedido."),
    (r"transport|frete|veiculo|placa|volume", "Transporte",
     ["transp/modFrete", "transp/transporta/CNPJ", "transp/transporta/IE", "transp/veicTransp/placa",
      "total/ICMSTot/vFrete"], [], "Dados de transporte do pedido."),
    (r"referenciad|devolucao|refnfe", "Nota referenciada", ["ide/finNFe", "ide/NFref/refNFe", "ide/natOp"],
     ["prod/CFOP"], "Informe a chave da nota original na devolução ou complemento."),
    (r"total|somatorio|difere", "Totais",
     ["total/ICMSTot/vProd", "total/ICMSTot/vDesc", "total/ICMSTot/vFrete", "total/ICMSTot/vOutro",
      "total/ICMSTot/vST", "total/ICMSTot/vIPI", "total/ICMSTot/vBC", "total/ICMSTot/vICMS",
      "total/ICMSTot/vNF"], ["prod/vProd", "imposto/ICMS/*/vBC", "imposto/ICMS/*/vICMS"],
     "Recalcule a nota no faturamento e confira arredondamentos e rateios."),
    (r"aliquota|base de calculo|valor do icms", "Cálculo do ICMS", ["emit/CRT", "ide/idDest"],
     ["imposto/ICMS/*/CST", "imposto/ICMS/*/vBC", "imposto/ICMS/*/pICMS", "imposto/ICMS/*/vICMS",
      "imposto/ICMS/*/pRedBC"], "Regra de tributação e alíquota do produto."),
    (r"substituicao|\bst\b", "ICMS-ST", ["dest/enderDest/UF"],
     ["imposto/ICMS/*/CST", "imposto/ICMS/*/CSOSN", "imposto/ICMS/*/vBCST", "imposto/ICMS/*/pICMSST",
      "imposto/ICMS/*/vICMSST", "prod/CEST"], "Regra de substituição tributária do produto."),
    (r"\bipi\b", "IPI", [], ["imposto/IPI/cEnq", "imposto/IPI/IPITrib/CST", "imposto/IPI/IPITrib/vIPI",
                            "prod/NCM"], "Regra de IPI do produto."),
    (r"\bpis\b|cofins", "PIS / COFINS", [], ["imposto/PIS/*/CST", "imposto/PIS/*/vPIS",
                                            "imposto/COFINS/*/CST", "imposto/COFINS/*/vCOFINS"],
     "Regra de PIS/COFINS do produto."),
]


@lru_cache(maxsize=1)
def _codes():
    return json.loads(Path(__file__).with_name("cstat.json").read_text(encoding="utf-8"))


def _plain(text):
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def _values(node, path):
    nodes = [node]
    for part in path.split("/"):
        nodes = [child for n in nodes for child in n
                 if isinstance(child.tag, str) and (part == "*" or child.tag == f"{{{NS}}}{part}")]
    return [(n.text or "").strip() for n in nodes]


def parse_answer(text):
    """Lê o XML de retorno ou a mensagem colada: devolve (código, motivo, item)."""
    code = motive = ""
    if "<cStat" in text:
        found = re.findall(r"<(?:\w+:)?cStat>(\d{3,4})<", text)
        reasons = re.findall(r"<(?:\w+:)?xMotivo>([^<]*)<", text)
        if found:
            code = found[-1]
            motive = reasons[-1] if reasons else ""
    if not code:
        match = (re.search(r"(?:rejei[cç][aã]o|cstat|c[oó]digo|status)\D{0,12}?\b(\d{3,4})\b", text, re.I)
                 or re.match(r"\s*(\d{3,4})\b", text))
        code = match.group(1) if match else ""
        motive = text.strip()
    item = re.search(r"(?:nItem|item)\W{0,4}(\d{1,3})", motive, re.I) or re.search(r"det\[(\d+)\]", motive)
    return code, motive[:600], item.group(1) if item else ""


def explain(answer: str, xml: str = "") -> dict:
    code, motive, item = parse_answer(answer)
    official = _codes().get(code, "")
    subject = _plain(f"{official} {motive}")
    subject = re.sub(r"^\s*rejeicao:?\s*", "", subject)

    inf = None
    findings = []
    if xml.strip():
        try:
            root = parse_xml(xml)
            inf = root if root.tag == f"{{{NS}}}infNFe" else root.find(f".//{{{NS}}}infNFe")
            findings = validate(xml, explain_return=False)["erros"]
        except Exception:  # XML da nota inválido: a explicação continua sem os campos
            inf = None

    matched = [t for t in TOPICS if re.search(t[0], subject)]
    if any(t[1] == "IE do destinatário" for t in matched):
        matched = [t for t in matched if t[1] != "Dados do destinatário"]
    topics = []
    for _, label, header, item_paths, where in matched[:3]:
        fields = []
        if inf is not None:
            for path in header:
                fields += [{"local": "nota", "campo": path, "valor": v} for v in _values(inf, path)] or [
                    {"local": "nota", "campo": path, "valor": None}]
            dets = inf.findall(f"{{{NS}}}det")
            if item:
                dets = [d for d in dets if d.get("nItem") == item]
            for det in dets[:MAX_ITEMS]:
                name = (_values(det, "prod/xProd") or [""])[0]
                product = (_values(det, "prod/cProd") or [""])[0]
                place = f"item {det.get('nItem')} · {product} {name}".strip()
                for path in item_paths:
                    values = _values(det, path)
                    if values:
                        fields += [{"local": place, "campo": path, "valor": v} for v in values]
                    elif path.startswith("prod/"):
                        fields.append({"local": place, "campo": path, "valor": None})
        topics.append({"assunto": label, "onde_corrigir": where, "campos": fields[:80],
                       "campos_a_conferir": header + item_paths})

    known = SEFAZ_KNOWLEDGE_BASE.get(code)
    related = [f for f in findings if f["codigo"] == code] or [f for f in findings if f["nivel"] == "erro"]
    return {
        "codigo": code,
        "mensagem_oficial": official,
        "motivo_recebido": motive,
        "item": item,
        "correcao": known[2] if known else "",
        "assuntos": topics,
        "encontrado_na_nota": related[:15],
        "exato": bool(code and any(f["codigo"] == code for f in findings)),
    }
