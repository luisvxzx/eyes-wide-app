const T = (function(){

const META_ECON = 0.20, FAIXA_MIN = 0.20, FAIXA_MAX = 0.30, ALERTA_ATENCAO = 0.80, ALERTA_CRITICO = 1.00;

/* ---------- utilitários ---------- */
function parseData(s){
  if (s == null || s === "") return null;
  if (s instanceof Date) return new Date(s.getFullYear(), s.getMonth(), s.getDate());
  s = String(s).trim();
  let m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})/.exec(s);
  if (m) return new Date(+m[3], +m[2]-1, +m[1]);
  m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
  if (m) return new Date(+m[1], +m[2]-1, +m[3]);
  return null;
}
function parseNum(v){
  if (typeof v === "number") return isFinite(v) ? v : 0;
  if (v == null || v === "") return 0;
  let s = String(v).replace(/R\$|\s/g, "");
  if (s.indexOf(",") >= 0) s = s.replace(/\./g, "").replace(",", ".");
  const n = parseFloat(s); return isFinite(n) ? n : 0;
}
const norm = s => String(s == null ? "" : s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/\s+/g, " ").trim();
const sim = v => v === true || v === 1 || /^(s|sim|true|1|x)$/.test(norm(v));
const mk = d => d.getFullYear() + "-" + String(d.getMonth()+1).padStart(2, "0");
const addM = (k, n) => { const [y, m] = k.split("-").map(Number); return mk(new Date(y, m-1+n, 1)); };
/* dia que não existe no mês (31 em abril, 30 em fevereiro) vira o último dia dele, sem pular para o mês seguinte */
const noMes = (y, m, d) => new Date(y, m, Math.min(d, new Date(y, m + 1, 0).getDate()));
const diasNoMes = k => { const [y, m] = k.split("-").map(Number); return new Date(y, m, 0).getDate(); };
const r2 = n => Math.round((n + Number.EPSILON) * 100) / 100;
const soma = (arr, f) => r2(arr.reduce((a, x) => a + (f ? f(x) : x), 0));
const MESES = ["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"];
const MESES_L = ["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"];
const rotMes = k => { const [y, m] = k.split("-").map(Number); return MESES[m-1] + "/" + String(y).slice(2); };
const rotMesL = k => { const [y, m] = k.split("-").map(Number); return MESES_L[m-1] + " " + y; };

const CAT = { entrada:"entrada", saida:"saida", diario:"diario", economia:"economia", cartao:"cartao" };

/* ---------- velocidade: cada conta é feita uma vez só ----------
   `S` (o que prepara() devolve) é uma fotografia dos dados e ninguém a altera depois; por isso o resultado das contas caras pode ser
   guardado junto dela. Quem chama recebe o MESMO objeto: não altere o que estas funções devolvem.
   A fotografia em si só é reaproveitada dentro de T.umaVez(), usado no desenho da tela: fora dele os dados podem ter mudado. */
const GUARDADO = new WeakMap();
function guarda(S, chave, conta){
  let g = GUARDADO.get(S); if (!g) GUARDADO.set(S, g = new Map());
  if (!g.has(chave)) g.set(chave, conta());
  return g.get(chave);
}
let fotos = null;   // Map D → { com, sem } enquanto umaVez() está rodando
function umaVez(f){ if (fotos) return f(); fotos = new Map(); try { return f(); } finally { fotos = null; } }
function prepara(D){
  if (!fotos) return fotografa(D);
  const v = D.semEstimativas === true ? "sem" : "com"; let e = fotos.get(D); if (!e) fotos.set(D, e = {});
  return e[v] || (e[v] = fotografa(D));
}

/* ---------- normalização das abas ---------- */
function fotografa(D){
  const meta = D.meta || {};
  const hoje = parseData(meta.dataReferencia) || (function(){ const n = new Date(); return new Date(n.getFullYear(), n.getMonth(), n.getDate()); })();
  const cartoes = (D.cartoes || []).map(c => ({ nome: c.nome, fech: parseNum(c.fechamento), fechFev: parseNum(c.fechamentoFevereiro) || parseNum(c.fechamento), venc: parseNum(c.vencimento),
    apelidos: String(c.apelidos || "").split(/[,;]/).map(norm).filter(Boolean), cor: c.cor, ultimaFatura: parseNum(c.ultimaFatura) || 0,
    implantado: parseData(c.implantVenc) }));   // modo app: vencimento da fatura detalhada na implantação guiada
  const fixos = (D.fixos || []).map((f, i) => ({
    i, id: f.id, desc: f.descricao, n: norm(f.descricao), valor: parseNum(f.valor), variavel: sim(f.valorVariavel),
    tol: (function(v){ v = parseNum(String(f.tolerancia == null ? "" : f.tolerancia).replace("%", "")); return v > 0 && v < 1 ? v * 100 : v; })(), cat: norm(f.categoria), sub: f.subcategoria, nat: norm(f.natureza),
    dia: parseNum(f.diaCobranca), cartao: f.cartao || "", inicio: parseData(f.inicio), fim: parseData(f.fim),
    mesAnual: parseNum(f.mesAnual) || 0,   // modo app: 1 a 12 = acontece uma vez por ano, só nesse mês (IPVA, matrícula, 13º); 0 = todo mês
    ativo: f.ativo === undefined || f.ativo === "" ? true : sim(f.ativo)
  }));
  /* modo app, várias contas: as que "entram no saldo" (carteira, outro banco) só dividem o saldo total; as separadas (vale-refeição) ficam fora de tudo */
  const contas = D.contas || [], separada = new Set(contas.filter(c => c.separada).map(c => c.id));
  let lanc = (D.lancamentos || []).map(l => {
    const data = parseData(l.data), venc = parseData(l.vencimentoFatura);
    const valor = parseNum(l.valor), sinal = String(l.sinal || "+").trim() === "-" ? -1 : 1;
    const va = (l.valorAssinado === undefined || l.valorAssinado === "" || l.valorAssinado === null) ? r2(valor * sinal) : parseNum(l.valorAssinado);
    return {
      id: l.id, fixoId: l.fixoId, data, mes: data ? mk(data) : null, desc: l.descricao, n: norm(l.descricao), valor, sinal, va,
      cat: norm(l.categoria), sub: l.subcategoria, nat: norm(l.natureza), cartao: l.cartao || "",
      parcela: parseNum(l.parcela), totalParcelas: parseNum(l.totalParcelas), venc, mesVenc: venc ? mk(venc) : null,
      conta: l.conta || "", origem: norm(l.origem), obs: l.observacao || "", tags: String(l.tags || "").split(/[,;]/).map(s => s.trim()).filter(Boolean)
    };
  }).filter(l => l.data);
  const lancSep = lanc.filter(l => separada.has(l.conta)); if (lancSep.length) lanc = lanc.filter(l => !separada.has(l.conta));
  const ajustes = (D.ajustesConta || []).map(a => ({ id: a.id, conta: a.conta, data: parseData(a.data), valor: parseNum(a.valor) })).filter(a => a.data);
  const transf = (D.transferencias || []).map(t => ({ id: t.id, de: t.de || "", para: t.para || "", data: parseData(t.data), valor: parseNum(t.valor) })).filter(t => t.data);
  const conc = (D.conciliacoes || []).map(c => ({ data: parseData(c.data), tipo: norm(c.tipo), ref: c.referencia, real: parseNum(c.valorReal),
    ateId: c.ateId === undefined || c.ateId === null || c.ateId === "" ? null : parseNum(c.ateId), contas: c.contas || {} }));
  vincularFixos(fixos, lanc);
  // cada compra/fixo de cartão pertence a um cartão (pelo nome ou por um apelido da aba Cartoes).
  // Nome desconhecido, ou vazio com mais de um cartão: conta no primeiro cartão e vira aviso "Conferir na planilha".
  const nomes = cartoes.map(c => norm(c.nome)); cartoes.forEach((c, i) => c.n = nomes[i]);
  const qualCartao = nome => { const x = norm(nome);
    const c = x ? (cartoes.find(c => c.n === x) || cartoes.find(c => c.apelidos.includes(x))) : null;
    return c ? [c.n, true] : [nomes[0] || "", !x && cartoes.length <= 1]; };
  lanc.forEach(l => { if (l.cat === CAT.cartao) [l.cartaoN, l.cartaoOk] = qualCartao(l.cartao); });
  fixos.forEach(f => { if (f.cat === CAT.cartao) [f.cartaoN, f.cartaoOk] = qualCartao(f.cartao); });
  // U28 + U5: vencimento de cada compra de cartão pela regra do cartão (fechamento/vencimento).
  // Vazio na planilha → usa a regra (vencCalc). Preenchido → fica como está; a diferença vira aviso em verificacoes().
  const cPadrao = cartoes[0] || { nome: "Cartão", n: "", fech: 29, fechFev: 28, venc: 8 };
  lanc.forEach(l => { if (l.cat !== CAT.cartao) return;
    const c = cartoes.find(x => x.n === l.cartaoN) || cPadrao, v1 = vencimentoDe(l.data, c);
    const p = l.totalParcelas > 1 && l.parcela >= 1 ? l.parcela : 1;
    l.vencRegra = noMes(v1.getFullYear(), v1.getMonth() + p - 1, c.venc);
    if (!l.venc) { l.venc = l.vencRegra; l.mesVenc = mk(l.venc); l.vencCalc = true; }
  });
  // modo app: pagamentos de fatura apontados antes do vencimento. O que foi pago sai da conta na data do pagamento;
  // `abat` é a parte de cada compra já coberta por eles, que não sai de novo no vencimento.
  const pagos = (D.pagamentosFatura || []).map(p => ({ id: p.id, cartaoN: qualCartao(p.cartao)[0], k: p.mes, data: parseData(p.data), valor: parseNum(p.valor), noSaldo: !!p.noSaldo }))
    .filter(p => p.data && p.data <= hoje && p.valor > 0).sort((a, b) => a.data - b.data || a.id - b.id);
  const cobre = new Map(); pagos.forEach(p => { const g = p.cartaoN + "|" + p.k; cobre.set(g, r2((cobre.get(g) || 0) + p.valor)); });
  if (cobre.size) lanc.forEach(l => { const g = l.cartaoN + "|" + l.mesVenc, resta = l.cat === CAT.cartao && l.va > 0 ? cobre.get(g) || 0 : 0;
    if (resta > 0) { l.abat = Math.min(resta, l.va); cobre.set(g, r2(resta - l.abat)); } });
  // meta de economia e faixa ideal: vêm da aba Configuracoes (se existir); padrão do método = 20% e 20–30%
  const cfg = D.config || {}, pc = v => { v = parseNum(String(v == null ? "" : v).replace("%", "")); return v > 0 && v < 1 ? v : (v >= 1 && v < 100 ? v / 100 : null); };
  const semMeta = !!cfg.semMeta;   // modo app: a pessoa escolheu não ter meta de economia agora
  const metaEcon = semMeta ? 0 : (pc(cfg.metaEconomia) || META_ECON), faixaMax = Math.max(metaEcon, pc(cfg.faixaMaxima) || Math.max(FAIXA_MAX, metaEcon + 0.10));
  // modo app (sem planilha): data de início do uso e "sementes" informadas no onboarding, até o app aprender com os lançamentos
  const app = cfg.inicioApp ? parseData(cfg.inicioApp) : null, diarioSemente = (parseNum(cfg.diarioMensal) || 0) / 30;
  const semEstim = D.semEstimativas === true;   // chave global (Mais › Inclusão de estimativas): desligada = só fixo e lançado
  const dispensadas = new Set(D.contasDispensadas || []);   // modo app: contas de meses anteriores que a pessoa dispensou ("id do fixo|mês")
  return { meta, hoje, cartoes, fixos, lanc, lancSep, contas, separada, ajustes, transf, conc, pagos, dispensadas, metaEcon, faixaMax, app, diarioSemente, semMeta, semEstim };
}

