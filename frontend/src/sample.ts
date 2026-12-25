// Nota fictícia com erros propositais, para demonstração.
export const SAMPLE = `<?xml version="1.0" encoding="UTF-8"?>
<NFe xmlns="http://www.portalfiscal.inf.br/nfe"><infNFe Id="NFe35261211222333000181550010000001231123456780" versao="4.00">
<ide><cUF>35</cUF><cNF>12345678</cNF><mod>55</mod><serie>1</serie><nNF>123</nNF><dhEmi>2026-12-25T10:00:00-03:00</dhEmi><tpNF>1</tpNF><idDest>1</idDest><tpEmis>1</tpEmis><cDV>0</cDV></ide>
<emit><CNPJ>11222333000181</CNPJ><xNome>Empresa Exemplo</xNome><IE>123456789</IE><CRT>1</CRT></emit>
<det nItem="1"><prod><NCM>8471</NCM><CFOP>6102</CFOP><qCom>2</qCom><vUnCom>10.00</vUnCom><vProd>25.00</vProd><qTrib>2</qTrib><vUnTrib>10.00</vUnTrib><indTot>1</indTot></prod>
<imposto><ICMS><ICMS00><CST>00</CST><vBC>0.00</vBC><vICMS>0.00</vICMS></ICMS00></ICMS></imposto></det>
<total><ICMSTot><vBC>0.00</vBC><vICMS>0.00</vICMS><vProd>20.00</vProd><vNF>30.00</vNF></ICMSTot></total>
</infNFe></NFe>`;
