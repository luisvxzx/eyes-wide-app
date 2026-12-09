/* ============================================================
   RENDERIZAÇÃO — só lê DADOS. Nada aqui grava na planilha.
   ============================================================ */
if (typeof document !== "undefined") (function(){
const { fmt, fmtD, fmtP, rotMes, rotMesL } = T;
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[c]));
const cls = v => v > 0.004 ? "pos" : (v < -0.004 ? "neg" : "");
const kv = (k, v, extra) => `<div class="kv ${extra||""}"><span class="k">${k}</span><span class="num">${v}</span></div>`;
const SEM = ["dom","seg","ter","qua","qui","sex","sáb"];
const CORCAT = { entrada: "var(--ok)", saida: "#ff9a3c", diario: "#ff6fa8", economia: "#a3e635", cartao: "#a78bfa" };
const NOMECAT = { entrada: "Entradas", saida: "Saídas", diario: "Diários", economia: "Economias", cartao: "Cartão" };
/* ícones de categoria — cada um com forma e cor próprias */
const ICO_CAT = {
  entrada: (s = 20) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" role="img" aria-label="Entradas"><circle cx="12" cy="12" r="11" fill="#22c55e"/><path d="M15.6 8.4 8.6 15.4M8.6 9.4v6h6" fill="none" stroke="#052e14" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  entradaFixa: (s = 20) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" role="img" aria-label="Entradas fixas"><circle cx="12" cy="12" r="10" fill="none" stroke="#22c55e" stroke-width="2"/><path d="M15.2 8.8 8.9 15.1M8.9 9.8v5.3h5.3" fill="none" stroke="#22c55e" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  saida: (s = 20) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" role="img" aria-label="Saídas"><circle cx="12" cy="12" r="11" fill="#f97316"/><path d="M8.4 15.6 15.4 8.6M9.4 8.6h6v6" fill="none" stroke="#3b1203" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  diario: (s = 20) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" role="img" aria-label="Diários"><rect x="1.5" y="1.5" width="21" height="21" rx="7" fill="#ec4899"/><text x="12" y="16.6" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="13" fill="#3b0620">D</text></svg>`,
  prevDiario: (s = 20) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" role="img" aria-label="Previsão de diário"><circle cx="12" cy="12" r="10" fill="none" stroke="#ec4899" stroke-width="2" stroke-dasharray="2.6 2.4"/><text x="12" y="16.4" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="12" fill="#ec4899">D</text></svg>`,
  economia: (s = 20) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" role="img" aria-label="Economias"><path d="M12 1.2 21.4 6.6v10.8L12 22.8 2.6 17.4V6.6Z" fill="#a3e635"/><text x="12" y="16.5" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="12.5" fill="#1f2d04">E</text></svg>`,
  cartao: (s = 20) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" role="img" aria-label="Cartão"><rect x="1" y="4" width="22" height="16" rx="4" fill="#8b5cf6"/><rect x="1" y="8" width="22" height="3.2" fill="#2e1065"/><rect x="4" y="14.2" width="7" height="2.4" rx="1.2" fill="#ddd6fe"/></svg>`,
  dias: (s = 20) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" role="img" aria-label="Dias"><rect x="2" y="4" width="20" height="18" rx="4" fill="none" stroke="#94a3b8" stroke-width="2"/><path d="M2 9.5h20M8 2v4M16 2v4" stroke="#94a3b8" stroke-width="2" stroke-linecap="round"/></svg>`,
};
const ic = (c, s) => ICO_CAT[c](s);
/* fórmula compacta: ícones e operadores — ex.: F("entrada","−","saida") */
const F = (...p) => p.map(x => ICO_CAT[x] ? ic(x, 17) : `<i class="op">${x}</i>`).join("");
/* conta aberta, termo a termo */
const conta = (termos, res) => `<div class="conta">${termos.map(([sg, c, nome, v]) => `<div class="termo"><span>${ic(c, 18)}</span><span class="nm"><span class="sg">${sg}</span> ${nome}</span><span class="vl">${v}</span></div>`).join("")}
  <div class="termo res"><span></span><span class="nm"><span class="sg">=</span> ${res[0]}</span><span class="vl ${res[2] || ""}">${res[1]}</span></div></div>`;
/* botão "flow" */
const SETA = '<path d="M5 12h14M13 6l6 6-6 6"/>';
const flowBtn = (texto, attrs, variante) => `<button type="button" class="fbtn ${variante || ""}" ${attrs || ""}><span class="fb-c"></span><svg class="fb-a fb-l" viewBox="0 0 24 24" aria-hidden="true">${SETA}</svg><span class="fb-t">${texto}</span><svg class="fb-a fb-r" viewBox="0 0 24 24" aria-hidden="true">${SETA}</svg></button>`;
const itensHtml = arr => arr.length ? arr.map(x => `<div class="kv"><span class="k"><span class="pill ${x.tipo}">${x.tipo === "aprox" ? "aprox." : x.tipo === "estim" ? "estim." : "certo"}</span> ${esc(x.desc)}<br><small class="mut">${esc(x.nota)}</small></span><span class="num">${fmt(x.valor)}</span></div>`).join("") : `<div class="empty">Nada previsto.</div>`;

let D0 = DADOS, R, PB, SR;
const UI = { tab: "totais", saldoVista: "mes", saldoMes: 0, estim: false, totMes: null, met: {}, pm: "curva", pmSel: null, mov: { k: null, cat: "todas", sub: "", tag: "", q: "" }, carregadoEm: Date.now() };
const projSaldos = D => T.simular(D, [], { meses: 13, estimativas: UI.estim });

/* simulação: fica só neste aparelho (memória + localStorage), nunca vai para a planilha */
const CHAVE = "termometro.simulacao.v1";
let SIM = []; try { SIM = JSON.parse(localStorage.getItem(CHAVE) || "[]"); if (!Array.isArray(SIM)) SIM = []; } catch (e) { SIM = []; }
const salvaSim = () => { try { localStorage.setItem(CHAVE, JSON.stringify(SIM)); } catch (e) {} };
const FORM = { tipo: "saida", forma: "debito", desc: "", valor: "", parcelas: 1, modo: "total", data: "", calMes: "" };

const corSaldo = v => v == null ? "" : v < 0 ? "c-neg" : (v < PB.folga ? "c-low" : "c-ok");
const isoHoje = () => { const h = R.S.hoje; return h.getFullYear() + "-" + String(h.getMonth()+1).padStart(2,"0") + "-" + String(h.getDate()).padStart(2,"0"); };

/* ---------------- cabeçalho, termômetro e alerta ---------------- */
function renderTopo(){
  const P = R.prox;
  $("hd-sub").textContent = "Dados de " + (R.S.meta.geradoEm || fmtD(R.S.hoje));
  const cor = P.nivel === "crit" ? "var(--crit)" : P.nivel === "warn" ? "var(--warn)" : "var(--ok)";
  $("th-pct").textContent = fmtP(P.pct); $("th-pct").style.color = cor;
  $("th-lab").textContent = "gastos ÷ entradas · " + rotMes(R.kProx);
  const ts = $("th-saldo");
  ts.textContent = (P.saldo >= 0 ? "+" : "−") + fmt(Math.abs(P.saldo));
  ts.style.color = P.saldo < 0 ? "var(--crit)" : "var(--ok)";
  ts.title = "Saldo previsto de " + rotMesL(R.kProx) + ": entradas − gastos − economia lançada";
  const tube = $("tube"), MAXT = 1.2, H = 70; tube.querySelectorAll(".tick").forEach(x => x.remove());
  [["80", .8], ["100", 1]].forEach(([t, v]) => { const d = document.createElement("div"); d.className = "tick"; d.style.bottom = (3 + (H * v / MAXT)) + "px"; d.innerHTML = "<i>" + t + "</i>"; tube.appendChild(d); });
  $("th-bulb").style.background = cor; $("th-fill").style.background = cor; $("th-fill").style.height = "0px";
  requestAnimationFrame(() => setTimeout(() => { $("th-fill").style.height = Math.max(4, H * Math.min(isFinite(P.pct) ? P.pct : MAXT, MAXT) / MAXT) + "px"; }, 60));
  const a = $("alerta"); a.className = "alerta";
  if (P.nivel !== "ok") {
    a.classList.add("on", P.nivel);
    $("al-t").textContent = P.nivel === "crit"
      ? "Crítico: os gastos previstos de " + rotMesL(R.kProx) + " passam das entradas previstas. O mês fecha no negativo."
      : "Atenção: os gastos previstos de " + rotMesL(R.kProx) + " passaram de 80% das entradas previstas.";
    $("al-c").innerHTML = contaAlerta(P);
  }
}
const contaAlerta = P => `Gastos previstos ${fmt(P.gastos)} = saídas fixas ${fmt(P.T.saida.total)} + cartão previsto ${fmt(P.T.cartao.total)} + diários estimados ${fmt(P.T.diario.total)} · ÷ entradas previstas ${fmt(P.entradas)} = <b style="display:inline">${fmtP(P.pct)}</b>`;

