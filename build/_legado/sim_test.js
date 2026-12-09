const fs=require('fs');
const html=fs.readFileSync('/home/claude/painel-termometro.html','utf8');
const m=/\/\* ===== DADOS-TERMOMETRO-INICIO ===== \*\/([\s\S]*?)\/\* ===== DADOS-TERMOMETRO-FIM ===== \*\//.exec(html);
const motor=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1])[1];
const D=new Function(m[1]+';return DADOS;')();
const T=new Function('DADOS','module',motor+';return module.exports;')(D,{});
const R=T.calcular(D);
const s0=T.simular(D,[]);
console.log('saldo hoje',s0.saldoHoje,'folga',s0.folga);
s0.linhas.slice(0,4).forEach(r=>console.log(r.k,'fim',r.fimBase,'min',r.minBase.base,'d',r.minBase.d,'neg',r.negBase,'perf',r.perf));
// consistência: variação do saldo no mês futuro == performance prevista
const r1=s0.linhas[1]; console.log('nov: fimNov-fimOut',(r1.fimBase-s0.linhas[0].fimBase).toFixed(2),'perf prevista',r1.perf);
// dias do mes aberto
console.log(s0.linhas[0].dias.slice(0,22).map(x=>x.d+':'+x.base).join(' '));
const sims=[{tipo:'saida',forma:'cartao',desc:'Sofá',valor:'4.800,00',parcelas:6,modo:'total',data:'2026-10-25'},{tipo:'saida',forma:'debito',desc:'Viagem',valor:'9000',parcelas:1,modo:'total',data:'2026-12-03'}];
const s1=T.simular(D,sims);
s1.linhas.slice(0,6).forEach(r=>console.log(r.k,'fimSim',r.fimSim,'minSim',r.minSim.sim,'d',r.minSim.d,'negSim',r.negSim,'perfSim',r.perfSim,r.nivel,r.nivelSim));
s1.observacoes.forEach(o=>console.log('['+o.nivel+']',o.txt));