/* ---------- regras do cartão ---------- */
function cartaoDe(S, nome){ return S.cartoes.find(c => norm(c.nome) === norm(nome)) || S.cartoes[0] || { nome:"Cartão", fech:29, fechFev:28, venc:8 }; }
/* Regra de corte: compra até o fechamento entra na fatura daquele fechamento.
   A fatura vence no mesmo mês do fechamento quando o dia de vencimento vem depois do fechamento
   (ex.: fecha 3, vence 12); senão vence no mês seguinte (ex.: Caixa, fecha 29, vence 8). */
const fechDoMes = (c, m) => m === 1 ? c.fechFev : c.fech;   // m = 0..11
function vencimentoDe(d, c){
  const cm = d.getDate() <= fechDoMes(c, d.getMonth()) ? 0 : 1;              // mês do fechamento (0 = este, 1 = próximo)
  const fm = new Date(d.getFullYear(), d.getMonth() + cm, 1).getMonth();
  const add = cm + (c.venc > fechDoMes(c, fm) ? 0 : 1);
  return noMes(d.getFullYear(), d.getMonth() + add, c.venc);
}
function fechamentoDaFatura(mesVenc, c){ // data de fechamento da fatura que vence em mesVenc
  const [y, m] = mesVenc.split("-").map(Number);
  if (c.venc > fechDoMes(c, m - 1)) return noMes(y, m - 1, fechDoMes(c, m - 1));
  const k = addM(mesVenc, -1), [y2, m2] = k.split("-").map(Number);
  return noMes(y2, m2 - 1, fechDoMes(c, m2 - 1));
}

/* ---------- fixos ---------- */
function fixoAtivoEm(f, k){
  if (!f.ativo) return false;
  if (f.inicio && mk(f.inicio) > k) return false;
  if (f.fim && mk(f.fim) < k) return false;
  if (f.mesAnual && +k.slice(5) !== f.mesAnual) return false;
  return true;
}
/* Vínculo lançamento → fixo (cada lançamento pertence a no máximo UM fixo):
   0) modo app: o lançamento guarda o id do fixo (continua ligado mesmo se a conta mudar de nome);
   1) a descrição do lançamento contém a do fixo; havendo mais de um, vale o nome mais longo;
   2) plano B pela primeira palavra ("Salário outubro" → "Salário base"), só se:
      - um único fixo da categoria começa com essa palavra,
      - o lançamento tem Origem "Fixo" OU valor dentro da tolerância do fixo (mínimo 5%),
      - o fixo ainda não tem lançamento naquele mês (vale o valor mais próximo). */
function vincularFixos(fixos, lanc){
  const p1 = s => s.split(" ")[0];
  const mes = l => l.cat === "cartao" ? l.mesVenc : l.mes;
  const ocupado = new Set();
  lanc.forEach(l => {
    if (l.origem === "estorno") { l.fixo = null; return; }   // modo app: devolução de uma compra, mesmo com o nome de uma conta fixa
    const porId = l.fixoId ? fixos.find(f => f.id === l.fixoId && f.cat === l.cat) : null;
    if (porId) { l.fixo = porId; ocupado.add(porId.i + "|" + mes(l)); return; }
    const fs = fixos.filter(f => f.cat === l.cat && f.n && l.n.indexOf(f.n) >= 0).sort((a, b) => b.n.length - a.n.length);
    l.fixo = fs[0] || null;
    if (l.fixo) ocupado.add(l.fixo.i + "|" + mes(l));
  });
  const cand = [];
  lanc.forEach(l => {
    if (l.fixo || !l.n || l.origem === "estorno") return;
    const fs = fixos.filter(f => f.cat === l.cat && f.n && p1(f.n) === p1(l.n));
    if (fs.length !== 1) return;
    const f = fs[0], ref = f.valor, tol = Math.max(f.tol || 0, 5) / 100;
    const dist = ref > 0 ? Math.abs(l.va - ref) / ref : 1;
    if (l.origem !== "fixo" && !(ref > 0 && dist <= tol)) return;
    cand.push({ l, f, dist });
  });
  cand.sort((a, b) => a.dist - b.dist).forEach(c => {
    const k = c.f.i + "|" + mes(c.l);
    if (!ocupado.has(k)) { ocupado.add(k); c.l.fixo = c.f; }
  });
}
const casaFixo = (l, f) => l.fixo === f;
const mesDo = l => l.cat === CAT.cartao ? l.mesVenc : l.mes;
function fixoDoLanc(S, l){ return l.fixo || null; }
function ultimoPago(S, f){
  const pagos = S.lanc.filter(l => casaFixo(l, f) && l.data <= S.hoje && l.va > 0).sort((a, b) => b.data - a.data);
  return pagos.length ? pagos[0] : null;
}

/* modo app: contas e rendas fixas que já venceram e ninguém confirmou. As de meses anteriores continuam valendo até confirmar ou
   dispensar, desde que tenham vencido do último saldo informado em diante (o que venceu antes já está dentro daquele saldo). */