/* ---------------- SALDOS ---------------- */
function eventosDia(linha, dia){
  if (dia.real) {
    const y = +linha.k.slice(0,4), m = +linha.k.slice(5) - 1;
    return R.S.lanc.filter(l => { const dl = l.cat === "cartao" ? l.venc : l.data; return dl && dl.getFullYear() === y && dl.getMonth() === m && dl.getDate() === dia.d; })
      .reduce((acc, l) => { if (l.cat === "cartao") { const f = acc.find(x => x.fat); if (f) f.valor -= l.va; else acc.push({ fat: true, desc: "Fatura do cartão", valor: -l.va }); }
        else acc.push({ desc: l.desc, valor: l.cat === "entrada" ? l.va : -l.va }); return acc; }, []);
  }
  const out = [];
  dia.ev.filter(e => !(e.tipo === "estim" && /^Di[aá]ri/.test(e.desc))).forEach(e => {
    if (/\(fatura\)$/.test(e.desc) || /^Fatura /.test(e.desc)) { const f = out.find(x => x.fat); if (f) f.valor += e.valor; else out.push({ fat: true, desc: "Fatura do cartão", valor: e.valor, tipo: e.tipo }); }
    else out.push({ desc: e.desc, valor: e.valor, tipo: e.tipo });
  });
  return out;
}
function listaDias(linha, chave){
  const kh = R.kh, hd = R.S.hoje.getDate();
  const md = chave === "base" && !UI.estim ? 0 : (linha.dias.find(x => !x.real) ? (R.atual.mediaDiaria || 0) : 0);
  return linha.dias.map(dia => {
    const y = +linha.k.slice(0,4), m = +linha.k.slice(5) - 1, wd = SEM[new Date(y, m, dia.d).getDay()];
    const v = dia[chave];
    const evs = eventosDia(linha, dia).concat(chave === "sim" ? (dia.evSim || []).map(e => ({ desc: e.desc, valor: e.valor, sim: true })) : []);
    const hoje = linha.k === kh && dia.d === hd;
    return `<div class="dia ${hoje ? "hoje" : ""} ${dia.real && !hoje ? "passado" : ""}" id="dia-${linha.k}-${dia.d}">
      <div class="n">${dia.d}<small>${wd}</small></div>
      <div class="ev">${evs.length ? evs.map(e => `<div class="${e.sim ? "sim" : ""}"><span>${e.sim ? "◇ " : ""}${esc(e.desc)}${e.tipo === "aprox" ? " ≈" : ""}</span><span class="vl ${e.valor >= 0 ? "pos" : ""}">${e.valor >= 0 ? "+" : "−"}${fmt(Math.abs(e.valor))}</span></div>`).join("") : `<span class="mut">${dia.real ? "—" : ""}</span>`}</div>
      <div class="sd ${corSaldo(v)}">${v == null ? "—" : fmt(v)}</div></div>`;
  }).join("") + (md ? `<div class="note">Dias futuros já descontam o diário estimado de ${fmt(md)}/dia (média histórica). ≈ = valor aproximado (fixo variável).</div>` : "");
}
function horizonte(proj, chave){
  const kh = R.kh, hd = R.S.hoje.getDate();
  return `<div class="hz">${proj.linhas.map((l, i) => `<div class="col"><div class="ch ${l.k === kh ? "cur" : ""}">${rotMes(l.k)}<small>${l.minSim != null ? "mín " + fmt(chave === "sim" ? l.minSim.sim : l.minBase.base) : ""}</small></div>
    ${l.dias.map(d => { const v = d[chave], ev = (d.ev || []).some(e => e.tipo !== "estim") || (chave === "sim" && d.evSim && d.evSim.length);
      return `<div class="cel ${l.k === kh && d.d === hd ? "hoje" : ""} ${ev ? "evento" : ""}" data-i="${i}" data-d="${d.d}"><span class="dn">${d.d}</span><span class="sv ${corSaldo(v)}">${v == null ? "—" : fmt(v).replace("R$ ", "")}</span></div>`; }).join("")}</div>`).join("")}</div>
    <div class="hz-dica">deslize para os lados · toque num dia para ver os movimentos</div>`;
}
const legenda = () => `<div class="legenda"><span><i style="background:rgba(255,91,91,.5)"></i>negativo</span><span><i style="background:rgba(245,183,59,.45)"></i>abaixo de ${fmt(PB.folga)}</span><span><i style="background:rgba(62,207,142,.45)"></i>acima</span></div>`;
function renderSaldos(){
  const L = PB.linhas, i = Math.min(UI.saldoMes, L.length - 1), l = L[i];
  const topo = `<div class="seg" role="group"><button data-sv="mes" aria-pressed="${UI.saldoVista === "mes"}">Mês</button><button data-sv="horizonte" aria-pressed="${UI.saldoVista === "horizonte"}">Horizonte · 12 meses</button></div>
    <div class="seg sm" role="group" style="margin-top:-4px"><button data-se="0" aria-pressed="${!UI.estim}">Só lançados</button><button data-se="1" aria-pressed="${UI.estim}">Com estimativas</button></div>
    <div class="note" style="margin:-4px 2px 8px">${UI.estim
      ? "Inclui diário estimado pela média histórica e cartão avulso pela média das últimas faturas."
      : "Usa só o que já está na planilha: lançamentos, parcelas e fixos cadastrados (fixo variável pelo último valor pago). Sem diário nem cartão avulso estimados."}</div>`;
  const semSaldo = !PB.conhecido ? `<div class="card" style="border-color:rgba(245,183,59,.4);margin-top:12px"><b class="wrn">Saldo real desconhecido</b><div class="note">Lance uma linha em Conciliacoes com Tipo "Conta" (ou "Saldo inicial") e o Valor real do extrato. Até lá o saldo abaixo parte de zero hoje.</div></div>` : "";
  let corpo;
  if (UI.saldoVista === "horizonte") corpo = horizonte(PB, "base") + legenda();
  else corpo = `<div class="mes-sel"><button data-sm="-1" ${i === 0 ? "disabled" : ""} aria-label="Mês anterior">‹</button><b>${rotMes(l.k)}</b><button data-sm="1" ${i === L.length - 1 ? "disabled" : ""} aria-label="Próximo mês">›</button></div>
    <div class="grid g3" style="gap:8px;grid-template-columns:repeat(3,1fr);margin:10px 0">
      <div class="card" style="padding:10px"><div class="mut" style="font-size:11px">${l.aberto ? "Hoje" : "Início"}</div><div class="num" style="font-size:14px">${fmt(l.aberto ? PB.saldoHoje || 0 : l.dias[0].base)}</div></div>
      <div class="card" style="padding:10px"><div class="mut" style="font-size:11px">Menor${l.minBase ? " (dia " + l.minBase.d + ")" : ""}</div><div class="num ${l.minBase && l.minBase.base < 0 ? "neg" : ""}" style="font-size:14px">${l.minBase ? fmt(l.minBase.base) : "—"}</div></div>
      <div class="card" style="padding:10px"><div class="mut" style="font-size:11px">Fim do mês</div><div class="num ${cls(l.fimBase)}" style="font-size:14px">${fmt(l.fimBase)}</div></div>
    </div>
    <div class="card" style="padding:4px 14px">${listaDias(l, "base")}</div>${legenda()}`;
  $("tab-saldos").innerHTML = semSaldo + topo + corpo;
  if (UI.saldoVista === "mes" && UI.irDia) { const el = $(UI.irDia); UI.irDia = null; if (el) setTimeout(() => el.scrollIntoView({ block: "center" }), 30); }
}

