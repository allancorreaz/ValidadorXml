import base64
import datetime
import hashlib
import sys
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from signature import _c14n  # noqa: E402
from validator import autofix, key_check_digit, valid_cnpj, valid_cpf, validate  # noqa: E402

CNPJ = "11222333000181"
BASE = "35" + "2612" + CNPJ + "55" + "001" + "000000123" + "1" + "12345678"
KEY = BASE + str(key_check_digit(BASE))
NS = "http://www.portalfiscal.inf.br/nfe"
DSIG = "http://www.w3.org/2000/09/xmldsig#"


def nota(v_item="20.00", v_nf="20.00", crt="3",
         icms="<orig>0</orig><CST>00</CST><modBC>3</modBC><vBC>20.00</vBC><pICMS>18.00</pICMS><vICMS>3.60</vICMS>",
         group="ICMS00", ncm="84713012"):
    """NF-e completa segundo o XSD, sem assinatura."""
    return f"""<NFe xmlns="{NS}"><infNFe Id="NFe{KEY}" versao="4.00">
<ide><cUF>35</cUF><cNF>12345678</cNF><natOp>Venda de mercadoria</natOp><mod>55</mod><serie>1</serie><nNF>123</nNF>
<dhEmi>2026-12-25T10:00:00-03:00</dhEmi><tpNF>1</tpNF><idDest>1</idDest><cMunFG>3550308</cMunFG><tpImp>1</tpImp>
<tpEmis>1</tpEmis><cDV>{KEY[-1]}</cDV><tpAmb>2</tpAmb><finNFe>1</finNFe><indFinal>1</indFinal><indPres>1</indPres>
<procEmi>0</procEmi><verProc>1.0</verProc></ide>
<emit><CNPJ>{CNPJ}</CNPJ><xNome>Empresa Exemplo</xNome><enderEmit><xLgr>Rua A</xLgr><nro>1</nro><xBairro>Centro</xBairro>
<cMun>3550308</cMun><xMun>Sao Paulo</xMun><UF>SP</UF><CEP>01001000</CEP></enderEmit><IE>123456789</IE><CRT>{crt}</CRT></emit>
<det nItem="1"><prod><cProd>001</cProd><cEAN>SEM GTIN</cEAN><xProd>Produto de exemplo</xProd><NCM>{ncm}</NCM><CFOP>5102</CFOP>
<uCom>UN</uCom><qCom>2.0000</qCom><vUnCom>10.00</vUnCom><vProd>{v_item}</vProd><cEANTrib>SEM GTIN</cEANTrib><uTrib>UN</uTrib>
<qTrib>2.0000</qTrib><vUnTrib>10.00</vUnTrib><indTot>1</indTot></prod>
<imposto><ICMS><{group}>{icms}</{group}></ICMS><PIS><PISNT><CST>07</CST></PISNT></PIS>
<COFINS><COFINSNT><CST>07</CST></COFINSNT></COFINS></imposto></det>
<total><ICMSTot><vBC>20.00</vBC><vICMS>3.60</vICMS><vICMSDeson>0.00</vICMSDeson><vFCP>0.00</vFCP><vBCST>0.00</vBCST>
<vST>0.00</vST><vFCPST>0.00</vFCPST><vFCPSTRet>0.00</vFCPSTRet><vProd>20.00</vProd><vFrete>0.00</vFrete><vSeg>0.00</vSeg>
<vDesc>0.00</vDesc><vII>0.00</vII><vIPI>0.00</vIPI><vIPIDevol>0.00</vIPIDevol><vPIS>0.00</vPIS><vCOFINS>0.00</vCOFINS>
<vOutro>0.00</vOutro><vNF>{v_nf}</vNF></ICMSTot></total>
<transp><modFrete>9</modFrete></transp><pag><detPag><tPag>01</tPag><vPag>{v_nf}</vPag></detPag></pag>
</infNFe></NFe>""".replace(">\n<", "><")


