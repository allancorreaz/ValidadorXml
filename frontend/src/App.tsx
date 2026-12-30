import { ChangeEvent, useState } from 'react';
import Lote, { Item } from './Lote';
import Rejeicao, { Explicacao } from './Rejeicao';
import { SAMPLE } from './sample';

interface Problem { codigo: string; titulo: string; categoria: string; causa: string; correcao_erp: string; nivel: 'erro' | 'alerta'; auto_fix_possivel: boolean }
export interface Result {
  status: 'Aprovado' | 'Rejeitado';
  erros: Problem[];
  retorno_sefaz?: Explicacao;
  resumo: { numero?: string; serie?: string; emitente?: string; valor?: string; itens?: number; uf_divergente?: boolean; assinatura?: 'válida' | 'inválida' | 'ausente' };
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
  const [lote, setLote] = useState<Item[]>([]);
  const [answer, setAnswer] = useState('');
  const [explained, setExplained] = useState<Explicacao | null>(null);
  const [aceite, setAceite] = useState(false);

  const change = (value: string) => { setXml(value); setResult(null); setMessage(''); setLote([]); setExplained(null); };

  async function explain() {
    setBusy(true); setMessage(''); setResult(null); setLote([]);
    try { setExplained(await post<Explicacao>('/api/rejeicao', { rejeicao: answer, xml_content: xml })); }
    catch (error) { setExplained(null); setMessage(`Não foi possível analisar. ${(error as Error).message}`); }
    finally { setBusy(false); }
  }

  async function run(fix: boolean) {
    setBusy(true); setMessage(''); setExplained(null);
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
    if (!aceite) { setMessage('Marque a caixa de aceite da política de privacidade e dos termos para analisar.'); event.target.value = ''; return; }
    const files = Array.from(event.target.files ?? []);
    event.target.value = '';
    if (!files.length) return;
    if (files.length === 1) {
      if (files[0].size > 2_000_000) { setMessage('O arquivo passa de 2 MB.'); return; }
      change(await files[0].text());
      return;
    }
    if (files.length > 50) { setMessage('Envie no máximo 50 arquivos por vez.'); return; }
    change('');
    setBusy(true);
    const items: Item[] = files.map((f) => ({ nome: f.name, xml: '' }));
    setLote([...items]);
    for (let i = 0; i < files.length; i += 1) {
      try {
        if (files[i].size > 2_000_000) throw new Error('O arquivo passa de 2 MB.');
        items[i].xml = await files[i].text();
        items[i].result = await post<Result>('/api/validar', { xml_content: items[i].xml, uf });
      } catch (error) {
        items[i].falha = (error as Error).message;
      }
      setLote([...items]);
    }
    setBusy(false);
  }