/* ---------------- TOTAIS ---------------- */
function metricas(A, diasCorr, diarioMed, stE){
  const pct = A.economizadoPct, ab = A.aberto;
  const item = (id, titulo, formula, valor, cor, sub, termos, res, desc) => `<div class="met ${UI.met[id] ? "open" : ""}" data-met="${id}">
    <button class="met-h" data-mt="${id}" aria-expanded="${!!UI.met[id]}"><span class="t">${titulo}</span><span class="f">${formula}</span>
      <span class="v ${cor}">${valor}<small>${sub}</small></span><span class="chev" aria-hidden="true">›</span></button>
    <div class="met-d"><div><div class="inner">${conta(termos, res)}<p class="desc">${desc}</p></div></div></div></div>`;
  const perfTermos = [["+", "entrada", "Entradas", fmt(A.entradas)], ["−", "saida", "Saídas fixas", fmt(A.saidas)], ["−", "diario", "Diários", fmt(A.diarios)],
    ["−", "cartao", "Cartão (fatura de " + rotMes(A.k) + ")", fmt(A.cartao)]].concat(ab ? [["−", "prevDiario", "Previsão de diário (" + A.diasRestantes + " dias)", fmt(A.prevDiario)]] : [])
    .concat([["−", "economia", "Economias", fmt(A.economias)]]);
  const cvTermos = [["", "saida", "Saídas fixas", fmt(A.saidas)], ["+", "diario", "Diários", fmt(A.diarios)], ["+", "cartao", "Cartão", fmt(A.cartao)]]
    .concat(ab ? [["+", "prevDiario", "Previsão de diário", fmt(A.prevDiario)]] : []);
  return [
    item("perf", "Performance", ab ? F("entrada", "−", "saida", "−", "diario", "−", "cartao", "−", "prevDiario", "−", "economia") : F("entrada", "−", "saida", "−", "diario", "−", "cartao", "−", "economia"),
      fmt(A.performance), cls(A.performance), A.performance >= 0 ? "sobrou dinheiro" : "faltou dinheiro",
      perfTermos, ["Performance", fmt(A.performance), cls(A.performance)],
      "Quanto sobrou ou faltou no mês depois de pagar tudo e guardar a economia. Positivo: o mês se pagou e sobrou. Negativo: saiu mais do que entrou e a diferença veio do saldo ou da reserva." + (ab ? " No mês aberto entra a previsão de diário dos dias que faltam." : "")),
    item("eco", "Economizado", F("economia", "÷", "entradaFixa"), fmtP(pct), pct != null && pct >= T.FAIXA_MIN ? "pos" : "neg", stE,
      [["", "economia", "Economias do mês", fmt(A.economias)], ["÷", "entradaFixa", "Entradas fixas", fmt(A.entradasFixas)]], ["Economizado", fmtP(pct), pct != null && pct >= T.FAIXA_MIN ? "pos" : "neg"],
      "Que parte da renda fixa foi para a reserva. A faixa ideal do método é de 20% a 30%. Renda extra não entra na conta, para a meta não depender de dinheiro que pode não vir. Meta mínima do mês: " + fmt(A.meta) + "."),
    item("cv", "Custo de vida", ab ? F("saida", "+", "diario", "+", "cartao", "+", "prevDiario") : F("saida", "+", "diario", "+", "cartao"),
      fmt(A.custoVida), A.custoVida > A.entradas ? "neg" : "", A.custoVida > A.entradas ? "acima da renda" : fmtP(A.entradas ? A.custoVida / A.entradas : null) + " da renda",
      cvTermos, ["Custo de vida", fmt(A.custoVida), A.custoVida > A.entradas ? "neg" : ""],
      "Quanto custa manter a sua vida no mês: contas fixas, gastos do dia a dia e a fatura do cartão. Não inclui a economia. Se passar da renda, o mês só fecha com saldo anterior ou reserva."),
    item("dm", "Diário médio", F("diario", "÷", "dias"), fmt(diarioMed), "", "média histórica " + fmt(A.mediaDiaria) + "/dia",
      [["", "diario", "Diários do mês", fmt(A.diarios)], ["÷", "dias", ab ? "Dias corridos até hoje" : "Dias do mês", String(diasCorr)]], ["Diário médio", fmt(diarioMed)],
      "Gasto médio por dia com débito e Pix fora das contas fixas (mercado, transporte, lazer). A média histórica, dos meses fechados, é a que projeta os dias que faltam e os meses seguintes."),
  ].join("");
}
function renderTotais(){
  const meses = R.porMes, k = UI.totMes || R.kh, i = Math.max(0, meses.findIndex(m => m.k === k)), A = meses[i];
  const hd = R.S.hoje.getDate(), diasCorr = A.aberto ? hd : T.diasNoMes(A.k), diarioMed = diasCorr ? A.diarios / diasCorr : 0;
  const pct = A.economizadoPct;
  const stE = pct == null ? "sem entradas fixas" : pct < T.FAIXA_MIN ? "abaixo da faixa 20–30%" : pct > T.FAIXA_MAX ? "acima da faixa 20–30%" : "dentro da faixa 20–30%";
  const P = R.prox;
  $("tab-totais").innerHTML = `
<div class="mes-sel"><button data-tm="-1" ${i === 0 ? "disabled" : ""} aria-label="Mês anterior">‹</button><b>${rotMes(A.k)}</b><button data-tm="1" ${i === meses.length - 1 ? "disabled" : ""} aria-label="Próximo mês">›</button></div>
<h2>Cálculos do mês${A.aberto ? " · aberto" : ""}</h2>
<div class="card" style="padding:2px 16px">${metricas(A, diasCorr, diarioMed, stE)}</div>

<h2>Movimentações do mês</h2>
<div class="card" style="padding:2px 16px">
  ${[["entrada", A.entradas], ["saida", A.saidas], ["diario", A.diarios], ["economia", A.economias], ["cartao", A.cartao]].map(([c, v]) =>
    `<button class="mov" data-mc="${c}"><span class="icx">${ic(c, 22)}${NOMECAT[c]}${c === "cartao" ? " <small class='mut'>(fatura de " + rotMes(A.k) + ")</small>" : ""}</span><span><span class="vl">${fmt(v)}</span><span class="chev">›</span></span></button>`).join("")}
  <button class="mov" data-mc="todas"><span class="icx"><span style="width:22px;text-align:center;color:var(--tx3)">⋯</span>Ver todas</span><span class="chev">›</span></button>
</div>

${A.aberto && R.verif.length ? `<div class="card" style="margin-top:14px;border-color:rgba(245,183,59,.35)"><h3 class="wrn">Conferir na planilha</h3>${R.verif.map(v => `<div class="kv"><span class="k">${v.tipo === "pendente" ? "Sem lançamento" : "Fora da tolerância"}</span><span style="text-align:right;font-size:13px">${esc(v.txt)}</span></div>`).join("")}</div>` : ""}

<h2>Previsão — ${rotMesL(R.kProx)}</h2>
<div class="card">
  <div class="grid" style="grid-template-columns:repeat(3,1fr);gap:8px">
    <div><div class="mut" style="font-size:11px">Entradas</div><div class="num" style="font-size:14px">${fmt(P.entradas)}</div></div>
    <div><div class="mut" style="font-size:11px">Gastos</div><div class="num" style="font-size:14px">${fmt(P.gastos)}</div></div>
    <div><div class="mut" style="font-size:11px">Saldo</div><div class="num ${cls(P.saldo)}" style="font-size:14px">${fmt(P.saldo)}</div></div>
  </div>
  <table class="tbl" style="margin-top:10px"><thead><tr><th></th><th>Certo</th><th>Aprox.</th><th>Estim.</th><th>Total</th></tr></thead><tbody>
    ${[["Entradas", "entrada", 1], ["Saídas fixas", "saida", -1], ["Cartão", "cartao", -1], ["Diários", "diario", -1], ["Economia lançada", "economia", -1]].map(([n, c, s]) => `<tr><td>${s < 0 ? "− " : "+ "}${n}</td><td data-l="Certo">${fmt(P.T[c].certo)}</td><td data-l="Aprox.">${fmt(P.T[c].aprox)}</td><td data-l="Estim.">${fmt(P.T[c].estim)}</td><td data-l="Total"><b>${fmt(P.T[c].total)}</b></td></tr>`).join("")}
    <tr><td><b>= Saldo</b></td><td data-l="Certo" class="${cls(P.geral.certo)}">${fmt(P.geral.certo)}</td><td data-l="Aprox." class="${cls(P.geral.aprox)}">${fmt(P.geral.aprox)}</td><td data-l="Estim." class="${cls(P.geral.estim)}">${fmt(P.geral.estim)}</td><td data-l="Total" class="${cls(P.saldo)}"><b>${fmt(P.saldo)}</b></td></tr>
  </tbody></table>
  <div class="formula">${contaAlerta(P)}<br>Saldo = ${fmt(P.entradas)} − ${fmt(P.gastos)} − economia lançada ${fmt(P.T.economia.total)} = ${fmt(P.saldo)}</div>
  <div class="meta-eco" id="meta-prox">
    <h3 style="margin:16px 0 6px">Meta de economia <span class="pill">pendente</span></h3>
    ${kv("Meta (20% das entradas fixas previstas)", fmt(P.meta))}${kv("Já lançado", fmt(P.ecoLancada))}${kv("Pendente", fmt(P.metaPendente), "tot")}
    <div class="note" style="margin-top:6px">${P.metaPendente <= 0 ? "Meta já coberta pelo que foi lançado." : P.saldo >= P.metaPendente ? "Cabe inteira na sobra prevista. Depois de economizar, sobram " + fmt(P.saldo - P.metaPendente) + "." : P.saldo > 0 ? "Cabem só " + fmt(P.cabeMeta) + " (" + fmtP(P.cabeMeta / P.metaPendente) + " da meta) na sobra prevista." : "Não cabe: o mês já fecha negativo sem economizar nada."} A meta não é descontada da previsão; ela entra quando você lança a economia na planilha.</div>
  </div>
  <details><summary>Itens da previsão</summary>
    ${["entrada","saida","cartao","diario","economia"].map(c => `<h3 style="margin-top:14px">${NOMECAT[c]}</h3>${itensHtml(P.itens[c])}`).join("")}
  </details>
</div>

<h2>Últimas compras</h2>
<div class="card"><ul class="list">${R.ultimasCompras.slice(0, 8).map(l => `
  <li><span class="d">${esc(l.desc)}</span><span class="m">${fmtD(l.data)} · ${l.cat === "cartao" ? "Cartão" : "Diário"} / ${esc(l.sub)} · ${l.cat === "cartao" ? `<span class="pill cartao">cartão</span>` : `<span class="pill">débito/Pix</span>`}${l.totalParcelas > 1 ? " · " + l.totalParcelas + "x de " + fmt(l.va) : ""}</span>
  <span class="v ${l.va < 0 ? "pos" : ""}">${l.totalParcelas > 1 ? fmt(l.va * l.totalParcelas) : fmt(l.va)}</span></li>`).join("") || `<li class="empty">Sem compras registradas.</li>`}</ul>
  ${flowBtn("Ver todas as movimentações", 'data-mc="todas"', "ghost")}</div>`;
}

