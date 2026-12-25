import type { Result } from './App';

export interface Item { nome: string; xml: string; result?: Result; falha?: string }

function csv(items: Item[]) {
  const cell = (v: string) => `"${(/^[=+\-@]/.test(v) ? `'${v}` : v).replace(/"/g, '""')}"`;
  const rows = [['arquivo', 'situacao', 'codigo', 'problema', 'causa', 'correcao_no_erp']];
  for (const { nome, result, falha } of items) {
    if (!result) rows.push([nome, 'Não analisado', '', '', falha || '', '']);
    else if (!result.erros.length) rows.push([nome, result.status, '', '', '', '']);
    else for (const p of result.erros) rows.push([nome, result.status, p.codigo, p.titulo, p.causa, p.correcao_erp]);
  }
  const text = '\ufeff' + rows.map((r) => r.map(cell).join(';')).join('\r\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
  link.download = 'validacao-lote.csv'; link.click(); URL.revokeObjectURL(link.href);
}

export default function Lote({ items, running, onOpen }: { items: Item[]; running: boolean; onOpen: (item: Item) => void }) {
  const done = items.filter((i) => i.result || i.falha);
  const bad = items.filter((i) => i.result?.status === 'Rejeitado').length;
  const top = new Map<string, { titulo: string; correcao: string; notas: number }>();
  for (const { result } of items) {
    const seen = new Set<string>();
    for (const p of result?.erros ?? []) {
      const key = `${p.codigo}|${p.titulo}`;
      if (seen.has(key)) continue;
      seen.add(key);
      const entry = top.get(key) ?? { titulo: `${p.codigo} · ${p.titulo}`, correcao: p.correcao_erp, notas: 0 };
      entry.notas += 1; top.set(key, entry);
    }
  }
  return <>
    <article className={`finding ${bad ? 'high' : 'ok'}`}>
      <h3>{running ? `Analisando ${done.length} de ${items.length}…` : `${bad} de ${items.length} nota(s) com erros`}</h3>
      {!running && <button className="btn ghost" onClick={() => csv(items)}>Baixar relatório (CSV)</button>}
    </article>
    {top.size > 0 && <><p className="eyebrow">corrija primeiro</p>
      {[...top.values()].sort((a, b) => b.notas - a.notas).slice(0, 5).map((e) => <article key={e.titulo} className="finding medium">
        <span className="tag">{e.notas} nota(s)</span><h3>{e.titulo}</h3><p><strong>No ERP:</strong> {e.correcao}</p>
      </article>)}</>}
    <p className="eyebrow">notas</p>
    {items.map((item, i) => <article key={i} className={`finding ${!item.result ? 'medium' : item.result.status === 'Aprovado' ? 'ok' : 'high'}`}>
      <h3>{item.nome}</h3>
      <p>{item.falha || (item.result ? `${item.result.status} · ${item.result.erros.length} apontamento(s)` : 'Na fila')}</p>
      {item.result && <button className="btn ghost" onClick={() => onOpen(item)}>Ver detalhes</button>}
    </article>)}
  </>;
}
