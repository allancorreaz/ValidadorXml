# Validador de XML Fiscal

Confere um XML de NF-e/NFC-e antes do envio e explica o que corrigir no ERP.

Regras: XML bem formado, chave de acesso (dígito e campos), CNPJ (inclusive alfanumérico) e CPF,
IE do emitente, itens (quantidade x valor, NCM, CFOP), CST/CSOSN x regime, totais (produtos,
base e valor do ICMS, valor da nota). Também valida o esquema oficial (XSD 4.00) e confere a assinatura digital (conteúdo, validade e CNPJ do
certificado). Aceita lote de até 50 arquivos com relatório em CSV. Não consulta a SEFAZ nem a revogação do certificado.

## Rodar localmente

```sh
pip install -r backend/requirements.txt
cd backend && uvicorn main:app --reload      # API em :8000
cd frontend && npm ci && npm run dev         # tela em :5173
```

Testes: `pip install pytest && pytest backend/tests`

Na Vercel, `vercel.json` compila o `frontend/` e publica a API em `api/index.py`.

Desenvolvido por [Allan Correa](https://www.contatoallancorrea.com.br)

## Explicar rejeição da SEFAZ

`POST /api/rejeicao` com `rejeicao` (mensagem ou XML de retorno) e `xml_content` (nota, opcional) devolve o código, o item e os campos a corrigir.