  function download() {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([xml], { type: 'application/xml' }));
    link.download = 'nota.xml'; link.click(); URL.revokeObjectURL(link.href);
  }

  return <>
    <header className="topbar"><div className="shell"><a className="wordmark" href="/"><span>&lt;</span>validador/xml<span>&gt;</span></a><nav className="topnav"><a href="#sobre">Sobre</a><a href="https://github.com/allancorreaz/ValidadorXml" target="_blank" rel="noopener noreferrer">GitHub ↗</a></nav></div></header>
    <main className="shell">
      <p className="eyebrow">NF-e e NFC-e</p>
      <h1>Descubra o que corrigir no ERP, antes e depois da SEFAZ.</h1>
      <p className="lead">Cole ou abra o XML da nota. O validador confere o esquema oficial (XSD), a assinatura, a chave de acesso, totais, itens e tributação e explica cada problema.</p>
      <div className="grid">
        <section className="card">
          <label className="eyebrow" htmlFor="xml">XML da nota</label>
          <textarea id="xml" value={xml} onChange={(e) => change(e.target.value)} placeholder="Cole aqui o XML da NF-e ou NFC-e…" spellCheck={false} />
          <div className="row">
            <select aria-label="UF do emitente" value={uf} onChange={(e) => { setUf(e.target.value); setResult(null); }}>
              <option value="">UF: qualquer</option>{UFS.map((u) => <option key={u} value={u}>UF: {u}</option>)}
            </select>
            <label className="btn ghost">Abrir XML(s)<input type="file" multiple accept=".xml,text/xml" disabled={busy} onChange={open} /></label>
            <button className="btn ghost" onClick={() => change(SAMPLE)}>Ver exemplo</button>
          </div>
          <div className="row">
            <label className="note" style={{ display: 'block', margin: '12px 0' }}><input type="checkbox" checked={aceite} onChange={(e) => setAceite(e.target.checked)} /> Li e aceito a <a href="/privacidade.html">política de privacidade</a> e os <a href="/termos.html">termos de uso</a> para enviar o XML à análise.</label>
            <button className="btn" disabled={busy || !xml.trim() || !aceite} onClick={() => run(false)}>{busy ? 'Analisando…' : 'Validar'}</button>
            <button className="btn ghost" disabled={busy || !xml.trim() || !aceite} onClick={() => run(true)}>Auto-Fix</button>
            <button className="btn ghost" disabled={!xml.trim()} onClick={download}>Baixar XML</button>
          </div>
          <p className="note">Selecione vários arquivos para conferir um lote. O XML é processado em memória e não é armazenado. O validador não consulta a SEFAZ.</p>
          <label className="eyebrow gap" htmlFor="answer">Já foi rejeitada? Cole a resposta da SEFAZ</label>
          <textarea id="answer" className="short" value={answer} onChange={(e) => { setAnswer(e.target.value); setExplained(null); }} placeholder="Ex.: Rejeição 778: Informado NCM inexistente [nItem:1] — ou o XML de retorno" spellCheck={false} />
          <div className="row"><button className="btn" disabled={busy || !answer.trim() || !aceite} onClick={explain}>Explicar rejeição</button></div>
        </section>
        <section className="card" aria-live="polite">
          <p className="eyebrow">diagnóstico</p>
          {message && <p className="note">{message}</p>}
          {lote.length > 0 && <Lote items={lote} running={busy} onOpen={(item) => { setXml(item.xml); setResult(item.result ?? null); setLote([]); }} />}
          {explained && <Rejeicao data={explained} hasXml={!!xml.trim()} />}
          {!result && !explained && !message && !lote.length && <p className="note">Nenhum documento analisado.</p>}
          {result && <>
            {result.retorno_sefaz && <Rejeicao data={result.retorno_sefaz} hasXml />}
            <article className={`finding ${result.status === 'Aprovado' ? 'ok' : 'high'}`}>
              <h3>{result.status === 'Aprovado' ? 'Nenhum erro nas regras conferidas' : 'Nota com erros'}</h3>
              {result.resumo.numero && <p>Nota {result.resumo.numero}, série {result.resumo.serie} · {result.resumo.emitente} · R$ {result.resumo.valor} · {result.resumo.itens} item(ns)</p>}
              {result.resumo.assinatura && <p>Assinatura digital: {result.resumo.assinatura}{result.resumo.assinatura === 'ausente' ? ' (normal antes do envio; o ERP assina)' : ''}.</p>}
              {result.resumo.uf_divergente && <p>Atenção: a UF escolhida é diferente da UF do emitente no XML.</p>}
            </article>
            {result.erros.map((p, i) => <article key={i} className={`finding ${p.nivel === 'erro' ? 'high' : 'medium'}`}>
              <span className="tag">{/^\d+$/.test(p.codigo) ? `rejeição ${p.codigo}` : p.codigo}</span><span className="tag">{p.categoria}</span>
              <h3>{p.titulo}</h3><p>{p.causa}</p><p><strong>No ERP:</strong> {p.correcao_erp}</p>
            </article>)}
          </>}
        </section>
      </div>
    <section id="sobre" className="about">
