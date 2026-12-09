/* ============================================================
   SALDO EM CONTA DIA A DIA + SIMULAÇÃO (só memória, nunca escreve na planilha)
   ============================================================ */
/* fluxo de um lançamento na conta: entrada soma; saída, diário e economia tiram; cartão tira no vencimento */
function fluxoConta(l){ return l.cat === CAT.entrada ? l.va : -l.va; }
function dataConta(l){ return l.cat === CAT.cartao ? l.venc : l.data; }

/* âncora: última conciliação "Saldo inicial" ou "Conta" até hoje */
function ancoraSaldo(S){
  const bases = S.conc.filter(c => (c.tipo === "saldo inicial" || c.tipo === "conta") && c.data && c.data <= S.hoje).sort((a, b) => b.data - a.data);
  return bases.length ? bases[0] : null;
}
/* saldo real ao fim do dia `d` (d ≤ hoje), andando para frente ou para trás a partir da âncora */
function saldoEm(S, anc, d){
  let s = anc.real;
  S.lanc.forEach(l => {
    const dl = dataConta(l); if (!dl || dl > S.hoje) return;
    if (d >= anc.data) { if (dl > anc.data && dl <= d) s += fluxoConta(l); }
    else { if (dl > d && dl <= anc.data) s -= fluxoConta(l); }
  });
  return r2(s);
}
function saldoConta(S){ const a = ancoraSaldo(S); return a ? { base: a, valor: saldoEm(S, a, S.hoje) } : null; }

/* eventos que ainda vão mexer na conta num mês (no mês aberto, só depois de hoje) */
function eventosMes(S, k){
  const kh = mk(S.hoje), nd = diasNoMes(k), ev = [];
  const push = (dia, valor, desc, tipo) => { if (valor) ev.push({ dia: Math.min(nd, Math.max(1, dia)), valor: r2(valor), desc, tipo }); };
  if (k < kh) return ev;
  if (k === kh) {
    const hd = S.hoje.getDate(), amanha = Math.min(nd, hd + 1);
    if (hd >= nd) return ev;
    S.fixos.filter(f => (f.cat === CAT.entrada || f.cat === CAT.saida) && fixoAtivoEm(f, k)).forEach(f => {
      if (S.lanc.some(l => casaFixo(l, f) && l.mes === k)) return;
      const up = f.variavel ? ultimoPago(S, f) : null, v = up ? up.va : f.valor;
      push(Math.max(f.dia || amanha, amanha), f.cat === CAT.entrada ? v : -v, f.desc + (f.dia && f.dia <= hd ? " (atrasado)" : ""), f.variavel ? "aprox" : "certo");
    });
    S.lanc.filter(l => l.cat !== CAT.cartao && l.mes === k && l.data > S.hoje).forEach(l => push(l.data.getDate(), fluxoConta(l), l.desc, "certo"));
    const c = cartaoPrincipal(S);
    if (c.venc > hd) { const p = previsaoMes(S, k); push(c.venc, -p.T.cartao.total, "Fatura " + c.nome, "certo"); }
    const md = mediaDiaria(S);
    for (let d = amanha; d <= nd; d++) push(d, -md, "Diário estimado", "estim");
    return ev;
  }
  const p = previsaoMes(S, k);
  ["entrada", "saida", "cartao", "diario", "economia"].forEach(cat => p.itens[cat].forEach(x => {
    const v = cat === "entrada" ? x.valor : -x.valor;
    if (x.dia === "spread") { for (let d = 1; d <= nd; d++) push(d, v / nd, x.desc, x.tipo); }
    else push(cat === "cartao" ? cartaoPrincipal(S).venc : (x.dia || 1), v, x.desc + (cat === "cartao" ? " (fatura)" : ""), x.tipo);
  }));
  return ev;
}

/* ---------- simulação: expande itens em parcelas datadas ---------- */
function expandeSim(S, sims){
  const c = cartaoPrincipal(S), kh = mk(S.hoje);
  return (sims || []).map(s => {
    const n = Math.min(120, Math.max(1, Math.round(parseNum(s.parcelas) || 1)));
    const v = parseNum(s.valor);
    const total = r2(s.modo === "parcela" ? v * n : v);
    const parc = Math.floor(total / n * 100) / 100, ult = r2(total - parc * (n - 1));
    let d = parseData(s.data) || S.hoje; if (d < S.hoje) d = S.hoje;
    const cartao = s.tipo === "saida" && s.forma === "cartao";
    const v1 = cartao ? vencimentoDe(d, c) : null;
    const k0 = cartao ? mk(v1) : mk(d), dia = cartao ? c.venc : d.getDate();
    const parcelas = [];
    for (let i = 0; i < n; i++) {
      const val = i === n - 1 ? ult : parc, k = addM(k0 < kh ? kh : k0, i);
      parcelas.push({ k, dia: Math.min(dia, diasNoMes(k)), valor: s.tipo === "entrada" ? val : -val, cartao, i: i + 1 });
    }
    return { s, n, total, parcela: r2(parc), ultima: ult, parcelas, cartao, data: d, primeiroVenc: v1, cartaoInfo: c };
  });
}

