const {run,D}=require('./teste.js');
const base=run(D).prox; const ent=base.entradas, g0=base.gastos;
const fin=D.fixos.find(f=>f.descricao==='Financiamento imóvel'); const ref=fin.valor;
for(const alvo of [0.75,0.80,0.85,1.00,1.05]){
  const C=JSON.parse(JSON.stringify(D)); C.fixos.find(f=>f.descricao==='Financiamento imóvel').valor = +(ref + (alvo*ent - g0)).toFixed(2);
  const P=run(C).prox; console.log('alvo',alvo*100+'%','->',(P.pct*100).toFixed(2)+'%',P.nivel);
}
// Fixo inativo e fim respeitados
const R=run(D);
console.log('Curso inativo em prev?', R.prox.itens.saida.some(i=>i.desc.includes('Curso')));
const dez=R.prevFaturas; 
// condomínio some em jan/2027?
const C2=JSON.parse(JSON.stringify(D)); C2.meta.dataReferencia='19/12/2026';
console.log('Condomínio em jan/27?', run(C2).prox.itens.saida.some(i=>i.desc==='Condomínio'));
// data no formato ISO e valores como texto BR
const C3=JSON.parse(JSON.stringify(D)); C3.lancamentos.forEach(l=>{l.valor=String(l.valor).replace('.',','); delete l.valorAssinado;});
const r3=run(C3); console.log('perf out com valores texto:', r3.atual.performance, '== ', R.atual.performance);
// vencimento fevereiro: 28/02 → mar, 29? (2028 bissexto) 29/02/2028 → abr
const T=require('./teste.js');