<p className="eyebrow">sobre o projeto</p><h2>Por que o Validador existe</h2>
<div className="about-text"><p>Quando a SEFAZ rejeita uma nota, a mensagem costuma ser curta e quem está faturando não sabe onde mexer no ERP. A venda para até alguém descobrir.</p><p>O Validador lê o XML antes do envio, aponta o item e o campo com problema e diz o que ajustar no cadastro ou no faturamento.</p></div>
<h2>Como funciona</h2><div className="about-grid"><div className="card"><h3>1. XML</h3><p>Cole o conteúdo, abra um arquivo ou selecione até 50 de uma vez.</p></div><div className="card"><h3>2. Conferência</h3><p>O XML é comparado com o esquema oficial e com as regras de cálculo e cadastro.</p></div><div className="card"><h3>3. Diagnóstico</h3><p>Cada problema traz o código, a causa e a correção no ERP.</p></div><div className="card"><h3>4. Auto-Fix</h3><p>Corrige apenas codificação e sintaxe. Valores e tributos nunca são alterados.</p></div></div>
<h2>O que é conferido</h2><div className="about-grid"><div className="card"><h3>Depois da rejeição</h3><p>Cole a resposta da SEFAZ e veja o item, o campo e o valor a corrigir.</p></div><div className="card"><h3>Esquema XSD</h3><p>Campos obrigatórios, ordem, formato e tamanho, pelo leiaute NF-e 4.00.</p></div><div className="card"><h3>Assinatura</h3><p>Conteúdo alterado, validade do certificado e CNPJ do titular.</p></div><div className="card"><h3>Chave de acesso</h3><p>Dígito verificador e correspondência com os campos da nota.</p></div><div className="card"><h3>Cadastros</h3><p>CNPJ, inclusive o alfanumérico, CPF e inscrição estadual.</p></div><div className="card"><h3>Itens</h3><p>Quantidade x valor, NCM, CFOP e CST/CSOSN conforme o regime.</p></div><div className="card"><h3>Totais</h3><p>Produtos, base e valor do ICMS e valor da nota.</p></div></div>
<h2>Limites</h2><div className="card"><ul><li>Não verifica a cadeia ICP-Brasil nem a revogação do certificado.</li><li>Os esquemas podem ficar desatualizados quando sai uma nova nota técnica.</li><li>Não consulta a SEFAZ: duplicidade e situação cadastral só são explicadas quando você cola a resposta dela.</li><li>Na explicação de rejeições, os campos apontados são os relacionados ao assunto do código; confira-os no ERP.</li><li>Regras específicas de cada estado e regimes especiais não são cobertos.</li><li>A aprovação aqui não garante a autorização da nota.</li></ul></div>
<h2>Privacidade e tecnologia</h2><div className="about-grid"><div className="card"><h3>Privacidade</h3><p>O XML é processado em memória e não é armazenado. Entidades externas e DTD são bloqueados.</p></div><div className="card"><h3>Tecnologias</h3><p>React, TypeScript, Python, FastAPI, lxml e cryptography, com testes em Pytest, publicado na Vercel.</p></div><div className="card"><h3>Código aberto</h3><p>O código está disponível no GitHub.</p></div></div>
<h2>Autoria</h2>
<div className="card author"><img src="/autoria-allan-correa.webp" alt="Foto de Allan Correa" width="150" height="200" loading="lazy" />
<div><p className="eyebrow">Idealizado e desenvolvido por</p><h3>Allan Correa</h3><p><strong>Analista de Sistemas &amp; Gestor de Projetos</strong></p><p>Itaguaí, RJ</p>
<p>Trabalho com ERPs e implantação de sistemas, e criei o Validador para encurtar o caminho entre a rejeição da nota e a correção no cadastro.</p><div className="author-links"><a href="https://www.contatoallancorrea.com.br" target="_blank" rel="noopener noreferrer">Portfólio ↗</a><a href="https://github.com/allancorreaz" target="_blank" rel="noopener noreferrer">GitHub ↗</a><a href="https://www.linkedin.com/in/allandemelo" target="_blank" rel="noopener noreferrer">LinkedIn ↗</a><a href="https://www.instagram.com/allancorreaz" target="_blank" rel="noopener noreferrer">Instagram ↗</a></div></div></div>
</section>
</main>
    <footer className="footer"><div className="shell"><span>© 2026 Validador de XML Fiscal</span><span>Desenvolvido por <a href="https://www.contatoallancorrea.com.br" target="_blank" rel="noopener noreferrer">Allan Correa</a></span><span><a href="/privacidade.html">Privacidade</a> · <a href="/termos.html">Termos</a> · <a href="/cookies.html">Cookies</a></span></div></footer>
  </>;
}