function contasPendentes(S){
  if (!S.app) return [];
  const kh = mk(S.hoje), anc = ancoraSaldo(S), out = [];
  S.fixos.filter(f => (f.cat === CAT.entrada || f.cat === CAT.saida) && f.dia).forEach(f => {
    const pagos = new Set(S.lanc.filter(l => casaFixo(l, f)).map(l => l.mes));
    for (let k = anc ? mk(anc.data) : kh; k <= kh; k = addM(k, 1)) {
      if (!fixoAtivoEm(f, k) || pagos.has(k)) continue;
      const [y, m] = k.split("-").map(Number), venc = noMes(y, m - 1, f.dia);
      if (venc > S.hoje || (k < kh && (venc < anc.data || S.dispensadas.has(f.id + "|" + k)))) continue;
      const up = f.variavel ? ultimoPago(S, f) : null;
      out.push({ f, k, venc, anterior: k < kh, valor: up ? up.va : f.valor });
    }
  });
  return out.sort((a, b) => a.venc - b.venc);
}

/* modo app: o que vence ou fecha de hoje até daqui a "dias", para os lembretes do celular. Conta já paga e fatura zerada ou quitada ficam de fora. */
function vencimentos(S, dias){
  if (!S.app) return [];
  const out = [], h = S.hoje;
  for (let i = 0; i <= dias; i++) {
    const d = new Date(h.getFullYear(), h.getMonth(), h.getDate() + i), k = mk(d), noDia = v => +noMes(d.getFullYear(), d.getMonth(), v) === +d;
    S.fixos.filter(f => f.cat === CAT.saida && f.dia && noDia(f.dia) && fixoAtivoEm(f, k) && !S.lanc.some(l => casaFixo(l, f) && l.mes === k)).forEach(f => out.push({ d, tipo: "conta", nome: f.desc }));
    S.cartoes.forEach(c => {
      if (d.getDate() === fechDoMes(c, d.getMonth())) out.push({ d, tipo: "fecha", nome: c.nome });
      if (!noDia(c.venc)) return;
      const ls = S.lanc.filter(l => l.cat === CAT.cartao && l.cartaoN === c.n && l.mesVenc === k), fx = S.fixos.filter(f => f.cat === CAT.cartao && f.cartaoN === c.n && fixoAtivoEm(f, k) && !ls.some(l => casaFixo(l, f)));
      if (r2(soma(ls, l => l.va) + soma(fx, f => f.valor) - totalPago(S, k, c)) > 0) out.push({ d, tipo: "fatura", nome: c.nome });
    });
  }
  return out;
}

/* ---------- números de um mês (seção 2) ---------- */
function mesNumeros(S, k){ return guarda(S, "mesNumeros|" + k, () => mesNumerosConta(S, k)); }
function mesNumerosConta(S, k){
  const L = S.lanc;
  const doMes = c => L.filter(l => l.cat === c && l.mes === k);
  const entradasL = doMes(CAT.entrada);
  const r = {
    k,
    entradas: soma(entradasL, l => l.va),
    entradasFixas: soma(entradasL.filter(l => l.nat === "fixa"), l => l.va),
    saidas: soma(doMes(CAT.saida), l => l.va),
    diarios: soma(doMes(CAT.diario), l => l.va),
    cartao: soma(L.filter(l => l.cat === CAT.cartao && l.mesVenc === k), l => l.va),
    economias: soma(doMes(CAT.economia), l => l.va),
  };
  const kHoje = mk(S.hoje);
  r.aberto = (k === kHoje);
  r.diasRestantes = r.aberto ? diasNoMes(k) - S.hoje.getDate() : 0;
  r.mediaDiaria = mediaDiaria(S);
  r.prevDiario = r.aberto && !S.semEstim ? r2(r.mediaDiaria * r.diasRestantes) : 0;
  // modo app: no mês aberto, fixos que ainda não aconteceram também contam (quem usa o app não lança fixo antes da hora)
  r.saidasPrev = 0; r.entradasPrev = 0;
  if (S.app && r.aberto) S.fixos.filter(f => (f.cat === CAT.entrada || f.cat === CAT.saida) && fixoAtivoEm(f, k) && !L.some(l => casaFixo(l, f) && l.mes === k)).forEach(f => {
    const up = f.variavel ? ultimoPago(S, f) : null, v = up ? up.va : f.valor;
    if (f.cat === CAT.entrada) { r.entradasPrev = r2(r.entradasPrev + v); if (f.nat === "fixa") r.entradasFixas = r2(r.entradasFixas + v); } else r.saidasPrev = r2(r.saidasPrev + v);
  });
  // modo app: fixo de cartão nunca vira lançamento; os da fatura que vence no mês aberto entram como já entram no Cartão e na Previsão
  r.cartaoPrev = 0;
  if (S.app && r.aberto) fixosCartaoSemLanc(S, k).forEach(x => { r.cartaoPrev = r2(r.cartaoPrev + x.v); });
  r.cartao = r2(r.cartao + r.cartaoPrev);
  r.custoVida = r2(r.saidas + r.saidasPrev + r.diarios + r.cartao + r.prevDiario);
  r.performance = r2(r.entradas + r.entradasPrev - (r.custoVida + r.economias));
  r.economizadoPct = r.entradasFixas > 0 ? r.economias / r.entradasFixas : null;
  r.meta = r2(r.entradasFixas * S.metaEcon);
  r.faltaMeta = r2(Math.max(0, r.meta - r.economias));
  return r;
}

/* fixos de cartão ativos no mês k sem lançamento na fatura que vence em k (valor variável: o último pago, como na Previsão) */
function fixosCartaoSemLanc(S, k){
  return S.fixos.filter(f => f.cat === CAT.cartao && fixoAtivoEm(f, k) && !S.lanc.some(l => casaFixo(l, f) && l.mesVenc === k))
    .map(f => { const up = f.variavel ? ultimoPago(S, f) : null; return { f, v: up ? up.va : f.valor }; });
}
/* itens de um mês já vivido ou em aberto, com os mesmos totais de mesNumeros (tela Previsão do app) */
function mesItens(S, k){
  const n = mesNumeros(S, k), it = { entrada: [], saida: [], cartao: [], diario: [], economia: [] };
  S.lanc.forEach(l => { const mk_ = l.cat === CAT.cartao ? l.mesVenc : l.mes; if (mk_ !== k || !it[l.cat]) return;
    const nota = l.cat === CAT.cartao ? (l.totalParcelas > 1 ? "parcela " + l.parcela + "/" + l.totalParcelas : "compra de " + fmtD(l.data))
      : fmtD(l.data) + (l.data > S.hoje ? " · agendado" : "");
    it[l.cat].push({ tipo: "certo", desc: l.desc, valor: l.va, nota, cartao: l.cartaoN, fixo: !!l.fixo, nat: l.nat, lancado: true }); });
  if (S.app && n.aberto) S.fixos.filter(f => (f.cat === CAT.entrada || f.cat === CAT.saida) && fixoAtivoEm(f, k) && !S.lanc.some(l => casaFixo(l, f) && l.mes === k)).forEach(f => {
    const up = f.variavel ? ultimoPago(S, f) : null, v = up ? up.va : f.valor;
    it[f.cat].push({ tipo: f.variavel ? "aprox" : "certo", desc: f.desc, valor: v, nota: (f.cat === CAT.entrada ? "a receber" : "a vencer") + (f.dia ? " dia " + f.dia : "") + (f.variavel ? " · pelo último valor pago" : ""), fixo: true, nat: f.nat, lancado: false }); });
  if (S.app && n.aberto) fixosCartaoSemLanc(S, k).forEach(({ f, v }) => it.cartao.push({ tipo: "certo", desc: f.desc, valor: v, nota: "fixo do cartão", cartao: f.cartaoN, fixo: true, lancado: false }));
  if (n.prevDiario > 0) it.diario.push({ tipo: "estim", desc: "Restante do mês", valor: n.prevDiario, nota: "média " + fmt(n.mediaDiaria) + "/dia × " + n.diasRestantes + (n.diasRestantes === 1 ? " dia" : " dias"), lancado: false });
  return { k, n, itens: it };
}
function mesesComDados(S){
  const ks = new Set();
  S.lanc.forEach(l => { if (l.cat === CAT.cartao) { if (l.mesVenc) ks.add(l.mesVenc); } else ks.add(l.mes); });
  return [...ks].sort();
}
function mesesFechados(S){
  const kh = mk(S.hoje); const todos = mesesComDados(S).filter(k => k <= kh);
  if (!todos.length) return [];
  const out = []; for (let k = todos[0]; k < kh; k = addM(k, 1)) out.push(k);
  return out;
}
/* teto para compra pontual grande: só dentro das médias que estimam (diário e avulso do cartão), cada lançamento contribui com
   no máximo 5 × a mediana dos lançamentos do conjunto; o excedente fica fora só da média (o valor lançado não muda em lugar nenhum).
   Referência: a mediana, com 5 ou mais lançamentos acima de zero; senão a reserva (semente diária no diário); sem as duas, sem teto.
   Lançamentos de onboarding e implantação são totais agregados (não compras): entram inteiros e não contam para a mediana. */
