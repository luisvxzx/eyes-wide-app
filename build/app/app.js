/* ================= EYES WIDE — modo app (sem planilha) =================
   Dados ficam só neste aparelho (localStorage), no mesmo formato que a planilha entregava,
   então o motor de cálculo e todas as telas funcionam sem nenhuma mudança. */
(function () {
"use strict";
const K = "eyeswide.dados.v1", KP = "eyeswide.prefs.v1", KD = "eyeswide.dados.danificado";
const $ = id => document.getElementById(id), esc = EW.esc, fmt = EW.fmt;
/* valor digitado: "1.500" = mil e quinhentos; "1.500,50" e "1500,5" também funcionam */
const num = v => {
  if (typeof v === "number") return isFinite(v) ? v : 0;
  let s = String(v == null ? "" : v).replace(/R\$|\s/g, "");
  if (!s) return 0;
  if (s.indexOf(",") >= 0) s = s.replace(/\./g, "").replace(",", ".");
  else if (/^-?\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, "");
  const n = parseFloat(s); return isFinite(n) ? n : 0;
};
const dia = v => { const n = Math.round(num(v)); return n >= 1 && n <= 31 ? n : 0; };
const br = d => String(d.getDate()).padStart(2, "0") + "/" + String(d.getMonth() + 1).padStart(2, "0") + "/" + d.getFullYear();
const iso = d => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
const deIso = s => { const p = String(s || "").split("-").map(Number); return p.length === 3 && p[0] ? new Date(p[0], p[1] - 1, p[2]) : null; };
const norm = s => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/\s+/g, " ").trim();
const diasNoMes = (y, m) => new Date(y, m + 1, 0).getDate();
const noMes = (y, m, d) => new Date(y, m, Math.min(d, diasNoMes(y, m)));
const vm = v => String(v == null ? "" : v);   // valor para campo de texto
const fmtIn = v => (+v || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });   // 1192.3 → "1.192,30"

let D = DADOS;
const hoje = () => T.parseData(D.meta.dataReferencia) || new Date();
let P = {}; try { P = JSON.parse(localStorage.getItem(KP)) || {}; } catch (e) { P = {}; }
/* app instalado: Android (EWAndroid) ou iPhone (EWNativo). Cada gravação também vai para um arquivo do app,
   porque o armazenamento do navegador interno pode ser perdido; os dados voltam sozinhos se isso acontecer */
const NAT = window.EWAndroid || window.EWNativo || null;
try { if (NAT && NAT.travaLigada) P.trava = !!NAT.travaLigada(); } catch (e) {}   // quem sabe se está trancado é o celular
const espelho = (k, v) => { try { if (NAT && NAT.espelho) NAT.espelho(k, v); } catch (e) {} };
const salvaP = () => { try { const t = JSON.stringify(P); localStorage.setItem(KP, t); espelho(KP, t); } catch (e) {} };
function grava(sozinho) {
  if (!sozinho) D.meta.atualizadoEm = new Date().toISOString();   /* última vez que algo foi lançado/alterado no app (vai para o cabeçalho) */
  const c = JSON.parse(JSON.stringify(D)); delete c.meta.dataReferencia; delete c.meta.geradoEm; delete c.meta.danificado;
  try { const t = JSON.stringify(c); localStorage.setItem(K, t); espelho(K, t); return true; } catch (e) { toast("Não foi possível salvar neste aparelho."); return false; }
}
function aplica() { sincroniza(); grava(); const y = scrollY; EW.render(D); scrollTo(0, y); }
/* nunca repete um número já usado como marca de saldo informado (ateId), mesmo se o último lançamento for apagado */
const maxId = (Dx = D) => Dx.lancamentos.concat(Dx.pagamentosFatura || [], Dx.ajustesConta || [], Dx.transferencias || []).reduce((m, l) => Math.max(m, +l.id || 0), 0);
const novoId = (Dx = D) => (Dx.conciliacoes || []).reduce((m, c) => Math.max(m, +c.ateId || 0), maxId(Dx)) + 1;
try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) {}