/* ---------------- SIMULAÇÃO ---------------- */
function descSim(e){
  const forma = e.s.tipo === "entrada" ? "Entrada" : e.cartao ? "Cartão" : "Débito/Pix";
  return forma + " · " + (e.n > 1 ? e.n + "x de " + fmt(e.parcela) : "à vista") + " · " + (e.cartao ? "1ª fatura " + fmtD(e.primeiroVenc) : (e.n > 1 ? "a partir de " : "em ") + fmtD(e.data));
}
function previaForm(){
  const v = T.parseNum(FORM.valor), n = Math.max(1, Math.round(T.parseNum(FORM.parcelas) || 1));
  if (!v) return "Informe o valor.";
  const ex = T.simular(D0, [Object.assign({}, FORM, { data: FORM.data || isoHoje() })]).ex[0];
  return (FORM.tipo === "entrada" ? "Entrada de " : "Saída de ") + fmt(ex.total) + (n > 1 ? " em " + n + "x de " + fmt(ex.parcela) : " à vista") +
    (ex.cartao ? ". 1ª parcela na fatura de " + fmtD(ex.primeiroVenc) + (n > 1 ? ", última em " + rotMes(ex.parcelas[n-1].k) : "") + "." : ". " + (n > 1 ? "De " + rotMes(ex.parcelas[0].k) + " a " + rotMes(ex.parcelas[n-1].k) + ", todo dia " + ex.parcelas[0].dia + "." : "Na conta em " + fmtD(ex.data) + "."));
}
/* ---------- card de métrica do saldo (curva diária / barras do menor saldo do mês) ---------- */
function pmcDados(modo){
  if (modo === "barras") return SR.linhas.filter(l => l.minSim).map(l => ({ rot: rotMes(l.k), dt: "menor saldo de " + rotMesL(l.k) + " · dia " + l.minSim.d, s: l.minSim.sim, b: l.minBase.base }));
  const P = []; SR.linhas.forEach(l => l.dias.forEach(d => { if (d.futuro && d.base != null) P.push({ k: l.k, d: d.d, rot: rotMes(l.k), dt: String(d.d).padStart(2, "0") + "/" + l.k.slice(5) + "/" + l.k.slice(0, 4), s: d.sim, b: d.base }); }));
  return P;
}
function pmcHtml(){
  const C = pmcDados("curva"), pos = C.filter(p => p.s >= 0).length, tot = C.length || 1;
  return `<div class="card pmc" id="pmc">
  <div class="pmc-h"><div><span class="pmc-t">Saldo em conta${SR.ex.length ? " · com simulação" : ""}</span><b class="pmc-v num" id="pmc-v">—</b><span class="pmc-dt" id="pmc-dt"></span></div><span class="pmc-b nul" id="pmc-b"></span></div>
  <div class="seg sm" role="group"><button data-pm="curva" aria-pressed="${UI.pm === "curva"}">Curva diária</button><button data-pm="barras" aria-pressed="${UI.pm === "barras"}">Menor saldo do mês</button></div>
  <div class="pmc-chart" id="pmc-chart" role="img" aria-label="Arraste sobre o gráfico para ver o saldo de cada ponto"></div>
  <div class="chave">${SR.ex.length ? `<span><i style="border-color:var(--tx3);border-top-style:dashed"></i>sem simulação</span>` : ""}<span><i style="border-color:#b48cff"></i>${SR.ex.length ? "com simulação" : "projeção atual"}</span><span style="margin-left:auto">arraste para explorar</span></div>
  <div class="pmc-prog"><div class="lb"><span>Dias com saldo positivo</span><b class="${pos < tot ? "neg" : ""}">${pos} de ${tot}</b></div><div class="tr"><i style="width:${(100 * pos / tot).toFixed(1)}%;${pos < tot ? "background:linear-gradient(90deg,var(--crit),var(--warn))" : ""}"></i></div></div>
</div>`;
}
function pmcDraw(){
  const el = $("pmc-chart"); if (!el) return;
  const P = pmcDados(UI.pm); el._P = P;
  if (!P.length) { el.innerHTML = `<div class="empty">Sem dias projetados.</div>`; return; }
  if (UI.pmSel == null || UI.pmSel >= P.length || UI.pmModo !== UI.pm) { let j = 0; P.forEach((p, i) => { if (p.s < P[j].s) j = i; }); UI.pmSel = j; UI.pmModo = UI.pm; }
  const W = 360, H = 180, pl = 4, pr = 4, pt = 14, pb = 22, comSim = SR.ex.length > 0;
  const vals = P.flatMap(p => [p.s, p.b]), mn = Math.min(0, ...vals), mx = Math.max(0, ...vals);
  const sy = v => pt + (H - pt - pb) * (1 - (v - mn) / ((mx - mn) || 1)), y0 = sy(0);
  let corpo = "";
  if (UI.pm === "curva") {
    const sx = i => pl + (W - pl - pr) * i / Math.max(1, P.length - 1);
    const linha = key => P.map((p, i) => (i ? "L" : "M") + sx(i).toFixed(1) + " " + sy(p[key]).toFixed(1)).join("");
    const area = linha("s") + ` L${sx(P.length - 1).toFixed(1)} ${y0.toFixed(1)} L${sx(0).toFixed(1)} ${y0.toFixed(1)} Z`;
    const tk = []; P.forEach((p, i) => { if (p.d === 1 && i) tk.push(i); });
    corpo = `<defs><linearGradient id="pmcg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b48cff" stop-opacity=".38"/><stop offset="1" stop-color="#b48cff" stop-opacity="0"/></linearGradient></defs>
      ${tk.map((i, j) => `<line x1="${sx(i)}" x2="${sx(i)}" y1="${pt}" y2="${H - pb}" stroke="var(--line)"/>${j % 2 === 0 ? `<text class="lbx" x="${sx(i) + 3}" y="${H - 7}">${P[i].rot}</text>` : ""}`).join("")}
      <line x1="${pl}" x2="${W - pr}" y1="${y0}" y2="${y0}" stroke="var(--crit)" stroke-dasharray="3 3" opacity=".7"/>
      <path class="area" d="${area}" fill="url(#pmcg)"/>
      ${comSim ? `<path d="${linha("b")}" fill="none" stroke="var(--tx3)" stroke-width="1.3" stroke-dasharray="4 3"/>` : ""}
      <path d="${linha("s")}" fill="none" stroke="#b48cff" stroke-width="2" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"><animate attributeName="stroke-dashoffset" from="1" to="0" dur=".9s" fill="freeze" calcMode="spline" keySplines=".2 .8 .2 1" keyTimes="0;1"/></path>
      <line class="cur" id="pmc-cur" y1="${pt}" y2="${H - pb}"/><circle id="pmc-dot" r="5" fill="#b48cff" stroke="var(--bg)" stroke-width="2"/>`;
    el._x = i => sx(i); el._y = v => sy(v); el._idx = x => Math.round((x - pl) / (W - pl - pr) * (P.length - 1));
  } else {
    const bw = (W - pl - pr) / P.length, g = Math.min(6, bw * .28);
    corpo = P.map((p, i) => { const x = pl + i * bw + g / 2, w = bw - g, ys = sy(p.s), yb = sy(p.b);
      return `<g class="bar" data-b="${i}">${comSim ? `<rect x="${x}" y="${Math.min(yb, y0)}" width="${w}" height="${Math.max(1, Math.abs(yb - y0))}" rx="3" fill="none" stroke="var(--tx3)" stroke-dasharray="3 2"/>` : ""}
        <rect x="${x}" y="${Math.min(ys, y0)}" width="${w}" height="${Math.max(1, Math.abs(ys - y0))}" rx="3" fill="${p.s < 0 ? "var(--crit)" : "var(--ok)"}">
        <animate attributeName="height" from="0" to="${Math.max(1, Math.abs(ys - y0))}" dur=".6s" fill="freeze" begin="${(i * 0.03).toFixed(2)}s"/></rect>
        ${i % 2 === 0 ? `<text class="lbx" x="${x}" y="${H - 7}">${p.rot}</text>` : ""}</g>`; }).join("") +
      `<line x1="${pl}" x2="${W - pr}" y1="${y0}" y2="${y0}" stroke="var(--tx3)" opacity=".6"/>`;
    el._idx = x => Math.floor((x - pl) / bw);
  }
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}">${corpo}</svg>`;
  pmcSel(UI.pmSel);
}
function pmcSel(i){
  const el = $("pmc-chart"); if (!el || !el._P) return; const P = el._P;
  i = Math.max(0, Math.min(P.length - 1, i)); UI.pmSel = i; const p = P[i];
  const v = $("pmc-v"); v.textContent = fmt(p.s); v.style.color = p.s < 0 ? "var(--crit)" : "var(--tx)";
  $("pmc-dt").textContent = (UI.pm === "curva" ? "em " : "") + p.dt;
  const b = $("pmc-b"), d = p.s - p.b;
  if (SR.ex.length && Math.abs(d) > 0.005) { b.className = "pmc-b " + (d < 0 ? "neg" : "pos"); b.textContent = (d < 0 ? "−" : "+") + fmt(Math.abs(d)) + " vs sem simulação"; }
  else { b.className = "pmc-b nul"; b.textContent = SR.ex.length ? "igual sem simulação" : "sem simulação"; }
  if (UI.pm === "curva") {
    const x = el._x(i), y = el._y(p.s), c = $("pmc-cur"), o = $("pmc-dot");
    if (c) { c.setAttribute("x1", x); c.setAttribute("x2", x); } if (o) { o.setAttribute("cx", x); o.setAttribute("cy", y); o.setAttribute("fill", p.s < 0 ? "var(--crit)" : "#b48cff"); }
  } else el.querySelectorAll(".bar").forEach(g => g.style.opacity = +g.dataset.b === i ? "1" : ".45");
}
function pmcPonteiro(ev){
  const el = ev.target.closest("#pmc-chart"); if (!el || !el._idx) return;
  const r = el.getBoundingClientRect(), x = (ev.clientX - r.left) * 360 / r.width;
  pmcSel(el._idx(x));
}
document.addEventListener("pointerdown", ev => { const el = ev.target.closest("#pmc-chart"); if (el) { try { el.setPointerCapture(ev.pointerId); } catch (e) {} pmcPonteiro(ev); } });
document.addEventListener("pointermove", ev => { if (ev.target.closest("#pmc-chart") && (ev.buttons || ev.pointerType === "mouse")) pmcPonteiro(ev); });