const TETO_X = 5, TETO_MIN = 5;
function mediana(vs){ const a = vs.slice().sort((x, y) => x - y), n = a.length; return n % 2 ? a[(n - 1) / 2] : (a[n / 2 - 1] + a[n / 2]) / 2; }
function somaComTeto(ls, reserva){
  const ind = new Set(ls.filter(l => l.origem !== "onboarding" && l.origem !== "implantacao")), pos = [...ind].map(l => l.va).filter(v => v > 0);
  const m = pos.length >= TETO_MIN ? mediana(pos) : 0, ref = m > 0 ? m : (reserva || 0);
  if (!(ref > 0)) return soma(ls, l => l.va);
  return soma(ls, l => ind.has(l) ? Math.min(l.va, TETO_X * ref) : l.va);
}
/* modo app: a semente (gasto mensal declarado ÷ 30) vale no começo e perde peso dia a dia até sumir em 45 dias.
   Regra assimétrica: gastando MAIS que o declarado (com 7+ dias de uso), a média real vale na hora;
   gastando menos, a estimativa desce devagar. Média real = diários desde o início (janela de até 90 dias). */
/* leitura do aprendizado do dia a dia (para a tela de Estimativas mostrar o método; a conta é a de mediaDiariaApp) */
function diarioApp(S){
  // dias inteiros de uso: do dia do início até ontem (hoje ainda está em andamento e entraria pela metade)
  const dia = 864e5, N = Math.max(0, Math.round((S.hoje - S.app) / dia)), jan = Math.min(N, 90);
  const desde = new Date(S.hoje.getTime() - jan * dia);
  const s = S.diarioSemente;
  const obs = jan >= 1 ? somaComTeto(S.lanc.filter(l => l.cat === CAT.diario && l.data >= desde && l.data < S.hoje && l.origem !== "onboarding"), s) / jan : 0;
  if (!s || N >= 45 || (N >= 7 && obs > s)) return { valor: obs, dias: N, janela: jan, obs, semente: s, pesoSemente: 0, subiu: !!s && N < 45 && obs > s };
  const w = 1 - N / 45; return { valor: w * s + (1 - w) * obs, dias: N, janela: jan, obs, semente: s, pesoSemente: w, subiu: false };
}
function mediaDiariaApp(S){ return diarioApp(S).valor; }
function mediaDiaria(S){ return guarda(S, "mediaDiaria", () => mediaDiariaConta(S)); }
function mediaDiariaConta(S){
  if (S.app) return mediaDiariaApp(S);
  // média histórica = Diários dos meses fechados ÷ dias desses meses (meses sem diário entram com zero)
  const ks = mesesFechados(S).filter(k => S.lanc.some(l => l.mes === k && l.cat !== CAT.cartao));
  if (ks.length){
    const tot = somaComTeto(S.lanc.filter(l => l.cat === CAT.diario && ks.includes(l.mes)), S.diarioSemente);
    const dias = ks.reduce((a, k) => a + diasNoMes(k), 0);
    return dias ? tot / dias : 0;
  }
  const kh = mk(S.hoje);
  const tot = somaComTeto(S.lanc.filter(l => l.cat === CAT.diario && l.mes === kh), S.diarioSemente);
  return S.hoje.getDate() ? tot / S.hoje.getDate() : 0;
}

/* ---------- faturas ---------- */
function eAvulso(S, l){ return l.cat === CAT.cartao && !(l.totalParcelas > 1) && !fixoDoLanc(S, l); }
/* pagamentos antecipados da fatura que vence em k (de um cartão, ou de todos os que a visão enxerga) */
const pagosDe = (S, k, c) => S.pagos.filter(p => p.k === k && (!c || p.cartaoN === c.n));
const totalPago = (S, k, c) => soma(pagosDe(S, k, c), p => p.valor);
const ORIG_FIXO_CARTAO = "fixo cartao";   // fixo de cartão que o próprio app lançou no vencimento da fatura
function faturaDe(S, k){
  const ls = S.lanc.filter(l => l.cat === CAT.cartao && l.mesVenc === k);
  return { k, pagos: pagosDe(S, k), total: soma(ls, l => l.va), avulso: soma(ls.filter(l => eAvulso(S, l)), l => l.va),
    parcelas: soma(ls.filter(l => l.totalParcelas > 1), l => l.va), fixos: soma(ls.filter(l => fixoDoLanc(S, l)), l => l.va), n: ls.length,
    soFixo: ls.length > 0 && ls.every(l => l.origem === ORIG_FIXO_CARTAO) };   // só fixos que o app lançou sozinho: não diz nada sobre as compras avulsas
}
function faturasVencidas(S){ return guarda(S, "faturasVencidas", () => faturasVencidasConta(S)); }
function faturasVencidasConta(S){
  const ks = [...new Set(S.lanc.filter(l => l.cat === CAT.cartao && l.venc && l.venc <= S.hoje).map(l => l.mesVenc))].sort();
  return ks.map(k => faturaDe(S, k));
}
/* uma fatura já vencida cujo período inteiro (do fechamento anterior em diante) aconteceu depois do início do uso do app */
function faturaInteiraNoApp(S, c){ return guarda(S, "faturaInteira|" + S.cartoes.indexOf(c), () => faturaInteiraNoAppConta(S, c)); }
function faturaInteiraNoAppConta(S, c){
  if (c.implantado) return true;   // a última fatura foi detalhada na implantação guiada: já é uma fatura inteira
  return faturasVencidas(S).some(f => { if (f.soFixo) return false; const fe = fechamentoDaFatura(f.k, c), ant = fechamentoDaFatura(addM(f.k, -1), c); return ant >= S.app && fe <= S.hoje; });
}
function mediaAvulso3(S){ return guarda(S, "mediaAvulso3", () => mediaAvulso3Conta(S)); }
function mediaAvulso3Conta(S){
  // modo app: só faturas cujo período inteiro aconteceu depois do início do uso (a primeira tem só parte das compras e puxaria a média para baixo)
  // a fatura detalhada na implantação guiada também vale (mesmo que ainda não tenha vencido)
  const c = S.app ? cartaoPrincipal(S) : null, ki = c && c.implantado ? mk(c.implantado) : null;
  let fv = faturasVencidas(S).filter(f => !f.soFixo).filter(f => !c || f.k === ki || fechamentoDaFatura(addM(f.k, -1), c) >= S.app);
  if (ki && !fv.some(f => f.k === ki)) { const fi = faturaDe(S, ki); if (fi.n) fv = fv.concat([fi]).sort((a, b) => a.k.localeCompare(b.k)); }
  fv = fv.slice(-3);
  const ls = S.lanc.filter(l => eAvulso(S, l) && fv.some(f => f.k === l.mesVenc));
  return { valor: fv.length ? r2(somaComTeto(ls, 0) / fv.length) : 0, base: fv };
}
function cartaoPor(S, n){ return S.cartoes.find(c => c.n === n) || cartaoPrincipal(S); }
/* visão de um cartão só: as mesmas funções de fatura passam a enxergar apenas as compras e fixos dele */
function porCartao(S, c){ return guarda(S, "porCartao|" + S.cartoes.indexOf(c), () => porCartaoConta(S, c)); }
function porCartaoConta(S, c){
  return Object.assign({}, S, { cartoes: [c], pagos: S.pagos.filter(p => p.cartaoN === c.n), lanc: S.lanc.filter(l => l.cat !== CAT.cartao || l.cartaoN === c.n), fixos: S.fixos.filter(f => f.cat !== CAT.cartao || f.cartaoN === c.n) });
}
function cartaoPrincipal(S){ return S.cartoes[0] || { nome: "Cartão", fech: 29, fechFev: 28, venc: 8 }; }
function mesFaturaAberta(S){ return mk(vencimentoDe(S.hoje, cartaoPrincipal(S))); }

