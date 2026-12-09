/* EYES WIDE — HTML de teste (ferramentas/gerar_teste.py). NÃO vai para o app nem para as cascas.
   Armazenamento só em memória: nada é lido nem gravado no armazenamento real do navegador (seus dados ficam intocados);
   recarregar a página volta para os dados de demonstração. Dados fictícios (os mesmos do protótipo), com categorias.
   Cenas pelo endereço: #cena=resumo (padrão: 3 dias sem lançar e a conta do herói na primeira abertura), #cena=emdia,
   #cena=virada (dia 27), #cena=novo (acabou de fazer o onboarding), #cena=vazio (onboarding do zero). */
(function () {
  var cena = ((location.hash.match(/cena=([\w-]+)/) || [])[1]) || "resumo";
  var mk = function () { var m = {}; return { getItem: function (k) { return Object.prototype.hasOwnProperty.call(m, k) ? m[k] : null; }, setItem: function (k, v) { m[k] = String(v); },
    removeItem: function (k) { delete m[k]; }, clear: function () { m = {}; }, key: function (i) { var ks = Object.keys(m); return i < ks.length ? ks[i] : null; }, get length() { return Object.keys(m).length; } }; };
  var LS = mk(), SS = mk();
  try { Object.defineProperty(window, "localStorage", { value: LS, configurable: true }); } catch (e) {}
  try { Object.defineProperty(window, "sessionStorage", { value: SS, configurable: true }); } catch (e) {}
  addEventListener("hashchange", function () { location.reload(); });
  var C = { resumo: { ult: 20, visto: false }, emdia: {}, virada: { hoje: 27, ult: 26 }, novo: { dados: "novo" }, vazio: { dados: "vazio", visto: false } };
  var cf = C[cena] || C.resumo, HOJE = cf.hoje || 24, ULT = cf.ult || 23;
  var pad = function (n) { return (n < 10 ? "0" : "") + n; }, br = function (d) { return pad(d.getDate()) + "/" + pad(d.getMonth() + 1) + "/" + d.getFullYear(); };
  var dnm = function (y, m) { return new Date(y, m + 1, 0).getDate(); }, noMes = function (y, m, d) { return new Date(y, m, Math.min(d, dnm(y, m))); };
  var hoje = new Date(2026, 9, HOJE);
  LS.setItem("eyeswide.hoje", br(hoje)); LS.setItem("termometro.tema", "dark");
  if (cf.visto !== false) LS.setItem("eyeswide.prefs.v1", JSON.stringify({ entendaVisto: true }));
  if (cf.dados === "vazio") return;
  var CATS = ["Moradia", "Transporte", "Lazer", "Assinaturas", "Alimentação", "Contas", "Saúde"].map(function (nome, i) { return { nome: nome, cor: i }; });
  var CARTOES = [{ nome: "Caixa", fechamento: 25, fechamentoFevereiro: 25, vencimento: 2, cor: 0, ultimaFatura: 1240, implantadoEm: "05/09/2026" },
                 { nome: "Raiô", fechamento: 3, fechamentoFevereiro: 3, vencimento: 10, cor: 2, ultimaFatura: 610, implantadoEm: "05/09/2026" }];
  var venc = function (d, c) { var cm = d.getDate() <= c.fechamento ? 0 : 1, add = cm + (c.vencimento > c.fechamento ? 0 : 1); return noMes(d.getFullYear(), d.getMonth() + add, c.vencimento); };
  var fx = function (desc, valor, dia, cat, varia, sub) { return { descricao: desc, valor: valor, valorVariavel: varia ? "Sim" : "Não", tolerancia: varia ? 10 : 0, categoria: cat, subcategoria: sub || "", natureza: "Fixa", diaCobranca: dia, cartao: "", inicio: "01/09/2026", fim: "", ativo: "Sim" }; };
  var FIXOS = [fx("Salário", 6200, 5, "Entrada"), fx("Aluguel", 1800, 10, "Saída", false, "Moradia"), fx("Condomínio", 520, 10, "Saída", false, "Moradia"), fx("Academia", 109.9, 8, "Saída", false, "Saúde"),
               fx("Luz", 180, 15, "Saída", true, "Contas"), fx("Internet", 119.9, 20, "Saída", false, "Contas"), fx("Plano de celular", 59.9, 26, "Saída", false, "Contas")];
  var L = [], id = 0;
  var base = function (o) { id++; return Object.assign({ id: id, sinal: "+", subcategoria: "", natureza: "", cartao: "", parcela: "", totalParcelas: "", vencimentoFatura: "", origem: "App", observacao: "", tags: "" }, o, { valorAssinado: o.valor }); };
  var push = function (o) { L.push(base(o)); };
  var cfg = { diarioMensal: 1500, metaEconomia: 20, semMeta: false, inicioApp: "01/09/2026" };
  var conc = [{ data: "01/09/2026", tipo: "Saldo inicial", referencia: "Início do app", valorReal: 3850, valorCalculado: "", diferenca: "" }];
  if (cf.dados === "novo") {
    cfg.inicioApp = br(hoje); FIXOS.forEach(function (f) { f.inicio = "01/10/2026"; });
    FIXOS.forEach(function (f) { if (f.diaCobranca < HOJE) push({ data: br(new Date(2026, 9, f.diaCobranca)), descricao: f.descricao, valor: f.valor, categoria: f.categoria, subcategoria: f.subcategoria, natureza: "Fixa", origem: "onboarding", observacao: "registrado no início do app" }); });
    push({ data: br(new Date(2026, 9, HOJE - 1)), descricao: "Dia a dia antes do app (estimativa)", valor: Math.round(1500 / 30 * (HOJE - 1) * 100) / 100, categoria: "Diário", origem: "onboarding", observacao: "estimativa dos dias do mês antes de começar a usar o app" });
    CARTOES.forEach(function (c) { delete c.implantadoEm; });
    push({ data: br(hoje), descricao: "Última fatura (a pagar)", valor: 1240, categoria: "Cartão", cartao: "Caixa", vencimentoFatura: "02/11/2026", origem: "onboarding", observacao: "fatura fechada informada no início do app, ainda a pagar" });
    conc = [{ data: br(hoje), tipo: "Saldo inicial", referencia: "Início do app", valorReal: 2480, valorCalculado: "", diferenca: "", ateId: id }];
  } else {
    push({ data: "01/09/2026", descricao: "Última fatura (a pagar)", valor: 1240, categoria: "Cartão", cartao: "Caixa", vencimentoFatura: "02/09/2026", origem: "onboarding", observacao: "fatura fechada informada no início do app, ainda a pagar" });
    conc[0].ateId = id;
    var DIA = [["Padaria", "Alimentação", 14.5], ["Mercado do bairro", "Alimentação", 86.4], ["Almoço", "Alimentação", 32.9], ["Farmácia", "Saúde", 46.9], ["Feira", "Alimentação", 38], ["Café", "", 9.5], ["Corrida por app", "Transporte", 23.9], ["Padaria", "Alimentação", 11.8]];
    var CAR = [["Combustível", "Transporte", 0, 170], ["Restaurante", "Lazer", 1, 96.8], ["Streaming", "Assinaturas", 1, 39.9], ["Mercado", "Alimentação", 0, 148.3], ["Presente", "", 1, 129]];
    var LUZ = { 8: 172.4, 9: 191.3 };
    for (var m = 8; m <= 9; m++) {
      var fim = m === 9 ? ULT : 30;
      for (var d = 1; d <= fim; d++) {
        var dt = new Date(2026, m, d), s = br(dt);
        FIXOS.forEach(function (f) { if (f.diaCobranca === d) push({ data: s, descricao: f.descricao, valor: f.descricao === "Luz" ? LUZ[m] : f.valor, categoria: f.categoria, subcategoria: f.subcategoria, natureza: "Fixa", origem: "Fixo" }); });
        if (d === 6) push({ data: s, descricao: "Reserva", valor: 900, categoria: "Economia" });
        if ((d * 7 + m) % 9 !== 0) { var x = DIA[(d + m * 3) % DIA.length]; push({ data: s, descricao: x[0], subcategoria: x[1], valor: Math.round(x[2] * (0.8 + ((d * 13 + m) % 7) / 10) * 100) / 100, categoria: "Diário" }); }
        if (d % 6 === 2) { var y = CAR[(d + m) % CAR.length], c = CARTOES[y[2]]; push({ data: s, descricao: y[0], subcategoria: y[1], valor: y[3], categoria: "Cartão", cartao: c.nome, vencimentoFatura: br(venc(dt, c)) }); }
        if (m === 8 && d === 14) { for (var i = 0; i < 6; i++) { var v1 = venc(dt, CARTOES[0]); push({ data: s, descricao: "Notebook", valor: 412.5, categoria: "Cartão", cartao: "Caixa", parcela: i + 1, totalParcelas: 6, vencimentoFatura: br(noMes(v1.getFullYear(), v1.getMonth() + i, 2)) }); } }
      }
    }
  }
  LS.setItem("eyeswide.dados.v1", JSON.stringify({ meta: { novo: false, atualizadoEm: new Date(2026, 9, ULT, 20).toISOString() }, config: cfg, cartoes: CARTOES, fixos: FIXOS, lancamentos: L, conciliacoes: conc, categorias: CATS }));
})();