/* ---------- aviso rápido (com desfazer) ---------- */
let tT;
function toast(msg, desfazer) {
  let t = $("ew-toast");
  if (!t) { t = document.createElement("div"); t.id = "ew-toast"; t.className = "ew-toast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
  t.innerHTML = `<span>${esc(msg)}</span>` + (desfazer ? `<button type="button">Desfazer</button>` : "");
  if (desfazer) t.querySelector("button").onclick = () => { desfazer(); t.classList.remove("on"); };
  requestAnimationFrame(() => t.classList.add("on")); clearTimeout(tT); tT = setTimeout(() => t.classList.remove("on"), desfazer ? 5500 : 2800);
}

/* ---------- cartões: regra de fechamento/vencimento do motor ---------- */
const regra = c => ({ fech: dia(c.fechamento), fechFev: Math.min(28, dia(c.fechamentoFevereiro) || dia(c.fechamento)), venc: dia(c.vencimento) });
function vencParcela(compra, c, i) { const r = regra(c), v1 = T.vencimentoDe(compra, r); return noMes(v1.getFullYear(), v1.getMonth() + i, r.venc); }

/* ---------- o que o app acerta sozinho (na abertura, na virada do dia e a cada alteração) ---------- */
const ORIG_FIXO_CARTAO = "Fixo cartão";
/* cada conta fixa tem um id: o pagamento continua ligado a ela mesmo se mudar de nome */
function idsFixos() {
  const nums = (D.fixos || []).map(f => f.id).concat(D.lancamentos.map(l => l.fixoId), (D.contasDispensadas || []).map(x => x.split("|")[0]));
  let n = nums.reduce((m, x) => Math.max(m, +String(x || "").slice(1) || 0), 0), mudou = false;
  (D.fixos || []).forEach(f => { if (!f.id) { f.id = "f" + (++n); mudou = true; } });
  return mudou;
}
/* fixo de cartão (assinatura) vira lançamento quando a fatura vence: é aí que o dinheiro sai da conta.
   `lancadoAte` guarda o último mês já lançado, para um lançamento apagado pela pessoa não voltar. */
function lancaFixosCartao() {
  const h = hoje(), ini = T.parseData(D.config.inicioApp); let mudou = false;
  if (!D.cartoes.length) return false;
  (D.fixos || []).filter(f => norm(f.categoria) === "cartao").forEach(f => {
    const c = D.cartoes.find(x => norm(x.nome) === norm(f.cartao)) || D.cartoes[0], fi = T.parseData(f.inicio), fim = T.parseData(f.fim);
    let k = f.lancadoAte ? T.addM(f.lancadoAte, 1) : T.mk(fi && fi > ini ? fi : ini);
    const pagos = new Set(); T.vinculoIds(D).forEach(([id, fid]) => { if (fid === f.id) pagos.add(id); });
    for (; ; k = T.addM(k, 1)) {
      const [y, m] = k.split("-").map(Number), venc = noMes(y, m - 1, dia(c.vencimento));
      if (venc > h) break;
      f.lancadoAte = k; mudou = true;
      if (venc < ini || norm(f.ativo) === "nao" || (+f.mesAnual && +f.mesAnual !== m) || (fi && T.mk(fi) > k) || (fim && T.mk(fim) < k)) continue;
      if (D.lancamentos.some(l => pagos.has(l.id) && T.mk(T.parseData(l.vencimentoFatura) || T.parseData(l.data)) === k)) continue;
      const pago = norm(f.valorVariavel) === "sim" ? D.lancamentos.filter(l => l.fixoId === f.id || pagos.has(l.id)).sort((a, b) => b.id - a.id)[0] : null, v = num(pago ? pago.valor : f.valor);
      if (!(v > 0)) continue;
      D.lancamentos.push({ id: novoId(), fixoId: f.id, data: br(fechDe(c, venc)), descricao: f.descricao, valor: v, valorAssinado: v, sinal: "+", categoria: "Cartão", subcategoria: f.subcategoria || "", natureza: "Fixa",
        cartao: c.nome, parcela: "", totalParcelas: "", vencimentoFatura: br(venc), origem: ORIG_FIXO_CARTAO, observacao: "fixo do cartão, lançado no vencimento da fatura", tags: "" });
    }
  });
  return mudou;
}
/* uma vez só: compras gravadas quando um vencimento 29, 30 ou 31 pulava os meses curtos voltam para a fatura certa */
function corrigeVencimentos() {
  if (D.config.vencimentosOk) return false;
  D.config.vencimentosOk = true;
  D.cartoes.filter(c => dia(c.vencimento) > 28).forEach(c => D.lancamentos.forEach(l => {
    if (norm(l.categoria) !== "cartao" || norm(l.cartao) !== norm(c.nome) || norm(l.origem) !== "app") return;
    const d = T.parseData(l.data); if (!d) return;
    const r = regra(c), v1 = T.vencimentoDe(d, r), i = Math.max(0, (+l.parcela || 1) - 1), pulou = new Date(v1.getFullYear(), v1.getMonth(), r.venc);
    if (l.vencimentoFatura === br(noMes(pulou.getFullYear(), pulou.getMonth() + i, r.venc))) l.vencimentoFatura = br(noMes(v1.getFullYear(), v1.getMonth() + i, r.venc));
  }));
  return true;
}
/* a sobra prevista na primeira abertura de cada mês, para comparar com a realizada em Mais › Indicadores */
function guardaPrevisao() {
  const k = T.mk(hoje()); D.previsoes = D.previsoes || {}; if (D.previsoes[k]) return false;
  D.previsoes[k] = { em: br(hoje()), sobra: T.mesItensDe(Object.assign({}, D, { semEstimativas: false }), k).n.performance }; return true;
}
function sincroniza() { if (!D.config || !D.config.inicioApp) return false; const a = idsFixos(), b = corrigeVencimentos(), c = lancaFixosCartao(), d = guardaPrevisao(); return a || b || c || d; }
/* o app fica aberto de um dia para o outro: ao voltar para a tela (ou à meia-noite com ele aberto), "hoje" é conferido de novo */
function viraDia() {
  let h = br(new Date()); try { h = localStorage.getItem("eyeswide.hoje") || h; } catch (e) {}   /* a chave só existe nos testes */
  if (h === D.meta.dataReferencia) return;
  const antes = iso(hoje()); D.meta.dataReferencia = D.meta.geradoEm = h;
  if (!D.config || !D.config.inicioApp) return;
  if (sincroniza()) grava(true);
  const y = scrollY; EW.render(D); scrollTo(0, y);
  if (document.body.classList.contains("ew-folha-on") && F.editId == null) {   /* lançamento em andamento: "Hoje" passa a ser o novo dia; outra data fica como está */
    if (!F.outra && F.data === antes) F.data = iso(hoje()); else F.outra = true;
    redesenha();
  }
}
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") viraDia(); });
addEventListener("pageshow", viraDia); addEventListener("focus", viraDia); setInterval(viraDia, 60000);

/* de onde sai o dinheiro: "debito" = conta principal, "0", "1"… = cartão, "c:<id>" = outra conta (carteira, vale-refeição) */
const ehCartao = o => /^\d+$/.test(o == null ? "" : o), idConta = o => /^c:/.test(o || "") ? o.slice(2) : "";
const contas = () => (D.contas || []).filter(c => !c.arquivada), contaDe = id => (D.contas || []).find(c => c.id === id);
const ondeVale = o => o === "debito" || (ehCartao(o) ? !!D.cartoes[+o] : contas().some(c => c.id === idConta(o)));
const nomeOnde = o => o === "debito" ? (contas().length ? "Conta principal" : "Débito / Pix") : ehCartao(o) ? D.cartoes[+o].nome : (contaDe(idConta(o)) || {}).nome || "Conta";

/* ---------- gravar lançamentos ---------- */
function lanca(o) {
  const ids = [], base = { data: br(o.data), sinal: "+", subcategoria: o.cat || "", natureza: "", origem: "App", observacao: "", tags: "" };
  const desc = (o.desc || "").trim();
  if (idConta(o.onde)) base.conta = idConta(o.onde);
  if (o.tipo === "gasto" && ehCartao(o.onde)) {
    const c = D.cartoes[+o.onde], n = Math.max(1, o.parcelas | 0), tot = Math.round(o.valor * 100), p = Math.floor(tot / n);
    for (let i = 0; i < n; i++) {
      const v = (i === n - 1 ? tot - p * (n - 1) : p) / 100, id = novoId();
      D.lancamentos.push(Object.assign({}, base, { id, descricao: desc || "Compra", valor: v, valorAssinado: v, categoria: "Cartão", cartao: c.nome,
        parcela: n > 1 ? i + 1 : "", totalParcelas: n > 1 ? n : "", vencimentoFatura: br(vencParcela(o.data, c, i)) }));
      ids.push(id);
    }
  } else {
    const id = novoId(), cat = o.tipo === "recebi" ? "Entrada" : o.tipo === "guardei" ? "Economia" : "Diário";
    D.lancamentos.push(Object.assign({}, base, { id, descricao: desc || (o.tipo === "recebi" ? "Entrada" : o.tipo === "guardei" ? "Guardei" : "Gastei"),
      valor: o.valor, valorAssinado: o.valor, categoria: cat, natureza: o.tipo === "recebi" ? "Variável" : "", cartao: "", parcela: "", totalParcelas: "", vencimentoFatura: "" }));
    ids.push(id);
  }
  return ids;
}
const tiraIds = ids => { const fora = D.lancamentos.filter(l => ids.includes(l.id)); D.lancamentos = D.lancamentos.filter(l => !ids.includes(l.id)); return fora; };

/* ---------- folha de lançamento ("+") ----------
   ordem: tipo → valor → descrição → data → onde pagou (seleção) → parcelas (só cartão, entra animada) → salvar */
const F = { tipo: "gasto", valor: "", desc: "", cat: "", data: "", onde: null, parcelas: 1, modo: "total", editId: null, perguntaApagar: false, animaParc: false, animaOnde: false };
const ehEstorno = l => norm(l.origem) === "estorno";
const tipoDe = l => { const c = norm(l.categoria); return c === "entrada" ? "recebi" : c === "economia" ? "guardei" : "gasto"; };
const ondeDe = l => norm(l.categoria) === "cartao" ? String(Math.max(0, D.cartoes.findIndex(c => norm(c.nome) === norm(l.cartao)))) : l.conta && contas().some(c => c.id === l.conta) ? "c:" + l.conta : "debito";
const noCartao = () => F.tipo === "gasto" && ehCartao(F.onde);
/* valor digitado sempre em centavos: 8 → 0,08 · 800 → 8,00 · 8000 → 80,00 (sem precisar da vírgula) */
const centavos = txt => { const d = String(txt || "").replace(/\D/g, "").replace(/^0+/, "").slice(0, 11); return d ? fmtIn(+d / 100) : ""; };
/* C-02: todo campo de dinheiro do app (data-cent) usa a mesma máscara; roda na captura, antes de quem lê o valor */
const CENT = 'data-cent inputmode="numeric" pattern="[0-9]*" placeholder="0,00"';
document.addEventListener("input", ev => { const e = ev.target; if (!e.matches || !e.matches("input[data-cent]")) return;
  e.value = centavos(e.value); try { e.setSelectionRange(e.value.length, e.value.length); } catch (er) {} }, true);
function veu() {
  let v = $("ew-veu");
  if (!v) { v = document.createElement("div"); v.id = "ew-veu"; v.className = "ew-veu"; v.addEventListener("click", fechaFolha); document.body.appendChild(v); }
  return v;
}
function folhaEl() {
  let f = $("ew-folha");
  if (!f) { f = document.createElement("div"); f.id = "ew-folha"; f.className = "ew-folha"; f.setAttribute("role", "dialog"); f.setAttribute("aria-modal", "true"); f.setAttribute("aria-label", "Lançamento");
    document.body.appendChild(f); f.addEventListener("click", cliqueFolha); f.addEventListener("input", digitaFolha); }
  return f;
}
let voltaSim = null;   // "Simular antes": guarda o lançamento em andamento para voltar a ele
function abreFolha(l, manter) {
  if (manter) Object.assign(F, manter);
  else {
    const ult = P.ultimoOnde && ondeVale(P.ultimoOnde) ? P.ultimoOnde : "debito";
    Object.assign(F, { tipo: "gasto", valor: "", desc: "", cat: "", data: iso(hoje()), onde: ult, parcelas: 1, modo: "total", editId: null, perguntaApagar: false, animaParc: false, animaOnde: false, outra: false });
    if (l) Object.assign(F, { tipo: tipoDe(l), valor: fmtIn(l.valor), desc: l.descricao || "", cat: l.subcategoria || "", data: iso(T.parseData(l.data) || hoje()), onde: ondeDe(l), editId: l.id });
    if (l) F.outra = ![iso(hoje()), isoOntem()].includes(F.data);
  }
  const f = folhaEl(); f.innerHTML = folhaHtml(); veu().classList.add("on");
  requestAnimationFrame(() => { f.classList.add("on"); EW.pills(); if (!l && !manter) { const v = $("ew-v"); if (v) v.focus(); } });
  document.documentElement.style.overflow = "hidden"; document.body.classList.add("ew-folha-on");
  const t = $("ew-toast"); if (t) t.classList.remove("on");
}
/* C-08: no iPhone, o teclado que fecha durante a troca de tela deixa a página deslocada para cima (o topo fica sob a barra de status
   e não dá para rolar até ele). Espera o teclado sair (a área visível volta ao tamanho da janela) e só então leva a tela ao topo. */
function aposTeclado(fn) {
  const vv = window.visualViewport; if (!vv || innerHeight - vv.height < 80) { requestAnimationFrame(fn); return; }
  let feito = false; const vai = () => { if (feito) return; feito = true; vv.removeEventListener("resize", vai); setTimeout(fn, 60); };
  vv.addEventListener("resize", vai); setTimeout(vai, 700);
}
function fechaFolha() {
  const f = $("ew-folha"), v = $("ew-veu"); if (f) f.classList.remove("on"); if (v) v.classList.remove("on");
  document.documentElement.style.overflow = ""; document.body.classList.remove("ew-folha-on"); if (document.activeElement) document.activeElement.blur();
}
function ondeLabel(o) {
  if (idConta(o)) return (contaDe(idConta(o)) || {}).separada ? "saldo separado" : F.tipo === "recebi" ? "entra nela" : "sai dela";
  if (o === "debito") return (F.tipo === "recebi" ? "entra na conta " : "sai da conta ") + (F.data === iso(hoje()) ? "hoje" : "em " + br(deIso(F.data)));
  const c = D.cartoes[+o], v = vencParcela(deIso(F.data) || hoje(), c, 0);
  return "fatura de " + br(v).slice(0, 5);
}
/* C-06: família das linhas do mês. Recebi "+", Guardei "E" (Economia); o Gasto mostra para onde vai: "D" (Diários) no débito/Pix,
   "C" (Cartões) no cartão. O "−" como direção genérica fica só na Simulação. */
const chipTipo = v => { const [c, l] = v === "recebi" ? ["entrada", "+"] : v === "guardei" ? ["economia", "E"] : ehCartao(F.onde) ? ["cartao", "C"] : ["diario", "D"];
  return `<span class="v2-chip v2-chip-p ${c} ic" aria-hidden="true">${l}</span>`; };
/* "22 de out. de 2026": a data escolhida, escrita centralizada sobre o seletor nativo (C-05) */
const dataLonga = s => { const d = deIso(s); return d ? d.toLocaleDateString("pt-BR", { day: "numeric", month: "short", year: "numeric" }) : ""; };
const isoOntem = () => { const h = hoje(); return iso(new Date(h.getFullYear(), h.getMonth(), h.getDate() - 1)); };
/* UI v2: cor do pontinho da sugestão = para onde o lançamento vai (como as cores de categoria) */
const corSug = o => o.tipo === "recebi" ? "ent" : o.tipo === "guardei" ? "eco" : ehCartao(o.onde) ? "car" : "dia";
const vazioV = () => !(num(F.valor) > 0);
function parcHtml() {
  const n = F.parcelas, v = num(F.valor), tot = F.modo === "parcela" ? v * n : v, cada = F.modo === "parcela" ? v : v / n;
  return `<div class="ew-parc ${F.animaParc ? "entra" : ""}" id="ew-parc">
    <div class="ew-campo"><span>Parcelas</span><div class="ew-passo"><button type="button" data-ew="p" data-d="-1" aria-label="Menos uma parcela">−</button><b id="ew-p">${n === 1 ? "À vista" : n + "x"}</b><button type="button" data-ew="p" data-d="1" aria-label="Mais uma parcela">+</button></div></div>
    ${n > 1 ? `<div class="ew-campo"><span>O valor digitado é</span><div class="ew-seg ew-seg-sm" role="group" aria-label="O valor digitado é"><button type="button" data-ew="modo" data-v="total" aria-pressed="${F.modo === "total"}">O total da compra</button><button type="button" data-ew="modo" data-v="parcela" aria-pressed="${F.modo === "parcela"}">O valor da parcela</button></div></div>
      <p class="ew-nota" id="ew-pres">${v > 0 ? n + "x de " + fmt(cada) + " · total " + fmt(tot) : "Digite o valor acima."}</p>` : ""}
  </div>`;
}
function folhaHtml() {
  const L = F.editId != null ? D.lancamentos.find(l => l.id === F.editId) : null;
  const doGasto = F.tipo === "gasto", ondes = ["debito"].concat(contas().map(c => "c:" + c.id), doGasto ? D.cartoes.map((c, i) => String(i)) : []), ondeAt = !doGasto && ehCartao(F.onde) ? "debito" : F.onde;
  const tipos = [["gasto", "Gastei"], ["recebi", "Recebi"], ["guardei", "Guardei"]];
  const temIrmas = L && +L.totalParcelas > 1, est = L && ehEstorno(L);   // estorno: só valor, nome, categoria e data mudam
  const rotulo = L ? "Salvar alterações" : F.tipo === "recebi" ? "Salvar entrada" : F.tipo === "guardei" ? "Salvar economia" : "Salvar saída";
  /* C-10: sem o botão fechar; o seletor de tipo ocupa a linha toda. Fecha tocando fora da folha (véu) ou com Escape */
  return `<div class="ew-pega" aria-hidden="true"></div>
${est ? "" : `<div class="ew-fh"><div class="ew-seg ew-tipos seg ics" role="group" aria-label="Tipo" data-segid="ew-tipo">${tipos.map(([v, t]) => `<button type="button" data-ew="tipo" data-v="${v}" aria-pressed="${F.tipo === v}">${chipTipo(v)}<span>${t}</span></button>`).join("")}</div></div>`}
${L ? `<h3 class="ew-edit-t">${est ? "Editar estorno" : "Editar lançamento"}</h3>` : ""}
<div class="ew-valor ${vazioV() ? "vazio" : ""}"><span class="ew-rs">R$</span><span class="ew-vbox"><span class="ew-vm" aria-hidden="true">${esc(F.valor || "0,00")}</span><input id="ew-v" inputmode="numeric" pattern="[0-9]*" placeholder="0,00" autocomplete="off" aria-label="Valor" value="${esc(F.valor)}"></span></div>
<label class="ew-campo ew-desc"><span class="ew-sr">${F.tipo === "recebi" ? "De onde veio? (opcional)" : F.tipo === "guardei" ? "Onde guardou? (opcional)" : "O que foi? (opcional)"}</span><input id="ew-d" autocomplete="off" enterkeyhint="done" placeholder="${F.tipo === "recebi" ? "De onde veio? (opcional)" : F.tipo === "guardei" ? "Onde guardou? (opcional)" : "O que foi? (opcional)"}" value="${esc(F.desc)}"></label>
<div class="ew-sug" id="ew-sug">${sugHtml()}</div>
<button type="button" class="ew-catl" data-ew="cat"><span class="ew-catl-r">Categoria</span><span class="ew-catl-v ${F.cat ? "on" : ""}">${F.cat ? dotCat(F.cat) + esc(F.cat) : "Sem categoria"}</span><span class="chev" aria-hidden="true">›</span></button>
<div class="ew-dias" role="group" aria-label="Data">${[["hoje", "Hoje"], ["ontem", "Ontem"], ["outra", "Outra data"]].map(([v, t]) => { const on = v === "outra" ? F.outra : !F.outra && F.data === (v === "hoje" ? iso(hoje()) : isoOntem());
  return `<button type="button" data-ew="dia" data-v="${v}" aria-pressed="${on}">${t}</button>`; }).join("")}</div>
${F.outra ? `<label class="ew-campo ew-dt-l"><span class="ew-sr">Data</span><span class="ew-dt-box"><span class="ew-dt-txt" aria-hidden="true">${dataLonga(F.data)}</span><input id="ew-dt" type="date" value="${esc(F.data)}"></span></label>` : ""}
${(doGasto && !est) || (!doGasto && contas().length) ? `<div class="ew-ondeb ${F.animaOnde ? "entra" : ""}" id="ew-ondeb"><div class="ew-campo"><span>${doGasto ? "Onde pagou?" : F.tipo === "recebi" ? "Entrou em qual conta?" : "Saiu de qual conta?"}</span></div>
  <div class="ew-onde" role="radiogroup" aria-label="Onde pagou">${ondes.map(o => `<button type="button" role="radio" data-ew="onde" data-o="${o}" aria-checked="${ondeAt === o}" class="${ondeAt === o ? "on" : ""}"><span class="ew-cdot ${ehCartao(o) ? "pal-" + corDe(+o) : "deb"}"></span><span>${esc(nomeOnde(o))}<small>${esc(ondeLabel(o))}</small></span></button>`).join("")}</div>
  ${noCartao() && !L ? parcHtml() : ""}</div>` : ""}
${temIrmas ? `<p class="ew-nota">Parcela ${L.parcela}/${L.totalParcelas}: a alteração vale só para esta parcela.</p>` : ""}
<button type="button" class="ew-salvar ${vazioV() ? "vazio" : ""}" data-ew="salvar">${rotulo}</button>
${L ? "" : `<button type="button" class="ew-lnk ew-sim" data-ew="simular">Simular antes de lançar ›</button>`}
${L && !est && norm(L.categoria) === "cartao" && +L.valor > 0 ? `<button type="button" class="ew-lnk ew-sim" data-ew="estorno">Registrar estorno ›</button>` : ""}
${L ? (F.perguntaApagar && temIrmas
  ? `<button type="button" class="ew-perigo" data-ew="apagar" data-q="uma">Apagar só esta parcela</button><button type="button" class="ew-perigo" data-ew="apagar" data-q="todas">Apagar as ${L.totalParcelas} parcelas</button>`
  : `<button type="button" class="ew-perigo" data-ew="apagar">Apagar</button>`) : ""}`;
}
const corDe = i => { const c = D.cartoes[i] && D.cartoes[i].cor; return c !== undefined && c !== "" && c !== null && !isNaN(+c) ? +c % 6 : i % 6; };
function indiceDesc() {
  const m = new Map();
  D.lancamentos.forEach(l => {
    if (l.origem === "onboarding" || ehEstorno(l) || !l.descricao) return;
    const k = norm(l.descricao), o = m.get(k) || { txt: l.descricao, n: 0, onde: ondeDe(l), tipo: tipoDe(l), id: 0 };
    o.n++; if ((+l.id || 0) >= o.id) { o.id = +l.id || 0; o.onde = ondeDe(l); o.tipo = tipoDe(l); o.txt = l.descricao; } m.set(k, o);
  });
  return [...m.values()];
}
function sugHtml() {
  const q = norm(F.desc); if (!q) return "";
  return indiceDesc().filter(o => o.tipo === F.tipo && norm(o.txt) !== q && norm(o.txt).includes(q))
    .sort((a, b) => (norm(b.txt).startsWith(q) - norm(a.txt).startsWith(q)) || b.n - a.n).slice(0, 4)
    .map(o => `<button type="button" data-ew="sug" data-t="${esc(o.txt)}" data-o="${o.onde}"><i class="ew-sd sd-${corSug(o)}" aria-hidden="true"></i>${esc(o.txt)}</button>`).join("");
}
function digitaFolha(ev) {
  const id = ev.target.id;
  if (id === "ew-v") { F.valor = centavos(ev.target.value); ev.target.value = F.valor; try { ev.target.setSelectionRange(F.valor.length, F.valor.length); } catch (e) {}
    const vm = document.querySelector("#ew-folha .ew-vm"); if (vm) vm.textContent = F.valor || "0,00";
    document.querySelectorAll("#ew-folha .ew-valor, #ew-folha .ew-salvar").forEach(e => e.classList.toggle("vazio", vazioV()));
    const r = $("ew-pres"); if (r && F.parcelas > 1) { const v = num(F.valor), n = F.parcelas; r.textContent = v > 0 ? n + "x de " + fmt(F.modo === "parcela" ? v : v / n) + " · total " + fmt(F.modo === "parcela" ? v * n : v) : "Digite o valor acima."; } }
  else if (id === "ew-d") { F.desc = ev.target.value; const s = $("ew-sug"); if (s) s.innerHTML = sugHtml(); }
  else if (id === "ew-dt") { F.data = ev.target.value || iso(hoje()); redesenha(); }
}
function redesenha() {
  const f = $("ew-folha"), foco = document.activeElement && document.activeElement.id, top = f.scrollTop;
  f.innerHTML = folhaHtml(); f.scrollTop = top; F.animaParc = F.animaOnde = false; EW.pills();
  if (foco && $(foco) && foco !== "ew-dt") { const e = $(foco); e.focus(); try { e.setSelectionRange(e.value.length, e.value.length); } catch (er) {} }
}
/* a folha muda de altura animada: mede antes, redesenha, mede depois e anima entre as duas */
function animaAltura(muda) {
  const f = $("ew-folha");
  if (!f || matchMedia("(prefers-reduced-motion: reduce)").matches) return muda();
  const h0 = f.offsetHeight; muda(); const h1 = f.offsetHeight; if (Math.abs(h1 - h0) < 2) return;
  clearTimeout(f.tAlt); f.style.transition = "none"; f.style.height = h0 + "px"; void f.offsetHeight;
  f.style.transition = ""; f.classList.add("alt"); f.style.height = h1 + "px";
  f.tAlt = setTimeout(() => { f.classList.remove("alt"); f.style.height = ""; }, 360);
}
/* C-09: com cartão a linha de Parcelas entra (desliza e aparece); voltando ao débito, ela sai do mesmo jeito antes da folha recolher */
function trocaParcelas(antes) {
  const pc = $("ew-parc"), sai = antes && !noCartao() && pc;
  if (sai && !matchMedia("(prefers-reduced-motion: reduce)").matches) { pc.classList.add("sai"); setTimeout(() => animaAltura(redesenha), 200); return; }
  animaAltura(redesenha);
  const nova = $("ew-parc"); if (nova && !antes) setTimeout(() => nova.scrollIntoView({ block: "nearest", behavior: "smooth" }), 60);
}
/* C-11: trocar o tipo também anima a altura; o "Onde pagou?" entra e sai do mesmo jeito que as Parcelas (C-09) */
function trocaTipo(v) {
  if (v === F.tipo) return;
  const ant = F.tipo, ob = $("ew-ondeb"); F.tipo = v; F.perguntaApagar = false; F.animaOnde = v === "gasto";
  if (ant === "gasto" && ob && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.querySelectorAll("#ew-folha .ew-tipos button").forEach(x => x.setAttribute("aria-pressed", x.dataset.v === v)); EW.pills();
    ob.classList.add("sai"); setTimeout(() => animaAltura(redesenha), 200); return; }
  animaAltura(redesenha);
}
function cliqueFolha(ev) {
  if (ev.target.id === "ew-dt" && ev.target.showPicker) { try { ev.target.showPicker(); } catch (e) {} }   // no computador, o calendário abre em qualquer ponto da caixa
  const b = ev.target.closest("[data-ew]"); if (!b) return;
  const a = b.dataset.ew;
  if (a === "simular") { voltaSim = { F: JSON.parse(JSON.stringify(F)), tab: EW.UI.tab }; fechaFolha(); EW.mostra("simulacao");
    const vb = $("ew-sim-volta"); if (vb) vb.textContent = "‹ Voltar ao lançamento";
    aposTeclado(() => scrollTo(0, 0)); }
  else if (a === "tipo") trocaTipo(b.dataset.v);
  else if (a === "cat") abreCat(F.cat, nome => { F.cat = nome; redesenha(); });
  else if (a === "onde") { const antes = noCartao(); F.onde = b.dataset.o; if (!noCartao()) { F.parcelas = 1; F.modo = "total"; } F.animaParc = !antes && noCartao(); trocaParcelas(antes); }
  else if (a === "p") { F.parcelas = Math.max(1, Math.min(48, F.parcelas + (+b.dataset.d))); if (F.parcelas === 1) F.modo = "total"; redesenha(); }
  else if (a === "modo") { F.modo = b.dataset.v; redesenha(); }
  else if (a === "dia") { const v = b.dataset.v;
    if (v === "outra") { F.outra = true; redesenha(); const d = $("ew-dt"); if (d) d.scrollIntoView({ block: "nearest" }); }
    else { F.outra = false; F.data = v === "hoje" ? iso(hoje()) : isoOntem(); redesenha(); } }
  else if (a === "sug") { F.desc = b.dataset.t; const antes = noCartao();
    if (F.tipo === "gasto" && b.dataset.o && ondeVale(b.dataset.o)) { F.onde = b.dataset.o; if (!noCartao()) { F.parcelas = 1; F.modo = "total"; } F.animaParc = !antes && noCartao(); }
    trocaParcelas(antes); }
  else if (a === "salvar") salvar();
  else if (a === "estorno") abreEstorno(F.editId);
  else if (a === "apagar") apagar(b.dataset.q);
}
function salvar() {
  const v = num(F.valor);
  if (!(v > 0)) { toast("Digite o valor."); const e = $("ew-v"); if (e) e.focus(); return; }
  if (F.tipo === "gasto" && F.onde == null) { toast("Escolha onde pagou."); return; }
  const data = deIso(F.data) || hoje(), onde = F.tipo === "gasto" ? F.onde : ehCartao(F.onde) || F.onde == null ? "debito" : F.onde;
  if (F.tipo === "gasto") { P.ultimoOnde = onde; salvaP(); }
  if (F.editId != null) {
    const l = D.lancamentos.find(x => x.id === F.editId); if (!l) return fechaFolha();
    const antes = JSON.parse(JSON.stringify(l));
    l.valor = v; l.valorAssinado = ehEstorno(l) ? -v : v; l.descricao = F.desc.trim() || l.descricao; l.data = br(data); l.subcategoria = F.cat || "";
    if (!ehEstorno(l)) { if (idConta(onde)) l.conta = idConta(onde); else if (!(contaDe(l.conta) || {}).arquivada) delete l.conta; }
    const catAntes = norm(l.categoria);
    if (F.tipo === "recebi") Object.assign(l, { categoria: "Entrada", cartao: "", vencimentoFatura: "", natureza: catAntes === "entrada" ? l.natureza : "Variável" });
    else if (F.tipo === "guardei") Object.assign(l, { categoria: "Economia", cartao: "", vencimentoFatura: "" });
    else if (!ehCartao(onde)) Object.assign(l, { categoria: catAntes === "saida" ? l.categoria : "Diário", cartao: "", vencimentoFatura: "", parcela: catAntes === "cartao" ? "" : l.parcela, totalParcelas: catAntes === "cartao" ? "" : l.totalParcelas });
    else { const c = D.cartoes[+onde]; Object.assign(l, { categoria: "Cartão", cartao: c.nome, vencimentoFatura: br(vencParcela(data, c, Math.max(0, (+l.parcela || 1) - 1))) }); }
    fechaFolha(); aplica();
    toast("Lançamento alterado.", () => { Object.assign(l, antes); aplica(); });
    return;
  }
  const n = noCartao() ? F.parcelas : 1, total = F.modo === "parcela" && n > 1 ? Math.round(v * n * 100) / 100 : v;
  const ids = lanca({ tipo: F.tipo, valor: total, desc: F.desc, cat: F.cat, data, onde, parcelas: n });
  fechaFolha(); aplica(); voltaSim = null;
  const L = D.lancamentos.find(l => l.id === ids[0]);
  const onde_ = F.tipo !== "gasto" ? (F.tipo === "recebi" ? "entrada" : "economia") + (idConta(onde) ? " · " + nomeOnde(onde) : "") : onde === "debito" ? "débito/Pix" : idConta(onde) ? nomeOnde(onde) : D.cartoes[+onde].nome + " · fatura " + L.vencimentoFatura.slice(0, 5);
  toast(fmt(total) + " · " + onde_ + (ids.length > 1 ? " · " + ids.length + "x" : ""), () => { tiraIds(ids); aplica(); });
}
/* volta da simulação para o lançamento que estava sendo feito */
function voltaDaSimulacao() {
  const v = voltaSim; voltaSim = null; const vb = $("ew-sim-volta"); if (vb) vb.textContent = "‹ Voltar";
  EW.mostra(v && v.tab && v.tab !== "simulacao" ? v.tab : "resumo");
  if (v) abreFolha(null, v.F);
}
function apagar(q) {
  const l = D.lancamentos.find(x => x.id === F.editId); if (!l) return fechaFolha();
  if (+l.totalParcelas > 1 && !q) { F.perguntaApagar = true; redesenha(); return; }
  let ids = [l.id];
  if (q === "todas") ids = D.lancamentos.filter(x => norm(x.descricao) === norm(l.descricao) && x.data === l.data && +x.totalParcelas === +l.totalParcelas && norm(x.cartao) === norm(l.cartao)).map(x => x.id);
  const fora = tiraIds(ids); fechaFolha(); aplica();
  toast(ids.length > 1 ? ids.length + " parcelas apagadas." : "Lançamento apagado.", () => { D.lancamentos.push(...fora); D.lancamentos.sort((a, b) => a.id - b.id); aplica(); });
}
document.addEventListener("keydown", ev => { if (ev.key !== "Escape") return;
  if (catAberta()) fechaCat(); else if ($("ew-folha") && $("ew-folha").classList.contains("on")) fechaFolha(); });

/* ---------- contas fixas do dia: confirmar com um toque ---------- */
/* quais estão pendentes é conta do motor (inclui as de meses anteriores que ninguém confirmou) */
const contasPendentes = () => T.contasPendentesDe(D).map(p => ({ f: D.fixos[p.f.i], quando: p.venc, k: p.k, anterior: p.anterior }));
const MAX_CONTAS = 6;
function contasHtml() {
  const ps = contasPendentes(); if (!ps.length) return "";
  const h = hoje(), resto = ps.length - MAX_CONTAS;
  return `<div class="card" id="ew-contas"><h3>Contas para confirmar</h3>${ps.slice(0, MAX_CONTAS).map(({ f, quando, anterior }, i) => {
    const ent = norm(f.categoria) === "entrada", hj = +quando === +new Date(h.getFullYear(), h.getMonth(), h.getDate()), em = anterior ? "em " + br(quando).slice(0, 5) : "dia " + quando.getDate();
    return `<div class="ew-conta"><span class="t">${esc(f.descricao)}<small>${ent ? (hj ? "cai hoje" : "caiu " + em) : (hj ? "vence hoje" : "venceu " + em)}${norm(f.valorVariavel) === "sim" ? " · valor varia: confira" : ""}</small>
      ${anterior ? `<button type="button" class="ew-disp" data-ewdisp="${i}" aria-label="Dispensar ${esc(f.descricao)} de ${br(quando).slice(3)}">Dispensar</button>` : ""}</span>
      <input ${CENT} aria-label="Valor de ${esc(f.descricao)}" data-ewc="${i}" value="${esc(fmtIn(num(f.valor)))}">
      <button type="button" data-ewconf="${i}">${ent ? "Recebi ✓" : "Pago ✓"}</button></div>`; }).join("")}
    ${resto > 0 ? `<p class="ew-nota">E mais ${resto}: ${resto === 1 ? "aparece" : "aparecem"} conforme você confirma.</p>` : ""}</div>`;
}
document.addEventListener("click", ev => {
  /* dispensar: a conta de um mês anterior não aconteceu (ou já está no saldo); sai da lista e da projeção */
  const x = ev.target.closest("[data-ewdisp]");
  if (x) { const p = contasPendentes()[+x.dataset.ewdisp]; if (!p) return; const c = p.f.id + "|" + p.k;
    D.contasDispensadas = (D.contasDispensadas || []).concat(c); aplica();
    toast(p.f.descricao + " dispensada.", () => { D.contasDispensadas = D.contasDispensadas.filter(y => y !== c); aplica(); }); return; }
  const b = ev.target.closest("[data-ewconf]"); if (!b) return;
  const i = +b.dataset.ewconf, p = contasPendentes()[i]; if (!p) return;
  const inp = document.querySelector(`[data-ewc="${i}"]`), v = num(inp ? inp.value : p.f.valor);
  if (!(v > 0)) { toast("Digite o valor."); return; }
  const id = novoId();
  D.lancamentos.push({ id, fixoId: p.f.id, data: br(p.quando), descricao: p.f.descricao, valor: v, valorAssinado: v, sinal: "+", categoria: p.f.categoria, subcategoria: p.f.subcategoria || "", natureza: "Fixa",
    cartao: "", parcela: "", totalParcelas: "", vencimentoFatura: "", origem: "Fixo", observacao: "", tags: "" });
  aplica(); toast(p.f.descricao + " · " + fmt(v), () => { tiraIds([id]); aplica(); });
});

/* ---------- categorias: detalhe opcional de qualquer lançamento ----------
   A lista fica nos dados do app (vai junto no backup); a categoria do lançamento mora no campo "subcategoria", que o motor não usa.
   Herói, previsão e médias não dependem de categoria. */
const CAT_INICIAIS = ["Moradia", "Transporte", "Lazer", "Assinaturas", "Alimentação", "Contas", "Saúde"], NCOR = 8;
const cats = () => { if (!Array.isArray(D.categorias)) D.categorias = CAT_INICIAIS.map((nome, i) => ({ nome, cor: i % NCOR })); return D.categorias; };
const dotCat = nome => { const c = cats().find(x => x.nome === nome); return `<i class="ew-cdt ${c ? "c" + (+c.cor % NCOR) : "sem"}" aria-hidden="true"></i>`; };
/* nova categoria: próxima cor da paleta; nome repetido (sem olhar acento e caixa) devolve a que já existe */
function criaCat(nome) {
  nome = String(nome || "").trim().replace(/\s+/g, " "); if (!nome) return "";
  const ja = cats().find(c => norm(c.nome) === norm(nome)); if (ja) return ja.nome;
  cats().push({ nome, cor: cats().length % NCOR }); grava(); return nome;
}
/* folha de categoria (Lançar, Colocar em dia, contas fixas): busca sem acento, "Sem categoria" primeiro, "Nova categoria" no fim.
   A mesma folha serve ao "Repetir um lançamento" do Colocar em dia. */
let FC = null;
const ICBUSCA = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="7" cy="7" r="5" stroke="currentColor" stroke-width="1.7"/><path d="M11 11l3 3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>';
function catEl() {
  let f = $("ew-cfolha");
  if (!f) { const v = document.createElement("div"); v.id = "ew-cveu"; v.className = "v2-veu ew-cveu"; v.addEventListener("click", fechaCat); document.body.appendChild(v);
    f = document.createElement("div"); f.id = "ew-cfolha"; f.className = "v2-folha ew-cfolha"; f.setAttribute("role", "dialog"); f.setAttribute("aria-modal", "true"); document.body.appendChild(f);
    f.addEventListener("click", cliqueCat);
    f.addEventListener("input", ev => { if (FC && FC.modo === "pag") { digitaPag(ev.target); return; } if (FC && FC.modo === "est") { digitaEstorno(ev.target); return; } if (FC && FC.campos) { const k = ev.target.dataset.c; if (k) FC.campos[k] = ev.target.value; return; } if (ev.target.id === "ew-cbusca") { FC.busca = ev.target.value; const l = $("ew-clista"); if (l) l.innerHTML = listaCat(); } });
    f.addEventListener("keydown", ev => { if (ev.key === "Enter" && ev.target.id === "ew-cnova") { ev.preventDefault(); confirmaNova(); } }); }
  return f;
}
const catAberta = () => !!($("ew-cfolha") && $("ew-cfolha").classList.contains("on"));
const cabFolha = (t, s) => `<div class="v2-pega" aria-hidden="true"></div><div class="v2-fo-h"><span class="v2-li-t"><b>${t}</b><small>${s}</small></span><button type="button" class="v2-x" data-ewcat="fecha" aria-label="Fechar">✕</button></div>`;
function abreCat(atual, escolhe) { FC = { modo: "cat", atual: atual || "", escolhe, busca: "", novo: false }; mostraCat(); }
function mostraCat() {
  const f = catEl(); f.setAttribute("aria-label", FC.modo === "rep" ? "Repetir um lançamento" : FC.modo === "pag" ? "Paguei a fatura" : FC.modo === "est" ? "Registrar estorno" : FC.modo === "conta" ? "Conta" : FC.modo === "transf" ? "Transferir" : "Categoria"); f.innerHTML = htmlCat();
  $("ew-cveu").classList.add("on"); requestAnimationFrame(() => f.classList.add("on"));
}
function fechaCat() { const f = $("ew-cfolha"), v = $("ew-cveu"); if (f) f.classList.remove("on"); if (v) v.classList.remove("on"); FC = null; }
function htmlCat() {
  if (FC.modo === "pag") return htmlPag();
  if (FC.modo === "est") return htmlEstorno();
  if (FC.modo === "conta") return htmlConta();
  if (FC.modo === "transf") return htmlTransf();
  if (FC.modo === "rep") return cabFolha("Repetir um lançamento", "Vai para " + esc(FC.destino)) + `<div class="v2-fo-l">${FC.itens.map((o, i) => `<button type="button" class="v2-fo-i ew-fo-b" data-ewcat="rep" data-i="${i}"><span class="v2-chip ${o.cr ? "cartao" : "diario"}" aria-hidden="true">${o.cr ? "C" : "D"}</span><span class="v2-li-t"><b>${esc(o.desc)}</b><small>${o.cr ? "Crédito" : "Débito"}${o.cat ? " · " + esc(o.cat) : ""} · ${esc(o.quando)}</small></span><span class="v2-li-v num">${fmt(o.v / 100)}</span></button>`).join("") || '<p class="v2-nota">Nenhum lançamento recente.</p>'}</div>`;
  if (FC.novo) return cabFolha("Nova categoria", "Ganha uma cor automática") + `<label class="ew-busca"><input id="ew-cnova" placeholder="Nome da categoria" autocomplete="off" enterkeyhint="done" value="${esc(FC.busca)}" aria-label="Nome da categoria"></label>
    <div class="ew-cbts"><button type="button" class="ob-voltar" data-ewcat="cancela">Cancelar</button><button type="button" class="ew-salvar" data-ewcat="cria">Criar</button></div>`;
  return cabFolha("Categoria", "Opcional") + `<label class="ew-busca">${ICBUSCA}<input id="ew-cbusca" placeholder="Buscar categoria" autocomplete="off" aria-label="Buscar categoria" value="${esc(FC.busca)}"></label><div class="v2-fo-l" id="ew-clista">${listaCat()}</div>`;
}
function listaCat() {
  const q = norm(FC.busca), ls = cats().filter(c => !q || norm(c.nome).includes(q)), ok = '<span class="ew-cok" aria-hidden="true">✓</span>';
  return (q ? "" : `<button type="button" class="v2-fo-i ew-fo-b" data-ewcat="sel" data-c=""><i class="ew-cdt sem" aria-hidden="true"></i><span class="v2-li-t"><b>Sem categoria</b></span>${FC.atual ? "" : ok}</button>`)
    + ls.map(c => `<button type="button" class="v2-fo-i ew-fo-b" data-ewcat="sel" data-c="${esc(c.nome)}">${dotCat(c.nome)}<span class="v2-li-t"><b>${esc(c.nome)}</b></span>${c.nome === FC.atual ? ok : ""}</button>`).join("")
    + (ls.length || !q ? "" : `<p class="v2-nota">Nenhuma categoria com esse nome.</p>`)
    + `<button type="button" class="v2-fo-i ew-fo-b ew-cnova-b" data-ewcat="novo"><span class="ew-cdt mais" aria-hidden="true">+</span><span class="v2-li-t"><b>Nova categoria${q ? " “" + esc(FC.busca.trim()) + "”" : ""}</b></span></button>`;
}
function confirmaNova() { const i = $("ew-cnova"), nome = criaCat(i ? i.value : ""); if (!nome) { if (i) i.focus(); return; } const e = FC.escolhe; fechaCat(); if (e) e(nome); }
function cliqueCat(ev) {
  const b = ev.target.closest("[data-ewcat]"); if (!b || !FC) return; const a = b.dataset.ewcat;
  if (a === "fecha") fechaCat();
  else if (a === "sel") { const e = FC.escolhe; fechaCat(); if (e) e(b.dataset.c); }
  else if (a === "novo") { FC.novo = true; FC.busca = FC.busca.trim(); $("ew-cfolha").innerHTML = htmlCat(); const i = $("ew-cnova"); if (i) i.focus(); }
  else if (a === "cancela") { FC.novo = false; $("ew-cfolha").innerHTML = htmlCat(); }
  else if (a === "cria") confirmaNova();
  else if (a === "paga") salvaPag();
  else if (a === "estorna") salvaEstorno();
  else if (a === "conta") salvaConta(); else if (a === "tiraconta") tiraConta(); else if (a === "transfere") salvaTransf();
  else if (a === "rep") { const o = FC.itens[+b.dataset.i], e = FC.escolhe; fechaCat(); if (e) e(o); }
}

/* ---------- "Paguei a fatura" ----------
   Aponta um pagamento feito antes do vencimento (inteiro ou uma parte). O dinheiro sai do saldo na data do pagamento e, no
   vencimento, só o que faltar. A sobra do mês não muda: a compra é a mesma, só a data de sair da conta é outra. */
function faturaDoCartao(n, k) {
  const I = (EW.R.cartoes || [{ cartao: EW.R.fat.cartao, fat: EW.R.fat, fechada: EW.R.fechada }]).find(x => x.cartao.n === n);
  return I ? [I.fat, I.fechada].find(f => f && f.k === k) : null;
}
function abrePag(n, k) {
  const f = faturaDoCartao(n, k), c = D.cartoes.find(x => norm(x.nome) === n); if (!f || !c) return;
  FC = { modo: "pag", c: c.nome, k, venc: f.venc, falta: f.falta, valor: f.falta > 0 ? fmtIn(f.falta) : "", data: iso(hoje()), noSaldo: false }; mostraCat();
}
/* o saldo informado no mesmo dia pode já contar este pagamento (só a pessoa sabe); o informado depois dele com certeza conta */
function saldoInformado() {
  const d = deIso(FC.data); if (!d) return "";
  const ds = D.conciliacoes.filter(x => ["conta", "saldo inicial"].includes(norm(x.tipo))).map(x => T.parseData(x.data)).filter(Boolean);
  return ds.some(x => x > d) ? "depois" : ds.some(x => +x === +d) ? "mesmo" : "";
}
function notaPag() {
  const v = num(FC.valor), dif = r2(v - FC.falta), inf = saldoInformado();
  return [v > 0 && dif < -0.004 ? "Vai ficar faltando " + fmt(-dif) + ", que sai da conta no vencimento." : v > 0 && dif > 0.004 ? fmt(dif) + " a mais do que está lançado. Se faltou lançar uma compra, lance: ela entra nesta fatura já paga." : "",
    inf === "depois" ? "Você informou o saldo depois dessa data. Ele já conta este pagamento e não vai mudar." : ""].filter(Boolean).map(t => `<p class="ew-nota">${t}</p>`).join("");
}
function htmlPag() {
  return cabFolha("Paguei a fatura", esc(FC.c) + " · vence em " + br(FC.venc)) + `<div class="ew-pag">
    <label class="ew-campo"><span>Valor pago (R$)</span><input id="ew-pg-v" ${CENT} autocomplete="off" value="${esc(FC.valor)}"></label>
    <label class="ew-campo"><span>Data do pagamento</span><input id="ew-pg-d" type="date" max="${iso(hoje())}" value="${esc(FC.data)}"></label>
    <label class="ew-pg-s" id="ew-pg-sl" ${saldoInformado() === "mesmo" ? "" : "hidden"}><input type="checkbox" id="ew-pg-s"><span>O saldo que informei nesse dia já desconta este pagamento</span></label>
    <div id="ew-pg-n">${notaPag()}</div></div>
    <div class="ew-cbts"><button type="button" class="ob-voltar" data-ewcat="fecha">Cancelar</button><button type="button" class="ew-salvar" data-ewcat="paga">Salvar</button></div>`;
}
function digitaPag(e) {
  if (e.id === "ew-pg-v") FC.valor = e.value; else if (e.id === "ew-pg-d") FC.data = e.value; else if (e.id === "ew-pg-s") FC.noSaldo = e.checked;
  $("ew-pg-sl").hidden = saldoInformado() !== "mesmo"; $("ew-pg-n").innerHTML = notaPag();
}
function salvaPag() {
  const v = num(FC.valor), d = deIso(FC.data);
  if (!(v > 0)) { toast("Digite o valor."); return; }
  if (!d || d > hoje()) { toast("Escolha a data do pagamento, até hoje."); return; }
  const p = { id: novoId(), cartao: FC.c, mes: FC.k, data: br(d), valor: v }; if (FC.noSaldo && saldoInformado() === "mesmo") p.noSaldo = true;
  const falta = r2(FC.falta - v); fechaCat();
  D.pagamentosFatura = (D.pagamentosFatura || []).concat(p); aplica();
  toast(falta > 0.004 ? "Pago " + fmt(v) + ", faltam " + fmt(falta) + "." : "Fatura paga · " + fmt(v), () => { tiraPag(p.id); aplica(); });
}
const tiraPag = id => { D.pagamentosFatura = (D.pagamentosFatura || []).filter(p => p.id !== id); };
document.addEventListener("click", ev => {
  const b = ev.target.closest("[data-ewpag]"); if (b) { abrePag(b.dataset.c, b.dataset.ewpag); return; }
  const x = ev.target.closest("[data-ewpagx]"); if (!x) return;
  const p = (D.pagamentosFatura || []).find(y => String(y.id) === x.dataset.ewpagx); if (!p) return;
  tiraPag(p.id); aplica(); toast("Pagamento desfeito.", () => { D.pagamentosFatura.push(p); aplica(); });
});

/* ---------- estorno de uma compra no cartão ----------
   Vira um lançamento negativo na fatura em que o crédito cai: abate a fatura, a sobra do mês dela e o gasto da categoria.
   Numa compra parcelada, a loja costuma devolver o total de uma vez e as parcelas continuam vindo: por isso o valor sugerido é o total. */
function abreEstorno(id) {
  const l = D.lancamentos.find(x => x.id === id); if (!l) return;
  const irmas = +l.totalParcelas > 1 ? D.lancamentos.filter(x => norm(x.descricao) === norm(l.descricao) && x.data === l.data && +x.totalParcelas === +l.totalParcelas && norm(x.cartao) === norm(l.cartao)) : [l];
  FC = { modo: "est", l, valor: fmtIn(irmas.reduce((a, x) => a + num(x.valor), 0)), data: iso(hoje()) }; fechaFolha(); mostraCat();
}
const vencEstorno = () => { const c = D.cartoes.find(x => norm(x.nome) === norm(FC.l.cartao)) || D.cartoes[0], d = deIso(FC.data); return c && d ? vencParcela(d, c, 0) : null; };
const notaEstorno = () => { const v = vencEstorno(); return v ? `<p class="ew-nota">Entra como crédito na fatura que vence em ${br(v)}.</p>` : ""; };
function htmlEstorno() {
  return cabFolha("Registrar estorno", esc(FC.l.descricao) + " · " + esc(FC.l.cartao)) + `<div class="ew-pag">
    <label class="ew-campo"><span>Valor devolvido (R$)</span><input id="ew-es-v" ${CENT} autocomplete="off" value="${esc(FC.valor)}"></label>
    <label class="ew-campo"><span>Data do estorno</span><input id="ew-es-d" type="date" max="${iso(hoje())}" value="${esc(FC.data)}"></label>
    <div id="ew-es-n">${notaEstorno()}</div></div>
    <div class="ew-cbts"><button type="button" class="ob-voltar" data-ewcat="fecha">Cancelar</button><button type="button" class="ew-salvar" data-ewcat="estorna">Salvar</button></div>`;
}
function digitaEstorno(e) { if (e.id === "ew-es-v") FC.valor = e.value; else if (e.id === "ew-es-d") { FC.data = e.value; $("ew-es-n").innerHTML = notaEstorno(); } }
function salvaEstorno() {
  const v = num(FC.valor), d = deIso(FC.data), venc = vencEstorno(), l = FC.l;
  if (!(v > 0)) { toast("Digite o valor."); return; }
  if (!venc || d > hoje()) { toast("Escolha a data do estorno, até hoje."); return; }
  const id = novoId();
  D.lancamentos.push({ id, data: br(d), descricao: "Estorno: " + l.descricao, valor: v, valorAssinado: -v, sinal: "-", categoria: "Cartão", subcategoria: l.subcategoria || "", natureza: "", cartao: l.cartao,
    parcela: "", totalParcelas: "", vencimentoFatura: br(venc), origem: "Estorno", observacao: "estorno de uma compra de " + l.data, tags: "" });
  fechaCat(); aplica(); toast("Estorno de " + fmt(v) + " · fatura " + br(venc).slice(0, 5), () => { tiraIds([id]); aplica(); });
}

/* ---------- várias contas ----------
   A conta principal não fica na lista: é o saldo total menos as outras que entram nele. Fatura, contas fixas e previsão saem sempre dela.
   Conta separada (vale-refeição) tem saldo próprio e não entra no saldo, na sobra nem na previsão; o gasto aparece só em Gastos por categoria. */
function abreContas() {
  const cs = contas(), S = T.saldosContasDe(D), sinal = v => (v < 0 ? "−" : "") + fmt(Math.abs(v));
  const li = (attr, letra, nome, meta, v) => `<button type="button" class="v2-li" ${attr}><span class="v2-chip neu" aria-hidden="true">${esc(letra)}</span><span class="v2-li-t"><b>${esc(nome)}</b><small>${meta}</small></span><span class="v2-li-v num ${v < 0 ? "neg" : ""}">${sinal(v)}</span></button>`;
  const ts = (D.transferencias || []).slice().sort((a, b) => b.id - a.id).slice(0, 5), nm = id => id ? (contaDe(id) || { nome: "conta removida" }).nome : "Conta principal";
  const s = tela("ew-ct", `${topoTela("Contas", 'data-ewct="fecha"')}
    <p class="ew-tela-p">A conta principal paga as faturas e as contas fixas. As outras você escolhe ao lançar.</p>
    <div class="v2-lista">${li('data-ewct="principal"', "P", "Conta principal", "toque para corrigir o saldo", S.principal)}${cs.map(c => li(`data-ewct="edita" data-id="${esc(c.id)}"`, (c.nome.trim()[0] || "?").toUpperCase(), c.nome, c.separada ? "separada da previsão" : "entra no saldo", S.contas[c.id])).join("")}
      ${cs.some(c => !c.separada) ? `<div class="v2-li v2-kv"><span class="v2-li-t"><b>Saldo total</b><small>o que a previsão usa</small></span><span class="v2-li-v num">${sinal(S.total)}</span></div>` : ""}</div>
    <button type="button" class="ob-add" data-ewct="nova" style="margin-top:18px">+ Nova conta</button>
    ${cs.some(c => !c.separada) ? `<button type="button" class="ob-add" data-ewct="transf" style="margin-top:10px">Transferir entre contas</button>` : ""}
    ${ts.length ? `<div class="v2-sec2">ÚLTIMAS TRANSFERÊNCIAS</div><div class="v2-lista">${ts.map(t => `<div class="v2-li v2-kv"><span class="v2-li-t"><b>${esc(nm(t.de))} → ${esc(nm(t.para))}</b><small>${t.data.slice(0, 5)}</small></span><span class="v2-li-v num">${fmt(num(t.valor))}</span><button type="button" class="ew-ban-x" data-ewct="tiratransf" data-id="${t.id}" aria-label="Apagar transferência">✕</button></div>`).join("")}</div>` : ""}`);
  if (!s._ok) { s._ok = true; s.addEventListener("click", ev => { const b = ev.target.closest("[data-ewct]"); if (!b) return; const a = b.dataset.ewct;
    if (a === "fecha") fechaTela("ew-ct"); else if (a === "principal") { fechaTela("ew-ct"); editaItem("saldo"); }
    else if (a === "nova" || a === "edita") abreConta(a === "edita" ? contaDe(b.dataset.id) : null); else if (a === "transf") abreTransf();
    else if (a === "tiratransf") { const x = D.transferencias.find(t => String(t.id) === b.dataset.id), muda = l => { D.transferencias = l; aplica(); if ($("ew-ct")) abreContas(); }, antes = D.transferencias; muda(antes.filter(t => t !== x)); toast("Transferência apagada.", () => muda(D.transferencias.concat(x))); } }); }
}
function abreConta(c) { FC = { modo: "conta", c, campos: { nome: c ? c.nome : "", saldo: c ? fmtIn(Math.max(0, T.saldosContasDe(D).contas[c.id])) : "", separada: c && c.separada ? "1" : "" } }; mostraCat(); }
function htmlConta() {
  const c = FC.c, f = FC.campos, ls = c ? D.lancamentos.filter(l => l.conta === c.id).sort((a, b) => (T.parseData(b.data) - T.parseData(a.data)) || b.id - a.id).slice(0, 5) : [];
  return cabFolha(c ? "Editar conta" : "Nova conta", c ? (c.separada ? "Separada da previsão" : "Entra no saldo") : "Carteira, outro banco, vale-refeição") + `<div class="ew-pag">
    <label class="ew-campo"><span>Nome</span><input data-c="nome" autocomplete="off" placeholder="Carteira" value="${esc(f.nome)}"></label>
    <label class="ew-campo"><span>Quanto tem hoje (R$)</span><input data-c="saldo" ${CENT} autocomplete="off" value="${esc(f.saldo)}"></label>
    ${c ? "" : `<label class="ew-campo"><span>Tipo</span><select data-c="separada"><option value="">Entra no saldo (carteira, outro banco)</option><option value="1" ${f.separada ? "selected" : ""}>Separada (vale-refeição, vale-alimentação)</option></select></label>`}
    ${ls.length ? `<p class="ew-nota">Últimos lançamentos: ${ls.map(l => esc(l.descricao) + " " + fmt(num(l.valor)) + " (" + l.data.slice(0, 5) + ")").join(", ")}.</p>` : ""}</div>
    <div class="ew-cbts"><button type="button" class="ob-voltar" data-ewcat="fecha">Cancelar</button><button type="button" class="ew-salvar" data-ewcat="conta">Salvar</button></div>
    ${c ? `<button type="button" class="ew-perigo" data-ewcat="tiraconta">Remover conta</button>` : ""}`;
}
function salvaConta() {
  const f = FC.campos, nome = f.nome.trim(); let c = FC.c; if (!nome) { toast("Dê um nome para a conta."); return; }
  if (contas().some(x => x !== c && norm(x.nome) === norm(nome))) { toast("Já existe uma conta com esse nome."); return; }
  if (!c) { const n = (D.contas || []).reduce((m, x) => Math.max(m, +String(x.id).slice(1) || 0), 0) + 1; c = { id: "c" + n, nome, separada: f.separada === "1" }; D.contas = (D.contas || []).concat(c); }
  const dif = r2(num(f.saldo) - T.saldosContasDe(D).contas[c.id]); c.nome = nome;
  /* só mexe no saldo se a pessoa mudou o valor (conta negativa aparece como 0,00 no campo) */
  if (dif && !(FC.c && f.saldo === fmtIn(Math.max(0, T.saldosContasDe(D).contas[c.id])))) D.ajustesConta = (D.ajustesConta || []).concat({ id: novoId(), conta: c.id, data: br(hoje()), valor: dif });
  fechaCat(); aplica(); abreContas(); toast("Conta salva.");
}
/* remover: a conta que entra no saldo devolve o dinheiro para a principal; a separada só some (o histórico de gastos fica) */
function tiraConta() {
  const c = FC.c; if (!confirm(c.separada ? "Remover " + c.nome + "? Os gastos dela continuam em Gastos por categoria." : "Remover " + c.nome + "? O saldo dela passa para a conta principal.")) return;
  c.arquivada = true;
  if (!c.separada) { const v = T.saldosContasDe(D).contas[c.id]; if (v) D.transferencias = (D.transferencias || []).concat({ id: novoId(), data: br(hoje()), de: v > 0 ? c.id : "", para: v > 0 ? "" : c.id, valor: Math.abs(v) }); }
  fechaCat(); aplica(); abreContas(); toast("Conta removida.");
}
function abreTransf() { FC = { modo: "transf", campos: { valor: "", de: "", para: contas().find(c => !c.separada).id, data: iso(hoje()) } }; mostraCat(); }
function htmlTransf() {
  const f = FC.campos, op = v => [["", "Conta principal"]].concat(contas().filter(c => !c.separada).map(c => [c.id, c.nome])).map(([id, n]) => `<option value="${esc(id)}" ${id === v ? "selected" : ""}>${esc(n)}</option>`).join("");
  return cabFolha("Transferir", "Não é gasto nem entrada: o saldo total não muda") + `<div class="ew-pag">
    <label class="ew-campo"><span>Valor (R$)</span><input data-c="valor" ${CENT} autocomplete="off" value="${esc(f.valor)}"></label>
    <label class="ew-campo"><span>De</span><select data-c="de">${op(f.de)}</select></label><label class="ew-campo"><span>Para</span><select data-c="para">${op(f.para)}</select></label>
    <label class="ew-campo"><span>Data</span><input data-c="data" type="date" max="${iso(hoje())}" value="${esc(f.data)}"></label></div>
    <div class="ew-cbts"><button type="button" class="ob-voltar" data-ewcat="fecha">Cancelar</button><button type="button" class="ew-salvar" data-ewcat="transfere">Salvar</button></div>`;
}
function salvaTransf() {
  const f = FC.campos, v = num(f.valor), d = deIso(f.data); if (!(v > 0)) { toast("Digite o valor."); return; }
  if (f.de === f.para) { toast("Escolha duas contas diferentes."); return; } if (!d || d > hoje()) { toast("Escolha a data, até hoje."); return; }
  const x = { id: novoId(), data: br(d), de: f.de, para: f.para, valor: v }; D.transferencias = (D.transferencias || []).concat(x);
  fechaCat(); aplica(); abreContas(); toast("Transferência de " + fmt(v) + ".", () => { D.transferencias = D.transferencias.filter(t => t !== x); aplica(); if ($("ew-ct")) abreContas(); });
}

/* ---------- telas cheias (por cima de tudo, com voltar próprio) ---------- */
const VOLTA_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>';
const topoTela = (tit, attr) => `<div class="v2-mv-top v2-sec-top"><button type="button" class="v2-mv-x voltar" ${attr} aria-label="Voltar">${VOLTA_SVG}</button><h1 class="v2-mv-t">${tit}</h1></div>`;
function tela(id, html) {
  let s = $(id); if (!s) { s = document.createElement("div"); s.id = id; s.className = "ew-tela"; s.setAttribute("role", "dialog"); s.setAttribute("aria-modal", "true"); document.body.appendChild(s); }
  s.innerHTML = `<div class="ew-tela-in">${html}</div>`; document.documentElement.style.overflow = "hidden"; return s;
}
function fechaTela(id) { const s = $(id); if (s) s.remove(); if (!document.querySelector(".ew-tela")) document.documentElement.style.overflow = ""; }

/* ---------- herói: "Entenda este número" ----------
   A conta do "Deve sobrar" com os números do próprio motor; o saldo da conta aparece só como referência (não entra na conta).
   Na virada (dia 25 em diante), a conta é a do próximo mês com o que já está lançado, como no herói. */
const MESL = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
const r2 = v => Math.round((v + Number.EPSILON) * 100) / 100;
function contaHeroi() {
  const R = EW.R, A = R.atual, sub = (n, v) => ({ n, v: r2(v) });
  if (R.S.hoje.getDate() >= 25) {
    const Q = T.soLancados(R.prox), mes = MESL[+R.kProx.slice(5) - 1];
    const rows = [{ sg: "+", n: "Entradas", v: Q.entradas, kids: [] }, { sg: "−", n: "Fixos", v: Q.saida, kids: [] }, { sg: "−", n: "Cartões", v: Q.cartao, kids: [] },
      { sg: "−", n: "Diários", v: Q.diario, kids: [] }, { sg: "−", n: "Guardado", v: Q.economia, kids: [], nota: "só o lançado, a meta não entra" }];
    return { virada: true, tit: mes.charAt(0).toUpperCase() + mes.slice(1) + (Q.saldo >= 0 ? " deve sobrar" : " deve faltar"), contexto: "Como chegamos ao número de " + mes + ", com o que já está lançado.",
      rows, res: Q.saldo, soma: r2(Q.entradas - Q.saida - Q.cartao - Q.diario - Q.economia) };
  }
  const mes = MESL[+R.kh.slice(5) - 1], parc = r2(R.S.lanc.filter(l => l.cat === "cartao" && l.mesVenc === R.kh && l.totalParcelas > 1).reduce((a, l) => a + l.va, 0)), n = A.diasRestantes;
  const rows = [
    { sg: "+", n: "Entradas", v: r2(A.entradas + A.entradasPrev), kids: [sub("Recebidas", A.entradas), sub("Previstas", A.entradasPrev)] },
    { sg: "−", n: "Fixos", v: r2(A.saidas + A.saidasPrev), kids: [sub("Pagos", A.saidas), sub("A vencer", A.saidasPrev)] },
    { sg: "−", n: "Cartões", v: A.cartao, kids: [sub("Fatura de " + mes, A.cartao - parc), sub("Parcelas", parc)] },
    { sg: "−", n: "Diários", v: r2(A.diarios + A.prevDiario), kids: [sub("Lançados", A.diarios), sub(R.S.semEstim ? "Estimados · estimativas desligadas" : "Estimados · " + n + (n === 1 ? " dia" : " dias") + " pela sua média", A.prevDiario)] },
    { sg: "−", n: "Guardado", v: A.economias, kids: [], nota: "só o lançado, a meta não entra" }];
  return { virada: false, tit: A.performance >= 0 ? "Deve sobrar" : "Deve faltar", contexto: "Como chegamos ao número de " + mes + ".", rows, res: A.performance,
    soma: r2(A.entradas + A.entradasPrev - A.saidas - A.saidasPrev - A.cartao - A.diarios - A.prevDiario - A.economias) };
}
function abreEntenda(primeira) {
  const c = contaHeroi(); let saldo = null; try { saldo = T.simular(D, [], { meses: 1 }).saldoHoje; } catch (e) {}
  const li = r => `<div class="v2-li v2-kv v2-termo"><span class="v2-sg">${r.sg}</span><span class="v2-li-t"><b>${r.n}</b>${r.nota ? `<small>${r.nota}</small>` : ""}</span><span class="v2-li-v num">${fmt(r.v)}</span></div>`
    + r.kids.map(k => `<div class="v2-li v2-kv v2-termo ew-ent-sub"><span class="v2-li-t"><b>${k.n}</b></span><span class="v2-li-v num">${fmt(k.v)}</span></div>`).join("");
  const cab = primeira ? `<div class="ew-ent-intro"><span class="ew-selo">SEU PRIMEIRO NÚMERO</span><h1 class="ew-tela-h">Antes de tudo, veja de onde ele vem.</h1><p class="ew-tela-p">${c.contexto}</p></div>`
    : topoTela("Entenda este número", 'data-ewt="fecha-entenda"') + `<p class="ew-tela-p" style="margin-top:4px">${c.contexto}</p>`;
  const s = tela("ew-entenda", `${cab}
    <div class="v2-lista ew-ent-l">${c.rows.map(li).join("")}
      <div class="v2-li v2-kv v2-termo v2-res ew-ent-res"><span class="v2-sg">=</span><span class="v2-li-t"><b>${c.tit}</b></span><span class="v2-li-v num ${c.res < 0 ? "neg" : ""}" id="ew-ent-res">${fmt(c.res)}</span></div></div>
    ${saldo == null ? "" : `<div class="ew-ent-ref"><span>Saldo na conta hoje<small>não entra nesta conta</small></span><b class="num">${fmt(saldo)}</b></div>`}
    <p class="v2-nota">${c.virada ? "Só o que já está lançado ou é fixo: o dia a dia e as compras avulsas estimadas ficam de fora." : "Dias que já passaram sem lançamento contam como zero. Os dias que faltam usam a sua média."}</p>
    ${primeira ? `<div class="ew-tela-pe"><button type="button" class="ew-salvar" data-ewt="entendi">Entendi</button></div>` : ""}`);
  s.dataset.primeira = primeira ? "1" : "";
  if (!s._ok) { s._ok = true; s.addEventListener("click", ev => { const b = ev.target.closest("[data-ewt]"); if (b) fechaEntenda(); }); }
}
/* "Entendi" (ou voltar) na primeira vez: nunca mais aparece sozinho; o link do herói continua abrindo */
function fechaEntenda() { const s = $("ew-entenda"); if (s && s.dataset.primeira) { P.entendaVisto = true; salvaP(); } fechaTela("ew-entenda"); }
function entendaPrimeira() {
  if (P.entendaVisto || !D.config || !D.config.inicioApp || EW.UI.tab !== "resumo" || document.querySelector("#ew-ob, #ew-imp, .ew-tela") || document.body.classList.contains("ew-folha-on")) return;
  if (!(D.lancamentos.length || (D.fixos || []).length)) return;
  abreEntenda(true);
}
document.addEventListener("click", ev => {
  if (ev.target.closest("#tab-resumo [data-ewentenda]") || (ev.target.closest("#tab-resumo .v2-hero") && !ev.target.closest("button, a"))) abreEntenda(false);
});

/* ---------- "Colocar em dia" ----------
   Dias em falta: do dia seguinte ao último lançamento de verdade (onboarding, implantação e ajuste não contam; sem nenhum, desde o início do app)
   até ontem. Esses dias entram na média do dia a dia como zero. Linha que ninguém tocou é ignorada; zero digitado vira "Dia sem gasto". */
const ORIG_NAO = ["onboarding", "implantacao", "ajuste", "estorno", norm(ORIG_FIXO_CARTAO)];
const pad2 = n => String(n).padStart(2, "0"), SEM3 = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
function diasEmFalta() {
  const h = hoje(), ini = T.parseData((D.config || {}).inicioApp || ""); if (!ini) return [];
  let ult = new Date(ini.getFullYear(), ini.getMonth(), ini.getDate() - 1);
  D.lancamentos.forEach(l => { if (ORIG_NAO.includes(norm(l.origem))) return; const d = T.parseData(l.data); if (d && d < h && d > ult) ult = d; });
  const out = []; for (let d = new Date(ult.getFullYear(), ult.getMonth(), ult.getDate() + 1); d < h; d = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1)) out.push(d);
  return out;
}
const rotDia = d => SEM3[d.getDay()] + ", " + pad2(d.getDate()) + "/" + pad2(d.getMonth() + 1);
const ddmm = d => pad2(d.getDate()) + "/" + pad2(d.getMonth() + 1);
const periodo = F => F.length === 1 ? ddmm(F[0]) : (F[0].getMonth() === F[F.length - 1].getMonth() ? pad2(F[0].getDate()) : ddmm(F[0])) + " a " + ddmm(F[F.length - 1]);
/* zero digitado conta (vira "Dia sem gasto"); campo vazio é linha não tocada */
const digitos = s => String(s || "").replace(/\D/g, "").replace(/^0+(?=\d)/, "").slice(0, 11);
const mostraCent = d => d === "" ? "" : fmtIn(+d / 100);
const ICAL = '<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="3" y="4.5" width="14" height="12.5" rx="2.5"/><path d="M3 8.5h14M7 2.5v3M13 2.5v3"/></svg>';
const chaveDisp = F => br(hoje()) + "|" + (F.length ? br(F[0]) : "");
function bannerCD() {
  const tr = $("tab-resumo"); if (!tr || $("ew-cd-ban")) return;
  const F = diasEmFalta(), hero = tr.querySelector(".v2-hero"); if (F.length < 2 || !hero || P.cdDispensa === chaveDisp(F)) return;
  hero.insertAdjacentHTML("afterend", `<div class="ew-ban" id="ew-cd-ban" role="status"><div class="ew-ban-l"><span class="ew-ban-i">${ICAL}</span>
    <span class="ew-ban-t">${F.length} dias sem lançar. Esses dias estão contando como zero.</span>
    <button type="button" class="ew-ban-x" data-ewcd="dispensa" aria-label="Dispensar">✕</button></div>
    <button type="button" class="ew-ban-b" data-ewcd="abre">Colocar em dia</button></div>`);
}
let CD = null, UIDL = 0;
const linhaNova = o => Object.assign({ id: ++UIDL, v: "", cr: false, desc: "", cat: "" }, o || {});
/* gastos de verdade do histórico (sem os da implantação/onboarding, sem parcelado, sem descrição padrão) */
const PADRAO = ["gastei", "gasto", "compra", "dia sem gasto"];
function historico() {
  return D.lancamentos.filter(l => !ORIG_NAO.includes(norm(l.origem)) && ["diario", "cartao"].includes(norm(l.categoria)) && !(+l.totalParcelas > 1) && +l.valor > 0 && l.descricao && !PADRAO.includes(norm(l.descricao)))
    .sort((a, b) => (+b.id || 0) - (+a.id || 0));
}
const doLanc = l => ({ desc: l.descricao, v: String(Math.round(+l.valor * 100)), cr: norm(l.categoria) === "cartao" && !!D.cartoes.length, cat: l.subcategoria || "", quando: (l.data || "").slice(0, 5) });
/* favoritos: os 3 mais frequentes, com o valor (e o jeito de pagar) do mais recente */
function favoritos() {
  const m = new Map(); historico().forEach(l => { const k = norm(l.descricao), o = m.get(k); if (o) o.n++; else m.set(k, Object.assign(doLanc(l), { n: 1 })); });
  return [...m.values()].sort((a, b) => b.n - a.n).slice(0, 3);
}
function recentes() { const vistos = new Set(); return historico().filter(l => { const k = norm(l.descricao); if (vistos.has(k)) return false; vistos.add(k); return true; }).slice(0, 6).map(doLanc); }
function abreColocar() {
  const F = diasEmFalta(); if (!F.length) { toast("Tudo em dia."); return; }
  CD = { dias: F.map(d => ({ d, k: br(d), ls: [linhaNova()] })), at: 0, fav: favoritos() };
  desenhaCD(); const s = $("ew-cd"); if (s) s.scrollTop = 0;
}
function contaCD() {
  let n = 0, tot = 0, dc = 0;
  CD.dias.forEach(g => { let tem = false; g.ls.forEach(l => { if (l.v !== "") { n++; tot += +l.v / 100; tem = true; } }); if (tem) dc++; });
  return { n, tot: r2(tot), dc };
}
function linhaCD(gi, l) {
  const c0 = D.cartoes[0], ok = l.v !== "";
  return `<div class="ew-cd-ln" data-g="${gi}" data-l="${l.id}">
    <div class="ew-cd-r"><label class="ew-cd-val ${ok ? "ok" : ""}"><span>R$</span><input inputmode="numeric" pattern="[0-9]*" placeholder="0,00" autocomplete="off" value="${mostraCent(l.v)}" data-ewcdi="v" aria-label="Valor de ${rotDia(CD.dias[gi].d)}"></label>
      <button type="button" class="ew-cd-via ${l.cr ? "cr" : ""}" data-ewcd="via" ${c0 ? "" : "disabled"} aria-label="Trocar débito ou crédito">${l.cr ? "Crédito" : "Débito"}</button>
      <button type="button" class="ew-ban-x" data-ewcd="tira" aria-label="Remover linha">✕</button></div>
    <div class="ew-cd-r"><input class="ew-cd-desc" placeholder="Descrição (opcional)" autocomplete="off" enterkeyhint="done" value="${esc(l.desc)}" data-ewcdi="desc" aria-label="Descrição">
      <button type="button" class="ew-cd-cat ${l.cat ? "on" : ""}" data-ewcd="cat">${l.cat ? dotCat(l.cat) : ""}<span>${l.cat ? esc(l.cat) : "Categoria"}</span><svg width="10" height="10" viewBox="0 0 10 10" fill="none" aria-hidden="true"><path d="M2 3.5l3 3 3-3" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button></div>
    <div class="ew-cd-zero" ${ok && +l.v === 0 ? "" : "hidden"}>Dia sem gasto</div></div>`;
}
function pesCD() {
  const { n, tot, dc } = contaCD();
  return `<div class="ew-cd-tot"><span>${dc} de ${CD.dias.length} ${CD.dias.length === 1 ? "dia" : "dias"} com valor</span><b class="num">${fmt(tot)}</b></div>
    <button type="button" class="ew-salvar ${n ? "" : "vazio"}" data-ewcd="salva" ${n ? "" : 'aria-disabled="true"'}>${n ? "Salvar tudo · " + n + (n === 1 ? " lançamento" : " lançamentos") : "Salvar tudo"}</button>`;
}
function desenhaCD() {
  const md = fmt(EW.R.atual.mediaDiaria || 0), c0 = D.cartoes[0], F = CD.dias.map(g => g.d);
  const dias = CD.dias.map((g, gi) => `<div class="ew-cd-dia ${gi === CD.at ? "at" : ""} ${g.ls.some(l => l.v !== "") ? "tem" : ""}" data-g="${gi}"><div class="ew-cd-dia-h"><b><i></i>${rotDia(g.d)}</b><small>sua média: ${md}</small></div>
    <div class="ew-cd-ls">${g.ls.map(l => linhaCD(gi, l)).join("")}</div><button type="button" class="ew-cd-add" data-ewcd="add">+ Adicionar linha</button></div>`).join("");
  const s = tela("ew-cd", `${topoTela("Colocar em dia", 'data-ewcd="fecha"')}
    <div class="ew-tela-h" style="margin-top:6px">${periodo(F)}</div>
    <p class="ew-tela-p">Lance o que lembrar. Valor zero vale como dia sem gasto.${c0 ? " Crédito vai para o " + esc(c0.nome) + "." : ""}</p>
    ${CD.fav.length ? `<div class="ew-cd-fav-h"><span class="v2-sec2">FAVORITOS</span><small>preenche em <b id="ew-cd-alvo">${rotDia(CD.dias[CD.at].d)}</b></small></div>` : `<div class="ew-cd-fav-h"><span></span><small>preenche em <b id="ew-cd-alvo">${rotDia(CD.dias[CD.at].d)}</b></small></div>`}
    <div class="ew-cd-chips">${CD.fav.map((f, i) => `<button type="button" class="ew-cd-chip" data-ewcd="fav" data-i="${i}"><i></i>${esc(f.desc)}<small>${mostraCent(f.v)}</small></button>`).join("")}
      <button type="button" class="ew-cd-chip rep" data-ewcd="rep">↻ Repetir um lançamento</button></div>
    ${dias}
    <p class="v2-nota">Dias sem nenhum valor continuam usando a média.</p>
    <div class="ew-tela-pe" id="ew-cd-pe">${pesCD()}</div>`);
  if (!s._ok) { s._ok = true; s.addEventListener("click", cliqueCD); s.addEventListener("input", digitaCD);
    s.addEventListener("focusin", ev => { const d = ev.target.closest(".ew-cd-dia"); if (d) marcaDia(+d.dataset.g); }); }
}
function marcaDia(gi) {
  if (!CD || gi === CD.at) return; CD.at = gi;
  document.querySelectorAll("#ew-cd .ew-cd-dia").forEach(x => x.classList.toggle("at", +x.dataset.g === gi));
  const a = $("ew-cd-alvo"); if (a) a.textContent = rotDia(CD.dias[gi].d);
}
function redesenhaCD(foco) {
  const s = $("ew-cd"), y = s ? s.scrollTop : 0; desenhaCD(); const n = $("ew-cd"); if (n) n.scrollTop = y;
  if (foco) { const i = document.querySelector(`#ew-cd .ew-cd-ln[data-l="${foco}"] [data-ewcdi=v]`); if (i) i.focus(); }
}
const linhaDe = el => { const ln = el.closest(".ew-cd-ln"); if (!ln) return null; const g = CD.dias[+ln.dataset.g]; return { ln, g, l: g.ls.find(x => x.id === +ln.dataset.l) }; };
function digitaCD(ev) {
  const i = ev.target.closest("[data-ewcdi]"), x = i && linhaDe(i); if (!x) return;
  if (i.dataset.ewcdi === "desc") { x.l.desc = i.value; return; }
  x.l.v = digitos(i.value); i.value = mostraCent(x.l.v); try { i.setSelectionRange(i.value.length, i.value.length); } catch (e) {}
  /* só o que muda é atualizado: o teclado continua aberto no mesmo campo */
  i.closest(".ew-cd-val").classList.toggle("ok", x.l.v !== ""); x.ln.querySelector(".ew-cd-zero").hidden = !(x.l.v !== "" && +x.l.v === 0);
  x.ln.closest(".ew-cd-dia").classList.toggle("tem", x.g.ls.some(l => l.v !== "")); $("ew-cd-pe").innerHTML = pesCD();
}
function preencheCD(o) {
  const g = CD.dias[CD.at], vazia = g.ls.find(x => x.v === "" && !x.desc), nl = { v: o.v, cr: !!o.cr && !!D.cartoes.length, desc: o.desc, cat: o.cat || "" };
  if (vazia) Object.assign(vazia, nl); else g.ls.push(linhaNova(nl));
  redesenhaCD();
}
function cliqueCD(ev) {
  const b = ev.target.closest("[data-ewcd]"); if (!b || !CD) return;
  const a = b.dataset.ewcd, dia = b.closest(".ew-cd-dia"); if (dia) marcaDia(+dia.dataset.g);
  const x = linhaDe(b);
  if (a === "fecha") { fechaTela("ew-cd"); CD = null; }
  else if (a === "via") { x.l.cr = !x.l.cr; redesenhaCD(); }
  else if (a === "tira") { x.g.ls = x.g.ls.filter(l => l !== x.l); redesenhaCD(); }
  else if (a === "add") { const n = linhaNova(); CD.dias[CD.at].ls.push(n); redesenhaCD(n.id); }
  else if (a === "cat") { const l = x.l; abreCat(l.cat, nome => { l.cat = nome; redesenhaCD(); }); }
  else if (a === "fav") preencheCD(CD.fav[+b.dataset.i]);
  else if (a === "rep") { FC = { modo: "rep", itens: recentes(), destino: rotDia(CD.dias[CD.at].d), escolhe: preencheCD }; mostraCat(); }
  else if (a === "salva") salvaCD();
}
function salvaCD() {
  const c0 = D.cartoes[0], ids = [];
  CD.dias.forEach(g => g.ls.forEach(l => { if (l.v === "") return;
    const v = +l.v / 100, id = novoId(), o = { id, data: g.k, sinal: "+", subcategoria: l.cat || "", natureza: "", origem: "App", observacao: "colocar em dia", tags: "", parcela: "", totalParcelas: "" };
    /* crédito vai para o cartão principal; zero é sempre "Dia sem gasto" no dia a dia */
    if (l.cr && c0 && v > 0) Object.assign(o, { descricao: l.desc.trim() || "Compra", valor: v, valorAssinado: v, categoria: "Cartão", cartao: c0.nome, vencimentoFatura: br(vencParcela(g.d, c0, 0)) });
    else Object.assign(o, { descricao: l.desc.trim() || (v === 0 ? "Dia sem gasto" : "Gastei"), valor: v, valorAssinado: v, categoria: "Diário", cartao: "", vencimentoFatura: "" });
    D.lancamentos.push(o); ids.push(id); }));
  if (!ids.length) { toast("Digite pelo menos um valor."); return; }
  fechaTela("ew-cd"); CD = null; aplica();
  toast("Tudo em dia · " + ids.length + (ids.length === 1 ? " lançamento" : " lançamentos"), () => { tiraIds(ids); aplica(); });
}
document.addEventListener("click", ev => {
  const b = ev.target.closest("#tab-resumo [data-ewcd]"); if (!b) return;
  if (b.dataset.ewcd === "abre") abreColocar();
  else if (b.dataset.ewcd === "dispensa") { P.cdDispensa = chaveDisp(diasEmFalta()); salvaP(); const x = $("ew-cd-ban"); if (x) x.remove(); }
});