/* ---------- projeção dia a dia (base e simulada) ---------- */
function simular(D, sims, opts){
  const S = prepara(D), kh = mk(S.hoje), hd = S.hoje.getDate();
  const ex = expandeSim(S, sims);
  let fim = addM(kh, ((opts && opts.meses) || 12) - 1);
  ex.forEach(e => e.parcelas.forEach(p => { if (p.k > fim) fim = p.k; }));
  const teto = addM(kh, 35); if (fim > teto) fim = teto;
  const anc = ancoraSaldo(S), conhecido = !!anc;
  let sB = conhecido ? saldoEm(S, anc, S.hoje) : 0, sS = sB;
  const linhas = [];
  for (let k = kh; k <= fim; k = addM(k, 1)) {
    const nd = diasNoMes(k), [y, m] = k.split("-").map(Number);
    const ev = eventosMes(S, k);
    const evSim = []; ex.forEach(e => e.parcelas.forEach(p => { if (p.k === k) evSim.push({ dia: p.dia, valor: p.valor, desc: (e.s.desc || "Simulado") + (e.n > 1 ? " " + p.i + "/" + e.n : ""), cartao: p.cartao }); }));
    const dias = [];
    for (let d = 1; d <= nd; d++) {
      const evD = ev.filter(x => x.dia === d), simD = evSim.filter(x => x.dia === d);
      let base, sim, real = false;
      if (k === kh && d <= hd) {
        if (conhecido) { base = saldoEm(S, anc, new Date(y, m-1, d)); real = true; }
        else base = d === hd ? 0 : null;
        sim = base;
        if (d === hd && simD.length) { sS = r2(sS + soma(simD, x => x.valor)); sim = sS; }
      } else {
        sB = r2(sB + soma(evD, x => x.valor)); sS = r2(sS + soma(evD, x => x.valor) + soma(simD, x => x.valor));
        base = sB; sim = sS;
      }
      dias.push({ d, base, sim, real, ev: evD.filter(x => x.tipo !== "estim" || x.desc !== "Diário estimado"), evSim: simD });
    }
    const v = dias.filter(x => x.base !== null);
    const mn = key => v.reduce((a, x) => x[key] < a[key] ? x : a, v[0]);
    const r = { k, aberto: k === kh, dias,
      fimBase: dias[nd-1].base, fimSim: dias[nd-1].sim,
      minBase: v.length ? mn("base") : null, minSim: v.length ? mn("sim") : null,
      negBase: v.filter(x => x.base < 0).length, negSim: v.filter(x => x.sim < 0).length,
      delta: soma(evSim, x => x.valor), dCar: soma(evSim.filter(x => x.cartao), x => -x.valor),
      dEnt: soma(evSim.filter(x => x.valor > 0), x => x.valor), dSai: soma(evSim.filter(x => x.valor < 0 && !x.cartao), x => -x.valor) };
    if (k === kh) { const n = mesNumeros(S, k); Object.assign(r, { perf: n.performance, entradasFixas: n.entradasFixas, economia: n.economias }); }
    else {
      const p = previsaoMes(S, k);
      Object.assign(r, { perf: p.saldo, entradas: p.entradas, entradasFixas: p.entradasFixas, gastos: p.gastos, pct: p.pct, nivel: p.nivel, economia: p.T.economia.total, cartao: p.T.cartao.total });
      r.gastosSim = r2(p.gastos + r.dSai + r.dCar); r.entradasSim = r2(p.entradas + r.dEnt);
      r.pctSim = r.entradasSim > 0 ? r.gastosSim / r.entradasSim : (r.gastosSim > 0 ? Infinity : 0);
      r.nivelSim = r.pctSim > ALERTA_CRITICO ? "crit" : (r.pctSim >= ALERTA_ATENCAO ? "warn" : "ok");
      r.cartaoSim = r2(p.T.cartao.total + r.dCar);
    }
    r.perfSim = r2(r.perf + r.delta);
    linhas.push(r);
  }
  return { S, kh, ex, linhas, conhecido, ancora: anc, saldoHoje: conhecido ? saldoEm(S, anc, S.hoje) : null,
    folga: limiarFolga(S), observacoes: observacoes(S, ex, linhas, conhecido) };
}
/* faixa "folga": saldo acima de 10% das entradas fixas mensais = verde */
function limiarFolga(S){
  const ef = S.fixos.filter(f => f.cat === CAT.entrada && f.nat === "fixa" && fixoAtivoEm(f, mk(S.hoje))).reduce((a, f) => a + f.valor, 0);
  return r2(ef * 0.10);
}