/* ---------- calendário inline (sem horário) ---------- */
const pad2 = n => String(n).padStart(2, "0");
const isoDe = d => d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate());
function calHtml(){
  const min = isoHoje(), sel = FORM.data && FORM.data >= min ? FORM.data : min;
  const vm = FORM.calMes || sel.slice(0, 7), [y, m] = vm.split("-").map(Number);
  const ini = new Date(y, m - 1, 1), start = new Date(y, m - 1, 1 - ini.getDay());
  const cel = []; for (let i = 0; i < 42; i++) { const d = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i), s = isoDe(d);
    cel.push(`<button type="button" data-dia="${s}" class="${d.getMonth() !== m - 1 ? "out" : ""} ${s === min ? "hj" : ""} ${s === sel ? "sel" : ""}" ${s < min ? "disabled" : ""} aria-label="${fmtD(d)}" aria-pressed="${s === sel}">${d.getDate()}</button>`); }
  const ds = new Date(+sel.slice(0, 4), +sel.slice(5, 7) - 1, +sel.slice(8));
  return `<div class="cal" id="sf-cal">
    <div class="cal-h"><button type="button" data-cal="-1" aria-label="Mês anterior" ${vm <= min.slice(0, 7) ? "disabled" : ""}>‹</button><b>${rotMesL(vm)}</b><button type="button" data-cal="1" aria-label="Próximo mês">›</button></div>
    <div class="cal-w">${["D","S","T","Q","Q","S","S"].map(x => `<span>${x}</span>`).join("")}</div>
    <div class="cal-g">${cel.join("")}</div>
    <div class="cal-f"><span>${SEM[ds.getDay()]}, <b>${fmtD(ds)}</b></span>${sel !== min ? `<button type="button" data-calhoje>Hoje</button>` : ""}</div>
  </div><input type="hidden" id="sf-data" value="${sel}">`;
}
function renderSimForm(){
  const n = Math.max(1, Math.round(T.parseNum(FORM.parcelas) || 1));
  return `<div class="simbar">Simulação: nada aqui é gravado na planilha. Os itens ficam salvos só neste aparelho até você remover.</div>
<h2>Adicionar movimento</h2>
<div class="card" id="sim-form">
  <div class="seg" data-g="tipo" style="margin-top:0"><button data-v="saida" aria-pressed="${FORM.tipo === "saida"}">Saída</button><button data-v="entrada" aria-pressed="${FORM.tipo === "entrada"}">Entrada</button></div>
  ${FORM.tipo === "saida" ? `<div class="seg" data-g="forma"><button data-v="debito" aria-pressed="${FORM.forma === "debito"}">Débito / Pix / boleto</button><button data-v="cartao" aria-pressed="${FORM.forma === "cartao"}">Cartão</button></div>` : ""}
  <label class="fld"><span>Descrição</span><input id="sf-desc" type="text" placeholder="${FORM.tipo === "entrada" ? "Ex.: freela" : "Ex.: sofá novo"}" autocomplete="off" enterkeyhint="next" value="${esc(FORM.desc)}"></label>
  <div class="row2">
    <label class="fld"><span>${n > 1 && FORM.modo === "parcela" ? "Valor da parcela" : "Valor total"}</span><input id="sf-valor" inputmode="decimal" placeholder="0,00" autocomplete="off" value="${esc(FORM.valor)}"></label>
    <div class="fld"><span>Parcelas</span><div class="step"><button type="button" data-st="-1" aria-label="Menos uma parcela">−</button><input id="sf-parc" inputmode="numeric" value="${n}" aria-label="Parcelas"><button type="button" data-st="1" aria-label="Mais uma parcela">+</button></div></div>
  </div>
  ${n > 1 ? `<div class="seg sm" data-g="modo"><button data-v="total" aria-pressed="${FORM.modo === "total"}">Valor é o total</button><button data-v="parcela" aria-pressed="${FORM.modo === "parcela"}">Valor é a parcela</button></div>` : ""}
  <div class="fld"><span>${FORM.tipo === "saida" && FORM.forma === "cartao" ? "Data da compra" : "Data na conta" + (n > 1 ? " (1ª parcela)" : "")}</span>${calHtml()}</div>
  <div class="prev" id="sf-prev">${previaForm()}</div>
  ${flowBtn("Adicionar à simulação", 'id="sf-add"')}
</div>`;
}
function renderSimResultado(){
  SR = T.simular(D0, SIM);
  const L = SR.linhas;
  const itens = SR.ex.length ? `<h2>Na simulação</h2><div class="card" style="padding:4px 16px">${SR.ex.map((e, i) => `<div class="sim-it"><span class="d">${esc(e.s.desc || (e.s.tipo === "entrada" ? "Entrada" : "Saída"))}</span><span class="m">${descSim(e)}</span><span class="v ${e.s.tipo === "entrada" ? "pos" : "neg"}">${e.s.tipo === "entrada" ? "+" : "−"}${fmt(e.total)}</span><button class="x" data-rm="${i}" aria-label="Remover">×</button></div>`).join("")}</div>
    ${flowBtn("Limpar simulação", 'id="sim-limpa"', "ghost")}` : "";
  const obs = SR.observacoes.length ? `<h2>Impacto</h2><div class="card" style="padding:2px 16px"><ul class="obs">${SR.observacoes.map(o => `<li class="${o.nivel}">${esc(o.txt)}</li>`).join("")}</ul></div>` : `<div class="note" style="margin-top:14px">Adicione um ou mais movimentos para ver o impacto. Abaixo, a projeção atual sem simulação.</div>`;
  const rows = L.map(r => `<div class="mrow"><span class="mm">${rotMes(r.k)}</span>
    <span><span class="lb">Menor saldo</span><span class="vv ${r.minSim && r.minSim.sim < 0 ? "neg" : ""}">${r.minSim ? fmt(r.minSim.sim) : "—"}</span>${SR.ex.length && r.minBase ? `<span class="ar">antes ${fmt(r.minBase.base)}${r.minSim ? " · dia " + r.minSim.d : ""}</span>` : (r.minSim ? `<span class="ar">dia ${r.minSim.d}</span>` : "")}</span>
    <span><span class="lb">Performance</span><span class="vv ${cls(r.perfSim)}">${fmt(r.perfSim)}</span>${SR.ex.length && r.delta ? `<span class="ar">antes ${fmt(r.perf)}</span>` : ""}</span>
    ${r.pctSim != null ? `<span class="pctx">${r.metaPendente > 0 ? "meta " + fmtP(Math.max(0, Math.min(r.metaPendente, r.perfSim)) / r.metaPendente) + " coberta · " : ""}gastos ÷ entradas ${fmtP(r.pctSim)}${r.nivelSim !== "ok" ? (r.nivelSim === "crit" ? " · <b class='neg'>crítico</b>" : " · <b class='wrn'>atenção</b>") : ""}${r.negSim ? " · <b class='neg'>" + r.negSim + " dias negativos</b>" : ""}</span>` : (r.negSim ? `<span class="pctx"><b class='neg'>${r.negSim} dias negativos</b></span>` : "")}</div>`).join("");
  $("sim-out").innerHTML = itens + obs + `
    <h2>Saldo em conta</h2>${pmcHtml()}
    <h2>Mês a mês</h2><div class="card" style="padding:2px 16px">${rows}</div>
    <details><summary>Horizonte simulado (dia a dia)</summary><div style="margin-top:10px">${horizonte(SR, "sim")}</div>${legenda()}</details>`;
  pmcDraw();
}
function renderSim(){
  $("tab-simulacao").innerHTML = renderSimForm() + `<div id="sim-out"></div>`;
  renderSimResultado();
}
function atualizaPrevia(){ const el = $("sf-prev"); if (el) el.textContent = previaForm(); }