/* ---------- Mais › Categorias e Mais › Gastos por categoria ---------- */
let CATED = null;   // categoria sendo renomeada (ou "" para uma nova)
function renderCategorias() {
  const sec = $("tab-categorias"); if (!sec) return;
  const usos = nome => D.lancamentos.filter(l => l.subcategoria === nome).length, fx = nome => (D.fixos || []).filter(f => f.subcategoria === nome).length;
  const lim = nome => { const c = cats().find(x => x.nome === nome); return c && num(c.limite) > 0 ? num(c.limite) : 0; };
  const ed = nome => `<div class="v2-li ew-cat-ed"><input id="ew-cren" value="${esc(nome)}" placeholder="Nome da categoria" autocomplete="off" enterkeyhint="done" aria-label="Nome da categoria">
    <label class="ew-cat-lim"><span>Limite por mês (opcional)</span><input id="ew-clim" ${CENT} autocomplete="off" value="${lim(nome) ? fmtIn(lim(nome)) : ""}"></label>
    <button type="button" class="ew-cat-bt" data-ewcg="cancela">Cancelar</button><button type="button" class="ew-cat-bt ok" data-ewcg="salva">Salvar</button></div>`;
  sec.innerHTML = topoApp("Categorias") + `<p class="v2-sub2">Categoria é opcional em qualquer lançamento. Toque para mudar o nome ou definir um limite por mês; apagar leva os lançamentos para "Sem categoria".</p>
    <div class="v2-lista ew-cats">${cats().map((c, i) => CATED === c.nome ? ed(c.nome) : `<div class="v2-li ew-cat-li"><button type="button" class="ew-cat-n" data-ewcg="ren" data-i="${i}">${dotCat(c.nome)}<span class="v2-li-t"><b>${esc(c.nome)}</b><small>${usos(c.nome)} ${usos(c.nome) === 1 ? "lançamento" : "lançamentos"}${fx(c.nome) ? " · " + fx(c.nome) + (fx(c.nome) === 1 ? " conta fixa" : " contas fixas") : ""}${lim(c.nome) ? " · limite " + fmt(lim(c.nome)) : ""}</small></span></button>
      <button type="button" class="ew-cat-del" data-ewcg="apaga" data-i="${i}" aria-label="Apagar ${esc(c.nome)}">${ICM.zerar}</button></div>`).join("")}
      ${CATED === "" ? ed("") : `<button type="button" class="v2-li ew-cat-n ew-cnova-b" data-ewcg="nova"><span class="ew-cdt mais" aria-hidden="true">+</span><span class="v2-li-t"><b>Nova categoria</b></span></button>`}</div>`;
  const i = $("ew-cren"); if (i) { i.focus(); i.addEventListener("keydown", ev => { if (ev.key === "Enter") { ev.preventDefault(); salvaCatEd(); } }); }
}
function salvaCatEd() {
  const nome = String(($("ew-cren") || {}).value || "").trim().replace(/\s+/g, " ");
  if (!nome) { toast("Dê um nome para a categoria."); return; }
  if (cats().some(c => c.nome !== CATED && norm(c.nome) === norm(nome))) { toast("Já existe uma categoria com esse nome."); return; }
  const limite = num(($("ew-clim") || {}).value) || "";
  if (CATED === "") { criaCat(nome); cats().find(c => c.nome === nome).limite = limite; }
  else { const c = cats().find(x => x.nome === CATED), ant = CATED;
    c.nome = nome; c.limite = limite; D.lancamentos.forEach(l => { if (l.subcategoria === ant) l.subcategoria = nome; }); (D.fixos || []).forEach(f => { if (f.subcategoria === ant) f.subcategoria = nome; }); }
  CATED = null; aplica();
}
function apagaCat(i) {
  const c = cats()[i]; if (!c) return;
  const ls = D.lancamentos.filter(l => l.subcategoria === c.nome), fs = (D.fixos || []).filter(f => f.subcategoria === c.nome);
  if (!confirm(`Apagar a categoria "${c.nome}"?` + (ls.length || fs.length ? ` ${ls.length + fs.length === 1 ? "O item" : "Os " + (ls.length + fs.length) + " itens"} dela ${ls.length + fs.length === 1 ? "fica" : "ficam"} sem categoria.` : ""))) return;
  cats().splice(i, 1); ls.forEach(l => { l.subcategoria = ""; }); fs.forEach(f => { f.subcategoria = ""; }); aplica();
  toast("Categoria apagada.", () => { cats().splice(i, 0, c); ls.forEach(l => { l.subcategoria = c.nome; }); fs.forEach(f => { f.subcategoria = c.nome; }); aplica(); });
}
document.addEventListener("click", ev => {
  const b = ev.target.closest("#tab-categorias [data-ewcg]"); if (!b) return; const a = b.dataset.ewcg;
  if (a === "ren") { CATED = cats()[+b.dataset.i].nome; renderCategorias(); }
  else if (a === "nova") { CATED = ""; renderCategorias(); }
  else if (a === "cancela") { CATED = null; renderCategorias(); }
  else if (a === "salva") salvaCatEd();
  else if (a === "apaga") apagaCat(+b.dataset.i);
});
/* consulta: só gasto real lançado (o motor do painel decide o que conta, igual ao extrato filtrado) */
const PERIODOS = [[30, "Último mês"], [90, "Últimos 3 meses"], [365, "Último ano"]];
let GCP = 30;
const periodoDe = n => { const h = hoje(); return { desde: new Date(h.getFullYear(), h.getMonth(), h.getDate() - (n - 1)), ate: h, rot: (PERIODOS.find(p => p[0] === n) || [0, ""])[1] }; };
/* limite por categoria: quanto já foi, e se o ritmo deste mês estoura (o ritmo só vale a partir do dia 5, antes é ruído) */
function limites() {
  const cs = cats().filter(c => num(c.limite) > 0); if (!cs.length) return [];
  const G = EW.ritmoCat(), hd = hoje().getDate();
  return cs.map(c => { const L = num(c.limite), g = G.get(c.nome) || { total: 0, fixo: 0, porDia: 0, previsto: 0 }, o = { nome: c.nome, cor: c.cor, L, gasto: g.total };
    if (g.total > L) return Object.assign(o, { nivel: "c", txt: "passou " + fmt(r2(g.total - L)) + " do limite" });
    if (hd >= 5 && g.previsto > L) return Object.assign(o, { nivel: "w", txt: "nesse ritmo, estoura dia " + Math.max(hd, Math.ceil((L - g.fixo) / g.porDia)) });
    return Object.assign(o, { nivel: "", txt: "restam " + fmt(r2(L - g.total)) }); });
}
function bannerLimites() {
  const tr = $("tab-resumo"), pe = $("ew-hoje") || (tr && tr.querySelector(".v2-hero")); if (!pe || $("ew-lim-av")) return;
  const ls = limites().filter(x => x.nivel).sort((a, b) => a.nivel.localeCompare(b.nivel)); if (!ls.length) return;
  pe.insertAdjacentHTML("afterend", `<button type="button" class="v2-linha" id="ew-lim-av" data-go="gastoscat"><span><b>${esc(ls[0].nome)}: ${ls[0].txt}</b><small>${ls.length > 1 ? "e mais " + (ls.length - 1) + (ls.length === 2 ? " categoria" : " categorias") + " no limite" : "gasto do mês " + fmt(ls[0].gasto) + " de " + fmt(ls[0].L)}</small></span><span class="chev" aria-hidden="true">›</span></button>`);
}
const limitesHtml = () => { const ls = limites(); return `<div class="v2-sec2">LIMITES DESTE MÊS</div>` + (ls.length ? `<div class="v2-lista ew-gc-l" id="ew-lims">${ls.map(x => `<div class="v2-li ew-gc-li"><span class="ew-gc-t">${dotCat(x.nome)}<span class="v2-li-t"><b>${esc(x.nome)}</b><small class="${x.nivel === "c" ? "neg" : x.nivel === "w" ? "wrn" : ""}">${x.txt}</small></span><span class="v2-li-v num">${fmt(x.gasto)}<small> de ${fmt(x.L)}</small></span></span>
    <span class="ew-gc-b" aria-hidden="true"><i class="c${+x.cor % NCOR}" style="width:${Math.max(0, Math.min(100, x.gasto / x.L * 100)).toFixed(1)}%"></i></span></div>`).join("")}</div>`
  : `<p class="v2-nota">Defina quanto quer gastar por mês em cada categoria e o app avisa antes de estourar.</p>`) + `<button type="button" class="ew-lnk" data-go="categorias">${ls.length ? "Mudar limites" : "Definir limites"} ›</button>`; };
