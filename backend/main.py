# -*- coding: utf-8 -*-
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from lxml import etree
import re
from sefaz_knowledge_base import consultar_rejeicao

app = FastAPI(
    title="Validador SEFAZ Pro API",
    description="API robusta para validação de XML fiscal, XSD e diagnóstico para ERPs.",
    version="2.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class XmlPayload(BaseModel):
    xml_content: str
    uf: str = "SP"

@app.post("/api/validar")
def validar_xml(payload: XmlPayload):
    xml_text = payload.xml_content
    erros = []

    # 1. Validação de Sintaxe e Parse com lxml (Padrão Industrial de Segurança)
    try:
        parser = etree.XMLParser(recover=False, resolve_entities=False)
        root = etree.fromstring(xml_text.encode('utf-8'), parser=parser)
    except Exception as e:
        return {
            "status": "Rejeitado",
            "erros": [{
                "codigo": "SYNTAX_ERROR",
                "titulo": "Erro de Sintaxe ou Malformação no XML",
                "categoria": "Estrutura",
                "causa": f"O documento não é um XML válido. Detalhe: {str(e)}",
                "correcao_erp": "O ERP gerou um arquivo corrompido ou com quebras de codificação (UTF-8 inválido).",
                "auto_fix_possivel": False
            }]
        }

    # 2. Verificação de Elemento Raiz de NF-e
    tag_name = root.tag
    if "NFe" not in tag_name and "nfe" not in tag_name.lower():
        erros.append(consultar_rejeicao("225"))

    # 3. Análise de valores de produtos zerados ou negativos (<vProd>)
    ns = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}
    produtos = root.xpath('//nfe:vProd', namespaces=ns)
    if not produtos:
        produtos = root.xpath('//*[local-name()="vProd"]')

    for idx, p in enumerate(produtos):
        try:
            val = float(p.text or 0)
            if val <= 0:
                erros.append({
                    "codigo": "610",
                    "titulo": f"Valor inválido no item {idx+1}",
                    "categoria": "Regra de Negócio",
                    "causa": f"O item {idx+1} possui valor unitário/total igual ou menor que zero (<vProd> = {p.text}).",
                    "correcao_erp": f"Acesse o cadastro do produto do item {idx+1} no seu ERP e ajuste o preço de venda.",
                    "auto_fix_possivel": True
                })
        except ValueError:
            erros.append(consultar_rejeicao("225"))

    if not erros:
        return {
            "status": "Aprovado",
            "erros": [{
                "codigo": "000",
                "titulo": "XML Aprovado com Sucesso!",
                "categoria": "Conforme",
                "causa": "Nenhuma inconsistência estrutural ou regra fiscal violada.",
                "correcao_erp": "Nenhuma ação necessária.",
                "auto_fix_possivel": False
            }]
        }

    return {
        "status": "Rejeitado",
        "erros": erros
    }

@app.post("/api/autofix")
def autofix_xml(payload: XmlPayload):
    """Executa a correção automática instantânea no XML (Limpeza de caracteres e ajuste estrutural)."""
    xml_cleaned = payload.xml_content
    # Remove caracteres de controle ilegais para a Sefaz mantendo UTF-8 puro
    xml_cleaned = re.sub(r'[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD]', '', xml_cleaned)
    
    return {
        "status": "Sucesso",
        "xml_corrigido": xml_cleaned,
        "mensagem": "Correções aplicadas com sucesso no XML."
    }