/* ---------------- CARTÃO ---------------- */
function renderCartao(){
  const F = R.fat, ult = R.faturasVencidas.slice(-6).reverse();
  $("tab-cartao").innerHTML = `
<h2>Fatura atual</h2>
<div class="cc-stage"><div class="cc" id="cc" role="button" tabindex="0" aria-label="Cartão: toque para virar">
  <div class="face front">
    <div class="row"><span class="nm">${esc(F.cartao.nome)}</span><span class="lbl">crédito</span></div>
    <div class="chip"></div><div class="spacer"></div>
    <div class="lbl">Fatura em aberto</div><div class="amt">${fmt(F.total)}</div>
    <div class="row" style="margin-top:8px"><span class="lbl">Fecha ${fmtD(F.fechamento)}</span><span class="lbl">Vence ${fmtD(F.venc)}</span></div>
  </div>
  <div class="face back"><div class="stripe"></div>
    ${kv("Fixos de cartão", fmt(F.tFixos))}${kv("Parcelas", fmt(F.tParc))}${kv("Avulsos", fmt(F.tAvul))}
    <div class="spacer"></div><div class="lbl" style="text-align:center">Fechamento dia ${F.cartao.fech} (fev. ${F.cartao.fechFev}) · vencimento dia ${F.cartao.venc}</div>
  </div></div></div>
<div class="cc-hint">toque no cartão para ver a composição</div>
<div class="card" style="margin-top:14px"><h3>Fatura de ${rotMesL(F.k)} — acumulado até ${fmtD(R.S.hoje)}</h3>
  ${kv("Fixos de cartão", fmt(F.tFixos))}${kv("Parcelas", fmt(F.tParc))}${kv("Avulsos registrados", fmt(F.tAvul))}${kv("Total", fmt(F.total), "tot")}
  <div class="formula">${fmt(F.tFixos)} + ${fmt(F.tParc)} + ${fmt(F.tAvul)} = ${fmt(F.total)}${F.fechamento >= R.S.hoje ? `<br><span class="mut">Aberta até ${fmtD(F.fechamento)}: ainda entram avulsos. Previsão completa abaixo.</span>` : ""}</div>
  <details><summary>Itens (${F.fixos.length + F.parcelas.length + F.avulsos.length})</summary>
    ${F.fixos.map(x => kv(esc(x.desc) + " <small class='mut'>" + esc(x.nota) + "</small>", fmt(x.valor))).join("")}
    ${F.parcelas.map(x => kv(esc(x.desc) + " <small class='mut'>" + esc(x.nota) + "</small>", fmt(x.valor))).join("")}
    ${F.avulsos.map(l => kv(esc(l.desc) + " <small class='mut'>" + fmtD(l.data) + "</small>", fmt(l.va))).join("")}
  </details></div>
<h2>Previsões para os próximos meses</h2>
<div class="card"><table class="tbl"><thead><tr><th>Fatura</th><th>Certo</th><th>Aprox.</th><th>Estim.</th><th>Total</th></tr></thead>
  <tbody>${R.prevFaturas.map(p => `<tr class="${p.terminam.length ? "fim" : ""}"><td>${rotMes(p.k)}${p.aberta ? " <span class='pill'>aberta</span>" : ""}${p.terminam.map(x => `<span class="tag">última parcela: ${esc(x.desc)} (${x.total}x ${fmt(x.valorParcela)})</span>`).join("")}</td><td data-l="Certo">${fmt(p.T.certo)}</td><td data-l="Aprox.">${fmt(p.T.aprox)}</td><td data-l="Estim.">${fmt(p.T.estim)}</td><td data-l="Total"><b>${fmt(p.T.total)}</b></td></tr>`).join("")}</tbody></table>
<div class="note">Certo = fixos de cartão não variáveis + parcelas e avulsos já registrados. Aproximado = fixos variáveis pelo último valor pago. Estimado = avulso pela média das últimas ${R.m3.base.length} faturas vencidas (${fmt(R.m3.valor)}), descontado o já registrado.</div>
${R.parc.length ? `<h3 style="margin-top:16px">Parcelamentos em andamento</h3>${R.parc.map(p => kv(esc(p.desc) + ` <small class="mut">${p.total}x de ${fmt(p.valorParcela)} · compra ${fmtD(p.data)}</small>`, "termina " + rotMes(p.ultimoMes))).join("")}` : ""}</div>
<h2>Últimas faturas</h2>
<div class="card">${ult.length ? ult.map(f => kv(rotMesL(f.k) + ` <small class="mut">fixos ${fmt(f.fixos)} · parcelas ${fmt(f.parcelas)} · avulso ${fmt(f.avulso)}</small>`, fmt(f.total))).join("") : `<div class="empty">Nenhuma fatura vencida.</div>`}</div>`;
  const cc = $("cc"), vira = () => cc.classList.toggle("flip");
  cc.addEventListener("click", vira); cc.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); vira(); } });
}

