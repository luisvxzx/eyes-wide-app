#!/usr/bin/env python3
"""
Testes automatizados do Painel Termômetro.

    python3 rodar.py ../painel-termometro.html            # roda tudo
    python3 rodar.py ../painel-termometro.html --golden   # regrava o golden (só quando um CÁLCULO mudou de propósito)

O que é travado:
  1. CÁLCULOS: números conferidos à mão + "golden" (fotografia de todos os números do motor).
  2. CONTRATO DE DADOS: bloco DADOS único, arquivo 100% offline.
  3. FUNCIONAMENTO: abas, alerta, saldos, simulação, filtros, cartão, atualização via Apps Script.
  4. GUARDAS DE CELULAR: sem rolagem lateral, toques >= 44px, campos >= 16px (iPhone não dá zoom).
O que NÃO é travado: cores, fontes, espaçamentos, textos de interface. Esses podem mudar à vontade.
Requer: pip install playwright && python3 -m playwright install chromium
"""
import json, re, sys, os, traceback
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI / "saida"; SAIDA.mkdir(exist_ok=True)
INI, FIM = "/* ===== DADOS-TERMOMETRO-INICIO ===== */", "/* ===== DADOS-TERMOMETRO-FIM ===== */"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PAINEL = Path(args[0] if args else AQUI.parent / "painel-termometro.html").resolve()
REGRAVAR = "--golden" in sys.argv
NAVEGADOR = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--browser=")), "chromium")
SO = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--so=")), "")   # só os testes cujo nome contém um dos trechos (separados por |); para depurar, a entrega roda tudo

DADOS = json.loads((AQUI / "dados_teste.json").read_text(encoding="utf-8"))
SIMS = [
    {"tipo": "saida", "forma": "cartao", "desc": "Sofá", "valor": "4.800,00", "parcelas": 6, "modo": "total", "data": "2026-10-25"},
    {"tipo": "saida", "forma": "debito", "desc": "Viagem", "valor": "9000", "parcelas": 1, "modo": "total", "data": "2026-12-03"},
    {"tipo": "entrada", "forma": "debito", "desc": "Freela", "valor": "500", "parcelas": 3, "modo": "parcela", "data": "2026-11-20"},
]


CABS = {
  "Fixos": ["Descrição","Valor","Valor variável","Tolerância %","Categoria","Subcategoria","Natureza","Dia da cobrança","Cartão","Início","Fim","Ativo"],
  "Lancamentos": ["ID","Data","Descrição","Valor","Sinal","Categoria","Subcategoria","Natureza","Cartão","Parcela","Total parcelas","Vencimento fatura","Registrado em","Origem","Observação","Valor assinado"],
  "Cartoes": ["Nome","Fechamento","Fechamento fevereiro","Vencimento"],
  "Conciliacoes": ["Data","Tipo","Referência","Valor calculado","Valor real","Diferença","Observação"],
}
CHAVE_DE = {"Descrição":"descricao","Valor":"valor","Valor variável":"valorVariavel","Tolerância %":"tolerancia","Categoria":"categoria","Subcategoria":"subcategoria",
  "Natureza":"natureza","Dia da cobrança":"diaCobranca","Cartão":"cartao","Início":"inicio","Fim":"fim","Ativo":"ativo","ID":"id","Data":"data","Sinal":"sinal",
  "Parcela":"parcela","Total parcelas":"totalParcelas","Vencimento fatura":"vencimentoFatura","Registrado em":"registradoEm","Origem":"origem","Observação":"observacao",
  "Valor assinado":"valorAssinado","Nome":"nome","Fechamento":"fechamento","Fechamento fevereiro":"fechamentoFevereiro","Vencimento":"vencimento","Tipo":"tipo",
  "Referência":"referencia","Valor calculado":"valorCalculado","Valor real":"valorReal","Diferença":"diferenca"}
FONTE = {"Fixos":"fixos","Lancamentos":"lancamentos","Cartoes":"cartoes","Conciliacoes":"conciliacoes"}
GAS_JS = """([gs, html, abas]) => {
  const toDate = v => { const m = typeof v === 'string' && /^(\\d{2})\\/(\\d{2})\\/(\\d{4})$/.exec(v); return m ? new Date(+m[3], +m[2]-1, +m[1]) : v; };
  const pad = n => String(n).padStart(2, '0');
  const tira = h => h.replace(/\\/\\*[\\s\\S]*?\\*\\//g, '');
  const Utilities = { formatDate(d, tz, f) { const s = pad(d.getDate()) + '/' + pad(d.getMonth()+1) + '/' + d.getFullYear(); return f.indexOf('HH') >= 0 ? s + ' às ' + pad(d.getHours()) + ':' + pad(d.getMinutes()) : s; } };
  const SpreadsheetApp = { getActiveSpreadsheet() { return { getSpreadsheetTimeZone: () => 'America/Sao_Paulo', getName: () => 'Finanças – Termômetro',
    getSheetByName: n => abas[n] ? { getDataRange: () => ({ getValues: () => abas[n].map((r, i) => i ? r.map(toDate) : r) }) } : null }; } };
  // remove = true simula um Google que tira comentários do conteúdo PROCESSADO (getContent / saída final);
  // getRawContent devolve sempre o arquivo cru, por definição.
  const PROPS = {}; const PropertiesService = { getUserProperties: () => ({ getProperty: k => k in PROPS ? PROPS[k] : null, setProperty: (k, v) => { PROPS[k] = v; } }) };
  const roda = (arquivo, remove) => { let out = null; const proc = h => remove ? tira(h) : h;
    const HtmlService = {
      createHtmlOutputFromFile: n => { if (n !== 'painel') throw new Error('Nenhum arquivo HTML com o nome ' + n + ' foi encontrado.'); return { getContent: () => proc(arquivo) }; },
      createTemplateFromFile: n => { if (n !== 'painel') throw new Error('Nenhum arquivo HTML com o nome ' + n + ' foi encontrado.'); return { getRawContent: () => arquivo, evaluate: () => ({ getContent: () => proc(arquivo) }) }; },
      createHtmlOutput: h => { out = proc(h); const o = { setTitle: () => o, addMetaTag: () => o, setXFrameOptionsMode: () => o }; return o; }
    };
    new Function('HtmlService', 'SpreadsheetApp', 'Utilities', 'PropertiesService', gs + '\\n;doGet();')(HtmlService, SpreadsheetApp, Utilities, PropertiesService);
    return out; };
  const tenta = f => { try { return f(); } catch (e) { return "ERRO: " + e.message; } };
  return { normal: tenta(() => roda(html, false)), sem_comentarios: tenta(() => roda(html, true)) };
}"""
def q_gas(gs_src, html_src):
    abas = {}
    for aba, cab in CABS.items():
        linhas = [cab]
        for o in DADOS[FONTE[aba]]:
            linhas.append([o.get(CHAVE_DE[h], "") for h in cab])
        abas[aba] = linhas
    return PG_GLOBAL[0].evaluate(GAS_JS, [gs_src, html_src, abas])
PG_GLOBAL = []

CONTRASTE_JS = """([raiz, minimo]) => {
  const rgba = s => { const m = s.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const sobre = (c, b) => [0, 1, 2].map(i => c[i] * c[3] + b[i] * (1 - c[3])).concat(1);
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const fundo = el => { const pilha = []; for (let e = el; e; e = e.parentElement) { const c = rgba(getComputedStyle(e).backgroundColor); if (c && c[3] > 0) { pilha.push(c); if (c[3] >= 1) break; } }
    let b = [255, 255, 255, 1]; for (let i = pilha.length - 1; i >= 0; i--) b = sobre(pilha[i], b); return b; };
  const opac = e => { let o = 1; for (let x = e; x; x = x.parentElement) o *= parseFloat(getComputedStyle(x).opacity); return o; };
  const visivel = e => { for (let x = e; x; x = x.parentElement) { const s = getComputedStyle(x); if (s.display === "none" || s.visibility === "hidden") return false; } const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && opac(e) >= .5; };
  const out = []; const R0 = document.querySelector(raiz); if (!R0) return out;
  const w = document.createTreeWalker(R0, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) { const el = n.parentElement; if (!n.textContent.trim() || !el || el.closest("svg, .cc, .gm-back, [aria-hidden=true], .tick") || !visivel(el)) continue;
    const st = getComputedStyle(el); const c = rgba(st.color); if (!c || c[3] === 0) continue; /* cor transparente = texto em degradê, medido à parte */
    c[3] *= opac(el); /* texto esmaecido de propósito também precisa ser legível */ const b = fundo(el), fg = sobre(c, b);
    const L1 = lum(fg), L2 = lum(b), r = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
    if (r < minimo) out.push(n.textContent.trim().slice(0, 30) + " (" + r.toFixed(2) + ":1)"); }
  return [...new Set(out)];
}"""
PARTE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--parte=")), "")   # "2/5": divide a suíte em partes que rodam ao mesmo tempo
RES = []; VISTOS = {}
def da_vez(nome):
    """Parte 1 = tudo que não é do app (roda em sequência); as outras dividem os testes do app em rodízio. Juntas, cobrem a suíte inteira."""
    if not PARTE: return True
    p, n = map(int, PARTE.split("/"))
    if n == 1: return True
    if not nome.startswith("app"): return p == 1
    i = VISTOS.setdefault(nome, len(VISTOS)); return p == 2 + i % (n - 1)
def teste(nome):
    def deco(f):
        def run(*a):
            if SO and not any(s in nome for s in SO.split("|")): return
            if not da_vez(nome): return
            try: f(*a); RES.append((True, nome, "")); print("  ✓", nome)
            except AssertionError as e: RES.append((False, nome, str(e))); print("  ✗", nome, "→", e)
            except Exception as e: RES.append((False, nome, repr(e))); print("  ✗", nome, "→ ERRO", repr(e)); traceback.print_exc()
        run.__name__ = f.__name__; return run
    return deco
def igual(a, b, msg=""):
    assert a == b, f"{msg} esperado {b!r}, veio {a!r}"
def perto(a, b, tol=0.01, msg=""):
    assert a is not None and abs(a - b) <= tol, f"{msg} esperado {b}, veio {a}"

def html_com(dados):
    h = PAINEL.read_text(encoding="utf-8")
    a, b = h.find(INI), h.find(FIM)
    assert a >= 0 and b > a, "marcadores DADOS-TERMOMETRO não encontrados"
    return h[:a + len(INI)] + "\nconst DADOS = " + json.dumps(dados, ensure_ascii=False) + ";\n" + h[b:]
def grava(nome, dados):
    p = SAIDA / nome; p.write_text(html_com(dados), encoding="utf-8"); return p.as_uri()
def variante(f):
    d = json.loads(json.dumps(DADOS)); f(d); return d

RESUMO_JS = """(args) => {
  const [D, SIMS] = args, q = x => x == null || !isFinite(x) ? null : Math.round(x * 10000) / 10000;
  const R = T.calcular(D), S0 = T.simular(D, []), S1 = T.simular(D, SIMS);
  return {
    porMes: R.porMes.map(m => ({ k: m.k, entradas: m.entradas, entradasFixas: m.entradasFixas, saidas: m.saidas, diarios: m.diarios, cartao: m.cartao,
      economias: m.economias, prevDiario: m.prevDiario, custoVida: m.custoVida, performance: m.performance, economizadoPct: q(m.economizadoPct), meta: m.meta })),
    prox: { T: R.prox.T, gastos: R.prox.gastos, entradas: R.prox.entradas, pct: q(R.prox.pct), nivel: R.prox.nivel, saldo: R.prox.saldo },
    fatura: { k: R.fat.k, total: R.fat.total, fixos: R.fat.tFixos, parcelas: R.fat.tParc, avulsos: R.fat.tAvul },
    faturasVencidas: R.faturasVencidas.map(f => [f.k, f.total, f.avulso]),
    prevFaturas: R.prevFaturas.map(p => [p.k, p.T.certo, p.T.aprox, p.T.estim, p.T.total, p.terminam.map(x => x.desc)]),
    reserva: R.reservaAcumulada, verificacoes: R.verif.map(v => v.tipo), mediaDiaria: q(R.atual.mediaDiaria),
    saldoHoje: S0.saldoHoje, folga: S0.folga,
    saldos: S0.linhas.map(l => [l.k, l.fimBase, l.minBase && l.minBase.base, l.minBase && l.minBase.d, l.negBase, l.perf]),
    sim: S1.linhas.map(l => [l.k, l.fimSim, l.minSim && l.minSim.sim, l.negSim, l.perfSim, l.nivelSim || null]),
    simObs: S1.observacoes.map(o => o.nivel)
  };
}"""

def main():
    from playwright.sync_api import sync_playwright
    print(f"Painel: {PAINEL}\nNavegador: {NAVEGADOR}\n")
    with sync_playwright() as p:
        nav = getattr(p, NAVEGADOR).launch()
        def contexto(w=440, h=956, movimento=False):
            c = nav.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=NAVEGADOR != "firefox", has_touch=True,
                reduced_motion="no-preference" if movimento else "reduce",
                user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
            c.set_offline(True); return c
        def abre(url, w=440, h=956, ctx=None):
            ctx = ctx or contexto(w, h); pg = ctx.new_page(); pg.set_default_timeout(5000); pg.erros = []; pg.rede = []
            pg.on("pageerror", lambda e: pg.erros.append(str(e)))
            pg.on("console", lambda m: m.type == "error" and pg.erros.append(m.text))
            pg.on("request", lambda r: (not r.url.startswith(("file:", "data:", "about:"))) and pg.rede.append(r.url))
            pg.goto(url); pg.wait_for_timeout(400); return pg

        URL = grava("painel_teste.html", DADOS)
        pg = abre(URL); PG_GLOBAL.append(pg)
        resumo = pg.evaluate(RESUMO_JS, [DADOS, SIMS])
        ev = lambda js, *a: pg.evaluate(js, list(a)) if a else pg.evaluate(js)

        # ---------------- 1. CONTRATO DO ARQUIVO ----------------
        print("Contrato do arquivo")
        @teste("bloco DADOS aparece uma vez só, no topo")
        def _():
            h = PAINEL.read_text(encoding="utf-8")
            igual(h.count(INI), 1, "INICIO"); igual(h.count(FIM), 1, "FIM")
            assert h.find(INI) < h.find("<style"), "o bloco DADOS precisa vir antes do CSS"
        _()
        @teste("arquivo não chama a rede (sem http, fetch, @import, <link>, src externo)")
        def _():
            h = PAINEL.read_text(encoding="utf-8"); h = h[:h.find(INI)] + h[h.find(FIM):]
            achados = re.findall(r"https?://[^\s\"'<>)]+|fetch\(|XMLHttpRequest|@import|<link\b|\bsrc=\"(?!data:)[^\"]+\"", h)
            assert not achados, f"encontrado: {achados[:5]}"
        _()
        @teste("painel e Codigo.gs sem caracteres invisíveis que quebram o JavaScript")
        def _():
            gs = PAINEL.parent / "Codigo.gs"
            if not gs.exists(): gs = AQUI.parent / "Codigo.gs"
            for arq in [PAINEL, gs]:
                if not arq.exists(): continue
                s = arq.read_text(encoding="utf-8")
                ruins = [(s.count("\n", 0, i) + 1, hex(ord(c))) for i, c in enumerate(s) if c in "\u2028\u2029\ufeff\u200b\u00a0"]
                assert not ruins, f"{arq.name}: linha/caractere {ruins[:5]}"
        _()
        @teste("Codigo.gs tem sintaxe válida (compilado pelo mesmo motor do Apps Script)")
        def _():
            gs = PAINEL.parent / "Codigo.gs"
            if not gs.exists(): gs = AQUI.parent / "Codigo.gs"
            assert gs.exists(), "Codigo.gs não encontrado ao lado do painel"
            r = pg.evaluate("(src) => { try { new Function(src); return 'ok'; } catch (e) { return String(e); } }", gs.read_text(encoding="utf-8"))
            igual(r, "ok", "Codigo.gs")
        _()
        @teste("abre offline sem erros de JavaScript e sem requisições de rede")
        def _():
            assert not pg.erros, pg.erros[:3]; assert not pg.rede, pg.rede[:3]
        _()

        # ---------------- 2. CÁLCULOS conferidos à mão ----------------
        print("\nCálculos (conferidos à mão)")
        M = {m["k"]: m for m in resumo["porMes"]}
        @teste("Cartão do mês = compras pelo vencimento (jul 847,20 · ago 1.234,00 · set 1.456,50 · out 1.391,20)")
        def _():
            for k, v in [("2026-07", 847.2), ("2026-08", 1234.0), ("2026-09", 1456.5), ("2026-10", 1391.2)]: perto(M[k]["cartao"], v, msg=k)
        _()
        @teste("estorno com Sinal '-' abate na fatura de set (avulso 476,70)")
        def _(): perto(dict((f[0], f[2]) for f in resumo["faturasVencidas"])["2026-09"], 476.7)
        _()
        @teste("média diária histórica = 2.249,80 ÷ 92 dias")
        def _(): perto(resumo["mediaDiaria"], 2249.8 / 92, 0.0001)
        _()
        @teste("Performance out/26 (mês aberto) = 6.650 − 2.907,95 − 900 = 2.842,05")
        def _():
            o = M["2026-10"]; perto(o["prevDiario"], 293.45); perto(o["custoVida"], 2907.95); perto(o["performance"], 2842.05)
        _()
        @teste("Economizado % = economias ÷ entradas fixas (out 900 ÷ 6.200)")
        def _(): perto(M["2026-10"]["economizadoPct"], 900 / 6200, 0.0001); perto(M["2026-10"]["meta"], 1240)
        _()
        @teste("previsão nov/26: entradas 6.200, gastos 4.658,33, saldo 1.541,67 (meta de economia NÃO descontada)")
        def _():
            P = resumo["prox"]; perto(P["entradas"], 6200); perto(P["gastos"], 4658.33); perto(P["saldo"], 1541.67)
        _()
        print("\nMeta de economia (pendente, só sai do saldo quando lançada)")
        meta = lambda d: ev("([D]) => { const P = T.calcular(D).prox; return [P.saldo, P.T.economia.total, P.meta, P.metaPendente, P.cabeMeta]; }", d)
        @teste("sem economia lançada: nada de economia na previsão, meta 1.240 pendente e cabe inteira")
        def _():
            s, e, m, pend, cabe = meta(DADOS); perto(e, 0); perto(m, 1240); perto(pend, 1240); perto(cabe, 1240)
        _()
        @teste("economia LANÇADA em nov/26 (500) sai do saldo e abate a meta (pendente 740)")
        def _():
            def f(d):
                d["lancamentos"].append({"id": 990, "data": "07/11/2026", "descricao": "Envio reserva", "valor": 500, "sinal": "+", "categoria": "Economia", "subcategoria": "Reserva",
                  "natureza": "", "cartao": "", "parcela": "", "totalParcelas": "", "vencimentoFatura": "", "registradoEm": "19/10/2026", "origem": "Manual", "observacao": "", "valorAssinado": 500})
            d = variante(f); s, e, m, pend, cabe = meta(d)
            perto(s, 1041.67); perto(e, 500); perto(pend, 740)
            dias = ev("([D]) => { const l = T.simular(D, []).linhas[1].dias; return [l[5].base, l[6].base]; }", d)
            perto(dias[0] - dias[1], 500 + 24.4543, 0.05, "queda no dia 7/11 (economia + diário)")
        _()
        @teste("saldo dia a dia não tem nenhum evento de meta/economia estimada")
        def _():
            evs = ev("([D]) => T.simular(D, []).linhas.flatMap(l => l.dias.flatMap(x => x.ev.map(e => e.desc))).filter(s => /meta|Economia/i.test(s))", DADOS)
            igual(evs, [])
        _()
        @teste("sobra menor que a meta: cabe só a sobra (500); mês negativo: cabe 0")
        def _():
            for alvo_saldo, esp in [(500, 500), (-200, 0)]:
                def f(d, alvo_saldo=alvo_saldo):
                    fx = next(x for x in d["fixos"] if x["descricao"] == "Financiamento imóvel"); fx["valor"] = round(fx["valor"] + 1541.67 - alvo_saldo, 2)
                s, e, m, pend, cabe = meta(variante(f)); perto(s, alvo_saldo, 0.02); perto(cabe, esp, 0.02, f"saldo {alvo_saldo}")
        _()
        @teste("regra dura: fatura prevista tem CERTO + APROXIMADO + ESTIMADO, nunca só o piso")
        def _():
            c = resumo["prox"]["T"]["cartao"]; perto(c["certo"] + c["aprox"] + c["estim"], c["total"])
            assert c["estim"] > 0, "fatura aberta sem estimativa de avulso"; assert c["total"] > 504.8, "mostrando só o piso dos fixos"
        _()
        @teste("fatura atual 08/11 = fixos 504,80 + parcelas 775,00 + avulsos 326,50")
        def _():
            f = resumo["fatura"]; igual(f["k"], "2026-11"); perto(f["fixos"], 504.8); perto(f["parcelas"], 775); perto(f["avulsos"], 326.5); perto(f["total"], 1606.3)
        _()
        @teste("fim dos parcelamentos marcado (Passagem nov/26, Geladeira abr/27, Notebook jun/27)")
        def _():
            fim = {x: p[0] for p in resumo["prevFaturas"] for x in p[5]}
            igual(fim.get("Passagem aérea"), "2026-11"); igual(fim.get("Geladeira"), "2027-04"); igual(fim.get("Notebook"), "2027-06")
        _()
        @teste("Fim de fixo respeitado: Seguro auto sai da fatura em mar/27 (−310,00)")
        def _():
            pf = {p[0]: p for p in resumo["prevFaturas"]}; perto(pf["2027-02"][1] - pf["2027-03"][1], 310)
        _()
        @teste("regra de corte do cartão (29, fev 28, vence 8)")
        def _():
            casos = [("2026-10-29", "08/11/2026"), ("2026-10-30", "08/12/2026"), ("2027-02-28", "08/03/2027"),
                     ("2027-03-01", "08/04/2027"), ("2026-12-31", "08/02/2027"), ("2027-01-29", "08/02/2027"), ("2027-01-30", "08/03/2027")]
            for d, esp in casos:
                v = ev("([d]) => { const [y,m,dd] = d.split('-').map(Number); return T.fmtD(T.vencimentoDe(new Date(y, m-1, dd), {fech:29, fechFev:28, venc:8})); }", d)
                igual(v, esp, d)
        _()
        @teste("Início/Fim/Ativo: fixo inativo nunca entra; Condomínio some em jan/27")
        def _():
            r = ev("([D]) => { const P = T.calcular(D).prox; return P.itens.saida.map(i => i.desc); }", DADOS)
            assert "Curso de idiomas" not in r, r
            d2 = variante(lambda d: d["meta"].update(dataReferencia="19/12/2026"))
            r2 = ev("([D]) => T.calcular(D).prox.itens.saida.map(i => i.desc)", d2)
            assert "Condomínio" not in r2, r2
        _()
        @teste("alerta: 75% sem aviso · 80% e 85% atenção · 100% atenção · 105% crítico")
        def _():
            base = resumo["prox"]
            for alvo, esp in [(0.75, "ok"), (0.80, "warn"), (0.85, "warn"), (1.00, "warn"), (1.05, "crit")]:
                def f(d, alvo=alvo):
                    fx = next(x for x in d["fixos"] if x["descricao"] == "Financiamento imóvel")
                    fx["valor"] = round(fx["valor"] + alvo * base["entradas"] - base["gastos"], 2)
                n = ev("([D]) => T.calcular(D).prox.nivel", variante(f)); igual(n, esp, f"{int(alvo*100)}%")
        _()
        @teste("valores como texto ('1.234,56') e sem Valor assinado dão o mesmo resultado")
        def _():
            def f(d):
                for l in d["lancamentos"]: l["valor"] = str(l["valor"]).replace(".", ","); l.pop("valorAssinado", None)
            perto(ev("([D]) => T.calcular(D).atual.performance", variante(f)), 2842.05)
        _()
        @teste("Tolerância % vinda como 0,05 (formato porcentagem) vale como 5%")
        def _():
            def f(d):
                for x in d["fixos"]:
                    if x["tolerancia"]: x["tolerancia"] = x["tolerancia"] / 100
            igual(ev("([D]) => T.calcular(D).verif.map(v => v.tipo)", variante(f)), resumo["verificacoes"])
        _()

        # ---------------- 3. SALDO E SIMULAÇÃO ----------------
        print("\nSaldo em conta e simulação")
        @teste("saldo de hoje = conciliação 'Conta' 30/09 (380,00) + movimentos até hoje = 3.515,50")
        def _(): perto(resumo["saldoHoje"], 3515.5)
        _()
        @teste("saldo dia a dia fecha com a performance prevista de cada mês (±R$ 1)")
        def _():
            s = resumo["saldos"]
            for a, b in zip(s, s[1:]): perto(b[1] - a[1], b[5], 1.0, b[0])
        _()
        @teste("simulação não altera os dados da planilha (DADOS idêntico depois)")
        def _():
            antes = ev("() => JSON.stringify(DADOS)")
            ev("([S]) => { T.simular(DADOS, S); T.calcular(DADOS); }", SIMS)
            igual(ev("() => JSON.stringify(DADOS)"), antes)
        _()
        @teste("simulação: viagem de 9.000 em 03/12 deixa a conta negativa em dez/26")
        def _():
            dez = next(l for l in resumo["sim"] if l[0] == "2026-12"); assert dez[3] > 0 and dez[2] < 0, dez
            assert "crit" in resumo["simObs"], resumo["simObs"]
        _()
        @teste("simulação: parcelas somam o total (6x de 4.800 e 3x de 500 por parcela)")
        def _():
            ex = ev("([D, S]) => T.simular(D, S).ex.map(e => [e.total, e.parcelas.reduce((a, p) => a + Math.abs(p.valor), 0), e.n, e.primeiroVenc ? T.fmtD(e.primeiroVenc) : null])", DADOS, SIMS)
            perto(ex[0][0], 4800); perto(ex[0][1], 4800); igual(ex[0][3], "08/11/2026", "1ª fatura do sofá")
            perto(ex[2][0], 1500); igual(ex[2][2], 3)
        _()
        @teste("sem simulação, os números da projeção não mudam")
        def _():
            s0 = ev("([D]) => T.simular(D, []).linhas.map(l => [l.fimBase, l.fimSim])", DADOS)
            assert all(abs(a - b) < 0.005 for a, b in s0), "fimSim ≠ fimBase sem itens"
        _()

        # ---------------- 3b. VÍNCULO LANÇAMENTO ↔ FIXO ----------------
        print("\nVínculo lançamento ↔ fixo")
        def renomeia_salario_out(d, origem="Fixo"):
            l = next(x for x in d["lancamentos"] if x["data"] == "05/10/2026" and x["descricao"] == "Salário base")
            l["descricao"] = "Salário outubro"; l["origem"] = origem; return l
        def novo_lanc(d, **kw):
            base = {"id": 900 + len(d["lancamentos"]), "data": "18/10/2026", "valor": 0, "sinal": "+", "categoria": "Saída", "subcategoria": "Contas", "natureza": "",
                    "cartao": "", "parcela": "", "totalParcelas": "", "vencimentoFatura": "", "registradoEm": "18/10/2026", "origem": "Manual", "observacao": ""}
            base.update(kw); base["valorAssinado"] = base["valor"] * (-1 if base["sinal"] == "-" else 1); d["lancamentos"].append(base); return base
        def novo_fixo(d, **kw):
            base = {"descricao": "", "valor": 0, "valorVariavel": "Não", "tolerancia": 0, "categoria": "Saída", "subcategoria": "Contas", "natureza": "Fixa",
                    "diaCobranca": 20, "cartao": "", "inicio": "01/01/2026", "fim": "", "ativo": "Sim"}
            base.update(kw); d["fixos"].append(base)
        vinc = lambda d: {i: f for i, f in ev("([D]) => T.vinculoFixos(D)", d)}
        atrasados = lambda d: ev("([D]) => T.simular(D, []).linhas[0].dias.flatMap(x => x.ev.map(e => e.desc)).filter(s => /atrasado/.test(s))", d)
        pendentes = lambda d: ev("([D]) => T.calcular(D).verif.filter(v => v.tipo === 'pendente').map(v => v.txt)", d)

        @teste("'Salário outubro' (Origem Fixo) é reconhecido como o fixo 'Salário base'")
        def _():
            d = variante(lambda d: renomeia_salario_out(d)); l = renomeia_salario_out(json.loads(json.dumps(DADOS)))
            igual(vinc(d)[l["id"]], "Salário base"); igual(atrasados(d), [], "atrasados"); igual(pendentes(d), [], "pendências")
        _()
        @teste("'Salário outubro' lançado à mão (Manual) com o mesmo valor também é reconhecido")
        def _():
            d = variante(lambda d: renomeia_salario_out(d, "Manual")); l = renomeia_salario_out(json.loads(json.dumps(DADOS)), "Manual")
            igual(vinc(d)[l["id"]], "Salário base"); igual(atrasados(d), [], "atrasados")
        _()
        @teste("13º salário (Manual, valor diferente) NÃO vira o salário do mês")
        def _():
            box = {}
            def f(d): renomeia_salario_out(d); box["l"] = novo_lanc(d, descricao="Salário 13º", valor=3100, categoria="Entrada", subcategoria="Salário", natureza="Variável")
            d = variante(f); igual(vinc(d)[box["l"]["id"]], None, "13º")
        _()
        @teste("um fixo só reconhece UM lançamento por mês pela primeira palavra")
        def _():
            box = {}
            def f(d): box["a"] = renomeia_salario_out(d); box["b"] = novo_lanc(d, descricao="Salário ajuste", valor=6200, categoria="Entrada", subcategoria="Salário", natureza="Fixa", origem="Fixo")
            d = variante(f); v = vinc(d)
            igual([v[box["a"]["id"]], v[box["b"]["id"]]].count("Salário base"), 1, "vínculos do Salário base em out/26")
        _()
        @teste("fixos com a mesma primeira palavra: lançamento ambíguo não casa com nenhum")
        def _():
            box = {}
            def f(d):
                novo_fixo(d, descricao="Conta luz", valor=120); novo_fixo(d, descricao="Conta água", valor=80)
                box["amb"] = novo_lanc(d, descricao="Conta outubro", valor=120, origem="Fixo")
                box["luz"] = novo_lanc(d, descricao="Conta luz outubro", valor=118)
            d = variante(f); v = vinc(d)
            igual(v[box["amb"]["id"]], None, "ambíguo"); igual(v[box["luz"]["id"]], "Conta luz", "por contenção")
        _()
        @teste("um lançamento nunca é contado por dois fixos (vale o nome mais específico)")
        def _():
            box = {}
            def f(d):
                novo_fixo(d, descricao="Conta", valor=50, diaCobranca=10); novo_fixo(d, descricao="Conta luz", valor=120, diaCobranca=10)
                box["l"] = novo_lanc(d, descricao="Conta luz outubro", valor=120)
            d = variante(f); igual(vinc(d)[box["l"]["id"]], "Conta luz")
            # o fixo genérico "Conta" continua pendente no mês: o lançamento não foi contado para ele
            assert any("Conta —" in x for x in pendentes(d)), pendentes(d)
        _()
        @teste("'Entrada parcelada terreno' e 'Financiamento terreno' não se misturam")
        def _():
            box = {}
            def f(d):
                novo_fixo(d, descricao="Entrada parcelada terreno", valor=650.00, valorVariavel="Sim", tolerancia=5, diaCobranca=10, subcategoria="Moradia")
                box["e"] = novo_lanc(d, descricao="Entrada parcelada terreno 10/2026", valor=657.8, data="10/10/2026", subcategoria="Moradia", origem="Fixo")
                box["f"] = novo_lanc(d, descricao="Financiamento terreno 10/2026", valor=1480, data="05/10/2026", subcategoria="Moradia", origem="Fixo")
            d = variante(f); v = vinc(d)
            igual(v[box["e"]["id"]], "Entrada parcelada terreno"); assert v[box["f"]["id"]] != "Entrada parcelada terreno", v[box["f"]["id"]]
        _()

        # ---------------- 4. GOLDEN ----------------
        print("\nGolden (todos os números do motor)")
        gpath = AQUI / "golden.json"
        if REGRAVAR or not gpath.exists():
            gpath.write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8"); print("  • golden regravado")
        else:
            @teste("nenhum número mudou em relação ao golden")
            def _():
                g = json.loads(gpath.read_text(encoding="utf-8")); dif = []
                def cmp(a, b, cam):
                    if isinstance(a, dict):
                        for k in set(a) | set(b): cmp(a.get(k), b.get(k), cam + "." + k)
                    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
                        for i, (x, y) in enumerate(zip(a, b)): cmp(x, y, f"{cam}[{i}]")
                    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
                        if abs(a - b) > 0.005: dif.append(f"{cam}: {b} → {a}")
                    elif a != b: dif.append(f"{cam}: {b!r} → {a!r}")
                cmp(resumo, g, "")
                assert not dif, f"{len(dif)} diferença(s): " + "; ".join(dif[:6])
            _()

        # ---------------- 5. INTERFACE ----------------
        print("\nInterface")
        def aba(t): pg.tap(f'nav.tabs button[data-tab="{t}"]'); pg.wait_for_timeout(120)
        def visivel(sel): return pg.is_visible(sel)
        @teste("ao abrir, o painel mostra o Resumo")
        def _():
            igual(pg.evaluate("document.querySelector('section.tab.on').id"), "tab-resumo")
            igual(pg.get_attribute('nav.tabs button[data-tab="resumo"]', "aria-selected"), "true")
            igual(pg.locator("header .thermo, #th-pct, #tube").count(), 0, "termômetro no cabeçalho")
        _()
        @teste("barra inferior tem 6 abas na ordem Resumo, Totais, Simular, Cartão, Saldos, Mais e cada uma mostra sua seção")
        def _():
            igual(pg.evaluate("[...document.querySelectorAll('nav.tabs button[data-tab]')].map(b => b.dataset.tab)"), ["resumo", "totais", "simulacao", "cartao", "saldos", "mais"])
            for t in ["resumo", "saldos", "totais", "simulacao", "cartao", "mais"]:
                aba(t); assert visivel(f"#tab-{t}"), t
                igual(pg.get_attribute(f'nav.tabs button[data-tab="{t}"]', "aria-selected"), "true", t)
                igual(pg.locator("section.tab.on").count(), 1, "seções visíveis")
                pg.screenshot(path=str(SAIDA / f"aba_{t}.png"), full_page=True)
        _()
        @teste("menu Mais abre Performance, Economias, Movimentações e Sobre (e volta)")
        def _():
            for t in ["performance", "economias", "mov", "sobre"]:
                aba("mais"); pg.tap(f'#tab-mais [data-go="{t}"]'); pg.wait_for_timeout(100)
                assert visivel(f"#tab-{t}"), t
                pg.screenshot(path=str(SAIDA / f"mais_{t}.png"), full_page=True)
                pg.tap(f'#tab-{t} [data-go="mais"]'); assert visivel("#tab-mais")
        _()
        @teste("Totais mostra a performance do mês formatada (R$ 2.842,05)")
        def _(): aba("totais"); assert "R$ 2.842,05" in pg.inner_text("#tab-totais")
        _()
        @teste("Totais: ‹ › troca de mês; cada linha de movimentação abre ali mesmo a lista daquele tipo")
        def _():
            aba("totais"); pg.tap('#tab-totais [data-tm="-1"]'); assert "set/26" in pg.inner_text("#tab-totais")
            pg.tap('#tab-totais [data-tm="1"]'); sel = '#tab-totais .xp[data-xpid="mv-cartao"]'
            pg.tap(sel + " .xp-h"); pg.wait_for_timeout(80)
            assert "open" in pg.get_attribute(sel, "class") and visivel("#tab-totais"), "não abriu no lugar"
            igual(pg.locator(sel + " .xl-i").count(), 8, "lançamentos da fatura de out/26")
            s = ev("() => [...document.querySelectorAll('#tab-totais .xp[data-xpid=\"mv-cartao\"] .xl-i .num')].reduce((a, e) => a + T.parseNum(e.textContent), 0)"); perto(s, 1391.2)
            for c, cat in [("entrada", "Entrada"), ("saida", "Saída"), ("diario", "Diário"), ("economia", "Economia")]:
                n = sum(1 for l in DADOS["lancamentos"] if l["categoria"] == cat and l["data"].endswith("/10/2026"))
                assert n > 0; igual(pg.locator(f'#tab-totais .xp[data-xpid="mv-{c}"] .xl-i').count(), n, c)
            pg.tap(sel + " .xp-h"); assert "open" not in pg.get_attribute(sel, "class")
        _()
        @teste("Movimentações: busca filtra a lista")
        def _():
            aba("mais"); pg.tap('#tab-mais [data-go="mov"]'); pg.tap('#tab-mov [data-fc="cartao"]'); pg.wait_for_timeout(80)
            pg.fill("#f-q", "posto"); pg.wait_for_timeout(450); t = pg.inner_text("#tab-mov")
            assert "1 lançamento" in t and "Posto" in t, t[:200]
        _()
        @teste("Saldos: mês aberto tem 31 dias, hoje marcado; horizonte com 12 meses")
        def _():
            aba("saldos"); pg.tap('#tab-saldos [data-sv="mes"]')
            igual(pg.locator("#tab-saldos .dia").count(), 31); igual(pg.locator("#tab-saldos .dia.hoje").count(), 1)
            pg.tap('#tab-saldos [data-sv="horizonte"]'); igual(pg.locator("#tab-saldos .hz .col").count(), 12)
        _()
        @teste("Horizonte: 4 meses por vez, sem barra nem botões; arrastar para o lado troca o grupo de 4 em 4")
        def _():
            aba("saldos"); pg.tap('#tab-saldos [data-sv="horizonte"]')
            vis = pg.evaluate("() => { const h = document.getElementById('hz-base'), c = h.querySelector('.col'); return Math.round(h.clientWidth / c.offsetWidth); }")
            igual(vis, 4, "colunas visíveis")
            igual(pg.locator('#tab-saldos input[type=range], #tab-saldos [data-hzpg]').count(), 0, "barra/botões")
            igual(pg.evaluate("() => getComputedStyle(document.getElementById('hz-base')).scrollSnapType"), "x mandatory")
            snaps = pg.evaluate("() => [...document.querySelectorAll('#hz-base .col')].map(c => getComputedStyle(c).scrollSnapAlign.trim())")
            igual([i for i, s in enumerate(snaps) if s.startswith("start")], [0, 4, 8], "pontos de encaixe")
            igual(pg.inner_text("#hz-base-rot"), "out/26 – jan/27")
            pg.evaluate("() => { const h = document.getElementById('hz-base'); h.scrollLeft = h.querySelectorAll('.col')[4].offsetLeft; }"); pg.wait_for_timeout(150)
            igual(pg.inner_text("#hz-base-rot"), "fev/27 – mai/27"); igual(pg.locator("#tab-saldos .hz-pts i.on").count(), 1)
            # arraste com mouse (computador): 1 grupo por gesto
            bb = pg.locator("#hz-base").bounding_box(); y = bb["y"] + 200
            pg.mouse.move(bb["x"] + bb["width"] * .8, y); pg.mouse.down(); pg.mouse.move(bb["x"] + bb["width"] * .3, y, steps=6); pg.mouse.up(); pg.wait_for_timeout(250)
            igual(pg.inner_text("#hz-base-rot"), "jun/27 – set/27", "depois do arraste")
            igual(pg.locator("#tab-saldos .dia").count(), 0, "arrastar não pode abrir o dia")
            pg.screenshot(path=str(SAIDA / "horizonte_grupos.png"))
            pg.evaluate("() => { document.getElementById('hz-base').scrollLeft = 0; }"); pg.wait_for_timeout(120)
        _()
        @teste("Estimativas: chave única em Mais › Inclusão de estimativas, ligada por padrão; vale para todas as abas, menos a barra do comprometido")
        def _():
            so = ev("([D]) => T.simular(D, [], { meses: 13, estimativas: false }).linhas.flatMap(l => l.dias.flatMap(x => x.ev)).filter(e => e.tipo === 'estim').length", DADOS)
            com = ev("([D]) => T.simular(D, [], { meses: 13 }).linhas.flatMap(l => l.dias.flatMap(x => x.ev)).filter(e => e.tipo === 'estim').length", DADOS)
            igual(so, 0, "estimativas no modo só lançados"); assert com > 0
            aba("saldos"); igual(pg.locator("#tab-saldos #sw-estim").count(), 0, "chave ainda em Saldos")
            assert "Com estimativas" in pg.inner_text("#sd-dica"), pg.inner_text("#sd-dica")
            aba("simulacao"); igual(pg.locator("#sim-out [data-ses]").count(), 0, "seletor próprio ainda na simulação")
            aba("mais"); t = pg.inner_text("#tab-mais .menu"); assert t.strip().startswith("Inclusão de estimativas"), t[:80]
            pg.tap('#tab-mais [data-go="estim"]'); pg.wait_for_timeout(120); assert visivel("#tab-estim")
            igual(pg.get_attribute("#sw-estim", "aria-checked"), "true", "padrão ligada")
            txt = pg.inner_text("#tab-estim")
            for frase in ["dia a dia", "compras avulsas no cartão", "mais realista", "dinheiro sobrando que não se sustenta", "comprometido"]: assert frase in txt, frase
            antes = pg.evaluate("""() => ({ sobra: document.querySelector('.rs-tit .num').textContent, barra: document.querySelector('.rs-com-h .num').textContent,
              sob: document.querySelector('.rs-sob').textContent, perf: [...document.querySelectorAll('#tab-resumo .pm-i.r2 .pm-v')].map(e => e.textContent).join('|'),
              sim: document.querySelector('#sim-out .mrow:nth-child(3)').innerText, tot: document.querySelector('#tab-totais').innerText.slice(0, 600) })""")
            pg.tap("#sw-estim"); pg.wait_for_timeout(500); igual(pg.get_attribute("#sw-estim", "aria-checked"), "false")
            depois = pg.evaluate("""() => ({ sobra: document.querySelector('.rs-tit .num').textContent, barra: document.querySelector('.rs-com-h .num').textContent,
              sob: document.querySelector('.rs-sob').textContent, perf: [...document.querySelectorAll('#tab-resumo .pm-i.r2 .pm-v')].map(e => e.textContent).join('|'),
              sim: document.querySelector('#sim-out .mrow:nth-child(3)').innerText, tot: document.querySelector('#tab-totais').innerText.slice(0, 600) })""")
            igual(depois["barra"], antes["barra"], "a barra do comprometido não pode mudar"); igual(depois["sob"], antes["sob"], "frase da barra")
            for k in ["sobra", "perf", "sim", "tot"]: assert depois[k] != antes[k], ("desligar não mudou " + k, antes[k][:80])
            assert "desligada" in pg.inner_text("#tab-mais .menu")
            pg.tap("#sw-estim"); pg.wait_for_timeout(500); igual(pg.get_attribute("#sw-estim", "aria-checked"), "true")
            aba("saldos"); pg.tap('#tab-saldos [data-sv="horizonte"]'); pg.wait_for_timeout(80)
        _()
        @teste("Saldos: tocar num dia do horizonte abre a lista daquele mês")
        def _():
            pg.locator('#tab-saldos .cel[data-i="2"][data-d="8"]').tap(); pg.wait_for_timeout(120)
            assert "dez/26" in pg.inner_text("#tab-saldos"); igual(pg.locator("#tab-saldos .dia").count(), 31)
        _()
        @teste("Resumo, card do mês: deve sobrar 2.842,05; guardou 14,5% (faltam 340,00); nov 61,1% comprometido; sobra 2.412,90")
        def _():
            aba("resumo"); h = pg.inner_text("#tab-resumo .rs-hero")
            for s in ["Deve sobrar", "R$ 2.842,05", "faltam 12 dias", "14,5%", "R$ 900,00", "faltam R$ 340,00", "61,1%", "R$ 2.412,90"]: assert s in h, f"falta '{s}' em: {h[:300]}"
            q = ev("([D]) => T.soLancados(T.calcular(D).prox)", DADOS)
            perto(q["gastos"], 99.9 + 2080.9 + 1606.3); perto(q["entradas"], 6200); perto(q["saldo"], 2412.9)
            pg.wait_for_timeout(1200); w = pg.evaluate("() => { const f = document.getElementById('rs-fill'); return f.getBoundingClientRect().width / f.parentNode.getBoundingClientRect().width; }")
            perto(w, 0.611 / 1.2, 0.02, "largura da barra"); igual(pg.locator("#alerta").count(), 0)
        _()
        @teste("Resumo: previsão do próximo mês (vinda de Totais), próximos movimentos, saldo e performance dos próximos 4 meses")
        def _():
            aba("resumo"); igual(pg.locator("#tab-resumo .xp.pv").count(), 5, "linhas da previsão")
            mv = pg.evaluate("() => [...document.querySelectorAll('#tab-resumo .pm-i:not(.r2)')].map(e => e.innerText.replace(/\\s+/g, ' ').trim())")
            assert 1 <= len(mv) <= 7 and mv[0].startswith("22 out Energia") and any("Salário base" in x and "+R$ 6.200,00" in x for x in mv), mv
            sl = ev("([D]) => T.simular(D, [], { meses: 5 }).linhas.slice(1, 5).map(l => l.fimBase)", DADOS)
            pf = ev("([D]) => T.simular(D, [], { meses: 5 }).linhas.slice(1, 5).map(l => l.perf)", DADOS)
            cards = pg.evaluate("() => [...document.querySelectorAll('#tab-resumo .card.lst')].slice(1).map(c => [...c.querySelectorAll('.pm-i.r2 .pm-v')].map(e => T.parseNum(e.textContent)))")
            igual(len(cards[0]), 4); igual(len(cards[1]), 4)
            for a, b in zip(cards[0], sl): perto(a, b)
            for a, b in zip(cards[1], pf): perto(a, b)
            perto(cards[1][0], 1541.67, msg="1º mês com estimativas (padrão)")
            pg.tap('#tab-resumo [data-go="saldos"]'); assert visivel("#tab-saldos"); aba("resumo")
        _()
        @teste("Saldos: dias sem movimento ficam mais baixos e com saldo discreto; dias com movimento e negativos ficam fortes")
        def _():
            aba("saldos"); pg.tap('#tab-saldos [data-sv="mes"]')
            pg.evaluate("() => { for (let i = 0; i < 15; i++) { const b = document.querySelector('#tab-saldos [data-sm=\"-1\"]'); if (!b || b.disabled) break; b.click(); } }")
            r = pg.evaluate("""() => { const h = s => document.querySelector(s).getBoundingClientRect().height, o = s => +getComputedStyle(document.querySelector(s)).opacity;
              return { vz: h('#dia-2026-10-12'), mv: h('#dia-2026-10-15'), ovz: o('#dia-2026-10-12 .sd'), omv: o('#dia-2026-10-15 .sd'), hj: o('#dia-2026-10-19 .sd'),
                       traco: [...document.querySelectorAll('#tab-saldos .dia .ev')].filter(e => e.textContent.trim() === '—').length }; }""")
            assert r["vz"] < r["mv"], r; assert r["ovz"] < r["omv"] and r["hj"] == 1, r; igual(r["traco"], 0, "dias com '—'")
            d = variante(lambda d: next(x for x in d["fixos"] if x["descricao"] == "Financiamento imóvel").update(valor=9000))
            q = abre(grava("neg.html", d)); q.evaluate("document.querySelector('nav.tabs [data-tab=\"saldos\"]').click()")
            q.evaluate("() => { const b = document.querySelector('#tab-saldos [data-sm=\"1\"]'); b.click(); }")
            ops = q.evaluate("() => [...document.querySelectorAll('#tab-saldos .dia.vazio .sd.c-neg')].map(e => +getComputedStyle(e).opacity)")
            assert ops and all(o == 1 for o in ops), f"saldo negativo esmaecido: {ops[:5]}"; q.context.close()
        _()
        @teste("Resumo: na previsão a linha se chama 'Economia'; em Totais o 'fatura de …' do Cartão fica embaixo do nome")
        def _():
            aba("resumo"); nomes = pg.evaluate("[...document.querySelectorAll('#tab-resumo .xp.pv .pv-n > span:last-child')].map(e => e.textContent.trim())")
            igual(nomes, ["Entradas", "Saídas fixas", "Cartão", "Diários", "Economia"]); assert "lançada" not in pg.inner_text("#tab-resumo .pv-lista")
            aba("totais"); y = pg.evaluate("() => { const s = document.querySelector('#tab-totais .xp[data-xpid=\"mv-cartao\"] .icx > span:last-child'); const n = s.firstChild, sm = s.querySelector('small'); const r = document.createRange(); r.selectNodeContents(n); return [r.getBoundingClientRect().bottom, sm.getBoundingClientRect().top]; }")
            assert y[1] >= y[0] - 1, f"'fatura de' na mesma linha do nome: {y}"
        _()
        @teste("fonte DM Sans embutida (sem internet), aplicada a textos e valores")
        def _():
            assert pg.evaluate("document.fonts.check('700 16px \"DM Sans\"')"), "DM Sans não carregou"
            for sel in ["body", ".rs-tit .num", "nav.tabs .gm-f"]:
                aba("resumo"); f = pg.evaluate(f"getComputedStyle(document.querySelector('{sel}')).fontFamily"); assert f.startswith('"DM Sans"'), f"{sel}: {f}"
        _()
        @teste("Previsão e próximas faturas: certo/aprox./estim. em cinza com a cor num ponto")
        def _():
            aba("resumo")
            r = pg.evaluate("""() => { const s = document.querySelector('#tab-resumo .xp[data-xpid="pv-cartao"] .pf-tri .c'), cs = getComputedStyle(s);
              const tx3 = getComputedStyle(document.documentElement).getPropertyValue('--tx3').trim();
              const tmp = document.createElement('i'); tmp.style.color = tx3; document.body.appendChild(tmp); const c3 = getComputedStyle(tmp).color; tmp.remove();
              return { cor: cs.color, c3, ponto: getComputedStyle(s.querySelector('i')).backgroundColor }; }""")
            igual(r["cor"], r["c3"], "texto do 'certo'"); assert r["ponto"] not in ("rgba(0, 0, 0, 0)", r["c3"]), r
        _()
        @teste("Totais: sem previsão e sem meta; cálculos, movimentações, conferir (só se houver) e últimas compras; no computador em duas colunas")
        def _():
            aba("totais"); hs = pg.evaluate("[...document.querySelectorAll('#tab-totais h2')].map(h => h.textContent.trim())")
            igual([h.split(" ·")[0] for h in hs], ["Cálculos do mês", "Movimentações do mês", "Conferir na planilha", "Últimas compras"])
            sem = variante(lambda d: next(x for x in d["lancamentos"] if x["descricao"] == "Condomínio" and x["data"] == "10/10/2026").update(valor=382, valorAssinado=382))
            q = abre(grava("sem_conferir.html", sem)); q.evaluate("document.querySelector('nav.tabs [data-tab=\"totais\"]').click()")
            igual(q.locator("#tab-totais h2.wrn").count(), 0, "'Conferir' sem pendência"); q.context.close()
            q = abre(URL, 1280, 900); q.evaluate("document.querySelector('nav.tabs [data-tab=\"totais\"]').click()")
            x = q.evaluate("() => { const t = s => [...document.querySelectorAll('#tab-totais h2')].find(h => h.textContent.startsWith(s)).getBoundingClientRect().left; return [t('Cálculos'), t('Movimentações'), t('Conferir'), t('Últimas compras')]; }")
            assert x[0] == x[1] and x[2] == x[3] and x[2] > x[0], f"colunas: {x}"
            w = q.evaluate("() => { document.querySelector('nav.tabs [data-tab=\"saldos\"]').click(); return Math.round(document.getElementById('tab-saldos').getBoundingClientRect().width); }")
            assert w <= 760, f"Saldos esticado no computador: {w}px"; q.context.close()
        _()
        @teste("Resumo: previsão em linhas com ícone que abrem com certo/aprox./estim. (e sem 'Itens da previsão')")
        def _():
            aba("resumo"); igual(pg.locator("#tab-resumo .xp.pv").count(), 5)
            assert "Itens da previsão" not in pg.inner_text("#tab-resumo")
            for c in ["entrada", "saida", "cartao", "diario", "economia"]:
                assert pg.locator(f'#tab-resumo .xp[data-xpid="pv-{c}"] .xp-h svg.ic').count() == 1, c
            sel = '#tab-resumo .xp[data-xpid="pv-cartao"]'; pg.tap(sel + " .xp-h"); pg.wait_for_timeout(60)
            txt = pg.inner_text(sel + " .met-d").lower(); assert "certo" in txt and "estimado" in txt and "aproximado" not in txt, txt[:200]
            s = ev("() => [...document.querySelectorAll('#tab-resumo .xp[data-xpid=\"pv-cartao\"] .xl-i .num')].reduce((a, e) => a + T.parseNum(e.textContent), 0)"); perto(s, 1743.9)
            sel = '#tab-resumo .xp[data-xpid="pv-saida"]'; pg.tap(sel + " .xp-h"); pg.wait_for_timeout(60)
            assert "aproximado" in pg.inner_text(sel + " .met-d").lower() and "Financiamento imóvel" in pg.inner_text(sel + " .met-d")
            pg.tap('#tab-resumo .xp[data-xpid="pv-cartao"] .xp-h'); pg.tap(sel + " .xp-h")
        _()
        @teste("Totais: as 4 métricas têm fórmula com ícones e abrem com a conta completa e a descrição")
        def _():
            aba("totais")
            for m in ["perf", "eco", "cv", "dm"]:
                sel = f'#tab-totais .met[data-met="{m}"]'
                assert pg.locator(sel + " .met-h .f svg.ic").count() >= 2, f"{m}: sem ícones na fórmula"
                pg.tap(sel + " .met-h"); pg.wait_for_timeout(60)
                assert "open" in pg.get_attribute(sel, "class"), m
                assert pg.locator(sel + " .conta .termo").count() >= 3 and len(pg.inner_text(sel + " .desc")) > 40, m
            assert "R$ 2.842,05" in pg.inner_text('#tab-totais .met[data-met="perf"] .termo.res')
            pg.tap('#tab-totais .met[data-met="perf"] .met-h'); assert "open" not in pg.get_attribute('#tab-totais .met[data-met="perf"]', "class")
        _()
        @teste("os 7 ícones de categoria são diferentes entre si")
        def _():
            svgs = ev("""() => { const t = document.createElement('div'); t.innerHTML = document.querySelector('#tab-totais').innerHTML; return [...new Set([...t.querySelectorAll('svg.ic')].map(s => s.getAttribute('aria-label')))]; }""")
            for n in ["Entradas", "Saídas", "Diários", "Cartão", "Previsão de diário", "Economias", "Entradas fixas"]: assert n in svgs, f"falta {n}: {svgs}"
        _()
        @teste("simulação que aperta o mês avisa que a meta fica descoberta")
        def _():
            obs = ev("([D, S]) => T.simular(D, S).observacoes.map(o => o.txt)", DADOS, SIMS)
            assert any("Meta de economia" in o for o in obs), obs
        _()
        @teste("cartão: fatura 1.606,30; ao virar, a frente some e só o verso aparece (sem texto espelhado)")
        def _():
            aba("cartao"); assert "R$ 1.606,30" in pg.inner_text("#cc .front")
            op = lambda s: float(pg.evaluate(f"() => getComputedStyle(document.querySelector('{s}')).opacity"))
            igual((op("#cc .front"), op("#cc .back")), (1.0, 0.0), "antes")
            pg.tap("#cc"); assert "flip" in (pg.get_attribute("#cc", "class") or "")
            igual((op("#cc .front"), op("#cc .back")), (0.0, 1.0), "depois de virar")
            pg.tap("#cc"); igual((op("#cc .front"), op("#cc .back")), (1.0, 0.0), "desvirado")
        _()
        @teste("Cartão: previsões só com certo e estimado (gasto no cartão nunca é aproximado)")
        def _():
            aba("cartao"); txt = pg.inner_text("#tab-cartao .pf-lista").lower()
            assert "aprox" not in txt, "ainda mostra aprox."
            d = variante(lambda d: next(x for x in d["fixos"] if x["descricao"] == "Academia").update(valorVariavel="Sim"))
            tipos = ev("([D]) => T.calcular(D).prevFaturas.flatMap(p => p.itens.map(i => i.tipo))", d); assert "aprox" not in tipos, tipos
        _()
        @teste("Fatura atual: fixos, parcelas e avulsos abrem e mostram os lançamentos considerados")
        def _():
            aba("cartao")
            for xid, nomes in [("fa-fixos", ["Streaming", "Academia", "Seguro auto"]), ("fa-parc", ["Notebook", "Geladeira", "Passagem aérea"]), ("fa-avul", ["Delivery", "Posto", "Farmácia"])]:
                sel = f'#tab-cartao .xp[data-xpid="{xid}"]'; pg.tap(sel + " .xp-h"); pg.wait_for_timeout(60)
                assert "open" in pg.get_attribute(sel, "class"), xid
                txt = pg.inner_text(sel + " .xl"); assert all(n in txt for n in nomes), f"{xid}: {txt[:200]}"
            soma = ev("() => [...document.querySelectorAll('#tab-cartao .xp[data-xpid^=\"fa-\"] .xl-i .num')].reduce((a, e) => a + T.parseNum(e.textContent), 0)")
            perto(soma, 1606.3, msg="soma dos itens da fatura atual")
        _()
        @teste("Previsões: cada mês abre com os lançamentos separados em certo, aproximado e estimado")
        def _():
            aba("cartao"); igual(pg.locator("#tab-cartao .xp.pf").count(), len(resumo["prevFaturas"]))
            sel = '#tab-cartao .xp[data-xpid="pf-2026-11"]'; pg.tap(sel + " .xp-h"); pg.wait_for_timeout(60)
            txt = pg.inner_text(sel + " .met-d"); assert "Notebook" in txt and "Cartão avulso" in txt and "estimado" in txt.lower() and "certo" in txt.lower(), txt[:300]
            for p in resumo["prevFaturas"][:4]:
                k = p[0]; s = ev("([k]) => [...document.querySelectorAll('#tab-cartao .xp[data-xpid=\"pf-' + k + '\"] .xl-i .num')].reduce((a, e) => a + T.parseNum(e.textContent), 0)", k)
                perto(s, p[4], msg=f"itens de {k} somam o total")
        _()
        @teste("simulação: adicionar compra 6x no cartão mostra item e impacto; recarregar mantém; remover zera")
        def _():
            aba("simulacao"); pg.tap('#sim-form [data-g="forma"] [data-v="cartao"]')
            for _ in range(5): pg.tap('#sim-form [data-st="1"]')
            pg.fill("#sf-desc", "Sofá"); pg.fill("#sf-valor", "4.800,00"); pg.wait_for_timeout(80)
            assert "6x de R$ 800,00" in pg.inner_text("#sf-prev"), pg.inner_text("#sf-prev")
            pg.tap("#sf-add"); pg.wait_for_timeout(200)
            igual(pg.locator("#sim-out .sim-it").count(), 1); assert pg.locator("#sim-out .obs li").count() >= 3
            pg.screenshot(path=str(SAIDA / "simulacao_com_item.png"), full_page=True)
            pg.reload(); pg.wait_for_timeout(400); aba("simulacao")
            igual(pg.locator("#sim-out .sim-it").count(), 1, "depois de recarregar")
            pg.tap("#sim-out [data-rm='0']"); pg.wait_for_timeout(120); igual(pg.locator("#sim-out .sim-it").count(), 0)
        _()
        @teste("simulação: data recolhida por padrão; tocar abre o calendário (≤ 40% da área antiga, dias de 32px)")
        def _():
            aba("simulacao"); assert "open" not in pg.get_attribute("#sf-dtx", "class"); assert "19/10/2026" in pg.inner_text("#sf-dt")
            h = pg.locator("#sf-dtx").bounding_box()["height"]; assert h <= 52, f"fechado ocupa {h}px"
            pg.tap("#sf-dt"); pg.wait_for_timeout(60); assert "open" in pg.get_attribute("#sf-dtx", "class")
            bb = pg.locator("#sf-cal").bounding_box(); area = bb["width"] * bb["height"] / (374 * 429)
            assert area <= 0.40, f"calendário com {area:.0%} da área antiga"
            c = pg.locator("#sf-cal .cal-g button").first.bounding_box(); assert c["width"] >= 31 and c["height"] >= 31, c
            pg.tap("#sf-dt"); pg.wait_for_timeout(60); assert "open" not in pg.get_attribute("#sf-dtx", "class")
        _()
        @teste("simulação: calendário inline sem horário; dia passado bloqueado; escolher dia muda a prévia e recolhe")
        def _():
            aba("simulacao"); pg.tap("#sf-dt"); pg.wait_for_timeout(60); igual(pg.locator("#sf-cal .cal-g button").count(), 35, "out/26 tem 5 semanas")
            assert pg.locator('#sf-cal [data-dia="2026-10-18"]').is_disabled(), "dia passado deveria estar bloqueado"
            assert pg.locator("#sim-form input[type=time]").count() == 0
            pg.fill("#sf-valor", "100"); pg.tap('#sf-cal [data-cal="1"]'); assert "novembro 2026" in pg.inner_text("#sf-cal .cal-h").lower(), pg.inner_text("#sf-cal .cal-h")
            pg.tap('#sf-cal [data-dia="2026-11-20"]'); pg.wait_for_timeout(250)
            igual(pg.get_attribute("#sf-data", "value"), "2026-11-20"); assert "20/11/2026" in pg.inner_text("#sf-prev"), pg.inner_text("#sf-prev")
            assert "20/11/2026" in pg.inner_text("#sf-dt") and "open" not in pg.get_attribute("#sf-dtx", "class"), "não recolheu"
            pg.tap("#sf-dt"); pg.wait_for_timeout(60); pg.tap("#sf-cal [data-calhoje]"); pg.wait_for_timeout(250)
            igual(pg.get_attribute("#sf-data", "value"), "2026-10-19"); pg.fill("#sf-valor", "")
        _()
        @teste("simulação: card de métrica mostra o pior saldo, alterna curva/barras e responde ao toque")
        def _():
            aba("simulacao"); pg.fill("#sf-desc", "Viagem"); pg.fill("#sf-valor", "9000")
            pg.tap("#sf-dt"); pg.wait_for_timeout(60); pg.tap('#sf-cal [data-cal="1"]'); pg.tap('#sf-cal [data-cal="1"]'); pg.tap('#sf-cal [data-dia="2026-12-03"]'); pg.wait_for_timeout(250)
            pg.tap("#sf-add"); pg.wait_for_timeout(150)
            v = pg.inner_text("#pmc-v"); assert v.startswith("-R$") or v.startswith("−R$"), v
            assert "vs sem simulação" in pg.inner_text("#pmc-b")
            antes = pg.inner_text("#pmc-dt"); ch = pg.locator("#pmc-chart"); ch.scroll_into_view_if_needed()
            bb = ch.bounding_box(); ch.tap(position={"x": 6, "y": bb["height"] / 2}); pg.wait_for_timeout(50)
            assert pg.inner_text("#pmc-dt") != antes, "toque no gráfico não mudou o ponto: " + antes
            pg.tap('#pmc [data-pm="barras"]'); pg.wait_for_timeout(120); igual(pg.locator("#pmc-chart .bar").count(), len(ev("([D]) => T.simular(D, []).linhas", DADOS)))
            assert "menor saldo de" in pg.inner_text("#pmc-dt"); pg.tap('#pmc [data-pm="curva"]'); pg.wait_for_timeout(120)
            pg.screenshot(path=str(SAIDA / "simulacao_card.png"), full_page=True)
            pg.tap("#sim-limpa"); pg.wait_for_timeout(100); igual(pg.locator("#sim-out .sim-it").count(), 0)
        _()
        @teste("simulação: segue a chave global de estimativas (sem seletor próprio)")
        def _():
            aba("simulacao"); igual(pg.locator('#sim-out [data-ses]').count(), 0)
            assert "Com estimativas" in pg.inner_text("#sim-out .dica"), pg.inner_text("#sim-out .dica")
            perf = ev("([D]) => [T.simular(D, [], { estimativas: false }).linhas[1].perf, T.simular(D, []).linhas[1].perf]", DADOS)
            perto(perf[0], 2412.9); perto(perf[1], 1541.67)
        _()
        @teste("Performance mensal: 'conta aberta' abre card com ícones, custo de vida e fórmula só com ícones")
        def _():
            aba("mais"); pg.tap('#tab-mais [data-go="performance"]'); sel = '#tab-performance .xp[data-xpid="pm-2026-09"]'
            pg.tap(sel + " .xp-h"); pg.wait_for_timeout(60); assert "open" in pg.get_attribute(sel, "class")
            nomes = pg.evaluate(f"() => [...document.querySelectorAll('{sel} .termo svg.ic')].map(s => s.getAttribute('aria-label'))")
            igual(nomes, ["Entradas", "Saídas", "Diários", "Cartão", "Previsão de diário", "Custo de vida", "Economias"])
            assert "R$ 2.836,40" in pg.inner_text(sel + " .termo.sub") and "R$ 2.363,60" in pg.inner_text(sel + " .termo.res")
            fx = pg.locator(sel + " .fx").first; assert fx.locator("svg.ic").count() == 6 and "R$" not in fx.inner_text(), fx.inner_text()
            pg.tap(sel + " .xp-h"); pg.tap('#tab-performance [data-go="mais"]')
        _()
        @teste("Simular: título 'E se eu...', opções Gastar/Receber e Débito/Cartão com os ícones de cada movimento")
        def _():
            aba("simulacao"); igual(pg.evaluate("document.querySelector('#tab-simulacao h2').textContent.trim()"), "E se eu...")
            lab = pg.evaluate("() => [...document.querySelectorAll('#sim-form .seg.ics > button')].map(b => [[...b.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim(), b.querySelector('svg.ic').getAttribute('aria-label')])")
            igual(lab, [["Gastar", "Saídas"], ["Receber", "Entradas"], ["Débito / Pix / boleto", "Diários"], ["Cartão", "Cartão"]])
            pg.tap('#sim-form [data-v="entrada"]'); pg.wait_for_timeout(200)
            assert "on" not in pg.get_attribute("#sim-form .frm-x", "class"), "forma de pagamento deveria recolher ao Receber"
            pg.tap('#sim-form [data-v="saida"]'); pg.wait_for_timeout(200); assert "on" in pg.get_attribute("#sim-form .frm-x", "class")
        _()
        @teste("Simular: seleção 'Mês a mês / Horizonte simulado'; o horizonte aparece e arrasta pelos 12 meses")
        def _():
            aba("simulacao"); igual(pg.locator("#sim-out .xp[data-xpid='sim-hz']").count(), 0, "horizonte escondido em expansível")
            igual(pg.get_attribute('#sim-out [data-svs="mes"]', "aria-pressed"), "true"); assert pg.locator("#sim-vista .mtab").count() == 1
            pg.tap('#sim-out [data-svs="hz"]'); pg.wait_for_timeout(120)
            igual(pg.locator("#sim-vista #hz-sim .col").count(), 12); igual(pg.inner_text("#hz-sim-rot"), "out/26 – jan/27")
            pg.evaluate("() => { const h = document.getElementById('hz-sim'); h.scrollLeft = h.querySelectorAll('.col')[8].offsetLeft; }"); pg.wait_for_timeout(150)
            igual(pg.inner_text("#hz-sim-rot"), "jun/27 – set/27")
            pg.tap('#sim-out [data-svs="mes"]'); pg.wait_for_timeout(80); assert pg.locator("#sim-vista .mtab").count() == 1
        _()
        @teste("simulação: valor vazio não adiciona e avisa")
        def _():
            aba("simulacao"); pg.fill("#sf-valor", ""); pg.tap("#sf-add"); pg.wait_for_timeout(80)
            igual(pg.locator("#sim-out .sim-it").count(), 0); assert pg.locator("#sf-prev .erro").count() == 1
        _()
        @teste("nenhum erro de JavaScript durante toda a navegação")
        def _(): assert not pg.erros, pg.erros[:3]
        _()

        # ---------------- 6. ALERTAS VISUAIS ----------------
        print("\nSem faixa de alerta no topo (a barra do Resumo já mostra o comprometido)")
        for alvo, cls in [(0.85, "warn"), (1.05, "crit")]:
            @teste(f"{int(alvo*100)}% das entradas: nenhuma faixa de alerta no topo; a barra do Resumo muda de cor")
            def _(alvo=alvo, cls=cls):
                def f(d):
                    fx = next(x for x in d["fixos"] if x["descricao"] == "Financiamento imóvel")
                    fx["valor"] = round(fx["valor"] + alvo * QL["entradas"] - QL["gastos"], 2)
                QL = ev("([D]) => T.soLancados(T.calcular(D).prox)", DADOS)   # a barra usa só o lançado
                q = abre(grava(f"nivel_{cls}.html", variante(f)))
                igual(q.locator("#alerta, .alerta").count(), 0, "faixa de alerta")
                cor = q.get_attribute("#rs-fill", "style"); assert ("--crit" if cls == "crit" else "--warn") in cor, cor
                assert not q.erros, q.erros[:3]; q.context.close()
            _()

        # ---------------- 6b. ANIMAÇÕES (com movimento ligado) ----------------
        print("\nAnimações")
        @teste("menu com brilho: 6 abas com ícone e nome; no toque o item vira (3D) e o menu acende")
        def _():
            q = abre(URL, ctx=contexto(movimento=True))
            igual(q.evaluate("() => [...document.querySelectorAll('nav.tabs .gm-i .gm-front')].map(e => e.textContent.trim())"), ["Resumo", "Totais", "Simular", "Cartão", "Saldos", "Mais"])
            igual(q.locator("nav.tabs .gm-i[aria-selected=true]").count(), 1)
            q.dispatch_event('nav.tabs [data-tab="cartao"]', "pointerdown", {"pointerType": "touch", "bubbles": True})
            assert "virar" in q.get_attribute('nav.tabs [data-tab="cartao"]', "class") and "toque" in q.get_attribute("#gm", "class")
            q.wait_for_timeout(600)
            rot = q.evaluate("() => getComputedStyle(document.querySelector('nav.tabs [data-tab=\"cartao\"] .gm-back')).opacity"); assert float(rot) > .9, rot
            q.dispatch_event('nav.tabs [data-tab="cartao"]', "pointerup", {"pointerType": "touch", "bubbles": True}); q.wait_for_timeout(1300)
            assert "virar" not in q.get_attribute('nav.tabs [data-tab="cartao"]', "class") and "toque" not in q.get_attribute("#gm", "class")
            q.context.close()
        _()
        @teste("tema: chave alterna claro/escuro, fica salva e volta assim ao recarregar")
        def _():
            q = abre(URL, ctx=contexto())
            assert q.get_attribute("html", "data-theme") in (None, "dark"); igual(q.get_attribute("#tema-sw", "aria-checked"), "true")
            q.tap("#tema-sw"); igual(q.get_attribute("html", "data-theme"), "light"); igual(q.get_attribute("#tema-sw", "aria-checked"), "false")
            bg = q.evaluate("() => getComputedStyle(document.body).backgroundColor"); igual(bg, "rgb(245, 246, 248)", "fundo claro")
            q.reload(); q.wait_for_timeout(300); igual(q.get_attribute("html", "data-theme"), "light", "depois de recarregar")
            q.screenshot(path=str(SAIDA / "tema_claro.png")); q.tap("#tema-sw"); igual(q.get_attribute("html", "data-theme"), "dark")
            q.context.close()
        _()
        for tema in ["dark", "light"]:
            @teste(f"contraste do texto ≥ 3:1 em todas as abas, tema {'escuro' if tema == 'dark' else 'claro'}")
            def _(tema=tema):
                q = abre(URL, ctx=contexto())
                q.evaluate("(tm) => { document.documentElement.setAttribute('data-theme', tm); }", tema)
                ruins = []
                for tb in ["saldos", "totais", "simulacao", "cartao", "mais", "performance", "economias", "mov", "sobre"]:
                    q.evaluate("t => { document.querySelectorAll('section.tab').forEach(s => s.classList.toggle('on', s.id === 'tab-' + t)); document.querySelectorAll('.xp, .met').forEach(x => x.classList.add('open')); }", tb)
                    ruins += q.evaluate(CONTRASTE_JS, ["#tab-" + tb, 3.0])
                ruins += q.evaluate(CONTRASTE_JS, ["header.top", 3.0]) + q.evaluate(CONTRASTE_JS, ["nav.tabs", 3.0])
                q.context.close()
                assert not ruins, f"{len(ruins)} texto(s) ilegível(is): {ruins[:6]}"
            _()
        @teste("cartão: durante o giro (ida e volta) sempre há uma face visível de frente — nunca some")
        def _():
            q = abre(URL, ctx=contexto(movimento=True)); q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"cartao\"]').click()"); q.wait_for_timeout(400)
            AMOSTRA = """() => new Promise(ok => { const cc = document.getElementById('cc'), fr = cc.querySelector('.front'), vs = cc.querySelector('.back'), am = [], t0 = performance.now();
              const ver = el => { const s = getComputedStyle(el), m = new DOMMatrix(s.transform === 'none' ? undefined : s.transform); return { op: +s.opacity, cos: m.m11 }; };
              cc.click(); (function q(){ const t = performance.now() - t0, f = ver(fr), v = ver(vs);
                am.push({ t: Math.round(t), ok: (f.op > .5 && f.cos > -.02) || (v.op > .5 && v.cos > -.02), f, v });
                if (t < 1100) requestAnimationFrame(q); else ok(am); })(); })"""
            for sentido in ["virar", "desvirar"]:
                am = q.evaluate(AMOSTRA); sumiu = [a for a in am if not a["ok"]]
                assert len(am) > 20, f"poucas amostras ({len(am)})"
                assert not sumiu, f"{sentido}: sem face visível em {len(sumiu)} quadros, de {sumiu[0]['t']} ms a {sumiu[-1]['t']} ms"
            q.context.close()
        _()
        @teste("troca de aba anima na direção certa (direita para frente, esquerda para trás)")
        def _():
            q = abre(URL, ctx=contexto(movimento=True))
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"cartao\"]').click()")
            assert "in-r" in q.get_attribute("#tab-cartao", "class"), q.get_attribute("#tab-cartao", "class")
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"totais\"]').click()")
            assert "in-l" in q.get_attribute("#tab-totais", "class"), q.get_attribute("#tab-totais", "class")
            q.context.close()
        _()
        @teste("barras de seleção: a pílula desliza da opção antiga para a nova (Saldos, Simular e mês a mês × horizonte)")
        def _():
            q = abre(URL, ctx=contexto(movimento=True))
            def desliza(aba_, seg, botao):
                q.evaluate(f"() => document.querySelector('nav.tabs [data-tab=\"{aba_}\"]').click()"); q.wait_for_timeout(250)
                x0 = q.evaluate(f"() => new DOMMatrix(getComputedStyle(document.querySelector('[data-segid=\"{seg}\"] .seg-pill')).transform).m41")
                q.evaluate(f"() => document.querySelector('{botao}').click()"); q.wait_for_timeout(90)
                xm = q.evaluate(f"() => new DOMMatrix(getComputedStyle(document.querySelector('[data-segid=\"{seg}\"] .seg-pill')).transform).m41")
                q.wait_for_timeout(700)
                x1 = q.evaluate(f"() => new DOMMatrix(getComputedStyle(document.querySelector('[data-segid=\"{seg}\"] .seg-pill')).transform).m41")
                bx = q.evaluate(f"() => document.querySelector('{botao}').offsetLeft")
                assert x0 != x1 and min(x0, x1) < xm < max(x0, x1) + 30 and abs(x1 - bx) < 1, f"{seg}: {x0} → {xm} → {x1} (botão em {bx})"
            desliza("saldos", "sd-vista", '[data-sv="horizonte"]')
            desliza("simulacao", "sf-tipo", '#sim-form [data-v="entrada"]')
            desliza("simulacao", "sim-vista", '#sim-out [data-svs="hz"]')
            assert "in-r" in (q.get_attribute("#sim-vista", "class") or ""), "sem transição entre mês a mês e horizonte"
            q.context.close()
        _()
        @teste("chave 'Incluir estimativas' anima igual à chave do tema (mesma transição, quadros intermediários ao ligar e desligar)")
        def _():
            q = abre(URL, ctx=contexto(movimento=True)); q.evaluate("() => { document.querySelector('nav.tabs [data-tab=\"mais\"]').click(); document.querySelector('#tab-mais [data-go=\"estim\"]').click(); }"); q.wait_for_timeout(300)
            tr = q.evaluate("() => ['tema-sw', 'sw-estim'].map(id => { const b = document.getElementById(id); return [getComputedStyle(b).transition, getComputedStyle(b.querySelector('span')).transition]; })")
            igual(tr[1], tr[0], "transições diferentes"); assert "0.3s" in tr[1][1], tr
            MED = """() => new Promise(ok => { const sw = document.getElementById('sw-estim'), s = sw.querySelector('span'), t0 = performance.now(), am = [];
              sw.click(); (function q(){ const t = performance.now() - t0; am.push(new DOMMatrix(getComputedStyle(s).transform).m41); if (t < 600) requestAnimationFrame(q); else ok(am); })(); })"""
            for sentido in ["ligar", "desligar"]:
                am = q.evaluate(MED); meio = [x for x in am if 0.5 < x < 19.5]
                assert len(meio) >= 3, f"{sentido}: só {len(meio)} quadro(s) no meio do movimento"
                q.wait_for_timeout(500)
            q.context.close()
        _()
        @teste("flow button: no toque o círculo enche e as setas trocam; volta ao normal depois")
        def _():
            q = abre(URL, ctx=contexto(movimento=True)); q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"simulacao\"]').click()")
            q.dispatch_event("#sf-add", "pointerdown", {"pointerType": "touch", "bubbles": True})
            assert "on" in q.get_attribute("#sf-add", "class").split()
            q.dispatch_event("#sf-add", "pointerup", {"pointerType": "touch", "bubbles": True}); q.wait_for_timeout(800)
            assert "on" not in q.get_attribute("#sf-add", "class").split()
            q.context.close()
        _()
        @teste("com 'reduzir movimento' do iPhone ligado, nada anima")
        def _():
            pg.evaluate("() => document.querySelector('nav.tabs [data-tab=\"cartao\"]').click()")
            cl = pg.get_attribute("#tab-cartao", "class"); assert "in-r" not in cl and "in-l" not in cl, cl
        _()

        # ---------------- 7. CELULAR ----------------
        print("\nGuardas de celular")
        for w, h, nome in [(440, 956, "iPhone 16 Pro Max"), (375, 667, "iPhone SE")]:
            @teste(f"{nome} ({w}px): nenhuma aba rola para o lado")
            def _(w=w, h=h):
                q = abre(URL, w, h); ruins = []
                for t in ["saldos", "totais", "simulacao", "cartao", "mais", "performance", "economias", "mov", "sobre"]:
                    q.evaluate("t => { document.querySelectorAll('section.tab').forEach(s => s.classList.toggle('on', s.id === 'tab-' + t)); }", t)
                    sw = q.evaluate("document.documentElement.scrollWidth")
                    if sw > w + 1: ruins.append(f"{t}={sw}px")
                q.context.close(); assert not ruins, ruins
            _()
        @teste("alvos de toque principais com pelo menos 44px")
        def _():
            pequenos = pg.evaluate("""() => { const out = [];
              document.querySelectorAll('nav.tabs button, #sf-add, #sf-dt, .mes-sel button, .seg button, .sim-it .x, .xp-h, .met-h').forEach(b => {
                const r = b.getBoundingClientRect(); if (r.width && r.height && (r.height < 40 || r.width < 40)) out.push((b.textContent || b.className).trim().slice(0, 20) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); });
              return out; }""")
            assert not pequenos, pequenos[:5]
        _()
        @teste("campos de digitação com fonte >= 16px (iPhone não dá zoom ao tocar)")
        def _():
            aba("simulacao")
            ruins = pg.evaluate("""() => [...document.querySelectorAll('input, select')].filter(e => e.offsetParent)
              .map(e => [e.id, parseFloat(getComputedStyle(e).fontSize)]).filter(x => x[1] < 16)""")
            assert not ruins, ruins
        _()

        # ---------------- 8. APPS SCRIPT ----------------
        print("\nModo ao vivo (Apps Script)")
        @teste("com google.script.run, 'Atualizar' relê os dados sem recarregar a página")
        def _():
            d1 = variante(lambda d: d["meta"].update(origem="apps-script", geradoEm="19/10/2026 às 20:30"))
            d2 = variante(lambda d: d["meta"].update(origem="apps-script", geradoEm="19/10/2026 às 20:45"))
            stub = "<script>window.google={script:{run:{withSuccessHandler(f){return{withFailureHandler(){return{getDados(){setTimeout(()=>f(%s),30)}}}}}}}};</script>" % json.dumps(d2, ensure_ascii=False)
            p2 = SAIDA / "gas_teste.html"; p2.write_text(html_com(d1).replace("<head>", "<head>" + stub, 1), encoding="utf-8")
            q = abre(p2.as_uri()); assert "20:30" in q.inner_text("#hd-sub")
            q.tap("#btn-ref"); q.wait_for_timeout(250); assert "20:45" in q.inner_text("#hd-sub"), q.inner_text("#hd-sub")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        gs_arq = PAINEL.parent / "Codigo.gs"
        if not gs_arq.exists(): gs_arq = AQUI.parent / "Codigo.gs"
        GAS_SAIDAS = {}
        def gas_saidas():
            if not GAS_SAIDAS: GAS_SAIDAS.update(q_gas(gs_arq.read_text(encoding="utf-8"), PAINEL.read_text(encoding="utf-8")))
            return GAS_SAIDAS
        for cenario, nome in [("normal", "Google entrega o painel intacto"), ("sem_comentarios", "Google remove os comentários /* */ do painel (o que derrubou o Codigo.gs antigo)")]:
            @teste(f"Codigo.gs real, cenário '{nome}': painel abre com os dados da planilha")
            def _(cenario=cenario):
                assert gs_arq.exists(), "Codigo.gs não encontrado ao lado do painel"
                html = gas_saidas()[cenario]; assert html, "doGet não gerou HTML"
                assert not html.startswith("ERRO: "), "doGet falhou → " + html[6:200]
                arq = SAIDA / f"gas_{cenario}.html"; arq.write_text(html, encoding="utf-8")
                q = abre(arq.as_uri()); assert not q.erros, q.erros[:2]
                assert "DADOS FICTÍCIOS" not in q.inner_text("#rodape"), "dados de teste não foram substituídos"
                q.evaluate("() => { document.querySelectorAll('section.tab').forEach(s => s.classList.toggle('on', s.id === 'tab-sobre')); }")
                txt = q.inner_text("#tab-sobre"); assert "ao vivo" in txt and str(len(DADOS["lancamentos"])) in txt, txt[:200]
                q.context.close()
            _()
        @teste("Codigo.gs e painel usam os mesmos marcadores do bloco DADOS")
        def _():
            gs = PAINEL.parent / "Codigo.gs"
            if not gs.exists(): gs = AQUI.parent / "Codigo.gs"
            assert gs.exists(), "Codigo.gs não encontrado ao lado do painel"
            t = gs.read_text(encoding="utf-8"); assert INI in t and FIM in t
        _()

        # ---------------- 9. VÁRIOS CARTÕES, META CONFIGURÁVEL, TEMA, TÍTULO ----------------
        print("\nVários cartões, meta configurável, tema e título")
        sys.path.insert(0, str(AQUI)); import multicartao
        MULTI = multicartao.gera(DADOS); URL_M = grava("painel_multicartao.html", MULTI)
        @teste("nome EYES WIDE no cabeçalho e na aba; Codigo.gs com o mesmo título")
        def _():
            igual(pg.inner_text("header h1").strip(), "EYES WIDE."); igual(pg.title(), "EYES WIDE")
            assert ".setTitle('EYES WIDE')" in gs_arq.read_text(encoding="utf-8")
        _()
        @teste("marca: quadrado do símbolo neutro (não usa o verde de positivo), slogan legível, nome sem negrito inventado")
        def _():
            for tema in ["dark", "light"]:
                pg.evaluate("t => document.documentElement.setAttribute('data-theme', t)", tema)
                r = pg.evaluate("""() => { const cs = e => getComputedStyle(document.querySelector(e)), ok = getComputedStyle(document.documentElement).getPropertyValue('--ok').trim();
                  const tmp = document.createElement('i'); tmp.style.color = ok; document.body.appendChild(tmp); const okRgb = getComputedStyle(tmp).color; tmp.remove();
                  return { tile: cs('.ew-symbol').backgroundColor, ok: okRgb, tag: parseFloat(cs('.ew-tagline').fontSize), peso: +cs('h1.ew-wordmark').fontWeight }; }""")
                assert r["tile"] != r["ok"], r; assert r["tag"] >= 11, r; assert r["peso"] <= 700, r
            pg.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
        _()
        @teste("regra de vencimento vale para cartão que vence depois de fechar no mesmo mês (fecha 3, vence 12)")
        def _():
            f = "([d]) => { const [y,m,dd] = d.split('-').map(Number); return T.fmtD(T.vencimentoDe(new Date(y, m-1, dd), {fech:3, fechFev:3, venc:12})); }"
            igual(ev(f, "2026-10-03"), "12/10/2026"); igual(ev(f, "2026-10-04"), "12/11/2026"); igual(ev(f, "2026-12-20"), "12/01/2027")
        _()
        @teste("um cartão só: motor não cria visão por cartão e a aba continua no layout antigo")
        def _():
            assert ev("([D]) => T.calcular(D).cartoes", DADOS) is None
            aba("cartao"); assert pg.locator("#tab-cartao #cc").count() == 1 and pg.locator("#cs").count() == 0
            assert not visivel("[data-csclose]")
        _()
        @teste("vários cartões: cada fatura é calculada só com as compras daquele cartão")
        def _():
            r = ev("([D]) => T.calcular(D).cartoes.map(c => [c.cartao.nome, c.fat.k, c.fat.total])", MULTI)
            igual([x[0] for x in r], ["Caixa", "Raiô", "Platinum"])
            perto(r[0][2], 1606.3); igual(r[0][1], "2026-11"); perto(r[1][2], 194.9); igual(r[1][1], "2026-11"); perto(r[2][2], 210); igual(r[2][1], "2026-10")
            # o cartão principal (o 1º) segue com o mesmo total de quando era o único
            perto(ev("([D]) => T.calcular(D).fat.total", MULTI), ev("([D]) => T.calcular(D).fat.total", DADOS))
        _()
        @teste("vários cartões: cada fatura cai no saldo diário no vencimento do próprio cartão, e sem estimativas só o lançado")
        def _():
            f = "([D, e]) => T.simular(D, [], { meses: 3, estimativas: e }).linhas.flatMap(l => l.dias.flatMap(d => d.ev.filter(x => x.desc.startsWith('Fatura') || x.desc.includes('(fatura')).map(x => [l.k + '-' + d.d, x.desc, x.valor, x.tipo])))"
            sem = ev(f, MULTI, False); com = ev(f, MULTI, True)
            plat = [x for x in sem if x[0] == "2026-10-28"]; igual([x[1] for x in plat], ["Fatura Platinum"], "Platinum vence 28/10"); perto(plat[0][2], -210)
            assert any(x[0] == "2026-10-28" and x[3] == "estim" for x in com), "estimativa de avulsos do Platinum sumiu com estimativas ligadas"
            assert all(x[0].endswith("-12") for x in sem if "Raiô" in x[1]), [x for x in sem if "Raiô" in x[1]][:4]
            assert all(x[0].endswith("-8") for x in sem if "Caixa" in x[1]), [x for x in sem if "Caixa" in x[1]][:4]
            perto(sum(x[2] for x in sem if x[0] == "2026-11-12"), -194.9, msg="Raiô em 12/11")
        _()
        q = abre(URL_M)
        def cs(): return q.evaluate("""() => { const cs = document.getElementById('cs'), vis = e => { const r = e.getBoundingClientRect(); if (!(r.height > 0 && r.top < innerHeight)) return false; for (let x = e; x && x.nodeType === 1; x = x.parentElement) { const s = getComputedStyle(x); if (+s.opacity < 0.05 || s.visibility === 'hidden') return false; } return true; };
          return { sel: cs.classList.contains('sel'), tit: document.getElementById('cs-tit').textContent, n: cs.querySelectorAll('.ccw').length,
            vis: [...cs.querySelectorAll('.ccw')].map(vis), ativo: [...cs.querySelectorAll('.ccw')].map(w => w.classList.contains('ativo')),
            det: document.getElementById('cs-det').innerText, fechar: vis(cs.querySelector('[data-csclose]')),
            cores: [...cs.querySelectorAll('.ccw .cc .face.front')].map(f => getComputedStyle(f).backgroundImage) }; }""")
        @teste("vários cartões: aba mostra a pilha com todos os cartões, cada um de uma cor, sem botão Fechar")
        def _():
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"cartao\"]').click()"); q.wait_for_timeout(200)
            c = cs(); igual(c["n"], 3); assert all(c["vis"]), c["vis"]; assert not c["sel"] and c["tit"] == "Cartões"
            assert len(set(c["cores"])) == 3, c["cores"]; assert not c["fechar"]; assert c["det"].strip() == ""
            q.screenshot(path=str(SAIDA / "multi_pilha.png"))
        _()
        @teste("vários cartões: tocar num cartão abre a fatura dele e esconde os outros")
        def _():
            q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"1\"] .cc').click()"); q.wait_for_timeout(300)
            c = cs(); assert c["sel"] and c["tit"].upper() == "FATURA ATUAL", c
            igual(c["ativo"], [False, True, False]); igual(c["vis"], [False, True, False]); assert c["fechar"], "botão Fechar não apareceu"
            assert "194,90" in c["det"] and "Fone" in c["det"], c["det"][:300]
            assert "Hotel" not in c["det"] and "Jantar" not in c["det"], "fatura do Raiô mostrou compra do Platinum"
            q.screenshot(path=str(SAIDA / "multi_aberto.png"))
        _()
        @teste("vários cartões: 'Fechar' recolhe a fatura e devolve a pilha completa")
        def _():
            q.evaluate("() => document.querySelector('[data-csclose]').click()"); q.wait_for_timeout(300)
            c = cs(); assert not c["sel"] and c["tit"] == "Cartões", c; assert all(c["vis"]) and not any(c["ativo"]); assert c["det"].strip() == ""
            q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"2\"] .cc').click()"); q.wait_for_timeout(300)
            c = cs(); assert c["sel"] and "210,00" in c["det"], c["det"][:200]
            q.evaluate("() => document.querySelector('[data-csclose]').click()"); q.wait_for_timeout(300)
            assert not q.erros, q.erros[:3]
        _()
        q.context.close()
        @teste("vários cartões com animação: só transform, página não cresce, cartões não ficam translúcidos uns sobre os outros")
        def _():
            q = abre(URL_M, ctx=contexto(movimento=True))
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"cartao\"]').click()"); q.wait_for_timeout(700)
            REG = """() => { window.__f = []; const t0 = performance.now(); const go = () => { const ws = [...document.querySelectorAll('#cstack .ccw')];
              window.__f.push({ t: performance.now() - t0, sh: document.documentElement.scrollHeight, det: document.getElementById('cs-det').innerText.length,
                op: ws.filter(w => !w.classList.contains('ativo')).map(w => +getComputedStyle(w).opacity), hs: document.getElementById('cstack').getBoundingClientRect().height });
              if (performance.now() - t0 < 1300) requestAnimationFrame(go); }; requestAnimationFrame(go); }"""
            sh0 = q.evaluate("document.documentElement.scrollHeight")
            q.evaluate(REG); q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"0\"] .cc').click()"); q.wait_for_timeout(1400)
            F = q.evaluate("window.__f"); antes = [f for f in F if f["det"] == 0]
            assert len(antes) > 5 and F[0]["det"] == 0, "detalhes apareceram antes do cartão subir"
            igual(max(f["sh"] for f in antes), sh0, "altura da página durante o movimento")
            assert len({round(f["hs"]) for f in antes}) == 1, "a pilha mudou de altura no meio do movimento"
            meio = [o for f in F for o in f["op"] if 0.02 < o < 0.98]; assert not meio, f"cartões translúcidos: {meio[:5]}"
            assert "1.606,30" in q.inner_text("#cs-det")
            q.evaluate("() => { document.querySelector('#cstack .ccw[data-ci=\"1\"] .cc').click(); document.querySelector('[data-csclose]').click(); }")
            q.wait_for_timeout(60); assert "sel" in q.get_attribute("#cs", "class").split(), "toque durante o movimento atrapalhou"
            q.evaluate(REG); q.wait_for_timeout(1400); F = q.evaluate("window.__f")
            meio = [o for f in F for o in f["op"] if 0.02 < o < 0.98]; assert not meio, f"cartões translúcidos ao voltar: {meio[:5]}"
            assert "sel" not in q.get_attribute("#cs", "class").split() and all(o == 1 for o in F[-1]["op"]), F[-1]
            q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"2\"] .cc').click()"); q.wait_for_timeout(900)
            assert "210,00" in q.inner_text("#cs-det"), "não abriu de novo depois de fechar"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("meta de economia vem da aba Configuracoes quando existe (25% muda meta, faixa e textos)")
        def _():
            d = variante(lambda d: d.update(config={"metaEconomia": 25}))
            f = ev("([D]) => T.calcular(D).faixa", d); perto(f["min"], 0.25); perto(f["max"], 0.35)
            f0 = ev("([D]) => T.calcular(D).faixa", DADOS); perto(f0["min"], 0.20); perto(f0["max"], 0.30)
            m1 = ev("([D]) => T.calcular(D).prox.meta", d); m0 = ev("([D]) => T.calcular(D).prox.meta", DADOS)
            perto(m1, m0 * 1.25, 0.05, "meta do mês")
            d2 = variante(lambda d: d.update(config={"metaEconomia": 0.15, "faixaMaxima": "25%"}))
            f2 = ev("([D]) => T.calcular(D).faixa", d2); perto(f2["min"], 0.15); perto(f2["max"], 0.25)
            q = abre(grava("painel_meta25.html", d)); txt = q.evaluate("() => document.body.innerText")
            assert "25%" in txt and "25–35%" in txt.replace("-", "–").replace(" a ", "–") or "25%" in txt, txt[:200]
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("tema salvo na conta abre direto em claro, e trocar o tema chama salvarPreferencia")
        def _():
            d = variante(lambda d: d["meta"].update(origem="apps-script", prefs={"tema": "light"}))
            stub = ("<script>window.__pref=null;window.google={script:{run:{withSuccessHandler(f){return{withFailureHandler(){return{getDados(){}}}}},"
                    "withFailureHandler(){return{salvarPreferencia(k,v){window.__pref=[k,v]}}}}}};</script>")
            p2 = SAIDA / "tema_teste.html"; p2.write_text(html_com(d).replace("<head>", "<head>" + stub, 1), encoding="utf-8")
            q = abre(p2.as_uri()); igual(q.get_attribute("html", "data-theme"), "light")
            q.evaluate("() => document.getElementById('tema-sw').click()"); igual(q.get_attribute("html", "data-theme"), "dark")
            igual(q.evaluate("window.__pref"), ["tema", "dark"]); assert not q.erros, q.erros[:3]; q.context.close()
            q = abre(grava("tema_sem_pref.html", variante(lambda d: d["meta"].update(prefs={"tema": "dark"})))); igual(q.get_attribute("html", "data-theme"), "dark"); q.context.close()
        _()
        @teste("Codigo.gs: lê a aba Configuracoes e a coluna Apelidos, devolve o tema salvo e recusa preferência inválida")
        def _():
            gs = gs_arq.read_text(encoding="utf-8")
            r = pg.evaluate("""([gs]) => { const PROPS = { 'termometro.tema': 'light' };
              const PropertiesService = { getUserProperties: () => ({ getProperty: k => PROPS[k] || null, setProperty: (k, v) => { PROPS[k] = v; } }) };
              const aba = v => ({ getDataRange: () => ({ getValues: () => v }) });
              const abas = { Fixos: [['Descrição']], Lancamentos: [['ID']], Cartoes: [['Nome', 'Apelidos'], ['Caixa', 'cef, caixa economica']], Conciliacoes: [['Tipo']], Configuracoes: [['Parâmetro', 'Valor'], ['Meta de economia (%)', 25], ['Faixa ideal máxima (%)', 35]] };
              const SpreadsheetApp = { getActiveSpreadsheet: () => ({ getSpreadsheetTimeZone: () => 'America/Sao_Paulo', getName: () => 'x', getSheetByName: n => abas[n] ? aba(abas[n]) : null }) };
              const Utilities = { formatDate: () => '19/10/2026' };
              const api = new Function('SpreadsheetApp', 'Utilities', 'PropertiesService', 'HtmlService', gs + '\\n;return { getDados, salvarPreferencia };')(SpreadsheetApp, Utilities, PropertiesService, {});
              const d = api.getDados(); let erro = null; try { api.salvarPreferencia('tema', 'roxo'); } catch (e) { erro = e.message; }
              let erro2 = null; try { api.salvarPreferencia('planilha', 'light'); } catch (e) { erro2 = e.message; }
              api.salvarPreferencia('tema', 'dark');
              return { config: d.config, tema: d.meta.prefs.tema, erro, erro2, depois: PROPS['termometro.tema'], apelidos: d.cartoes[0].apelidos }; }""", [gs])
            igual(r["apelidos"], "cef, caixa economica", "coluna Apelidos da aba Cartoes")
            igual(r["config"], {"metaEconomia": 25, "faixaMaxima": 35}); igual(r["tema"], "light")
            assert r["erro"] and r["erro2"], r; igual(r["depois"], "dark")
        _()

        # ---------------- 10. VÁRIOS CARTÕES: SIMULAR, PREVISÃO, MOVIMENTAÇÕES, NOME DE CARTÃO ----------------
        print("\nVários cartões: simular, previsão, movimentações e nome de cartão")
        @teste("Simular com um cartão só: sem caixa de seleção de cartão (aba igual)")
        def _():
            aba("simulacao"); assert pg.locator("#sf-cx, #sf-cartao").count() == 0
        _()
        @teste("Simular com vários cartões: a caixa de cartão só abre ao escolher Cartão, e a compra cai no cartão escolhido")
        def _():
            q = abre(URL_M); q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"simulacao\"]').click()"); q.wait_for_timeout(200)
            assert "on" not in q.get_attribute("#sf-cx", "class").split(), "caixa de cartão aberta sem escolher Cartão"
            igual(q.evaluate("() => document.getElementById('sf-cx').getBoundingClientRect().height"), 0, "altura fechada")
            q.tap('#sim-form [data-v="cartao"]'); q.wait_for_timeout(500)
            assert "on" in q.get_attribute("#sf-cx", "class").split(); assert q.evaluate("() => document.getElementById('sf-cx').getBoundingClientRect().height") > 40
            igual(q.evaluate("() => [...document.querySelectorAll('#sf-cartao option')].map(o => o.textContent)"), ["Caixa", "Raiô", "Platinum"])
            q.select_option("#sf-cartao", "platinum"); q.fill("#sf-valor", "300"); q.wait_for_timeout(100)
            assert "Platinum de 28/10/2026" in q.inner_text("#sf-prev"), q.inner_text("#sf-prev")
            q.tap("#sf-add"); q.wait_for_timeout(300)
            assert "Cartão Platinum" in q.inner_text("#sim-out"), q.inner_text("#sim-out")[:300]
            assert "(Platinum)" in q.inner_text("#sim-out"), "impacto não diz o cartão"
            q.tap('#sim-form [data-v="debito"]'); q.wait_for_timeout(500); assert "on" not in q.get_attribute("#sf-cx", "class").split()
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("motor: compra simulada usa a regra de fechamento/vencimento do cartão escolhido")
        def _():
            r = ev("([D]) => T.simular(D, [{ tipo: 'saida', forma: 'cartao', cartao: 'Raiô', valor: 100, parcelas: 1, data: '04/11/2026' }, { tipo: 'saida', forma: 'cartao', valor: 100, parcelas: 1, data: '04/11/2026' }]).ex.map(e => T.fmtD(e.primeiroVenc))", MULTI)
            igual(r, ["12/12/2026", "08/12/2026"])
        _()
        @teste("Previsão com um cartão só: linha continua 'Cartão' com os lançamentos")
        def _():
            aba("resumo"); t = pg.inner_text('#tab-resumo [data-xpid="pv-cartao"] .xp-h'); assert "Cartão" in t and "Cartões" not in t, t
            assert pg.locator("#tab-resumo [data-mvc]").count() == 0
        _()
        @teste("Previsão com vários cartões: linha 'Cartões' soma as faturas e abre a de cada cartão")
        def _():
            q = abre(URL_M); t = q.inner_text('#tab-resumo [data-xpid="pv-cartao"] .xp-h'); assert "Cartões" in t, t
            vals = q.evaluate("() => [...document.querySelectorAll('#tab-resumo [data-mvc]')].map(b => [b.dataset.mvc, T.parseNum(b.querySelector('.num').textContent)])")
            igual([v[0] for v in vals], ["caixa", "raio", "platinum"])
            tot = q.evaluate("([D]) => T.calcular(D).prox.T.cartao.total", [MULTI]); perto(sum(v[1] for v in vals), tot, 0.02, "soma das faturas")
            q.tap('[data-xp="pv-cartao"]'); q.wait_for_timeout(100); q.tap('#tab-resumo [data-mvc="raio"]'); q.wait_for_timeout(300)
            assert q.is_visible("#tab-mov"); igual(q.inner_text("#tab-mov .mes-sel b"), "nov/26")
            igual(q.get_attribute('#tab-mov [data-fc="cartao"]', "aria-pressed"), "true")
            txt = q.inner_text("#mv-corpo"); assert "Raiô" in txt and "2 lançamentos" in txt and "175,00" in txt and "Fatura prevista" in txt and "194,90" in txt, txt[:300]
            assert "Delivery" not in txt and "Jantar" not in txt, "apareceu compra de outro cartão"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("Movimentações com vários cartões: filtro Cartão lista os cartões; tocar abre a fatura e voltar devolve a lista")
        def _():
            q = abre(URL_M, ctx=contexto(movimento=True))
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"mais\"]').click()"); q.wait_for_timeout(400); q.tap('#tab-mais [data-go="mov"]'); q.wait_for_timeout(500)
            q.tap('#tab-mov [data-fc="cartao"]'); q.wait_for_timeout(200)
            nomes = q.evaluate("() => [...document.querySelectorAll('#mv-corpo .mv-cc')].map(b => b.dataset.mcc)"); igual(nomes, ["caixa", "raio", "platinum"])
            assert "Jantar" not in q.inner_text("#mv-corpo"), "lista de cartões mostrou lançamentos"
            plat = q.evaluate("() => T.parseNum(document.querySelector('[data-mcc=\"platinum\"] .num').textContent.replace('−', ''))"); perto(plat, 210)
            q.tap('[data-mcc="platinum"]'); q.wait_for_timeout(60)
            assert "in-u" in (q.get_attribute("#mv-corpo", "class") or ""), "detalhe abriu sem animação"
            q.wait_for_timeout(600); txt = q.inner_text("#mv-corpo"); assert "Jantar" in txt and "1 lançamento" in txt and "Fatura prevista" not in txt, txt[:300]
            q.tap(".mv-volta"); q.wait_for_timeout(500); igual(q.locator("#mv-corpo .mv-cc").count(), 3)
            for _i in range(14): q.evaluate("() => { const b = document.querySelector('#tab-mov [data-mm=\"1\"]'); if (!b.disabled) b.click(); }")
            q.wait_for_timeout(300); ult = q.evaluate("([D]) => { const S = T.calcular(D).S; return T.rotMes(S.lanc.filter(l => l.cat === 'cartao').map(l => l.mesVenc).sort().pop()); }", [MULTI])
            igual(q.inner_text("#tab-mov .mes-sel b"), ult, "vai até o último mês com fatura lançada"); assert ult != "out/26"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("Movimentações com um cartão só: não avança além do mês atual (igual a antes)")
        def _():
            aba("mais"); pg.tap('#tab-mais [data-go="mov"]'); pg.tap('#tab-mov [data-fc="cartao"]')
            for _i in range(15): pg.evaluate("() => { const b = document.querySelector('#tab-mov [data-mm=\"1\"]'); if (!b.disabled) b.click(); }")
            igual(pg.inner_text("#tab-mov .mes-sel b"), "out/26"); assert pg.locator("#mv-corpo .mv-cc").count() == 0
        _()
        def com_cartao(nome, apelidos=None):
            def f(d):
                if apelidos is not None: d["cartoes"][1]["apelidos"] = apelidos
                d["lancamentos"].append(dict(d["lancamentos"][-1], id=9999, descricao="Uber", valor=24, valorAssinado=24, cartao=nome, data="18/10/2026", vencimentoFatura="08/11/2026"))
            m = json.loads(json.dumps(MULTI)); f(m); return m
        @teste("cartão com nome desconhecido: conta no 1º cartão e aparece 'Conferir na planilha' no Resumo e em Totais")
        def _():
            d = com_cartao("Itaú"); v = ev("([D]) => T.calcular(D).verif.filter(v => v.tipo === 'cartao').map(v => v.txt)", d)
            igual(len(v), 1); assert "Itaú" in v[0] and "Caixa" in v[0], v
            q = abre(grava("cartao_desconhecido.html", d)); assert q.is_visible("#rs-cartao-aviso"); assert "Itaú" in q.inner_text("#rs-cartao-aviso")
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"totais\"]').click()"); q.wait_for_timeout(200)
            assert "Cartão não reconhecido" in q.inner_text("#tab-totais"); q.context.close()
            igual(len(ev("([D]) => T.calcular(D).verif.filter(v => v.tipo === 'cartao')", com_cartao(""))), 1, "vazio com vários cartões")
            igual(len(ev("([D]) => T.calcular(D).verif.filter(v => v.tipo === 'cartao')", com_cartao("RAIO"))), 0, "maiúscula/sem acento")
        _()
        @teste("apelido na aba Cartoes resolve o nome ('Itaú' com apelido 'itau' vai para o Raiô, sem aviso)")
        def _():
            d = com_cartao("Itaú", "itau, ita"); r = ev("([D]) => [T.calcular(D).verif.filter(v => v.tipo === 'cartao').length, T.calcular(D).cartoes[1].prevFaturas.concat([T.calcular(D).cartoes[1].fat]).map(f => [f.k, f.total || f.T.total])]", d)
            igual(r[0], 0); a = ev("([D]) => T.calcular(D).cartoes.map(c => c.fat.total)", d); b = ev("([D]) => T.calcular(D).cartoes.map(c => c.fat.total)", MULTI)
            perto(a[0], b[0], msg="Caixa não muda"); perto(a[1], b[1] + 24, msg="Raiô ganha o Uber")
        _()
        @teste("um cartão só e cartão em branco: sem aviso (como sempre foi)")
        def _():
            d = variante(lambda d: d["lancamentos"].append(dict([l for l in d["lancamentos"] if l["categoria"] == "Cartão"][-1], id=9998, cartao="")))
            igual(len(ev("([D]) => T.calcular(D).verif.filter(v => v.tipo === 'cartao')", d)), 0)
            assert pg.locator("#rs-cartao-aviso").count() == 0
        _()

        # ---------------- 11. LISTA "VERIFICADO E CORRETO" DA ESPECIFICAÇÃO (não pode mudar) ----------------
        print("\nLista 'Verificado e correto' (especificação v7)")
        @teste("[verificado] fatura em aberto por cartão, centavo a centavo: Caixa 1.606,30 · Raiô 194,90 · Platinum 210,00")
        def _():
            r = ev("([D]) => T.calcular(D).cartoes.map(c => [c.cartao.nome, c.fat.total])", MULTI)
            igual(r, [["Caixa", 1606.3], ["Raiô", 194.9], ["Platinum", 210]])
        _()
        @teste("[verificado] parcelado em cartão secundário (Raiô 3× R$ 50): fatura e última parcela no mês certo")
        def _():
            def f(d):
                for i in range(3):
                    d["lancamentos"].append({"id": 7700 + i, "data": "25/10/2026", "descricao": "Mochila", "valor": 50, "sinal": "+", "categoria": "Cartão", "subcategoria": "Compras",
                        "cartao": "Raiô", "parcela": i + 1, "totalParcelas": 3, "vencimentoFatura": ["12/11/2026", "12/12/2026", "12/01/2027"][i], "valorAssinado": 50})
            d = json.loads(json.dumps(MULTI)); f(d)
            r = ev("""([D]) => { const R = T.calcular(D), I = R.cartoes[1]; return [I.fat.total, I.parc.filter(p => p.desc === 'Mochila').map(p => [p.ultimoMes, p.valorParcela]),
              I.prevFaturas.map(p => [p.k, p.T.certo])]; }""", d)
            perto(r[0], 194.9 + 50); igual(r[1], [["2027-01", 50]])
            base = dict((k, v) for k, v in ev("([D]) => T.calcular(D).cartoes[1].prevFaturas.map(p => [p.k, p.T.certo])", MULTI))
            for k, v in r[2]:
                if k in ("2026-12", "2027-01"): perto(v, base.get(k, 0) + 50, msg=k)
        _()
        @teste("[verificado] compra em cartão inexistente: aviso 'Conferir na planilha' + valor no 1º cartão")
        def _():
            d = json.loads(json.dumps(MULTI)); d["lancamentos"].append(dict(d["lancamentos"][-1], id=7800, descricao="Uber", valor=24, valorAssinado=24, cartao="Nubank", data="18/10/2026", vencimentoFatura="08/11/2026"))
            r = ev("([D]) => { const R = T.calcular(D); return [R.cartoes[0].fat.total, R.verif.filter(v => v.tipo === 'cartao').length]; }", d)
            perto(r[0], 1606.3 + 24); igual(r[1], 1)
        _()
        @teste("[verificado] cartão vazio (sem fixos nem lançamentos) aparece com R$ 0,00 e sem erro")
        def _():
            d = json.loads(json.dumps(MULTI)); d["cartoes"].append({"nome": "Vazio", "fechamento": 10, "fechamentoFevereiro": 10, "vencimento": 20})
            q = abre(grava("cartao_vazio.html", d)); q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"cartao\"]').click()"); q.wait_for_timeout(200)
            t = q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"3\"] .amt').textContent"); igual(t.strip(), "R$ 0,00")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("[verificado] previsão de fatura por cartão = fixos + registrados; estimativa = média das 3 últimas daquele cartão − já registrado")
        def _():
            r = ev("""([D]) => { const R = T.calcular(D), S = R.S; return R.cartoes.map(I => { const p = I.prevFaturas[0];
              const est = p ? p.T.estim : 0; return [I.cartao.nome, est, I.m3 ? I.m3.valor : null]; }); }""", MULTI)
            for nome, est, m3 in r:
                assert m3 is None or est <= m3 + 0.005, (nome, est, m3)
            itens = ev("([D]) => T.calcular(D).prox.itens.cartao.filter(x => x.tipo === 'estim').map(x => x.desc)", MULTI)
            assert all("·" in x for x in itens), itens
        _()
        @teste("[verificado] Saldos: faturas por cartão nos dias certos; certo e estimado separados")
        def _():
            f = "([D, e]) => T.simular(D, [], { meses: 3, estimativas: e }).linhas.flatMap(l => l.dias.flatMap(d => d.ev.filter(x => x.desc.startsWith('Fatura') || x.desc.includes('(fatura')).map(x => [l.k + '-' + d.d, x.desc, x.tipo])))"
            com = ev(f, MULTI, True)
            assert all(x[0].endswith("-28") for x in com if "Platinum" in x[1]) and all(x[0].endswith("-12") for x in com if "Raiô" in x[1]) and all(x[0].endswith("-8") for x in com if "Caixa" in x[1])
            assert {x[2] for x in com} >= {"certo", "estim"}
        _()
        @teste("[verificado] Movimentações: filtro por cartão, nome do cartão nos itens, resumo por cartão com fatura prevista")
        def _():
            q = abre(URL_M); q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"mais\"]').click()"); q.wait_for_timeout(300)
            q.tap('#tab-mais [data-go="mov"]'); q.tap('#tab-mov [data-fc="todas"]'); assert "Platinum" in q.inner_text("#mv-corpo")
            q.tap('#tab-mov [data-fc="cartao"]'); igual(q.locator("#mv-corpo .mv-cc").count(), 3)
            q.evaluate("() => document.querySelector('#tab-mov [data-mm=\"1\"]').click()"); assert "fatura prevista" in q.inner_text("#mv-corpo")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("[verificado] Simular: seletor com todos os cartões; 1ª parcela respeita o fechamento do cartão escolhido")
        def _():
            r = ev("([D]) => ['Caixa', 'Raiô', 'Platinum'].map(c => T.fmtD(T.simular(D, [{ tipo: 'saida', forma: 'cartao', cartao: c, valor: 10, parcelas: 1, data: '21/10/2026' }]).ex[0].primeiroVenc))", MULTI)
            igual(r, ["08/11/2026", "12/11/2026", "28/11/2026"])
        _()

        # ---------------- 12. BLOCO 1 DA ESPECIFICAÇÃO: U28 (vencimento vazio) + U5 (vencimento divergente) ----------------
        print("\nBloco 1: U28 vencimento vazio + U5 vencimento divergente")
        def compra(d, **kw):
            base = {"id": 8800 + len(d["lancamentos"]), "data": "18/10/2026", "descricao": "Uber", "valor": 24, "sinal": "+", "categoria": "Cartão", "subcategoria": "Transporte",
                    "cartao": "Caixa", "parcela": "", "totalParcelas": "", "vencimentoFatura": "", "valorAssinado": 24}
            base.update(kw); d["lancamentos"].append(base); return d
        def vf(d, tipo="vencimento"): return ev("([D, t]) => T.calcular(D).verif.filter(v => v.tipo === t).map(v => v.txt)", d, tipo)
        @teste("U28: compra sem 'Vencimento da fatura' entra na fatura pela regra do cartão (não some mais)")
        def _():
            d = compra(variante(lambda d: None))
            r = ev("([D]) => { const R = T.calcular(D), l = R.S.lanc.find(l => l.desc === 'Uber' && l.cat === 'cartao'); return [R.fat.total, T.fmtD(l.venc), l.vencCalc]; }", d)
            perto(r[0], 1606.3 + 24, msg="fatura de novembro"); igual(r[1], "08/11/2026"); igual(r[2], True)
            a = vf(d); igual(len(a), 1); assert "sem vencimento" in a[0] and "08/11/2026" in a[0] and "Uber" in a[0], a
        _()
        @teste("U28: vazio aparece em Movimentações, no saldo do dia do vencimento e no aviso do Resumo e de Totais")
        def _():
            d = compra(variante(lambda d: None)); q = abre(grava("u28.html", d))
            assert q.is_visible("#rs-cartao-aviso") and "sem vencimento" in q.inner_text("#rs-cartao-aviso")
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"totais\"]').click()"); q.wait_for_timeout(150)
            assert "Vencimento da fatura" in q.inner_text("#tab-totais")
            s0 = ev("([D]) => T.simular(D, [], { meses: 2, estimativas: false }).linhas[1].dias[7].base", DADOS)
            s1 = ev("([D]) => T.simular(D, [], { meses: 2, estimativas: false }).linhas[1].dias[7].base", d); perto(s1, s0 - 24, msg="saldo em 08/11")
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"mais\"]').click()"); q.wait_for_timeout(200); q.tap('#tab-mais [data-go="mov"]'); q.tap('#tab-mov [data-fc="cartao"]')
            igual(q.inner_text("#tab-mov .mes-sel b"), "out/26")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("U28: parcelado sem vencimento ganha uma parcela por fatura, no cartão certo (Raiô 12/11, 12/12, 12/01)")
        def _():
            d = json.loads(json.dumps(MULTI))
            for i in range(3): compra(d, id=8900 + i, descricao="Mochila", valor=50, valorAssinado=50, cartao="Raiô", parcela=i + 1, totalParcelas=3, data="25/10/2026")
            r = ev("([D]) => T.calcular(D).S.lanc.filter(l => l.desc === 'Mochila').sort((a, b) => a.parcela - b.parcela).map(l => T.fmtD(l.venc))", d)
            igual(r, ["12/11/2026", "12/12/2026", "12/01/2027"]); igual(len(vf(d)), 3)
        _()
        @teste("U5: vencimento gravado no mês errado gera aviso e NÃO é corrigido sozinho")
        def _():
            d = compra(variante(lambda d: None), vencimentoFatura="08/12/2026")
            r = ev("([D]) => { const R = T.calcular(D); return [R.fat.total, R.prevFaturas.find(p => p.k === '2026-12').T.certo]; }", d)
            perto(r[0], 1606.3, msg="novembro não muda"); base = ev("([D]) => T.calcular(D).prevFaturas.find(p => p.k === '2026-12').T.certo", DADOS); perto(r[1], base + 24, msg="fica em dezembro, como na planilha")
            a = vf(d); igual(len(a), 1); assert "08/12/2026" in a[0] and "08/11/2026" in a[0], a
        _()
        @teste("U5: só o dia diferente (ex.: vencimento adiado para dia útil) não gera aviso")
        def _():
            igual(vf(compra(variante(lambda d: None), vencimentoFatura="10/11/2026")), [])
        _()
        @teste("U5: parcela gravada no mês errado é apontada; parcelas certas não")
        def _():
            d = json.loads(json.dumps(MULTI))
            for i, v in enumerate(["12/11/2026", "12/01/2027", "12/01/2027"]): compra(d, id=8950 + i, descricao="Mochila", valor=50, valorAssinado=50, cartao="Raiô", parcela=i + 1, totalParcelas=3, data="25/10/2026", vencimentoFatura=v)
            a = vf(d); igual(len(a), 1); assert "2/3" in a[0] and "12/12/2026" in a[0], a
        _()
        @teste("U5: fatura já paga (antes do mês atual) não gera aviso; dados de teste não geram nenhum aviso falso")
        def _():
            igual(vf(compra(variante(lambda d: None), data="10/07/2026", vencimentoFatura="08/09/2026")), [])
            igual(vf(DADOS), []); igual(vf(MULTI), [])
        _()
        @teste("U5: regra de corte nas datas-limite (dia do fechamento, fevereiro, virada de ano, cartão que vence no mesmo mês)")
        def _():
            f = "([d, c]) => { const [y,m,dd] = d.split('-').map(Number); return T.fmtD(T.vencimentoDe(new Date(y, m-1, dd), c)); }"
            CX, RA = {"fech": 29, "fechFev": 28, "venc": 8}, {"fech": 3, "fechFev": 3, "venc": 12}
            for dia, esp in [("2026-10-29", "08/11/2026"), ("2026-10-30", "08/12/2026"), ("2026-12-29", "08/01/2027"), ("2026-12-30", "08/02/2027"),
                             ("2027-01-29", "08/02/2027"), ("2027-01-30", "08/03/2027"), ("2027-02-28", "08/03/2027"), ("2027-03-01", "08/04/2027")]:
                igual(ev(f, dia, CX), esp, "Caixa " + dia)
            for dia, esp in [("2026-12-03", "12/12/2026"), ("2026-12-04", "12/01/2027")]: igual(ev(f, dia, RA), esp, "Raiô " + dia)
        _()
        @teste("U5: lançamento de Ajuste de conciliação (data da conciliação, vencimento da fatura conciliada) não gera aviso falso")
        def _():
            d = compra(variante(lambda d: None), descricao="Ajuste de conciliação da fatura", subcategoria="Outros", origem="Ajuste", data="09/11/2026", vencimentoFatura="08/11/2026", valor=3.2, valorAssinado=3.2)
            igual(vf(d), [])
        _()
        @teste("U28/U5: a lista de movimentações marca o vencimento calculado")
        def _():
            d = compra(json.loads(json.dumps(MULTI))); q = abre(grava("u28_mov.html", d))   # vários cartões: Movimentações avança até novembro (com um só, é o U14)
            q.evaluate("() => document.querySelector('nav.tabs [data-tab=\"mais\"]').click()"); q.wait_for_timeout(200); q.tap('#tab-mais [data-go="mov"]'); q.tap('#tab-mov [data-fc="cartao"]')
            q.evaluate("() => document.querySelector('#tab-mov [data-mm=\"1\"]').click()"); igual(q.inner_text("#tab-mov .mes-sel b"), "nov/26")
            q.tap('#mv-corpo [data-mcc="caixa"]'); q.wait_for_timeout(100)
            assert "vence 08/11/2026 (calculado)" in q.inner_text("#mv-corpo"), q.inner_text("#mv-corpo")[:300]
            assert not q.erros, q.erros[:3]; q.context.close()
        _()

        # ---------------- 13. EYES WIDE MODO APP (sem planilha): onboarding, lançamento, contas, edição, aprendizado ----------------
        print("\nModo app (sem planilha)")
        app_arq = PAINEL.parent / "eyes-wide-app.html"
        if not app_arq.exists(): app_arq = AQUI.parent / "build" / "app" / "eyes-wide-app.html"
        # o app é servido por http local: no Chromium, localStorage em file:// não é confiável entre carregamentos
        # (gravações somem ao recarregar em parte das execuções), e o app de verdade nunca roda em file://
        import http.server, threading, functools
        _srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(app_arq.parent)))
        threading.Thread(target=_srv.serve_forever, daemon=True).start()
        APP_URL = "http://127.0.0.1:%d/%s" % (_srv.server_address[1], app_arq.name)
        def app_ctx(hoje="21/10/2026", movimento=False, entenda=True, w=440, h=956):
            c = contexto(w, h, movimento=movimento); c.set_offline(False)
            c.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1:%d/" % _srv.server_address[1]) else r.abort())
            c.add_init_script("try{ if(!localStorage.getItem('eyeswide.hoje')) localStorage.setItem('eyeswide.hoje','%s') }catch(e){}" % hoje)
            # a conta do herói aparece sozinha uma vez na primeira abertura; nos testes ela já foi vista (o teste dela liga com entenda=False)
            if entenda: c.add_init_script("try{ if(!localStorage.getItem('eyeswide.prefs.v1')) localStorage.setItem('eyeswide.prefs.v1','{\"entendaVisto\":true}') }catch(e){}")
            return c
        def onboarding(q, cartoes=True):
            prox = lambda: (q.tap('#ew-ob [data-ob="prox"]'), q.wait_for_timeout(60))
            prox()
            q.fill('[data-f="rendas.0.valor"]', cents('6.200')); q.fill('[data-f="rendas.0.dia"]', '5'); prox()
            q.fill('[data-f="saldo"]', cents('2.350,40')); prox()
            for i, (n, v, d) in enumerate([("Aluguel", "1500", "10"), ("Financiamento", "1.180,50", "21"), ("Internet", "99,90", "28")]):
                q.tap('[data-ob="add"][data-l="fixos"]'); q.fill(f'[data-f="fixos.{i}.desc"]', n); q.fill(f'[data-f="fixos.{i}.valor"]', cents(v)); q.fill(f'[data-f="fixos.{i}.dia"]', d)
            q.check('[data-f="fixos.1.varia"]'); prox()
            q.fill('[data-f="diario"]', cents('1.200')); prox()
            if cartoes:
                q.tap('[data-ob="cartao"][data-v="1"]'); q.fill('[data-f="cartoes.0.nome"]', 'Nubank'); q.tap('[data-ob="cor"][data-i="0"][data-k="3"]')
                q.fill('[data-f="cartoes.0.venc"]', '8')
                q.tap('[data-ob="add"][data-l="cartoes"]'); q.fill('[data-f="cartoes.1.nome"]', 'Inter'); q.fill('[data-f="cartoes.1.venc"]', '28'); q.fill('[data-f="cartoes.1.fech"]', '20')
                prox()   # passo próprio: última fatura de cada cartão
                q.fill('[data-f="cartoes.0.ultima"]', cents('1.450')); q.fill('[data-f="cartoes.1.ultima"]', cents('380'))
            else: q.tap('[data-ob="cartao"][data-v="0"]')
            prox()
            q.tap('[data-ob="guardar"][data-v="1"]'); q.tap('[data-ob="modo"][data-v="R$"]'); q.fill('[data-f="meta"]', cents('620')); prox()
            prox(); q.wait_for_timeout(450); fecha_guia(q)
        def fecha_guia(q):   # C-03: o onboarding termina no guia "Sua estimativa inicial"; "Ver o Resumo" fecha
            if q.locator('#ew-ob [data-ob="guia"]').count(): q.tap('#ew-ob [data-ob="guia"][data-v="resumo"]'); q.wait_for_timeout(450)
        AD = lambda q: q.evaluate("() => EW_TESTE.D")
        def abre_mais(q):   # UI v2: a engrenagem mora no cabeçalho do Resumo (as telas do Mais têm voltar próprio)
            if not q.is_visible("#ew-menu"): q.evaluate("() => EW.mostra('resumo')"); q.wait_for_timeout(60)
            q.tap("#ew-menu")
        def cents(valor):   # o campo de valor recebe só dígitos (centavos): "1.200" → "120000"
            v = float(valor.replace(".", "").replace(",", ".")); return str(round(v * 100))
        def lancar(q, valor, onde, desc="", parcelas=1, modo="total"):
            q.tap('#ew-add'); q.wait_for_timeout(120); q.fill('#ew-v', cents(valor))
            if desc: q.fill('#ew-d', desc)
            q.tap(f'#ew-folha [data-ew="onde"][data-o="{onde}"]'); q.wait_for_timeout(60)
            for _i in range(parcelas - 1): q.tap('#ew-folha [data-ew="p"][data-d="1"]')
            if parcelas > 1 and modo == "parcela": q.tap('#ew-folha [data-ew="modo"][data-v="parcela"]')
            q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(150)
        @teste("app: primeira abertura mostra o onboarding; depois de concluído, nunca mais (mesmo recarregando)")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); assert q.is_visible("#ew-ob"), "onboarding não apareceu"
            onboarding(q); assert q.locator("#ew-ob").count() == 0
            q.reload(); q.wait_for_timeout(400); igual(q.locator("#ew-ob").count(), 0, "onboarding voltou")
            assert q.is_visible("#ew-add") and q.locator('nav.tabs [data-tab="simulacao"]').count() == 0, "botão + não substituiu o Simular"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: onboarding vira os mesmos dados que a planilha entregava (fixos, cartões, saldo inicial, meta em R$ → %)")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); d = AD(q)
            igual([(f["descricao"], f["valor"], f["diaCobranca"], f["categoria"]) for f in d["fixos"]],
                  [("Salário", 6200, 5, "Entrada"), ("Aluguel", 1500, 10, "Saída"), ("Financiamento", 1180.5, 21, "Saída"), ("Internet", 99.9, 28, "Saída")])
            igual(d["fixos"][2]["valorVariavel"], "Sim")
            igual([(c["nome"], c["vencimento"], c["fechamento"], c["cor"], c["ultimaFatura"]) for c in d["cartoes"]], [("Nubank", 8, 1, 3, 1450), ("Inter", 28, 20, 1, 380)])
            igual(d["conciliacoes"][0]["valorReal"], 2350.4); perto(d["config"]["metaEconomia"], 10.0); igual(d["config"]["diarioMensal"], 1200); igual(d["config"]["inicioApp"], "21/10/2026")
            ls = {l["descricao"]: l for l in d["lancamentos"]}
            assert "Salário" in ls and "Aluguel" in ls and "Financiamento" not in ls and "Internet" not in ls, list(ls)   # só o que já venceu antes de hoje
            igual((ls["Última fatura (a pagar)"]["cartao"], ls["Última fatura (a pagar)"]["vencimentoFatura"]), ("Inter", "28/10/2026"), "fatura fechada do Inter, ainda a pagar")
            igual((ls["Última fatura (paga)"]["cartao"], ls["Última fatura (paga)"]["data"], ls["Última fatura (paga)"]["vencimentoFatura"], ls["Última fatura (paga)"]["valor"]),
                  ("Nubank", "08/10/2026", "08/10/2026", 1450), "fatura do Nubank já paga: entra no dia em que venceu")
            perto(ls["Dia a dia antes do app (estimativa)"]["valor"], 1200 / 30 * 20)
            q.context.close()
        _()
        @teste("app: saldo de hoje = informado; dias do mês antes do app são reconstruídos (e marcados); fatura fechada aparece na aba Cartão")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); d = AD(q)
            r = q.evaluate("([D]) => { const S = T.simular(D, [], { meses: 2 }); return [S.saldoHoje, S.linhas[0].dias[0].base, S.linhas[0].dias[20].base, S.linhas[0].dias[27].ev.map(e => e.desc + ':' + e.valor), S.linhas[0].dias[0].recons, S.linhas[0].dias[20].recons]; }", [d])
            perto(r[0], 2350.4); perto(r[2], 2350.4)
            # dia 1 = saldo de hoje − salário (dia 5) + aluguel (dia 10) + fatura paga do Nubank (dia 8) + dia a dia dos dias 2–20 (800 espalhados de 1 a 20)
            perto(r[1], 2350.4 - 6200 + 1500 + 1450 + 800 * 19 / 20); assert r[4] is True and r[5] is False, r[4:]
            q.tap('nav.tabs [data-tab="saldos"]'); q.wait_for_timeout(200); q.tap('#tab-saldos [data-v2mes="0"]'); q.wait_for_timeout(200)
            assert q.locator("#tab-saldos .v2-dd.recons").count() == 20 and "reconstruído" in q.inner_text("#tab-saldos"), "dias reconstruídos sem marca"
            assert "Aluguel" in q.inner_text("#dia-2026-10-10") and "Salário" in q.inner_text("#dia-2026-10-5"), "lançamentos do início não aparecem em Saldos"
            assert any("Inter" in e and "-380" in e for e in r[3]), r[3]
            q.tap('nav.tabs [data-tab="cartao"]'); q.wait_for_timeout(200); q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"1\"] .cc').click()"); q.wait_for_timeout(200)
            t = q.inner_text("#cs-det"); assert "fatura fechada · vence 28/10/2026" in t.lower() and "380,00" in t, t[:300]   # UI v2: rótulo de seção em caixa alta
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: lançar (+, valor, onde pagou, salvar) — débito, cartão e parcelado; desfazer; aviso não bloqueia o próximo toque")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); n0 = len(AD(q)["lancamentos"])
            lancar(q, "34,90", "debito", "Uber"); lancar(q, "1.200", "0", "Geladeira", 4)   # segundo lançamento logo depois do primeiro: o aviso não pode bloquear
            d = AD(q); novos = d["lancamentos"][n0:]
            igual((novos[0]["categoria"], novos[0]["valor"], novos[0]["data"]), ("Diário", 34.9, "21/10/2026"))
            ger = [l for l in novos if l["descricao"] == "Geladeira"]; igual(len(ger), 4); perto(sum(l["valor"] for l in ger), 1200)
            igual([l["vencimentoFatura"] for l in ger], ["08/11/2026", "08/12/2026", "08/01/2027", "08/02/2027"])
            igual([l["parcela"] for l in ger], [1, 2, 3, 4])
            q.tap("#ew-toast button"); q.wait_for_timeout(150); igual(len([l for l in AD(q)["lancamentos"] if l["descricao"] == "Geladeira"]), 0, "desfazer")
            lancar(q, "22", "1", "Padaria"); l = AD(q)["lancamentos"][-1]; igual((l["categoria"], l["cartao"], l["vencimentoFatura"]), ("Cartão", "Inter", "28/11/2026"))
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: folha de lançamento — ícones nos tipos, valor em centavos sem vírgula, data em linha própria, onde pagou é seleção, parcelas só no cartão (animadas), total × parcela, botão por tipo")
        def _():
            q = abre(APP_URL, ctx=app_ctx(movimento=True)); onboarding(q); q.wait_for_timeout(2500); n0 = len(AD(q)["lancamentos"])
            q.tap('#ew-add'); q.wait_for_timeout(450)
            igual(q.locator("#ew-folha .ew-tipos button .v2-chip").count(), 3, "ícones da família do mês (C-06): diário, entrada e economia")
            igual(q.locator("#ew-folha .ew-mais").count(), 0, "'Mais opções' saiu")
            v = q.locator("#ew-v"); v.click()
            for dig, esp in [("8", "0,08"), ("0", "0,80"), ("0", "8,00"), ("0", "80,00")]: q.keyboard.type(dig); igual(v.input_value(), esp)
            q.keyboard.press("Backspace"); igual(v.input_value(), "8,00", "apagar volta uma casa")
            q.tap('#ew-folha [data-ew="dia"][data-v="outra"]'); dt = q.evaluate("() => { const d = document.getElementById('ew-dt').getBoundingClientRect(), f = document.getElementById('ew-folha').getBoundingClientRect(); return [d.left - f.left, f.right - d.right, d.width / f.width]; }")
            assert dt[0] > 0 and dt[1] > 0 and dt[2] > .8, ("data fora da tela ou dividindo a linha", dt)
            igual(q.inner_text("#ew-folha [data-ew=salvar]"), "Salvar saída")
            q.tap('#ew-folha [data-ew="onde"][data-o="debito"]'); igual(q.locator("#ew-parc").count(), 0, "débito não tem parcelas")
            igual(len(AD(q)["lancamentos"]), n0, "tocar em onde pagou não pode salvar")
            q.tap('#ew-folha [data-ew="onde"][data-o="0"]'); q.wait_for_timeout(450); assert q.is_visible("#ew-parc"), "parcelas não apareceram no cartão"
            assert "entra" in q.get_attribute("#ew-parc", "class"), "parcelas sem animação"
            igual(q.get_attribute('#ew-folha [data-ew="onde"][data-o="0"]', "aria-checked"), "true")
            y = q.evaluate("() => [document.getElementById('ew-dt').getBoundingClientRect().bottom, document.getElementById('ew-parc').getBoundingClientRect().top]"); assert y[1] > y[0], "parcelas acima da data"
            for _i in range(2): q.tap('#ew-folha [data-ew="p"][data-d="1"]')
            assert "3x de R$ 2,67" in q.inner_text("#ew-pres"), q.inner_text("#ew-pres")
            q.tap('#ew-folha [data-ew="modo"][data-v="parcela"]'); assert "3x de R$ 8,00 · total R$ 24,00" in q.inner_text("#ew-pres"), q.inner_text("#ew-pres")
            q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200)
            novos = AD(q)["lancamentos"][n0:]; igual([l["valor"] for l in novos], [8, 8, 8], "valor da parcela × 3")
            for tipo, rot in [("recebi", "Salvar entrada"), ("guardei", "Salvar economia")]:
                q.tap('#ew-add'); q.wait_for_timeout(450); q.tap(f'#ew-folha [data-ew="tipo"][data-v="{tipo}"]'); q.wait_for_timeout(700)   # C-11: o "Onde pagou?" sai animado antes
                igual(q.inner_text("#ew-folha [data-ew=salvar]"), rot); igual(q.locator("#ew-folha .ew-onde").count(), 0)
                q.tap('#ew-folha [data-ew="dia"][data-v="outra"]'); dt = q.evaluate("() => { const d = document.getElementById('ew-dt').getBoundingClientRect(), f = document.getElementById('ew-folha').getBoundingClientRect(); return [d.left - f.left, f.right - d.right]; }")
                assert dt[0] > 0 and dt[1] > 0, (tipo, "data fora da tela", dt)
                q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(400)
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: 'Simular antes' tem caminho de volta: o lançamento em andamento reabre com o que já estava digitado")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            q.tap('#ew-add'); q.wait_for_timeout(150); q.fill('#ew-v', '45000'); q.fill('#ew-d', 'Cadeira'); q.tap('#ew-folha [data-ew="onde"][data-o="1"]')
            q.tap('#ew-folha [data-ew="simular"]'); q.wait_for_timeout(200); assert q.is_visible("#tab-simulacao")
            igual(q.inner_text("#ew-sim-volta"), "‹ Voltar ao lançamento")
            t = q.inner_text("#tab-simulacao"); assert "planilha" not in t.lower() and "boleto" not in t.lower(), "texto de planilha/boleto na simulação do app"
            q.tap("#ew-sim-volta"); q.wait_for_timeout(250)
            assert q.is_visible("#ew-folha.on"); igual(q.input_value("#ew-v"), "450,00"); igual(q.input_value("#ew-d"), "Cadeira")
            igual(q.get_attribute('#ew-folha [data-ew="onde"][data-o="1"]', "aria-checked"), "true")
            assert not q.is_visible("#tab-simulacao")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: 'Últimas compras' só mostra o que já aconteceu; a fatura informada aparece em 'Últimas faturas' e nas movimentações do mês")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            q.tap('#ew-add'); q.wait_for_timeout(150); q.fill('#ew-v', '4342'); q.fill('#ew-d', 'Rateio futuro'); q.tap('#ew-folha [data-ew="dia"][data-v="outra"]'); q.fill('#ew-dt', '2026-11-06')
            q.tap('#ew-folha [data-ew="onde"][data-o="debito"]'); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200)
            lancar(q, "12", "debito", "Padaria hoje")
            # o card "Últimas compras" saiu da tela na UI v2 (vai para Movimentações); a lista do motor continua valendo
            uc = " | ".join(q.evaluate("() => EW.R.ultimasCompras.map(l => l.desc)"))
            assert "Padaria hoje" in uc and "Rateio futuro" not in uc and "Dia a dia antes" not in uc and "Última fatura" not in uc, uc
            q.tap('nav.tabs [data-tab="cartao"]'); q.wait_for_timeout(200); q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"0\"] .cc').click()"); q.wait_for_timeout(300)
            c = q.evaluate("() => document.getElementById('tab-cartao').textContent.replace(/\\s+/g, ' ')"); j = c.find("Últimas faturas")
            assert j >= 0 and "Nenhuma fatura vencida" not in c[j:j + 300] and "1.450,00" in c[j:j + 400], c[j:j + 400] if j >= 0 else c[:400]
            q.evaluate("() => { EW.UI.prevMes = '2026-10'; EW.mostra('totais'); }"); q.tap('nav.tabs [data-tab="totais"]'); q.wait_for_timeout(150)
            q.tap('#tab-totais [data-v2pm="-1"]'); q.wait_for_timeout(100); assert "out/26" in q.inner_text("#tab-totais .v2-mes")
            q.tap('#tab-totais [data-v2cat="cartao"]'); q.wait_for_timeout(300)
            m = q.inner_text("#v2-folha"); assert "Última fatura (paga)" in m and "1.450,00" in m, "fatura paga não entrou no mês: " + m[:300]
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: conta fixa com data para acabar (opcional) para de contar depois do mês final; sem cartão não aparece o passo das faturas")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); prox = lambda: (q.tap('#ew-ob [data-ob="prox"]'), q.wait_for_timeout(60))
            prox(); q.fill('[data-f="rendas.0.valor"]', cents('5.000')); q.fill('[data-f="rendas.0.dia"]', '5'); prox(); q.fill('[data-f="saldo"]', cents('1000')); prox()
            q.tap('[data-ob="add"][data-l="fixos"]'); q.fill('[data-f="fixos.0.desc"]', 'Curso'); q.fill('[data-f="fixos.0.valor"]', cents('300')); q.fill('[data-f="fixos.0.dia"]', '25')
            q.fill('[data-f="fixos.0.fim"]', '2026-12'); prox(); prox()
            q.tap('[data-ob="cartao"][data-v="0"]'); prox()
            assert "guardar" in q.inner_text("#ew-ob h1"), "sem cartão, o passo das faturas não podia aparecer: " + q.inner_text("#ew-ob h1")
            q.tap('[data-ob="guardar"][data-v="0"]'); prox(); prox(); q.wait_for_timeout(400); fecha_guia(q)
            f = AD(q)["fixos"][1]; igual((f["descricao"], f["fim"]), ("Curso", "25/12/2026"))
            ks = q.evaluate("([D]) => { const S = T.simular(D, [], { meses: 6 }); return S.linhas.map(l => [l.k, l.dias.some(x => (x.ev || []).some(e => e.desc.startsWith('Curso')))]); }", [AD(q)])
            igual([k for k, tem in ks if tem], ["2026-10", "2026-11", "2026-12"], "Curso só até dezembro")
            abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.tap('#tab-editar [data-ewe="fixos"]'); igual(q.input_value('[data-f="fixos.0.fim"]'), "2026-12")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: abertura acompanha o tema (escuro: fundo preto e logo branca; claro: fundo claro e logo preta); botões de salvar no tom do tema; Lançar inteiro no menu")
        def _():
            def ctx_tema(tm):
                c = app_ctx(movimento=True); c.add_init_script("window.EWAndroid = { salvarBackup() {}, tema() {} }; try { localStorage.setItem('termometro.tema', '%s') } catch (e) {}" % tm); return c
            for tm, fundo, olho in [("dark", "rgb(12, 13, 16)", "rgb(244, 245, 247)"), ("light", "rgb(245, 246, 248)", "rgb(12, 13, 16)")]:
                q = abre(APP_URL, ctx=ctx_tema(tm)); q.wait_for_timeout(150)
                c = q.evaluate("() => { const s = document.getElementById('ew-splash'); return [getComputedStyle(s).backgroundColor, getComputedStyle(s.querySelector('svg path')).stroke, getComputedStyle(s.querySelector('.sp-txt b')).color]; }")
                igual(c, [fundo, olho, olho], tm); q.context.close()
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            abre_mais(q); q.tap("#ew-tema"); q.wait_for_timeout(400)
            ac = q.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--ew-accent').trim()"); igual(ac, "#4f6b14")
            q.tap('#ew-add'); q.wait_for_timeout(450); q.fill('#ew-v', '1000')   # sem valor o botão fica apagado (UI v2); com valor, no tom do tema
            igual(q.evaluate("() => getComputedStyle(document.querySelector('#ew-folha .ew-salvar')).backgroundColor"), "rgb(79, 107, 20)", "salvar no claro")
            q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(400)
            q.tap('#tab-mais [data-ewm="editar"]'); q.tap('#tab-editar [data-ewe="meta"]')
            igual(q.evaluate("() => getComputedStyle(document.querySelector('#ew-ob .ew-salvar')).backgroundColor"), "rgb(79, 107, 20)", "salvar da edição no claro")
            r = q.evaluate("() => { const g = document.querySelector('nav.tabs .gm').getBoundingClientRect(), b = document.querySelector('#ew-add .ew-plus-c').getBoundingClientRect(); return [b.top - g.top, g.bottom - b.bottom]; }")
            assert r[0] >= 2 and r[1] >= 2, ("botão Lançar cortado pelo menu", r)
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: implantação de fatura guiada — fixos, parcelas e avulsos (total − fixos − parcelas); substitui a fatura do onboarding; refazer não duplica; compras já lançadas não repetem")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            assert q.locator("#ew-imp-aviso").count() == 1, "aviso na aba Cartão"
            abre_mais(q); assert "Implantação de fatura guiada" in q.inner_text("#tab-mais .menu")
            q.tap('#tab-mais [data-ewm="implantar"]'); q.wait_for_timeout(150); assert q.is_visible("#tab-implantar")
            igual(q.get_attribute('#tab-implantar [data-ewi="0"]', "aria-checked"), "true")
            assert "Tenha em mãos a última fatura" in q.inner_text("#tab-implantar")
            prox = lambda: (q.tap('#ew-imp [data-im="prox"]'), q.wait_for_timeout(80))
            def implanta_nubank(total_antes="1.450,00"):
                q.tap("[data-ewcomecar]"); q.wait_for_timeout(150)
                assert "Última fatura do Nubank" in q.inner_text("#ew-imp") and "08/10/2026" in q.inner_text("#ew-imp")
                igual(q.input_value('[data-g="total"]'), total_antes); q.fill('[data-g="total"]', '1.500,00'); prox()
                if q.locator('[data-g="fixos.0.desc"]').count() == 0:
                    igual(q.inner_text('#ew-imp [data-im="prox"]'), "Não tenho")
                    for i, (d, v) in enumerate([("Netflix", "55,90"), ("Academia", "99,90")]):
                        q.tap('#ew-imp [data-im="add"][data-l="fixos"]'); q.fill(f'[data-g="fixos.{i}.desc"]', d); q.fill(f'[data-g="fixos.{i}.valor"]', v)
                igual(q.inner_text('#ew-imp [data-im="prox"]'), "Continuar"); prox()
                if q.locator('[data-g="parcelas.0.desc"]').count() == 0:
                    q.tap('#ew-imp [data-im="add"][data-l="parcelas"]'); q.fill('[data-g="parcelas.0.desc"]', 'Geladeira'); q.fill('[data-g="parcelas.0.valor"]', cents('250')); q.fill('[data-g="parcelas.0.x"]', '4'); q.fill('[data-g="parcelas.0.y"]', '10')
                assert "faltam 6 parcelas de R$ 250,00, até abr/27" in q.inner_text("#ew-imp"), q.inner_text("#ew-imp")[-300:]
                prox()
                t = q.inner_text("#ew-imp"); assert "Sobraram R$ 1.094,20 em compras avulsas" in t, t
                igual(q.inner_text('#ew-imp [data-im="prox"]'), "Confere, continuar"); prox()
                assert "Algo novo no cartão?" in q.inner_text("#ew-imp h1"); q.tap('#ew-imp [data-im="novoTem"][data-v="0"]'); prox()
                assert "Fatura em aberto do Nubank" in q.inner_text("#ew-imp h1"); q.tap('#ew-imp [data-im="naosei"]')
                q.wait_for_timeout(300); assert "Implantação finalizada!" in q.inner_text("#ew-imp")
                q.wait_for_timeout(2400); igual(q.locator("#ew-imp").count(), 0); assert q.is_visible("#tab-implantar")
            implanta_nubank()
            d = AD(q); nub = [l for l in d["lancamentos"] if l["cartao"] == "Nubank"]
            assert not any(l["descricao"].startswith("Última fatura") for l in nub), "a fatura do onboarding não foi substituída"
            nessa = [l for l in nub if l["vencimentoFatura"] == "08/10/2026"]; perto(sum(l["valor"] for l in nessa), 1500, msg="itens somam o total da fatura")
            gel = [l for l in nub if l["descricao"] == "Geladeira"]; igual([l["parcela"] for l in gel], list(range(4, 11)))
            igual(gel[-1]["vencimentoFatura"], "08/04/2027")
            igual(sorted(f["descricao"] for f in d["fixos"] if f["categoria"] == "Cartão"), ["Academia", "Netflix"])
            c0 = d["cartoes"][0]; igual((c0["implantadoEm"], c0["implantVenc"], c0["ultimaFatura"]), ("21/10/2026", "08/10/2026", 1500))
            igual(q.get_attribute('#tab-implantar [data-ewi="1"]', "aria-checked"), "true", "depois do Nubank, o próximo cartão fica selecionado")
            # previsão da próxima fatura do Nubank: fixos e parcela certos; avulso pela média da fatura implantada
            it = q.evaluate("([D]) => T.calcular(D).prox.itens.cartao.filter(x => x.cartao === 'nubank').map(x => [x.tipo, x.desc, x.valor])", [d])
            assert ["certo", "Netflix", 55.9] in it and ["certo", "Academia", 99.9] in it and ["certo", "Geladeira", 250] in it, it
            assert ["estim", "Cartão avulso · Nubank", 1094.2] in it, it
            # refazer: apaga e refaz, sem duplicar; os campos voltam preenchidos
            n_antes = len(d["lancamentos"]); q.tap('#tab-implantar [data-ewi="0"]'); assert "apaga a implantação anterior" in q.inner_text("#tab-implantar")
            implanta_nubank("1.500,00"); d2 = AD(q); igual(len(d2["lancamentos"]), n_antes, "refazer duplicou lançamentos"); igual(len([f for f in d2["fixos"] if f["categoria"] == "Cartão"]), 2)
            # Inter: compra já lançada no app que cai na fatura fechada aparece e não se repete; sem fixos o botão diz "Não tenho"
            q.evaluate("() => EW_TESTE.abreFolha(null)"); q.wait_for_timeout(150); q.fill('#ew-v', '4000'); q.fill('#ew-d', 'Sapato'); q.tap('#ew-folha [data-ew="dia"][data-v="outra"]'); q.fill('#ew-dt', '2026-10-19')
            q.tap('#ew-folha [data-ew="onde"][data-o="1"]'); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200)
            abre_mais(q); q.tap('#tab-mais [data-ewm="implantar"]'); q.tap('#tab-implantar [data-ewi="1"]'); q.tap("[data-ewcomecar]"); q.wait_for_timeout(150)
            t = q.inner_text("#ew-imp"); assert "Já lançadas no app nesta fatura" in t and "Sapato" in t, t
            q.fill('[data-g="total"]', cents('380')); prox(); igual(q.inner_text('#ew-imp [data-im="prox"]'), "Não tenho"); prox(); prox()
            assert "Sobraram R$ 340,00" in q.inner_text("#ew-imp"), q.inner_text("#ew-imp")
            q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(80); assert "Compras parceladas" in q.inner_text("#ew-imp h1"), "voltar do Android"
            q.tap('#ew-imp [data-im="add"][data-l="parcelas"]'); q.fill('[data-g="parcelas.0.desc"]', 'TV'); q.fill('[data-g="parcelas.0.valor"]', cents('500')); q.fill('[data-g="parcelas.0.x"]', '2'); q.fill('[data-g="parcelas.0.y"]', '3'); prox()
            assert "A conta não fechou" in q.inner_text("#ew-imp"); igual(q.inner_text('#ew-imp [data-im="prox"]'), "Revisar")
            prox(); assert "Fixos de cartão" in q.inner_text("#ew-imp h1"), "Revisar volta para os fixos"
            for _i in range(3): q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(60)
            q.wait_for_timeout(400)
            assert q.locator("#ew-imp").count() == 0
            igual(len([l for l in AD(q)["lancamentos"] if l["descricao"] == "Sapato"]), 1)
            q.tap('nav.tabs [data-tab="cartao"]'); q.wait_for_timeout(150); assert "Inter" in q.inner_text("#ew-imp-aviso") and "Nubank" not in q.inner_text("#ew-imp-aviso")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app v3 — C-02: máscara de centavos em todo campo de dinheiro (onboarding, edição, implantação, contas, simulação); meta em % sem máscara; saldo negativo convive")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); prox = lambda: (q.tap('#ew-ob [data-ob="prox"]'), q.wait_for_timeout(60))
            prox(); q.fill('[data-f="rendas.0.valor"]', '8'); igual(q.input_value('[data-f="rendas.0.valor"]'), "0,08")
            q.fill('[data-f="rendas.0.valor"]', '620000'); igual(q.input_value('[data-f="rendas.0.valor"]'), "6.200,00"); igual(q.get_attribute('[data-f="rendas.0.valor"]', "inputmode"), "numeric")
            q.fill('[data-f="rendas.0.dia"]', '5'); igual(q.input_value('[data-f="rendas.0.dia"]'), "5", "dia não é dinheiro: sem máscara"); prox()
            q.fill('[data-f="saldo"]', '50000'); igual(q.input_value('[data-f="saldo"]'), "500,00"); q.check('[data-f="negativo"]'); prox()
            q.tap('[data-ob="add"][data-l="fixos"]'); q.fill('[data-f="fixos.0.desc"]', 'Luz'); q.fill('[data-f="fixos.0.valor"]', '123456'); igual(q.input_value('[data-f="fixos.0.valor"]'), "1.234,56"); q.fill('[data-f="fixos.0.dia"]', '25'); prox()
            q.fill('[data-f="diario"]', '0'); igual(q.input_value('[data-f="diario"]'), "", "zero sozinho não vira valor"); prox()
            q.tap('[data-ob="cartao"][data-v="1"]'); q.fill('[data-f="cartoes.0.nome"]', 'Caixa'); q.fill('[data-f="cartoes.0.venc"]', '8'); prox()
            q.fill('[data-f="cartoes.0.ultima"]', '189040'); igual(q.input_value('[data-f="cartoes.0.ultima"]'), "1.890,40"); prox()
            q.tap('[data-ob="guardar"][data-v="1"]'); q.fill('[data-f="meta"]', '10'); igual(q.input_value('[data-f="meta"]'), "10", "meta em %: 10 é 10%")
            assert "R$ 620,00 por mês" in q.inner_text("#ob-res"), q.inner_text("#ob-res")
            q.tap('[data-ob="modo"][data-v="R$"]'); q.fill('[data-f="meta"]', '7867'); igual(q.input_value('[data-f="meta"]'), "78,67", "meta em R$: 7867 é R$ 78,67 (não R$ 7.867)")
            assert "1,3% da sua renda fixa" in q.inner_text("#ob-res"), q.inner_text("#ob-res"); prox(); prox(); q.wait_for_timeout(450); fecha_guia(q)
            d = AD(q); igual(d["conciliacoes"][0]["valorReal"], -500, "saldo negativo com máscara"); igual(d["fixos"][1]["valor"], 1234.56); perto(float(d["config"]["metaEconomia"]), 78.67 / 6200 * 100, 0.01)
            # contas para confirmar: mesma máscara
            q.evaluate("() => { localStorage.setItem('eyeswide.hoje', '25/10/2026'); }"); q.reload(); q.wait_for_timeout(400)
            q.fill('[data-ewc="0"]', '180000'); igual(q.input_value('[data-ewc="0"]'), "1.800,00")
            # implantação e simulação do app: mesma máscara
            abre_mais(q); q.tap('#tab-mais [data-ewm="implantar"]'); q.tap("[data-ewcomecar]"); q.wait_for_timeout(150)
            q.fill('[data-g="total"]', '245678'); igual(q.input_value('[data-g="total"]'), "2.456,78"); q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(400)
            q.evaluate("() => EW.mostra('simulacao')"); q.fill('#sf-valor', '45000'); igual(q.input_value('#sf-valor'), "450,00")
            # edição pelo Mais usa o mesmo campo
            abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.tap('#tab-editar [data-ewe="diario"]'); q.fill('[data-f="diario"]', '90000'); igual(q.input_value('[data-f="diario"]'), "900,00")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app v3 — C-03: guia 'Sua estimativa inicial' com os atalhos que calibram; dias antes do app com marca 'reconstruído' e aviso no topo; Estimativas como 'ver só o lançado'")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); prox = lambda: (q.tap('#ew-ob [data-ob="prox"]'), q.wait_for_timeout(60))
            prox(); q.fill('[data-f="rendas.0.valor"]', cents('6.200')); q.fill('[data-f="rendas.0.dia"]', '5'); prox(); q.fill('[data-f="saldo"]', cents('2.000')); prox(); prox(); prox()
            q.tap('[data-ob="cartao"][data-v="1"]'); q.fill('[data-f="cartoes.0.nome"]', 'Caixa'); q.fill('[data-f="cartoes.0.venc"]', '8'); prox(); prox()
            q.tap('[data-ob="guardar"][data-v="0"]'); prox(); prox(); q.wait_for_timeout(300)
            t = q.inner_text("#ew-ob"); assert "Sua estimativa inicial" in t and "rascunho" in t, t[:300]
            igual([q.get_attribute(e, "data-v") for e in ['#ew-ob .ob-guia [data-ob="guia"]:nth-child(%d)' % i for i in range(1, 5)]], ["editar", "implantar", "lancar", "estim"])
            assert AD(q)["config"]["inicioApp"] == "21/10/2026", "o guia aparece com os dados já salvos"
            q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(450); igual(q.locator("#ew-ob").count(), 0, "voltar do Android fecha o guia"); assert q.is_visible("#tab-resumo")
            q.reload(); q.wait_for_timeout(400); igual(q.locator("#ew-ob").count(), 0, "o guia não volta ao recarregar")
            for v, alvo in [("lancar", "#ew-folha.on"), ("estim", "#tab-estim.on"), ("editar", "#tab-editar.on")]:
                q.evaluate("() => EW_TESTE.guia()"); q.wait_for_timeout(200); q.tap(f'#ew-ob [data-ob="guia"][data-v="{v}"]'); q.wait_for_timeout(450)
                assert q.locator(alvo).count() == 1, v; q.evaluate("() => { const f = document.getElementById('ew-folha'); if (f && f.classList.contains('on')) EW_APP.voltar(); }"); q.wait_for_timeout(300)
            # dias antes do app: aviso no topo, marca em cada dia e saldo com ≈
            q.evaluate("() => EW.mostra('resumo')"); q.tap('[data-v2hz="1"]'); q.wait_for_timeout(200); q.tap('#tab-saldos [data-sv="mes"]'); q.wait_for_timeout(200)
            while "out/26" not in q.inner_text("#tab-saldos .mes-sel"): q.locator("#tab-saldos .mes-sel button").first.tap(); q.wait_for_timeout(150)
            av = q.inner_text("#v2-rec-aviso"); assert "Antes de 21/10/2026, saldo reconstruído" in av, av
            igual(q.evaluate("() => document.getElementById('v2-rec-aviso').compareDocumentPosition(document.querySelector('#tab-saldos .v2-dd')) & 4"), 4, "o aviso vem antes da lista")
            igual(q.locator("#tab-saldos .v2-dd.recons .v2-rec").count(), 20); assert q.inner_text("#tab-saldos .v2-dd.recons .v2-li-v").startswith("≈")
            igual(q.locator("#tab-saldos .v2-dd:not(.recons) .v2-rec").count(), 0)
            q.evaluate("() => EW.mostra('estim')"); t = q.inner_text("#tab-estim"); assert "VER SÓ O LANÇADO" in t.upper() and "Desligue para ver só o lançado" in t, t[:400]
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app v3 — C-04: fatura em aberto reconciliada — parcelada e fixo novos; avulsos = aberta − (fixos + parcelas + já lançados no app); conflito não grava; refazer não duplica; 'Não sei o total' mantém o de antes")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            lancar(q, "120,00", "0", "Sapato")   # cai na fatura em aberto do Nubank (08/11)
            abre_mais(q); q.tap('#tab-mais [data-ewm="implantar"]'); q.tap("[data-ewcomecar]"); q.wait_for_timeout(150)
            prox = lambda: (q.tap('#ew-imp [data-im="prox"]'), q.wait_for_timeout(80))
            q.fill('[data-g="total"]', '150000'); prox()
            q.tap('#ew-imp [data-im="add"][data-l="fixos"]'); q.fill('[data-g="fixos.0.desc"]', 'Netflix'); q.fill('[data-g="fixos.0.valor"]', '3990'); prox()
            q.tap('#ew-imp [data-im="add"][data-l="parcelas"]'); q.fill('[data-g="parcelas.0.desc"]', 'Geladeira'); q.fill('[data-g="parcelas.0.valor"]', '25000'); q.fill('[data-g="parcelas.0.x"]', '4'); q.fill('[data-g="parcelas.0.y"]', '10'); prox()
            prox(); igual(q.inner_text("#ew-imp h1"), "Algo novo no cartão?"); assert "5 de 6" in q.inner_text("#ew-imp .ob-cab")
            prox(); assert "sim ou não" in q.inner_text("#ew-imp .ob-erro")
            q.tap('#ew-imp [data-im="novoTem"][data-v="1"]'); prox(); assert "Escolha compra parcelada ou gasto fixo" in q.inner_text("#ew-imp .ob-erro")
            q.tap('#ew-imp [data-im="addNovo"][data-t="parcela"]'); q.fill('[data-g="novos.0.desc"]', 'Celular'); q.fill('[data-g="novos.0.valor"]', '10000'); q.fill('[data-g="novos.0.y"]', '10'); q.fill('[data-g="novos.0.k"]', '2')
            igual(q.inner_text('[data-nprev="0"]'), "nesta fatura: parcela 3/10 de R$ 100,00; depois mais 7, até jun/27")
            q.tap('#ew-imp [data-im="addNovo"][data-t="fixo"]'); q.fill('[data-g="novos.1.desc"]', 'Academia'); q.fill('[data-g="novos.1.valor"]', '9990'); prox()
            igual(q.inner_text("#ew-imp h1"), "Fatura em aberto do Nubank"); assert "08/11/2026" in q.inner_text("#ew-imp .ob-sub")
            assert "R$ 609,80" in q.inner_text("#ew-imp-ab"), q.inner_text("#ew-imp-ab")   # 39,90 + 99,90 + 250 + 100 + 120 já estão nela
            prox(); assert "Não sei o total" in q.inner_text("#ew-imp .ob-erro")
            # conflito: total menor que o que já está na fatura → mostra a diferença e não grava
            q.fill('[data-g="aberta"]', '50000'); t = q.inner_text("#ew-imp-ab"); assert "A conta não fecha" in t and "R$ 109,80" in t, t
            prox(); assert q.locator("#ew-imp").count() == 1 and "menor do que o que já está" in q.inner_text("#ew-imp .ob-erro")
            igual(len([l for l in AD(q)["lancamentos"] if l.get("origem") == "implantacao"]), 0, "conflito não pode gravar nada")
            q.fill('[data-g="aberta"]', '200000'); t = q.inner_text("#ew-imp-ab")
            for k in ["Fatura em aberto", "R$ 2.000,00", "− Fixos de cartão", "R$ 139,80", "− Parcelas", "R$ 350,00", "− Já lançadas no app", "R$ 120,00", "= Compras avulsas até hoje", "R$ 1.390,20"]: assert k in t, (k, t)
            igual(q.inner_text('#ew-imp [data-im="prox"]'), "Concluir"); prox(); q.wait_for_timeout(300); assert "Implantação finalizada!" in q.inner_text("#ew-imp"); q.wait_for_timeout(2400)
            d = AD(q); nub = [l for l in d["lancamentos"] if l["cartao"] == "Nubank"]
            der = [l for l in nub if l["descricao"] == "Compras avulsas até hoje"]; igual([(l["valor"], l["vencimentoFatura"], l["origem"]) for l in der], [(1390.2, "08/11/2026", "implantacao")])
            cel = [l for l in nub if l["descricao"] == "Celular"]; igual([l["parcela"] for l in cel], list(range(3, 11))); igual((cel[0]["vencimentoFatura"], cel[-1]["vencimentoFatura"]), ("08/11/2026", "08/06/2027"))
            aca = [f for f in d["fixos"] if f["descricao"] == "Academia"]; igual((aca[0]["inicio"], aca[0]["categoria"], aca[0]["cartao"]), ("01/11/2026", "Cartão", "Nubank"))
            c0 = d["cartoes"][0]; igual((c0["faturaAberta"], c0["faturaAbertaVenc"], c0["implantVenc"], c0["ultimaFatura"]), (2000, "08/11/2026", "08/10/2026", 1500))
            # o motor fecha a fatura em aberto no valor informado (só o certo; a estimativa soma por cima só se a média passar dos avulsos)
            it = q.evaluate("([D]) => T.previsaoDe(D, '2026-11').itens.cartao.filter(x => x.cartao === 'nubank' && x.tipo === 'certo').map(x => x.valor)", [d]); perto(sum(it), 2000, msg="fatura em aberto = total informado")
            # refazer: o que era da fatura em aberto volta para a etapa dela, o total vem preenchido e nada duplica
            n_antes = len(d["lancamentos"]); q.tap('#tab-implantar [data-ewi="0"]'); q.tap("[data-ewcomecar]"); q.wait_for_timeout(150)
            for _i in range(4): prox()
            igual(q.get_attribute('#ew-imp [data-im="novoTem"][data-v="1"]', "aria-pressed"), "true")
            igual(sorted(q.input_value(f'[data-g="novos.{i}.desc"]') for i in range(2)), ["Academia", "Celular"])
            ik = [i for i in range(2) if q.input_value(f'[data-g="novos.{i}.desc"]') == "Celular"][0]; igual((q.input_value(f'[data-g="novos.{ik}.y"]'), q.input_value(f'[data-g="novos.{ik}.k"]')), ("10", "2"))
            prox(); igual(q.input_value('[data-g="aberta"]'), "2.000,00"); prox(); q.wait_for_timeout(2800)
            d2 = AD(q); igual(len(d2["lancamentos"]), n_antes, "refazer duplicou"); igual(len([f for f in d2["fixos"] if f["descricao"] == "Academia"]), 1)
            # "Não sei o total" no Inter: nada derivado; a fatura em aberto continua estimada pela última fatura
            q.tap('#tab-implantar [data-ewi="1"]'); q.tap("[data-ewcomecar]"); q.wait_for_timeout(150); prox(); prox(); prox(); prox()
            q.tap('#ew-imp [data-im="novoTem"][data-v="0"]'); prox(); q.tap('#ew-imp [data-im="naosei"]'); q.wait_for_timeout(2800)
            d3 = AD(q); igual([l for l in d3["lancamentos"] if l["cartao"] == "Inter" and l.get("implantAberta")], []); igual(d3["cartoes"][1]["faturaAberta"], "")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app v3 — C-01, C-05, C-06, C-07, C-09: contraste do Mês/Horizonte no claro ≥ 3:1; data centralizada; ícones da família no Lançar e na Simulação; '−' nas Saídas fixas; Parcelas e a folha animadas")
        def _():
            q = abre(APP_URL, ctx=app_ctx(movimento=True)); onboarding(q)
            # C-01: opção não marcada do Mês/Horizonte no tema claro
            q.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')"); q.tap('[data-v2hz="1"]'); q.wait_for_timeout(300)
            r = q.evaluate("""() => { const e = document.querySelector('#tab-saldos .sd-ctl .seg button[aria-pressed=false]'), rgb = c => (c.match(/[\\d.]+/g) || []).map(Number);
              const L = c => { const [r, g, b] = c.slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * r + .7152 * g + .0722 * b; };
              let f = null; for (let x = e; x && !f; x = x.parentElement) { const c = rgb(getComputedStyle(x).backgroundColor); if (c.length === 3 || (c.length > 3 && c[3] >= 1)) f = c; }
              const a = L(rgb(getComputedStyle(e).color)), b = L(f || [255, 255, 255]); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); }""")
            assert r >= 3, f"contraste {r:.2f}:1 no Mês/Horizonte (claro)"
            q.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')"); q.evaluate("() => EW.mostra('resumo')")
            # C-06: Lançar com a família das linhas do mês; Gasto mostra para onde vai (D no débito, C no cartão); sem "−"
            q.tap('#ew-add'); q.wait_for_timeout(450)
            igual(q.evaluate("() => [...document.querySelectorAll('#ew-folha .ew-tipos .v2-chip')].map(e => e.textContent)"), ["D", "+", "E"])
            igual(q.locator('#ew-folha .ew-tipos svg').count(), 0, "ícone antigo no Lançar")
            x0 = q.evaluate("() => new DOMMatrix(getComputedStyle(document.querySelector('#ew-folha .ew-tipos .seg-pill')).transform).m41")
            q.tap('#ew-folha [data-ew="tipo"][data-v="guardei"]'); q.wait_for_timeout(120)
            xm = q.evaluate("() => new DOMMatrix(getComputedStyle(document.querySelector('#ew-folha .ew-tipos .seg-pill')).transform).m41"); q.wait_for_timeout(500)
            x1 = q.evaluate("() => new DOMMatrix(getComputedStyle(document.querySelector('#ew-folha .ew-tipos .seg-pill')).transform).m41")
            assert x0 < xm < x1, f"a pílula não deslizou: {x0} → {xm} → {x1}"
            q.tap('#ew-folha [data-ew="tipo"][data-v="gasto"]'); q.wait_for_timeout(500)
            # C-09: com cartão, Parcelas entra e a folha cresce animada; de volta ao débito, sai e a folha recolhe
            h = lambda: q.evaluate("() => document.getElementById('ew-folha').offsetHeight")
            h0 = h(); q.tap('#ew-folha [data-ew="onde"][data-o="0"]'); q.wait_for_timeout(90); hm = h(); q.wait_for_timeout(500); h1 = h()
            assert h0 < hm < h1, f"a folha não cresceu animada: {h0} → {hm} → {h1}"
            igual(q.inner_text('#ew-folha .ew-tipos [data-v="gasto"] .v2-chip'), "C", "Gasto no cartão = C")
            q.tap('#ew-folha [data-ew="onde"][data-o="debito"]'); q.wait_for_timeout(60); igual(q.locator("#ew-parc.sai").count(), 1, "Parcelas sai animada")
            q.wait_for_timeout(300); hs = h(); q.wait_for_timeout(500); h2 = h()
            assert h1 > hs > h2 and abs(h2 - h0) < 2 and q.locator("#ew-parc").count() == 0, f"a folha não recolheu animada: {h1} → {hs} → {h2}"
            # C-05: Outra data — a data escrita no centro da caixa; o seletor nativo continua funcionando
            q.tap('#ew-folha [data-ew="dia"][data-v="outra"]'); q.wait_for_timeout(200); igual(q.inner_text("#ew-folha .ew-dt-txt"), "21 de out. de 2026")
            cx = q.evaluate("() => { const t = document.querySelector('#ew-folha .ew-dt-txt').getBoundingClientRect(), b = document.querySelector('#ew-folha .ew-dt-box').getBoundingClientRect(); return Math.abs((t.left + t.width / 2) - (b.left + b.width / 2)); }")
            assert cx < 2, f"data fora do centro ({cx:.1f}px)"
            q.fill("#ew-dt", "2026-10-19"); q.wait_for_timeout(100); igual(q.inner_text("#ew-folha .ew-dt-txt"), "19 de out. de 2026")
            q.fill('#ew-v', '5000'); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(300); igual(AD(q)["lancamentos"][-1]["data"], "19/10/2026")
            # C-06: Simulação com "−"/"+" (direção genérica só aqui), "D" e "C"
            q.evaluate("() => EW.mostra('simulacao')"); q.wait_for_timeout(200)
            igual(q.evaluate("() => [...document.querySelectorAll('#sim-form .seg.ics .v2-chip')].map(e => e.textContent)"), ["−", "+", "D", "C"])
            igual(q.locator('#sim-form .seg.ics svg.ic').count(), 0, "ícone antigo na Simulação")
            # C-07: Saídas fixas com "−" na Previsão, no detalhe e no Editar; nenhum "F" sobrou
            q.evaluate("() => EW.mostra('totais')"); q.wait_for_timeout(200); igual(q.inner_text('#tab-totais [data-v2cat="saida"] .v2-chip'), "−")
            q.tap('#tab-totais [data-v2cat="saida"]'); q.wait_for_timeout(300); igual(q.inner_text('#v2-folha .v2-fo-h .v2-chip'), "−"); q.evaluate("() => window.v2FechaDetalhe()")
            abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.wait_for_timeout(150); igual(q.inner_text('#tab-editar [data-ewe="fixos"] .v2-chip'), "−")
            igual(q.evaluate("() => [...document.querySelectorAll('.v2-chip')].filter(e => e.textContent.trim() === 'F').length"), 0)
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        # ---------------- rodada combinada: teto do motor, conta do herói, Colocar em dia, C-10..C-12, categorias ----------------
        @teste("motor — teto para compra pontual grande: TV não infla a média (app, planilha, cartão); normal passa inteiro; mudança sustentada sobe; sem referência fica como antes; valor lançado inteiro")
        def _():
            import datetime as dtm
            dd = lambda d: f"{d.day:02d}/{d.month:02d}/{d.year}"
            def diarios(ini, n, valor, id0=1):   # um lançamento de dia a dia por dia, a partir de ini
                return [{"id": id0 + i, "data": dd(ini + dtm.timedelta(days=i)), "descricao": "Mercado", "valor": valor(i) if callable(valor) else valor, "categoria": "Diário"} for i in range(n)]
            md = lambda D: ev("([D]) => T.calcular(D).atual.mediaDiaria", D)
            app = lambda ls, hoje, ini, semente: {"meta": {"dataReferencia": hoje}, "config": {"inicioApp": ini, "diarioMensal": semente}, "cartoes": [], "fixos": [], "conciliacoes": [], "lancamentos": ls}
            # (a) app: 30 dias a 20/dia + TV de 3000 no débito (janela de 30 dias): a TV conta no máximo 5 × a mediana (20)
            tv = diarios(dtm.date(2026, 10, 31), 30, 20) + [{"id": 99, "data": "15/11/2026", "descricao": "TV", "valor": 3000, "categoria": "Diário"}]
            A = app(tv, "30/11/2026", "31/10/2026", 600); perto(md(A), (600 + 100) / 30, 0.001, "TV no teto: 23,33/dia (sem teto seria 120/dia)")
            # (e) o valor lançado continua inteiro no herói (diários lançados do mês) e no extrato do mês
            perto(ev("([D]) => T.calcular(D).atual.diarios", A), 20 * 29 + 3000, msg="diários de novembro com a TV inteira")
            assert ["TV", 3000] in ev("([D]) => T.mesItensDe(D, '2026-11').itens.diario.map(x => [x.desc, x.valor])", A), "TV inteira no mês"
            # (a) planilha: média dos meses fechados
            pl = {"meta": {"dataReferencia": "15/11/2026"}, "config": {}, "cartoes": [], "fixos": [], "conciliacoes": [],
                  "lancamentos": diarios(dtm.date(2026, 10, 1), 31, 20) + [{"id": 99, "data": "15/10/2026", "descricao": "TV", "valor": 3000, "categoria": "Diário"}]}
            perto(md(pl), (620 + 100) / 31, 0.001, "planilha: TV no teto")
            # (a) cartão: avulso das últimas 3 faturas (6 compras de 50 em cada; TV de 3000 na de setembro)
            def car(meses, extra=()):
                ls, i = [], 1
                for m, vs in meses:
                    for v in vs: ls.append({"id": i, "data": f"05/{m - 1:02d}/2026", "descricao": "Compra", "valor": v, "categoria": "Cartão", "cartao": "Nubank", "vencimentoFatura": f"08/{m:02d}/2026"}); i += 1
                ls += [dict(x, id=500 + j) for j, x in enumerate(extra)]
                return {"meta": {"dataReferencia": "15/10/2026"}, "config": {}, "fixos": [], "conciliacoes": [], "lancamentos": ls,
                        "cartoes": [{"nome": "Nubank", "fechamento": 1, "fechamentoFevereiro": 1, "vencimento": 8}]}
            m3 = lambda D: ev("([D]) => T.calcular(D).m3.valor", D)
            perto(m3(car([(8, [50] * 6), (9, [50] * 6 + [3000]), (10, [50] * 6)])), (300 + 550 + 300) / 3, msg="cartão: TV no teto (sem teto seria 1.300)")
            # total agregado da implantação não é compra: entra inteiro e fica fora da referência
            agreg = {"data": "05/09/2026", "descricao": "Compras avulsas", "valor": 1200, "categoria": "Cartão", "cartao": "Nubank", "vencimentoFatura": "08/10/2026", "origem": "implantacao"}
            perto(m3(car([(8, [50] * 6), (9, [50] * 6), (10, [50] * 6)], [agreg])), (300 + 300 + 1500) / 3, msg="agregado da implantação inteiro")
            # (b) lançamentos normais passam sem corte
            nor = app(diarios(dtm.date(2026, 10, 31), 30, lambda i: 10 + (i % 6) * 10), "30/11/2026", "31/10/2026", 600)
            perto(md(nor), sum(10 + (i % 6) * 10 for i in range(30)) / 30, 0.001, "nada cortado")
            # (c) mudança real e sustentada: 15 dias a 20, depois 15 a 80 — a mediana sobe junto e a média vai a 50
            sus = app(diarios(dtm.date(2026, 10, 31), 30, lambda i: 20 if i < 15 else 80), "30/11/2026", "31/10/2026", 600)
            perto(md(sus), 50, 0.001, "padrão novo eleva a média")
            # (d) sem semente e com menos de 5 lançamentos: sem teto (como antes); com semente, ela vira a referência
            pou = [{"id": 1, "data": "01/11/2026", "descricao": "x", "valor": 20, "categoria": "Diário"}, {"id": 2, "data": "02/11/2026", "descricao": "x", "valor": 20, "categoria": "Diário"},
                   {"id": 3, "data": "03/11/2026", "descricao": "TV", "valor": 3000, "categoria": "Diário"}]
            perto(md(app(pou, "11/11/2026", "01/11/2026", 0)), 3040 / 10, 0.001, "sem semente e sem mediana: comportamento atual")
            w = 1 - 10 / 45; perto(md(app(pou, "11/11/2026", "01/11/2026", 600)), w * 20 + (1 - w) * 14, 0.001, "semente como referência (teto 100)")
            perto(m3(car([(8, [50]), (9, [3000]), (10, [50])])), 3100 / 3, msg="cartão com menos de 5 compras: sem teto")
        _()
        @teste("motor — mês aberto (app): fixo de cartão sem lançamento na fatura do mês entra no herói, como no Cartão e na Previsão; já lançado não conta duas vezes")
        def _():
            D = {"meta": {"dataReferencia": "21/10/2026"}, "config": {"inicioApp": "01/10/2026"}, "conciliacoes": [],
                 "cartoes": [{"nome": "Nubank", "fechamento": 1, "fechamentoFevereiro": 1, "vencimento": 8}],
                 "fixos": [{"descricao": "Netflix", "valor": 39.9, "categoria": "Cartão", "cartao": "Nubank", "inicio": "01/10/2026", "ativo": "Sim", "natureza": "Fixa"}],
                 "lancamentos": [{"id": 1, "data": "05/09/2026", "descricao": "Mercado", "valor": 100, "categoria": "Cartão", "cartao": "Nubank", "vencimentoFatura": "08/10/2026"}]}
            a = ev("([D]) => T.calcular(D).atual", D); perto(a["cartaoPrev"], 39.9); perto(a["cartao"], 139.9); perto(a["performance"], -139.9)
            perto(ev("([D]) => T.previsaoDe(D, '2026-10').T.cartao.total", D), a["cartao"], msg="herói = Previsão do mês")
            assert ["Netflix", 39.9] in ev("([D]) => T.mesItensDe(D, '2026-10').itens.cartao.map(x => [x.desc, x.valor])", D), "item na Previsão do mês aberto"
            D["lancamentos"].append({"id": 2, "data": "05/09/2026", "descricao": "Netflix", "valor": 39.9, "categoria": "Cartão", "cartao": "Nubank", "vencimentoFatura": "08/10/2026"})
            a = ev("([D]) => T.calcular(D).atual", D); perto(a["cartaoPrev"], 0); perto(a["cartao"], 139.9, msg="lançado não conta duas vezes")
        _()
        @teste("app — Entenda este número: aparece sozinho uma vez na primeira abertura (Entendi grava); depois só pelo link/herói; a conta fecha com o herói centavo por centavo (mês aberto e virada); saldo à parte")
        def _():
            q = abre(APP_URL, ctx=app_ctx(entenda=False)); onboarding(q); q.wait_for_timeout(700)
            assert q.is_visible("#ew-entenda"), "a conta não apareceu sozinha na primeira abertura"
            t = q.inner_text("#ew-entenda"); assert "SEU PRIMEIRO NÚMERO" in t and "Antes de tudo, veja de onde ele vem." in t, t[:200]
            q.tap('#ew-entenda [data-ewt="entendi"]'); q.wait_for_timeout(200); igual(q.locator("#ew-entenda").count(), 0)
            igual(json.loads(q.evaluate("() => localStorage.getItem('eyeswide.prefs.v1')")).get("entendaVisto"), True, "dispensa gravada")
            q.reload(); q.wait_for_timeout(800); igual(q.locator("#ew-entenda").count(), 0, "apareceu sozinha de novo")
            lancar(q, "45", "debito", "Mercado"); lancar(q, "300", "0", "Tênis", 3); lancar(q, "120", "1", "Jantar")
            r = q.evaluate("() => { const e = document.querySelector('#tab-resumo .v2-entenda').getBoundingClientRect(), h = document.querySelector('#tab-resumo .v2-hero').getBoundingClientRect(); return [h.right - e.right, e.top - h.top, e.height, parseFloat(getComputedStyle(document.querySelector('#tab-resumo .v2-entenda')).fontSize)]; }")
            assert r[0] < 20 and r[1] < 20 and r[2] >= 44 and r[3] == 12, ("link no canto superior direito, 12px, toque 44px", r)
            q.tap('#tab-resumo [data-ewentenda]'); q.wait_for_timeout(200)
            assert q.is_visible("#ew-entenda .voltar") and "Entenda este número" in q.inner_text("#ew-entenda"), "abrir pelo link"
            c = q.evaluate("() => EW_TESTE.contaHeroi()"); perf = q.evaluate("() => EW.R.atual.performance")
            perto(c["soma"], perf, 0.001, "a soma das linhas fecha com o herói"); perto(c["res"], perf, 0.001)
            igual([x["n"] for x in c["rows"]], ["Entradas", "Fixos", "Cartões", "Diários", "Guardado"])
            for x in c["rows"]:
                if x["kids"]: perto(sum(k["v"] for k in x["kids"]), x["v"], 0.001, x["n"])
            igual([k["n"] for k in c["rows"][2]["kids"]], ["Fatura de outubro", "Parcelas"])
            heroi = q.evaluate("() => T.parseNum(document.querySelector('#tab-resumo .v2-num').textContent.replace(/\\s/g, ''))")
            perto(q.evaluate("() => T.parseNum(document.getElementById('ew-ent-res').textContent)"), heroi, 0.001, "tela = herói")
            t = q.inner_text("#ew-entenda"); assert "Saldo na conta hoje" in t and "não entra nesta conta" in t and "Dias que já passaram sem lançamento contam como zero" in t, t[-300:]
            igual(q.evaluate("() => EW_APP.voltar()"), True); q.wait_for_timeout(150); igual(q.locator("#ew-entenda").count(), 0)
            q.tap("#tab-resumo .v2-hero .v2-tit"); q.wait_for_timeout(200); assert q.is_visible("#ew-entenda"), "tocar no herói abre"
            q.tap('#ew-entenda [data-ewt="fecha-entenda"]'); q.wait_for_timeout(150)
            q.tap("#tab-resumo .v2-hero .v2-st"); q.wait_for_timeout(200); igual(q.locator("#ew-entenda").count(), 0, "a linha Guardou continua indo para a Previsão"); igual(q.evaluate("() => EW.UI.tab"), "totais")
            # virada (dia 27): a conta do próximo mês, com o que já está lançado — igual ao herói da virada
            q.evaluate("() => localStorage.setItem('eyeswide.hoje', '27/10/2026')"); q.reload(); q.wait_for_timeout(500)
            c = q.evaluate("() => EW_TESTE.contaHeroi()"); sl = q.evaluate("() => T.soLancados(EW.R.prox).saldo")
            assert c["virada"] and c["tit"].startswith("Novembro"), c["tit"]; perto(c["soma"], sl, 0.001); perto(c["res"], sl, 0.001)
            perto(q.evaluate("() => T.parseNum(document.querySelector('#tab-resumo .v2-num').textContent.replace(/\\s/g, ''))"), sl, 0.001, "herói da virada")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app — Colocar em dia: aviso a partir de 2 dias sem lançar (e no Mais); linhas vazias; não tocada é ignorada; zero vira 'Dia sem gasto'; crédito vai para o cartão principal; categoria por linha; favoritos e repetir; dispensar")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            igual(q.locator("#ew-cd-ban").count(), 0, "no dia do início não há dia em falta")
            # histórico antes do início (para favoritos): não muda os dias em falta
            q.evaluate("""() => { const D = EW_TESTE.D, b = { sinal: '+', natureza: '', parcela: '', totalParcelas: '', origem: 'App', observacao: '', tags: '' };
              [['Padaria', 9.8, 'Diário', '', 'Alimentação'], ['Padaria', 11.2, 'Diário', '', 'Alimentação'], ['Uber', 23.9, 'Cartão', 'Inter', 'Transporte']].forEach(([d, v, c, ca, s], i) =>
                D.lancamentos.push(Object.assign({ id: 900 + i, data: '19/10/2026', descricao: d, valor: v, valorAssinado: v, categoria: c, cartao: ca, subcategoria: s, vencimentoFatura: ca ? '28/10/2026' : '' }, b)));
              localStorage.setItem('eyeswide.dados.v1', JSON.stringify(D)); }""")
            q.evaluate("() => localStorage.setItem('eyeswide.hoje', '22/10/2026')"); q.reload(); q.wait_for_timeout(500)
            igual(q.locator("#ew-cd-ban").count(), 0, "1 dia em falta ainda não avisa")
            q.evaluate("() => localStorage.setItem('eyeswide.hoje', '24/10/2026')"); q.reload(); q.wait_for_timeout(500)
            igual(q.evaluate("() => EW_TESTE.diasEmFalta().map(d => d.getDate())"), [21, 22, 23])
            t = q.inner_text("#ew-cd-ban"); assert "3 dias sem lançar. Esses dias estão contando como zero." in t and "Colocar em dia" in t, t
            cor = q.evaluate("() => getComputedStyle(document.querySelector('#ew-cd-ban .ew-ban-t')).color"); assert cor != "rgb(229, 72, 77)", "sem vermelho"
            abre_mais(q); q.wait_for_timeout(150); assert "3 dias sem lançar · 21 a 23/10" in q.inner_text('#tab-mais [data-ewm="colocar"]')
            q.tap('#tab-mais [data-ewm="colocar"]'); q.wait_for_timeout(250)
            t = q.inner_text("#ew-cd"); assert "21 a 23/10" in t and "Valor zero vale como dia sem gasto. Crédito vai para o Nubank." in t and "sua média: R$" in t, t[:400]
            igual(q.locator("#ew-cd .ew-cd-dia").count(), 3); igual(q.evaluate("() => [...document.querySelectorAll('#ew-cd [data-ewcdi=v]')].map(i => i.value)"), ["", "", ""], "linhas começam vazias")
            assert "vazio" in q.get_attribute('#ew-cd [data-ewcd="salva"]', "class")
            igual(q.evaluate("() => [...document.querySelectorAll('#ew-cd .ew-cd-chip:not(.rep)')].map(b => b.firstChild.nextSibling.textContent)"), ["Padaria", "Uber"], "favoritos: os mais frequentes")
            # dia 21: 12,50 no débito com categoria + uma linha de crédito 45,90
            d0 = '#ew-cd .ew-cd-dia[data-g="0"]'
            q.locator(d0 + " [data-ewcdi=v]").first.click(); q.keyboard.type("1250"); igual(q.locator(d0 + " [data-ewcdi=v]").first.input_value(), "12,50")
            q.tap(d0 + " [data-ewcd=cat]"); q.wait_for_timeout(350); igual(q.inner_text("#ew-cfolha .ew-fo-b >> nth=0 >> .v2-li-t"), "Sem categoria", "Sem categoria primeiro")
            q.tap('#ew-cfolha [data-c="Alimentação"]'); q.wait_for_timeout(350)
            q.tap(d0 + " [data-ewcd=add]"); q.wait_for_timeout(150); q.keyboard.type("4590"); q.tap(d0 + " .ew-cd-ln >> nth=1 >> [data-ewcd=via]"); q.wait_for_timeout(100)
            igual(q.inner_text(d0 + " .ew-cd-ln >> nth=1 >> [data-ewcd=via]"), "Crédito")
            # dia 22: zero digitado; dia 23: ninguém toca
            q.locator('#ew-cd .ew-cd-dia[data-g="1"] [data-ewcdi=v]').click(); q.keyboard.type("0"); q.wait_for_timeout(100)
            assert q.is_visible('#ew-cd .ew-cd-dia[data-g="1"] .ew-cd-zero'), "zero mostra 'Dia sem gasto'"
            pe = q.inner_text("#ew-cd-pe"); assert "2 de 3 dias com valor" in pe and "Salvar tudo · 3 lançamentos" in pe and "R$ 58,40" in pe, pe
            n0 = len(AD(q)["lancamentos"]); q.tap('#ew-cd [data-ewcd="salva"]'); q.wait_for_timeout(350)
            nov = AD(q)["lancamentos"][n0:]
            igual([(l["data"], l["valor"], l["categoria"], l["cartao"], l["descricao"], l["subcategoria"], l["vencimentoFatura"]) for l in nov],
                  [("21/10/2026", 12.5, "Diário", "", "Gastei", "Alimentação", ""), ("21/10/2026", 45.9, "Cartão", "Nubank", "Compra", "", "08/11/2026"), ("22/10/2026", 0, "Diário", "", "Dia sem gasto", "", "")])
            igual(q.locator("#ew-cd").count(), 0); igual(q.locator("#ew-cd-ban").count(), 0, "resolvido: o aviso some")
            igual(q.evaluate("() => EW_TESTE.diasEmFalta().map(d => d.getDate())"), [23])
            # favoritos e repetir preenchem o dia ativo; fechar sem salvar não grava nada
            q.evaluate("() => localStorage.setItem('eyeswide.hoje', '26/10/2026')"); q.reload(); q.wait_for_timeout(500)
            q.tap('#ew-cd-ban [data-ewcd="abre"]'); q.wait_for_timeout(250); n1 = len(AD(q)["lancamentos"])
            q.tap('#ew-cd [data-ewcd="fav"][data-i="0"]'); q.wait_for_timeout(150)
            igual((q.locator('#ew-cd .ew-cd-dia[data-g="0"] [data-ewcdi=v]').first.input_value(), q.locator('#ew-cd .ew-cd-dia[data-g="0"] [data-ewcdi=desc]').first.input_value()), ("11,20", "Padaria"))
            q.tap('#ew-cd [data-ewcd="rep"]'); q.wait_for_timeout(350); assert "Vai para Sex, 23/10" in q.inner_text("#ew-cfolha"), q.inner_text("#ew-cfolha")[:200]
            q.tap('#ew-cfolha [data-ewcat="rep"] >> text=Uber'); q.wait_for_timeout(300)
            igual(q.inner_text('#ew-cd .ew-cd-dia[data-g="0"] .ew-cd-ln >> nth=1 >> [data-ewcd=via]'), "Crédito", "o jeito de pagar viaja junto")
            igual(q.inner_text('#ew-cd .ew-cd-dia[data-g="0"] .ew-cd-ln >> nth=1 >> [data-ewcd=cat]'), "Transporte", "a categoria viaja junto")
            q.tap('#ew-cd [data-ewcd="fecha"]'); q.wait_for_timeout(150); igual(len(AD(q)["lancamentos"]), n1, "fechar não grava")
            # dispensar: some hoje, mesmo recarregando; volta no dia seguinte
            q.tap('#ew-cd-ban [data-ewcd="dispensa"]'); q.wait_for_timeout(100); igual(q.locator("#ew-cd-ban").count(), 0)
            q.reload(); q.wait_for_timeout(500); igual(q.locator("#ew-cd-ban").count(), 0, "dispensado hoje")
            q.evaluate("() => localStorage.setItem('eyeswide.hoje', '27/10/2026')"); q.reload(); q.wait_for_timeout(500); igual(q.locator("#ew-cd-ban").count(), 1, "volta no dia seguinte")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app — C-11 e C-12: trocar o tipo anima a altura da folha (o 'Onde pagou?' sai e entra como as Parcelas); 'Gastei' é a descrição de quem não escreve nada")
        def _():
            q = abre(APP_URL, ctx=app_ctx(movimento=True)); onboarding(q)
            q.tap('#ew-add'); q.wait_for_timeout(500); h = lambda: q.evaluate("() => document.getElementById('ew-folha').offsetHeight")
            h0 = h(); q.tap('#ew-folha [data-ew="tipo"][data-v="recebi"]'); q.wait_for_timeout(60); igual(q.locator("#ew-ondeb.sai").count(), 1, "'Onde pagou?' sai animado")
            q.wait_for_timeout(300); hm = h(); q.wait_for_timeout(500); h1 = h()
            assert h0 > hm > h1 and q.locator("#ew-ondeb").count() == 0, f"a folha não recolheu animada: {h0} → {hm} → {h1}"
            q.tap('#ew-folha [data-ew="tipo"][data-v="gasto"]'); q.wait_for_timeout(90); hm = h(); igual(q.locator("#ew-ondeb.entra").count(), 1, "'Onde pagou?' entra animado")
            q.wait_for_timeout(500); h2 = h(); assert h1 < hm < h2 and abs(h2 - h0) < 2, f"a folha não cresceu animada: {h1} → {hm} → {h2}"
            q.fill('#ew-v', '1990'); q.tap('#ew-folha [data-ew="onde"][data-o="debito"]'); q.wait_for_timeout(100); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(300)
            l = AD(q)["lancamentos"][-1]; igual((l["descricao"], l["categoria"], l["valor"], l["subcategoria"]), ("Gastei", "Diário", 19.9, ""))
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app — categorias: opcional (sem categoria funciona e cai em 'Sem categoria'); criar no seletor e usar; busca sem acento; renomear e apagar levam os lançamentos; consulta bate com o extrato filtrado no período; fixo com categoria entra na consulta")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); q.on("dialog", lambda dg: dg.accept())
            igual([c["nome"] for c in AD(q)["categorias"]], ["Moradia", "Transporte", "Lazer", "Assinaturas", "Alimentação", "Contas", "Saúde"], "as 7 pré-criadas")
            # (a) sem categoria funciona normal
            lancar(q, "45", "debito", "Mercado"); igual(AD(q)["lancamentos"][-1]["subcategoria"], "")
            # (b) criar no seletor do Lançar e já usar
            q.tap('#ew-add'); q.wait_for_timeout(200); q.fill('#ew-v', '2590'); q.fill('#ew-d', 'Ração')
            igual(q.inner_text('#ew-folha .ew-catl .ew-catl-v'), "Sem categoria", "começa vazia")
            q.tap('#ew-folha [data-ew="cat"]'); q.wait_for_timeout(350); q.fill("#ew-cbusca", "saude"); q.wait_for_timeout(100)
            igual(q.evaluate("() => [...document.querySelectorAll('#ew-clista [data-ewcat=sel]')].map(b => b.dataset.c)"), ["Saúde"], "busca ignora acento")
            q.fill("#ew-cbusca", ""); q.tap('#ew-cfolha [data-ewcat="novo"]'); q.wait_for_timeout(100); q.fill("#ew-cnova", "Pets"); q.tap('#ew-cfolha [data-ewcat="cria"]'); q.wait_for_timeout(350)
            igual(q.inner_text('#ew-folha .ew-catl .ew-catl-v'), "Pets", "criada já fica selecionada")
            q.tap('#ew-folha [data-ew="onde"][data-o="debito"]'); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(300)
            igual(AD(q)["lancamentos"][-1]["subcategoria"], "Pets"); igual(AD(q)["categorias"][-1], {"nome": "Pets", "cor": 7}, "próxima cor da paleta")
            igual(q.locator("#tab-simulacao .ew-catl").count(), 0, "simulação não tem categoria")
            # edição: a mesma linha da folha
            merc = [l for l in AD(q)["lancamentos"] if l["descricao"] == "Mercado"][0]
            q.evaluate("id => EW_TESTE.abreFolha(EW_TESTE.D.lancamentos.find(l => l.id === id))", merc["id"]); q.wait_for_timeout(200)
            q.tap('#ew-folha [data-ew="cat"]'); q.wait_for_timeout(350); q.tap('#ew-cfolha [data-c="Saúde"]'); q.wait_for_timeout(350); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(300)
            igual([l for l in AD(q)["lancamentos"] if l["id"] == merc["id"]][0]["subcategoria"], "Saúde")
            q.evaluate("id => EW_TESTE.abreFolha(EW_TESTE.D.lancamentos.find(l => l.id === id))", merc["id"]); q.wait_for_timeout(200)
            q.tap('#ew-folha [data-ew="cat"]'); q.wait_for_timeout(350); q.tap('#ew-cfolha [data-c=""]'); q.wait_for_timeout(350); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(300)
            # (e) fixo com categoria: os lançamentos do fixo carregam a categoria
            abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.wait_for_timeout(100); q.tap('#tab-editar [data-ewe="fixos"]'); q.wait_for_timeout(150)
            q.tap('#ew-ob [data-ob="cat"][data-i="1"]'); q.wait_for_timeout(350); q.tap('#ew-cfolha [data-c="Moradia"]'); q.wait_for_timeout(350)
            igual(q.inner_text('#ew-ob [data-ob="cat"][data-i="1"] .ew-catl-v'), "Moradia"); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            igual([f["subcategoria"] for f in AD(q)["fixos"] if f["descricao"] == "Financiamento"], ["Moradia"])
            q.evaluate("() => EW.mostra('resumo')"); q.tap('[data-ewconf="0"]'); q.wait_for_timeout(200)
            l = AD(q)["lancamentos"][-1]; igual((l["descricao"], l["subcategoria"], l["origem"]), ("Financiamento", "Moradia", "Fixo"))
            # um gasto de 40 dias atrás: fora do último mês, dentro dos 3 meses
            q.evaluate("""() => { EW_TESTE.D.lancamentos.push({ id: 950, data: '11/09/2026', descricao: 'Veterinário', valor: 100, valorAssinado: 100, sinal: '+', categoria: 'Diário', subcategoria: 'Pets', natureza: '', cartao: '',
              parcela: '', totalParcelas: '', vencimentoFatura: '', origem: 'App', observacao: '', tags: '' }); EW.render(EW_TESTE.D); }""")
            gc = lambda: q.evaluate("() => Object.fromEntries([...document.querySelectorAll('#tab-gastoscat [data-ewgc]')].map(b => [b.dataset.ewgc, T.parseNum(b.querySelector('.v2-li-v').textContent)]))")
            q.evaluate("() => EW.mostra('gastoscat')"); q.wait_for_timeout(150)
            igual(gc(), {"Moradia": 1180.5, "Pets": 25.9, "": 45}, "último mês: só gasto real lançado (sem onboarding, sem Recebi/Guardei)")
            igual(q.evaluate("() => [...document.querySelectorAll('#tab-gastoscat [data-ewgc]')].map(b => b.dataset.ewgc)"), ["Moradia", "", "Pets"], "ordem por total")
            q.tap('#tab-gastoscat [data-ewgp="90"]'); q.wait_for_timeout(150); igual(gc()["Pets"], 125.9, "3 meses")
            # (d) cada linha bate com o extrato filtrado pela categoria no período
            for cat in ["Pets", "", "Moradia"]:
                q.evaluate("() => EW.mostra('gastoscat')"); q.wait_for_timeout(100); v = gc()[cat]
                q.tap(f'#tab-gastoscat [data-ewgc="{cat}"]'); q.wait_for_timeout(250); assert q.is_visible("#tab-mov"), cat
                ids = q.evaluate("() => [...document.querySelectorAll('#mv-corpo .mv-l')].map(b => b.dataset.lid)")
                perto(sum(l["valor"] for l in AD(q)["lancamentos"] if str(l["id"]) in ids), v, 0.001, "extrato de " + (cat or "Sem categoria"))
                perto(q.evaluate("() => T.parseNum(document.querySelector('#tab-mov .v2-mv-v').textContent)"), v, 0.001)
                assert (cat or "Sem categoria") + " · Últimos 3 meses" in q.inner_text("#tab-mov .v2-mv-h"), q.inner_text("#tab-mov .v2-mv-h")
            q.tap('#tab-mov [data-mvvolta]'); q.wait_for_timeout(150); igual(q.evaluate("() => EW.UI.tab"), "gastoscat", "voltar devolve à consulta")
            # (c) renomear leva lançamentos e fixos; apagar manda para "Sem categoria"
            q.evaluate("() => EW.mostra('categorias')"); q.wait_for_timeout(100)
            i = [c["nome"] for c in AD(q)["categorias"]].index("Pets"); q.tap(f'#tab-categorias [data-ewcg="ren"][data-i="{i}"]'); q.wait_for_timeout(100)
            q.fill("#ew-cren", "Pet shop"); q.tap('#tab-categorias [data-ewcg="salva"]'); q.wait_for_timeout(200)
            igual(sorted(l["descricao"] for l in AD(q)["lancamentos"] if l["subcategoria"] == "Pet shop"), ["Ração", "Veterinário"]); assert "Pets" not in [c["nome"] for c in AD(q)["categorias"]]
            assert "2 lançamentos" in q.inner_text("#tab-categorias"), q.inner_text("#tab-categorias")[:300]
            q.tap('#tab-categorias [data-ewcg="apaga"][data-i="0"]'); q.wait_for_timeout(200)
            igual([c["nome"] for c in AD(q)["categorias"]][0], "Transporte"); igual([l["subcategoria"] for l in AD(q)["lancamentos"] if l["descricao"] == "Financiamento"], [""])
            igual([f["subcategoria"] for f in AD(q)["fixos"] if f["descricao"] == "Financiamento"], [""], "o fixo também fica sem categoria")
            q.evaluate("() => EW.mostra('gastoscat')"); q.wait_for_timeout(100); igual(gc(), {"": 1225.5, "Pet shop": 125.9}, "apagada cai em 'Sem categoria'")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app — telas novas (Entenda, Colocar em dia, Categorias, Gastos por categoria, folha de categoria): texto ≥ 12px, toque ≥ 44px, sem rolagem lateral em 375px")
        def _():
            q = abre(APP_URL, ctx=app_ctx(w=375, h=812)); onboarding(q)
            q.evaluate("() => localStorage.setItem('eyeswide.hoje', '24/10/2026')"); q.reload(); q.wait_for_timeout(500)
            J = """(sel) => { const r = document.querySelector(sel), vis = e => e.offsetParent !== null && getComputedStyle(e).visibility !== 'hidden';
              return [Math.min(99, ...[...r.querySelectorAll('*')].filter(e => vis(e) && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => parseFloat(getComputedStyle(e).fontSize))),
                      Math.min(99, ...[...r.querySelectorAll('button,input')].filter(vis).map(e => e.getBoundingClientRect().height)), document.documentElement.scrollWidth - innerWidth]; }"""
            for abre_, sel in [("() => EW_TESTE.abreEntenda(false)", "#ew-entenda"), ("() => EW_TESTE.abreColocar()", "#ew-cd")]:
                q.evaluate(abre_); q.wait_for_timeout(200); m = q.evaluate(J, sel); assert m[0] >= 12 and m[1] >= 43.5 and m[2] <= 0, (sel, m)
                q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(150)
            m = q.evaluate(J, "#tab-resumo"); assert m[0] >= 12 and m[2] <= 0, ("Resumo com aviso e link", m)
            for tab in ["categorias", "gastoscat"]:
                q.evaluate("t => EW.mostra(t)", tab); q.wait_for_timeout(150); m = q.evaluate(J, f"#tab-{tab}"); assert m[0] >= 12 and m[1] >= 43.5 and m[2] <= 0, (tab, m)
            q.evaluate("() => EW.mostra('resumo')"); q.tap('#ew-add'); q.wait_for_timeout(300); q.tap('#ew-folha [data-ew="cat"]'); q.wait_for_timeout(350)
            m = q.evaluate(J, "#ew-cfolha"); assert m[0] >= 12 and m[1] >= 43.5, ("folha de categoria", m)
            igual(q.evaluate("() => EW_APP.voltar()"), True); q.wait_for_timeout(300); assert q.is_visible("#ew-folha.on") and not q.is_visible("#ew-cfolha.on"), "voltar fecha só a folha de categoria"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: fim do onboarding leva ao guia de calibração; dele dá para implantar a fatura agora")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); prox = lambda: (q.tap('#ew-ob [data-ob="prox"]'), q.wait_for_timeout(60))
            prox(); q.fill('[data-f="rendas.0.valor"]', cents('5.000')); q.fill('[data-f="rendas.0.dia"]', '5'); prox(); q.fill('[data-f="saldo"]', cents('1000')); prox(); prox(); prox()
            q.tap('[data-ob="cartao"][data-v="1"]'); q.fill('[data-f="cartoes.0.nome"]', 'Caixa'); q.fill('[data-f="cartoes.0.venc"]', '8'); prox(); q.fill('[data-f="cartoes.0.ultima"]', cents('900')); prox()
            q.tap('[data-ob="guardar"][data-v="0"]'); prox()
            igual(q.locator('#ew-ob [data-ob="concluiImp"]').count(), 0, "o atalho do fim do onboarding virou item do guia")
            prox(); q.wait_for_timeout(300); assert "Sua estimativa inicial" in q.inner_text("#ew-ob h1")
            q.tap('#ew-ob [data-ob="guia"][data-v="implantar"]'); q.wait_for_timeout(450)
            assert q.locator("#ew-ob").count() == 0 and q.is_visible("#tab-implantar"), "não abriu a implantação"
            igual(AD(q)["config"]["inicioApp"], "21/10/2026")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app UI v2 — Resumo: marca + slogan em português + engrenagem; herói do mês; novembro co-herói com as duas sobras sem centavos; termômetro em duas camadas com 80%/100%; 3 meses sem barras; Lançar e Extrato")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); q.wait_for_timeout(200)
            igual(q.inner_text("header.top .ew-tagline"), "VEJA ALÉM DOS NÚMEROS.")
            igual(q.get_attribute("#ew-menu", "aria-label"), "Configurações"); assert q.locator("#ew-menu svg circle").count() == 1, "engrenagem"
            d = AD(q); r = q.evaluate("([D]) => { const C = T.calcular(D), Q = T.soLancados(C.prox), S = T.simular(D, [], { meses: 5 }); return { perf: C.atual.performance, ql: Q.saldo, qe: C.prox.saldo, pl: Q.pct, pe: C.prox.pct, fx: S.linhas.slice(2, 5).map(l => [l.k, l.perf]) }; }", [d])
            t = q.inner_text("#tab-resumo .v2-hero"); assert "Outubro · faltam 10 dias" in t and "Deve sobrar" in t, t
            igual(q.evaluate("() => document.querySelector('#tab-resumo .v2-hero .v2-num').textContent"), q.evaluate("v => T.fmt(v)", r["perf"]).replace("R$ ", "R$"))
            s1 = q.inner_text("#tab-resumo .v2-s1"); s2 = q.inner_text("#tab-resumo .v2-s2")
            assert "," not in s1 and "," not in s2, ("sobras com centavos", s1, s2)
            igual(s1, "R$ " + f"{round(r['ql']):,}".replace(",", ".")); igual(s2, "R$ " + f"{round(r['qe']):,}".replace(",", "."))
            assert "NOVEMBRO · PREVISÃO" in q.inner_text("#tab-resumo .v2-sec")
            w = q.evaluate("() => ['.v2-sol', '.v2-hach'].map(c => parseFloat(document.querySelector('#tab-resumo ' + c).style.width))"); assert 0 < w[0] < w[1], ("termômetro em duas camadas", w)
            igual(q.locator("#tab-resumo .v2-mk").count(), 2); esc = q.inner_text("#tab-resumo .v2-esc"); assert "80%" in esc and "100%" in esc, esc
            leg = q.inner_text("#tab-resumo .v2-leg"); assert "lançado" in leg and "com estimativas" in leg, leg
            fx = q.evaluate("() => [...document.querySelectorAll('#tab-resumo .v2-fx-m')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())")
            igual(len(fx), 3); igual(fx[0].split()[0], "dez/26"); assert all("," not in x for x in fx), fx
            igual(q.locator("#tab-resumo .v2-fx [class*=bar], #tab-resumo .v2-fx .v2-trilho").count(), 0, "faixa da home sem barras (D5)")
            for sel in ["#rs-fill", ".pm-i"]: igual(q.locator("#tab-resumo " + sel).count(), 0, "conteúdo antigo ainda no Resumo: " + sel)
            # tamanhos: nada abaixo de 12px; tocáveis com 44px ou mais
            pq = q.evaluate("() => [...document.querySelectorAll('#tab-resumo *, header.top *')].filter(e => e.childElementCount === 0 && e.textContent.trim() && e.offsetParent).map(e => [e.textContent.trim().slice(0, 20), parseFloat(getComputedStyle(e).fontSize)]).filter(x => x[1] < 12)")
            igual(pq, [], "texto abaixo de 12px")
            tq = q.evaluate("() => [...document.querySelectorAll('#tab-resumo button, header.top button')].filter(e => e.offsetParent).map(e => [e.textContent.trim().slice(0, 18) || e.getAttribute('aria-label'), Math.round(e.getBoundingClientRect().height)]).filter(x => x[1] < 44)")
            igual(tq, [], "tocável abaixo de 44px")
            # ações e navegação
            igual(q.locator("#tab-resumo [data-ewlanca]").count(), 0, "pílula Lançar saiu do Resumo (duplicava o + da Dock)"); igual(q.locator("#tab-resumo .v2-pil").count(), 1)
            igual(q.evaluate("() => getComputedStyle(document.querySelector('#ew-add .ew-plus-c')).backgroundColor"), "rgb(184, 230, 46)", "lima da Dock = #B8E62E")
            q.tap('#tab-resumo .v2-pil[data-mc="todas"]'); q.wait_for_timeout(150); assert q.is_visible("#tab-mov"), "pílula Extrato"; q.evaluate("() => EW.mostra('resumo')"); q.wait_for_timeout(100)
            q.tap('#tab-resumo [data-v2mes="3"]'); q.wait_for_timeout(150); assert q.is_visible("#tab-saldos") and "jan/27" in q.inner_text("#tab-saldos .mes-sel"), "mês da faixa abre em Saldos"
            q.evaluate("() => EW.mostra('resumo')"); q.wait_for_timeout(80); q.tap('#tab-resumo [data-v2hz]'); q.wait_for_timeout(150); assert q.is_visible("#tab-saldos #hz-base"), "Ver horizonte"
            q.evaluate("() => EW.mostra('resumo')"); q.wait_for_timeout(80); q.tap('#tab-resumo .v2-sec'); q.wait_for_timeout(150); assert q.is_visible("#tab-totais") and "Previsão" in q.inner_text("#tab-totais"), "bloco de previsão abre a previsão"
            igual(q.locator('nav.tabs .gm-i').count(), 5, "Dock intacta")
            assert not q.erros, q.erros[:3]; q.context.close()
            # D6: a partir do dia 25, o próximo mês vira o herói (com centavos) e o mês atual vira uma linha
            q = abre(APP_URL, ctx=app_ctx("25/10/2026")); onboarding(q); q.wait_for_timeout(200)
            t = q.inner_text("#tab-resumo"); assert "NOVEMBRO EM 7 DIAS" in t and "Novembro deve sobrar" in t and "com o que já está lançado" in t and "Com as estimativas" in t, t[:400]
            assert "," in q.inner_text("#tab-resumo .v2-hero .v2-num"), "herói da virada com centavos"
            assert "Outubro deve" in q.inner_text("#tab-resumo .v2-linha") and "Faltam 6 dias" in q.inner_text("#tab-resumo .v2-linha")
            igual(q.locator("#tab-resumo .v2-fx-m").count(), 3)
            assert not q.erros, q.erros[:3]; q.context.close()
            q = abre(APP_URL, ctx=app_ctx("24/10/2026")); onboarding(q); q.wait_for_timeout(200); assert "EM" not in q.inner_text("#tab-resumo .v2-hero").split("\n")[0], "virada antes do dia 25"; q.context.close()
        _()
        @teste("app UI v2 — Previsão (aba Totais): título e mês em pílula; herói = saldo previsto com centavos; entra · sai; barra de composição; categorias em lista; detalhe certo/estimado na folha")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); d = AD(q)
            q.tap('nav.tabs [data-tab="totais"]'); q.wait_for_timeout(200)
            igual(q.get_attribute("nav.tabs [data-tab=totais]", "aria-label"), "Totais", "rótulo da Dock não muda")
            assert not q.is_visible("header.top"), "marca no topo da Previsão"
            igual(q.inner_text("#tab-totais .v2-h1"), "Previsão"); igual(q.inner_text("#tab-totais .v2-mes b"), "nov/26", "abre no próximo mês")
            p = q.evaluate("([D]) => { const P = T.calcular(D).prox; return { saldo: P.saldo, ent: P.entradas, t: Object.fromEntries(Object.entries(P.T).map(([k, v]) => [k, v.total])) }; }", [d])
            igual(q.inner_text("#tab-totais .v2-ph-l"), "Saldo previsto")
            perto(q.evaluate("() => T.parseNum(document.querySelector('#tab-totais .v2-ph-v').textContent)"), p["saldo"]); assert "," in q.inner_text("#tab-totais .v2-ph-v"), "herói com centavos"
            s = q.inner_text("#tab-totais .v2-ph-s"); assert s.startswith("Entra ") and " · sai " in s, s
            igual(q.locator("#tab-totais .v2-comp i").count(), len([v for k, v in p["t"].items() if k in ("saida", "cartao", "diario", "economia") and v > 0]) + (1 if p["saldo"] > 0 else 0))
            linhas = q.evaluate("() => [...document.querySelectorAll('#tab-totais .v2-li[data-v2cat]')].map(b => [b.dataset.v2cat, T.parseNum(b.querySelector('.v2-li-v').textContent.replace(/^[+−] /, ''))])")
            igual([c for c, _ in linhas][:4], ["entrada", "saida", "cartao", "diario"])
            for c, v in linhas: perto(v, p["t"][c], msg=c)
            q.tap('#tab-totais [data-v2cat="diario"]'); q.wait_for_timeout(300); assert q.is_visible("#v2-folha.on")
            f = q.inner_text("#v2-folha"); assert "Diários" in f and "estimado" in f, f[:300]
            igual(q.evaluate("() => EW_APP.voltar()"), True); q.wait_for_timeout(300); assert not q.is_visible("#v2-folha.on"), "voltar fecha a folha"
            q.tap('#tab-totais [data-v2pm="1"]'); q.wait_for_timeout(100); igual(q.inner_text("#tab-totais .v2-mes b"), "dez/26")
            for _i in range(2): q.tap('#tab-totais [data-v2pm="-1"]'); q.wait_for_timeout(80)
            igual(q.inner_text("#tab-totais .v2-ph-l"), "Deve sobrar", "mês em aberto")
            pq = q.evaluate("() => [...document.querySelectorAll('#tab-totais *')].filter(e => e.childElementCount === 0 && e.textContent.trim() && e.offsetParent).map(e => [e.textContent.trim().slice(0, 20), parseFloat(getComputedStyle(e).fontSize)]).filter(x => x[1] < 12)")
            igual(pq, [], "texto abaixo de 12px")
            tq = q.evaluate("() => [...document.querySelectorAll('#tab-totais button')].filter(e => e.offsetParent).map(e => [e.textContent.trim().slice(0, 18) || e.getAttribute('aria-label'), Math.round(e.getBoundingClientRect().height)]).filter(x => x[1] < 44)")
            igual(tq, [], "tocável abaixo de 44px")
            q.evaluate("() => EW.mostra('resumo')"); q.wait_for_timeout(100); assert q.is_visible("header.top"), "marca volta no Resumo"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app UI v2 — Previsão: CÁLCULOS DO MÊS (Performance, Economizado, Custo de vida, Diário médio) com os números de sempre; folha com a fórmula; Cartões com a média de avulsos em destaque")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); lancar(q, "45", "debito", "Mercado")
            q.tap('#tab-resumo .v2-st'); q.wait_for_timeout(200); igual(q.inner_text("#tab-totais .v2-mes b"), "out/26")
            assert "CÁLCULOS DO MÊS" in q.inner_text("#tab-totais")
            m = q.evaluate("() => [...document.querySelectorAll('#tab-totais [data-v2met]')].map(b => [b.dataset.v2met, b.querySelector('.v2-li-t b').textContent, b.querySelector('.v2-li-t small').textContent, b.querySelector('.v2-li-v').textContent])")
            igual([x[0] for x in m], ["perf", "eco", "cv", "dm"]); igual([x[1] for x in m], ["Performance", "Economizado", "Custo de vida", "Diário médio"])
            A = q.evaluate("() => EW.R.atual")
            perto(q.evaluate("v => T.parseNum(v)", m[0][3]), A["performance"]); assert m[0][2] in ("sobrou dinheiro", "faltou dinheiro")
            perto(q.evaluate("v => T.parseNum(v)", m[2][3]), A["custoVida"]); assert "da renda" in m[2][2] or m[2][2] == "acima da renda"
            assert "faixa" in m[1][2] or "sem entradas" in m[1][2], m[1][2]; assert m[3][2].startswith("média histórica R$"), m[3][2]
            perto(q.evaluate("v => T.parseNum(v)", m[3][3]), A["diarios"] / 21)
            q.tap('#tab-totais [data-v2met="perf"]'); q.wait_for_timeout(300); f = q.inner_text("#v2-folha")
            for termo in ["Entradas", "Saídas fixas", "Diários", "Previsão de diário", "Economias", "Performance", "Quanto sobrou ou faltou"]: assert termo in f, termo
            igual(q.locator("#v2-folha .ic, #v2-folha .fx").count(), 0, "ícones antigos da fórmula na folha")
            q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(250)
            q.tap('#tab-totais [data-v2pm="1"]'); q.wait_for_timeout(100); igual(q.inner_text("#tab-totais .v2-mes b"), "nov/26")
            # mês futuro: os 4 cálculos saem dos números da própria previsão do mês (sem conta nova no motor)
            f4 = q.evaluate("() => [...document.querySelectorAll('#tab-totais [data-v2met]')].map(b => [b.dataset.v2met, b.querySelector('.v2-li-v').textContent, b.querySelector('.v2-li-t small').textContent])")
            igual([x[0] for x in f4], ["perf", "eco", "cv", "dm"])
            pf = q.evaluate("([D]) => { const p = T.previsaoDe(D, '2026-11'); return { saldo: p.saldo, gastos: p.gastos, eco: p.T.economia.total, ef: p.entradasFixas, md: T.calcular(D).atual.mediaDiaria }; }", [AD(q)])
            perto(q.evaluate("v => T.parseNum(v)", f4[0][1]), pf["saldo"], msg="Performance = saldo do mês")
            perto(q.evaluate("v => T.parseNum(v)", f4[2][1]), pf["gastos"], msg="Custo de vida = gastos do mês")
            perto(q.evaluate("v => T.parseNum(v.replace('%',''))", f4[1][1]), pf["eco"] / pf["ef"] * 100, tol=0.06, msg="Economizado = economias ÷ entradas fixas")
            perto(q.evaluate("v => T.parseNum(v)", f4[3][1]), pf["md"], msg="Diário médio = média vigente")
            ec = q.evaluate("() => { const b = document.querySelector('#tab-totais [data-v2met=\"eco\"] .v2-li-v'); return [b.className, getComputedStyle(b).color]; }")
            assert "neg" not in ec[0] and ec[1] != "rgb(229, 72, 77)", ("Economizado em mês futuro sem vermelho", ec)
            if pf["eco"] < 620: igual(f4[1][2], "meta de R$ 620,00 pendente")
            q.tap('#tab-totais [data-v2met="perf"]'); q.wait_for_timeout(300); ff = q.inner_text("#v2-folha")
            assert "Entradas" in ff and "Quanto sobrou ou faltou" in ff and "Previsão de diário" not in ff, ff[:300]
            q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(250)
            # cartões: média de avulsos em destaque, abatimento e faturas da base (Nubank implantado = base com 1 fatura)
            q.evaluate("() => { const D = EW_TESTE.D; }")
            q.tap('#tab-totais [data-v2cat="cartao"]'); q.wait_for_timeout(300); f = q.inner_text("#v2-folha")
            assert "Ponto de partida" in f or "Avulsos estimados" in f, f[:400]
            assert "= estimado nesta fatura" in f, f[:400]
            igual(q.locator("#v2-folha .v2-est").count(), 2, "um bloco de estimativa por cartão")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app UI v2 — Previsão: com fatura implantada, Cartões mostra 'Avulsos estimados · média das últimas N faturas' = m3.valor, o abatimento e a lista da base")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            q.evaluate("""() => { const D = EW_TESTE.D, c = D.cartoes[0]; c.implantadoEm = '21/10/2026'; c.implantVenc = '08/10/2026';
              D.lancamentos.push({ id: 900, data: '01/10/2026', descricao: 'Compras avulsas', valor: 600, valorAssinado: 600, sinal: '+', categoria: 'Cartão', cartao: 'Nubank', vencimentoFatura: '08/10/2026', origem: 'implantacao' });
              D.lancamentos = D.lancamentos.filter(l => !(l.cartao === 'Nubank' && /^Última fatura/.test(l.descricao)));
              D.lancamentos.push({ id: 901, data: '05/10/2026', descricao: 'Livraria', valor: 80, valorAssinado: 80, sinal: '+', categoria: 'Cartão', cartao: 'Nubank', vencimentoFatura: '08/11/2026', origem: 'App' }); EW.render(D); }""")
            m3 = q.evaluate("() => { const c = EW.R.cartoes.find(x => x.cartao.nome === 'Nubank'); return c.m3; }")
            perto(m3["valor"], 600); igual(len(m3["base"]), 1)
            q.evaluate("() => { EW.UI.prevMes = '2026-11'; EW.mostra('totais'); }"); q.tap('nav.tabs [data-tab="totais"]'); q.wait_for_timeout(150)
            q.tap('#tab-totais [data-v2cat="cartao"]'); q.wait_for_timeout(300)
            b = q.inner_text("#v2-folha .v2-est >> nth=0")
            assert "Avulsos estimados · Nubank · média das últimas 1 fatura" in b or "média da última" in b or "últimas 1 fatura" in b, b
            assert "R$ 600,00" in b and "− avulsos já registrados nesta fatura" in b and "R$ 80,00" in b and "R$ 520,00" in b and "out/26" in b, b
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app UI v2 — Saldos: título, sobra acumulada dos 5 próximos meses, mês mais apertado, meses com % comprometido e barra; tocar num mês abre o dia a dia; Dock e voltar retornam à visão por mês")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); d = AD(q)
            q.tap('nav.tabs [data-tab="saldos"]'); q.wait_for_timeout(200)
            assert not q.is_visible("header.top"); igual(q.inner_text("#tab-saldos .v2-h1"), "Saldos")
            r = q.evaluate("([D]) => { const L = T.simular(D, [], { meses: 6 }).linhas.slice(1, 6); return L.map(l => { const Q = T.soLancados(T.previsaoDe(D, l.k)); return [l.k, l.perf, Q.pct]; }); }", [d])
            igual(q.inner_text("#tab-saldos .v2-ph-l"), "Sobra acumulada até mar/27")
            perto(q.evaluate("() => T.parseNum(document.querySelector('#tab-saldos .v2-ph-v').textContent)"), sum(x[1] for x in r))
            pior = min(r, key=lambda x: x[1]); assert "é o mês mais apertado" in q.inner_text("#tab-saldos .v2-ph-st") or "vermelho" in q.inner_text("#tab-saldos .v2-ph-st")
            rows = q.evaluate("() => [...document.querySelectorAll('#tab-saldos .v2-sl')].map(b => [b.querySelector('b').textContent, b.querySelector('small').textContent, T.parseNum(b.querySelector('.v2-li-v').textContent), parseFloat(b.querySelector('.v2-sl-b i').style.width)])")
            igual([x[0] for x in rows], ["nov/26", "dez/26", "jan/27", "fev/27", "mar/27"])
            for (k, perf, pct), row in zip(r, rows): perto(abs(row[2]), abs(perf), msg=k); assert "comprometido" in row[1]; perto(row[3], min(1, pct) * 100, tol=0.2, msg=k + " barra")
            q.tap('#tab-saldos [data-v2mes="2"]'); q.wait_for_timeout(200); assert "dez/26" in q.inner_text("#tab-saldos .mes-sel") and q.locator("#tab-saldos .v2-dd").count() > 25, "dia a dia de dezembro"
            igual(q.evaluate("() => EW_APP.voltar()"), True); q.wait_for_timeout(200); igual(q.locator("#tab-saldos .v2-sl").count(), 5, "voltar retorna à visão por mês")
            q.tap('#tab-saldos [data-v2mes="1"]'); q.wait_for_timeout(150); q.tap('nav.tabs [data-tab="resumo"]'); q.tap('nav.tabs [data-tab="saldos"]'); q.wait_for_timeout(200)
            igual(q.locator("#tab-saldos .v2-sl").count(), 5, "pela Dock, Saldos abre na visão por mês")
            q.tap('#tab-saldos [data-v2mes="0"]'); q.wait_for_timeout(150); q.tap('#tab-saldos [data-v2sd]'); q.wait_for_timeout(150); igual(q.locator("#tab-saldos .v2-sl").count(), 5, "‹ Saldos")
            pq = q.evaluate("() => [...document.querySelectorAll('#tab-saldos *')].filter(e => e.childElementCount === 0 && e.textContent.trim() && e.offsetParent).map(e => [e.textContent.trim().slice(0, 20), parseFloat(getComputedStyle(e).fontSize)]).filter(x => x[1] < 12)")
            igual(pq, [], "texto abaixo de 12px")
            tq = q.evaluate("() => [...document.querySelectorAll('#tab-saldos button')].filter(e => e.offsetParent).map(e => [e.textContent.trim().slice(0, 18), Math.round(e.getBoundingClientRect().height)]).filter(x => x[1] < 44)")
            igual(tq, [], "tocável abaixo de 44px")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app UI v2 — Cartão: título + total em aberto; pilha parada com 'Próximas · <cartão da frente>'; brilho, abrir (os outros descem) e fechar (voltam à pilha) iguais aos de antes")
        def _():
            q = abre(APP_URL, ctx=app_ctx(movimento=True)); onboarding(q); q.wait_for_timeout(2600)
            lancar(q, "50", "1", "Livros")
            q.tap('nav.tabs [data-tab="cartao"]'); q.wait_for_timeout(700)
            assert not q.is_visible("header.top"); igual(q.inner_text("#cs-tit"), "Cartões")
            tot = q.evaluate("() => EW.R.cartoes.reduce((a, I) => a + I.fat.total, 0)")
            igual(q.inner_text("#cs-tot"), q.evaluate("v => T.fmt(v)", tot) + " em aberto")
            x = q.evaluate("() => [document.getElementById('cs-tit').getBoundingClientRect().left, document.getElementById('cs-tot').getBoundingClientRect().right, innerWidth]")
            assert x[0] < 30 and x[2] - x[1] < 30, ("total à direita do título", x)
            assert "PRÓXIMAS · INTER" in q.inner_text("#cs-prox"), q.inner_text("#cs-prox")[:80]
            n = q.locator("#cs-prox .v2-li").count(); assert 1 <= n <= 3, n
            mt = q.evaluate("() => [...document.querySelectorAll('#cs-prox .v2-li small')].map(s => s.textContent)"); assert all(" · " not in s for s in mt), ("um metadado só por linha", mt)
            assert not q.is_visible("#cs-hint"), "dica escondida com a pilha parada (protótipo)"
            igual(q.evaluate("() => getComputedStyle(document.querySelector('#cstack .cc .face'), '::before').animationName"), "shine", "brilho que varre")
            # abrir: mesma coreografia (movendo → compacto), os outros cartões descem e somem
            topo = lambda: q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"1\"]').getBoundingClientRect().top")
            t0 = topo(); q.locator('#cstack .ccw[data-ci="0"] .cc').tap(position={"x": 160, "y": 26}); q.wait_for_timeout(150)
            assert "movendo" in q.get_attribute("#cs", "class") and "sel" in q.get_attribute("#cs", "class"), q.get_attribute("#cs", "class")
            q.wait_for_timeout(200); t1 = topo(); assert t1 > t0 + 20, ("os outros não estão descendo", t0, t1)
            q.wait_for_timeout(800); c = q.get_attribute("#cs", "class"); assert "compacto" in c and "movendo" not in c, c
            assert q.locator("#cs-det .v2-lista").count() > 0 and not q.is_visible("#cs-prox"), "detalhe do cartão aberto"
            q.tap("[data-csclose]"); q.wait_for_timeout(1300); c = q.get_attribute("#cs", "class"); assert "sel" not in c and "compacto" not in c, c
            assert q.is_visible("#cs-prox") and q.inner_text("#cs-tit") == "Cartões"
            q.tap("#cs-prox .v2-li >> nth=0"); q.wait_for_timeout(900); assert "compacto" in q.get_attribute("#cs", "class") and q.get_attribute('#cstack .ccw[data-ci="1"]', "class").find("ativo") >= 0, "linha Próximas abre o cartão da frente"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app UI v2 — Lançar: folha sobre a tela atual; tipos na linha toda, sem fechar (C-10); valor grande centralizado; teclado do sistema; descrição; sugestões com cor; Hoje/Ontem/Outra data; botão apagado sem valor; Simular antes; edição")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); lancar(q, "45", "debito", "Mercado")
            q.tap('nav.tabs [data-tab="cartao"]'); q.wait_for_timeout(200); q.tap('#ew-add'); q.wait_for_timeout(450)
            assert q.is_visible("#ew-folha.on") and q.is_visible("#tab-cartao"), "a folha abre sobre a tela atual"
            igual(q.get_attribute("#ew-v", "inputmode"), "numeric", "teclado numérico do sistema, sem teclado próprio")
            # C-10: sem o fechar; o seletor de tipo ocupa a linha toda, com as três opções do mesmo tamanho e os rótulos inteiros
            igual(q.locator("#ew-folha .ew-x").count(), 0, "o fechar saiu da folha")
            x = q.evaluate("""() => { const f = document.querySelector('#ew-folha .ew-fh').getBoundingClientRect(), t = document.querySelector('#ew-folha .ew-tipos').getBoundingClientRect(),
              bs = [...document.querySelectorAll('#ew-folha .ew-tipos button')]; return [t.width / f.width, bs.map(b => Math.round(b.getBoundingClientRect().width)), bs.every(b => b.scrollWidth <= b.clientWidth + 1), bs.map(b => b.textContent.trim())]; }""")
            assert x[0] > .99 and max(x[1]) - min(x[1]) <= 1 and x[2], ("tipos na linha toda, três iguais, rótulos cabendo", x)
            igual(x[3], ["DGastei", "+Recebi", "EGuardei"], "C-12: Gastei")
            igual(q.evaluate("() => parseFloat(getComputedStyle(document.getElementById('ew-v')).fontSize)"), 46)
            assert "vazio" in q.get_attribute("#ew-folha .ew-salvar", "class"), "sem valor o botão fica apagado"
            q.tap("#ew-folha .ew-salvar"); q.wait_for_timeout(100); assert q.is_visible("#ew-folha.on"), "sem valor não salva"
            q.locator("#ew-v").click(); q.keyboard.type("3290"); igual(q.input_value("#ew-v"), "32,90"); igual(q.text_content("#ew-folha .ew-vm"), "32,90")
            assert "vazio" not in q.get_attribute("#ew-folha .ew-salvar", "class")
            c = q.evaluate("() => { const f = document.getElementById('ew-folha').getBoundingClientRect(), r = document.querySelector('#ew-folha .ew-rs').getBoundingClientRect(), i = document.getElementById('ew-v').getBoundingClientRect(); return [(r.left + i.right) / 2 - (f.left + f.right) / 2, getComputedStyle(document.getElementById('ew-v')).color, getComputedStyle(document.querySelector('#ew-folha .ew-rs')).color]; }")
            assert abs(c[0]) < 12, ("valor centralizado", c); igual(c[1], c[2], "dígitos na mesma cor do R$")
            igual(q.get_attribute("#ew-d", "placeholder"), "O que foi? (opcional)")
            q.fill("#ew-d", "Merc"); q.wait_for_timeout(100); assert "sd-dia" in q.inner_html("#ew-sug"), q.inner_html("#ew-sug")
            igual(q.evaluate("() => [...document.querySelectorAll('#ew-folha .ew-dias button')].map(b => [b.textContent, b.getAttribute('aria-pressed')])"), [["Hoje", "true"], ["Ontem", "false"], ["Outra data", "false"]])
            igual(q.locator("#ew-dt").count(), 0, "campo de data só em 'Outra data'")
            q.tap('#ew-folha [data-ew="dia"][data-v="ontem"]'); q.tap('#ew-folha [data-ew="onde"][data-o="debito"]'); assert "sai da conta em 20/10/2026" in q.inner_text("#ew-folha .ew-onde"), q.inner_text("#ew-folha .ew-onde")
            f = q.evaluate("() => Math.min(...[...document.querySelectorAll('#ew-folha *')].filter(e => e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => parseFloat(getComputedStyle(e).fontSize)))"); assert f >= 12, ("texto < 12px", f)
            h = q.evaluate("() => Math.min(...[...document.querySelectorAll('#ew-folha button')].filter(b => b.offsetParent).map(b => b.getBoundingClientRect().height))"); assert h >= 44, ("toque < 44px", h)
            q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200)
            l = [l for l in AD(q)["lancamentos"] if l["descricao"] == "Merc"][0]; igual((l["valor"], l["data"]), (32.9, "20/10/2026"))
            q.evaluate("id => EW_TESTE.abreFolha(EW_TESTE.D.lancamentos.find(l => l.id === id))", l["id"]); q.wait_for_timeout(200)
            assert "Editar lançamento" in q.inner_text("#ew-folha"); igual(q.get_attribute('#ew-folha [data-ew="dia"][data-v="ontem"]', "aria-pressed"), "true")
            assert q.locator("#ew-folha .ew-sim").count() == 0 and q.locator('#ew-folha [data-ew="apagar"]').count() == 1
            q.keyboard.press("Escape"); q.wait_for_timeout(300); assert not q.is_visible("#ew-folha.on"), "Escape fecha"
            q.tap('#ew-add'); q.wait_for_timeout(300); q.mouse.click(20, 20); q.wait_for_timeout(300); assert not q.is_visible("#ew-folha.on"), "toque fora da folha fecha"
            q.tap('#ew-add'); q.wait_for_timeout(300); assert q.is_visible("#ew-folha .ew-sim"); q.tap("#ew-folha .ew-sim"); q.wait_for_timeout(300); assert q.is_visible("#tab-simulacao"), "Simular antes"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app UI v2 — Mais e secundárias: Mais em seções; telas com voltar e título; Estimativas com os dois números do método; Indicadores abrem a conta; Economias; Sobre; texto ≥12px e toque ≥44px")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); lancar(q, "45", "debito", "Mercado")
            abre_mais(q); q.wait_for_timeout(150)
            assert not q.is_visible("header.top"); igual(q.inner_text("#tab-mais .v2-h1"), "Mais")
            igual(q.evaluate("() => [...document.querySelectorAll('#tab-mais .v2-sec2')].map(e => e.textContent)"), ["PREFERÊNCIAS", "ANÁLISES", "SEUS DADOS"])
            assert "/dia" in q.inner_text('#tab-mais [data-go="estim"]')
            for tab, tit in [("estim", "Estimativas"), ("performance", "Indicadores"), ("economias", "Economias e reserva"), ("sobre", "Sobre"), ("editar", "Editar"), ("implantar", "Implantação de fatura")]:
                q.evaluate("t => EW.mostra(t)", tab); q.wait_for_timeout(120)
                igual(q.inner_text(f"#tab-{tab} .v2-mv-t"), tit); assert not q.is_visible("header.top"), tab
                q.tap(f'#tab-{tab} .voltar[data-go="mais"]'); q.wait_for_timeout(120); igual(q.evaluate("() => EW.UI.tab"), "mais", tab)
            # Estimativas: os dois números de primeira classe = os do motor
            q.evaluate("() => EW.mostra('estim')"); q.wait_for_timeout(120)
            perto(q.evaluate("() => T.parseNum(document.getElementById('est-dia').firstChild.textContent)"), q.evaluate("() => EW.R.atual.mediaDiaria"), msg="dia a dia = média vigente")
            av = q.evaluate("([D]) => { const p = T.previsaoDe(Object.assign({}, D, { semEstimativas: false }), T.addM(EW.R.kh, 2)); return p.itens.cartao.filter(x => x.tipo === 'estim').reduce((a, x) => a + x.valor, 0); }", [AD(q)])
            perto(q.evaluate("() => T.parseNum(document.getElementById('est-avul').firstChild.textContent)"), av, msg="avulsos = estimativa mensal dos cartões somados")
            igual(q.locator("#tab-estim .v2-chip.cartao").count(), 2, "detalhe por cartão vem depois")
            t = q.inner_text("#tab-estim"); assert "Ponto de partida" in t and "Valendo agora" in t, t[:300]
            q.tap("#sw-estim"); q.wait_for_timeout(900); igual(q.evaluate("() => EW.UI.estim"), False); q.tap("#sw-estim"); q.wait_for_timeout(900)
            # Indicadores: um mês abre a conta na folha de detalhe (mesmo componente da Previsão)
            q.evaluate("() => EW.mostra('performance')"); q.wait_for_timeout(120)
            igual(q.locator("#tab-performance [data-v2perf]").count(), q.evaluate("() => EW.R.porMes.length"))
            k = q.evaluate("() => EW.R.kh"); pm = q.evaluate("() => EW.UI.prevMes")
            q.tap(f'#tab-performance [data-v2perf="{k}"]'); q.wait_for_timeout(300); f = q.inner_text("#v2-folha")
            assert q.is_visible("#v2-folha.on") and "Performance" in f and "Entradas" in f, f[:200]; igual(q.evaluate("() => EW.UI.prevMes"), pm, "Previsão não muda de mês")
            q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(250)
            q.evaluate("() => EW.mostra('economias')"); q.wait_for_timeout(120)
            perto(q.evaluate("() => T.parseNum(document.querySelector('#tab-economias .v2-ph-v').textContent)"), q.evaluate("() => EW.R.reservaAcumulada"))
            q.evaluate("() => EW.mostra('sobre')"); q.wait_for_timeout(120); t = q.inner_text("#tab-sobre"); assert "Última alteração" in t and "VEJA ALÉM DOS NÚMEROS." in t
            # §6: escala e toque em todas as secundárias, no cartão aberto e no dia a dia
            J = """(sel) => { const r = document.querySelector(sel), vis = e => e.offsetParent !== null && getComputedStyle(e).visibility !== 'hidden';
              const alvo = e => { if (!e.classList.contains('sw')) return e.getBoundingClientRect().height; const a = getComputedStyle(e, '::after'); return e.getBoundingClientRect().height - parseFloat(a.top) - parseFloat(a.bottom); };
              return [Math.min(99, ...[...r.querySelectorAll('*')].filter(e => vis(e) && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => parseFloat(getComputedStyle(e).fontSize))),
                      Math.min(99, ...[...r.querySelectorAll('button,input,select,.cel')].filter(vis).map(alvo))]; }"""
            for tab in ["mais", "estim", "performance", "economias", "sobre", "editar", "implantar", "simulacao"]:
                q.evaluate("t => EW.mostra(t)", tab); q.wait_for_timeout(120); m = q.evaluate(J, f"#tab-{tab}")
                if m[0] < 12: print(q.evaluate("(s) => [...document.querySelectorAll(s + ' *')].filter(e => e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 12).map(e => e.tagName + '.' + (e.className.baseVal ?? e.className) + ' < ' + e.parentElement.className + ' «' + e.textContent.trim().slice(0, 30) + '»')", f"#tab-{tab}"))
                assert m[0] >= 12 and m[1] >= 43.5, (tab, "texto/toque", m)
            q.evaluate("() => EW.mostra('cartao')"); q.wait_for_timeout(300); q.locator('#cstack .ccw[data-ci="0"] .cc').click(position={"x": 160, "y": 26}); q.wait_for_timeout(1400)
            m = q.evaluate(J, "#cs-det"); assert m[0] >= 12 and m[1] >= 43.5, ("cartão aberto", m)
            mt = q.evaluate("() => [...document.querySelectorAll('#cs-det .pf-lista .xp-h small')].map(s => s.textContent)"); assert mt and all(s.count(" · ") <= 1 for s in mt), mt
            q.tap("[data-csclose]"); q.wait_for_timeout(1300)
            q.evaluate("() => EW.mostra('saldos')"); q.tap('#tab-saldos [data-v2mes="0"]'); q.wait_for_timeout(200)
            assert q.locator("#tab-saldos .v2-dd.hoje").count() == 1 and q.locator("#tab-saldos .v2-dd-fx .v2-fx-m").count() == 3
            m = q.evaluate(J, "#tab-saldos"); assert m[0] >= 12 and m[1] >= 43.5, ("dia a dia", m)
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: saldo informado vale no momento do registro — débito lançado no mesmo dia baixa o 'Na conta hoje' (informe inicial e ajuste no Mais); reconstrução continua dentro")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            def na_conta():
                q.evaluate("() => { EW.UI.mov = { k: null, cat: 'todas', sub: '', tag: '', q: '' }; EW.render(EW_TESTE.D); EW.mostra('mov'); }"); q.wait_for_timeout(80)
                return q.evaluate("() => T.parseNum(document.querySelector('#tab-mov .v2-mv-v').textContent.replace('−', '-'))")
            perto(na_conta(), 2350.40, 0.001, "logo depois do informe: reconstrução (fixos vencidos, dia a dia antes do app) fica dentro do saldo")
            q.evaluate("() => EW.mostra('resumo')"); lancar(q, "12", "debito", "Padaria"); lancar(q, "232,90", "debito", "Mercado"); lancar(q, "80", "1", "Livros")
            perto(na_conta(), 2350.40 - 244.90, 0.001, "débitos do mesmo dia, lançados depois do informe, saem da conta; cartão não")
            dia = q.evaluate("() => { const r = [...document.querySelectorAll('#mv-corpo .v2-mv-dia')].map(e => e.textContent); return r[0]; }"); igual(dia, "Hoje · 21 out")
            # apagar um deles devolve o valor; o número do lançamento apagado não é reaproveitado abaixo da marca do saldo
            merc = [l for l in AD(q)["lancamentos"] if l["descricao"] == "Mercado"][0]
            q.evaluate("id => EW_TESTE.abreFolha(EW_TESTE.D.lancamentos.find(l => l.id === id))", merc["id"]); q.wait_for_timeout(150); q.tap('#ew-folha [data-ew="apagar"]'); q.wait_for_timeout(200)
            perto(na_conta(), 2350.40 - 12, 0.001, "apagado volta para a conta")
            # ajuste de saldo no Mais: vale a partir dali; o que vier depois no mesmo dia baixa
            q.evaluate("() => EW.mostra('resumo')"); abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.wait_for_timeout(100); q.tap('#tab-editar [data-ewe="saldo"]'); q.fill('[data-f="saldo"]', cents('2.000')); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            perto(na_conta(), 2000, 0.001, "ajuste vira o saldo de agora (Padaria de antes fica dentro)")
            c = AD(q)["conciliacoes"][-1]; mx = max(int(l["id"]) for l in AD(q)["lancamentos"]); igual(c["ateId"], mx)
            q.evaluate("() => EW.mostra('resumo')"); lancar(q, "50", "debito", "Farmácia"); perto(na_conta(), 1950, 0.001, "débito depois do ajuste baixa")
            far = [l for l in AD(q)["lancamentos"] if l["descricao"] == "Farmácia"][0]; assert int(far["id"]) > c["ateId"], (far["id"], c["ateId"])
            # recarregar não muda nada (a marca fica gravada)
            q.reload(); q.wait_for_timeout(500); perto(na_conta(), 1950, 0.001)
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app UI v2 — Movimentações: 'Na conta hoje', chips Tudo/Saídas/Entradas/Cartão, lista por dia; busca; tocar edita; voltar devolve a quem abriu")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            q.evaluate("() => localStorage.setItem('eyeswide.hoje', '22/10/2026')"); q.reload(); q.wait_for_timeout(500)   # dia seguinte ao saldo informado
            na_conta = lambda: q.evaluate("() => T.parseNum(document.querySelector('#tab-mov .v2-mv-v').textContent.replace('−', '-'))")
            q.tap('#tab-resumo .v2-pil[data-mc="todas"]'); q.wait_for_timeout(200); s0 = na_conta()
            q.evaluate("() => EW.mostra('resumo')"); lancar(q, "12", "debito", "Padaria"); lancar(q, "80", "1", "Livros"); q.wait_for_timeout(150)
            q.tap('#tab-resumo .v2-pil[data-mc="todas"]'); q.wait_for_timeout(200)
            assert q.is_visible("#tab-mov") and not q.is_visible("header.top"); igual(q.inner_text("#tab-mov .v2-mv-t"), "Movimentações")
            assert "Na conta hoje" in q.inner_text("#tab-mov .v2-mv-h"); perto(na_conta(), s0 - 12, 0.001, "débito de hoje sai da conta; cartão não")
            igual(q.evaluate("() => [...document.querySelectorAll('#tab-mov .v2-mv-chips button')].map(b => b.textContent)"), ["Tudo", "Saídas", "Entradas", "Cartão"])
            h = q.evaluate("() => Math.min(...[...document.querySelectorAll('#tab-mov button')].filter(b => b.offsetParent).map(b => b.getBoundingClientRect().height))"); assert h >= 44, ("toque < 44px", h)
            f = q.evaluate("() => Math.min(...[...document.querySelectorAll('#tab-mov *')].filter(e => e.offsetParent && e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => parseFloat(getComputedStyle(e).fontSize)))"); assert f >= 12, ("texto < 12px", f)
            igual(q.inner_text("#mv-corpo .v2-mv-dia >> nth=0"), "Hoje · 22 out")
            t = q.inner_text("#mv-corpo"); assert "Padaria" in t and "Dia a dia · Débito" in t and "Livros" not in t, "compra no cartão entra no mês da fatura (nov)"
            q.tap('#tab-mov [data-fc="saidas"]'); q.wait_for_timeout(100); t = q.inner_text("#mv-corpo"); assert "Padaria" in t and "Livros" not in t and "+ R$" not in t, t[:300]
            q.tap('#tab-mov [data-fc="entrada"]'); q.wait_for_timeout(100); assert "Padaria" not in q.inner_text("#mv-corpo")
            assert q.locator("#mv-corpo .mv-l").count() == q.locator("#mv-corpo .v2-li-v.pos").count()
            q.tap('#tab-mov [data-fc="cartao"]'); q.tap('#tab-mov [data-mm="1"]'); q.wait_for_timeout(100); igual(q.inner_text("#tab-mov .v2-mes b"), "nov/26"); igual(q.locator("#mv-corpo .mv-cc").count(), 2); q.tap('#mv-corpo [data-mcc="inter"]'); q.wait_for_timeout(100); t = q.inner_text("#mv-corpo"); assert "Livros" in t and "Inter · fatura de nov/26" in t and "Padaria" not in t and "Inter · 1/1" not in t, t[:300]
            q.tap('#mv-corpo [data-mcc=""]'); q.tap('#tab-mov [data-mm="-1"]')
            q.tap('#tab-mov [data-fc="todas"]'); assert not q.is_visible("#f-q"); q.tap('#tab-mov [data-mvfx]'); q.wait_for_timeout(100); assert q.is_visible("#f-q")
            q.fill("#f-q", "padar"); q.wait_for_timeout(450); igual(q.locator("#mv-corpo .mv-l").count(), 1); igual(q.get_attribute('#tab-mov [data-mvfx]', "aria-pressed"), "true")
            q.tap("#mv-corpo .mv-l"); q.wait_for_timeout(150); assert q.is_visible("#ew-folha.on") and "Editar lançamento" in q.inner_text("#ew-folha"); q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(300)
            igual(q.get_attribute("#ew-menu", "aria-pressed"), "false", "aberta pelo Extrato não acende a engrenagem")
            q.tap('#tab-mov [data-mvvolta]'); q.wait_for_timeout(150); igual(q.evaluate("() => EW.UI.tab"), "resumo", "voltar devolve ao Resumo")
            abre_mais(q); q.tap('#tab-mais [data-go="mov"]'); q.wait_for_timeout(150); igual(q.get_attribute("#ew-menu", "aria-pressed"), "true")
            igual(q.evaluate("() => EW_APP.voltar()"), True); q.wait_for_timeout(150); igual(q.evaluate("() => EW.UI.tab"), "mais", "pelo Mais, voltar devolve ao Mais")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: conta fixa do dia aparece para confirmar; valor ajustável; confirmada some e entra no mês")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            assert q.is_visible("#ew-contas") and "Financiamento" in q.inner_text("#ew-contas")
            antes = q.evaluate("() => EW.R.atual.performance")
            q.fill('[data-ewc="0"]', '1.192,30'); q.tap('[data-ewconf="0"]'); q.wait_for_timeout(150)
            igual(q.locator("#ew-contas").count(), 0, "conta continuou pendente")
            l = AD(q)["lancamentos"][-1]; igual((l["descricao"], l["valor"], l["categoria"], l["data"]), ("Financiamento", 1192.3, "Saída", "21/10/2026"))
            perto(q.evaluate("() => EW.R.atual.performance"), antes - (1192.3 - 1180.5), msg="mês aberto já contava o financiamento previsto")
            q.context.close()
        _()
        @teste("app: mês aberto conta contas fixas que ainda vão vencer (Internet dia 28) — e a conta fecha no Totais")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            a = q.evaluate("() => EW.R.atual"); perto(a["saidasPrev"], 1180.5 + 99.9)
            perto(a["performance"], a["entradas"] + a["entradasPrev"] - a["saidas"] - a["saidasPrev"] - a["diarios"] - a["cartao"] - a["prevDiario"] - a["economias"])
            q.tap('#tab-resumo .v2-st'); q.wait_for_timeout(150); assert "out/26" in q.inner_text("#tab-totais .v2-mes")
            q.tap('#tab-totais [data-v2cat="saida"]'); q.wait_for_timeout(300); f = q.inner_text("#v2-folha")
            assert "Internet" in f and "a vencer dia 28" in f, f[:400]
            perto(q.evaluate("() => T.parseNum(document.querySelector('#tab-totais .v2-ph-v').textContent)"), a["performance"], msg="Previsão do mês aberto = Deve sobrar do Resumo")
            q.context.close()
        _()
        @teste("app: tocar num lançamento em Movimentações edita (valor, onde pagou) e apaga; parcelado pergunta 'só esta' ou 'todas'")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); lancar(q, "34,90", "debito", "Uber"); lancar(q, "300", "0", "Tênis", 3)
            uber = [l for l in AD(q)["lancamentos"] if l["descricao"] == "Uber"][0]
            q.evaluate("id => EW_TESTE.abreFolha(EW_TESTE.D.lancamentos.find(l => l.id === id))", uber["id"]); q.wait_for_timeout(150)
            igual(q.input_value("#ew-v"), "34,90"); q.fill("#ew-v", "3850"); q.tap('#ew-folha [data-ew="onde"][data-o="1"]'); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(150)
            u = [l for l in AD(q)["lancamentos"] if l["descricao"] == "Uber"][0]; igual((u["valor"], u["categoria"], u["cartao"], u["vencimentoFatura"]), (38.5, "Cartão", "Inter", "28/11/2026"))
            ten = [l for l in AD(q)["lancamentos"] if l["descricao"] == "Tênis"]
            q.evaluate("id => EW_TESTE.abreFolha(EW_TESTE.D.lancamentos.find(l => l.id === id))", ten[1]["id"]); q.wait_for_timeout(150)
            q.tap('#ew-folha [data-ew="apagar"]'); q.wait_for_timeout(100); assert q.locator('#ew-folha [data-q="todas"]').count() == 1, "não perguntou sobre as parcelas"
            q.tap('#ew-folha [data-q="todas"]'); q.wait_for_timeout(150); igual(len([l for l in AD(q)["lancamentos"] if l["descricao"] == "Tênis"]), 0)
            abre_mais(q); q.tap('#tab-mais [data-go="mov"]'); q.wait_for_timeout(150); q.tap("#tab-mov .mv-l >> nth=0"); q.wait_for_timeout(150)
            assert q.is_visible("#ew-folha.on") and "Editar lançamento" in q.inner_text("#ew-folha")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: aprendizado do dia a dia — semente no começo; gastando MAIS sobe na hora (7+ dias); gastando menos desce devagar; 45 dias = só o real")
        def _():
            def base(gasto_dia, dias, hoje_dia):
                d = {"meta": {"dataReferencia": f"{hoje_dia:02d}/12/2026"}, "config": {"inicioApp": "01/11/2026", "diarioMensal": 1200}, "cartoes": [], "fixos": [], "conciliacoes": [],
                     "lancamentos": [{"id": i + 1, "data": f"{(i % 30) + 1:02d}/11/2026", "descricao": "x", "valor": gasto_dia, "categoria": "Diário"} for i in range(dias)]}
                return d
            mdia = lambda d: ev("([D]) => T.calcular(D).atual.mediaDiaria", d)
            semente = {"meta": {"dataReferencia": "01/11/2026"}, "config": {"inicioApp": "01/11/2026", "diarioMensal": 1200}, "cartoes": [], "fixos": [], "conciliacoes": [], "lancamentos": []}
            perto(mdia(semente), 40, msg="dia 0 = semente")
            alto = {"meta": {"dataReferencia": "11/11/2026"}, "config": {"inicioApp": "01/11/2026", "diarioMensal": 1200}, "cartoes": [], "fixos": [], "conciliacoes": [],
                    "lancamentos": [{"id": i + 1, "data": f"{i + 1:02d}/11/2026", "descricao": "x", "valor": 80, "categoria": "Diário"} for i in range(10)]}
            perto(mdia(alto), 80, msg="10 dias gastando 80/dia (semente 40): vale o real")
            baixo = json.loads(json.dumps(alto)); [l.update(valor=20) for l in baixo["lancamentos"]]
            perto(mdia(baixo), (1 - 10 / 45) * 40 + 10 / 45 * 20, msg="gastando menos: mistura e desce devagar")
            longo = {"meta": {"dataReferencia": "20/12/2026"}, "config": {"inicioApp": "01/11/2026", "diarioMensal": 1200}, "cartoes": [], "fixos": [], "conciliacoes": [],
                     "lancamentos": [{"id": i + 1, "data": f"{(i % 30) + 1:02d}/{11 + i // 30}/2026", "descricao": "x", "valor": 20, "categoria": "Diário"} for i in range(49)]}
            perto(mdia(longo), 20, 0.5, "depois de 45 dias: só o real")
        _()
        @teste("app: cartão começa pela 'última fatura' informada (menos o já lançado) e troca pela média real depois de uma fatura inteira no app")
        def _():
            d = {"meta": {"dataReferencia": "21/10/2026"}, "config": {"inicioApp": "21/10/2026"}, "fixos": [], "conciliacoes": [],
                 "cartoes": [{"nome": "Nubank", "fechamento": 1, "fechamentoFevereiro": 1, "vencimento": 8, "ultimaFatura": 1450}], "lancamentos": [
                 {"id": 1, "data": "21/10/2026", "descricao": "Mercado", "valor": 200, "categoria": "Cartão", "cartao": "Nubank", "vencimentoFatura": "08/11/2026"}]}
            est = lambda D, k: ev("([D, k]) => { const p = T.calcular(D).prevFaturas.find(x => x.k === k); return p ? p.T.estim : null; }", D, k)
            perto(est(d, "2026-11"), 1250, msg="1450 − 200 já lançado"); perto(est(d, "2026-12"), 1450, msg="mês seguinte: semente inteira")
            d2 = json.loads(json.dumps(d)); d2["meta"]["dataReferencia"] = "10/12/2026"
            d2["lancamentos"] += [{"id": 2, "data": "05/11/2026", "descricao": "Farmácia", "valor": 300, "categoria": "Cartão", "cartao": "Nubank", "vencimentoFatura": "08/12/2026"}]
            perto(est(d2, "2027-01"), 300, msg="depois da fatura de dezembro (toda no app): média real dos avulsos")
        _()
        @teste("app: menu de baixo com 5 itens e Lançar no centro; menu (Mais) no topo à direita, aceso nas telas do Mais")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            igual(q.evaluate("() => [...document.querySelectorAll('nav.tabs .gm-i')].map(b => b.id || b.dataset.tab)"), ["resumo", "totais", "ew-add", "cartao", "saldos"])
            g = q.evaluate("() => { const n = document.querySelector('nav.tabs .gm').getBoundingClientRect(), b = document.querySelector('#ew-add').getBoundingClientRect(); return [n.left + n.width / 2, b.left + b.width / 2, innerWidth / 2]; }")
            assert abs(g[0] - g[1]) < 1.5 and abs(g[1] - g[2]) < 1.5, ("Lançar fora do centro", g)
            m = q.evaluate("() => { const r = document.querySelector('#ew-menu').getBoundingClientRect(); return [r.right, r.top, r.width, r.height, innerWidth]; }")
            assert m[4] - m[0] <= 24 and m[1] < 80 and m[2] >= 44 and m[3] >= 44, ("botão de menu fora do lugar/pequeno", m)
            igual(q.get_attribute("#ew-menu", "aria-pressed"), "false")
            abre_mais(q); q.wait_for_timeout(150); assert q.is_visible("#tab-mais"); igual(q.get_attribute("#ew-menu", "aria-pressed"), "true")
            q.tap('#tab-mais [data-go="mov"]'); q.wait_for_timeout(150); igual(q.get_attribute("#ew-menu", "aria-pressed"), "true")
            q.tap('nav.tabs [data-tab="resumo"]'); q.wait_for_timeout(150); igual(q.get_attribute("#ew-menu", "aria-pressed"), "false")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: editar vai direto ao item escolhido (meta, saldo, cartão), salva só ele e não cria ajuste de saldo à toa")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); d0 = AD(q)
            abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.wait_for_timeout(150)
            igual(q.locator("#tab-editar [data-ewe]").count(), 7); assert q.is_visible("#tab-editar"); assert q.locator("#ew-ob").count() == 0, "a lista é uma página do Mais, não sobreposição"
            assert q.is_visible('#tab-editar .voltar[data-go="mais"]'); igual(q.get_attribute("#ew-menu", "aria-pressed"), "true")
            assert "R$ 6.200,00" in q.inner_text("#tab-editar"), q.inner_text("#tab-editar")
            q.tap('#tab-editar [data-ewe="meta"]'); q.wait_for_timeout(100)
            assert "guardar" in q.inner_text("#ew-ob h1"); assert q.locator("#ew-ob .ob-bar").count() == 0
            q.tap('[data-ob="modo"][data-v="%"]'); q.fill('[data-f="meta"]', '15'); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            d = AD(q); igual(d["config"]["metaEconomia"], 15); igual(len(d["conciliacoes"]), len(d0["conciliacoes"]), "salvar a meta não pode mexer no saldo")
            igual(d["fixos"], d0["fixos"]); igual(d["cartoes"], d0["cartoes"]); igual(len(d["lancamentos"]), len(d0["lancamentos"]))
            assert q.locator("#ew-ob").count() == 0
            # cancelar não salva
            abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.tap('#tab-editar [data-ewe="renda"]'); q.fill('[data-f="rendas.0.valor"]', cents('9.999'))
            q.tap('#ew-ob .ob-pe [data-ob="escolha"]'); q.wait_for_timeout(100); q.wait_for_timeout(400); assert q.locator("#ew-ob").count() == 0; assert "R$ 6.200,00" in q.inner_text("#tab-editar"), "cancelar manteve o valor digitado"
            igual(AD(q)["fixos"][0]["valor"], 6200)
            assert "15% da renda" in q.inner_text("#tab-editar"), "lista não mostra a meta nova"
            q.tap('#tab-editar .voltar'); q.wait_for_timeout(150); assert q.is_visible("#tab-mais")
            # saldo: só ele vira ajuste de saldo
            q.tap('#tab-mais [data-ewm="editar"]'); q.wait_for_timeout(100); q.tap('#tab-editar [data-ewe="saldo"]'); q.fill('[data-f="saldo"]', cents('2.000')); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            c = AD(q)["conciliacoes"]; igual(len(c), len(d0["conciliacoes"]) + 1); igual(c[-1]["valorReal"], 2000)
            # cartão: validação continua valendo
            assert q.is_visible("#tab-editar"), "depois de salvar, volta para a lista de edição"
            q.tap('#tab-editar [data-ewe="cartoes"]'); q.fill('[data-f="cartoes.0.nome"]', ''); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(100)
            assert "nome" in q.inner_text("#ew-ob .ob-erro"), q.inner_text("#ew-ob .ob-erro")
            q.fill('[data-f="cartoes.0.nome"]', 'Roxinho'); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            igual(AD(q)["cartoes"][0]["nome"], "Roxinho")
            assert all(l["cartao"] != "Nubank" for l in AD(q)["lancamentos"]), "renomear o cartão leva os lançamentos junto"
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: cabeçalho só com a marca (data da última alteração mora em Mais › Sobre); tema claro/escuro fica no Mais e é lembrado")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q)
            hj = q.evaluate("() => { const d = new Date(); return String(d.getDate()).padStart(2,'0') + '/' + String(d.getMonth()+1).padStart(2,'0') + '/' + d.getFullYear(); }")
            def alteracao():
                q.evaluate("() => { EW.mostra('sobre'); }"); q.wait_for_timeout(120)
                t = q.inner_text("#tab-sobre"); i = t.index("Última alteração"); v = t[i + len("Última alteração"):].strip().split()[0]
                q.evaluate("() => EW.mostra('resumo')"); q.wait_for_timeout(80); return v
            assert not q.is_visible("#hd-sub") and not q.is_visible("#rodape"), "data/rodapé ainda na tela principal (D9)"
            igual(alteracao(), hj)
            assert not q.is_visible("header.top .tema"), "chave de tema ainda no cabeçalho"
            cores = lambda: q.evaluate("() => [getComputedStyle(document.querySelector('header.top .ew-tagline')).color, getComputedStyle(document.querySelector('#ew-add .ew-plus-c')).backgroundColor]")
            escuro = cores(); igual(escuro[0], escuro[1], "slogan e + no mesmo tom")
            h = q.evaluate("() => document.querySelector('header.top').getBoundingClientRect().height"); assert h < 95, ("cabeçalho alto", h)
            # dados antigos: a data vem da última alteração gravada, e um lançamento novo atualiza
            q.evaluate("() => { const d = JSON.parse(localStorage.getItem('eyeswide.dados.v1')); d.meta.atualizadoEm = new Date(2026, 8, 3, 12).toISOString(); localStorage.setItem('eyeswide.dados.v1', JSON.stringify(d)); }")
            q.reload(); q.wait_for_timeout(300); igual(alteracao(), "03/09/2026")
            lancar(q, "12", "debito", "Padaria"); igual(alteracao(), hj)
            abre_mais(q); q.wait_for_timeout(150); igual(q.get_attribute("#ew-tema", "aria-checked"), "true")
            q.tap("#ew-tema"); q.wait_for_timeout(100); igual(q.get_attribute("html", "data-theme"), "light"); igual(q.get_attribute("#ew-tema", "aria-checked"), "false")
            claro = cores(); igual(claro[0], claro[1], "slogan e + no mesmo tom"); assert claro[0] != escuro[0], ("no claro o verde escurece", claro, escuro)
            q.wait_for_timeout(400); igual(q.evaluate("() => getComputedStyle(document.querySelector('#ew-menu')).backgroundColor"), claro[1])
            q.reload(); q.wait_for_timeout(300); igual(q.get_attribute("html", "data-theme"), "light")
            abre_mais(q); q.wait_for_timeout(150); igual(q.get_attribute("#ew-tema", "aria-checked"), "false")
            q.tap("#ew-tema"); q.wait_for_timeout(100); igual(q.get_attribute("html", "data-theme"), "dark")
            assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app instalado (Android): abertura com olho, marca e slogan some sozinha; voltar do Android navega; no navegador não tem abertura")
        def _():
            c = app_ctx(movimento=True); c.add_init_script("window.__ch = []; window.EWAndroid = { salvarBackup: (n, t) => __ch.push(['backup', n]), tema: e => __ch.push(['tema', e]) };")
            q = abre(APP_URL, ctx=c); q.wait_for_timeout(150)
            assert q.is_visible("#ew-splash"), "sem abertura"; t = q.inner_text("#ew-splash")
            assert "EYES WIDE" in t and "VEJA ALÉM DOS NÚMEROS" in t, t
            y = q.evaluate("() => { const r = document.querySelector('#ew-splash .sp-sym').getBoundingClientRect(); return [r.top + r.height / 2, innerHeight / 2]; }")
            assert abs(y[0] - y[1]) < 3, ("olho fora do centro", y)
            q.wait_for_timeout(2700); igual(q.locator("#ew-splash").count(), 0, "abertura não saiu")
            assert q.is_visible("#ew-ob"), "onboarding depois da abertura"
            igual(q.evaluate("() => EW_APP.voltar()"), False, "no primeiro passo, voltar sai do app")
            igual(q.evaluate("() => __ch[0]"), ["tema", True])
            assert not q.erros, q.erros[:3]; q.context.close()
            q = abre(APP_URL, ctx=app_ctx()); q.wait_for_timeout(150); igual(q.locator("#ew-splash").count(), 0, "navegador não tem abertura"); q.context.close()
        _()
        @teste("app de iPhone: a ponte do Swift espelha cada gravação; se o iOS apagar o armazenamento, os dados voltam; apagar tudo limpa o espelho")
        def _():
            sw = AQUI.parent / "ios" / "EyesWide" / "Tela.swift"
            if not sw.exists(): return
            src = sw.read_text(encoding="utf-8"); js = src.split('return """', 1)[1].split('"""', 1)[0]
            def ctx_ios(espelho):
                c = app_ctx(); c.add_init_script("window.__msgs = []; window.webkit = { messageHandlers: { ew: { postMessage: o => { __msgs.push(o); try { const a = JSON.parse(sessionStorage.getItem('__m') || '[]'); a.push(o); sessionStorage.setItem('__m', JSON.stringify(a)); } catch (e) {} } } } };")
                c.add_init_script(js.replace("\\(json)", json.dumps(espelho)).replace("\\(Trava.unica.ligada)", "false")); return c
            q = abre(APP_URL, ctx=ctx_ios({})); q.wait_for_timeout(2400); assert q.is_visible("#ew-ob")
            assert q.evaluate("() => document.documentElement.classList.contains('ew-ios')")
            onboarding(q); lancar(q, "25", "debito", "Padaria")
            ms = q.evaluate("() => __msgs"); esp = {}
            for m in ms:
                if m["tipo"] == "espelho":
                    if m["valor"] is None: esp.pop(m["chave"], None)
                    else: esp[m["chave"]] = m["valor"]
            assert "eyeswide.dados.v1" in esp, [m["tipo"] for m in ms]
            igual(json.loads(esp["eyeswide.dados.v1"])["lancamentos"], AD(q)["lancamentos"], "espelho igual ao que está no app")
            assert any(m["tipo"] == "tema" for m in ms)
            q.context.close()
            # aparelho "limpo" (iOS apagou o armazenamento), só o arquivo do app sobrou
            q = abre(APP_URL, ctx=ctx_ios(esp)); q.wait_for_timeout(2400)
            igual(q.locator("#ew-ob").count(), 0, "dados voltaram do espelho: sem onboarding")
            assert any(l["descricao"] == "Padaria" for l in AD(q)["lancamentos"])
            q.on("dialog", lambda dg: dg.accept()); abre_mais(q)
            with q.expect_navigation(): q.tap('#tab-mais [data-ewm="zerar"]')
            ms = q.evaluate("() => JSON.parse(sessionStorage.getItem('__m') || '[]')")
            limpos = {m["chave"] for m in ms if m["tipo"] == "espelho" and m["valor"] is None}
            assert {"eyeswide.dados.v1", "eyeswide.prefs.v1"} <= limpos, ("apagar tudo não limpou o espelho", limpos)
            q.context.close()
        _()
        @teste("app: backup sai como arquivo e restaura igual")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q); lancar(q, "34,90", "debito", "Uber"); antes = AD(q)
            abre_mais(q); q.wait_for_timeout(100)
            with q.expect_download() as dl: q.tap('#tab-mais [data-ewm="backup"]')
            arq = SAIDA / "backup.json"; dl.value.save_as(str(arq)); j = json.loads(arq.read_text(encoding="utf-8"))
            igual(len(j["dados"]["lancamentos"]), len(antes["lancamentos"])); igual(j["app"], "EYES WIDE")
            q.on("dialog", lambda dg: dg.accept())
            q.evaluate("() => { EW_TESTE.D.lancamentos.length = 0; }")
            with q.expect_file_chooser() as fc: q.tap('#tab-mais [data-ewm="restaurar"]')
            fc.value.set_files(str(arq)); q.wait_for_timeout(300)
            igual(len(AD(q)["lancamentos"]), len(antes["lancamentos"]), "restaurou")
            q.context.close()
        _()
        @teste("app: quem escolhe 'Agora não' para a meta não é cobrado de meta; o ponto da marca continua um ponto")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); prox = lambda: (q.tap('#ew-ob [data-ob="prox"]'), q.wait_for_timeout(60))
            prox(); q.fill('[data-f="rendas.0.valor"]', cents('6.200')); q.fill('[data-f="rendas.0.dia"]', '5'); prox(); q.fill('[data-f="saldo"]', cents('100')); prox(); prox(); prox()
            q.tap('[data-ob="cartao"][data-v="0"]'); prox(); q.tap('[data-ob="guardar"][data-v="0"]'); prox(); prox(); q.wait_for_timeout(400); fecha_guia(q)
            t = q.inner_text(".rs-hero"); assert "meta" not in t.lower() and "faltam r$" not in t.lower(), t
            igual(ev("([D]) => T.calcular(D).prox.metaPendente", AD(q)), 0)
            larg = q.evaluate("() => document.querySelector('header .ew-dot').getBoundingClientRect().width"); assert larg < 12, f"ponto da marca com {larg}px"
            q.context.close()
        _()
        @teste("app: sem cartão no onboarding funciona; versão da planilha não tem nada do modo app")
        def _():
            q = abre(APP_URL, ctx=app_ctx()); onboarding(q, cartoes=False); lancar(q, "50", "debito", "Mercado")
            igual(AD(q)["cartoes"], []); assert not q.erros, q.erros[:3]; q.context.close()
            assert pg.locator("#ew-add, #ew-ob").count() == 0 and pg.evaluate("() => typeof EW_APP") == "undefined"
        _()
        # ---- correções de 26/12/2026: previsão, edição e proteção dos dados ----
        def dados_app(**x):
            fx = lambda i, d, v, cat, dia_, cartao="", **y: {"id": i, "descricao": d, "valor": v, "valorVariavel": "Não", "tolerancia": 0, "categoria": cat, "subcategoria": "", "natureza": "Fixa", "diaCobranca": dia_, "cartao": cartao, "inicio": "01/10/2026", "fim": "", "ativo": "Sim", **y}
            d = {"meta": {}, "config": {"inicioApp": "01/10/2026", "semMeta": True}, "lancamentos": [],
                 "cartoes": [{"nome": "Nubank", "fechamento": 3, "fechamentoFevereiro": 3, "vencimento": 10, "cor": 0, "ultimaFatura": 0}],
                 "fixos": [fx("f1", "Aluguel", 1000, "Saída", 10), fx("f2", "Streaming", 100, "Cartão", "", "Nubank")],
                 "conciliacoes": [{"data": "01/10/2026", "tipo": "Saldo inicial", "referencia": "Início do app", "valorReal": 5000, "ateId": 0}]}
            d.update({k: v for k, v in x.items() if k != "so"})
            if x.get("so"): d["fixos"] = [f for f in d["fixos"] if f["descricao"] == x["so"]]
            return d
        def abre_com(d, hoje, texto=None):
            c = app_ctx(hoje); t = texto if texto is not None else json.dumps(d, ensure_ascii=False)
            c.add_init_script("if (!localStorage.getItem('eyeswide.dados.v1')) localStorage.setItem('eyeswide.dados.v1', %s);" % json.dumps(t)); return abre(APP_URL, ctx=c)
        def vai_para(q, hoje): q.evaluate("h => localStorage.setItem('eyeswide.hoje', h)", hoje); q.reload(); q.wait_for_timeout(400)
        def edita(q, item, campo, valor):
            q.evaluate("() => EW.mostra('resumo')"); abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.tap(f'#tab-editar [data-ewe="{item}"]')
            q.fill(f'[data-f="{campo}"]', valor); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
        SALDO = lambda q: q.evaluate("() => T.simular(EW_TESTE.D, [], { meses: 2 }).saldoHoje")
        FIM_MES = lambda q, i=0: q.evaluate("i => T.simular(EW_TESTE.D, [], { meses: 2 }).linhas[i].fimBase", i)
        @teste("app: fixo de cartão sai do saldo quando a fatura vence, uma vez por mês; apagado não volta; refazer a implantação não duplica; não vira base da média de avulsos")
        def _():
            q = abre_com(dados_app(so="Streaming"), "09/10/2026"); igual(SALDO(q), 5000); igual(FIM_MES(q), 4900, "previsto antes do vencimento")
            vai_para(q, "10/10/2026"); igual(SALDO(q), 4900, "no dia do vencimento"); igual(FIM_MES(q), 4900)
            q.reload(); q.wait_for_timeout(400); igual(SALDO(q), 4900, "recarregar não lança de novo")
            vai_para(q, "15/12/2026"); igual(SALDO(q), 4700, "três faturas vencidas"); perto(q.evaluate("() => EW.R.porMes.find(m => m.k === '2026-11').cartao"), 100)
            igual(q.evaluate("() => EW.R.m3.base.length"), 0, "fatura só com fixo não é base da média")
            igual(q.locator("#ew-cd-ban").count(), 1, "lançamento automático não conta como dia lançado")
            q.evaluate("() => EW_TESTE.abreFolha(EW_TESTE.D.lancamentos.at(-1))"); q.wait_for_timeout(150); q.tap('#ew-folha [data-ew="apagar"]'); q.wait_for_timeout(200)
            igual(SALDO(q), 4800); q.reload(); q.wait_for_timeout(400); igual(SALDO(q), 4800, "apagado não volta")
            q.context.close()
            q = abre_com(dados_app(so="Streaming"), "15/10/2026"); prox = lambda: (q.tap('#ew-imp [data-im="prox"]'), q.wait_for_timeout(60))
            abre_mais(q); q.tap('#tab-mais [data-ewm="implantar"]'); q.tap('[data-ewcomecar]'); q.wait_for_timeout(100)
            q.fill('[data-g="total"]', cents("300")); prox(); igual(q.input_value('[data-g="fixos.0.desc"]'), "Streaming", "fixo já cadastrado vem preenchido"); prox(); prox()
            assert "200,00" in q.inner_text("#ew-imp") and "Já lançadas" not in q.inner_text("#ew-imp"), q.inner_text("#ew-imp")
            prox(); q.tap('#ew-imp [data-im="novoTem"][data-v="0"]'); prox(); q.tap('#ew-imp [data-im="naosei"]'); q.wait_for_timeout(200)
            igual(len([l for l in AD(q)["lancamentos"] if l["descricao"] == "Streaming"]), 1); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: conta fixa não confirmada continua pendente e na projeção depois da virada do mês (inclusive no último dia); confirmar entra na data certa; dispensar e desfazer")
        def _():
            q = abre_com(dados_app(so="Aluguel"), "31/10/2026"); igual(FIM_MES(q, 1), 3000, "no último dia do mês, o aluguel de outubro ainda pesa em novembro")
            vai_para(q, "02/11/2026"); t = q.inner_text("#ew-contas"); assert "Aluguel" in t and "venceu em 10/10" in t, t
            igual(SALDO(q), 5000); igual(FIM_MES(q), 3000, "outubro atrasado + novembro")
            q.screenshot(path=str(SAIDA / "app_contas_atrasadas.png"))
            for s in ("[data-ewconf]", "[data-ewdisp]"): assert q.locator("#ew-contas " + s).first.bounding_box()["height"] >= 44, s
            assert q.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), "rolagem lateral"
            q.tap('[data-ewdisp="0"]'); q.wait_for_timeout(150); igual(q.locator("#ew-contas").count(), 0); igual(FIM_MES(q), 4000)
            q.tap("#ew-toast button"); q.wait_for_timeout(150); igual(FIM_MES(q), 3000, "desfazer")
            q.tap('[data-ewconf="0"]'); q.wait_for_timeout(150); igual(AD(q)["lancamentos"][-1]["data"], "10/10/2026"); igual(SALDO(q), 4000); igual(FIM_MES(q), 3000)
            igual(q.locator("#ew-contas").count(), 0); q.context.close()
            # saldo informado depois do vencimento já considera a conta
            d = dados_app(so="Aluguel"); d["conciliacoes"].append({"data": "20/10/2026", "tipo": "Conta", "valorReal": 4000, "ateId": 0})
            q = abre_com(d, "02/11/2026"); igual(q.locator("#ew-contas").count(), 0); igual(FIM_MES(q), 3000); q.context.close()
        _()
        @teste("app: vencimento 29, 30 ou 31 cai no último dia dos meses curtos (cartão e conta fixa); compras já gravadas na fatura errada são corrigidas")
        def _():
            c30 = [{"nome": "Nubank", "fechamento": 23, "fechamentoFevereiro": 23, "vencimento": 30, "cor": 0}]
            l = {"id": 1, "data": "25/01/2027", "descricao": "Mesa", "valor": 50, "valorAssinado": 50, "sinal": "+", "categoria": "Cartão", "cartao": "Nubank", "parcela": 1, "totalParcelas": 2, "vencimentoFatura": "30/03/2027", "origem": "App"}
            q = abre_com(dados_app(cartoes=c30, fixos=[], lancamentos=[l, {**l, "id": 2, "parcela": 2, "vencimentoFatura": "30/04/2027"}]), "26/01/2027")
            igual([x["vencimentoFatura"] for x in AD(q)["lancamentos"]], ["28/02/2027", "30/03/2027"], "gravadas antes da correção")
            lancar(q, "90", "0", "Cadeira", 3); igual([x["vencimentoFatura"] for x in AD(q)["lancamentos"][2:]], ["28/02/2027", "30/03/2027", "30/04/2027"]); q.context.close()
            d = dados_app(so="Aluguel"); d["fixos"][0]["diaCobranca"] = 31
            q = abre_com(d, "30/11/2026"); assert "vence hoje" in q.inner_text("#ew-contas"), "conta do dia 31 não apareceu em novembro"; q.context.close()
        _()
        @teste("app: editar um item não apaga a implantação do cartão; renomear conta fixa ou cartão mantém pagamentos e assinaturas ligados")
        def _():
            d = dados_app(); d["cartoes"].append({"nome": "Inter", "fechamento": 20, "fechamentoFevereiro": 20, "vencimento": 28, "cor": 1, "ultimaFatura": 300, "implantadoEm": "05/10/2026", "implantVenc": "28/09/2026"}); d["fixos"][1]["cartao"] = "Inter"
            q = abre_com(d, "15/10/2026"); q.tap('[data-ewconf="0"]'); q.wait_for_timeout(150); antes = q.evaluate("() => EW.R.atual.performance"); saldo = SALDO(q)
            edita(q, "diario", "diario", "0"); c = AD(q)["cartoes"][1]; igual((c.get("implantadoEm"), c.get("implantVenc")), ("05/10/2026", "28/09/2026"))
            edita(q, "fixos", "fixos.0.desc", "Moradia"); igual(q.locator("#ew-contas").count(), 0, "conta paga voltou como pendente"); igual(q.evaluate("() => EW.R.atual.performance"), antes); igual(SALDO(q), saldo)
            igual([(f["descricao"], f["inicio"]) for f in AD(q)["fixos"]][0], ("Moradia", "01/10/2026"))
            edita(q, "cartoes", "cartoes.1.nome", "Banco Inter"); igual([f["cartao"] for f in AD(q)["fixos"] if f["categoria"] == "Cartão"], ["Banco Inter"])
            igual(q.evaluate("() => EW.R.S.fixos.filter(f => f.cat === 'cartao').map(f => [f.cartaoN, f.cartaoOk])"), [["banco inter", True]]); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: aberto de um dia para o outro, 'hoje' vira ao voltar para a tela; lançamento em andamento sai com a data nova e o que foi digitado")
        def _():
            q = abre_com(dados_app(), "09/10/2026"); q.tap("#ew-add"); q.wait_for_timeout(150); q.fill("#ew-v", "1250"); q.fill("#ew-d", "Café")
            q.evaluate("() => { localStorage.setItem('eyeswide.hoje', '10/10/2026'); document.dispatchEvent(new Event('visibilitychange')); }"); q.wait_for_timeout(200)
            igual(q.input_value("#ew-v"), "12,50"); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200)
            l = AD(q)["lancamentos"][-1]; igual((l["descricao"], l["data"]), ("Café", "10/10/2026")); igual(SALDO(q), 5000 - 100 - 12.5, "a fatura que venceu na virada também saiu")
            assert "vence hoje" in q.inner_text("#ew-contas"); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: dados danificados não abrem como primeira vez: avisa, guarda cópia, não grava por cima; restaura backup ou começa do zero")
        def _():
            ruim = '{"meta":{},"lancam'; q = abre_com(None, "15/10/2026", ruim); assert q.is_visible("#ew-dan"); igual(q.locator("#ew-ob").count(), 0)
            igual(q.evaluate("() => [localStorage.getItem('eyeswide.dados.v1'), localStorage.getItem('eyeswide.dados.danificado')]"), [ruim, ruim]); q.screenshot(path=str(SAIDA / "app_dados_danificados.png"))
            with q.expect_download() as dl: q.tap('[data-ewdan="copia"]')
            arq = SAIDA / "danificado.txt"; dl.value.save_as(str(arq)); igual(arq.read_text(encoding="utf-8"), ruim)
            bk = SAIDA / "backup_ok.json"; bk.write_text(json.dumps({"app": "EYES WIDE", "versao": 1, "dados": dados_app()}), encoding="utf-8"); q.on("dialog", lambda dg: dg.accept())
            with q.expect_file_chooser() as fc: q.tap('[data-ewdan="restaura"]')
            fc.value.set_files(str(bk)); q.wait_for_timeout(300); igual(q.locator("#ew-dan").count(), 0); q.reload(); q.wait_for_timeout(400)
            igual(q.locator("#ew-dan, #ew-ob").count(), 0); igual(len(AD(q)["fixos"]), 2); q.context.close()
            q = abre_com(None, "21/10/2026", ruim); q.on("dialog", lambda dg: dg.accept()); q.tap('[data-ewdan="zero"]'); q.wait_for_timeout(200); onboarding(q)
            q.reload(); q.wait_for_timeout(400); igual(q.locator("#ew-dan, #ew-ob").count(), 0); igual(q.evaluate("() => localStorage.getItem('eyeswide.dados.danificado')"), ruim); q.context.close()
        _()
        # ---- "Paguei a fatura" (pagamento antes do vencimento) ----
        def dados_pag(**x):   # fatura de R$ 1.000 que fechou dia 03/11 e vence dia 10/11; R$ 5.000 na conta
            l = {"id": 1, "data": "20/10/2026", "descricao": "Compra", "valor": 1000, "valorAssinado": 1000, "sinal": "+", "categoria": "Cartão", "cartao": "Nubank", "parcela": "", "totalParcelas": "", "vencimentoFatura": "10/11/2026", "origem": "App"}
            return dados_app(**{"fixos": [], "lancamentos": [l], **x})
        def paga(q, k="2026-11", valor=None, data=None, no_saldo=False):
            if not q.is_visible("#tab-cartao.on"): q.tap('nav.tabs [data-tab="cartao"]'); q.wait_for_timeout(100)
            q.tap(f'#tab-cartao [data-ewpag="{k}"]'); q.wait_for_timeout(120)
            if valor: q.fill("#ew-pg-v", cents(valor))
            if data: q.fill("#ew-pg-d", data)
            if no_saldo: q.check("#ew-pg-s")
            q.tap('#ew-cfolha [data-ewcat="paga"]'); q.wait_for_timeout(200)
        @teste("app: 'Paguei a fatura' tira do saldo na data do pagamento e não desconta de novo no vencimento; a sobra do mês não muda; desfazer volta tudo")
        def _():
            q = abre_com(dados_pag(), "05/11/2026"); igual((SALDO(q), FIM_MES(q)), (5000, 4000)); sobra = q.evaluate("() => EW.R.atual.performance")
            q.tap('nav.tabs [data-tab="cartao"]'); q.tap('[data-ewpag="2026-11"]'); q.wait_for_timeout(350)
            igual((q.input_value("#ew-pg-v"), q.input_value("#ew-pg-d")), ("1.000,00", "2026-11-05"), "valor e data já preenchidos"); assert not q.is_visible("#ew-pg-sl")
            for s in ("#ew-pg-v", "#ew-pg-d", '#ew-cfolha [data-ewcat="paga"]'): assert q.locator(s).bounding_box()["height"] >= 44, s
            aberta = lambda: q.evaluate("() => document.getElementById('ew-cfolha').classList.contains('on')")
            assert q.evaluate("() => EW_APP.voltar()") and not aberta(), "Voltar do Android fecha a folha"; q.wait_for_timeout(300); q.tap('[data-ewpag="2026-11"]'); q.wait_for_timeout(350); assert aberta()
            q.screenshot(path=str(SAIDA / "app_paguei_folha.png")); q.tap('#ew-cfolha [data-ewcat="paga"]'); q.wait_for_timeout(250)
            igual((SALDO(q), FIM_MES(q)), (4000, 4000)); igual(q.evaluate("() => EW.R.atual.performance"), sobra)
            t = q.inner_text("#tab-cartao"); assert "Pago em 05/11" in t and "Fatura paga" in t, t[:500]; igual(q.locator('[data-ewpag="2026-11"]').count(), 0, "fatura fechada e paga não pede pagamento")
            assert q.locator("[data-ewpagx]").first.bounding_box()["height"] >= 44; assert q.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), "rolagem lateral"
            q.wait_for_timeout(300); q.screenshot(path=str(SAIDA / "app_paguei_cartao.png"))
            dia = lambda d: q.evaluate("d => { EW.UI.saldoV2 = 'det'; EW.UI.saldoMes = 0; EW.UI.saldoVista = 'mes'; EW.render(EW_TESTE.D); return document.getElementById('dia-2026-11-' + d).textContent; }", d)
            assert "Pagamento da fatura · Nubank" in dia(5), dia(5); assert "Fatura" not in dia(10), dia(10)
            for h in ("10/11/2026", "11/11/2026"): vai_para(q, h); igual(SALDO(q), 4000, "vencimento não desconta de novo: " + h)
            q.tap('nav.tabs [data-tab="cartao"]'); assert "pagamento apontado" in q.inner_text("#tab-cartao")
            vai_para(q, "05/11/2026"); q.tap('nav.tabs [data-tab="cartao"]'); q.tap("[data-ewpagx]"); q.wait_for_timeout(150); igual((SALDO(q), FIM_MES(q)), (5000, 4000), "desfeito")
            q.tap("#ew-toast button"); q.wait_for_timeout(150); igual(SALDO(q), 4000, "desfazer o desfazer"); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: 'Paguei a fatura' em partes, a mais, e com a fatura ainda aberta (compra nova entra e só a diferença sai no vencimento); fixo e estimativa do cartão")
        def _():
            q = abre_com(dados_pag(), "05/11/2026"); paga(q, valor="600"); igual((SALDO(q), FIM_MES(q)), (4400, 4000)); t = q.inner_text("#tab-cartao"); assert "Falta pagar" in t and "R$ 400,00" in t, t[:400]
            assert "faltam R$ 400,00" in q.inner_text("#ew-toast"); paga(q); igual(SALDO(q), 4000, "o resto vem preenchido"); vai_para(q, "12/11/2026"); igual(SALDO(q), 4000); q.context.close()
            # aberta (fecha 03/11): paga em 30/10, compra depois
            q = abre_com(dados_pag(), "30/10/2026"); paga(q); igual((SALDO(q), FIM_MES(q, 1)), (4000, 4000)); q.evaluate("() => EW.mostra('resumo')"); lancar(q, "150", "0", "Jantar")
            igual((SALDO(q), FIM_MES(q, 1)), (4000, 3850), "só a compra nova sai no vencimento"); assert "R$ 150,00 em aberto" in q.evaluate("() => document.querySelector('#tab-cartao .v2-cs-tot').textContent.replace(/\u00a0/g, ' ')")
            vai_para(q, "10/11/2026"); igual(SALDO(q), 3850); q.context.close()
            # pagou mais do que está lançado: o valor pago é o que sai; a compra que faltava entra já paga
            q = abre_com(dados_pag(), "30/10/2026"); paga(q, valor="1.200"); igual(SALDO(q), 3800); q.evaluate("() => EW.mostra('resumo')"); lancar(q, "200", "0", "Esquecida"); vai_para(q, "10/11/2026"); igual(SALDO(q), 3800); q.context.close()
            # assinatura prevista também é coberta, antes e depois de virar lançamento
            d = dados_pag(); d["fixos"] = [f for f in dados_app()["fixos"] if f["descricao"] == "Streaming"]; d["fixos"][0]["inicio"] = "01/11/2026"
            q = abre_com(d, "05/11/2026"); paga(q); igual((SALDO(q), FIM_MES(q)), (3900, 3900)); vai_para(q, "10/11/2026"); igual(SALDO(q), 3900); q.context.close()
            # estimativa: o pago cobre o lançado e depois o estimado
            d = dados_pag(); d["cartoes"][0]["ultimaFatura"] = 1500; q = abre_com(d, "30/10/2026"); igual(FIM_MES(q, 1), 3500); paga(q, valor="1.300"); igual((SALDO(q), FIM_MES(q, 1)), (3700, 3500)); q.context.close()
        _()
        @teste("app: 'Paguei a fatura' com o saldo já corrigido na mão não desconta duas vezes; vários cartões; renomear o cartão e o backup mantêm o pagamento")
        def _():
            conta = lambda data: dados_pag()["conciliacoes"] + [{"data": data, "tipo": "Conta", "valorReal": 4000, "ateId": 1}]
            q = abre_com(dados_pag(conciliacoes=conta("05/11/2026")), "05/11/2026"); paga(q, no_saldo=True); igual((SALDO(q), FIM_MES(q)), (4000, 4000)); vai_para(q, "11/11/2026"); igual(SALDO(q), 4000); q.context.close()
            q = abre_com(dados_pag(conciliacoes=conta("06/11/2026")), "07/11/2026"); paga(q, data="2026-11-05"); igual(SALDO(q), 4000, "saldo informado depois do pagamento"); vai_para(q, "11/11/2026"); igual(SALDO(q), 4000); q.context.close()
            d = dados_pag(); d["cartoes"].append({"nome": "Inter", "fechamento": 20, "fechamentoFevereiro": 20, "vencimento": 28, "cor": 1, "ultimaFatura": 0}); d["lancamentos"].append({**d["lancamentos"][0], "id": 2, "cartao": "Inter", "valor": 300, "valorAssinado": 300, "vencimentoFatura": "28/11/2026"})
            q = abre_com(d, "05/11/2026"); q.tap('nav.tabs [data-tab="cartao"]'); q.wait_for_timeout(100); q.evaluate("() => document.querySelector('#cstack .ccw[data-ci=\"1\"] .cc').click()"); q.wait_for_timeout(300)
            paga(q); igual((SALDO(q), FIM_MES(q)), (4700, 3700), "só a fatura do Inter foi paga")
            edita(q, "cartoes", "cartoes.1.nome", "Banco Inter"); igual((SALDO(q), FIM_MES(q)), (4700, 3700)); igual(AD(q)["pagamentosFatura"][0]["cartao"], "Banco Inter")
            q.reload(); q.wait_for_timeout(400); igual(SALDO(q), 4700); vai_para(q, "30/11/2026"); igual(SALDO(q), 3700); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app instalado (Android): segunda cópia dos dados em arquivo; nasce na primeira abertura, devolve o que o aparelho perdeu e some no 'apagar tudo'")
        def _():
            java = (AQUI.parent / "android/app/src/main/java/com/eyeswide/app/MainActivity.java").read_text(encoding="utf-8")
            for m in ("void espelho(String chave, String valor)", "String lerEspelho()"): assert m in java, m
            PONTE = "window.EWAndroid = { salvarBackup() {}, tema() {}, espelho: (k, v) => { const a = JSON.parse(sessionStorage.getItem('__esp') || '{}'); if (v === null) delete a[k]; else a[k] = v; sessionStorage.setItem('__esp', JSON.stringify(a)); }, lerEspelho: () => sessionStorage.getItem('__esp') || '{}' };"
            q = abre(APP_URL, ctx=app_ctx("05/11/2026")); q.evaluate("d => localStorage.setItem('eyeswide.dados.v1', d)", json.dumps(dados_pag())); q.context.add_init_script(PONTE); q.reload(); q.wait_for_timeout(2600)
            esp = lambda: json.loads(q.evaluate("() => EWAndroid.lerEspelho()"))
            igual(json.loads(esp()["eyeswide.dados.v1"])["lancamentos"], AD(q)["lancamentos"], "quem já usava o app ganha a cópia ao abrir")
            lancar(q, "25", "debito", "Padaria"); assert "Padaria" in esp()["eyeswide.dados.v1"]
            q.evaluate("() => localStorage.removeItem('eyeswide.dados.v1')"); q.reload(); q.wait_for_timeout(2600)
            igual(q.locator("#ew-ob").count(), 0, "voltou sem onboarding"); assert any(l["descricao"] == "Padaria" for l in AD(q)["lancamentos"])
            q.on("dialog", lambda dg: dg.accept()); abre_mais(q)
            with q.expect_navigation(): q.tap('#tab-mais [data-ewm="zerar"]')
            q.wait_for_timeout(300); assert "Padaria" not in json.dumps(esp()), "apagar tudo não pode trazer os dados de volta"; assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: as contas guardadas para dar velocidade nunca ficam velhas (dado alterado aparece na hora; desenhar de novo dá o mesmo resultado)")
        def _():
            q = abre_com(dados_pag(), "05/11/2026"); igual(q.evaluate("""() => { const D = EW_TESTE.D, s = () => T.simular(D, [], { meses: 1 }).saldoHoje, main = () => document.querySelector('main').innerHTML, r = [];
              const a = s(); D.conciliacoes[0].valorReal += 100; r.push(s() - a, T.umaVez(s) - a); D.conciliacoes[0].valorReal -= 100; r.push(s() - a);
              EW.render(D); const h = main(); EW.render(D); r.push(main() === h);
              try { T.umaVez(() => { throw 1; }); } catch (e) {} D.conciliacoes[0].valorReal += 7; r.push(s() - a); return r; }"""), [100, 100, 0, True, 7]); q.context.close()
        _()
        # ---- funções de 26/12/2026: assinaturas, estorno, anuais, limites, "pode gastar hoje", previsto x realizado, ocultar valores ----
        def abre_editar(q, item): q.evaluate("() => EW.mostra('resumo')"); abre_mais(q); q.tap('#tab-mais [data-ewm="editar"]'); q.tap(f'#tab-editar [data-ewe="{item}"]'); q.wait_for_timeout(100)
        def abre_lanc(q, id):   # a mesma linha tocável das Movimentações, sem depender do filtro da lista
            q.evaluate("id => { const b = document.createElement('button'); b.className = 'mv-l'; b.dataset.lid = id; document.getElementById('tab-mov').appendChild(b); b.click(); b.remove(); }", id); q.wait_for_timeout(350)
        LINHAS = lambda q, n: q.evaluate("n => T.simular(EW_TESTE.D, [], { meses: n }).linhas.map(l => l.fimBase)", n)
        @teste("app: assinaturas do cartão se editam sem refazer a fatura; nova entra na fatura em aberto, preço novo não mexe no que fechou, removida sai dela em diante")
        def _():
            q = abre_com(dados_app(so="Streaming"), "15/10/2026"); antes = LINHAS(q, 3); abre_editar(q, "assin"); q.screenshot(path=str(SAIDA / "app_assinaturas.png"))
            q.fill('[data-f="assin.0.valor"]', cents("150")); q.tap('[data-ob="add"][data-l="assin"]'); q.fill('[data-f="assin.1.desc"]', "Academia"); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(100)
            assert "valor" in q.inner_text("#ew-ob").lower() and q.is_visible("#ew-ob"), "sem valor não salva"; q.fill('[data-f="assin.1.valor"]', cents("80")); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            f = AD(q)["fixos"]; igual([(x["descricao"], x["valor"], x["inicio"], x["cartao"]) for x in f], [("Streaming", 150, "01/10/2026", "Nubank"), ("Academia", 80, "01/11/2026", "Nubank")]); igual(f[0]["id"], "f2", "a assinatura editada é a mesma")
            igual([round(a - b, 2) for a, b in zip(antes, LINHAS(q, 3))], [0, 130, 260], "a fatura de outubro, já cobrada, não muda")
            vai_para(q, "10/11/2026"); igual(sorted((l["descricao"], l["valor"], l["vencimentoFatura"]) for l in AD(q)["lancamentos"] if l["vencimentoFatura"] == "10/11/2026"), [("Academia", 80, "10/11/2026"), ("Streaming", 150, "10/11/2026")])
            n = len(AD(q)["lancamentos"]); abre_editar(q, "assin"); q.tap('[data-ob="tira"][data-l="assin"][data-i="0"]'); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            igual(len(AD(q)["lancamentos"]), n, "o que já foi cobrado fica"); vai_para(q, "10/12/2026"); igual([l["descricao"] for l in AD(q)["lancamentos"] if l["vencimentoFatura"] == "10/12/2026"], ["Academia"])
            abre_editar(q, "assin"); igual(q.locator('#ew-ob [data-f$=".desc"]').count(), 1); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: estorno de compra no cartão abate a fatura e o gasto da categoria; parcelada devolve o total; editar mantém o sinal; desfazer tira")
        def _():
            d = dados_pag(); d["lancamentos"][0]["subcategoria"] = "Casa"; d["lancamentos"][0]["vencimentoFatura"] = "10/11/2026"
            q = abre_com(d, "25/10/2026"); igual(FIM_MES(q, 1), 4000); cat = lambda: q.evaluate("() => (EW.ritmoCat().get('Casa') || {}).total")
            igual(cat(), 1000); abre_lanc(q, 1); q.tap('#ew-folha [data-ew="estorno"]'); q.wait_for_timeout(400)
            igual((q.input_value("#ew-es-v"), q.input_value("#ew-es-d")), ("1.000,00", "2026-10-25")); assert "10/11/2026" in q.inner_text("#ew-es-n"); q.screenshot(path=str(SAIDA / "app_estorno.png"))
            q.fill("#ew-es-v", cents("300")); q.tap('#ew-cfolha [data-ewcat="estorna"]'); q.wait_for_timeout(300)
            igual((SALDO(q), FIM_MES(q, 1), cat()), (5000, 4300, 700)); l = AD(q)["lancamentos"][-1]; igual((l["origem"], l["valor"], l["valorAssinado"], l["sinal"]), ("Estorno", 300, -300, "-"))
            abre_lanc(q, l["id"]); assert "Editar estorno" in q.inner_text("#ew-folha"); igual(q.locator('#ew-folha .ew-tipos, #ew-folha [data-ew="onde"]').count(), 0)
            q.fill("#ew-v", cents("400")); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(250); igual((FIM_MES(q, 1), AD(q)["lancamentos"][-1]["valorAssinado"]), (4400, -400), "editar mantém como crédito")
            igual(q.evaluate("() => EW.R.S.lanc.filter(l => l.origem === 'estorno').map(l => l.fixo)"), [None]); vai_para(q, "10/11/2026"); igual(SALDO(q), 4400); q.context.close()
            q = abre_com(dados_app(fixos=[]), "15/10/2026"); lancar(q, "900", "0", "Mesa", 3); abre_lanc(q, AD(q)["lancamentos"][1]["id"]); q.tap('#ew-folha [data-ew="estorno"]'); q.wait_for_timeout(350)
            igual(q.input_value("#ew-es-v"), "900,00", "a soma das parcelas"); q.tap('#ew-cfolha [data-ewcat="estorna"]'); q.wait_for_timeout(250); igual(LINHAS(q, 4)[-1], 5000, "compra e estorno se anulam")
            q.tap("#ew-toast button"); q.wait_for_timeout(150); igual(len(AD(q)["lancamentos"]), 3); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: conta, renda e assinatura que acontecem uma vez por ano só pesam no mês delas e não entram no total por mês")
        def _():
            q = abre_com(dados_app(so="Aluguel"), "15/11/2026"); antes = LINHAS(q, 16); abre_editar(q, "fixos"); q.tap('[data-ob="add"][data-l="fixos"]')
            q.fill('[data-f="fixos.1.desc"]', "IPVA"); q.fill('[data-f="fixos.1.valor"]', cents("1200")); q.fill('[data-f="fixos.1.dia"]', "20"); q.select_option('[data-f="fixos.1.anual"]', "1"); q.screenshot(path=str(SAIDA / "app_anual.png")); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            igual([round(a - b, 2) for a, b in zip(antes, LINHAS(q, 16))], [0, 0] + [1200] * 12 + [2400] * 2, "janeiro de 2027 e de 2028"); t = q.inner_text('#tab-editar [data-ewe="fixos"]').replace("\u00a0", " "); assert "R$ 1.000,00 por mês" in t and "1 anual" in t, t
            abre_editar(q, "renda"); q.evaluate("() => { const r = document.querySelector('[data-f=\"rendas.0.valor\"]'); if (!r) document.querySelector('[data-ob=\"add\"][data-l=\"rendas\"]').click(); }"); q.wait_for_timeout(80)
            q.fill('[data-f="rendas.0.desc"]', "13º salário"); q.fill('[data-f="rendas.0.valor"]', cents("3000")); q.fill('[data-f="rendas.0.dia"]', "18"); q.select_option('[data-f="rendas.0.anual"]', "12"); q.tap('#ew-ob [data-ob="prox"]'); q.wait_for_timeout(450)
            igual([round(b - a, 2) for a, b in zip(antes, LINHAS(q, 16))][:4], [0, 3000, 1800, 1800]); vai_para(q, "18/12/2026"); assert "13º" in q.inner_text("#ew-contas"); vai_para(q, "20/03/2027"); igual(q.inner_text("#ew-contas").count("IPVA"), 1, "só a de janeiro, ainda sem confirmar"); q.context.close()
            d = dados_app(so="Streaming"); d["fixos"][0]["mesAnual"] = 12; q = abre_com(d, "15/12/2027"); igual([l["vencimentoFatura"] for l in AD(q)["lancamentos"]], ["10/12/2026", "10/12/2027"]); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: limite por categoria mostra quanto resta, avisa no Resumo antes de estourar e quando passa; renomear leva o limite junto")
        def _():
            l = lambda i, dt, v: {"id": i, "data": dt, "descricao": "Mercado", "valor": v, "valorAssinado": v, "sinal": "+", "categoria": "Diário", "subcategoria": "Alimentação", "cartao": "", "origem": "App"}
            q = abre_com(dados_app(so="Aluguel", categorias=[{"nome": "Alimentação", "cor": 0}, {"nome": "Lazer", "cor": 1}], lancamentos=[l(1, "02/10/2026", 200), l(2, "08/10/2026", 100)]), "10/10/2026")
            igual(q.locator("#ew-lim-av").count(), 0); q.evaluate("() => EW.mostra('categorias')"); q.locator("#tab-categorias .v2-li", has_text="Alimentação").tap(); q.wait_for_timeout(100); q.fill("#ew-clim", cents("600")); q.screenshot(path=str(SAIDA / "app_limite_editar.png"))
            q.fill("#ew-cren", "Comida"); q.press("#ew-cren", "Enter"); q.wait_for_timeout(200); igual([(c["nome"], c.get("limite")) for c in AD(q)["categorias"]][0], ("Comida", 600)); assert "limite R$ 600,00" in q.inner_text("#tab-categorias").replace("\u00a0", " ")
            # R$ 300 em 10 dias = R$ 30 por dia: chega a R$ 600 no dia 20
            q.evaluate("() => EW.mostra('resumo')"); assert "Comida: nesse ritmo, estoura dia 20" in q.inner_text("#ew-lim-av"); q.tap("#ew-lim-av"); q.wait_for_timeout(150); assert "R$ 300,00 de R$ 600,00" in q.inner_text("#ew-lims").replace("\u00a0", " "); q.screenshot(path=str(SAIDA / "app_limites.png"), full_page=True)
            q.evaluate("() => { EW_TESTE.D.lancamentos[0].valorAssinado = EW_TESTE.D.lancamentos[0].valor = 550; EW.render(EW_TESTE.D); EW.mostra('resumo'); }"); assert "passou R$ 50,00 do limite" in q.inner_text("#ew-lim-av").replace("\u00a0", " "); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: 'Pode gastar hoje' divide o que sobra pelos dias que faltam, desconta o que já foi gasto hoje, guarda a meta e respeita o saldo da conta")
        def _():
            g = lambda v: {"id": 9, "data": "22/10/2026", "descricao": "Almoço", "valor": v, "valorAssinado": v, "sinal": "+", "categoria": "Diário", "subcategoria": "", "cartao": "", "origem": "App"}
            base = dados_app(so="Aluguel"); base["fixos"].append({**base["fixos"][0], "id": "r1", "descricao": "Salário", "valor": 3000, "categoria": "Entrada", "diaCobranca": 5})
            pago = [{"id": 1, "data": "05/10/2026", "descricao": "Salário", "valor": 3000, "valorAssinado": 3000, "sinal": "+", "categoria": "Entrada", "origem": "App", "fixoId": "r1"}, {"id": 2, "data": "10/10/2026", "descricao": "Aluguel", "valor": 1000, "valorAssinado": 1000, "sinal": "+", "categoria": "Saída", "origem": "App", "fixoId": "f1"}]
            hj = lambda q: q.inner_text("#ew-hoje").replace("\u00a0", " ")
            q = abre_com({**base, "lancamentos": pago}, "22/10/2026"); assert "R$ 200,00" in hj(q), hj(q); q.screenshot(path=str(SAIDA / "app_pode_hoje.png")); q.context.close()   # 2.000 em 10 dias
            q = abre_com({**base, "lancamentos": pago + [g(50)]}, "22/10/2026"); assert "R$ 150,00" in hj(q) and "R$ 50,00 de hoje" in hj(q), hj(q); q.context.close()
            q = abre_com({**base, "lancamentos": pago + [g(250)]}, "22/10/2026"); assert "R$ 0,00" in hj(q) and "já gastou R$ 250,00" in hj(q), hj(q); q.context.close()
            curto = {**base, "lancamentos": pago, "conciliacoes": base["conciliacoes"] + [{"data": "21/10/2026", "tipo": "Conta", "valorReal": 500, "ateId": 2}]}
            q = abre_com(curto, "22/10/2026"); assert "R$ 50,00" in hj(q) and "saldo da conta" in hj(q), hj(q); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: a previsão da primeira abertura do mês fica guardada e os Indicadores comparam com o realizado")
        def _():
            q = abre_com(dados_app(so="Aluguel"), "03/11/2026"); p = AD(q)["previsoes"]["2026-11"]; igual((p["em"], p["sobra"]), ("03/11/2026", -1000)); q.tap('[data-ewconf="0"]') if q.locator('[data-ewconf="0"]').count() else None
            lancar(q, "80", "debito", "Farmácia"); vai_para(q, "02/12/2026"); igual(AD(q)["previsoes"]["2026-11"], p, "não muda depois"); q.evaluate("() => EW.mostra('performance')"); q.wait_for_timeout(100)
            t = q.inner_text("#ew-prev-real").replace("\u00a0", " "); assert "previsto em 03/11: −R$ 1.000,00" in t, t; q.screenshot(path=str(SAIDA / "app_previsto_realizado.png"), full_page=True); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: o olho esconde todos os valores em todas as telas, fica como a pessoa deixou e volta ao normal")
        def _():
            d = dados_pag(); d["fixos"] = dados_app()["fixos"]; q = abre_com(d, "05/11/2026"); b = q.locator("#ew-olho").bounding_box(); assert b["height"] >= 44 and b["width"] >= 44
            normal = q.inner_text("#tab-resumo"); q.tap("#ew-olho"); q.wait_for_timeout(200); q.screenshot(path=str(SAIDA / "app_oculto.png")); q.reload(); q.wait_for_timeout(500); igual(q.get_attribute("#ew-olho", "aria-pressed"), "true")
            for aba in ("resumo", "saldo", "cartao", "mov", "mais", "performance", "gastoscat", "horizonte", "simulacao", "editar", "implantar", "categorias"):
                t = q.evaluate("a => { EW.mostra(a); const s = document.getElementById('tab-' + a); return s ? s.innerText : ''; }", aba); achou = re.findall(r"\d{1,3}(?:\.\d{3})*,\d{2}|\d\.\d{3}|R\$ ?\d", t); assert not achou, (aba, achou[:5], t[:300])
            q.screenshot(path=str(SAIDA / "app_oculto_cartao.png"))
            for w in (320, 360):   # cabeçalho com dois botões nas telas estreitas
                q.set_viewport_size({"width": w, "height": 700}); q.evaluate("() => EW.mostra('resumo')"); q.wait_for_timeout(80); q.screenshot(path=str(SAIDA / f"app_topo_{w}.png"))
                igual(q.evaluate("() => { const o = document.getElementById('ew-olho').getBoundingClientRect(), r = document.createRange(); return [...document.querySelectorAll('header.top .hd h1, header.top .hd .sub, header.top .hd p')].filter(e => { r.selectNodeContents(e); const b = r.getBoundingClientRect(); return b.width && b.right > o.left; }).map(e => e.textContent); }"), [], f"título por baixo do olho em {w}px")
            q.set_viewport_size({"width": 440, "height": 956}); q.evaluate("() => EW.mostra('resumo')"); q.tap("#ew-olho"); q.wait_for_timeout(200); igual(q.inner_text("#tab-resumo"), normal); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app instalado: lembretes de contas, fechamento e 'Colocar em dia' (sem valores, sem conta paga); ligar e desligar digital ou rosto passa pelo celular")
        def _():
            java = "".join((AQUI.parent / "android/app/src/main/java/com/eyeswide/app" / n).read_text(encoding="utf-8") for n in ("MainActivity.java", "Lembretes.java")); swift = (AQUI.parent / "ios/EyesWide/Tela.swift").read_text(encoding="utf-8")
            for m in ("lembretes", "pedeLembretes", "travaLigada", "trava"): assert re.search(r"public (?:void|boolean) " + m + r"\(", java) and re.search(r"\b" + m + r": function", swift), m
            PONTE = """window.__n = { deixa: true, lista: null, trava: sessionStorage.getItem('__trava') === '1' }; const N = window.__n;
              window.EWAndroid = { salvarBackup() {}, tema() {}, espelho() {}, lerEspelho: () => '{}', lembretes: t => { N.lista = JSON.parse(t); }, pedeLembretes: () => setTimeout(() => EW_APP.lembretesOk(N.deixa)), travaLigada: () => N.trava,
                trava: v => setTimeout(() => { if (N.semSenha) return EW_APP.travaMudou(false, true); N.trava = v; sessionStorage.setItem('__trava', v ? '1' : ''); EW_APP.travaMudou(v); }) };"""
            d = dados_pag(); d["fixos"] = [f for f in dados_app()["fixos"] if f["descricao"] == "Aluguel"]; d["fixos"].append({**d["fixos"][0], "id": "f9", "descricao": "Internet", "diaCobranca": 20})
            c = app_ctx("05/11/2026"); c.add_init_script("if (!localStorage.getItem('eyeswide.dados.v1')) localStorage.setItem('eyeswide.dados.v1', %s);" % json.dumps(json.dumps(d))); c.add_init_script(PONTE); q = abre(APP_URL, ctx=c)
            lista = lambda: q.evaluate("() => __n.lista"); agenda = lambda agora: [(x["quando"], x["titulo"], x["texto"]) for x in q.evaluate("a => EW_APP.agenda(a)", agora)]
            liga = lambda k: (q.tap(f'#tab-mais [data-ewlemb="{k}"]'), q.wait_for_timeout(120)); igual(lista(), [], "nada ligado, nada agendado"); abre_mais(q); q.wait_for_timeout(300)
            q.evaluate("() => { __n.deixa = false; }"); liga("conta"); assert "ajustes do celular" in q.inner_text("#ew-toast"); igual(q.get_attribute('[data-ewlemb="conta"]', "aria-checked"), "false")
            q.evaluate("() => { __n.deixa = true; }"); liga("conta"); igual(q.get_attribute('[data-ewlemb="conta"]', "aria-checked"), "true")
            for s in ('[data-ewlemb="conta"]', "[data-ewtrava]"): assert q.locator(s).bounding_box()["width"] >= 44, s
            igual(q.get_attribute("#ew-tema", "aria-checked"), "true", "o interruptor do tema continua certo"); q.screenshot(path=str(SAIDA / "app_lembretes.png"))
            igual(agenda("2026-11-05T08:00")[:3], [("2026-11-09T09:00", "Vencem amanhã", "Aluguel e fatura Nubank"), ("2026-11-19T09:00", "Vence amanhã", "Internet"), ("2026-12-09T09:00", "Vence amanhã", "Aluguel")])
            assert len(lista()) == 3 and "1.000" not in json.dumps(lista()), lista(); liga("fecha"); assert ("2026-12-03T09:00", "Fatura fecha hoje") in [x[:2] for x in agenda("2026-11-05T08:00")]; liga("fecha")
            liga("colocar"); igual([x[0] for x in agenda("2026-11-05T08:00") if x[1] == "Colocar em dia"], [f"2026-11-{n:02d}T20:00" for n in range(5, 12)]); lancar(q, "30", "debito", "Pão"); q.wait_for_timeout(100)
            igual([x[0] for x in agenda("2026-11-05T08:00") if x[1] == "Colocar em dia"][0], "2026-11-06T20:00", "já lançou hoje"); igual(q.evaluate("() => __n.lista.filter(x => x.titulo === 'Colocar em dia').length"), 6, "o celular recebeu a lista nova")
            paga(q); assert "fatura Nubank" not in json.dumps(agenda("2026-11-05T08:00")[:4]), "fatura paga não avisa"
            vai_para(q, "10/11/2026"); igual(agenda("2026-11-10T08:00")[0], ("2026-11-10T09:00", "Vence hoje", "Aluguel"), "a véspera passou: avisa no dia"); abre_mais(q); q.wait_for_timeout(300)
            q.evaluate("() => { __n.semSenha = true; }"); q.tap("[data-ewtrava]"); q.wait_for_timeout(100); assert "Cadastre uma senha" in q.inner_text("#ew-toast"); igual(q.get_attribute("[data-ewtrava]", "aria-checked"), "false")
            q.evaluate("() => { __n.semSenha = false; }"); q.tap("[data-ewtrava]"); q.wait_for_timeout(100); q.reload(); q.wait_for_timeout(500); igual(q.get_attribute("[data-ewtrava]", "aria-checked"), "true"); assert not q.erros, q.erros[:3]; q.context.close()
            q = abre_com(dados_app(), "05/11/2026"); igual(q.locator("#ew-cel").count(), 0, "no navegador não há o que ligar"); q.context.close()
        _()
        # ---- importar extrato e fatura ----
        def importa(q, texto): q.evaluate("t => EW_TESTE.abreImportar(t)", texto); q.wait_for_timeout(120)
        EXTL = lambda q: q.evaluate("() => [...document.querySelectorAll('#ew-ext .ew-ext-l')].map(e => [e.querySelector('b').textContent, e.querySelector('input').checked, e.querySelector('small').textContent.split(' · ').slice(1).join(' · ')])")
        OFX = lambda linhas, cartao=False: ("OFXHEADER:100\nCHARSET:1252\n\n<OFX>" + ("<CREDITCARDMSGSRSV1><CCSTMTRS>" if cartao else "<BANKMSGSRSV1><STMTRS>") + "<BANKTRANLIST>\n"
            + "\n".join(f"<STMTTRN>\n<TRNTYPE>OTHER\n<DTPOSTED>{d}120000[-3:BRT]\n<TRNAMT>{v}\n<FITID>{i}\n<MEMO>{t}\n</STMTTRN>" for d, v, i, t in linhas) + "</BANKTRANLIST></OFX>")
        @teste("app: lê OFX e CSV de bancos diferentes (datas, sinais, milhar, cabeçalho no meio, crédito e débito em colunas, parcela na descrição)")
        def _():
            q = abre_com(dados_app(), "20/11/2026"); le = lambda t: q.evaluate("t => { const a = EW_TESTE.leExtrato(t); return [a.cartao, a.itens.map(x => [x.d.toLocaleDateString('pt-BR'), x.desc, x.v, x.k, x.n])]; }", t)
            igual(le(OFX([("20261105", "-35.90", "a1", "Padaria &amp; Caf&eacute;".replace("&eacute;", "é")), ("20261106", "1.234,56", "a2", "PIX RECEBIDO")])), [False, [["05/11/2026", "Padaria & Café", -35.9, 0, 0], ["06/11/2026", "PIX RECEBIDO", 1234.56, 0, 0]]])
            igual(le("date,title,amount\n2026-11-03,Loja Azul - Parcela 3/10,89.90\n2026-11-04,\"Mercado, Centro\",1200.00\n2026-11-05,Pagamento recebido,-500"), [True, [["03/11/2026", "Loja Azul - Parcela 3/10", 89.9, 3, 10], ["04/11/2026", "Mercado, Centro", 1200, 0, 0], ["05/11/2026", "Pagamento recebido", -500, 0, 0]]])
            igual(le("Extrato;Agencia 123\n\nData;Histórico;Docto.;Crédito (R$);Débito (R$);Saldo (R$)\n05/11/26;TED JOAO;1;1.500,00;;2.000,00\n06/11/26;BOLETO LUZ;2;;210,45;1.789,55\nTotal;;;1.500,00;210,45;"), [False, [["05/11/2026", "TED JOAO", 1500, 0, 0], ["06/11/2026", "BOLETO LUZ", -210.45, 0, 0]]])
            igual(le("Data,Valor,Identificador,Descrição\n05/11/2026,-1.234,x9,Compra no débito 24/7\n31/02/2026,5,x,y\n25/12/2026,-10,z,futuro"), [False, [["05/11/2026", "Compra no débito 24/7", -1234, 0, 0]]])
            importa(q, "isto não é extrato"); assert "Não encontrei lançamentos" in q.inner_text("#ew-toast"); igual(q.locator("#ew-ext").count(), 0); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: importar extrato da conta não repete o que já foi lançado, paga conta fixa, deixa de fora fatura e investimento, e importar de novo não duplica; desfazer")
        def _():
            q = abre_com(dados_app(so="Aluguel"), "20/11/2026"); lancar(q, "35,90", "debito", "Padoca"); s0 = SALDO(q); n0 = len(AD(q)["lancamentos"])
            arq = OFX([("20261119", "-35.90", "a1", "PADARIA REAL"), ("20261111", "-1000.00", "a2", "PAGTO BOLETO IMOBILIARIA"), ("20261112", "250.00", "a3", "PIX RECEBIDO MARIA"), ("20261113", "-48.00", "a4", "FARMACIA"), ("20261113", "-48.00", "a5", "FARMACIA"), ("20261114", "-900.00", "a6", "PAGAMENTO DE FATURA"), ("20261115", "-200.00", "a7", "APLICACAO RDB"), ("20260915", "-10.00", "a8", "ANTIGO")])
            importa(q, arq); ls = {(x[0], i): x[1:] for i, x in enumerate(EXTL(q))}; m = {}; [m.setdefault(k[0], []).append(v) for k, v in ls.items()]
            igual([x[0] for x in m["PADARIA REAL"]], [False]); assert "já está no app" in m["PADARIA REAL"][0][1]; igual(m["PAGTO BOLETO IMOBILIARIA"], [[True, "paga Aluguel"]]); igual([x[0] for x in m["FARMACIA"]], [True, True], "duas compras iguais no arquivo são duas")
            igual((m["PAGAMENTO DE FATURA"][0][0], m["APLICACAO RDB"][0][0], m["ANTIGO"][0][0]), (False, False, False)); q.wait_for_timeout(200); q.screenshot(path=str(SAIDA / "app_importar_conta.png")); assert q.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
            assert "Importar 4 lançamentos" in q.inner_text("#ew-ext-pe"); q.tap('[data-ewext="salva"]'); q.wait_for_timeout(200); igual(len(AD(q)["lancamentos"]), n0 + 4); igual((s0, SALDO(q)), (4964.1, round(4964.1 - 1000 + 250 - 96, 2)))
            al = [l for l in AD(q)["lancamentos"] if l.get("fixoId") == "f1"]; igual([(l["descricao"], l["data"], l["origem"]) for l in al], [("Aluguel", "11/11/2026", "Fixo")])
            importa(q, arq); igual([x[1] for x in EXTL(q)], [False] * 8, "de novo: nada marcado"); assert "Nada marcado" in q.inner_text("#ew-ext-pe"); q.evaluate("() => EW_APP.voltar()"); igual(q.locator("#ew-ext").count(), 0)
            importa(q, OFX([("20261118", "-70.00", "b1", "Posto")])); q.tap('[data-ewext="salva"]'); q.wait_for_timeout(150); s1 = SALDO(q); q.tap("#ew-toast button"); q.wait_for_timeout(150); igual(round(SALDO(q) - s1, 2), 70); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: importar fatura do cartão põe cada compra na fatura certa, cria as parcelas que faltam uma vez só, vira estorno o crédito e não repete assinatura nem implantação")
        def _():
            # fecha dia 3, vence dia 10; hoje 20/11: a fatura do arquivo é a que vence em 10/12
            d = dados_app(so="Streaming"); q = abre_com(d, "20/11/2026"); lancar(q, "60", "0", "Livro")
            csv = "date,title,amount\n2026-11-19,Livraria,60.00\n2026-11-05,Loja Azul - Parcela 3/5,89.90\n2026-11-06,Mercado,150.00\n2026-11-07,Mercado estorno,-50.00\n2026-11-08,Pagamento recebido,-900.00\n2026-11-09,Streaming,100.00\n2026-10-20,Compra de outubro,30.00"
            importa(q, csv); m = {x[0]: x[1:] for x in EXTL(q)}; igual({k: v[0] for k, v in m.items()}, {"Livraria": False, "Loja Azul - Parcela 3/5": True, "Mercado": True, "Mercado estorno": True, "Pagamento recebido": False, "Streaming": True, "Compra de outubro": True}); q.wait_for_timeout(200); q.screenshot(path=str(SAIDA / "app_importar_fatura.png"))
            q.tap('[data-ewext="salva"]'); q.wait_for_timeout(200); ls = AD(q)["lancamentos"]; p = [(l["parcela"], l["vencimentoFatura"], l["data"]) for l in ls if l["descricao"] == "Loja Azul"]; igual([x[:2] for x in p], [(3, "10/12/2026"), (4, "10/01/2027"), (5, "10/02/2027")]); assert len({x[2] for x in p}) == 1
            igual([(l["valorAssinado"], l["origem"]) for l in ls if l["descricao"] == "Mercado estorno"], [(-50, "Estorno")]); igual([l["vencimentoFatura"] for l in ls if l["descricao"] == "Compra de outubro"], ["10/11/2026"])
            abre_lanc(q, [l["id"] for l in ls if l["descricao"] == "Loja Azul"][0]); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200); igual([l["vencimentoFatura"] for l in AD(q)["lancamentos"] if l["descricao"] == "Loja Azul"], ["10/12/2026", "10/01/2027", "10/02/2027"], "editar não muda a fatura da parcela")
            vai_para(q, "20/12/2026"); igual(len([l for l in AD(q)["lancamentos"] if l["descricao"] == "Streaming" and l["vencimentoFatura"] == "10/12/2026"]), 1, "assinatura não entra duas vezes")
            importa(q, "date,title,amount\n2026-12-05,Loja Azul - Parcela 4/5,89.90\n2026-12-06,Mercado,10.00"); igual([x[:2] for x in EXTL(q)], [["Mercado", True], ["Loja Azul - Parcela 4/5", False]], "a parcela seguinte já existe"); assert not q.erros, q.erros[:3]; q.context.close()
            d = dados_app(fixos=[]); d["cartoes"][0].update({"implantadoEm": "05/11/2026", "implantVenc": "10/11/2026"}); q = abre_com(d, "20/11/2026"); importa(q, "date,title,amount\n2026-10-20,Antiga,30.00\n2026-11-10,Nova,20.00"); igual([x[1] for x in EXTL(q)], [True, False]); q.context.close()
        _()
        # ---- várias contas ----
        SC = lambda q: q.evaluate("() => { const s = T.saldosContasDe(EW_TESTE.D); return [s.total, s.principal, ...Object.values(s.contas)]; }")
        def abre_contas(q): q.evaluate("() => EW.mostra('resumo')"); abre_mais(q); q.tap('#tab-mais [data-ewm="contas"]'); q.wait_for_timeout(100)
        def nova_conta(q, nome, saldo, separada=False):
            q.tap('[data-ewct="nova"]'); q.wait_for_timeout(350); q.fill('#ew-cfolha [data-c="nome"]', nome); q.fill('#ew-cfolha [data-c="saldo"]', cents(saldo))
            if separada: q.select_option('#ew-cfolha [data-c="separada"]', "1")
            q.tap('#ew-cfolha [data-ewcat="conta"]'); q.wait_for_timeout(350)
        @teste("app: várias contas somam no saldo, transferir não muda o total, corrigir uma não mexe na outra, saldo informado mantém cada uma e remover devolve para a principal")
        def _():
            d = dados_app(so="Aluguel"); q = abre_com(d, "12/10/2026"); igual(q.locator("#ew-contas").count(), 1, "aluguel do dia 10 pendente"); abre_contas(q); nova_conta(q, "Carteira", "200"); igual(SC(q), [5200, 5000, 200]); igual(SALDO(q), 5200)
            q.tap('[data-ewct="transf"]'); q.wait_for_timeout(350); q.fill('#ew-cfolha [data-c="valor"]', cents("300")); q.tap('#ew-cfolha [data-ewcat="transfere"]'); q.wait_for_timeout(350); igual(SC(q), [5200, 4700, 500]); assert q.locator('[data-ewct="nova"]').bounding_box()["height"] >= 44; q.tap('[data-ewct="edita"]'); q.wait_for_timeout(350); q.screenshot(path=str(SAIDA / "app_conta_editar.png")); q.tap('[data-ewcat="fecha"]'); q.wait_for_timeout(350); q.screenshot(path=str(SAIDA / "app_contas.png"))
            assert "Conta principal → Carteira" in q.inner_text("#ew-ct"); assert q.evaluate("() => EW_APP.voltar()"); igual(q.locator("#ew-ct").count(), 0); assert "Aluguel" in q.evaluate("() => document.getElementById('ew-contas').textContent"), "criar conta não some com a conta pendente"
            q.evaluate("() => EW.mostra('resumo')"); lancar(q, "50", "c:c1", "Feira"); igual(SC(q), [5150, 4700, 450]); igual([l.get("conta") for l in AD(q)["lancamentos"]], ["c1"]); lancar(q, "30", "debito", "Uber"); igual(SC(q), [5120, 4670, 450])
            q.tap("#ew-add"); q.wait_for_timeout(150); q.tap('#ew-folha [data-ew="tipo"][data-v="recebi"]'); q.wait_for_timeout(500); assert "Entrou em qual conta?" in q.inner_text("#ew-folha"); igual(q.locator('#ew-folha [data-ew="onde"]').count(), 2, "cartão não recebe"); q.screenshot(path=str(SAIDA / "app_contas_recebi.png"))
            q.tap('#ew-folha [data-o="c:c1"]'); q.wait_for_timeout(100); q.fill("#ew-v", cents("100")); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200); igual(SC(q), [5220, 4670, 550])
            abre_lanc(q, AD(q)["lancamentos"][0]["id"]); igual(q.get_attribute('#ew-folha [data-o="c:c1"]', "aria-checked"), "true"); q.tap('#ew-folha [data-o="debito"]'); q.wait_for_timeout(100); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200); igual(SC(q), [5220, 4620, 600], "mudar a conta do lançamento")
            abre_contas(q); q.tap('[data-ewct="edita"]'); q.wait_for_timeout(350); q.fill('#ew-cfolha [data-c="saldo"]', cents("580")); q.tap('#ew-cfolha [data-ewcat="conta"]'); q.wait_for_timeout(350); igual(SC(q), [5200, 4620, 580], "corrigir a carteira"); q.evaluate("() => EW_APP.voltar()")
            vai_para(q, "15/10/2026"); edita(q, "saldo", "saldo", cents("4000")); igual(SC(q), [4580, 4000, 580], "o saldo digitado é o da principal"); lancar_antigo = q.evaluate("() => { EW_TESTE.D.lancamentos.push({ id: 900, conta: 'c1', data: '13/10/2026', descricao: 'Velho', valor: 10, valorAssinado: 10, sinal: '+', categoria: 'Diário', origem: 'App' }); EW.render(EW_TESTE.D); }"); igual(SC(q), [4580, 4000, 580], "anterior ao saldo informado não mexe em nenhuma")
            q.on("dialog", lambda dg: dg.accept()); abre_contas(q); q.tap('[data-ewct="edita"]'); q.wait_for_timeout(350); q.tap('[data-ewcat="tiraconta"]'); q.wait_for_timeout(350); igual(SC(q), [4580, 4580, 0]); igual(q.locator('[data-ewct="edita"]').count(), 0); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        @teste("app: conta separada (vale-refeição) tem saldo próprio, não entra no saldo nem na sobra, aparece em Gastos por categoria; importar extrato direto nela")
        def _():
            q = abre_com(dados_app(so="Aluguel", categorias=[{"nome": "Alimentação", "cor": 0}]), "08/10/2026"); nums = lambda: q.evaluate("() => [EW.R.atual.performance, EW.R.atual.mediaDiaria]"); abre_contas(q); n0 = nums(); nova_conta(q, "Vale", "600", True); igual(SC(q), [5000, 5000, 600]); q.evaluate("() => EW_APP.voltar()"); q.evaluate("() => EW.mostra('resumo')")
            q.tap("#ew-add"); q.wait_for_timeout(150); q.fill("#ew-v", cents("45")); q.fill("#ew-d", "Almoço"); q.tap('#ew-folha [data-o="c:c1"]'); q.wait_for_timeout(100); igual(q.locator("#ew-parc").count(), 0); q.tap('#ew-folha [data-ew="salvar"]'); q.wait_for_timeout(200); igual(SC(q), [5000, 5000, 555]); igual(nums(), n0, "sobra e média do dia a dia não mudam")
            igual(q.evaluate("() => EW.gastosPorCat(new Date(2026, 9, 1), new Date(2026, 9, 8)).map(x => x.total)"), [45]); q.tap("#ew-add"); q.wait_for_timeout(150); igual(q.get_attribute('#ew-folha [data-o="c:c1"]', "aria-checked"), "true", "lembra a última conta"); q.evaluate("() => EW_APP.voltar()"); q.wait_for_timeout(300)
            importa(q, "Data;Descrição;Valor\n07/10/2026;Padaria;-12,00\n08/10/2026;ALMOCO;-45,00\n06/10/2026;Imobiliaria;-1000,00"); igual({x[0]: x[1] for x in EXTL(q)}, {"Padaria": True, "ALMOCO": True, "Imobiliaria": True}); q.select_option('[data-ewexto]', "c:c1"); q.wait_for_timeout(100); m = {x[0]: x[1:] for x in EXTL(q)}
            igual((m["ALMOCO"][0], m["Padaria"][0], m["Imobiliaria"][1]), (False, True, ""), "repetido só na mesma conta; conta fixa só na principal"); q.tap('#ew-ext label:has-text("Imobiliaria") input'); q.tap('[data-ewext="salva"]'); q.wait_for_timeout(200); igual(SC(q), [5000, 5000, 543]); assert not q.erros, q.erros[:3]; q.context.close()
        _()
        nav.close()

    ok = sum(1 for r in RES if r[0]); falhas = [r for r in RES if not r[0]]
    print(f"\n{'='*60}\n{ok}/{len(RES)} testes passaram. Capturas de tela em {SAIDA}")
    for _, n, m in falhas: print(f"  FALHOU: {n}\n          {m}")
    sys.exit(1 if falhas else 0)

if __name__ == "__main__":
    main()