function renderGastosCat() {
  const sec = $("tab-gastoscat"); if (!sec || !EW.R) return;
  const p = periodoDe(GCP), ls = EW.gastosPorCat(p.desde, p.ate), tot = r2(ls.reduce((a, x) => a + x.total, 0));
  /* ordem: as categorias por total gasto; "Sem categoria" entra na ordem como as outras */
  ls.sort((a, b) => b.total - a.total || a.cat.localeCompare(b.cat)); const mx = ls.length ? Math.max(...ls.map(x => x.total)) : 0;
  sec.innerHTML = topoApp("Gastos por categoria") + `<div class="ew-seg seg ew-gc-per" role="group" aria-label="Período" data-segid="ew-gc">${PERIODOS.map(([n, t]) => `<button type="button" data-ewgp="${n}" aria-pressed="${GCP === n}">${t}</button>`).join("")}</div>
    <div class="v2-ph ew-gc-h"><span class="v2-ph-l">Gasto lançado · de ${br(p.desde).slice(0, 5)} a ${br(p.ate).slice(0, 5)}</span><b class="v2-ph-v num" id="ew-gc-tot">${fmt(tot)}</b></div>
    ${ls.length ? `<div class="v2-lista ew-gc-l">${ls.map(x => `<button type="button" class="v2-li ew-gc-li" data-ewgc="${esc(x.cat)}"><span class="ew-gc-t">${dotCat(x.cat)}<span class="v2-li-t"><b>${esc(x.cat || "Sem categoria")}</b><small>${x.n} ${x.n === 1 ? "lançamento" : "lançamentos"} · ${tot ? Math.round(x.total / tot * 100) : 0}%</small></span><span class="v2-li-v num">${fmt(x.total)}</span><span class="chev" aria-hidden="true">›</span></span>
      <span class="ew-gc-b" aria-hidden="true"><i class="${x.cat ? "c" + (((cats().find(c => c.nome === x.cat) || {}).cor ?? 0) % NCOR) : "sem"}" style="width:${mx > 0 ? Math.max(0, x.total / mx * 100).toFixed(1) : 0}%"></i></span></button>`).join("")}</div>`
      : `<p class="v2-mv-vazio">Nenhum gasto lançado nesse período.</p>`}
    ${limitesHtml()}
    <p class="v2-nota">Conta só o gasto lançado: dia a dia, cartão (pela data da compra) e contas fixas pagas. Estimativas, Recebi e Guardei ficam de fora.</p>`;
}
document.addEventListener("click", ev => {
  const p = ev.target.closest("#tab-gastoscat [data-ewgp]"); if (p) { GCP = +p.dataset.ewgp; renderGastosCat(); EW.pills(); return; }
  const b = ev.target.closest("#tab-gastoscat [data-ewgc]"); if (!b) return;
  const per = periodoDe(GCP); EW.UI.movDe = "gastoscat"; EW.UI.mov = { k: null, cat: "todas", sub: "", tag: "", q: "", per: Object.assign({ cat: b.dataset.ewgc }, per) };
  EW.render(D); EW.mostra("mov");
});

/* ---------- Movimentações: tocar num lançamento edita ---------- */
document.addEventListener("click", ev => {
  const r = ev.target.closest("#tab-mov .mv-l"); if (!r) return;
  const l = D.lancamentos.find(x => String(x.id) === r.dataset.lid); if (l) abreFolha(l);
});

/* ---------- backup ---------- */
function backup() {
  const c = JSON.parse(JSON.stringify(D)); delete c.meta.dataReferencia; delete c.meta.geradoEm;
  const texto = JSON.stringify({ app: "EYES WIDE", versao: 1, salvoEm: new Date().toISOString(), dados: c }, null, 1), nome = "eyes-wide-backup-" + iso(new Date()) + ".json";
  /* no app Android: o sistema pergunta onde salvar (Downloads, Drive…); o aviso só sai se salvou de verdade */
  if (NAT) { NAT.salvarBackup(nome, texto); return; }
  baixa(nome, texto, "application/json");
  P.ultimoBackup = new Date().toISOString(); salvaP(); toast("Backup salvo nos seus downloads.");
}
function baixa(nome, texto, tipo) {
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([texto], { type: tipo })); a.download = nome;
  document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}
function restaurar() {
  const i = document.createElement("input"); i.type = "file"; i.accept = "application/json,.json";
  i.onchange = () => { const f = i.files && i.files[0]; if (!f) return; const r = new FileReader();
    r.onload = () => { try { const j = JSON.parse(r.result), d = j.dados || j;
        if (!d || !Array.isArray(d.lancamentos) || !d.config) throw new Error("arquivo inválido");
        if (!confirm("Restaurar este backup? Os dados atuais deste aparelho serão substituídos.")) return;
        d.meta = Object.assign({}, d.meta, { dataReferencia: D.meta.dataReferencia, geradoEm: D.meta.geradoEm }); D = d; aplica(); fechaTela("ew-dan"); toast("Backup restaurado.");
      } catch (e) { toast("Esse arquivo não é um backup do EYES WIDE."); } };
    r.readAsText(f); };
  i.click();
}
/* ---------- importar extrato da conta ou fatura do cartão (OFX ou CSV do banco) ----------
   O arquivo é lido aqui mesmo, no aparelho. Nada entra sem a pessoa ver a lista: o que já está no app, pagamento de fatura e o que
   parece investimento vêm desmarcados, com o motivo. */
const semAcento = s => norm(s).replace(/[*]/g, " ").replace(/\s+/g, " ").trim();
function valorBr(t) {   // "1.234,56", "-1234.56", "R$ 1.234,56 D", "(12,00)"
  t = String(t == null ? "" : t).replace(/\u2212/g, "-").trim(); const neg = /^\(.*\)$|-|\bD$/i.test(t); let n = t.replace(/[^\d.,]/g, "");
  if (!/\d/.test(n)) return null;
  const dec = Math.max(n.lastIndexOf(","), n.lastIndexOf(".")), casas = n.length - dec - 1, soUm = dec < 0 || (n.match(/[.,]/g) || []).length === 1;
  n = dec < 0 || (soUm && casas === 3) ? n.replace(/[.,]/g, "") : n.slice(0, dec).replace(/[.,]/g, "") + "." + n.slice(dec + 1);   // "1.234" é milhar
  return (neg ? -1 : 1) * r2(+n);
}
function dataArq(t) {
  t = String(t || "").trim(); let m = /^(\d{4})-?(\d{2})-?(\d{2})/.exec(t), a = m && [+m[1], +m[2], +m[3]];
  if (!a) { m = /^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{2,4})/.exec(t); a = m && [+m[3] < 100 ? 2000 + +m[3] : +m[3], +m[2], +m[1]]; }
  const d = a && new Date(a[0], a[1] - 1, a[2]); return d && d.getMonth() === a[1] - 1 && d.getDate() === a[2] ? d : null;
}
function leOfx(t) {
  const ent = s => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;|&#39;/g, "'").replace(/&amp;/g, "&");
  const campo = (b, n) => { const m = new RegExp("<" + n + ">([^<\\r\\n]*)", "i").exec(b); return m ? ent(m[1]).trim() : ""; };
  return { cartao: /<CCSTMTRS>|<CREDITCARDMSGSRSV1>/i.test(t), itens: t.split(/<STMTTRN>/i).slice(1).map(b => { b = b.split(/<\/STMTTRN>|<\/BANKTRANLIST>/i)[0];
    return { d: dataArq(campo(b, "DTPOSTED")), desc: campo(b, "MEMO") || campo(b, "NAME"), v: valorBr(campo(b, "TRNAMT")), chave: campo(b, "FITID") }; }) };
}
function linhasCsv(t, sep) {
  const out = [[]]; let c = "", asp = false;
  for (let i = 0; i < t.length; i++) { const x = t[i];
    if (asp) { if (x === '"') { if (t[i + 1] === '"') { c += x; i++; } else asp = false; } else c += x; }
    else if (x === '"') asp = true; else if (x === sep) { out[out.length - 1].push(c); c = ""; } else if (x === "\n") { out[out.length - 1].push(c); c = ""; out.push([]); } else if (x !== "\r") c += x; }
  out[out.length - 1].push(c); return out;
}
function leCsv(t) {
  const acha = (cab, re) => cab.findIndex(x => re.test(x));
  for (const sep of [";", ",", "\t"]) {
    const ls = linhasCsv(t, sep);
    for (let i = 0; i < Math.min(ls.length, 30); i++) {   // alguns bancos põem agência e período antes do cabeçalho
      const cab = ls[i].map(semAcento), iD = acha(cab, /^(data|date|dt)\b/), iV = acha(cab, /^(valor|amount|vlr)/), iC = acha(cab, /^credito/), iB = acha(cab, /^debito/);
      const iT = acha(cab, /^(descricao|title|titulo|historico|lancamento|estabelecimento|memo|detalhe)/), iP = acha(cab, /^parcela/), iI = acha(cab, /^(identificador|id\b)/);
      if (iD < 0 || iT < 0 || (iV < 0 && iC < 0 && iB < 0)) continue;
      const itens = ls.slice(i + 1).filter(l => l.length > Math.max(iD, iT)).map(l => ({ d: dataArq(l[iD]), chave: iI >= 0 ? (l[iI] || "").trim() : "",
        desc: (l[iT] || "").trim() + (iP >= 0 && /\d+\s*(\/|de)\s*\d+/.test(l[iP]) ? " " + l[iP].trim() : ""),
        v: iV >= 0 ? valorBr(l[iV]) : valorBr(l[iC]) ? Math.abs(valorBr(l[iC])) : iB >= 0 && valorBr(l[iB]) ? -Math.abs(valorBr(l[iB])) : null }));
      return { cartao: cab.includes("title") || iP >= 0 || cab.some(x => /estabelecimento|portador/.test(x)), itens };
    }
  }
  return { cartao: false, itens: [] };
}
/* { cartao, itens: [{ d, desc, v, chave, k, n }] }: v negativo = saiu da conta, ou compra no cartão */
function leExtrato(t) {
  const a = /<OFX>|<STMTTRN>/i.test(t) ? leOfx(t) : leCsv(t);
  a.itens = a.itens.filter(x => x.d && x.v && x.d <= hoje()).map(x => { const m = /(?:^|[^\d\/])(\d{1,2})\s*(?:\/|de)\s*(\d{1,2})(?!\s*[\d\/])/i.exec(x.desc), k = m ? +m[1] : 0, n = m ? +m[2] : 0, parc = n > 1 && n <= 48 && k >= 1 && k <= n;
    return Object.assign(x, { desc: x.desc.replace(/\s+/g, " ").trim().slice(0, 80) || "Sem descrição", k: parc ? k : 0, n: parc ? n : 0 }); });
  return a;
}
let EXT = null;
function importar() {
  const i = document.createElement("input"); i.type = "file";
  i.onchange = () => { const f = i.files && i.files[0]; if (!f) return; const r = new FileReader();
    r.onload = () => { let t; try { t = new TextDecoder("utf-8", { fatal: true }).decode(r.result); } catch (e) { t = new TextDecoder("windows-1252").decode(r.result); }
      abreImportar(t.replace(/^\ufeff/, "")); };
    r.readAsArrayBuffer(f); };
  i.click();
}
function abreImportar(texto) {
  const a = leExtrato(texto); if (!a.itens.length) { toast("Não encontrei lançamentos nesse arquivo. Use o OFX ou o CSV do seu banco."); return; }
  EXT = { a, onde: a.cartao && D.cartoes.length ? "0" : "debito" }; extPrepara(); extDesenha();
}
const EXT_TIPO = { gasto: "Gasto", recebi: "Recebi", guardei: "Guardei" };
/* decide, para o destino escolhido, o que cada linha do arquivo vira e se já vem marcada */
function extPrepara() {
  const cartao = ehCartao(EXT.onde), c = cartao ? D.cartoes[+EXT.onde] : null, its = EXT.a.itens, ini = T.parseData(D.config.inicioApp), usados = new Set();
  /* cada banco usa um sinal para compra na fatura: vale o sinal da maioria */
  const compra = cartao && its.filter(x => x.v > 0).length > its.length / 2 ? 1 : -1, perto = (l, d, n) => { const x = T.parseData(l.data); return x && Math.abs(x - d) <= n * 864e5 + 36e5; };
  const conta = new Map(); if (cartao) its.forEach(x => { if (!x.n) { const v = br(vencParcela(x.d, c, 0)); conta.set(v, (conta.get(v) || 0) + 1); } });
  const doArquivo = [...conta].sort((a, b) => b[1] - a[1]).map(x => x[0])[0] || (cartao ? br(vencParcela(its.reduce((m, x) => x.d > m ? x.d : m, its[0].d), c, 0)) : "");
  const cats = new Map(); D.lancamentos.forEach(l => { if (l.subcategoria) cats.set(semAcento(l.descricao), l.subcategoria); });
  const doCartao = l => norm(l.categoria) === "cartao", livres = l => !usados.has(l.id), implant = c && c.implantVenc ? T.parseData(c.implantVenc) : null;
  const pagos = new Set(T.vinculoIds(D).map(([id, fid]) => { const l = D.lancamentos.find(x => x.id === id); return fid + "|" + T.mk(T.parseData(l.data) || hoje()); }));
  EXT.ls = its.map((x, i) => {
    const sai = cartao ? x.v * compra > 0 : x.v < 0, v = Math.abs(x.v), n = semAcento(x.desc), o = { i, x, v, sai, tipo: sai ? "gasto" : "recebi", on: true, nota: "", cat: cats.get(n) || "" };
    const fora = nota => Object.assign(o, { on: false, nota });
    if (cartao) {
      o.venc = x.n ? T.parseData(doArquivo) : vencParcela(x.d, c, 0);
      const ja = D.lancamentos.find(l => livres(l) && doCartao(l) && norm(l.cartao) === norm(c.nome) && ((x.chave && l.importId === x.chave) || (Math.abs(num(l.valorAssinado) - (sai ? v : -v)) < (x.n ? 0.06 : 0.005)
        && (x.n ? +l.parcela === x.k && +l.totalParcelas === x.n : l.vencimentoFatura === br(o.venc) && (perto(l, x.d, 3) || l.origem === ORIG_FIXO_CARTAO)))));
      if (ja) { usados.add(ja.id); return fora("já está no app"); }
      if (!sai && /pagamento|pagto|pgto|payment/.test(n)) return fora("pagamento da fatura");
      if (!sai) o.nota = "estorno";
      if (implant && o.venc <= implant) return fora("já contado na implantação da fatura");
      if (x.n) o.nota = "parcela " + x.k + " de " + x.n + (x.k < x.n ? ", as próximas também entram" : "");
    } else {
      const ja = D.lancamentos.find(l => livres(l) && !doCartao(l) && (l.conta || "") === idConta(EXT.onde) && ((x.chave && l.importId === x.chave) || (Math.abs(num(l.valor) - v) < 0.005 && (norm(l.categoria) === "entrada") === !sai && perto(l, x.d, 3))));
      if (ja) { usados.add(ja.id); return fora("já está no app"); }
      if (sai && /fatura|cartao de credito|pagto cartao|pgto cartao|pag cartao/.test(n)) return fora("pagamento de fatura: já sai do saldo pelo cartão");
      const invest = /aplicacao|\brdb\b|\bcdb\b|poupanca|investimento|resgate|tesouro direto/.test(n); if (invest) { if (sai) o.tipo = "guardei"; return fora(sai ? "parece dinheiro guardado: marque se for" : "parece resgate de investimento: marque se for renda"); }
      const k = T.mk(x.d), f = !idConta(EXT.onde) && (D.fixos || []).find(f => norm(f.categoria) === (sai ? "saida" : "entrada") && norm(f.ativo) !== "nao" && !pagos.has(f.id + "|" + k) && (!+f.mesAnual || +f.mesAnual === x.d.getMonth() + 1)
        && (n.includes(semAcento(f.descricao)) || (Math.abs(num(f.valor) - v) < 0.005 && Math.abs(x.d.getDate() - dia(f.diaCobranca)) <= 5)));
      if (f) { pagos.add(f.id + "|" + k); o.fixo = f; o.nota = (sai ? "paga " : "é ") + f.descricao; }
    }
    if (ini && x.d < ini) return fora("antes de você começar a usar o app");
    return o;
  });
}
const extSel = () => EXT.ls.filter(o => o.on);
function extPe() {
  const s = extSel(), n = s.length, soma = f => r2(s.filter(f).reduce((a, o) => a + o.v, 0)), ent = soma(o => o.tipo === "recebi" && !(ehCartao(EXT.onde))), sai = r2(soma(o => o.sai) - (ehCartao(EXT.onde) ? soma(o => !o.sai) : 0));
  return `<div class="ew-cd-tot"><span>${ent > 0 ? "entradas " + fmt(ent) + " · " : ""}saídas</span><b class="num">${fmt(sai)}</b></div>
    <button type="button" class="ew-salvar ${n ? "" : "vazio"}" data-ewext="salva" ${n ? "" : 'aria-disabled="true"'}>${n ? "Importar " + n + (n === 1 ? " lançamento" : " lançamentos") : "Nada marcado"}</button>`;
}
function extDesenha() {
  const cartao = ehCartao(EXT.onde), ls = EXT.ls.slice().sort((a, b) => b.x.d - a.x.d || a.i - b.i), fora = EXT.ls.length - extSel().length;
  const linha = o => `<div class="v2-li ew-ext-l ${o.on ? "" : "off"}"><label><input type="checkbox" data-ewexti="${o.i}" ${o.on ? "checked" : ""}><span class="v2-li-t"><b>${esc(o.x.desc)}</b><small>${ddmm(o.x.d)}${o.nota ? " · " + esc(o.nota) : ""}${o.cat ? " · " + esc(o.cat) : ""}</small></span></label>
    <span class="ew-ext-v"><b class="num ${o.sai ? "" : "ent"}">${o.sai ? "" : "+ "}${fmt(o.v)}</b>${cartao || o.fixo ? "" : `<select data-ewextt="${o.i}" aria-label="Tipo de ${esc(o.x.desc)}">${(o.sai ? ["gasto", "guardei"] : ["recebi"]).map(t => `<option value="${t}" ${o.tipo === t ? "selected" : ""}>${EXT_TIPO[t]}</option>`).join("")}</select>`}</span></div>`;
  const s = tela("ew-ext", `${topoTela("Importar", 'data-ewext="fecha"')}
    <div class="ew-tela-h" style="margin-top:6px">${EXT.ls.length} ${EXT.ls.length === 1 ? "lançamento" : "lançamentos"} no arquivo</div>
    <p class="ew-tela-p">Confira antes de importar.${fora ? " " + fora + (fora === 1 ? " veio desmarcado" : " vieram desmarcados") + ", com o motivo embaixo." : ""}</p>
    <label class="ew-campo" style="margin-top:14px"><span>De onde é este arquivo</span><select data-ewexto="1"><option value="debito" ${EXT.onde === "debito" ? "selected" : ""}>${contas().length ? "Conta principal" : "Conta (débito, Pix, boletos)"}</option>${contas().map(c => `<option value="c:${esc(c.id)}" ${EXT.onde === "c:" + c.id ? "selected" : ""}>${esc(c.nome)}</option>`).join("")}${D.cartoes.map((c, i) => `<option value="${i}" ${EXT.onde === String(i) ? "selected" : ""}>Cartão ${esc(c.nome)}</option>`).join("")}</select></label>
    <div class="v2-lista">${ls.map(linha).join("")}</div>
    <div class="ew-tela-pe" id="ew-ext-pe">${extPe()}</div>`);
  if (!s._ok) { s._ok = true;
    s.addEventListener("click", ev => { const b = ev.target.closest("[data-ewext]"); if (!b) return; if (b.dataset.ewext === "fecha") { fechaTela("ew-ext"); EXT = null; } else extSalva(); });
    s.addEventListener("change", ev => { const e = ev.target.dataset;
      if (e.ewexto) { EXT.onde = ev.target.value; extPrepara(); extDesenha(); return; }
      if (e.ewexti) { const o = EXT.ls[+e.ewexti]; o.on = ev.target.checked; ev.target.closest(".ew-ext-l").classList.toggle("off", !o.on); } else if (e.ewextt) EXT.ls[+e.ewextt].tipo = ev.target.value;
      $("ew-ext-pe").innerHTML = extPe(); }); }
}
function extSalva() {
  const s = extSel(); if (!s.length) return; const cartao = ehCartao(EXT.onde), c = cartao ? D.cartoes[+EXT.onde] : null, ids = [];
  s.forEach(o => { const x = o.x, antes = ids.length, base = { sinal: "+", subcategoria: o.cat, natureza: "", cartao: "", parcela: "", totalParcelas: "", vencimentoFatura: "", origem: "Importado", observacao: "", tags: "" }; if (idConta(EXT.onde)) base.conta = idConta(EXT.onde);
    const poe = p => { const id = novoId(); D.lancamentos.push(Object.assign({ id }, base, { data: br(x.d), descricao: x.desc, valor: o.v, valorAssinado: o.v }, p)); ids.push(id); };
    if (cartao && !o.sai) poe({ valorAssinado: -o.v, sinal: "-", categoria: "Cartão", cartao: c.nome, vencimentoFatura: br(o.venc), origem: "Estorno" });
    else if (cartao && x.n) {
      /* a data guardada é a da compra: alguns bancos trazem a data em que a parcela caiu na fatura */
      let d = x.d; if (br(vencParcela(d, c, x.k - 1)) !== br(o.venc)) d = noMes(o.venc.getFullYear(), o.venc.getMonth() - (x.k - 1), x.d.getDate());
      for (let a = 0; a < 3 && vencParcela(d, c, x.k - 1) > o.venc; a++) d = noMes(d.getFullYear(), d.getMonth() - 1, x.d.getDate());
      const desc = x.desc.replace(/\s*[-–(]?\s*(?:parcela|parc\.?)?\s*\d{1,2}\s*(?:\/|de)\s*\d{1,2}\)?\s*/i, " ").trim() || x.desc;
      for (let p = x.k; p <= x.n; p++) poe({ data: br(d), descricao: desc, categoria: "Cartão", cartao: c.nome, parcela: p, totalParcelas: x.n, vencimentoFatura: br(noMes(o.venc.getFullYear(), o.venc.getMonth() + p - x.k, dia(c.vencimento))) });
    }
    else if (cartao) poe({ categoria: "Cartão", cartao: c.nome, vencimentoFatura: br(o.venc) });
    else if (o.fixo) poe({ fixoId: o.fixo.id, descricao: o.fixo.descricao, categoria: o.fixo.categoria, subcategoria: o.fixo.subcategoria || "", natureza: "Fixa", origem: "Fixo", observacao: x.desc });
    else poe({ categoria: o.tipo === "recebi" ? "Entrada" : o.tipo === "guardei" ? "Economia" : "Diário", natureza: o.tipo === "recebi" ? "Variável" : "" });
    if (x.chave) D.lancamentos.find(l => l.id === ids[antes]).importId = x.chave; });
  fechaTela("ew-ext"); EXT = null; aplica();
  toast(s.length + (s.length === 1 ? " lançamento importado." : " lançamentos importados."), () => { tiraIds(ids); aplica(); });
}
function zerar() {
  if (!confirm("Apagar todos os dados deste aparelho? Isso não pode ser desfeito. Faça um backup antes, se quiser guardar.")) return;
  try { localStorage.removeItem(K); localStorage.removeItem(KP); localStorage.removeItem(KD); } catch (e) {}
  espelho(K, null); espelho(KP, null); if (NAT && NAT.lembretes) NAT.lembretes("[]");
  if (NAT) setTimeout(() => location.reload(), 300); else location.reload();   // no app, dá tempo do aparelho limpar a cópia
}