/* ---------------- MAIS ---------------- */
const ICO = {
  perf: '<svg viewBox="0 0 24 24"><path d="M4 19V5M4 19h16M8 15l3-4 3 2 5-6"/></svg>',
  eco: '<svg viewBox="0 0 24 24"><path d="M12 3v18M7 8h7a3 3 0 0 1 0 6H8a3 3 0 0 0 0 6h9"/></svg>',
  mov: '<svg viewBox="0 0 24 24"><path d="M4 6h10M4 12h16M4 18h7M17 4l3 2-3 2M20 16l-3 2 3 2"/></svg>',
  sobre: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>',
  ref: '<svg viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6"/></svg>'
};
function renderMais(){
  $("tab-mais").innerHTML = `<h2>Mais</h2><div class="card menu" style="padding:2px 14px">
    <button class="mi" data-go="performance">${ICO.perf}Performance mensal<span class="chev">›</span></button>
    <button class="mi" data-go="economias">${ICO.eco}Economias e reserva<span class="chev">›</span></button>
    <button class="mi" data-go="mov">${ICO.mov}Movimentações e filtros<span class="chev">›</span></button>
    <button class="mi" data-go="sobre">${ICO.sobre}Sobre os dados<span class="chev">›</span></button>
    <button class="mi" id="mi-ref">${ICO.ref}Atualizar dados<span class="chev mut" style="font-size:12px">${esc(R.S.meta.geradoEm || "")}</span></button>
  </div>`;
}
const voltar = `<button class="voltar" data-go="mais">‹ Mais</button>`;
function renderPerformance(){
  const PM = R.porMes, fech = PM.filter(m => !m.aberto), base = fech.length ? fech : PM;
  const melhor = base.reduce((a, b) => b.performance > a.performance ? b : a, base[0]);
  const pior = base.reduce((a, b) => b.performance < a.performance ? b : a, base[0]);
  const media = base.length ? base.reduce((a, b) => a + b.performance, 0) / base.length : 0;
  const maxAbs = Math.max(1, ...PM.map(m => Math.abs(m.performance)));
  const temNeg = PM.some(m => m.performance < 0), temPos = PM.some(m => m.performance > 0);
  const zero = temNeg && temPos ? 50 : (temNeg ? 100 : 0), escala = temNeg && temPos ? 50 : 100;
  $("tab-performance").innerHTML = voltar + `
<h2>Indicadores${fech.length ? " — meses fechados" : ""}</h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);gap:8px">
  <div class="card" style="padding:12px"><div class="mut" style="font-size:11px">Melhor</div><div class="num ${cls(melhor.performance)}" style="font-size:14px">${fmt(melhor.performance)}</div><div class="mut" style="font-size:11px">${rotMes(melhor.k)}</div></div>
  <div class="card" style="padding:12px"><div class="mut" style="font-size:11px">Pior</div><div class="num ${cls(pior.performance)}" style="font-size:14px">${fmt(pior.performance)}</div><div class="mut" style="font-size:11px">${rotMes(pior.k)}</div></div>
  <div class="card" style="padding:12px"><div class="mut" style="font-size:11px">Média</div><div class="num ${cls(media)}" style="font-size:14px">${fmt(media)}</div><div class="mut" style="font-size:11px">${base.length} meses</div></div>
</div>
<h2>Performance mensal</h2>
<div class="card"><div class="bars">${PM.map(m => { const w = escala * Math.abs(m.performance) / maxAbs, left = m.performance >= 0 ? zero : zero - w;
  return `<div class="brow" style="grid-template-columns:52px 1fr 104px"><span class="lab">${rotMes(m.k)}${m.aberto ? "*" : ""}</span>
    <div class="track"><div class="zero" style="left:${zero}%"></div><div class="b ${m.performance >= 0 ? "p" : "n"} ${m.aberto ? "open" : ""}" style="left:${left}%;width:${w}%"></div></div>
    <span class="val ${cls(m.performance)}" style="font-size:12px">${fmt(m.performance)}</span>
    <details><summary>conta aberta</summary><div class="formula">Entradas ${fmt(m.entradas)} − (saídas ${fmt(m.saidas)} + diários ${fmt(m.diarios)} + cartão ${fmt(m.cartao)}${m.aberto ? " + prev. diário " + fmt(m.prevDiario) : ""} = custo de vida ${fmt(m.custoVida)}) − economias ${fmt(m.economias)} = ${fmt(m.performance)}</div></details></div>`; }).join("")}</div>
<div class="note">* mês aberto, com previsão de diário para os dias restantes; fica fora de melhor/pior/média.</div></div>`;
}
function renderEconomias(){
  const A = R.atual, pct = A.economizadoPct;
  const st = pct == null ? ["—", "mut"] : pct < T.FAIXA_MIN ? ["Abaixo da faixa", "neg"] : pct > T.FAIXA_MAX ? ["Acima da faixa", "pos"] : ["Dentro da faixa", "pos"];
  const MAXM = 0.4, posM = v => Math.min(100, 100 * v / MAXM);
  $("tab-economias").innerHTML = voltar + `
<h2>${rotMesL(R.kh)}</h2>
<div class="card"><div class="mut" style="font-size:12px">Economizado no mês</div><div class="big">${fmt(A.economias)}</div>
  ${kv("Reserva acumulada", fmt(R.reservaAcumulada))}
  <div class="formula">Reserva inicial ${fmt(R.reservaInicial)} + economias registradas ${fmt(R.ecoTotal)} = ${fmt(R.reservaAcumulada)}</div></div>
<div class="card" style="margin-top:14px"><div class="mut" style="font-size:12px">Economizado %</div><div class="big ${st[1]}">${fmtP(pct)}</div><div class="${st[1]}" style="font-size:13px;font-weight:700">${st[0]}</div>
  <div class="meter" aria-hidden="true"><div class="band" style="left:${posM(T.FAIXA_MIN)}%;width:${posM(T.FAIXA_MAX) - posM(T.FAIXA_MIN)}%"></div>
    <div class="bar" style="width:${posM(pct || 0)}%;background:${pct != null && pct >= T.FAIXA_MIN ? "var(--ok)" : "var(--crit)"}"></div>
    <div class="mk" style="left:${posM(T.FAIXA_MIN)}%"><i>20%</i></div><div class="mk" style="left:${posM(T.FAIXA_MAX)}%"><i>30%</i></div></div>
  <div class="formula">Economias ${fmt(A.economias)} ÷ entradas fixas ${fmt(A.entradasFixas)} = ${fmtP(pct)} · faixa ideal 20%–30%</div></div>
<h2>Meta mínima do mês</h2>
<div class="card">${kv("Meta (20% das entradas fixas)", fmt(A.meta))}${kv("Economizado", fmt(A.economias))}
  ${kv(A.faltaMeta > 0 ? "Falta para a meta" : "Meta atingida — excedente", A.faltaMeta > 0 ? fmt(A.faltaMeta) : fmt(A.economias - A.meta), "tot")}
  <div class="formula">20% × ${fmt(A.entradasFixas)} = ${fmt(A.meta)} · ${fmt(A.meta)} − ${fmt(A.economias)} = ${fmt(A.meta - A.economias)}</div></div>
<h2>Histórico</h2>
<div class="card">${R.porMes.map(e => kv(rotMesL(e.k) + ` <small class="${e.economizadoPct == null ? "mut" : e.economizadoPct < T.FAIXA_MIN ? "neg" : "pos"}">${fmtP(e.economizadoPct)}</small>`, fmt(e.economias))).join("")}</div>`;
}
function renderMov(){
  const M = UI.mov, meses = R.porMes.map(m => m.k), k = M.k || R.kh, i = Math.max(0, meses.indexOf(k));
  const doMes = R.S.lanc.filter(l => (l.cat === "cartao" ? l.mesVenc : l.mes) === meses[i]);
  const porCat = M.cat === "todas" ? doMes : doMes.filter(l => l.cat === M.cat);
  const subs = [...new Set(porCat.map(l => l.sub).filter(Boolean))].sort();
  const tags = [...new Set(R.S.lanc.flatMap(l => l.tags))].sort();
  const q = (M.q || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const lista = porCat.filter(l => (!M.sub || l.sub === M.sub) && (!M.tag || l.tags.includes(M.tag)) && (!q || (l.desc + " " + l.obs).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().includes(q)))
    .sort((a, b) => (b.data - a.data) || ((+b.id || 0) - (+a.id || 0)));
  const fl = l => l.cat === "entrada" ? l.va : -l.va, tot = lista.reduce((a, l) => a + fl(l), 0);
  let ultData = "";
  $("tab-mov").innerHTML = voltar + `
<div class="mes-sel"><button data-mm="-1" ${i === 0 ? "disabled" : ""} aria-label="Mês anterior">‹</button><b>${rotMes(meses[i])}</b><button data-mm="1" ${i === meses.length - 1 ? "disabled" : ""} aria-label="Próximo mês">›</button></div>
<div class="chips">${["todas","entrada","saida","diario","economia","cartao"].map(c => `<button data-fc="${c}" aria-pressed="${M.cat === c}">${c === "todas" ? "Todas" : NOMECAT[c]}</button>`).join("")}</div>
<div class="row2" style="grid-template-columns:1fr 1fr">
  <label class="fld"><span>Subcategoria</span><select id="f-sub"><option value="">Todas</option>${subs.map(s => `<option ${s === M.sub ? "selected" : ""}>${esc(s)}</option>`).join("")}</select></label>
  ${tags.length ? `<label class="fld"><span>Tag</span><select id="f-tag"><option value="">Todas</option>${tags.map(s => `<option ${s === M.tag ? "selected" : ""}>${esc(s)}</option>`).join("")}</select></label>` : `<label class="fld"><span>Buscar</span><input id="f-q" type="search" placeholder="descrição" value="${esc(M.q)}" enterkeyhint="search"></label>`}
</div>
${tags.length ? `<label class="fld"><span>Buscar</span><input id="f-q" type="search" placeholder="descrição" value="${esc(M.q)}" enterkeyhint="search"></label>` : ""}
<div class="card" style="margin-top:14px;padding:4px 16px">
  <div class="kv tot" style="border-top:0;margin-top:0"><span class="k">${lista.length} ${lista.length === 1 ? "lançamento" : "lançamentos"}</span><span class="num ${cls(tot)}">${tot >= 0 ? "+" : "−"}${fmt(Math.abs(tot))}</span></div>
  ${lista.map(l => { const dt = fmtD(l.data), g = dt !== ultData ? `<div class="dgrp">${dt}</div>` : ""; ultData = dt;
    return g + `<div class="kv" style="align-items:center"><span class="k"><span class="dot" style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${CORCAT[l.cat]};margin-right:8px"></span>${esc(l.desc)}<br><small class="mut" style="margin-left:16px">${NOMECAT[l.cat]} / ${esc(l.sub)}${l.totalParcelas > 1 ? " · " + l.parcela + "/" + l.totalParcelas : ""}${l.cat === "cartao" ? " · vence " + fmtD(l.venc) : ""}${l.tags.length ? " · #" + l.tags.map(esc).join(" #") : ""}</small></span><span class="num ${l.cat === "entrada" ? "pos" : ""}">${fl(l) >= 0 ? "+" : "−"}${fmt(Math.abs(l.va))}</span></div>`; }).join("") || `<div class="empty">Nada com esses filtros.</div>`}
</div>
<div class="note">Cartão aparece no mês do vencimento da fatura, como no cálculo do Cartão do mês. ${tags.length ? "" : "Para filtrar por tags, crie a coluna \"Tags\" na aba Lancamentos (separe por vírgula)."}</div>`;
}
function renderSobre(){
  const a = PB.ancora, m = R.S.meta;
  $("tab-sobre").innerHTML = voltar + `<h2>Sobre os dados</h2><div class="card">
    ${kv("Fonte", esc(m.planilha || "—"))}${kv("Lido em", esc(m.geradoEm || "—"))}${kv("Data de referência", fmtD(R.S.hoje))}${kv("Modo", m.origem === "apps-script" ? "ao vivo (Apps Script)" : "arquivo offline")}
    ${kv("Lançamentos", R.S.lanc.length)}${kv("Fixos ativos", R.S.fixos.filter(f => f.ativo).length)}
    ${kv("Âncora do saldo", a ? esc(a.ref || a.tipo) + " · " + fmtD(a.data) + " · " + fmt(a.real) : "nenhuma")}
  </div>
  <div class="card" style="margin-top:14px"><h3>Como o painel calcula</h3><div class="note" style="margin-top:0;line-height:1.7">
    Saldo em conta: parte da última conciliação "Conta" ou "Saldo inicial" e soma entradas, tira saídas, diários, economias e faturas no dia do vencimento.<br>
    Dias futuros: fixos no dia da cobrança, fatura no dia ${R.fat.cartao.venc}, diário estimado espalhado pelos dias. A meta de economia não é descontada: só economias lançadas na planilha saem do saldo.<br>
    Cores: vermelho abaixo de zero, amarelo abaixo de 10% das entradas fixas (${fmt(PB.folga)}), verde acima.<br>
    Este painel só lê a planilha. Simulações ficam neste aparelho e não são enviadas a lugar nenhum.</div></div>`;
}

/* ---------------- navegação ---------------- */
const SUB_MAIS = ["performance", "economias", "mov", "sobre"];
const ORDEM = ["saldos", "totais", "simulacao", "cartao", "mais", "performance", "economias", "mov", "sobre"];
const SEM_MOV = matchMedia("(prefers-reduced-motion: reduce)").matches;
function mostra(tab){
  const ant = UI.tab; UI.tab = tab;
  document.querySelectorAll("section.tab").forEach(s => { s.classList.toggle("on", s.id === "tab-" + tab); s.classList.remove("in-r", "in-l", "in-u"); });
  const sec = $("tab-" + tab);
  if (sec && ant && ant !== tab && !SEM_MOV) { void sec.offsetWidth;
    sec.classList.add(tab === "mais" && SUB_MAIS.includes(ant) ? "in-l" : ORDEM.indexOf(tab) > ORDEM.indexOf(ant) ? "in-r" : "in-l");
    sec.addEventListener("animationend", () => sec.classList.remove("in-r", "in-l", "in-u"), { once: true }); }
  const navTab = SUB_MAIS.includes(tab) ? "mais" : tab;
  document.querySelectorAll("nav.tabs button").forEach(b => b.setAttribute("aria-selected", b.dataset.tab === navTab ? "true" : "false"));
  window.scrollTo({ top: 0 });
}
document.querySelectorAll("nav.tabs button").forEach(b => b.addEventListener("click", () => mostra(b.dataset.tab)));

document.addEventListener("click", ev => {
  const t = ev.target.closest("button, .cel"); if (!t) return;
  const d = t.dataset;
  if (d.mt) { const m = t.closest(".met"), on = !m.classList.contains("open"); m.classList.toggle("open", on); UI.met[d.mt] = on; t.setAttribute("aria-expanded", on); }
  else if (d.se) { UI.estim = d.se === "1"; PB = projSaldos(D0); renderSaldos(); }
  else if (d.pm) { UI.pm = d.pm; UI.pmSel = null; const c = $("pmc"); if (c) { c.outerHTML = pmcHtml(); pmcDraw(); } }
  else if (d.sv) { UI.saldoVista = d.sv; renderSaldos(); }
  else if (d.sm) { UI.saldoMes = Math.max(0, Math.min(PB.linhas.length - 1, UI.saldoMes + (+d.sm))); renderSaldos(); }
  else if (t.classList.contains("cel")) {
    const i = +d.i, dia = +d.d, inSim = !!t.closest("#tab-simulacao");
    if (inSim) return;
    UI.saldoMes = i; UI.saldoVista = "mes"; UI.irDia = "dia-" + PB.linhas[i].k + "-" + dia; renderSaldos();
  }
  else if (d.tm) { const ms = R.porMes, i = ms.findIndex(m => m.k === (UI.totMes || R.kh)); UI.totMes = ms[Math.max(0, Math.min(ms.length - 1, i + (+d.tm)))].k; renderTotais(); }
  else if (d.mc) { UI.mov = { k: UI.totMes || R.kh, cat: d.mc, sub: "", tag: "", q: "" }; renderMov(); mostra("mov"); }
  else if (d.go) { if (d.go === "mais") mostra("mais"); else mostra(d.go); }
  else if (d.fc) { UI.mov.cat = d.fc; UI.mov.sub = ""; renderMov(); }
  else if (d.mm) { const ms = R.porMes.map(m => m.k), i = ms.indexOf(UI.mov.k || R.kh); UI.mov.k = ms[Math.max(0, Math.min(ms.length - 1, i + (+d.mm)))]; renderMov(); }
  else if (t.id === "mi-ref" || t.id === "btn-ref") atualizar();
  else if (t.closest("#sim-form")) {
    const g = t.closest(".seg") && t.closest(".seg").dataset.g;
    if (d.dia) { FORM.data = d.dia; FORM.calMes = d.dia.slice(0, 7); $("sf-cal").nextElementSibling.remove(); $("sf-cal").outerHTML = calHtml(); atualizaPrevia(); }
    else if (d.cal) { FORM.calMes = T.addM(FORM.calMes || (FORM.data || isoHoje()).slice(0, 7), +d.cal); $("sf-cal").nextElementSibling.remove(); $("sf-cal").outerHTML = calHtml(); }
    else if (d.calhoje != null) { FORM.data = isoHoje(); FORM.calMes = ""; $("sf-cal").nextElementSibling.remove(); $("sf-cal").outerHTML = calHtml(); atualizaPrevia(); }
    else if (g && d.v) { FORM[g] = d.v; renderSim(); }
    else if (d.st) { FORM.parcelas = Math.max(1, Math.min(120, (Math.round(T.parseNum(FORM.parcelas)) || 1) + (+d.st))); renderSim(); }
    else if (t.id === "sf-add") {
      if (!T.parseNum(FORM.valor)) { const p = $("sf-prev"); p.innerHTML = `<span class="erro">Informe um valor maior que zero.</span>`; $("sf-valor").focus(); return; }
      SIM.push({ tipo: FORM.tipo, forma: FORM.tipo === "entrada" ? "debito" : FORM.forma, desc: FORM.desc.trim(), valor: FORM.valor, parcelas: FORM.parcelas, modo: FORM.parcelas > 1 ? FORM.modo : "total", data: FORM.data || isoHoje() });
      salvaSim(); FORM.desc = ""; FORM.valor = ""; FORM.parcelas = 1; FORM.modo = "total";
      renderSim(); setTimeout(() => { const o = $("sim-out"); if (o) o.scrollIntoView({ behavior: "smooth", block: "start" }); }, 40);
    }
  }
  else if (d.rm != null) { SIM.splice(+d.rm, 1); salvaSim(); renderSimResultado(); }
  else if (t.id === "sim-limpa") { SIM = []; salvaSim(); renderSimResultado(); }
});
document.addEventListener("input", ev => {
  const id = ev.target.id;
  if (id === "sf-desc") FORM.desc = ev.target.value;
  else if (id === "sf-valor") { FORM.valor = ev.target.value; atualizaPrevia(); }
  else if (id === "sf-parc") { FORM.parcelas = Math.max(1, Math.min(120, Math.round(T.parseNum(ev.target.value)) || 1)); }
  else if (id === "sf-data") { FORM.data = ev.target.value; atualizaPrevia(); }
  else if (id === "f-q") { UI.mov.q = ev.target.value; clearTimeout(UI.tq); UI.tq = setTimeout(() => { const pos = ev.target.selectionStart; renderMov(); const n = $("f-q"); if (n) { n.focus(); try { n.setSelectionRange(pos, pos); } catch (e) {} } }, 250); }
});
document.addEventListener("change", ev => {
  const id = ev.target.id;
  if (id === "sf-parc") renderSim();
  else if (id === "f-sub") { UI.mov.sub = ev.target.value; renderMov(); }
  else if (id === "f-tag") { UI.mov.tag = ev.target.value; renderMov(); }
});

/* ---------------- render geral + atualização ---------------- */
function render(D){
  D0 = D; R = T.calcular(D); PB = projSaldos(D);
  renderTopo(); renderSaldos(); renderTotais(); renderSim(); renderCartao(); renderMais(); renderPerformance(); renderEconomias(); renderMov(); renderSobre();
  $("rodape").textContent = "Fonte: " + (R.S.meta.planilha || "planilha") + " · lido em " + (R.S.meta.geradoEm || "—") + (R.S.meta.observacao ? " · " + R.S.meta.observacao : "") + " · somente leitura";
  UI.carregadoEm = Date.now();
  mostra(UI.tab);
}
const GAS = typeof google !== "undefined" && google.script && google.script.run;
function atualizar(){
  const b = $("btn-ref"); b.textContent = "↻ Atualizando…"; b.disabled = true;
  const fim = () => { b.textContent = "↻ Atualizar"; b.disabled = false; };
  if (GAS) google.script.run.withSuccessHandler(d => { const y = window.scrollY; render(d); window.scrollTo({ top: y }); fim(); })
    .withFailureHandler(e => { fim(); alert("Não foi possível ler a planilha: " + (e && e.message ? e.message : e)); }).getDados();
  else location.reload();
}
if (GAS) document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && Date.now() - UI.carregadoEm > 60000) atualizar(); });
/* ---------------- flow button: no toque o efeito roda junto com a ação ---------------- */
document.addEventListener("pointerdown", ev => { const b = ev.target.closest(".fbtn"); if (b && ev.pointerType !== "mouse") { b.classList.add("on"); clearTimeout(b._t); } });
["pointerup", "pointercancel"].forEach(tp => document.addEventListener(tp, ev => { const b = ev.target.closest(".fbtn"); if (b) { clearTimeout(b._t); b._t = setTimeout(() => b.classList.remove("on"), 650); } }));

/* ---------------- dock: lupa com mola (40→80px em 150px no original; aqui 48→66px em 110px para caber no celular) ---------------- */
(function(){
  const dock = document.querySelector(".dock"); if (!dock) return;
  const itens = [...dock.querySelectorAll("button.dk")];
  const BASE = 48, MAG = 66, DIST = 110, K = 150, C = 12, M = 0.1, SUB = 8;
  const st = itens.map(() => ({ x: BASE, v: 0, t: BASE }));
  let px = null, raf = 0;
  const aplica = (b, w) => { b.style.width = b.style.height = w.toFixed(2) + "px"; };
  const alvos = () => itens.forEach((b, i) => { if (px == null) { st[i].t = BASE; return; }
    const r = b.getBoundingClientRect(), dd = Math.abs(px - (r.left + r.width / 2)); st[i].t = dd >= DIST ? BASE : BASE + (MAG - BASE) * (1 - dd / DIST); });
  const passo = () => { let vivo = false; const dt = 1 / 60 / SUB;
    st.forEach((s, i) => { for (let k = 0; k < SUB; k++) { const a = (-K * (s.x - s.t) - C * s.v) / M; s.v += a * dt; s.x += s.v * dt; }
      if (Math.abs(s.x - s.t) > 0.05 || Math.abs(s.v) > 0.05) vivo = true; else { s.x = s.t; s.v = 0; } aplica(itens[i], s.x); });
    raf = vivo ? requestAnimationFrame(passo) : 0; };
  const mexe = () => { alvos(); if (SEM_MOV) { st.forEach((s, i) => { s.x = s.t; aplica(itens[i], s.x); }); return; } if (!raf) raf = requestAnimationFrame(passo); };
  const rotulo = alvo => itens.forEach(b => b.classList.toggle("lb-on", b === alvo));
  dock.addEventListener("pointermove", ev => { px = ev.clientX; mexe(); rotulo(document.elementFromPoint(ev.clientX, ev.clientY) && document.elementFromPoint(ev.clientX, ev.clientY).closest("button.dk")); });
  dock.addEventListener("pointerdown", ev => { px = ev.clientX; mexe(); rotulo(ev.target.closest("button.dk")); });
  const solta = ev => { if (ev.pointerType === "mouse" && ev.type !== "pointerleave") return; setTimeout(() => { px = null; mexe(); }, ev.pointerType === "mouse" ? 0 : 180); setTimeout(() => rotulo(null), ev.pointerType === "mouse" ? 0 : 650); };
  ["pointerup", "pointercancel", "pointerleave"].forEach(tp => dock.addEventListener(tp, solta));
})();
render(DADOS);
})();