function faturaAtual(S){
  const c = cartaoPrincipal(S), k = mesFaturaAberta(S);
  const ls = S.lanc.filter(l => l.cat === CAT.cartao && l.mesVenc === k);
  const fixosItens = [];
  S.fixos.filter(f => f.cat === CAT.cartao && fixoAtivoEm(f, k)).forEach(f => {
    const lf = ls.filter(l => casaFixo(l, f));
    if (lf.length) fixosItens.push({ desc: f.desc, valor: soma(lf, l => l.va), nota: "lançado" });
    else { const up = f.variavel ? ultimoPago(S, f) : null;
      fixosItens.push({ desc: f.desc, valor: up ? up.va : f.valor, nota: f.variavel ? (up ? "último pago" : "valor de referência") : "fixo do mês, ainda sem lançamento" }); }
  });
  const parc = ls.filter(l => l.totalParcelas > 1).map(l => ({ desc: l.desc, valor: l.va, nota: "parcela " + l.parcela + "/" + l.totalParcelas, data: l.data }));
  const avul = ls.filter(l => eAvulso(S, l)).sort((a, b) => b.data - a.data);
  const r = { k, venc: noMes(+k.slice(0,4), +k.slice(5)-1, c.venc), fechamento: fechamentoDaFatura(k, c), cartao: c,
    fixos: fixosItens, parcelas: parc, avulsos: avul,
    tFixos: soma(fixosItens, x => x.valor), tParc: soma(parc, x => x.valor), tAvul: soma(avul, l => l.va) };
  r.total = r2(r.tFixos + r.tParc + r.tAvul);
  r.pagos = pagosDe(S, k); r.pago = totalPago(S, k); r.falta = r2(Math.max(0, r.total - r.pago));
  return r;
}

/* ---------- previsão de um mês: CERTO / APROXIMADO / ESTIMADO ---------- */
function previsaoMes(S, k){ return guarda(S, "previsaoMes|" + k, () => previsaoMesConta(S, k)); }
function previsaoMesConta(S, k){
  const it = { entrada: [], saida: [], cartao: [], diario: [], economia: [] };
  const add = (cat, tipo, desc, valor, nota, extra) => it[cat].push(Object.assign({ tipo, desc, valor: r2(valor), nota: nota || "" }, extra || {}));
  const usados = new Set();

  // fixos (Entrada, Saída, Cartão) respeitando Início/Fim/Ativo e Valor variável
  S.fixos.filter(f => [CAT.entrada, CAT.saida, CAT.cartao].includes(f.cat) && fixoAtivoEm(f, k)).forEach(f => {
    const lf = S.lanc.filter(l => casaFixo(l, f) && mesDo(l) === k);
    lf.forEach(l => usados.add(l));
    const extra = { nat: f.nat, fixo: true, dia: f.cat === CAT.cartao ? cartaoPor(S, f.cartaoN).venc : (lf.length ? lf[0].data.getDate() : (f.dia || 1)), cartao: f.cartaoN };
    if (lf.length) add(f.cat, "certo", f.desc, soma(lf, l => l.va), "já lançado", extra);
    else if (!f.variavel) add(f.cat, "certo", f.desc, f.valor, "fixo", extra);
    else { const up = ultimoPago(S, f);
      // gasto no cartão nunca é variável: mesmo marcado como variável, entra como certo
      add(f.cat, f.cat === CAT.cartao ? "certo" : "aprox", f.desc, up ? up.va : f.valor, up ? "último pago em " + fmtD(up.data) : "sem pagamento anterior — valor de referência", extra); }
  });

  // lançamentos já registrados no mês que não são fixos
  S.lanc.filter(l => !usados.has(l) && mesDo(l) === k).forEach(l => {
    const D0 = { dia: l.cat === CAT.cartao ? (l.venc ? l.venc.getDate() : cartaoPor(S, l.cartaoN).venc) : l.data.getDate(), data: l.data, cartao: l.cartaoN };
    if (l.cat === CAT.entrada) add("entrada", "certo", l.desc, l.va, "já lançado", Object.assign({ nat: l.nat }, D0));
    else if (l.cat === CAT.saida) add("saida", "certo", l.desc, l.va, "já lançado", D0);
    else if (l.cat === CAT.cartao && l.totalParcelas > 1) add("cartao", "certo", l.desc, l.va, "parcela " + l.parcela + "/" + l.totalParcelas, Object.assign({ parcela: l.parcela, totalParcelas: l.totalParcelas }, D0));
    else if (l.cat === CAT.cartao) add("cartao", "certo", l.desc, l.va, "avulso já registrado", Object.assign({ avulso: true }, D0));
    else if (l.cat === CAT.diario) add("diario", "certo", l.desc, l.va, "já lançado", D0);
    else if (l.cat === CAT.economia) add("economia", "certo", l.desc, l.va, "já lançado", D0);
  });

  // ESTIMADO — cartão avulso: média do avulso das últimas 3 faturas, descontado o que já foi registrado
  const varios = S.cartoes.length > 1;
  if (!S.semEstim) (varios ? S.cartoes : [cartaoPrincipal(S)]).forEach(c => {
    const Sc = varios ? porCartao(S, c) : S;
    const fechou = fechamentoDaFatura(k, c) < S.hoje;
    // modo app: enquanto o cartão não tem nenhuma fatura inteira lançada no app, a estimativa parte da "última fatura" informada
    if (S.app && c.ultimaFatura > 0 && !faturaInteiraNoApp(Sc, c)) {
      const jaTem = soma(it.cartao.filter(x => (!varios || x.cartao === c.n)), x => x.valor), resto = Math.max(0, c.ultimaFatura - jaTem);
      if (!fechou && resto > 0) add("cartao", "estim", "Estimativa inicial" + (varios ? " · " + c.nome : ""), resto,
        "última fatura informada (" + fmt(c.ultimaFatura) + ")" + (jaTem > 0 ? " − já registrado (" + fmt(jaTem) + ")" : "") + "; vira média real depois da 1ª fatura inteira no app", { dia: c.venc, cartao: c.n });
      return;
    }
    const m3 = mediaAvulso3(Sc);
    const avulsoReg = soma(it.cartao.filter(x => x.avulso && (!varios || x.cartao === c.n)), x => x.valor);
    if (!fechou && m3.base.length) {
      const resto = Math.max(0, m3.valor - avulsoReg);
      if (resto > 0) add("cartao", "estim", "Cartão avulso" + (varios ? " · " + c.nome : ""), resto,
        "média do avulso das últimas " + m3.base.length + " faturas (" + fmt(m3.valor) + ")" + (avulsoReg > 0 ? " − já registrado (" + fmt(avulsoReg) + ")" : ""), { dia: c.venc, cartao: c.n });
    }
  });

  // ESTIMADO — diários: média histórica × dias do mês (descontado o já lançado)
  const md = mediaDiaria(S), dias = diasNoMes(k);
  const diaReg = soma(it.diario, x => x.valor);
  const estD = Math.max(0, md * dias - diaReg);
  if (estD > 0 && !S.semEstim) add("diario", "estim", "Diários", estD, "média " + fmt(md) + "/dia × " + dias + " dias" + (diaReg > 0 ? " − já lançado (" + fmt(diaReg) + ")" : ""), { dia: "spread" });

  // ESTIMADO — economia: meta mínima de 20% das entradas fixas previstas
  const entFix = soma(it.entrada.filter(x => x.nat === "fixa"), x => x.valor);
  const ecoReg = soma(it.economia, x => x.valor);
  const meta = r2(entFix * S.metaEcon);
  // META de economia: NÃO é descontada da previsão. Fica pendente até a economia ser lançada na planilha.
  const metaPendente = r2(Math.max(0, meta - ecoReg));

  const tot = cat => ({
    certo: soma(it[cat].filter(x => x.tipo === "certo"), x => x.valor),
    aprox: soma(it[cat].filter(x => x.tipo === "aprox"), x => x.valor),
    estim: soma(it[cat].filter(x => x.tipo === "estim"), x => x.valor),
  });
  const T = {}; Object.keys(it).forEach(cat => { const t = tot(cat); t.total = r2(t.certo + t.aprox + t.estim); T[cat] = t; });

  const gastos = r2(T.saida.total + T.cartao.total + T.diario.total);
  const entradas = T.entrada.total;
  const pct = entradas > 0 ? gastos / entradas : (gastos > 0 ? Infinity : 0);
  const nivel = pct > ALERTA_CRITICO ? "crit" : (pct >= ALERTA_ATENCAO ? "warn" : "ok");
  const saldo = r2(entradas - gastos - T.economia.total);
  const geral = ["certo","aprox","estim"].reduce((o, t) => (o[t] = r2(T.entrada[t] - T.saida[t] - T.cartao[t] - T.diario[t] - T.economia[t]), o), {});
  const cabeMeta = r2(Math.min(metaPendente, Math.max(0, saldo)));
  return { k, itens: it, T, gastos, entradas, pct, nivel, saldo, entradasFixas: entFix, meta, ecoLancada: ecoReg, metaPendente, cabeMeta, geral };
}

