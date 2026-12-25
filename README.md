# Validador de XML Fiscal

Confere um XML de NF-e/NFC-e antes do envio e explica o que corrigir no ERP.

Regras: XML bem formado, chave de acesso (dígito e campos), CNPJ (inclusive alfanumérico) e CPF,
IE do emitente, itens (quantidade x valor, NCM, CFOP), CST/CSOSN x regime, totais (produtos,
base e valor do ICMS, valor da nota). Não valida o XSD oficial, a assinatura nem consulta a SEFAZ.

## Rodar localmente

```sh
pip install -r backend/requirements.txt
cd backend && uvicorn main:app --reload      # API em :8000
cd frontend && npm ci && npm run dev         # tela em :5173
```

Testes: `pip install pytest && pytest backend/tests`

Na Vercel, `vercel.json` compila o `frontend/` e publica a API em `api/index.py`.

Desenvolvido por [Allan Correa](https://www.contatoallancorrea.com.br) - [CTRL+3](https://ctrl3.com.br)