/* ---------- dados que não puderam ser lidos ----------
   A abertura guardou uma cópia do texto (KD). Nada é apagado nem gravado por cima sem a pessoa escolher. */
function telaDanificado() {
  const s = tela("ew-dan", `<h1 class="ew-tela-h">Não consegui ler seus dados</h1>
    <p class="ew-tela-p">O arquivo deste aparelho está danificado. Guardei uma cópia dele e nada foi apagado. Se você tem um backup, restaure agora.</p>
    <div class="ew-dan-b"><button type="button" class="ew-salvar" data-ewdan="restaura">Restaurar backup</button>
      <button type="button" class="ob-voltar" data-ewdan="copia">Salvar a cópia danificada</button>
      <button type="button" class="ew-perigo" data-ewdan="zero">Começar do zero</button></div>`);
  s.addEventListener("click", ev => { const b = ev.target.closest("[data-ewdan]"); if (!b) return; const a = b.dataset.ewdan;
    if (a === "restaura") restaurar();
    else if (a === "copia") { const nome = "eyes-wide-danificado-" + iso(new Date()) + ".txt", texto = localStorage.getItem(KD) || ""; if (NAT) NAT.salvarBackup(nome, texto); else baixa(nome, texto, "text/plain"); }
    else if (confirm("Começar do zero? A cópia danificada continua guardada neste aparelho.")) { fechaTela("ew-dan"); abreOnboarding(false); } });
}

/* ---------- onboarding ---------- */
const OLHO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 12s3.4-5.6 9.5-5.6 9.5 5.6 9.5 5.6-3.4 5.6-9.5 5.6S2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/></svg>';
const PASSOS = ["intro", "renda", "saldo", "fixos", "diario", "cartoes", "faturas", "meta", "fim"];
/* o passo "faturas" só existe para quem cadastrou cartão */
const passoVizinho = dir => { let p = OB.passo + dir; if (PASSOS[p] === "faturas" && !(OB.temCartao && OB.cartoes.length)) p += dir; return Math.max(0, Math.min(PASSOS.length - 1, p)); };
const OB = { passo: 0, rendas: [{ desc: "Salário", valor: "", dia: "" }], saldo: "", negativo: false, fixos: [], diario: "", temCartao: null, cartoes: [], guardar: null, metaModo: "%", meta: "", editando: false, erro: "" };
const fechSugerido = v => v ? ((v - 7 - 1 + 31) % 31) + 1 : "";
const rendaTotal = () => OB.rendas.reduce((a, r) => a + (+r.anual ? 0 : num(r.valor)), 0);   // o que cai uma vez por ano não conta como renda do mês
/* "Repete": todo mês ou uma vez por ano, num mês (IPVA, matrícula, 13º, assinatura anual) */
const campoRepete = (k, v) => `<label class="ew-campo"><span>Repete</span><select data-f="${k}"><option value="">Todo mês</option>${MESL.map((m, i) => `<option value="${i + 1}" ${+v === i + 1 ? "selected" : ""}>Uma vez por ano, em ${m}</option>`).join("")}</select></label>`;
const contaMes = ls => { const n = ls.filter(f => num(f.valor) > 0), a = n.filter(f => +f.anual).length; return [n.length, n.filter(f => !+f.anual).reduce((t, f) => t + num(f.valor), 0), a]; };
const resumoFixos = (ls, um, varios) => { const [n, t, a] = contaMes(ls); return n ? n + " " + (n === 1 ? um : varios) + " · " + fmt(t) + " por mês" + (a ? " · " + a + (a === 1 ? " anual" : " anuais") : "") : "nenhuma"; };
function obEl() { let o = $("ew-ob"); if (!o) { o = document.createElement("div"); o.id = "ew-ob"; o.setAttribute("role", "dialog"); o.setAttribute("aria-label", "Configuração inicial"); document.body.appendChild(o);
  o.addEventListener("click", obClique); o.addEventListener("input", obDigita); } return o; }
function abreOnboarding(editando) {
  OB.guia = false; OB.editando = !!editando; OB.passo = editando ? 1 : 0; OB.erro = ""; OB.unico = null;
  document.documentElement.style.overflow = "hidden";
  obDesenha(1);
}
function abreEditar() { preencheOB(); renderEditar(); EW.mostra("editar"); }
function editaItem(p) { preencheOB(); OB.editando = true; OB.unico = p; OB.passo = PASSOS.indexOf(p); OB.erro = "";
  document.documentElement.style.overflow = "hidden"; obDesenha(1); }
function voltaEditar() { fechaOnboarding(); preencheOB(); renderEditar(); }
/* edição: lista do que dá para mudar; cada item abre só a sua tela */
const EDITAVEIS = [
  ["renda", "Renda fixa", () => fmt(rendaTotal()) + " por mês"],
  ["saldo", "Saldo da conta hoje", () => fmt(num(OB.saldo) * (OB.negativo ? -1 : 1))],
  ["fixos", "Contas fixas", () => resumoFixos(OB.fixos, "conta", "contas")],
  ["diario", "Gasto do dia a dia", () => num(OB.diario) ? fmt(num(OB.diario)) + " por mês (ponto de partida)" : "não informado"],
  ["assin", "Assinaturas do cartão", () => D.cartoes.length ? resumoFixos(OB.assin, "assinatura", "assinaturas") : "sem cartão cadastrado"],
  ["cartoes", "Cartões", () => OB.temCartao && OB.cartoes.length ? OB.cartoes.map(c => c.nome).join(", ") : "nenhum"],
  ["meta", "Meta de economia", () => OB.guardar && num(OB.meta) ? String(OB.meta).replace(".", ",") + "% da renda" : "nenhuma"]
];
/* UI v2: cabeçalho das telas secundárias (o mesmo do painel: voltar 44px + título) */
const topoApp = (tit, para) => `<div class="v2-mv-top v2-sec-top"><button type="button" class="v2-mv-x voltar" data-go="${para || "mais"}" aria-label="Voltar"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button><h1 class="v2-mv-t">${tit}</h1></div>`;
const EDIT_CHIP = { renda: ["entrada", "+"], saldo: ["neu", "="], fixos: ["saida", "−"], diario: ["diario", "D"], assin: ["cartao", "A"], cartoes: ["cartao", "C"], meta: ["economia", "%"] };
function renderEditar() {
  const sec = $("tab-editar"); if (!sec) return;
  sec.innerHTML = topoApp("Editar") + `<p class="v2-sub2">Toque no que quer mudar. Só o item escolhido é salvo.</p>
    <div class="v2-lista ob-lista">${EDITAVEIS.map(([p, rot, res]) => `<button type="button" class="ob-ed v2-li" data-ewe="${p}"><span class="v2-chip ${EDIT_CHIP[p][0]}" aria-hidden="true">${EDIT_CHIP[p][1]}</span><span class="v2-li-t"><b>${rot}</b><small>${esc(res())}</small></span><span class="chev" aria-hidden="true">›</span></button>`).join("")}</div>`;
}
function preencheOB() {
  const fx = D.fixos || [], cfg = D.config || {};
  const ent = fx.filter(f => norm(f.categoria) === "entrada" && norm(f.natureza) === "fixa" && norm(f.ativo) !== "nao");
  OB.rendas = ent.length ? ent.map(f => ({ desc: f.descricao, valor: fmtIn(f.valor), dia: vm(f.diaCobranca), anual: vm(f.mesAnual || ""), id: f.id })) : [{ desc: "Salário", valor: "", dia: "" }];
  OB.fixos = fx.filter(f => norm(f.categoria) === "saida" && norm(f.ativo) !== "nao").map(f => { const fm = T.parseData(f.fim);
    return { desc: f.descricao, valor: fmtIn(f.valor), dia: vm(f.diaCobranca), varia: norm(f.valorVariavel) === "sim", fim: fm ? iso(fm).slice(0, 7) : "", cat: f.subcategoria || "", anual: vm(f.mesAnual || ""), id: f.id }; });
  OB.assin = fx.filter(f => norm(f.categoria) === "cartao" && norm(f.ativo) !== "nao" && !assinAcabou(f)).map(f => { const fm = T.parseData(f.fim);
    return { desc: f.descricao, valor: fmtIn(f.valor), cartao: Math.max(0, D.cartoes.findIndex(c => norm(c.nome) === norm(f.cartao))), varia: norm(f.valorVariavel) === "sim", fim: fm ? iso(fm).slice(0, 7) : "", anual: vm(f.mesAnual || ""), id: f.id }; });
  let sh = null; try { sh = T.simular(D, [], { meses: 1 }).saldoHoje; if (contas().length) sh = T.saldosContasDe(D).principal; } catch (e) {}
  if (sh != null) sh = Math.round(sh * 100) / 100; OB.saldoAntes = sh; OB.saldo = sh != null ? fmtIn(Math.abs(sh)) : ""; OB.negativo = sh != null && sh < 0;
  OB.diario = cfg.diarioMensal ? fmtIn(cfg.diarioMensal) : "";
  OB.temCartao = D.cartoes.length > 0;
  OB.cartoes = D.cartoes.map((c, i) => ({ nome: c.nome, cor: corDe(i), venc: vm(c.vencimento), fech: vm(c.fechamento), ultima: c.ultimaFatura ? fmtIn(c.ultimaFatura) : "", orig: c.nome }));
  OB.guardar = !cfg.semMeta; OB.metaModo = "%"; OB.meta = cfg.semMeta ? "" : vm(cfg.metaEconomia || "");
}
function obDesenha(dir) {
  const o = obEl(), p = OB.unico || PASSOS[OB.passo], tot = PASSOS.length - 1;
  if (OB.unico) {
    o.innerHTML = `<div class="ob-top"><div class="ob-cab"><button type="button" class="ob-volta-l" data-ob="escolha">‹ Editar</button></div></div>
      <div class="ob-corpo ${dir > 0 ? "ent" : "vol"}">${PASSO[p]()}<div class="ob-erro" role="alert">${esc(OB.erro)}</div></div>
      <div class="ob-pe"><button type="button" class="ob-voltar" data-ob="escolha">Cancelar</button><button type="button" class="ew-salvar" data-ob="prox">Salvar</button></div>`;
    o.scrollTop = 0; return;
  }
  const pe = p === "intro" ? `<button type="button" class="ew-salvar" data-ob="prox">Começar</button>`
    : `<button type="button" class="ob-voltar" data-ob="volta" ${OB.editando && OB.passo === 1 ? 'data-sair="1"' : ""}>${OB.editando && OB.passo === 1 ? "Cancelar" : "Voltar"}</button>
       <button type="button" class="ew-salvar" data-ob="prox">${p === "fim" ? (OB.editando ? "Salvar alterações" : "Abrir o EYES WIDE") : "Continuar"}</button>`;
  o.innerHTML = `<div class="ob-top"><div class="ob-bar" aria-hidden="true"><i style="width:${(OB.passo / tot * 100).toFixed(1)}%"></i></div></div>
    <div class="ob-corpo ${dir > 0 ? "ent" : "vol"}">${PASSO[p]()}<div class="ob-erro" role="alert">${esc(OB.erro)}</div></div>
    <div class="ob-pe">${pe}</div>`;
  o.scrollTop = 0;
}
const campo = (rot, attrs, val, extra) => `<label class="ew-campo"><span>${rot}</span><input ${attrs} value="${esc(val)}">${extra || ""}</label>`;
const PASSO = {
  intro: () => `<div class="ob-marca"><span class="sym">${OLHO}</span><b>EYES WIDE<i>.</i></b></div>
    <h1>Veja quanto sobra antes do mês acabar.</h1>
    <p class="ob-sub">O EYES WIDE junta o que é fixo na sua vida com o que você gasta no dia a dia e mostra o futuro do seu dinheiro: quanto sobra, como fica o saldo em cada dia, meses à frente.</p>
    <ul class="ob-pontos"><li><span class="n">1</span><span><b>Conte o que é fixo:</b> renda, contas e cartões. Leva uns 2 minutos.</span></li>
      <li><span class="n">2</span><span><b>Lance os gastos em 3 toques:</b> valor e onde pagou.</span></li>
      <li><span class="n">3</span><span><b>O app aprende com o seu uso</b> e ajusta a previsão sozinho.</span></li></ul>
    <p class="ob-sub" style="margin-top:18px;font-size:13.5px">Tudo pode ser mudado depois. Seus dados ficam só neste aparelho.</p>`,
  renda: () => `<h1>Quanto você recebe por mês?</h1><p class="ob-sub">Só a renda fixa: salário, pró-labore, aposentadoria. Dinheiro extra você lança quando entrar.</p>
    ${OB.rendas.map((r, i) => `<div class="ob-item">${OB.rendas.length > 1 ? `<button type="button" class="x" data-ob="tira" data-l="rendas" data-i="${i}" aria-label="Remover">×</button>` : ""}
      ${campo("Nome", `data-f="rendas.${i}.desc" autocomplete="off"`, r.desc)}
      <div class="ew-linha">${campo("Valor por mês (R$)", `data-f="rendas.${i}.valor" ${CENT}`, r.valor)}${campo("Dia que cai", `data-f="rendas.${i}.dia" inputmode="numeric" placeholder="5"`, r.dia)}</div>${campoRepete(`rendas.${i}.anual`, r.anual)}</div>`).join("")}
    <button type="button" class="ob-add" data-ob="add" data-l="rendas">+ Outra renda fixa</button>`,
  saldo: () => `<h1>Quanto você tem na conta hoje?</h1><p class="ob-sub">Pode ser aproximado. É daqui que o app projeta seu saldo dia a dia, e você corrige quando quiser.</p>
    <div class="ew-valor"><span>R$</span><input data-f="saldo" ${CENT} aria-label="Saldo na conta" value="${esc(OB.saldo)}"></div>
    <label class="sw-l"><span>Estou no negativo (cheque especial)</span><input type="checkbox" data-f="negativo" ${OB.negativo ? "checked" : ""} style="width:22px;height:22px"></label>`,
  fixos: () => `<h1>Quais contas fixas saem da sua conta todo mês?</h1><p class="ob-sub">Aluguel, financiamento, escola, internet, plano de saúde… As que vêm no cartão de crédito entram na fatura, então ficam de fora daqui.</p>
    ${OB.fixos.map((f, i) => `<div class="ob-item"><button type="button" class="x" data-ob="tira" data-l="fixos" data-i="${i}" aria-label="Remover">×</button>
      ${campo("Nome", `data-f="fixos.${i}.desc" autocomplete="off" placeholder="Aluguel"`, f.desc)}
      <div class="ew-linha">${campo("Valor (R$)", `data-f="fixos.${i}.valor" ${CENT}`, f.valor)}${campo("Dia que vence", `data-f="fixos.${i}.dia" inputmode="numeric" placeholder="10"`, f.dia)}</div>
      ${campoRepete(`fixos.${i}.anual`, f.anual)}
      <label class="sw-l"><span>O valor muda um pouco todo mês</span><input type="checkbox" data-f="fixos.${i}.varia" ${f.varia ? "checked" : ""} style="width:22px;height:22px"></label>
      ${campo("Termina em (opcional: mês da última cobrança)", `data-f="fixos.${i}.fim" type="month" min="${iso(hoje()).slice(0, 7)}"`, f.fim || "")}
      <button type="button" class="ew-catl ob-catl" data-ob="cat" data-i="${i}"><span class="ew-catl-r">Categoria (opcional)</span><span class="ew-catl-v ${f.cat ? "on" : ""}">${f.cat ? dotCat(f.cat) + esc(f.cat) : "Sem categoria"}</span><span class="chev" aria-hidden="true">›</span></button></div>`).join("")}
    <button type="button" class="ob-add" data-ob="add" data-l="fixos">+ Adicionar conta fixa</button>
    ${OB.fixos.length ? "" : `<p class="ew-nota">Não tem nenhuma? Pode continuar.</p>`}`,
  /* só na edição: os fixos de cartão, sem precisar refazer a implantação da fatura */
  assin: () => !D.cartoes.length ? `<h1>Assinaturas do cartão</h1><p class="ob-sub">Cadastre um cartão primeiro, em Editar › Cartões.</p>` : `<h1>O que o cartão cobra todo mês?</h1><p class="ob-sub">Streaming, academia, seguro. O valor novo vale nas faturas que ainda vão vencer; nas que já venceram, nada muda.</p>
    ${OB.assin.map((f, i) => `<div class="ob-item"><button type="button" class="x" data-ob="tira" data-l="assin" data-i="${i}" aria-label="Remover ${esc(f.desc)}">×</button>
      ${campo("Nome", `data-f="assin.${i}.desc" autocomplete="off" placeholder="Netflix"`, f.desc)}
      ${campo("Valor (R$)", `data-f="assin.${i}.valor" ${CENT}`, f.valor)}
      ${D.cartoes.length > 1 ? `<label class="ew-campo"><span>Cartão</span><select data-f="assin.${i}.cartao">${D.cartoes.map((c, j) => `<option value="${j}" ${+f.cartao === j ? "selected" : ""}>${esc(c.nome)}</option>`).join("")}</select></label>` : ""}
      ${campoRepete(`assin.${i}.anual`, f.anual)}
      ${campo("Última fatura com ela (opcional)", `data-f="assin.${i}.fim" type="month" min="${iso(hoje()).slice(0, 7)}"`, f.fim || "")}</div>`).join("")}
    <button type="button" class="ob-add" data-ob="add" data-l="assin">+ Adicionar assinatura</button>
    <p class="ew-nota">Cancelou, mas ela ainda vem na próxima fatura? Em vez de remover, preencha "Última fatura com ela".</p>`,
  diario: () => `<h1>Quanto você gasta por mês no dia a dia?</h1><p class="ob-sub">Mercado, Uber, delivery, farmácia… no débito e no Pix. Um chute serve.</p>
    <div class="ew-valor"><span>R$</span><input data-f="diario" ${CENT} aria-label="Gasto mensal do dia a dia" value="${esc(OB.diario)}"></div>
    <p class="ew-nota">É só o ponto de partida. Conforme você lança, o app troca esse número pelo seu gasto real. Se você estiver gastando mais do que disse, ele ajusta na hora e te avisa.</p>`,
  cartoes: () => `<h1>Você usa cartão de crédito?</h1>
    <div class="ob-opc"><button type="button" data-ob="cartao" data-v="1" aria-pressed="${OB.temCartao === true}">Sim</button><button type="button" data-ob="cartao" data-v="0" aria-pressed="${OB.temCartao === false}">Não</button></div>
    ${OB.temCartao ? OB.cartoes.map((c, i) => `<div class="ob-item"><button type="button" class="x" data-ob="tira" data-l="cartoes" data-i="${i}" aria-label="Remover">×</button>
      ${campo("Nome do cartão", `data-f="cartoes.${i}.nome" autocomplete="off" placeholder="Nubank"`, c.nome)}
      <div class="ew-campo"><span>Cor</span><div class="ob-cores">${[0, 1, 2, 3, 4, 5].map(k => `<button type="button" class="ew-cdot pal-${k}" style="width:44px;height:44px;border-radius:12px" data-ob="cor" data-i="${i}" data-k="${k}" aria-pressed="${c.cor === k}" aria-label="Cor ${k + 1}"></button>`).join("")}</div></div>
      <div class="ew-linha">${campo("Dia do vencimento", `data-f="cartoes.${i}.venc" inputmode="numeric" placeholder="10"`, c.venc)}${campo("Dia do fechamento", `data-f="cartoes.${i}.fech" inputmode="numeric" placeholder="${fechSugerido(dia(c.venc)) || "3"}"`, c.fech)}</div>
      <p class="ew-nota">Não sabe o fechamento? Deixe em branco: usamos 7 dias antes do vencimento${dia(c.venc) ? " (dia " + fechSugerido(dia(c.venc)) + ")" : ""}.</p></div>`).join("") + `<button type="button" class="ob-add" data-ob="add" data-l="cartoes">+ Outro cartão</button>` : ""}`,
  faturas: () => `<h1>Quanto veio a última fatura de cada cartão?</h1><p class="ob-sub">Pode ser aproximado. Ela entra no histórico das faturas e serve de ponto de partida para prever o cartão até o app conhecer o seu padrão. Se ainda não foi paga, entra como conta a pagar.</p>
    ${OB.cartoes.map((c, i) => `<div class="ob-item ob-fat"><div class="ob-fat-h"><span class="ew-cdot pal-${c.cor % 6}"></span><b>${esc(String(c.nome).trim() || "Cartão " + (i + 1))}</b><small>${ultimaFaturaTxt(c)}</small></div>
      ${campo("Valor da última fatura (R$)", `data-f="cartoes.${i}.ultima" ${CENT}`, c.ultima)}</div>`).join("")}
    <p class="ew-nota">Não lembra? Deixe em branco: o app aprende sozinho depois da primeira fatura.</p>`,
  meta: () => { const rt = rendaTotal(), v = num(OB.meta), pct = OB.metaModo === "%" ? v : (rt ? v / rt * 100 : 0), val = OB.metaModo === "%" ? rt * v / 100 : v;
    return `<h1>Quer começar a guardar dinheiro todo mês?</h1>
    <div class="ob-opc"><button type="button" data-ob="guardar" data-v="1" aria-pressed="${OB.guardar === true}">Sim, quero guardar</button><button type="button" data-ob="guardar" data-v="0" aria-pressed="${OB.guardar === false}">Agora não</button></div>
    ${OB.guardar ? `<div class="ew-campo" style="margin-top:16px"><span>Quanto?</span><div class="ew-seg"><button type="button" data-ob="modo" data-v="%" aria-pressed="${OB.metaModo === "%"}">% da renda</button><button type="button" data-ob="modo" data-v="R$" aria-pressed="${OB.metaModo === "R$"}">Valor em R$</button></div></div>
      <div class="ew-valor"><span>${OB.metaModo === "%" ? "%" : "R$"}</span><input data-f="meta" ${OB.metaModo === "%" ? 'inputmode="decimal" placeholder="10"' : CENT} aria-label="Meta" value="${esc(OB.meta)}"></div>
      <p class="ob-res" id="ob-res">${v ? (OB.metaModo === "%" ? "= " + fmt(val) + " por mês" : "= " + pct.toFixed(1).replace(".", ",") + "% da sua renda fixa") : ""}</p>` : ""}`; },
  fim: () => { const rt = rendaTotal(), ft = contaMes(OB.fixos)[1];
    return `<div class="ob-marca"><span class="sym">${OLHO}</span><b>Tudo pronto<i>.</i></b></div>
    <ul class="ob-pontos">
      <li><span class="n">R$</span><span><b>Renda fixa:</b> ${fmt(rt)} por mês</span></li>
      <li><span class="n">−</span><span><b>Contas fixas:</b> ${OB.fixos.length ? fmt(ft) + " (" + OB.fixos.length + (OB.fixos.length === 1 ? " conta)" : " contas)") : "nenhuma"}</span></li>
      <li><span class="n">▭</span><span><b>Cartões:</b> ${OB.temCartao && OB.cartoes.length ? OB.cartoes.map(c => esc(c.nome)).join(", ") : "nenhum"}</span></li>
      <li><span class="n">%</span><span><b>Meta:</b> ${OB.guardar && num(OB.meta) ? (OB.metaModo === "%" ? num(OB.meta) + "% da renda" : fmt(num(OB.meta)) + " por mês") : "por enquanto, nenhuma"}</span></li></ul>
    <p class="ob-sub" style="margin-top:18px">Agora é só lançar os gastos pelo botão <b>+</b> no meio do menu. Nas primeiras semanas a previsão usa o que você informou aqui; depois, o seu gasto real.</p>`; }
};
function obDigita(ev) {
  const k = ev.target.dataset.f; if (!k) return;
  const val = ev.target.type === "checkbox" ? ev.target.checked : ev.target.value;
  const ps = k.split("."); let o = OB; for (let i = 0; i < ps.length - 1; i++) o = o[ps[i]]; o[ps[ps.length - 1]] = val;
  if (k === "meta") { const r = $("ob-res"); if (r) { const rt = rendaTotal(), v = num(OB.meta); r.textContent = v ? (OB.metaModo === "%" ? "= " + fmt(rt * v / 100) + " por mês" : "= " + (rt ? (v / rt * 100) : 0).toFixed(1).replace(".", ",") + "% da sua renda fixa") : ""; } }
}
function valida() {
  const p = OB.unico || PASSOS[OB.passo];
  if (p === "assin") for (const f of OB.assin) { if (!String(f.desc).trim()) return "Dê um nome para cada assinatura."; if (!(num(f.valor) > 0)) return "Digite o valor de \"" + f.desc + "\"."; }
  if (p === "renda") { for (const r of OB.rendas) { if (num(r.valor) > 0 && !dia(r.dia)) return "Diga em que dia cai a renda (de 1 a 31)."; }
    if (!OB.rendas.some(r => num(r.valor) > 0)) return "Informe pelo menos uma renda fixa. Se não tiver, coloque a média que costuma receber."; }
  if (p === "saldo" && String(OB.saldo).trim() === "") return "Informe o saldo, mesmo aproximado (pode ser 0).";
  if (p === "fixos") for (const f of OB.fixos) { if (f.fim && f.fim < iso(hoje()).slice(0, 7)) return "O término de \"" + f.desc + "\" já passou. Se a conta acabou, remova ela.";  if (!String(f.desc).trim() && num(f.valor) > 0) return "Dê um nome para cada conta."; if (num(f.valor) > 0 && !dia(f.dia)) return "Diga o dia de vencimento de \"" + f.desc + "\"."; }
  if (p === "cartoes") { if (OB.temCartao == null) return "Escolha sim ou não.";
    if (OB.temCartao) { if (!OB.cartoes.length) return "Adicione pelo menos um cartão, ou escolha \"Não\".";
      for (const c of OB.cartoes) { if (!String(c.nome).trim()) return "Dê um nome para cada cartão."; if (!dia(c.venc)) return "Diga o dia de vencimento do " + c.nome + "."; }
      const ns = OB.cartoes.map(c => norm(c.nome)); if (new Set(ns).size !== ns.length) return "Dois cartões estão com o mesmo nome."; } }
  if (p === "meta") { if (OB.guardar == null) return "Escolha uma opção."; if (OB.guardar && !(num(OB.meta) > 0)) return "Diga quanto quer guardar, ou escolha \"Agora não\"."; }
  return "";
}
function obClique(ev) {
  const b = ev.target.closest("[data-ob]"); if (!b) return;
  const a = b.dataset.ob;
  if (a === "prox") { OB.erro = valida(); if (OB.erro) { obDesenhaErro(); return; }
    if (OB.unico === "assin") return salvaAssin();
    if (OB.unico || PASSOS[OB.passo] === "fim") return conclui();
    OB.passo = passoVizinho(1); obDesenha(1); }
  else if (a === "escolha") voltaEditar();
  else if (a === "guia") guiaVai(b.dataset.v);
  else if (a === "volta") { if (b.dataset.sair) { fechaOnboarding(); return; } OB.erro = ""; OB.passo = passoVizinho(-1); obDesenha(-1); }
  else if (a === "add") { const l = b.dataset.l;
    OB[l].push(l === "rendas" ? { desc: "", valor: "", dia: "" } : l === "fixos" ? { desc: "", valor: "", dia: "", varia: false } : l === "assin" ? { desc: "", valor: "", cartao: 0, varia: false, fim: "", anual: "" } : { nome: "", cor: OB.cartoes.length % 6, venc: "", fech: "", ultima: "" });
    OB.erro = ""; obDesenha(0); const its = $("ew-ob").querySelectorAll(".ob-item"); const u = its[its.length - 1]; if (u) { u.scrollIntoView({ block: "center" }); const i = u.querySelector("input"); if (i) i.focus(); } }
  else if (a === "tira") { OB[b.dataset.l].splice(+b.dataset.i, 1); obDesenha(0); }
  else if (a === "cartao") { OB.temCartao = b.dataset.v === "1"; if (OB.temCartao && !OB.cartoes.length) OB.cartoes.push({ nome: "", cor: 0, venc: "", fech: "", ultima: "" }); OB.erro = ""; obDesenha(0); }
  else if (a === "cor") { OB.cartoes[+b.dataset.i].cor = +b.dataset.k; b.parentNode.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); }
  else if (a === "guardar") { OB.guardar = b.dataset.v === "1"; OB.erro = ""; obDesenha(0); }
  else if (a === "cat") { const f = OB.fixos[+b.dataset.i]; abreCat(f.cat, nome => { f.cat = nome; const o = $("ew-ob"), y = o.scrollTop; obDesenha(0); o.scrollTop = y; }); }
  else if (a === "modo") { OB.metaModo = b.dataset.v; OB.meta = ""; obDesenha(0); }
}
function obDesenhaErro() { const e = $("ew-ob").querySelector(".ob-erro"); if (e) e.textContent = OB.erro; }
function fechaOnboarding() { const o = $("ew-ob"); if (o) { o.style.transition = "opacity .3s"; o.style.opacity = "0"; setTimeout(() => o.remove(), 320); } document.documentElement.style.overflow = ""; }
/* vencimento da última fatura fechada de um cartão (a que vence antes da fatura onde cai uma compra feita hoje) */
function ultimoVenc(c) { const r = regra(c), v1 = T.vencimentoDe(hoje(), r); return noMes(v1.getFullYear(), v1.getMonth() - 1, r.venc); }
const ultimaFaturaTxt = c => { const v = dia(c.venc); if (!v) return ""; const ant = ultimoVenc({ fechamento: dia(c.fech) || fechSugerido(v), fechamentoFevereiro: Math.min(28, dia(c.fech) || fechSugerido(v)), vencimento: v });
  return (ant < hoje() ? "venceu em " : "vence em ") + br(ant); };