/* ---------- previsão só com o que está lançado/cadastrado (certo + aproximado, sem estimado) ---------- */
function soLancados(p){
  const s = c => r2(p.T[c].certo + p.T[c].aprox);
  const entradas = s("entrada"), saida = s("saida"), cartao = s("cartao"), diario = s("diario"), economia = s("economia");
  const gastos = r2(saida + cartao + diario), pct = entradas > 0 ? gastos / entradas : (gastos > 0 ? Infinity : 0);
  return { k: p.k, entradas, gastos, economia, saida, cartao, diario, saldo: r2(entradas - gastos - economia), pct,
    nivel: pct > ALERTA_CRITICO ? "crit" : (pct >= ALERTA_ATENCAO ? "warn" : "ok") };
}

/* ---------- parcelamentos em andamento ---------- */
function parcelamentos(S){
  const g = {};
  S.lanc.filter(l => l.cat === CAT.cartao && l.totalParcelas > 1).forEach(l => {
    const key = l.n + "|" + (l.data ? l.data.getTime() : "") + "|" + l.totalParcelas;
    (g[key] = g[key] || { desc: l.desc, data: l.data, total: l.totalParcelas, ls: [] }).ls.push(l);
  });
  const kh = mesFaturaAberta(S);
  return Object.values(g).map(p => {
    p.ls.sort((a, b) => a.parcela - b.parcela);
    const ult = p.ls[p.ls.length-1];
    p.ultimoMes = ult.mesVenc; p.valorParcela = ult.va;
    p.restantes = p.ls.filter(l => l.mesVenc >= kh).length;
    return p;
  }).filter(p => p.ultimoMes >= kh).sort((a, b) => a.ultimoMes.localeCompare(b.ultimoMes));
}

