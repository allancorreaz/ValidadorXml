# -*- coding: utf-8 -*-
"""Rejeições verificáveis sem consultar a SEFAZ (códigos do Manual de Orientação do Contribuinte)."""

# codigo: (titulo, categoria, correcao no ERP)
SEFAZ_KNOWLEDGE_BASE = {
    "207": ("CNPJ do emitente inválido", "Cadastro", "Corrija o CNPJ no cadastro da empresa emitente."),
    "208": ("CNPJ do destinatário inválido", "Cadastro", "Corrija o CNPJ no cadastro do cliente."),
    "209": ("IE do emitente não informada", "Cadastro", "Preencha a Inscrição Estadual no cadastro da empresa."),
    "213": ("CNPJ do certificado difere do emitente", "Assinatura", "Instale no ERP o certificado A1/A3 da empresa emitente."),
    "215": ("Falha no schema XML", "Estrutura", "Corrija o campo indicado no cadastro ou atualize o leiaute da NF-e no ERP."),
    "291": ("Certificado fora da validade", "Assinatura", "Renove o certificado digital e configure o novo no ERP."),
    "297": ("Assinatura difere do calculado", "Assinatura", "Não edite o XML depois de assinado. Gere e assine a nota novamente no ERP."),
    "298": ("Assinatura fora do padrão", "Assinatura", "Assine a nota pelo ERP com certificado ICP-Brasil."),
    "237": ("CPF do destinatário inválido", "Cadastro", "Corrija o CPF no cadastro do cliente."),
    "253": ("Dígito verificador da chave de acesso inválido", "Chave de acesso", "Gere a nota novamente para o ERP recalcular a chave."),
    "502": ("Chave de acesso não corresponde aos campos da nota", "Chave de acesso", "Gere a nota novamente. Confira série, número, emissão e CNPJ."),
    "531": ("Total da base do ICMS difere da soma dos itens", "Totais", "Recalcule os impostos e confira arredondamentos."),
    "532": ("Total do ICMS difere da soma dos itens", "Totais", "Recalcule os impostos e confira arredondamentos."),
    "564": ("Total dos produtos difere da soma dos itens", "Totais", "Recalcule os totais da nota no faturamento."),
    "590": ("CST informado para emitente do Simples Nacional", "Tributação", "Use CSOSN no cadastro fiscal (empresa com CRT 1 ou 4)."),
    "591": ("CSOSN informado para emitente que não é do Simples", "Tributação", "Use CST no cadastro fiscal (empresa com CRT 2 ou 3)."),
    "610": ("Total da nota difere da soma dos valores", "Totais", "Confira desconto, frete, seguro, outras despesas, IPI e ICMS ST."),
    "629": ("Valor do item difere de quantidade x valor unitário comercial", "Item", "Confira quantidade, preço unitário e casas decimais do item."),
    "630": ("Valor do item difere de quantidade x valor unitário tributável", "Item", "Confira a unidade tributável e o fator de conversão do produto."),
    "NCM": ("NCM fora do formato", "Item", "O NCM deve ter 8 dígitos (ou 00 para serviço). Ajuste no cadastro do produto."),
    "CFOP": ("CFOP incompatível com a operação", "Item", "Ajuste o CFOP conforme entrada/saída e destino da operação."),
}


def consultar_rejeicao(codigo: str) -> dict:
    titulo, categoria, correcao = SEFAZ_KNOWLEDGE_BASE[codigo]
    return {"codigo": codigo, "titulo": titulo, "categoria": categoria, "correcao_erp": correcao}
