"""Valida a NF-e contra o esquema oficial (XSD) e traduz os erros."""

import copy
import re
from functools import lru_cache
from pathlib import Path

from lxml import etree

SCHEMA = Path(__file__).resolve().parent / "schemas" / "nfe_v4.00.xsd"
DSIG = "http://www.w3.org/2000/09/xmldsig#"
MAX_ERRORS = 25


@lru_cache(maxsize=1)
def _schema():
    return etree.XMLSchema(etree.parse(str(SCHEMA)))


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _clean(message):
    return re.sub(r"\{[^}]*\}", "", message)


def _where(root, error):
    """Transforma o XPath do erro em algo como 'det item 2 > prod > NCM'."""
    try:
        node = root.xpath(error.path)[0]
    except (etree.XPathError, IndexError, TypeError):
        return ""
    names = []
    while node is not None and node is not root:
        name = _local(node.tag)
        if name == "det" and node.get("nItem"):
            name = f"det item {node.get('nItem')}"
        if name != "infNFe":
            names.append(name)
        node = node.getparent()
    return " > ".join(reversed(names))


def _translate(message):
    m = _clean(message)
    value = re.search(r"(?:The value |: )'([^']*)'", m)
    value = value.group(1) if value else ""
    expected = re.search(r"Expected is (?:one of )?\( ([^)]*) \)", m)
    expected = expected.group(1) if expected else ""
    if "Missing child element" in m:
        return f"Falta um campo obrigatório. Esperado: {expected}."
    if "This element is not expected" in m:
        return "Campo fora de ordem ou que não existe neste grupo." + (
            f" Neste ponto era esperado: {expected}." if expected else "")
    if "facet 'pattern'" in m:
        return f"O valor '{value}' está fora do formato exigido."
    if "facet 'enumeration'" in m:
        return f"O valor '{value}' não está na lista de valores aceitos."
    if "Length'" in m or "facet 'length'" in m:
        return f"O tamanho do valor '{value}' não é permitido."
    if "is not a valid value" in m:
        return f"Valor inválido: '{value}'."
    if "attribute" in m and "required" in m:
        return "Falta um atributo obrigatório."
    return m


def check_schema(nfe):
    """Recebe o elemento NFe e devolve [(local, mensagem)]."""
    root = copy.deepcopy(nfe)
    signed = root.find(f"{{{DSIG}}}Signature") is not None
    schema = _schema()
    if schema.validate(root):
        return []
    found = []
    for error in schema.error_log:
        if not signed and "Missing child element" in error.message and "Signature" in error.message:
            continue
        item = (_where(root, error), _translate(error.message))
        if item not in found:
            found.append(item)
    return found[:MAX_ERRORS]
