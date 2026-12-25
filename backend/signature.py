"""Confere a assinatura digital da NF-e (XMLDSig com certificado ICP-Brasil)."""

import base64
import binascii
import hashlib
import re
from datetime import datetime

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from lxml import etree

DSIG = "http://www.w3.org/2000/09/xmldsig#"
CNPJ_OID = "2.16.76.1.3.3"
ALGORITHMS = {
    "http://www.w3.org/2000/09/xmldsig#rsa-sha1": hashes.SHA1,
    "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256": hashes.SHA256,
}
DIGESTS = {
    "http://www.w3.org/2000/09/xmldsig#sha1": hashlib.sha1,
    "http://www.w3.org/2001/04/xmlenc#sha256": hashlib.sha256,
}


def _c14n(node):
    # O c14n do lxml direto num subelemento insere xmlns="" nos filhos e quebra o digest.
    # Reler o trecho como documento próprio mantém os namespaces herdados corretos.
    standalone = etree.fromstring(etree.tostring(node, with_tail=False),
                                  etree.XMLParser(resolve_entities=False, no_network=True))
    return etree.tostring(standalone, method="c14n", exclusive=False, with_comments=False)


def _b64(node):
    return base64.b64decode("".join((node.text or "").split()), validate=True)


def certificate_cnpj(cert):
    """CNPJ do titular: no SubjectAlternativeName (ICP-Brasil) ou em 'NOME:CNPJ' no CN."""
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        for other in san.get_values_for_type(x509.OtherName):
            if other.type_id.dotted_string == CNPJ_OID:
                found = re.search(rb"[0-9A-Z]{12}[0-9]{2}", other.value)
                if found:
                    return found.group().decode()
    except (x509.ExtensionNotFound, ValueError):
        pass
    for name in cert.subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME):
        found = re.search(r":([0-9A-Z]{12}[0-9]{2})$", str(name.value))
        if found:
            return found.group(1)
    return ""


def check_signature(nfe, inf, emitter_cnpj, issued_at):
    """Devolve (situação, [(código, causa)])."""
    signature = nfe.find(f"{{{DSIG}}}Signature")
    if signature is None:
        return "ausente", []
    ns = {"d": DSIG}
    try:
        signed_info = signature.find("d:SignedInfo", ns)
        reference = signed_info.find("d:Reference", ns)
        method = signed_info.find("d:SignatureMethod", ns).get("Algorithm")
        digest = DIGESTS[reference.find("d:DigestMethod", ns).get("Algorithm")]
        expected_digest = _b64(reference.find("d:DigestValue", ns))
        value = _b64(signature.find("d:SignatureValue", ns))
        cert = x509.load_der_x509_certificate(
            _b64(signature.find("d:KeyInfo/d:X509Data/d:X509Certificate", ns)))
        algorithm = ALGORITHMS[method]
        key = cert.public_key()
        if not isinstance(key, rsa.RSAPublicKey):
            raise ValueError("chave não é RSA")
    except (AttributeError, KeyError, TypeError, ValueError, binascii.Error):
        return "inválida", [("298", "O grupo Signature está incompleto ou fora do padrão.")]

    problems = []
    if reference.get("URI") != f"#{inf.get('Id')}":
        problems.append(("298", "A assinatura não referencia o Id desta nota."))
    if digest(_c14n(inf)).digest() != expected_digest:
        problems.append(("297", "O conteúdo de infNFe foi alterado depois de assinado."))
    try:
        key.verify(value, _c14n(signed_info), padding.PKCS1v15(), algorithm())
    except InvalidSignature:
        problems.append(("297", "O valor da assinatura não confere com o certificado."))

    try:
        date = datetime.fromisoformat(issued_at)
        if date.tzinfo and not cert.not_valid_before_utc <= date <= cert.not_valid_after_utc:
            problems.append(("291", "O certificado não estava válido na data de emissão (válido de "
                             f"{cert.not_valid_before_utc:%d/%m/%Y} a {cert.not_valid_after_utc:%d/%m/%Y})."))
    except ValueError:
        pass
    holder = certificate_cnpj(cert)
    if holder and emitter_cnpj and holder[:8] != emitter_cnpj[:8]:
        problems.append(("213", f"Certificado do CNPJ {holder}, emitente {emitter_cnpj}."))
    return ("inválida" if problems else "válida"), problems