/* mês da fatura em aberto do cartão de uma assinatura ("2026-11") e se ela já terminou antes dele */
const mesAberto = nome => T.mk(vencAberta(D.cartoes.find(c => norm(c.nome) === norm(nome)) || D.cartoes[0]));
const assinAcabou = f => { const fm = T.parseData(f.fim); return !!fm && !!D.cartoes.length && T.mk(fm) < mesAberto(f.cartao); };
function renomeiaFixos(nomes) {   // Map id → nome novo: os pagamentos já feitos continuam ligados pelo id
  const trocou = new Set([...nomes].filter(([id, n]) => { const f = D.fixos.find(x => x.id === id); return f && f.descricao !== n; }).map(([id]) => id));
  if (trocou.size) { const de = new Map(T.vinculoIds(D)); D.lancamentos.forEach(l => { if (trocou.has(de.get(l.id))) l.fixoId = de.get(l.id); }); }
}
function salvaAssin() {
  const fimDe = (mes, c) => { if (!/^\d{4}-\d{2}$/.test(mes || "")) return ""; const [y, m] = mes.split("-").map(Number); return br(noMes(y, m - 1, dia(c.vencimento) || 1)); };
  renomeiaFixos(new Map(OB.assin.filter(a => a.id).map(a => [a.id, String(a.desc).trim()])));
  const ficam = new Map(OB.assin.filter(a => a.id).map(a => [a.id, a]));
  const poe = (f, a) => { const c = D.cartoes[+a.cartao] || D.cartoes[0]; return Object.assign(f, { descricao: String(a.desc).trim(), valor: num(a.valor), cartao: c.nome, fim: fimDe(a.fim, c), mesAnual: +a.anual || "" }); };
  D.fixos = D.fixos.filter(f => { if (norm(f.categoria) !== "cartao" || norm(f.ativo) === "nao" || assinAcabou(f)) return true;
    const a = ficam.get(f.id); if (a) { poe(f, a); return true; }
    /* removida: sai da fatura em aberto em diante; numa fatura que já fechou ela continua (foi cobrada) */
    const [y, m] = mesAberto(f.cartao).split("-").map(Number), ult = new Date(y, m - 2, 1), ini = T.parseData(f.inicio);
    if (ini && T.mk(ini) > T.mk(ult)) return false;
    f.fim = br(ult); return true; })
    .concat(OB.assin.filter(a => !a.id).map(a => { const f = poe({ valorVariavel: "Não", tolerancia: 0, categoria: "Cartão", subcategoria: "", natureza: "Fixa", diaCobranca: "", ativo: "Sim" }, a); f.inicio = "01/" + mesAberto(f.cartao).split("-").reverse().join("/"); return f; }));
  fechaOnboarding(); aplica(); toast("Alteração salva."); preencheOB(); renderEditar();
}
function conclui() {
  const h = hoje(), y = h.getFullYear(), m = h.getMonth(), ini1 = br(new Date(y, m, 1));
  const antigos = new Map((D.fixos || []).filter(f => f.id).map(f => [f.id, f]));
  const fimDe = (mes, d) => { if (!mes || !/^\d{4}-\d{2}$/.test(mes)) return ""; const [fy, fm] = mes.split("-").map(Number); return br(noMes(fy, fm - 1, d || 1)); };
  const fixo = (id, desc, valor, d, cat, varia, fimMes, sub, anual) => { const a = OB.editando && id ? antigos.get(id) : null; return { ...(a ? { id: a.id } : {}), descricao: desc, valor, valorVariavel: varia ? "Sim" : "Não", tolerancia: varia ? 10 : 0,
    categoria: cat, subcategoria: sub || "", natureza: "Fixa", diaCobranca: d, cartao: "", inicio: a && a.inicio ? a.inicio : ini1, fim: fimDe(fimMes, d), mesAnual: +anual || "", ativo: "Sim" }; };
  const rendas = OB.rendas.filter(r => num(r.valor) > 0).map(r => fixo(r.id, String(r.desc).trim() || "Renda", num(r.valor), dia(r.dia), "Entrada", false, "", "", r.anual));
  const contas = OB.fixos.filter(f => num(f.valor) > 0).map(f => fixo(f.id, String(f.desc).trim(), num(f.valor), dia(f.dia), "Saída", !!f.varia, f.fim, f.cat, f.anual));
  const cartoes = (OB.temCartao ? OB.cartoes : []).map(c => { const v = dia(c.venc), fe = dia(c.fech) || fechSugerido(v);
    /* na edição, o que a tela não mostra (implantação da fatura, por exemplo) continua como estava */
    const ant = OB.editando && c.orig ? D.cartoes.find(x => norm(x.nome) === norm(c.orig)) : null;
    return { ...ant, nome: String(c.nome).trim(), fechamento: fe, fechamentoFevereiro: Math.min(28, fe), vencimento: v, cor: c.cor, ultimaFatura: num(c.ultima) }; });
  const rt = rendaTotal(), mv = num(OB.meta);
  const metaPct = OB.guardar ? (OB.metaModo === "%" ? mv : (rt ? mv / rt * 100 : 0)) : 0;
  const cfg = Object.assign({}, D.config, { diarioMensal: num(OB.diario), metaEconomia: OB.guardar && metaPct > 0 ? +metaPct.toFixed(2) : "", semMeta: !OB.guardar });
  const saldo = num(OB.saldo) * (OB.negativo ? -1 : 1);
  if (!OB.editando) {
    cfg.inicioApp = br(h);
    D = { meta: Object.assign({}, D.meta, { novo: false }), config: cfg, cartoes, fixos: rendas.concat(contas), lancamentos: [],
      conciliacoes: [{ data: br(h), tipo: "Saldo inicial", referencia: "Início do app", valorReal: saldo, valorCalculado: "", diferenca: "" }] };
    /* contas e rendas que já venceram neste mês: já aconteceram antes do app (o saldo informado hoje já as considera) */
    D.fixos.forEach(f => { if (f.diaCobranca < h.getDate() && (!f.mesAnual || f.mesAnual === m + 1)) { const id = novoId();
      D.lancamentos.push({ id, data: br(noMes(y, m, f.diaCobranca)), descricao: f.descricao, valor: f.valor, valorAssinado: f.valor, sinal: "+", categoria: f.categoria, subcategoria: f.subcategoria || "",
        natureza: "Fixa", cartao: "", parcela: "", totalParcelas: "", vencimentoFatura: "", origem: "onboarding", observacao: "registrado no início do app", tags: "" }); } });
    /* dia a dia antes do app: os dias do mês que já passaram também tiveram gastos; entra uma estimativa, marcada como tal
       (não muda o saldo informado hoje, e o aprendizado do app ignora esse valor) */
    if (cfg.diarioMensal > 0 && h.getDate() > 1) { const id = novoId(), v = Math.round(cfg.diarioMensal / 30 * (h.getDate() - 1) * 100) / 100;
      D.lancamentos.push({ id, data: br(new Date(y, m, h.getDate() - 1)), descricao: "Dia a dia antes do app (estimativa)", valor: v, valorAssinado: v, sinal: "+", categoria: "Diário",
        subcategoria: "", natureza: "", cartao: "", parcela: "", totalParcelas: "", vencimentoFatura: "", origem: "onboarding", observacao: "estimativa dos dias do mês antes de começar a usar o app", tags: "" }); }
    /* fatura que já fechou e ainda vai vencer: o valor informado como "última fatura" é exatamente o que vai sair da conta */
    cartoes.forEach(c => { if (!(c.ultimaFatura > 0) || !c.vencimento) return; const ant = ultimoVenc(c), paga = ant < h, id = novoId();
      D.lancamentos.push({ id, data: br(paga ? ant : h), descricao: paga ? "Última fatura (paga)" : "Última fatura (a pagar)", valor: c.ultimaFatura, valorAssinado: c.ultimaFatura, sinal: "+", categoria: "Cartão",
        subcategoria: "", natureza: "", cartao: c.nome, parcela: "", totalParcelas: "", vencimentoFatura: br(ant), origem: "onboarding",
        observacao: paga ? "fatura informada no início do app, já paga" : "fatura fechada informada no início do app, ainda a pagar", tags: "" }); });
    D.conciliacoes[0].ateId = maxId();   /* o saldo informado já considera tudo acima; o que for lançado depois entra na conta */
  } else {
    /* edição: renomear cartão leva os lançamentos junto; saldo diferente vira uma conferência de saldo de hoje */
    const nomeNovo = new Map(); OB.cartoes.forEach((c, i) => { if (c.orig && cartoes[i] && norm(c.orig) !== norm(cartoes[i].nome)) nomeNovo.set(norm(c.orig), cartoes[i].nome); });
    D.lancamentos.concat(D.fixos || [], D.pagamentosFatura || []).forEach(x => { const n = x.cartao && nomeNovo.get(norm(x.cartao)); if (n) x.cartao = n; });
    /* renomear conta fixa: os pagamentos dela guardam o id e continuam ligados (o nome antigo fica no histórico) */
    renomeiaFixos(new Map(rendas.concat(contas).filter(f => f.id).map(f => [f.id, f.descricao])));
    const novosFixos = rendas.concat(contas), antigosDesc = new Set(novosFixos.map(f => f.descricao));
    D.fixos = novosFixos.concat((D.fixos || []).filter(f => !antigosDesc.has(f.descricao) && !["entrada", "saida"].includes(norm(f.categoria))));
    D.cartoes = cartoes; D.config = cfg;
    if (OB.saldoAntes == null || Math.abs(saldo - OB.saldoAntes) > 0.004) {
      /* o saldo digitado é o da conta principal; as outras entram no total pelo que têm hoje */
      const sc = T.saldosContasDe(D), junto = (D.contas || []).filter(c => !c.separada), x = { data: br(h), tipo: "Conta", referencia: "Ajuste de saldo no app", valorReal: r2(saldo + junto.reduce((a, c) => a + sc.contas[c.id], 0)), valorCalculado: OB.saldoAntes, diferenca: "", ateId: novoId() - 1 };
      if (junto.length) x.contas = Object.fromEntries(junto.map(c => [c.id, sc.contas[c.id]])); D.conciliacoes.push(x); }
  }
  if (!OB.editando) { aplica(); EW.mostra("resumo"); obGuia(); return; }
  fechaOnboarding(); aplica();
  const e = EDITAVEIS.find(x => x[0] === OB.unico); toast(e ? "Alteração salva." : "Dados atualizados.");
  preencheOB(); renderEditar();   // a lista de Editar já mostra o valor novo
}
/* C-03: logo depois do onboarding, os números são um rascunho (o que a pessoa contou + estimativas).
   Esta tela diz isso e leva às ferramentas que calibram. */
function obGuia() {
  OB.guia = true; const o = obEl(), temC = D.cartoes.length > 0;
  const it = (v, ic, t, sub) => `<button type="button" class="ob-ed v2-li" data-ob="guia" data-v="${v}"><span class="v2-chip neu" aria-hidden="true">${ic}</span><span class="v2-li-t"><b>${t}</b><small>${sub}</small></span><span class="chev" aria-hidden="true">›</span></button>`;
  o.innerHTML = `<div class="ob-top"></div>
    <div class="ob-corpo ent"><h1>Sua estimativa inicial.</h1>
    <p class="ob-sub">Os números que você vai ver agora partem só do que você contou aqui e de estimativas. É um rascunho: quanto mais você calibrar, mais eles viram o seu retrato real.</p>
    <div class="v2-lista ob-guia">
      ${it("editar", ICM.editar, "Editar o básico", "renda, contas fixas, cartões e meta, quando quiser")}
      ${temC ? it("implantar", ICM.impl, "Implantar a fatura atual", "separa fixos, parcelas e avulsos e confere a fatura em aberto") : ""}
      ${it("lancar", ICM.lancar, "Lançar o que é variável", "mercado, Uber, compras: o app troca o chute pela sua média real")}
      ${it("estim", ICM.estim, "Ver só o lançado", "desligue as estimativas para conferir só o que é certo")}
    </div>
    <p class="ew-nota">Os dias do mês antes de hoje aparecem como <b>reconstruídos</b>: são estimados a partir do saldo que você informou.</p></div>
    <div class="ob-pe"><button type="button" class="ew-salvar" data-ob="guia" data-v="resumo">Ver o Resumo</button></div>`;
  o.scrollTop = 0;
}
function guiaVai(v) {
  OB.guia = false; fechaOnboarding();
  if (v === "editar") abreEditar(); else if (v === "implantar") abreImplantar(0); else if (v === "lancar") abreFolha(null); else if (v === "estim") EW.mostra("estim");
  else setTimeout(entendaPrimeira, 360);   // "Ver o Resumo": a conta do herói aparece logo depois, uma vez
}

/* ---------- implantação de fatura guiada ----------
   A última fatura fechada de um cartão é detalhada em fixos de cartão, parcelas e avulsos (avulsos = total − fixos − parcelas).
   Depois (C-04), a fatura em aberto: o que entrou de novo (parcelada ou fixo ainda não lançados) e o total dela hoje;
   os avulsos já feitos no ciclo saem por diferença: fatura em aberto − (fixos + parcelas + o que já foi lançado no app neste ciclo).
   Ao concluir: substitui o lançamento único da fatura feito no onboarding; refazer apaga e refaz; a fatura passa a contar na média de avulsos. */
const IMP = { ci: 0, passo: 0, total: "", fixos: [], parcelas: [], avulsos: [], novoTem: null, novos: [], aberta: "", naoSei: false, erro: "" };
const IMP_PASSOS = ["total", "fixos", "parcelas", "avulsos", "novos", "aberta"];
/* fatura em aberto: a que recebe uma compra feita hoje */
const vencAberta = c => vencParcela(hoje(), c, 0);
const MES3 = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const mesAno = d => MES3[d.getMonth()] + "/" + String(d.getFullYear()).slice(2);
/* fechamento da fatura que vence em `venc` (mesma regra do motor) */
function fechDe(c, venc) { const r = regra(c), mesmo = r.venc > (venc.getMonth() === 1 ? r.fechFev : r.fech);
  const m = mesmo ? venc.getMonth() : venc.getMonth() - 1, y = venc.getFullYear(), fm = new Date(y, m, 1);
  return noMes(fm.getFullYear(), fm.getMonth(), fm.getMonth() === 1 ? r.fechFev : r.fech); }
const jaLancados = (c, venc) => D.lancamentos.filter(l => norm(l.categoria) === "cartao" && norm(l.cartao) === norm(c.nome) && l.vencimentoFatura === br(venc)
  && !["onboarding", "implantacao", norm(ORIG_FIXO_CARTAO)].includes(norm(l.origem)));
const somaV = (arr, f) => Math.round(arr.reduce((a, x) => a + (f(x) || 0), 0) * 100) / 100;
function impNumeros() {
  const c = D.cartoes[IMP.ci], venc = ultimoVenc(c), ja = jaLancados(c, venc);
  const tFix = somaV(IMP.fixos, f => num(f.valor)), tPar = somaV(IMP.parcelas, p => num(p.valor)), tJa = somaV(ja, l => +l.valorAssinado), tDet = somaV(IMP.avulsos, a => num(a.valor));
  const sobra = Math.round((num(IMP.total) - tFix - tPar - tJa) * 100) / 100;
  return { c, venc, ja, tFix, tPar, tJa, tDet, sobra, resto: Math.round((sobra - tDet) * 100) / 100 };
}
/* página do Mais: lista dos cartões com o status */
function renderImplantar() {
  const sec = $("tab-implantar"); if (!sec) return;
  if (!D.cartoes.length) { sec.innerHTML = topoApp("Implantação de fatura") + `<p class="v2-mv-vazio">Você não tem cartão cadastrado. Cadastre em Mais › Editar renda, contas, cartões e meta.</p>`; return; }
  if (!D.cartoes[IMP.ci]) IMP.ci = 0;
  sec.innerHTML = topoApp("Implantação de fatura") + `<p class="v2-sub2">Conte ao app, cartão por cartão, o que veio na última fatura: o que é <b>fixo de cartão</b>, o que é <b>parcela</b> e o que é <b>compra avulsa</b>.</p>
  <p class="v2-txt">Fixos e parcelas se repetem: entram direto no valor das próximas faturas. Os avulsos entram na estimativa. Separar certo deixa a previsão do cartão bem mais precisa.</p>
  <p class="v2-txt">No fim, o app pergunta quanto está a <b>fatura em aberto</b> hoje, para as compras que você ainda não lançou entrarem na conta.</p>
  <p class="v2-nota">Tenha em mãos a última fatura fechada do cartão (app do banco ou PDF).</p>
  <div class="v2-sec2">ESCOLHA O CARTÃO</div>
  <div class="v2-lista ew-imp-lista" role="radiogroup">${D.cartoes.map((c, i) => `<button type="button" role="radio" class="ob-ed v2-li ${i === IMP.ci ? "on" : ""}" aria-checked="${i === IMP.ci}" data-ewi="${i}">
    <span class="ew-cdot pal-${corDe(i)}"></span><span class="v2-li-t"><b>${esc(c.nome)}</b><small>${c.implantadoEm ? "implantado em " + esc(c.implantadoEm) + " ✓" : "última fatura " + (ultimoVenc(c) < hoje() ? "venceu" : "vence") + " em " + br(ultimoVenc(c)).slice(0, 5)}</small></span>
    <span class="ew-radio" aria-hidden="true"></span></button>`).join("")}</div>
  ${D.cartoes[IMP.ci].implantadoEm ? `<p class="ew-nota">Implantar de novo apaga a implantação anterior deste cartão e refaz.</p>` : ""}
  <button type="button" class="ew-salvar" data-ewcomecar>Começar</button>`;
}
function abreImplantar(i) { if (i != null) IMP.ci = i; else { const n = D.cartoes.findIndex(c => !c.implantadoEm); IMP.ci = n >= 0 ? n : 0; } renderImplantar(); EW.mostra("implantar"); }
function impEl() { let o = $("ew-imp"); if (!o) { o = document.createElement("div"); o.id = "ew-imp"; o.setAttribute("role", "dialog"); o.setAttribute("aria-label", "Implantação de fatura");
  document.body.appendChild(o); o.addEventListener("click", impClique); o.addEventListener("input", impDigita); } return o; }