/* ---------- formatação ---------- */
const NF = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", minimumFractionDigits: 2, maximumFractionDigits: 2 });
let oculto = false;   // modo app: botão do olho no topo; vale para todo valor escrito na tela
const TAPA = "••••";
function fmt(v){ return oculto ? "R$ " + TAPA : NF.format(r2(v || 0) + 0).replace(/\u00a0/g, " "); }
function fmtD(d){ return d ? String(d.getDate()).padStart(2,"0") + "/" + String(d.getMonth()+1).padStart(2,"0") + "/" + d.getFullYear() : "—"; }
function fmtP(p){ return p == null || !isFinite(p) ? "—" : (p*100).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%"; }

/* ---------- pendências e tolerância ---------- */
function verificacoes(S){
  const k = mk(S.hoje), out = [];
  S.fixos.filter(f => f.cat !== CAT.cartao && fixoAtivoEm(f, k) && f.dia && f.dia <= S.hoje.getDate()).forEach(f => {
    if (!S.lanc.some(l => casaFixo(l, f) && l.mes === k)) out.push({ tipo: "pendente", txt: f.desc + " — cobrança dia " + f.dia + ", sem lançamento em " + rotMes(k) });
  });
  S.fixos.filter(f => f.variavel && f.tol > 0).forEach(f => {
    const ps = S.lanc.filter(l => casaFixo(l, f) && l.va > 0 && l.data <= S.hoje).sort((a, b) => b.data - a.data);
    if (ps.length >= 2 && mesDo(ps[0]) === (f.cat === CAT.cartao ? mesFaturaAberta(S) : k)) {
      const v = (ps[0].va - ps[1].va) / ps[1].va;
      if (Math.abs(v) * 100 > f.tol) out.push({ tipo: "tolerancia", txt: f.desc + ": " + fmt(ps[1].va) + " → " + fmt(ps[0].va) + " (" + (v > 0 ? "+" : "") + fmtP(v) + "; tolerância " + f.tol + "%)" });
    }
  });
  /* compra com cartão que não existe na aba Cartoes: o valor foi contado no primeiro cartão, mas pode estar no cartão errado */
  const c0 = cartaoPrincipal(S).nome, qual = x => String(x || "").trim() ? "\u201c" + String(x).trim() + "\u201d não está na aba Cartoes" : "sem cartão informado";
  S.lanc.filter(l => l.cat === CAT.cartao && !l.cartaoOk && l.mesVenc && l.mesVenc >= k).forEach(l =>
    out.push({ tipo: "cartao", txt: l.desc + " " + fmt(l.va) + " (" + fmtD(l.data) + "): " + qual(l.cartao) + ". Contado no " + c0 + "." }));
  /* U28: compra sem vencimento (contada pela regra) · U5: vencimento em outro mês que o da regra (contado como está na planilha).
     Só faturas do mês atual em diante; dia diferente no mesmo mês (vencimento adiado para dia útil) não é aviso;
     lançamento de Ajuste de conciliação usa a data da conciliação, então não é conferido pela regra. */
  S.lanc.filter(l => l.cat === CAT.cartao && l.vencRegra && l.origem !== "ajuste" && l.origem !== "onboarding" && l.origem !== "implantacao").forEach(l => {
    const mr = mk(l.vencRegra), nome = cartaoPor(S, l.cartaoN).nome, quem = l.desc + (l.totalParcelas > 1 ? " " + l.parcela + "/" + l.totalParcelas : "") + " " + fmt(l.va) + " (" + fmtD(l.data) + ")";
    if (l.vencCalc) { if (mr >= k) out.push({ tipo: "vencimento", txt: quem + ": sem vencimento da fatura na planilha. Contado na fatura de " + fmtD(l.vencRegra) + " pela regra do " + nome + "." }); }
    else if (l.mesVenc !== mr && (l.mesVenc >= k || mr >= k)) out.push({ tipo: "vencimento", txt: quem + ": a planilha diz fatura de " + fmtD(l.venc) + "; pela regra do " + nome + " seria " + fmtD(l.vencRegra) + ". Contado como está na planilha." });
  });
  S.fixos.filter(f => f.cat === CAT.cartao && f.ativo && !f.cartaoOk).forEach(f =>
    out.push({ tipo: "cartao", txt: "Fixo " + f.desc + ": " + qual(f.cartao) + ". Contado no " + c0 + "." }));
  return out;
}

/* ============================================================
   SALDO EM CONTA DIA A DIA + SIMULAÇÃO (só memória, nunca escreve na planilha)
   ============================================================ */
/* fluxo de um lançamento na conta: entrada soma; saída, diário e economia tiram; cartão tira no vencimento */
function fluxoConta(l){ return l.cat === CAT.entrada ? l.va : -l.va; }
function dataConta(l){ return l.cat === CAT.cartao ? l.venc : l.data; }

/* âncora: última conciliação "Saldo inicial" ou "Conta" até hoje */
function ancoraSaldo(S){
  /* mesma data: vale a registrada por último (ex.: ajuste no Mais no dia do início do app) */
  const bases = S.conc.map((c, i) => [c, i]).filter(([c]) => (c.tipo === "saldo inicial" || c.tipo === "conta") && c.data && c.data <= S.hoje).sort((a, b) => (b[0].data - a[0].data) || (b[1] - a[1])).map(x => x[0]);
  return bases.length ? bases[0] : null;
}
/* saldo real ao fim do dia `d` (d ≤ hoje), andando para frente ou para trás a partir da âncora */
/* modo app: a âncora guarda o último lançamento registrado quando o saldo foi informado (ateId).
   No mesmo dia da âncora, o que foi registrado DEPOIS entra na conta; o que veio antes (e a reconstrução
   do onboarding/implantação) já está dentro do saldo informado. Sem ateId (planilha), o dia da âncora é fechado. */
const RECONS = ["onboarding", "implantacao", "ajuste", ORIG_FIXO_CARTAO];
const depoisDaAncora = (anc, l) => anc.ateId != null && (+l.id || 0) > anc.ateId && !RECONS.includes(l.origem);
function saldoEm(S, anc, d){ return guarda(S, "saldoEm|" + S.conc.indexOf(anc) + "|" + (+d), () => saldoEmConta(S, anc, d)); }
/* tudo que mexeu na conta até hoje, na ordem dos lançamentos: [quando, valor, registrado depois do saldo informado no mesmo dia] */
function movimentosConta(S, anc){ return guarda(S, "movimentos|" + S.conc.indexOf(anc), () => {
  const movs = [];
  S.lanc.forEach(l => {
    const dl = dataConta(l); if (!dl || dl > S.hoje) return;
    const depois = depoisDaAncora(anc, l);
    /* modo app: o "dia a dia antes do app" é um valor só, mas aconteceu ao longo dos dias do mês: espalha do dia 1 até a data dele */
    if (S.app && l.origem === "onboarding" && l.cat === CAT.diario) { const n = dl.getDate();
      for (let i = 1; i <= n; i++) movs.push([+new Date(dl.getFullYear(), dl.getMonth(), i), fluxoConta(l) / n, depois]); return; }
    movs.push([+dl, fluxoConta(l) + (l.abat || 0), depois]);
  });
  S.pagos.forEach(p => movs.push([+p.data, -p.valor, anc.ateId != null && p.id > anc.ateId && !p.noSaldo]));
  S.ajustes.filter(a => !S.separada.has(a.conta)).forEach(a => movs.push([+a.data, a.valor, anc.ateId != null && a.id > anc.ateId]));   // conta nova ou corrigida muda o total
  return movs;
}); }
/* modo app: saldo de cada conta hoje. As que entram no saldo partem do mesmo saldo informado que o total (que guarda quanto havia em cada uma),
   então a principal é sempre o total menos elas. As separadas somam tudo desde que foram criadas. */
function saldosContas(S){
  const anc = ancoraSaldo(S), total = saldoConta(S), out = {}; let soma1 = 0;
  S.contas.forEach(c => {
    let s = c.separada || !anc ? 0 : parseNum(anc.contas[c.id]) || 0;
    const conta = (data, id, valor, recons) => { if (data <= S.hoje && (c.separada || !anc || data > anc.data || (+data === +anc.data && anc.ateId != null && id > anc.ateId && !recons))) s += valor; };
    (c.separada ? S.lancSep : S.lanc).forEach(l => { if (l.conta === c.id && l.cat !== CAT.cartao) conta(l.data, +l.id || 0, fluxoConta(l), RECONS.includes(l.origem)); });
    S.ajustes.forEach(a => { if (a.conta === c.id) conta(a.data, a.id, a.valor); });
    S.transf.forEach(t => { if (t.de === c.id) conta(t.data, t.id, -t.valor); if (t.para === c.id) conta(t.data, t.id, t.valor); });
    out[c.id] = r2(s); if (!c.separada) soma1 += out[c.id];
  });
  return { contas: out, total: total ? total.valor : 0, principal: r2((total ? total.valor : 0) - soma1) };
}
function saldoEmConta(S, anc, d){
  const a = +anc.data, ate = +d, movs = movimentosConta(S, anc);
  let s = anc.real;
  if (ate >= a) movs.forEach(([t, f, depois]) => { if ((t > a || (t === a && depois)) && t <= ate) s += f; });
  else movs.forEach(([t, f, depois]) => { if (t > ate && t <= a && !(t === a && depois)) s -= f; });
  return r2(s);
}
function saldoConta(S){ const a = ancoraSaldo(S); return a ? { base: a, valor: saldoEm(S, a, S.hoje) } : null; }

/* eventos que ainda vão mexer na conta num mês (no mês aberto, só depois de hoje) */
function eventosMes(S, k){
  const kh = mk(S.hoje), nd = diasNoMes(k), ev = [];
  const push = (dia, valor, desc, tipo) => { if (valor) ev.push({ dia: Math.min(nd, Math.max(1, dia)), valor: valor, desc, tipo }); };
  if (k < kh) return ev;
  /* modo app: conta de mês anterior sem confirmação ainda vai mexer no saldo (amanhã, como as atrasadas do mês) */
  const atrasadas = (dia, ps) => ps.forEach(p => push(dia, p.f.cat === CAT.entrada ? p.valor : -p.valor, p.f.desc + " (atrasado)", p.f.variavel ? "aprox" : "certo"));
  if (k === addM(kh, 1) && S.hoje.getDate() >= diasNoMes(kh)) atrasadas(1, contasPendentes(S));   // último dia do mês: amanhã já é o mês seguinte
  if (k === kh) {
    const hd = S.hoje.getDate(), amanha = Math.min(nd, hd + 1);
    if (hd >= nd) return ev;
    atrasadas(amanha, contasPendentes(S).filter(p => p.anterior));
    S.fixos.filter(f => (f.cat === CAT.entrada || f.cat === CAT.saida) && fixoAtivoEm(f, k)).forEach(f => {
      if (S.lanc.some(l => casaFixo(l, f) && l.mes === k)) return;
      const up = f.variavel ? ultimoPago(S, f) : null, v = up ? up.va : f.valor;
      push(Math.max(f.dia || amanha, amanha), f.cat === CAT.entrada ? v : -v, f.desc + (f.dia && f.dia <= hd ? " (atrasado)" : ""), f.variavel ? "aprox" : "certo");
    });
    S.lanc.filter(l => l.cat !== CAT.cartao && l.mes === k && l.data > S.hoje).forEach(l => push(l.data.getDate(), fluxoConta(l), l.desc, "certo"));
    /* fatura que vence ainda este mês: o que já está lançado entra como certo; a estimativa de avulsos, como estimativa
       (assim "Incluir estimativas" desligado mostra só o lançado) */
    const fatura = (c, itens) => { if (c.venc <= hd) return;
      const est0 = r2(soma(itens.filter(x => x.tipo === "estim"), x => x.valor)), cer0 = r2(soma(itens, x => x.valor) - est0);
      /* o que já foi pago antes cobre primeiro o lançado e depois a estimativa: só o resto ainda vai sair */
      const pago = totalPago(S, k, c), cer = r2(Math.max(0, cer0 - pago) + Math.min(0, cer0)), est = r2(Math.max(0, est0 - Math.max(0, pago - Math.max(0, cer0))));
      push(c.venc, -cer, "Fatura " + c.nome, "certo"); push(c.venc, -est, "Fatura " + c.nome + " · avulsos estimados", "estim"); };
    const pf = previsaoMes(S, k);
    if (S.cartoes.length > 1) S.cartoes.forEach(c => fatura(c, pf.itens.cartao.filter(x => x.cartao === c.n)));
    else fatura(cartaoPrincipal(S), pf.itens.cartao);
    const md = mediaDiaria(S);
    if (!S.semEstim) for (let d = amanha; d <= nd; d++) push(d, -md, "Diário estimado", "estim");
    return ev;
  }
  const p = previsaoMes(S, k);
  ["entrada", "saida", "cartao", "diario", "economia"].forEach(cat => p.itens[cat].forEach(x => {
    const v = cat === "entrada" ? x.valor : -x.valor;
    if (x.dia === "spread") { for (let d = 1; d <= nd; d++) push(d, v / nd, x.desc, x.tipo); }
    else push(cat === "cartao" ? cartaoPor(S, x.cartao).venc : (x.dia || 1), v, x.desc + (cat === "cartao" ? (S.cartoes.length > 1 ? " (fatura " + cartaoPor(S, x.cartao).nome + ")" : " (fatura)") : ""), x.tipo);
  }));
  if (S.pagos.length) S.cartoes.forEach(c => { const pago = totalPago(S, k, c); if (!pago) return;
    const its = p.itens.cartao.filter(x => S.cartoes.length < 2 || x.cartao === c.n), est = soma(its.filter(x => x.tipo === "estim"), x => x.valor), cer = Math.max(0, r2(soma(its, x => x.valor) - est));
    push(c.venc, r2(Math.min(pago, cer)), "Fatura " + c.nome + " já paga", "certo"); push(c.venc, r2(Math.min(Math.max(0, pago - cer), est)), "Fatura " + c.nome + " já paga", "estim"); });
  return ev;
}

/* ---------- simulação: expande itens em parcelas datadas ---------- */
function expandeSim(S, sims){
  const kh = mk(S.hoje);
  return (sims || []).map(s => {
    const c = s.cartao ? cartaoPor(S, norm(s.cartao)) : cartaoPrincipal(S);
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
    const ev = eventosMes(S, k).filter(x => !(opts && opts.estimativas === false && x.tipo === "estim"));
    const evSim = []; ex.forEach(e => e.parcelas.forEach(p => { if (p.k === k) evSim.push({ dia: p.dia, valor: p.valor, desc: (e.s.desc || "Simulado") + (e.n > 1 ? " " + p.i + "/" + e.n : ""), cartao: p.cartao }); }));
    const dias = [];
    for (let d = 1; d <= nd; d++) {
      const evD = ev.filter(x => x.dia === d), simD = evSim.filter(x => x.dia === d);
      let base, sim, real = false;
      if (k === kh && d <= hd) {
        if (conhecido && !(S.app && new Date(y, m-1, d) < new Date(S.app.getFullYear(), S.app.getMonth(), 1))) { base = saldoEm(S, anc, new Date(y, m-1, d)); real = true; }
        else base = d === hd ? 0 : null;
        sim = base;
        if (d === hd && simD.length) { sS = r2(sS + soma(simD, x => x.valor)); sim = sS; }
      } else {
        sB = r2(sB + soma(evD, x => x.valor)); sS = r2(sS + soma(evD, x => x.valor) + soma(simD, x => x.valor));
        base = sB; sim = sS;
      }
      dias.push({ d, base, sim, real, recons: !!(S.app && real && new Date(y, m-1, d) < S.app), futuro: !(k === kh && d < hd), ev: evD.filter(x => x.tipo !== "estim" || x.desc !== "Diário estimado"), evSim: simD });
    }
    const v = dias.filter(x => x.base !== null && x.futuro);
    const mn = key => v.reduce((a, x) => x[key] < a[key] ? x : a, v[0]);
    const r = { k, aberto: k === kh, dias,
      fimBase: dias[nd-1].base, fimSim: dias[nd-1].sim,
      minBase: v.length ? mn("base") : null, minSim: v.length ? mn("sim") : null,
      negBase: v.filter(x => x.base < 0).length, negSim: v.filter(x => x.sim < 0).length,
      delta: soma(evSim, x => x.valor), dCar: soma(evSim.filter(x => x.cartao), x => -x.valor),
      dEnt: soma(evSim.filter(x => x.valor > 0), x => x.valor), dSai: soma(evSim.filter(x => x.valor < 0 && !x.cartao), x => -x.valor) };
    const soLanc = !!(opts && opts.estimativas === false);
    if (k === kh) { const n = mesNumeros(S, k); Object.assign(r, { perf: soLanc ? r2(n.performance + n.prevDiario) : n.performance, entradasFixas: n.entradasFixas, economia: n.economias }); }
    else {
      const p = previsaoMes(S, k), q = soLanc ? soLancados(p) : { entradas: p.entradas, gastos: p.gastos, pct: p.pct, nivel: p.nivel, saldo: p.saldo, cartao: p.T.cartao.total };
      Object.assign(r, { perf: q.saldo, entradas: q.entradas, entradasFixas: p.entradasFixas, gastos: q.gastos, pct: q.pct, nivel: q.nivel, economia: p.T.economia.total, cartao: q.cartao, metaPendente: p.metaPendente });
      r.gastosSim = r2(q.gastos + r.dSai + r.dCar); r.entradasSim = r2(q.entradas + r.dEnt);
      r.pctSim = r.entradasSim > 0 ? r.gastosSim / r.entradasSim : (r.gastosSim > 0 ? Infinity : 0);
      r.nivelSim = r.pctSim > ALERTA_CRITICO ? "crit" : (r.pctSim >= ALERTA_ATENCAO ? "warn" : "ok");
      r.cartaoSim = r2(q.cartao + r.dCar);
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
    add("crit", "A conta fica negativa em " + dd(primeiroNeg.r, primeiroNeg.x) + (function(x){ const ds = x.evSim.map(e => e.desc).concat(x.ev.filter(e => e.tipo !== "estim").map(e => e.desc.replace(/ \(fatura\)$/, ""))); const u = [...new Set(ds)].slice(0, 2); return u.length ? " (dia de " + u.join(", ") + ")" : ""; })(primeiroNeg.x) +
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

  // meta de economia (pendente, não descontada): quanto dela cabe na sobra simulada
  const cabe = r => Math.max(0, Math.min(r.metaPendente, r.perfSim)), cabeB = r => Math.max(0, Math.min(r.metaPendente, r.perf));
  const metaPiora = fut.filter(r => r.metaPendente > 0 && cabe(r) < r.metaPendente && cabe(r) < cabeB(r) - 0.005);
  if (metaPiora.length) {
    const r = metaPiora.reduce((a, x) => cabe(x) < cabe(a) ? x : a, metaPiora[0]);
    add(r.perfSim < 0 ? "crit" : "warn", "Meta de economia: em " + rotMes(r.k) + " a sobra prevista " + (r.perfSim < 0 ? "fica negativa (" + fmt(r.perfSim) + ") e não sobra nada" : "cobre só " + fmt(cabe(r)) + " (" + fmtP(cabe(r) / r.metaPendente) + ")") +
      " da meta de " + fmt(r.metaPendente) + "; sem a simulação cabiam " + fmt(cabeB(r)) + "." + (metaPiora.length > 1 ? " A meta fica descoberta em " + metaPiora.length + " meses." : ""));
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
    const nome = (e.s.desc || "Compra no cartão") + (S.cartoes.length > 1 ? " (" + c.nome + ")" : "");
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

/* ---------- tudo ---------- */
function calcular(D){
  const S = prepara(D);
  const kh = mk(S.hoje), kProx = addM(kh, 1);
  const fechados = mesesFechados(S);
  const meses = fechados.concat([kh]);
  const porMes = meses.map(k => mesNumeros(S, k));
  const atual = porMes[porMes.length-1];
  const prox = previsaoMes(S, kProx);
  const infoCartao = Sx => {
    const fat = faturaAtual(Sx), parc = parcelamentos(Sx);
    let ultimo = fat.k; parc.forEach(p => { if (p.ultimoMes > ultimo) ultimo = p.ultimoMes; });
    const fim = [addM(fat.k, 5), addM(ultimo, 1)].sort().pop(), prevFaturas = [];
    for (let k = fat.k; k <= fim; k = addM(k, 1)) {
      const p = previsaoMes(Sx, k);
      prevFaturas.push({ k, T: p.T.cartao, itens: p.itens.cartao, terminam: parc.filter(x => x.ultimoMes === k), aberta: k === fat.k });
    }
    const c0 = fat.cartao, kAnt = addM(fat.k, -1), [ya, ma] = kAnt.split("-").map(Number), vAnt = new Date(ya, ma - 1, Math.min(c0.venc, diasNoMes(kAnt)));
    let fechada = null;
    if (vAnt >= S.hoje) { const pa = previsaoMes(Sx, kAnt); fechada = { k: kAnt, venc: vAnt, fechamento: fechamentoDaFatura(kAnt, c0), total: pa.T.cartao.total, itens: pa.itens.cartao, pagos: pagosDe(Sx, kAnt), pago: totalPago(Sx, kAnt) }; fechada.falta = r2(Math.max(0, fechada.total - fechada.pago)); }
    return { cartao: fat.cartao, fat, parc, prevFaturas, faturasVencidas: faturasVencidas(Sx), m3: mediaAvulso3(Sx), fechada };
  };
  const ICP = infoCartao(S.cartoes.length > 1 ? porCartao(S, cartaoPrincipal(S)) : S);
  const fechada = ICP.fechada;
  const fat = ICP.fat, parc = ICP.parc, prevFaturas = ICP.prevFaturas;
  const cartoes = S.cartoes.length > 1 ? S.cartoes.map(c => infoCartao(porCartao(S, c))) : null;
  const reservaInicial = soma(S.conc.filter(c => c.tipo === "reserva inicial"), c => c.real);
  const ecoTotal = soma(S.lanc.filter(l => l.cat === CAT.economia && l.data <= S.hoje), l => l.va);
  const ultimasCompras = (function(){
    const vistos = new Set(), out = [];
    S.lanc.filter(l => (l.cat === CAT.diario || l.cat === CAT.cartao) && !fixoDoLanc(S, l) && !(S.app && (l.data > S.hoje || l.origem === "onboarding" || l.origem === "implantacao")))
      .sort((a, b) => (b.data - a.data) || (parseNum(b.id) - parseNum(a.id)))
      .forEach(l => {
        if (l.totalParcelas > 1) { const key = l.n + "|" + l.data.getTime(); if (vistos.has(key)) return; vistos.add(key); }
        out.push(l);
      });
    return out.slice(0, 12);
  })();
  return { S, kh, kProx, porMes, atual, prox, fat, parc, prevFaturas, faturasVencidas: ICP.faturasVencidas, m3: ICP.m3, cartoes, fechada,
    faixa: { min: S.metaEcon, max: S.faixaMax },
    reservaInicial, ecoTotal, reservaAcumulada: r2(reservaInicial + ecoTotal), ultimasCompras, verif: verificacoes(S) };
}

return { umaVez, oculta: v => { if (v !== undefined) oculto = !!v; return oculto; }, diarioInfo: D => { const S = prepara(D); return S.app ? diarioApp(S) : null; }, previsaoDe: (D, k) => previsaoMes(prepara(D), k), mesItensDe: (D, k) => mesItens(prepara(D), k), soLancados, saldosContasDe: D => saldosContas(prepara(D)), contasPendentesDe: D => contasPendentes(prepara(D)), vencimentosDe: (D, dias) => vencimentos(prepara(D), dias), vinculoIds: D => prepara(D).lanc.filter(l => l.fixo).map(l => [l.id, l.fixo.id]), vinculoFixos: D => { const S = prepara(D); return S.lanc.map(l => [l.id, (fixoDoLanc(S, l) || {}).desc || null]); }, calcular, simular, parseNum, parseData, mk, addM, fmt, fmtD, fmtP, rotMes, rotMesL, diasNoMes, vencimentoDe, FAIXA_MIN, FAIXA_MAX, ALERTA_ATENCAO, ALERTA_CRITICO };
})();
