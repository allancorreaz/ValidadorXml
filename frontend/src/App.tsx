import { ChangeEvent, useState } from 'react';
import { SAMPLE } from './sample';

interface Problem { codigo: string; titulo: string; categoria: string; causa: string; correcao_erp: string; nivel: 'erro' | 'alerta'; auto_fix_possivel: boolean }
interface Result {
  status: 'Aprovado' | 'Rejeitado';
  erros: Problem[];
  resumo: { numero?: string; serie?: string; emitente?: string; valor?: string; itens?: number; uf_divergente?: boolean };
}

const UFS = ['SP', 'MG', 'RJ', 'RS', 'PR', 'SC', 'BA', 'GO'];

async function post<T>(path: string, body: object): Promise<T> {
  const res = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  if (!res.ok) throw new Error(res.status === 422 || res.status === 413 ? 'XML vazio ou grande demais (máximo de 2 milhões de caracteres).' : `O servidor respondeu ${res.status}.`);
  return res.json();
}

export default function App() {
  const [xml, setXml] = useState('');
  const [uf, setUf] = useState('');
  const [result, setResult] = useState<Result | null>(null);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const change = (value: string) => { setXml(value); setResult(null); setMessage(''); };

  async function run(fix: boolean) {
    setBusy(true); setMessage('');
    try {
      let content = xml;
      if (fix) {
        const data = await post<{ xml_corrigido: string; alteracoes: string[] }>('/api/autofix', { xml_content: xml });
        content = data.xml_corrigido; setXml(content);
        setMessage(data.alteracoes.length ? data.alteracoes.join(' ') : 'Nada a corrigir automaticamente. Valores e tributos devem ser ajustados no ERP.');
      }
      setResult(await post<Result>('/api/validar', { xml_content: content, uf }));
    } catch (error) {
      setResult(null); setMessage(`Não foi possível analisar. ${(error as Error).message}`);
    } finally { setBusy(false); }
  }

  async function open(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (file.size > 2_000_000) { setMessage('O arquivo passa de 2 MB.'); return; }
    change(await file.text());
  }

  function download() {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([xml], { type: 'application/xml' }));
    link.download = 'nota.xml'; link.click(); URL.revokeObjectURL(link.href);
  }

  return <>
    <header className="topbar"><div className="shell"><a className="wordmark" href="/"><span>&lt;</span>validador/xml<span>&gt;</span></a><a className="mono" style={{ fontSize: 11 }} href="https://github.com/allancorreaz/ValidadorXml" target="_blank" rel="noopener noreferrer">GitHub ↗</a></div></header>
    <main className="shell">
      <p className="eyebrow">NF-e e NFC-e</p>
      <h1>Descubra o que corrigir no ERP.</h1>
      <p className="lead">Cole ou abra o XML da nota. O validador confere chave de acesso, CNPJ e CPF, totais, itens e CST/CSOSN e explica cada problema.</p>
      <div className="grid">
        <section className="card">
          <label className="eyebrow" htmlFor="xml">XML da nota</label>
          <textarea id="xml" value={xml} onChange={(e) => change(e.target.value)} placeholder="Cole aqui o XML da NF-e ou NFC-e…" spellCheck={false} />
          <div className="row">
            <select aria-label="UF do emitente" value={uf} onChange={(e) => { setUf(e.target.value); setResult(null); }}>
              <option value="">UF: qualquer</option>{UFS.map((u) => <option key={u} value={u}>UF: {u}</option>)}
            </select>
            <label className="btn ghost">Abrir arquivo<input type="file" accept=".xml,text/xml" onChange={open} /></label>
            <button className="btn ghost" onClick={() => change(SAMPLE)}>Ver exemplo</button>
          </div>
          <div className="row">
            <button className="btn" disabled={busy || !xml.trim()} onClick={() => run(false)}>{busy ? 'Analisando…' : 'Validar'}</button>
            <button className="btn ghost" disabled={busy || !xml.trim()} onClick={() => run(true)}>Auto-Fix</button>
            <button className="btn ghost" disabled={!xml.trim()} onClick={download}>Baixar XML</button>
          </div>
          <p className="note">O XML é processado em memória e não é armazenado. Esta é uma conferência prévia: não valida o XSD oficial, a assinatura digital nem consulta a SEFAZ.</p>
        </section>
        <section className="card" aria-live="polite">
          <p className="eyebrow">diagnóstico</p>
          {message && <p className="note">{message}</p>}
          {!result && !message && <p className="note">Nenhum documento analisado.</p>}
          {result && <>
            <article className={`finding ${result.status === 'Aprovado' ? 'ok' : 'high'}`}>
              <h3>{result.status === 'Aprovado' ? 'Nenhum erro nas regras conferidas' : 'Nota com erros'}</h3>
              {result.resumo.numero && <p>Nota {result.resumo.numero}, série {result.resumo.serie} · {result.resumo.emitente} · R$ {result.resumo.valor} · {result.resumo.itens} item(ns)</p>}
              {result.resumo.uf_divergente && <p>Atenção: a UF escolhida é diferente da UF do emitente no XML.</p>}
            </article>
            {result.erros.map((p, i) => <article key={i} className={`finding ${p.nivel === 'erro' ? 'high' : 'medium'}`}>
              <span className="tag">{/^\d+$/.test(p.codigo) ? `rejeição ${p.codigo}` : p.codigo}</span><span className="tag">{p.categoria}</span>
              <h3>{p.titulo}</h3><p>{p.causa}</p><p><strong>No ERP:</strong> {p.correcao_erp}</p>
            </article>)}
          </>}
        </section>
      </div>
    </main>
    <footer className="footer"><div className="shell"><span>© 2026 Validador de XML Fiscal</span><span>Desenvolvido por <a href="https://www.contatoallancorrea.com.br" target="_blank" rel="noopener noreferrer">Allan Correa</a> - <a href="https://ctrl3.com.br" target="_blank" rel="noopener noreferrer">CTRL+3</a></span></div></footer>
  </>;
}
