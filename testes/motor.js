/* Testes do motor de cálculo sem navegador: rodam em menos de um segundo.
     node testes/motor.js
   As telas continuam em testes/rodar.py. */
const fs = require("fs"), path = require("path"), assert = require("node:assert/strict");
const T = new Function(fs.readFileSync(path.join(__dirname, "..", "build", "motor.js"), "utf8") + "\nreturn T;")();

const fixo = (id, descricao, valor, categoria, diaCobranca, mais) => Object.assign({ id, descricao, valor, valorVariavel: "Não", tolerancia: 0, categoria, subcategoria: "", natureza: "Fixa", diaCobranca, cartao: "", inicio: "01/10/2026", fim: "", ativo: "Sim" }, mais);
const lanc = (id, data, valor, categoria, mais) => Object.assign({ id, data, descricao: "Item " + id, valor, valorAssinado: valor, sinal: "+", categoria, cartao: "", origem: "App" }, mais);
const compra = (id, data, valor, venc, mais) => lanc(id, data, valor, "Cartão", Object.assign({ cartao: "Nubank", vencimentoFatura: venc }, mais));
/* R$ 5.000 na conta em 01/10/2026; cartão fecha dia 3 e vence dia 10 */
const dados = (hoje, mais) => Object.assign({ meta: { dataReferencia: hoje, geradoEm: hoje, origem: "app" }, config: { inicioApp: "01/10/2026", semMeta: true }, lancamentos: [], fixos: [],
  cartoes: [{ nome: "Nubank", fechamento: 3, fechamentoFevereiro: 3, vencimento: 10, cor: 0, ultimaFatura: 0 }],
  conciliacoes: [{ data: "01/10/2026", tipo: "Saldo inicial", valorReal: 5000, ateId: 0 }] }, mais);
const sim = (D, meses = 2) => { const s = T.simular(D, [], { meses }); return [s.saldoHoje, ...s.linhas.map(l => l.fimBase)]; };

const testes = {
  "sem nada lançado, o saldo não muda": () => assert.deepEqual(sim(dados("15/10/2026"), 1).slice(0, 2), [5000, 5000]),
  "gasto, entrada e economia mexem no saldo na data deles": () => assert.equal(sim(dados("15/10/2026", { lancamentos: [lanc(1, "05/10/2026", 100, "Diário"), lanc(2, "06/10/2026", 40, "Entrada"), lanc(3, "07/10/2026", 10, "Economia")] }))[0], 4930),
  "compra no cartão só sai no vencimento da fatura": () => {
    const l = [compra(1, "20/10/2026", 1000, "10/11/2026")];
    assert.equal(sim(dados("05/11/2026", { lancamentos: l }))[0], 5000); assert.equal(sim(dados("10/11/2026", { lancamentos: l }))[0], 4000); },
  "fatura paga antes não sai de novo no vencimento": () => {
    const D = h => dados(h, { lancamentos: [compra(1, "20/10/2026", 1000, "10/11/2026")], pagamentosFatura: [{ id: 2, cartao: "Nubank", mes: "2026-11", data: "05/11/2026", valor: 600 }] });
    assert.equal(sim(D("05/11/2026"))[0], 4400); assert.equal(sim(D("10/11/2026"))[0], 4000); },
  "estorno abate a fatura e não quita conta fixa": () => {
    const D = dados("05/11/2026", { lancamentos: [compra(1, "20/10/2026", 1000, "10/11/2026"), compra(2, "25/10/2026", 300, "10/11/2026", { valorAssinado: -300, sinal: "-", origem: "Estorno", descricao: "Estorno: Streaming" })], fixos: [fixo("f1", "Streaming", 50, "Cartão", "", { cartao: "Nubank", inicio: "01/12/2026" })] });
    assert.equal(sim(D)[1], 4300); assert.deepEqual(T.vinculoIds(D), []); },
  "conta uma vez por ano só pesa no mês dela": () => {
    const f = sim(dados("15/11/2026", { fixos: [fixo("f1", "IPVA", 1200, "Saída", 20, { mesAnual: 1 })] }), 15).slice(1); assert.deepEqual(f, [5000, 5000, ...Array(12).fill(3800), 2600].slice(0, f.length)); },
  "conta do dia 31 vence no último dia do mês curto": () => assert.equal(T.contasPendentesDe(dados("30/11/2026", { fixos: [fixo("f1", "Aluguel", 1000, "Saída", 31)] })).filter(p => p.k === "2026-11").length, 1),
  "carteira entra no total, vale-refeição não": () => {
    const s = T.saldosContasDe(dados("15/10/2026", { contas: [{ id: "c1", nome: "Carteira" }, { id: "c2", nome: "Vale", separada: true }], ajustesConta: [{ id: 1, conta: "c1", data: "10/10/2026", valor: 200 }, { id: 2, conta: "c2", data: "10/10/2026", valor: 600 }],
      transferencias: [{ id: 3, data: "11/10/2026", de: "", para: "c1", valor: 100 }], lancamentos: [lanc(4, "12/10/2026", 50, "Diário", { conta: "c1" }), lanc(5, "12/10/2026", 45, "Diário", { conta: "c2" }), lanc(6, "12/10/2026", 10, "Diário")] }));
    assert.deepEqual(s, { contas: { c1: 250, c2: 555 }, total: 5140, principal: 4890 }); },
  "lembretes: conta paga e fatura quitada não aparecem": () => {
    const D = dados("05/11/2026", { fixos: [fixo("f1", "Aluguel", 1000, "Saída", 8), fixo("f2", "Luz", 90, "Saída", 9)], lancamentos: [compra(1, "20/10/2026", 1000, "10/11/2026"), lanc(2, "04/11/2026", 90, "Saída", { fixoId: "f2" })] });
    assert.deepEqual(T.vencimentosDe(D, 10).map(v => v.tipo + " " + v.nome), ["conta Aluguel", "fatura Nubank"]);
    D.pagamentosFatura = [{ id: 3, cartao: "Nubank", mes: "2026-11", data: "05/11/2026", valor: 1000 }]; assert.deepEqual(T.vencimentosDe(D, 10).map(v => v.nome), ["Aluguel"]); },
};
let falhas = 0;
for (const [nome, f] of Object.entries(testes)) { try { f(); console.log("  ✓ " + nome); } catch (e) { falhas++; console.log("  ✗ " + nome + "\n" + e.message); } }
console.log(`\n${Object.keys(testes).length - falhas}/${Object.keys(testes).length} testes do motor passaram`); process.exit(falhas ? 1 : 0);
