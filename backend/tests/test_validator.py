import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validator import autofix, key_check_digit, valid_cnpj, valid_cpf, validate  # noqa: E402

CNPJ = "11222333000181"
BASE = "35" + "2612" + CNPJ + "55" + "001" + "000000123" + "1" + "12345678"
KEY = BASE + str(key_check_digit(BASE))


def nota(v_item="20.00", v_nf="20.00", crt="3", icms="<CST>00</CST><vBC>20.00</vBC><vICMS>3.60</vICMS>"):
    return f"""<NFe xmlns="http://www.portalfiscal.inf.br/nfe"><infNFe Id="NFe{KEY}" versao="4.00">
<ide><cUF>35</cUF><cNF>12345678</cNF><mod>55</mod><serie>1</serie><nNF>123</nNF>
<dhEmi>2026-12-25T10:00:00-03:00</dhEmi><tpNF>1</tpNF><idDest>1</idDest><tpEmis>1</tpEmis><cDV>{KEY[-1]}</cDV></ide>
<emit><CNPJ>{CNPJ}</CNPJ><xNome>Empresa Exemplo</xNome><IE>123456789</IE><CRT>{crt}</CRT></emit>
<det nItem="1"><prod><NCM>84713012</NCM><CFOP>5102</CFOP><qCom>2</qCom><vUnCom>10.00</vUnCom>
<vProd>{v_item}</vProd><qTrib>2</qTrib><vUnTrib>10.00</vUnTrib><indTot>1</indTot></prod>
<imposto><ICMS><ICMS00>{icms}</ICMS00></ICMS></imposto></det>
<total><ICMSTot><vBC>20.00</vBC><vICMS>3.60</vICMS><vProd>20.00</vProd><vNF>{v_nf}</vNF></ICMSTot></total>
</infNFe></NFe>"""


def codes(xml):
    return {e["codigo"] for e in validate(xml)["erros"]}


def test_nota_correta_aprovada():
    result = validate(nota(), "SP")
    assert result["status"] == "Aprovado" and result["erros"] == []


def test_totais_e_item():
    assert {"629", "630", "564"} <= codes(nota(v_item="25.00"))
    assert "610" in codes(nota(v_nf="30.00"))


def test_cst_csosn():
    assert "590" in codes(nota(crt="1"))
    assert "591" in codes(nota(icms="<CSOSN>102</CSOSN>"))


def test_chave():
    assert "502" in codes(nota().replace("<nNF>123</nNF>", "<nNF>124</nNF>"))
    assert "253" in codes(nota().replace(KEY, BASE + str((int(KEY[-1]) + 1) % 10)))


def test_documentos():
    assert valid_cnpj(CNPJ) and valid_cnpj("12ABC34501DE35")
    assert valid_cpf("52998224725") and not valid_cpf("11111111111")


def test_xml_invalido_e_dtd():
    assert codes("<NFe>") == {"XML"}
    assert codes('<!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>') == {"XML"}
    assert codes("<a/>") == {"225"}


def test_autofix_nao_altera_valores():
    broken = "\ufeff  " + nota().replace("Empresa Exemplo", "A & B")
    fixed = autofix(broken)
    assert len(fixed["alteracoes"]) == 3
    assert validate(fixed["xml_corrigido"])["status"] == "Aprovado"