function impComeca() {
  const c = D.cartoes[IMP.ci], cartao = norm(c.nome), va = br(vencAberta(c));
  const fixos = (D.fixos || []).filter(f => norm(f.categoria) === "cartao" && norm(f.cartao) === cartao && norm(f.ativo) !== "nao" && !+f.mesAnual && !assinAcabou(f));
  /* refazendo: parte do que foi informado da outra vez (o que era da fatura em aberto volta para a etapa dela) */
  const ant = D.lancamentos.filter(l => norm(l.origem) === "implantacao" && norm(l.cartao) === cartao), antU = ant.filter(l => !l.implantAberta), antA = ant.filter(l => l.implantAberta);
  const grupos = ls => { const g = new Map(); ls.filter(l => +l.totalParcelas > 1).forEach(l => { const k = l.descricao + "|" + l.totalParcelas, x = g.get(k); if (!x || +l.parcela < +x.parcela) g.set(k, l); }); return [...g.values()]; };
  const fixoIt = f => { const fm = T.parseData(f.fim); return { desc: f.descricao, valor: fmtIn(f.valor), varia: norm(f.valorVariavel) === "sim", fim: fm ? iso(fm).slice(0, 7) : "" }; };
  const novos = fixos.filter(f => f.implantAberta).map(f => Object.assign({ tipo: "fixo" }, fixoIt(f)))
    .concat(grupos(antA).map(l => { const naAberta = antA.find(x => x.descricao === l.descricao && +x.totalParcelas === +l.totalParcelas && x.vencimentoFatura === va);
      return { tipo: "parcela", desc: l.descricao, valor: fmtIn(l.valor), y: String(l.totalParcelas), k: String((naAberta ? +naAberta.parcela : +l.parcela) - 1) }; }));
  Object.assign(IMP, { passo: 0, erro: "", total: fmtIn(c.ultimaFatura || 0), naoSei: false,
    fixos: fixos.filter(f => !f.implantAberta).map(fixoIt),
    parcelas: grupos(antU).map(l => ({ desc: l.descricao, valor: fmtIn(l.valor), x: String(l.parcela), y: String(l.totalParcelas) })),
    avulsos: antU.filter(l => !(+l.totalParcelas > 1) && !fixos.some(f => norm(f.descricao) === norm(l.descricao)) && !/^(Outras compras avulsas|Compras avulsas)/.test(l.descricao)).map(l => ({ desc: l.descricao, valor: fmtIn(l.valor) })),
    novoTem: novos.length ? true : null, novos, aberta: c.faturaAbertaVenc === va && c.faturaAberta > 0 ? fmtIn(c.faturaAberta) : "" });
  if (!(num(IMP.total) > 0)) IMP.total = "";
  document.documentElement.style.overflow = "hidden"; impDesenha(1);
}
const impCampo = (rot, attrs, val, extra) => `<label class="ew-campo"><span>${rot}</span><input ${attrs} value="${esc(val)}">${extra || ""}</label>`;
function parcPrev(p) { const x = +p.x, y = +p.y, v = num(p.valor); if (!(x >= 1 && y >= 2 && x <= y && v > 0)) return "";
  const venc = ultimoVenc(D.cartoes[IMP.ci]), n = y - x, fim = noMes(venc.getFullYear(), venc.getMonth() + n, venc.getDate());
  return n ? `faltam ${n} ${n === 1 ? "parcela" : "parcelas"} de ${fmt(v)}, até ${mesAno(fim)}` : "era a última parcela: nada a pagar nas próximas faturas"; }
/* compra parcelada nova: a parcela seguinte às que já vieram cai na fatura em aberto */
function novoPrev(n) { const y = +n.y, k = +(n.k || 0), v = num(n.valor); if (!(y >= 2 && k >= 0 && k < y && v > 0)) return "";
  const va = vencAberta(D.cartoes[IMP.ci]), fim = noMes(va.getFullYear(), va.getMonth() + (y - k - 1), va.getDate());
  return `nesta fatura: parcela ${k + 1}/${y} de ${fmt(v)}` + (y - k - 1 ? `; depois mais ${y - k - 1}, até ${mesAno(fim)}` : "; é a última"); }
/* aplica a implantação em Dx: nos dados do app ao concluir, ou numa cópia para fazer a conta da fatura em aberto */
function impAplica(Dx, derivado) {
  const c = Dx.cartoes[IMP.ci], nome = norm(c.nome), venc = ultimoVenc(c), vb = br(venc), va = vencAberta(c), dt = br(fechDe(c, venc)), h = hoje(), r = regra(c);
  /* refazer: sai a implantação anterior deste cartão; sai o lançamento único da fatura feito no onboarding */
  Dx.lancamentos = Dx.lancamentos.filter(l => !(norm(l.categoria) === "cartao" && norm(l.cartao) === nome && (norm(l.origem) === "implantacao" || (["onboarding", norm(ORIG_FIXO_CARTAO)].includes(norm(l.origem)) && l.vencimentoFatura === vb))));
  const fimDe = mes => { if (!mes || !/^\d{4}-\d{2}$/.test(mes)) return ""; const [fy, fm] = mes.split("-").map(Number); return br(noMes(fy, fm - 1, r.venc)); };
  const ini = d => br(new Date(d.getFullYear(), d.getMonth(), 1)), novos = IMP.novoTem ? IMP.novos : [];
  const fixo = (f, inicio, aberta) => Object.assign({ descricao: String(f.desc).trim(), valor: num(f.valor), valorVariavel: f.varia ? "Sim" : "Não", tolerancia: f.varia ? 10 : 0, categoria: "Cartão", subcategoria: "",
    natureza: "Fixa", diaCobranca: "", cartao: c.nome, inicio, fim: fimDe(f.fim), ativo: "Sim", implantacao: "Sim" }, aberta ? { implantAberta: "Sim" } : {});
  Dx.fixos = (Dx.fixos || []).filter(f => !(norm(f.categoria) === "cartao" && norm(f.cartao) === nome) || +f.mesAnual || assinAcabou(f))
    .concat(IMP.fixos.map(f => fixo(f, ini(venc))), novos.filter(n => n.tipo === "fixo").map(f => fixo(f, ini(va), true)));
  const base = { data: dt, sinal: "+", categoria: "Cartão", subcategoria: "", natureza: "", cartao: c.nome, origem: "implantacao", observacao: "implantação da fatura de " + vb, tags: "" };
  const add = o => { const id = novoId(Dx); Dx.lancamentos.push(Object.assign({}, base, { id, parcela: "", totalParcelas: "", vencimentoFatura: vb }, o, { valorAssinado: o.valor })); };
  IMP.fixos.forEach(f => add({ descricao: String(f.desc).trim(), valor: num(f.valor) }));
  IMP.parcelas.forEach(p => { const x = +p.x, y = +p.y, v = num(p.valor);
    for (let i = x; i <= y; i++) add({ descricao: String(p.desc).trim(), valor: v, parcela: i, totalParcelas: y, vencimentoFatura: br(noMes(venc.getFullYear(), venc.getMonth() + (i - x), r.venc)) }); });
  IMP.avulsos.forEach(a => add({ descricao: String(a.desc).trim(), valor: num(a.valor) }));
  const N = impNumeros(), resto = Math.round((N.sobra - N.tDet) * 100) / 100;
  if (resto > 0.004) add({ descricao: IMP.avulsos.length ? "Outras compras avulsas" : "Compras avulsas", valor: resto });
  /* fatura em aberto: parceladas novas (a parcela seguinte às que já vieram cai nela) e os avulsos derivados do total informado */
  const aberto = { data: br(h), implantAberta: "Sim", observacao: "implantação: fatura em aberto de " + br(va) };
  novos.filter(n => n.tipo === "parcela").forEach(p => { const y = +p.y, k = +(p.k || 0), v = num(p.valor);
    for (let i = k + 1; i <= y; i++) add(Object.assign({ descricao: String(p.desc).trim(), valor: v, parcela: i, totalParcelas: y, vencimentoFatura: br(noMes(va.getFullYear(), va.getMonth() + (i - k - 1), r.venc)) }, aberto)); });
  if (derivado > 0.004) add(Object.assign({ descricao: "Compras avulsas até hoje", valor: derivado, vencimentoFatura: br(va) }, aberto));
  return c;
}
/* a conta da fatura em aberto é a do motor: o que ele já põe nela (fixos, parcelas, compras lançadas no app neste ciclo) depois desta implantação */
function abertaNumeros() {
  const Dx = JSON.parse(JSON.stringify(D)), c = impAplica(Dx, 0), va = vencAberta(c), n = norm(c.nome);
  const it = T.previsaoDe(Dx, T.mk(va)).itens.cartao.filter(x => x.tipo === "certo" && x.cartao === n), ja = it.filter(x => !x.fixo && !x.parcela);
  const tFix = somaV(it.filter(x => x.fixo), x => x.valor), tPar = somaV(it.filter(x => x.parcela), x => x.valor), tJa = somaV(ja, x => x.valor), ab = num(IMP.aberta);
  return { c, va, tFix, tPar, ja, tJa, ab, deriv: Math.round((ab - tFix - tPar - tJa) * 100) / 100 };
}
function abertaConta(A) {
  const kv = (k, v, b) => `<div class="kv"><span class="k">${b ? "<b>" + k + "</b>" : k}</span><span class="num">${b ? "<b>" + v + "</b>" : v}</span></div>`;
  const partes = kv("− Fixos de cartão", fmt(A.tFix)) + kv("− Parcelas", fmt(A.tPar)) + kv("− Já lançadas no app", fmt(A.tJa));
  if (!(A.ab > 0)) return `<p class="ew-nota">Já estão nesta fatura ${fmt(A.tFix + A.tPar + A.tJa)} (fixos, parcelas e o que você lançou). Digite o total para o app achar as compras que ainda não foram lançadas.</p>`;
  if (A.deriv < -0.004) return `<div class="ob-item ew-imp-conta ew-conflito">${kv("Fatura em aberto", fmt(A.ab))}${partes}${kv("= Diferença", "−" + fmt(-A.deriv), true)}</div>
    <p class="ew-nota ew-conflito-t" role="alert"><b>A conta não fecha.</b> Só o que já está nesta fatura passa em ${fmt(-A.deriv)} do total informado. Confira o valor no app do banco, ou revise os fixos e as parcelas.</p>
    <button type="button" class="ob-add" data-im="revisa">Revisar fixos e parcelas</button>`;
  return `<div class="ob-item ew-imp-conta">${kv("Fatura em aberto", fmt(A.ab))}${partes}${kv("= Compras avulsas até hoje", fmt(A.deriv), true)}</div>
    <p class="ew-nota">Entram na fatura como "Compras avulsas até hoje". O que você lançar daqui em diante soma por cima.</p>`;
}
const IMP_TELA = {
  total: () => { const N = impNumeros(), pago = N.venc < hoje();
    return `<h1>Última fatura do ${esc(N.c.nome)}</h1><p class="ob-sub">A fatura que fechou em ${br(fechDe(N.c, N.venc))} e ${pago ? "venceu" : "vence"} em ${br(N.venc)}. Confirme o valor total exato, olhando a fatura.</p>
    <div class="ew-valor"><span>R$</span><input data-g="total" ${CENT} aria-label="Total da fatura" value="${esc(IMP.total)}"></div>
    ${N.ja.length ? `<div class="ob-item"><b>Já lançadas no app nesta fatura</b><p class="ew-nota" style="margin-top:4px">Não repita estas compras nas próximas etapas. Elas já contam no total.</p>
      ${N.ja.map(l => `<div class="kv"><span class="k">${esc(l.descricao)}${+l.totalParcelas > 1 ? " · " + l.parcela + "/" + l.totalParcelas : ""}</span><span class="num">${fmt(+l.valorAssinado)}</span></div>`).join("")}</div>` : ""}`; },
  fixos: () => `<h1>Fixos de cartão</h1><p class="ob-sub">Cobranças que vêm todo mês e não têm fim marcado: academia, streaming, seguro, assinatura. Elas entram direto nas próximas faturas e ficam fora da estimativa.</p>
    ${IMP.fixos.map((f, i) => `<div class="ob-item"><button type="button" class="x" data-im="tira" data-l="fixos" data-i="${i}" aria-label="Remover">×</button>
      ${impCampo("Descrição", `data-g="fixos.${i}.desc" autocomplete="off" placeholder="Netflix"`, f.desc)}
      ${impCampo("Valor (R$)", `data-g="fixos.${i}.valor" ${CENT}`, f.valor)}
      <label class="sw-l"><span>O valor muda um pouco todo mês</span><input type="checkbox" data-g="fixos.${i}.varia" ${f.varia ? "checked" : ""} style="width:22px;height:22px"></label>
      ${impCampo("Termina em (opcional: mês da última cobrança)", `data-g="fixos.${i}.fim" type="month" min="${iso(hoje()).slice(0, 7)}"`, f.fim || "")}</div>`).join("")}
    <button type="button" class="ob-add" data-im="add" data-l="fixos">+ Novo fixo</button>`,
  parcelas: () => `<h1>Compras parceladas</h1><p class="ob-sub">Na fatura elas aparecem com o número da parcela: 3/4, 2/12… Informe a parcela que veio <b>nesta</b> fatura. As seguintes entram sozinhas nas próximas faturas, fora da estimativa.</p>
    ${IMP.parcelas.map((p, i) => `<div class="ob-item"><button type="button" class="x" data-im="tira" data-l="parcelas" data-i="${i}" aria-label="Remover">×</button>
      ${impCampo("Descrição", `data-g="parcelas.${i}.desc" autocomplete="off" placeholder="Geladeira"`, p.desc)}
      ${impCampo("Valor da parcela (R$)", `data-g="parcelas.${i}.valor" ${CENT}`, p.valor)}
      <div class="ew-linha">${impCampo("Parcela", `data-g="parcelas.${i}.x" inputmode="numeric" placeholder="4"`, p.x)}${impCampo("de", `data-g="parcelas.${i}.y" inputmode="numeric" placeholder="12"`, p.y)}</div>
      <p class="ew-nota" data-prev="${i}">${parcPrev(p)}</p></div>`).join("")}
    <button type="button" class="ob-add" data-im="add" data-l="parcelas">+ Nova parcela</button>
    <p class="ew-nota">Parcelou algo depois que a fatura fechou? Essa compra vai pelo botão Lançar, não aqui.</p>`,
  avulsos: () => { const N = impNumeros();
    if (N.sobra < -0.004) return `<h1>A conta não fechou</h1><p class="ob-sub">Fixos (${fmt(N.tFix)}) + parcelas (${fmt(N.tPar)})${N.tJa ? " + já lançadas (" + fmt(N.tJa) + ")" : ""} passam do total da fatura (${fmt(num(IMP.total))}) em <b>${fmt(-N.sobra)}</b>. Volte e revise os valores.</p>`;
    return `<h1>Compras avulsas</h1><p class="ob-sub">O que não é fixo nem parcela: o jantar, o mercado, o Uber. É com elas que o app aprende quanto você costuma gastar no cartão.</p>
    <div class="ob-item ew-imp-conta">
      <div class="kv"><span class="k">Total da fatura</span><span class="num">${fmt(num(IMP.total))}</span></div>
      <div class="kv"><span class="k">− Fixos de cartão</span><span class="num">${fmt(N.tFix)}</span></div>
      <div class="kv"><span class="k">− Parcelas</span><span class="num">${fmt(N.tPar)}</span></div>
      ${N.tJa ? `<div class="kv"><span class="k">− Já lançadas no app</span><span class="num">${fmt(N.tJa)}</span></div>` : ""}
      <div class="kv"><span class="k"><b>= Compras avulsas</b></span><span class="num"><b>${fmt(N.sobra)}</b></span></div></div>
    <p class="ob-sub" style="margin-top:12px">Sobraram <b>${fmt(N.sobra)}</b> em compras avulsas. Confere? Detalhar compra por compra é opcional.</p>
    ${IMP.avulsos.map((a, i) => `<div class="ob-item"><button type="button" class="x" data-im="tira" data-l="avulsos" data-i="${i}" aria-label="Remover">×</button>
      <div class="ew-linha">${impCampo("Descrição", `data-g="avulsos.${i}.desc" autocomplete="off" placeholder="Jantar"`, a.desc)}${impCampo("Valor (R$)", `data-g="avulsos.${i}.valor" ${CENT}`, a.valor)}</div></div>`).join("")}
    <button type="button" class="ob-add" data-im="add" data-l="avulsos">+ Detalhar uma compra (opcional)</button>
    ${IMP.avulsos.length ? `<p class="ew-nota" id="ew-imp-resto">${N.resto >= -0.004 ? "O resto (" + fmt(Math.max(0, N.resto)) + ") entra como \"Outras compras avulsas\"." : "As compras detalhadas passam do total de avulsos em " + fmt(-N.resto) + "."}</p>` : ""}`; },
  novos: () => `<h1>Algo novo no cartão?</h1><p class="ob-sub">Você fez alguma compra parcelada ou assumiu um gasto fixo no ${esc(D.cartoes[IMP.ci].nome)} recentemente que ainda não foi lançado?</p>
    <div class="ob-opc"><button type="button" data-im="novoTem" data-v="1" aria-pressed="${IMP.novoTem === true}">Sim</button><button type="button" data-im="novoTem" data-v="0" aria-pressed="${IMP.novoTem === false}">Não</button></div>
    ${IMP.novoTem ? IMP.novos.map((n, i) => `<div class="ob-item"><button type="button" class="x" data-im="tira" data-l="novos" data-i="${i}" aria-label="Remover">×</button>
      <b class="ob-it-t">${n.tipo === "parcela" ? "Compra parcelada" : "Gasto fixo do cartão"}</b>
      ${impCampo("Descrição", `data-g="novos.${i}.desc" autocomplete="off" placeholder="${n.tipo === "parcela" ? "Celular" : "Streaming"}"`, n.desc)}
      ${n.tipo === "parcela" ? `${impCampo("Valor da parcela (R$)", `data-g="novos.${i}.valor" ${CENT}`, n.valor)}
      <div class="ew-linha">${impCampo("Total de parcelas", `data-g="novos.${i}.y" inputmode="numeric" placeholder="10"`, n.y)}${impCampo("Quantas já vieram", `data-g="novos.${i}.k" inputmode="numeric" placeholder="0"`, n.k)}</div>
      <p class="ew-nota" data-nprev="${i}">${novoPrev(n)}</p>`
      : `${impCampo("Valor (R$)", `data-g="novos.${i}.valor" ${CENT}`, n.valor)}
      <label class="sw-l"><span>O valor muda um pouco todo mês</span><input type="checkbox" data-g="novos.${i}.varia" ${n.varia ? "checked" : ""} style="width:22px;height:22px"></label>
      ${impCampo("Termina em (opcional: mês da última cobrança)", `data-g="novos.${i}.fim" type="month" min="${iso(hoje()).slice(0, 7)}"`, n.fim || "")}`}</div>`).join("")
      + `<div class="ob-opc ew-novo-add"><button type="button" data-im="addNovo" data-t="parcela">+ Compra parcelada</button><button type="button" data-im="addNovo" data-t="fixo">+ Gasto fixo do cartão</button></div>
      <p class="ew-nota">"Quantas já vieram" são as parcelas cobradas em faturas que já fecharam. A seguinte cai na fatura em aberto.</p>` : ""}`,
  aberta: () => { const A = abertaNumeros();
    return `<h1>Fatura em aberto do ${esc(A.c.nome)}</h1><p class="ob-sub">A que vence em ${br(A.va)} e ainda está recebendo compras. Olhe no app do banco quanto ela está hoje.</p>
    <div class="ew-valor"><span>R$</span><input data-g="aberta" ${CENT} aria-label="Fatura em aberto" value="${esc(IMP.aberta)}"></div>
    <div id="ew-imp-ab">${abertaConta(A)}</div>
    <button type="button" class="ob-add" data-im="naosei">Não sei o total</button>
    <p class="ew-nota">Sem o total, a fatura em aberto continua estimada pela última fatura.</p>`; }
};
function impDesenha(dir) {
  const o = impEl(), p = IMP_PASSOS[IMP.passo], N = impNumeros();
  const vazio = (p === "fixos" && !IMP.fixos.length) || (p === "parcelas" && !IMP.parcelas.length);
  const rot = p === "avulsos" ? (N.sobra < -0.004 ? "Revisar" : "Confere, continuar") : p === "aberta" ? "Concluir" : vazio ? "Não tenho" : "Continuar", tot = IMP_PASSOS.length;
  o.innerHTML = `<div class="ob-top"><div class="ob-cab"><button type="button" class="ob-volta-l" data-im="volta">‹ Voltar</button><small class="mut">${esc(N.c.nome)} · ${IMP.passo + 1} de ${tot}</small></div>
      <div class="ob-bar" aria-hidden="true"><i style="width:${((IMP.passo + 1) / tot * 100).toFixed(1)}%"></i></div></div>
    <div class="ob-corpo ${dir > 0 ? "ent" : dir < 0 ? "vol" : ""}">${IMP_TELA[p]()}<div class="ob-erro" role="alert">${esc(IMP.erro)}</div></div>
    <div class="ob-pe"><button type="button" class="${vazio ? "ob-voltar ew-neutro" : "ew-salvar"}" data-im="prox">${rot}</button></div>`;
  if (dir) o.scrollTop = 0;
}
function impDigita(ev) {
  const k = ev.target.dataset.g; if (!k) return;
  const val = ev.target.type === "checkbox" ? ev.target.checked : ev.target.value;
  const ps = k.split("."); let o = IMP; for (let i = 0; i < ps.length - 1; i++) o = o[ps[i]]; o[ps[ps.length - 1]] = val;
  if (ps[0] === "parcelas") { const e = $("ew-imp").querySelector(`[data-prev="${ps[1]}"]`); if (e) e.textContent = parcPrev(IMP.parcelas[+ps[1]]); }
  if (ps[0] === "novos") { const e = $("ew-imp").querySelector(`[data-nprev="${ps[1]}"]`); if (e) e.textContent = novoPrev(IMP.novos[+ps[1]]); }
  if (ps[0] === "aberta") { const e = $("ew-imp-ab"); if (e) e.innerHTML = abertaConta(abertaNumeros()); }
  if (ps[0] === "avulsos") { const e = $("ew-imp-resto"), N = impNumeros(); if (e) e.textContent = N.resto >= -0.004 ? "O resto (" + fmt(Math.max(0, N.resto)) + ") entra como \"Outras compras avulsas\"." : "As compras detalhadas passam do total de avulsos em " + fmt(-N.resto) + "."; }
}
function impValida() {
  const p = IMP_PASSOS[IMP.passo];
  if (p === "total" && !(num(IMP.total) > 0)) return "Digite o valor total da fatura.";
  if (p === "fixos") for (const f of IMP.fixos) { if (!String(f.desc).trim()) return "Dê um nome para cada fixo."; if (!(num(f.valor) > 0)) return "Digite o valor de \"" + f.desc + "\"."; }
  if (p === "parcelas") for (const x of IMP.parcelas) { const a = +x.x, b = +x.y;
    if (!String(x.desc).trim()) return "Dê um nome para cada compra parcelada."; if (!(num(x.valor) > 0)) return "Digite o valor da parcela de \"" + x.desc + "\".";
    if (!(b >= 2)) return "\"" + x.desc + "\": em quantas vezes foi parcelado? (2 ou mais)"; if (!(a >= 1 && a <= b)) return "\"" + x.desc + "\": a parcela tem que ficar entre 1 e " + b + "."; }
  if (p === "avulsos") { const N = impNumeros(); if (N.sobra < -0.004) return "";
    for (const a of IMP.avulsos) { if (!String(a.desc).trim() || !(num(a.valor) > 0)) return "Preencha descrição e valor de cada compra detalhada, ou remova."; }
    if (N.resto < -0.004) return "As compras detalhadas passam do total de avulsos. Revise os valores."; }
  if (p === "novos") { if (IMP.novoTem == null) return "Responda sim ou não.";
    if (IMP.novoTem) { if (!IMP.novos.length) return "Escolha compra parcelada ou gasto fixo, ou responda \"Não\".";
      for (const n of IMP.novos) { if (!String(n.desc).trim()) return "Dê um nome para cada item."; if (!(num(n.valor) > 0)) return "Digite o valor de \"" + n.desc + "\".";
        if (n.tipo === "parcela") { const y = +n.y, k = +(n.k || 0); if (!(y >= 2)) return "\"" + n.desc + "\": em quantas vezes foi parcelado? (2 ou mais)";
          if (!(Number.isInteger(k) && k >= 0 && k < y)) return "\"" + n.desc + "\": já vieram de 0 a " + (y - 1) + " parcelas."; } } } }
  if (p === "aberta") { if (!(num(IMP.aberta) > 0)) return "Digite o total da fatura em aberto, ou toque em \"Não sei o total\".";
    if (abertaNumeros().deriv < -0.004) return "O total informado é menor do que o que já está na fatura. Corrija o valor ou revise os fixos e as parcelas."; }
  return "";
}
function impClique(ev) {
  const b = ev.target.closest("[data-im]"); if (!b) return;
  const a = b.dataset.im;
  if (a === "volta") { IMP.erro = ""; if (IMP.passo === 0) impFecha(); else { IMP.passo--; impDesenha(-1); } }
  else if (a === "add") { const l = b.dataset.l;
    IMP[l].push(l === "fixos" ? { desc: "", valor: "", varia: false, fim: "" } : l === "parcelas" ? { desc: "", valor: "", x: "", y: "" } : { desc: "", valor: "" });
    IMP.erro = ""; impDesenha(0); const its = $("ew-imp").querySelectorAll(".ob-item"); const u = its[its.length - 1]; if (u) { u.scrollIntoView({ block: "center" }); const i = u.querySelector("input"); if (i) i.focus(); } }
  else if (a === "tira") { IMP[b.dataset.l].splice(+b.dataset.i, 1); impDesenha(0); }
  else if (a === "novoTem") { IMP.novoTem = b.dataset.v === "1"; IMP.erro = ""; impDesenha(0); }
  else if (a === "addNovo") { IMP.novos.push(b.dataset.t === "parcela" ? { tipo: "parcela", desc: "", valor: "", y: "", k: "0" } : { tipo: "fixo", desc: "", valor: "", varia: false, fim: "" });
    IMP.erro = ""; impDesenha(0); const its = $("ew-imp").querySelectorAll(".ob-item"); const u = its[its.length - 1]; if (u) { u.scrollIntoView({ block: "center" }); const i = u.querySelector("input"); if (i) i.focus(); } }
  else if (a === "naosei") { IMP.naoSei = true; impConclui(); }
  else if (a === "revisa") { IMP.erro = ""; IMP.passo = 1; impDesenha(-1); }
  else if (a === "prox") {
    if (IMP_PASSOS[IMP.passo] === "avulsos" && impNumeros().sobra < -0.004) { IMP.erro = ""; IMP.passo = 1; impDesenha(-1); return; }
    IMP.erro = impValida(); if (IMP.erro) { const e = $("ew-imp").querySelector(".ob-erro"); if (e) e.textContent = IMP.erro; return; }
    if (IMP.passo < IMP_PASSOS.length - 1) { IMP.passo++; impDesenha(1); } else impConclui();
  }
}
function impFecha() { const o = $("ew-imp"); if (o) { o.style.transition = "opacity .3s"; o.style.opacity = "0"; setTimeout(() => o.remove(), 320); } document.documentElement.style.overflow = ""; }
function impConclui() {
  /* "Não sei o total": a fatura em aberto fica como antes (estimada pela última fatura) */
  const A = IMP.naoSei ? null : abertaNumeros(), c = impAplica(D, A ? A.deriv : 0);
  Object.assign(c, { ultimaFatura: num(IMP.total), implantadoEm: br(hoje()), implantVenc: br(ultimoVenc(c)), faturaAberta: A ? A.ab : "", faturaAbertaVenc: A ? br(A.va) : "" });
  aplica(); impSucesso();
}
/* final: "certo" desenhado, confetes e "Implantação finalizada!"; 2 s depois volta para a lista de cartões */
function impSucesso() {
  const o = impEl(), sm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const conf = Array.from({ length: 16 }, (_, i) => { const ang = -125 + i / 15 * 250 + (i % 3) * 5, dist = 84 + (i % 4) * 20;   // leque para cima e para os lados: não cai sobre o texto
    return `<i style="--a:${ang}deg;--d:${dist}px;--r:${(i * 47) % 360}deg;--t:${(i % 5) * 40}ms"></i>`; }).join("");
  o.innerHTML = `<div class="ew-ok"><div class="ew-ok-c"><div class="ew-conf" aria-hidden="true">${conf}</div>
    <svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="52" pathLength="1"/><path d="M38 62l15 15 30-33" pathLength="1"/></svg></div>
    <p class="ew-ok-t" role="status">Implantação finalizada!</p></div>`;
  setTimeout(() => { impFecha(); const n = D.cartoes.findIndex(c => !c.implantadoEm); IMP.ci = n >= 0 ? n : IMP.ci; renderImplantar(); EW.mostra("implantar"); }, sm ? 2000 : 1100 + 2000);
}
document.addEventListener("click", ev => {
  const r = ev.target.closest("[data-ewi]"); if (r) { IMP.ci = +r.dataset.ewi; renderImplantar(); return; }
  if (ev.target.closest("[data-ewcomecar]")) impComeca();
});