function observacoes(S, ex, L, conhecido){
  const out = [], add = (nivel, txt) => out.push({ nivel, txt });
  if (!ex.length) return out;
  const fut = L.filter(r => !r.aberto);
  const dd = (r, x) => String(x.d).padStart(2, "0") + "/" + r.k.slice(5) + "/" + r.k.slice(0, 4);
  const totSai = soma(ex.filter(e => e.s.tipo === "saida"), e => e.total);
  const totEnt = soma(ex.filter(e => e.s.tipo === "entrada"), e => e.total);
  const afet = L.filter(r => r.delta !== 0);
  add("info", "Simulação: " + [totSai ? fmt(totSai) + " em saídas" : "", totEnt ? fmt(totEnt) + " em entradas" : ""].filter(Boolean).join(" e ") +
    (afet.length ? ", de " + rotMes(afet[0].k) + (afet.length > 1 ? " a " + rotMes(afet[afet.length-1].k) : "") + "." : "."));

  // saldo em conta, dia a dia
  const primeiroNeg = (() => { for (const r of L) { const x = r.dias.find(x => x.sim !== null && x.sim < 0 && !(x.base < 0)); if (x) return { r, x }; } return null; })();
  const piorS = L.reduce((a, r) => (r.minSim && (!a || r.minSim.sim < a.x.sim)) ? { r, x: r.minSim } : a, null);
  const piorB = L.reduce((a, r) => (r.minBase && (!a || r.minBase.base < a.x.base)) ? { r, x: r.minBase } : a, null);
  const diasNeg = L.reduce((a, r) => a + r.negSim, 0), diasNegB = L.reduce((a, r) => a + r.negBase, 0);
  if (!conhecido) add("warn", "A planilha não tem conciliação de \"Saldo inicial\" ou \"Conta\": o saldo abaixo parte de zero hoje e mostra só o efeito acumulado.");
  if (primeiroNeg) {
    add("crit", "A conta fica negativa em " + dd(primeiroNeg.r, primeiroNeg.x) + (primeiroNeg.x.ev.length ? " (dia de " + primeiroNeg.x.ev.map(e => e.desc).slice(0, 2).join(", ") + ")" : "") +
      ". São " + diasNeg + " dias no vermelho no período" + (diasNegB ? " (sem a simulação: " + diasNegB + ")" : "") + ". Pior saldo: " + fmt(piorS.x.sim) + " em " + dd(piorS.r, piorS.x) + ".");
    const res = reservaAcumulada(S);
    if (res > 0 && piorS.x.sim < 0) add("warn", "Cobrir o pior dia com a reserva consome " + fmtP(-piorS.x.sim / res) + " dela (" + fmt(-piorS.x.sim) + " de " + fmt(res) + ").");
  } else if (diasNegB) add("warn", "A conta já fica negativa sem a simulação (" + diasNegB + " dias). A simulação não cria dias novos no vermelho; pior saldo vai para " + fmt(piorS.x.sim) + " em " + dd(piorS.r, piorS.x) + " (antes " + fmt(piorB.x.base) + ").");
  else if (piorS) add("ok", "A conta não fica negativa em nenhum dia. Menor saldo: " + fmt(piorS.x.sim) + " em " + dd(piorS.r, piorS.x) + " (antes " + fmt(piorB.x.base) + " em " + dd(piorB.r, piorB.x) + ").");

  // performance
  const viraNeg = L.filter(r => r.perf >= 0 && r.perfSim < 0);
  const minP = L.reduce((a, r) => r.perfSim < a.perfSim ? r : a, L[0]);
  if (viraNeg.length) add("crit", "Performance fica negativa em " + viraNeg.map(r => rotMes(r.k)).join(", ") + ". Pior: " + fmt(minP.perfSim) + " em " + rotMes(minP.k) + " (antes " + fmt(minP.perf) + ").");
  else add(minP.perfSim < 0 ? "warn" : "ok", "Pior performance do período: " + fmt(minP.perfSim) + " em " + rotMes(minP.k) + " (antes " + fmt(minP.perf) + ").");
  const medB = L.reduce((a, r) => a + r.perf, 0) / L.length, medS = L.reduce((a, r) => a + r.perfSim, 0) / L.length;
  add("info", "Performance média em " + L.length + " meses: " + fmt(medB) + " → " + fmt(medS) + ".");

  // alerta 80%
  const piora = fut.filter(r => r.nivelSim !== r.nivel && (r.nivelSim === "crit" || (r.nivelSim === "warn" && r.nivel === "ok")));
  if (piora.length) add(piora.some(r => r.nivelSim === "crit") ? "crit" : "warn", "Gastos ÷ entradas muda de faixa em " + piora.map(r => rotMes(r.k) + " (" + fmtP(r.pct) + " → " + fmtP(r.pctSim) + ")").join(", ") + ".");

  // economia como amortecedor
  const furo = fut.find(r => r.perfSim < 0 && r.perf >= 0);
  if (furo) {
    const falta = -furo.perfSim;
    if (falta <= furo.economia && furo.entradasFixas > 0)
      add("warn", "Em " + rotMes(furo.k) + " o mês só fecha tirando " + fmt(falta) + " dos " + fmt(furo.economia) + " previstos para a reserva. O Economizado % cairia para " + fmtP((furo.economia - falta) / furo.entradasFixas) + ", abaixo da faixa de 20%.");
    else add("crit", "Em " + rotMes(furo.k) + " nem zerar a economia cobre o buraco de " + fmt(falta) + ".");
  }

  // peso das parcelas
  const ef = (fut[0] || L[0]).entradasFixas;
  ex.filter(e => e.s.tipo === "saida" && e.n > 1).forEach(e => {
    if (ef > 0) add(e.parcela / ef > 0.10 ? "warn" : "info", (e.s.desc || "Parcelamento") + ": " + e.n + "x de " + fmt(e.parcela) + " = " + fmtP(e.parcela / ef) + " das entradas fixas até " + rotMes(e.parcelas[e.n-1].k) + ".");
  });
  const exist = parcelamentos(S);
  let pico = null;
  L.forEach(r => {
    const a = exist.filter(p => p.ultimoMes >= r.k).length;
    const b = ex.filter(e => e.cartao && e.n > 1 && e.parcelas.some(p => p.k === r.k)).length;
    if (b && (!pico || a + b > pico.n)) pico = { k: r.k, n: a + b };
  });
  if (pico && pico.n >= 3) add("warn", "Em " + rotMes(pico.k) + " o cartão teria " + pico.n + " parcelamentos rodando ao mesmo tempo.");

  // fatura
  const fv = faturasVencidas(S).slice(-3), comCar = fut.filter(r => r.dCar > 0);
  if (comCar.length && fv.length) {
    const med = soma(fv, f => f.total) / fv.length;
    const mx = comCar.reduce((a, r) => r.cartaoSim > a.cartaoSim ? r : a, comCar[0]);
    add(mx.cartaoSim > med * 1.3 ? "warn" : "info", "Maior fatura simulada: " + fmt(mx.cartaoSim) + " em " + rotMes(mx.k) + " (" + (mx.cartaoSim >= med ? "+" : "") + fmtP(mx.cartaoSim / med - 1) + " sobre a média das últimas " + fv.length + ", " + fmt(med) + ").");
  }

  // corte do cartão
  ex.filter(e => e.cartao).forEach(e => {
    const c = e.cartaoInfo, fc = new Date(e.data.getFullYear(), e.data.getMonth(), e.data.getMonth() === 1 ? c.fechFev : c.fech);
    const nome = e.s.desc || "Compra no cartão";
    if (e.data > fc) add("info", nome + ": comprando depois do fechamento de " + fmtD(fc) + ", a 1ª parcela só vence em " + fmtD(e.primeiroVenc) + ".");
    else { const dep = new Date(fc.getFullYear(), fc.getMonth(), fc.getDate() + 1);
      add("info", nome + ": 1ª parcela vence em " + fmtD(e.primeiroVenc) + ". Comprando a partir de " + fmtD(dep) + " ela passa para " + fmtD(vencimentoDe(dep, c)) + "."); }
  });
  if (ex.some(e => e.s.tipo === "entrada")) add("info", "Entradas simuladas contam como variáveis: não mudam a meta de economia.");
  if (ex.some(e => e.n > 1 && e.s.tipo === "saida")) add("info", "O painel não calcula juros. Se houver juros, simule com o valor total cobrado.");
  return out;
}
function reservaAcumulada(S){
  return r2(soma(S.conc.filter(c => c.tipo === "reserva inicial"), c => c.real) + soma(S.lanc.filter(l => l.cat === CAT.economia && l.data <= S.hoje), l => l.va));
}

