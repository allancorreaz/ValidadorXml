# -*- coding: utf-8 -*-
"""
Dicionário de Rejeições e Regras Fiscais baseado no MOC (Manual de Orientações do Contribuinte).
"""

SEFAZ_KNOWLEDGE_BASE = {
    "225": {
        "codigo": "225",
        "titulo": "Rejeição: Falha no Schema XML (XSD)",
        "categoria": "Estrutura / Validação XSD",
        "causa": "O arquivo XML viola o leiaute estabelecido pelo XSD oficial da SEFAZ (tag ausente, ordem incorreta ou tipo de dado inválido).",
        "correcao_erp": "Atualize o leiaute da NF-e no seu ERP e preencha os campos obrigatórios exigidos pela Nota Técnica vigente.",
        "auto_fix_possivel": True
    },
    "610": {
        "codigo": "610",
        "titulo": "Rejeição: Total da Nota diverge do somatório dos itens",
        "categoria": "Regra de Negócio / Totais",
        "causa": "O valor total da NF-e (<vNF>) não confere com a soma matemática dos produtos, frete, despesas e impostos.",
        "correcao_erp": "Acesse a aba de totais e impostos no faturamento do ERP. Verifique divergências de arredondamento de centavos.",
        "auto_fix_possivel": True
    },
    "539": {
        "codigo": "539",
        "titulo": "Rejeição: Duplicidade de Nota Fiscal com mesma Chave de Acesso",
        "categoria": "Duplicidade",
        "causa": "Já existe uma NF-e autorizada na SEFAZ com este mesmo número, série e modelo.",
        "correcao_erp": "Verifique o sequenciador de numeração no ERP. A nota atual precisa de uma nova numeração para ser transmitida.",
        "auto_fix_possivel": False
    },
    "508": {
        "codigo": "508",
        "titulo": "Rejeição: CST incompatível com o Regime Tributário do Emitente",
        "categoria": "Tributação / Fiscal",
        "causa": "O CST/CSOSN do item não corresponde ao regime tributário da empresa na SEFAZ (Simples Nacional vs. Regime Normal).",
        "correcao_erp": "Altere o cadastro fiscal do produto ou a parametrização de tributos no ERP.",
        "auto_fix_possivel": True
    }
}

def consultar_rejeicao(codigo: str):
    if codigo in SEFAZ_KNOWLEDGE_BASE:
        return SEFAZ_KNOWLEDGE_BASE[codigo]
    return {
        "codigo": codigo,
        "titulo": f"Rejeição SEFAZ Código {codigo}",
        "categoria": "Regra Fiscal Geral",
        "causa": "A SEFAZ rejeitou o documento com base em regras específicas de validação estadual ou federal.",
        "correcao_erp": "Consulte o código no Manual de Orientações do Contribuinte (MOC) ou verifique os logs do conector.",
        "auto_fix_possivel": False
    }