/* ---------- integração com o painel: roda depois de cada desenho ---------- */
function temaEstado() { const t = $("ew-tema"); if (t) t.setAttribute("aria-checked", document.documentElement.getAttribute("data-theme") !== "light"); }
function botaoMais() {
  const ant = document.querySelector('nav.tabs .gm-i[data-tab="simulacao"]'); if (!ant) return;
  const b = ant.cloneNode(false); b.removeAttribute("data-tab"); b.removeAttribute("role"); b.removeAttribute("aria-selected");
  b.id = "ew-add"; b.classList.add("ew-plus"); b.setAttribute("aria-label", "Novo lançamento");
  b.style.cssText = "--c:#b8e62e;--g1:rgba(184,230,46,.16);--g2:rgba(184,230,46,.06)";
  const mais = '<span class="ew-plus-c"><svg viewBox="0 0 24 24" fill="none" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg></span>';
  b.innerHTML = `<span class="gm-bg"></span><span class="gm-f gm-front">${mais}Lançar</span><span class="gm-f gm-back" aria-hidden="true">${mais}Lançar</span>`;
  ant.replaceWith(b); b.addEventListener("click", () => abreFolha(null));
  /* "Mais" sai do menu de baixo (5 itens, Lançar no centro) e vira o botão de menu no topo, à direita */
  const m = document.querySelector('nav.tabs .gm-i[data-tab="mais"]'); if (m) m.remove();
  const sb = $("tab-sobre"); if (sb && !$("tab-editar")) sb.insertAdjacentHTML("afterend", '<section class="tab" id="tab-editar"></section><section class="tab" id="tab-implantar"></section><section class="tab" id="tab-categorias"></section><section class="tab" id="tab-gastoscat"></section>');
  const hd = document.querySelector("header.top .hd");
  if (hd && !$("ew-menu")) {
    hd.insertAdjacentHTML("beforeend", `<button type="button" id="ew-menu" aria-label="Configurações" aria-pressed="false"><svg viewBox="0 0 24 24" fill="none" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/></svg></button>`);
    $("ew-menu").addEventListener("click", () => EW.mostra("mais"));
    $("ew-menu").insertAdjacentHTML("beforebegin", `<button type="button" id="ew-olho" aria-label="Ocultar valores"></button>`);
    $("ew-olho").addEventListener("click", () => { P.oculto = !P.oculto; salvaP(); mostraOlho(); const y = scrollY; EW.render(D); scrollTo(0, y); }); mostraOlho();
    const SUB = ["tab-mais", "tab-performance", "tab-economias", "tab-mov", "tab-sobre", "tab-editar", "tab-estim", "tab-implantar", "tab-categorias", "tab-gastoscat"];
    /* também é a hora de mostrar a conta do herói na primeira vez (quando o Resumo aparece) */
    const marca = () => { const s = document.querySelector("section.tab.on"), de = EW.UI.movDe; const on = !!s && SUB.includes(s.id) && !(s.id === "tab-mov" && de && !["mais", "gastoscat"].includes(de)); $("ew-menu").setAttribute("aria-pressed", on);
      if (s && s.id === "tab-resumo") { clearTimeout(marca.t); marca.t = setTimeout(entendaPrimeira, 120); } };
    new MutationObserver(marca).observe(document.querySelector("main"), { subtree: true, attributes: true, attributeFilter: ["class"] }); marca();
  }
}

/* ---------- UI v2: Mais (destino da engrenagem) e Sobre ---------- */
const icS = p => `<svg viewBox="0 0 24 24" aria-hidden="true">${p}</svg>`;
/* ---------- lembretes e digital/rosto (só no app instalado: quem avisa e quem tranca é o celular) ----------
   O app entrega a lista pronta dos próximos avisos a cada mudança e o celular troca a antiga por ela. Os textos não têm valores,
   porque aparecem na tela bloqueada. */
const LEMB = [["conta", "Contas a vencer", "contas fixas e faturas, na véspera às 9h"], ["fecha", "Fatura fechando", "no dia do fechamento, às 9h"], ["colocar", "Colocar em dia", "às 20h, nos dias sem lançamento"]];
const juntaNomes = ns => ns.length < 2 ? ns.join("") : ns.length > 3 ? ns.slice(0, 2).join(", ") + " e mais " + (ns.length - 2) : ns.slice(0, -1).join(", ") + " e " + ns[ns.length - 1];
function agenda(agora) {
  const L = P.lemb || {}, h = hoje(), out = [], em = (d, hora) => iso(d) + "T" + hora, dia1 = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
  if (!D.config || !D.config.inicioApp) return out;
  agora = agora || em(h, new Date().toTimeString().slice(0, 5));
  const V = L.conta || L.fecha ? T.vencimentosDe(D, 40) : [], dias = new Map();
  V.forEach(v => { const g = dias.get(+v.d) || { d: v.d, vence: [], fecha: [] }; dias.set(+v.d, g); if (v.tipo === "fecha") g.fecha.push(v.nome); else g.vence.push(v.tipo === "fatura" ? "fatura " + v.nome : v.nome); });
  dias.forEach(g => {
    if (L.conta && g.vence.length) { const vespera = em(dia1(g.d, -1), "09:00"), cedo = vespera > agora;   // véspera já passou: avisa no próprio dia
      out.push({ quando: cedo ? vespera : em(g.d, "09:00"), titulo: (g.vence.length > 1 ? "Vencem " : "Vence ") + (cedo ? "amanhã" : "hoje"), texto: juntaNomes(g.vence) }); }
    if (L.fecha && g.fecha.length) out.push({ quando: em(g.d, "09:00"), titulo: "Fatura fecha hoje", texto: juntaNomes(g.fecha) + ". Confira se as compras já estão lançadas." });
  });
  /* uma semana de avisos: quem parou de abrir o app não é cobrado para sempre */
  if (L.colocar) for (let i = 0; i < 7; i++) { const d = dia1(h, i); if (i || !D.lancamentos.some(l => l.data === br(h) && !ORIG_NAO.includes(norm(l.origem)))) out.push({ quando: em(d, "20:00"), titulo: "Colocar em dia", texto: "Gastou algo hoje? Lance agora, leva um minuto." }); }
  return out.filter(x => x.quando > agora).sort((a, b) => a.quando.localeCompare(b.quando)).slice(0, 50);   // o iPhone guarda no máximo 64
}
let ultAgenda = null;
function mandaAgenda() { if (!NAT || !NAT.lembretes) return; const t = JSON.stringify(agenda()); if (t !== ultAgenda) { ultAgenda = t; NAT.lembretes(t); } }
let lembPedido = null;
function trocaLemb(k) {
  P.lemb = P.lemb || {};
  if (P.lemb[k]) { P.lemb[k] = false; salvaP(); mandaAgenda(); maisApp(); } else { lembPedido = k; NAT.pedeLembretes(); }   // a resposta do celular chega em EW_APP.lembretesOk
}
const celularHtml = () => { if (!NAT || !NAT.pedeLembretes) return ""; const L = P.lemb || {};
  const sw = (attr, ic, nome, meta, on) => `<div class="mi v2-li ew-tema-l"><span class="v2-chip neu" aria-hidden="true">${ic}</span><span class="v2-li-t"><b>${nome}</b><small>${meta}</small></span><button type="button" class="sw" ${attr} role="switch" aria-checked="${!!on}" aria-label="${nome}"><span></span></button></div>`;
  return `<div class="v2-sec2">NESTE CELULAR</div><div class="v2-lista" id="ew-cel">${LEMB.map(([k, n, m]) => sw(`data-ewlemb="${k}"`, ICM.sino, "Lembrete: " + n.toLowerCase(), m, L[k])).join("")}
    ${sw('data-ewtrava="1"', ICM.trava, "Abrir com digital ou rosto", "ou a senha do celular, após 1 minuto fora do app", P.trava)}</div>`; };
document.addEventListener("click", ev => {
  const l = ev.target.closest("[data-ewlemb]"); if (l) { trocaLemb(l.dataset.ewlemb); return; }
  if (ev.target.closest("[data-ewtrava]")) NAT.trava(!P.trava);   // o celular confere a pessoa e responde em EW_APP.travaMudou
});
const ICM = {
  contas: icS('<path d="M4 8.5A2.5 2.5 0 0 1 6.5 6H18v3M4 8.5V17a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9H5"/><path d="M16 14h.5"/>'),
  impo: icS('<path d="M13 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9l-6-6Z"/><path d="M13 3v6h6M12 12v6M9.5 15.5L12 18l2.5-2.5"/>'),
  sino: icS('<path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15L6 16ZM10 20.5h4"/>'), trava: icS('<rect x="5" y="11" width="14" height="9.5" rx="2.5"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>'),
  tema: icS('<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z"/>'), estim: icS('<path d="M3 17l5-5 4 4 8-8"/><path d="M15 8h5v5"/>'),
  perf: icS('<path d="M4 19V5M4 19h16M8 15l3-4 3 2 5-6"/>'), eco: icS('<path d="M12 3v18M7 8h7a3 3 0 0 1 0 6H8a3 3 0 0 0 0 6h9"/>'),
  mov: icS('<path d="M5 7h14M5 12h14M5 17h9"/>'), editar: icS('<path d="M4 20h4l10-10-4-4L4 16v4ZM13 7l4 4"/>'),
  impl: icS('<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3 10h18M7 15h4"/>'), lancar: icS('<path d="M12 5v14M5 12h14"/>'), backup: icS('<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>'),
  rest: icS('<path d="M12 20V9M7 14l5-5 5 5M5 4h14"/>'), sobre: icS('<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>'),
  zerar: icS('<path d="M5 7h14M10 11v6M14 11v6M7 7l1 13h8l1-13M9 7V4h6v3"/>'),
  cal: icS('<rect x="4" y="5.5" width="16" height="14.5" rx="3"/><path d="M4 10h16M8.5 3v4M15.5 3v4M9 15l2 2 4-4"/>'),
  cat: icS('<path d="M4 4h7l9 9-7 7-9-9V4Z"/><circle cx="8.5" cy="8.5" r="1.5"/>'), gcat: icS('<path d="M4 6h10M4 12h16M4 18h7"/>')
};
/* ocultar valores: troca todo valor escrito por "R$ ••••" até a pessoa tocar no olho de novo (fica como ela deixou) */
function mostraOlho() {
  T.oculta(!!P.oculto); document.documentElement.classList.toggle("ew-oculto", !!P.oculto);
  const b = $("ew-olho"); if (!b) return; b.setAttribute("aria-pressed", !!P.oculto); b.setAttribute("aria-label", P.oculto ? "Mostrar valores" : "Ocultar valores");
  b.innerHTML = icS(`<path d="M2.5 12s3.4-5.6 9.5-5.6 9.5 5.6 9.5 5.6-3.4 5.6-9.5 5.6S2.5 12 2.5 12Z"/>${P.oculto ? '<path d="M4 20L20 4"/>' : '<circle cx="12" cy="12" r="2.8"/>'}`);
}
function maisApp() {
  const sec = $("tab-mais"); if (!sec) return;
  const R = EW.R, UI = EW.UI, pend = D.cartoes.filter(c => !c.implantadoEm).length;
  const li = (attr, ic, nome, meta, extra, fim) => `<button type="button" class="mi v2-li ${extra || ""}" ${attr}><span class="v2-chip neu" aria-hidden="true">${ic}</span><span class="v2-li-t"><b>${nome}</b>${meta ? `<small>${meta}</small>` : ""}</span>${fim == null ? '<span class="chev" aria-hidden="true">›</span>' : fim}</button>`;
  const ub = P.ultimoBackup ? "último: " + br(new Date(P.ultimoBackup)) : "nunca feito";
  sec.innerHTML = `<div class="v2-topo v2-mais-topo"><h1 class="v2-h1">Mais</h1></div>
  <div class="menu">
    <div class="v2-sec2">PREFERÊNCIAS</div>
    <div class="v2-lista">
      <div class="mi v2-li ew-tema-l"><span class="v2-chip neu" aria-hidden="true">${ICM.tema}</span><span class="v2-li-t"><b>Modo escuro</b><small>o tema fica salvo neste aparelho</small></span>
        <button type="button" class="sw" id="ew-tema" role="switch" aria-label="Modo escuro"><span></span></button></div>
      ${li('data-go="estim"', ICM.estim, "Estimativas", (UI.estim ? "ligadas" : "desligadas") + " · " + T.fmt(R.atual.mediaDiaria || 0) + "/dia no dia a dia")}
    </div>
    ${celularHtml()}
    <div class="v2-sec2">ANÁLISES</div>
    <div class="v2-lista">
      ${li('data-go="performance"', ICM.perf, "Indicadores", "performance mês a mês")}
      ${li('data-go="economias"', ICM.eco, "Economias e reserva", T.fmt(R.reservaAcumulada) + " na reserva")}
      ${li('data-go="mov"', ICM.mov, "Movimentações", "extrato com busca e filtros")}
      ${li('data-go="gastoscat"', ICM.gcat, "Gastos por categoria", "último mês, 3 meses ou ano")}
    </div>
    <div class="v2-sec2">SEUS DADOS</div>
    <div class="v2-lista">
      ${(F => li('data-ewm="colocar"', ICM.cal, "Colocar em dia", F.length >= 2 ? F.length + " dias sem lançar · " + periodo(F) : "tudo em dia"))(diasEmFalta())}
      ${li('data-go="categorias"', ICM.cat, "Categorias", cats().length + (cats().length === 1 ? " categoria" : " categorias"))}
      ${li('data-ewm="contas"', ICM.contas, "Contas", contas().length ? "principal, " + contas().map(c => esc(c.nome)).join(", ") : "carteira, outro banco, vale-refeição")}
      ${li('data-ewm="importar"', ICM.impo, "Importar extrato ou fatura", "arquivo OFX ou CSV do banco, lido aqui no aparelho")}
      ${li('data-ewm="editar"', ICM.editar, "Editar renda, contas, cartões e meta", "só o item escolhido é salvo")}
      ${li('data-ewm="implantar"', ICM.impl, "Implantação de fatura guiada", !D.cartoes.length ? "sem cartão cadastrado" : pend ? pend + (pend === 1 ? " cartão a detalhar" : " cartões a detalhar") : "todos os cartões detalhados")}
      ${li('data-ewm="backup"', ICM.backup, "Fazer backup", ub)}
      ${li('data-ewm="restaurar"', ICM.rest, "Restaurar backup", "de um arquivo salvo antes")}
      ${li('data-go="sobre"', ICM.sobre, "Sobre", "onde ficam os dados e como o app calcula")}
    </div>
    <div class="v2-lista v2-perigo">${li('data-ewm="zerar"', ICM.zerar, "Apagar todos os dados", "não dá para desfazer sem backup", "perigo")}</div>
  </div>`;
  $("ew-tema").addEventListener("click", () => { $("tema-sw").click(); temaEstado(); }); temaEstado();
}
function sobreApp() {
  const sb = $("tab-sobre"); if (!sb) return;
  const a = D.meta.atualizadoEm ? new Date(D.meta.atualizadoEm) : T.parseData(D.config.inicioApp || ""), folga = EW.R && EW.R.atual ? null : null;
  const kv = (n, v) => `<div class="v2-li v2-kv"><span class="v2-li-t"><b>${n}</b></span><span class="v2-li-v num">${v}</span></div>`;
  const ef = (D.fixos || []).filter(f => norm(f.categoria) === "entrada" && norm(f.natureza) === "fixa" && norm(f.ativo) !== "nao").reduce((s, f) => s + num(f.valor), 0);
  sb.innerHTML = topoApp("Sobre") + `
  <div class="v2-sec2">SEUS DADOS</div>
  <div class="v2-lista">${kv("Onde ficam os dados", "só neste aparelho")}${kv("Começou a usar em", esc(D.config.inicioApp || "—"))}${kv("Lançamentos", D.lancamentos.length)}
    ${kv("Última alteração", a && !isNaN(a) ? br(a) : "—")}${kv("Último backup", P.ultimoBackup ? br(new Date(P.ultimoBackup)) : "nunca")}</div>
  <div class="v2-sec2">COMO O APP CALCULA</div>
  <p class="v2-txt"><b>Saldo em conta:</b> parte do saldo que você informou, soma entradas e tira saídas, dia a dia, economias e faturas no dia do vencimento. O que você lança depois de informar o saldo entra na conta, mesmo no mesmo dia.</p>
  <p class="v2-txt"><b>Dias futuros:</b> contas fixas no dia da cobrança, cada fatura no vencimento do seu cartão e o dia a dia estimado espalhado pelos dias. A meta de economia não é descontada: só economias lançadas saem do saldo.</p>
  <p class="v2-txt"><b>Cores:</b> vermelho abaixo de zero, amarelo abaixo de 10% das entradas fixas${ef > 0 ? " (" + T.fmt(ef * 0.1) + ")" : ""}, sem cor acima.</p>
  <p class="v2-nota">Tudo fica neste aparelho: nada é enviado a lugar nenhum. Faça backup em Mais para não perder seus dados ao trocar de celular.</p>
  <p class="v2-assina">EYES WIDE<i>.</i><span>VEJA ALÉM DOS NÚMEROS.</span></p>`;
}
window.EW_APP = {
  /* preferências que o painel guarda sozinho (ex.: estimativas) também vão para a cópia do iPhone */
  prefMudou(k, v) { espelho(k, v); },
  backupFeito() { if ($("ew-dan")) { toast("Cópia salva."); return; } P.ultimoBackup = new Date().toISOString(); salvaP(); EW.render(D); toast("Backup salvo."); },
  agenda,
  lembretesOk(sim) {
    const k = lembPedido; lembPedido = null; if (!k) return;
    if (!sim) { toast("Libere as notificações do EYES WIDE nos ajustes do celular."); return; }
    P.lemb = P.lemb || {}; P.lemb[k] = true; salvaP(); mandaAgenda(); maisApp(); toast("Lembrete ligado.");
  },
  travaMudou(ligada, erro) { P.trava = !!ligada; salvaP(); maisApp(); toast(erro ? "Cadastre uma senha, digital ou rosto nos ajustes do celular primeiro." : ligada ? "O app vai pedir digital ou rosto ao abrir." : "O app abre sem pedir digital ou rosto."); },
  /* botão "voltar" do Android: fecha o que estiver aberto, volta um nível; false = sair do app */
  voltar() {
    if ($("ew-dan")) return false;
    if (catAberta()) { fechaCat(); return true; }
    if ($("ew-cd")) { fechaTela("ew-cd"); CD = null; return true; }
    if ($("ew-ct")) { fechaTela("ew-ct"); return true; }
    if ($("ew-ext")) { fechaTela("ew-ext"); EXT = null; return true; }
    if ($("ew-entenda")) { fechaEntenda(); return true; }
    if ($("ew-imp")) { if (!$("ew-imp").querySelector(".ew-ok")) { IMP.erro = ""; if (IMP.passo === 0) impFecha(); else { IMP.passo--; impDesenha(-1); } } return true; }
    const ob = $("ew-ob");
    if (ob) { if (OB.guia) { guiaVai("resumo"); return true; } if (OB.unico) { voltaEditar(); return true; } if (OB.passo > 0) { OB.erro = ""; OB.passo = passoVizinho(-1); obDesenha(-1); return true; } return false; }
    if ($("ew-folha") && document.body.classList.contains("ew-folha-on")) { fechaFolha(); return true; }
    if ($("v2-folha") && $("v2-folha").classList.contains("on")) { window.v2FechaDetalhe(); return true; }
    const t = EW.UI.tab;
    if (t === "simulacao") { voltaDaSimulacao(); return true; }
    if (t === "saldos" && EW.UI.saldoV2 === "det") { EW.UI.saldoV2 = "lista"; EW.render(D); EW.mostra("saldos"); return true; }
    if (t === "mov" && EW.UI.movDe && EW.UI.movDe !== "mais" && EW.UI.movDe !== "mov") { EW.mostra(EW.UI.movDe); return true; }
    if (["performance", "economias", "mov", "sobre", "editar", "estim", "implantar", "categorias", "gastoscat"].includes(t)) { EW.mostra("mais"); return true; }
    if (t && t !== "resumo") { EW.mostra("resumo"); return true; }
    return false;
  },
  depois() {
    document.documentElement.classList.add("ew-app");
    /* simulação: no app ela abre pelo "Simular antes" do lançamento; precisa de um caminho de volta */
    const sim = $("tab-simulacao"); if (sim && !$("ew-sim-volta")) sim.insertAdjacentHTML("afterbegin", `<div class="v2-sim-top"><button class="voltar v2-volta-t" id="ew-sim-volta" type="button">‹ ${voltaSim ? "Voltar ao lançamento" : "Voltar"}</button></div><h1 class="v2-h1 v2-sim-h1">Simular</h1>`);
    const res = $("tab-resumo"); if (res && !$("ew-contas")) res.insertAdjacentHTML("afterbegin", contasHtml());
    bannerCD(); bannerLimites(); maisApp(); renderCategorias(); renderGastosCat();
    const menu = document.querySelector("#tab-mais .menu");
    if (menu && !menu.querySelector("[data-ewm]")) {
      const r = $("mi-ref"); if (r) r.remove();
      const ic = p => `<svg viewBox="0 0 24 24">${p}</svg>`;
      const ub = P.ultimoBackup ? "último: " + br(new Date(P.ultimoBackup)) : "nunca feito";
      menu.insertAdjacentHTML("beforeend", `
        <button class="mi" data-ewm="editar">${ic('<path d="M4 20h4l10-10-4-4L4 16v4ZM13 7l4 4"/>')}Editar renda, contas, cartões e meta<span class="chev">›</span></button>
        <button class="mi" data-ewm="implantar">${ic('<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3 10h18M7 15h4"/>')}Implantação de fatura guiada<span class="chev">›</span></button>
        <button class="mi" data-ewm="backup">${ic('<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>')}Fazer backup<span class="chev mut" style="font-size:12px">${ub}</span></button>
        <button class="mi" data-ewm="restaurar">${ic('<path d="M12 20V9M7 14l5-5 5 5M5 4h14"/>')}Restaurar backup<span class="chev">›</span></button>
        <button class="mi" data-ewm="zerar" style="color:var(--crit)">${ic('<path d="M5 7h14M10 11v6M14 11v6M7 7l1 13h8l1-13M9 7V4h6v3"/>')}Apagar todos os dados<span class="chev">›</span></button>`);
    }
    sobreApp();
    /* UI v2 (D1, D9): slogan em português; datas e proveniência saem do cabeçalho e ficam só em Mais › Sobre */
    const hs = $("hd-sub"); if (hs) hs.textContent = "";
    /* tema claro/escuro: sai do cabeçalho e vira um item do Mais (a chave original continua fazendo o trabalho) */
    temaEstado();
    /* aba Cartão: enquanto houver cartão sem a última fatura detalhada, sugere a implantação guiada */
    const tc = $("tab-cartao"), pend = D.cartoes.filter(c => !c.implantadoEm);
    /* fica abaixo da pilha (e da lista "Próximas"), não em cima do título */
    const ancora = $("cs-prox") || (tc && tc.querySelector(".cs-h"));
    if (tc && pend.length && !$("ew-imp-aviso")) (ancora ? html => ancora.insertAdjacentHTML("afterend", html) : html => tc.insertAdjacentHTML("afterbegin", html))(`<div class="card" id="ew-imp-aviso"><b>Detalhe a última fatura</b><p class="dica" style="margin:4px 0 10px">${pend.map(c => esc(c.nome)).join(", ")}: separe fixos, parcelas e avulsos para a previsão do cartão ficar mais precisa.</p><button type="button" class="ew-salvar" style="margin:0" data-ewm="implantar">Implantar fatura</button></div>`);
    if ($("tab-implantar") && EW.UI.tab !== "implantar") renderImplantar();
    if (!$("ew-ob") && D.config && D.config.inicioApp) { preencheOB(); renderEditar(); }
    mandaAgenda();
    const rp = $("rodape"); if (rp) rp.textContent = "EYES WIDE · dados guardados só neste aparelho";
  }
};
document.addEventListener("click", ev => { if (ev.target.closest("#ew-sim-volta")) voltaDaSimulacao(); if (ev.target.closest("[data-ewlanca]")) abreFolha(null); });
document.addEventListener("click", ev => {
  const e = ev.target.closest("[data-ewe]"); if (e) { editaItem(e.dataset.ewe); return; }
  const b = ev.target.closest("[data-ewm]"); if (!b) return;
  const a = b.dataset.ewm;
  if (a === "editar") abreEditar(); else if (a === "implantar") abreImplantar(); else if (a === "backup") backup(); else if (a === "restaurar") restaurar(); else if (a === "zerar") zerar();
  else if (a === "colocar") abreColocar(); else if (a === "importar") importar(); else if (a === "contas") abreContas();
});
botaoMais();
if (sincroniza()) grava(true);
/* quem já usava o app antes da segunda cópia existir: ela nasce na primeira abertura, sem esperar um lançamento */
[K, KP].forEach(k => { const t = localStorage.getItem(k); if (t && !(k === K && D.meta.danificado)) espelho(k, t); });
EW.render(D);
if (D.meta.danificado) telaDanificado(); else if (!D.config || !D.config.inicioApp) abreOnboarding(false);
/* aberto como arquivo (duplo clique): o Chrome não garante guardar os dados entre aberturas; avisa sempre, sem bloquear */
/* abertura do app (só no app instalado): o olho aparece no mesmo lugar do ícone da abertura do Android,
   pisca, e a marca e o slogan entram; some sozinha (toque também fecha) */
function abertura() {
  const sm = matchMedia("(prefers-reduced-motion: reduce)").matches, a = document.createElement("div");
  a.id = "ew-splash"; a.setAttribute("aria-hidden", "true");
  a.innerHTML = `<div class="sp-centro"><span class="sp-sym"><svg viewBox="0 0 24 24" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 12s3.4-5.6 9.5-5.6 9.5 5.6 9.5 5.6-3.4 5.6-9.5 5.6S2.5 12 2.5 12Z" stroke="currentColor" stroke-width="1.8"/><circle class="sp-pupila" cx="12" cy="12" r="2.8"/></svg></span>
    <div class="sp-txt"><b>EYES WIDE<i>.</i></b><span>VEJA ALÉM DOS NÚMEROS.</span></div></div>`;
  document.body.appendChild(a);
  const sai = () => { if (!a.isConnected || a.classList.contains("fora")) return; a.classList.add("fora"); setTimeout(() => a.remove(), sm ? 0 : 450); };
  a.addEventListener("click", sai); setTimeout(sai, sm ? 900 : 2100);
}
if (NAT) abertura();
/* no app Android: a barra de status acompanha o tema */
if (NAT) { const av = () => { try { NAT.tema(document.documentElement.getAttribute("data-theme") !== "light"); } catch (e) {} };
  new MutationObserver(av).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] }); av(); }
if (location.protocol === "file:") { const a = document.createElement("div"); a.id = "ew-arq"; a.setAttribute("role", "alert");
  a.innerHTML = '<b>Aberto como arquivo.</b> Neste modo o navegador pode apagar seus dados ao fechar. Abra pelo link do app.';
  document.body.appendChild(a); }
window.EW_TESTE = { get D() { return D; }, abreFolha, contasPendentes, guia: obGuia, contaHeroi, abreEntenda, diasEmFalta, abreColocar, leExtrato, abreImportar };
})();
