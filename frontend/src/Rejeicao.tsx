export interface Explicacao {
  codigo: string; mensagem_oficial: string; motivo_recebido: string; item: string; correcao: string;
  assuntos: { assunto: string; onde_corrigir: string; campos: { local: string; campo: string; valor: string | null }[]; campos_a_conferir: string[] }[];
  encontrado_na_nota: { codigo: string; titulo: string; causa: string; correcao_erp: string }[];
  exato: boolean;
}

export default function Rejeicao({ data, hasXml }: { data: Explicacao; hasXml: boolean }) {
  return <>
    <article className="finding high">
      <span className="tag">{data.codigo ? `rejeição ${data.codigo}` : 'sem código'}</span>
      <h3>{data.mensagem_oficial || 'Código não encontrado na tabela'}</h3>
      {data.item && <p>A SEFAZ apontou o <strong>item {data.item}</strong>.</p>}
      {data.correcao && <p><strong>Como resolver:</strong> {data.correcao}</p>}
      {!data.codigo && <p>Cole a mensagem com o número da rejeição (ex.: “Rejeição 778: …”) ou o XML de retorno.</p>}
      {data.codigo && !data.assuntos.length && !data.correcao && <p>Não sei apontar o campo para este código. Veja abaixo o que foi encontrado na nota.</p>}
      {!hasXml && <p>Cole ou abra também o XML da nota para ver os valores que estão nela.</p>}
    </article>
    {data.assuntos.map((a) => <article key={a.assunto} className="finding medium">
      <span className="tag">{a.assunto}</span>
      <p><strong>No ERP:</strong> {a.onde_corrigir}</p>
      {a.campos.length > 0
        ? <ul className="fields">{a.campos.map((c, i) => <li key={i}><span>{c.local}</span><code>{c.campo}</code><strong>{c.valor === null ? 'não informado' : c.valor || 'vazio'}</strong></li>)}</ul>
        : <p>Campos a conferir: {a.campos_a_conferir.join(', ')}</p>}
    </article>)}
    {data.encontrado_na_nota.length > 0 && <>
      <p className="eyebrow">{data.exato ? 'o validador achou a causa na nota' : 'outros problemas vistos na nota (podem estar relacionados)'}</p>
      {data.encontrado_na_nota.map((p, i) => <article key={i} className="finding high"><span className="tag">{p.codigo}</span><h3>{p.titulo}</h3><p>{p.causa}</p><p><strong>No ERP:</strong> {p.correcao_erp}</p></article>)}
    </>}
  </>;
}