def assinar(xml, cnpj=CNPJ, ano=2026):
    """Assina no padrão da NF-e (RSA-SHA1) com um certificado gerado na hora."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f"EMPRESA EXEMPLO:{cnpj}")])
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(1)
            .not_valid_before(datetime.datetime(ano, 1, 1))
            .not_valid_after(datetime.datetime(ano + 1, 1, 1)).sign(key, hashes.SHA256()))
    root = etree.fromstring(xml)
    c14n = "http://www.w3.org/TR/2001/REC-xml-c14n-20010315"
    digest = base64.b64encode(hashlib.sha1(_c14n(root[0])).digest()).decode()
    der = base64.b64encode(cert.public_bytes(serialization.Encoding.DER)).decode()
    signature = etree.fromstring(
        f'<Signature xmlns="{DSIG}"><SignedInfo><CanonicalizationMethod Algorithm="{c14n}"/>'
        f'<SignatureMethod Algorithm="{DSIG}rsa-sha1"/><Reference URI="#NFe{KEY}"><Transforms>'
        f'<Transform Algorithm="{DSIG}enveloped-signature"/><Transform Algorithm="{c14n}"/></Transforms>'
        f'<DigestMethod Algorithm="{DSIG}sha1"/><DigestValue>{digest}</DigestValue></Reference></SignedInfo>'
        f'<SignatureValue>x</SignatureValue><KeyInfo><X509Data><X509Certificate>{der}</X509Certificate>'
        f'</X509Data></KeyInfo></Signature>')
    root.append(signature)
    value = key.sign(_c14n(signature[0]), padding.PKCS1v15(), hashes.SHA1())
    signature[1].text = base64.b64encode(value).decode()
    return etree.tostring(root).decode()


def codes(xml):
    return {e["codigo"] for e in validate(xml)["erros"]}


def test_nota_correta_aprovada():
    result = validate(nota(), "SP")
    assert result["erros"] == []
    assert result["status"] == "Aprovado" and result["resumo"]["assinatura"] == "ausente"


def test_esquema():
    assert codes(nota().replace("<natOp>Venda de mercadoria</natOp>", "")) == {"215"}
    errors = validate(nota(ncm="ABC"))["erros"]
    assert any("det item 1 > prod > NCM" in e["causa"] for e in errors)


def test_assinatura_valida():
    result = validate(assinar(nota()))
    assert result["erros"] == [] and result["resumo"]["assinatura"] == "válida"


def test_assinatura_com_problema():
    assert "297" in codes(assinar(nota()).replace("Empresa Exemplo", "Outra Empresa"))
    assert codes(assinar(nota(), cnpj="33657677000156")) == {"213"}
    assert codes(assinar(nota(), ano=2020)) == {"291"}


def test_totais_e_item():
    assert {"629", "630", "564"} <= codes(nota(v_item="25.00"))
    assert "610" in codes(nota(v_nf="30.00"))


def test_cst_csosn():
    assert "590" in codes(nota(crt="1"))
    assert "591" in codes(nota(group="ICMSSN102", icms="<orig>0</orig><CSOSN>102</CSOSN>"))


def test_chave():
    assert "502" in codes(nota().replace("<nNF>123</nNF>", "<nNF>124</nNF>"))
    assert "253" in codes(nota().replace(KEY, BASE + str((int(KEY[-1]) + 1) % 10)))


def test_documentos():
    assert valid_cnpj(CNPJ) and valid_cnpj("12ABC34501DE35")
    assert valid_cpf("52998224725") and not valid_cpf("11111111111")


def test_xml_invalido_e_dtd():
    assert codes("<NFe>") == {"XML"}
    assert codes('<!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>') == {"XML"}
    assert codes("<a/>") == {"215"}


def test_autofix_nao_altera_valores():
    broken = "\ufeff  " + nota().replace("Empresa Exemplo", "A & B")
    fixed = autofix(broken)
    assert len(fixed["alteracoes"]) >= 2
    assert validate(fixed["xml_corrigido"])["status"] == "Aprovado"


def test_rejeicao_da_sefaz_aponta_o_campo():
    from rejection import explain
    result = explain("Rejeição 778: Informado NCM inexistente [nItem:1]", nota())
    assert result["codigo"] == "778" and result["item"] == "1"
    fields = result["assuntos"][0]["campos"]
    assert any(f["campo"] == "prod/NCM" and f["valor"] == "84713012" for f in fields)


def test_retorno_xml_e_codigo_desconhecido():
    from rejection import explain, parse_answer
    assert parse_answer("<retEnviNFe><cStat>104</cStat><protNFe><cStat>539</cStat>"
                        "<xMotivo>Duplicidade</xMotivo></protNFe></retEnviNFe>")[0] == "539"
    assert explain("Rejeição 999: qualquer coisa")["assuntos"] == []
    proc = (f'<nfeProc xmlns="{NS}">{assinar(nota())}<protNFe><infProt><cStat>204</cStat>'
            '<xMotivo>Duplicidade de NF-e</xMotivo></infProt></protNFe></nfeProc>')
    assert validate(proc)["retorno_sefaz"]["assuntos"][0]["assunto"] == "Número já usado"
