const fs=require('fs');
const html=fs.readFileSync(process.argv[2]||'/home/claude/painel-termometro.html','utf8');
const m=/\/\* ===== DADOS-TERMOMETRO-INICIO ===== \*\/([\s\S]*?)\/\* ===== DADOS-TERMOMETRO-FIM ===== \*\//.exec(html);
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
const motor=scripts[1];
function run(D){ const f=new Function('DADOS','module',motor+';return module.exports;'); return f(D,{}).calcular(D); }
const D=new Function(m[1]+';return DADOS;')();
module.exports={run,D};
if(require.main===module){
 const R=run(D);
 const f=x=>x.toFixed(2);
 console.log('hoje',R.kh,'prox',R.kProx);
 R.porMes.forEach(x=>console.log(x.k,'E',f(x.entradas),'EF',f(x.entradasFixas),'S',f(x.saidas),'D',f(x.diarios),'C',f(x.cartao),'prevD',f(x.prevDiario),'Eco',f(x.economias),'CV',f(x.custoVida),'Perf',f(x.performance),'%',x.economizadoPct&&(x.economizadoPct*100).toFixed(1)));
 const P=R.prox; console.log('PROX', JSON.stringify(P.T), 'gastos',P.gastos,'ent',P.entradas,'pct',(P.pct*100).toFixed(2),P.nivel,'saldo',P.saldo);
 for(const c of Object.keys(P.itens)) P.itens[c].forEach(i=>console.log('  ',c,i.tipo,i.desc,i.valor,i.nota));
 console.log('FAT',R.fat.k,R.fat.total,R.fat.tFixos,R.fat.tParc,R.fat.tAvul,'fecha',R.fat.fechamento.toDateString());
 console.log('m3',R.m3.valor,R.m3.base.map(b=>b.k+':'+b.avulso));
 R.faturasVencidas.forEach(x=>console.log(' venc',x.k,x.total,'avulso',x.avulso,'parc',x.parcelas,'fix',x.fixos));
 R.prevFaturas.forEach(p=>console.log(' prev',p.k,JSON.stringify(p.T),p.terminam.map(t=>t.desc).join(',')));
 console.log('verif',R.verif);
 console.log('reserva',R.reservaInicial,R.ecoTotal,R.reservaAcumulada);
 console.log('compras',R.ultimasCompras.map(l=>l.desc+' '+l.va).join(' | '));
}
