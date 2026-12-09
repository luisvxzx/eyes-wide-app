"""Gravação das telas reais do EYES WIDE (câmera lenta N×) para o anúncio."""
import asyncio, base64, json, os, time
from playwright.async_api import async_playwright
OUT = '/tmp/claude-0/ad5/cap'; N = 4
DADOS = open('/tmp/claude-0/vid4/app-dados.json', encoding='utf-8').read()
INIT = """try { localStorage.setItem('eyeswide.hoje', '21/10/2026');
  if (!sessionStorage.getItem('ok')) { localStorage.setItem('eyeswide.dados.v1', %s); localStorage.setItem('termometro.tema', 'dark'); sessionStorage.setItem('ok', '1'); } } catch (e) {}""" % json.dumps(DADOS)
LENTO = """(() => { const N = %d; const st = window.setTimeout, si = window.setInterval;
  window.setTimeout = (f, d, ...a) => st(f, (d || 0) * N, ...a); window.setInterval = (f, d, ...a) => si(f, (d || 0) * N, ...a); window.__N = N; })()""" % N
CSS = """document.addEventListener('DOMContentLoaded', () => { const st = document.createElement('style'); st.textContent = `.ew-toque{position:fixed;z-index:2147483647;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;
  background:rgba(255,255,255,.28);border:2px solid rgba(255,255,255,.85);pointer-events:none;animation:ewT .55s ease-out forwards}
  @keyframes ewT{0%{transform:scale(.4);opacity:1}100%{transform:scale(1.5);opacity:0}}
  header.top .hd{padding-top:56px!important} #ew-menu{top:50px!important} nav.tabs{padding-bottom:30px!important} body{padding-bottom:110px!important}
  html.ew-app #tab-saldos .v2-topo,html.ew-app #tab-totais .v2-topo{padding-top:66px!important}`; document.head.appendChild(st);
  document.addEventListener('pointerdown', e => { const d = document.createElement('div'); d.className = 'ew-toque'; d.style.left = e.clientX + 'px'; d.style.top = e.clientY + 'px';
    document.body.appendChild(d); setTimeout(() => d.remove(), 700); }, true); });"""
# animação de contagem nos números reais (mesmo texto, mesmo formato; só sobe de 0 até o valor)
CONTA = """(ms) => new Promise(ok => { const N = window.__N, D = ms * N, t0 = performance.now();
  const fmtI = v => Math.round(v).toLocaleString('pt-BR');
  const h = document.querySelector('#tab-resumo .v2-num'), hi = h.querySelector('.v2-int'), hc = h.querySelector('.v2-cent');
  const A = window.__alvo, alvoH = parseFloat(A[0].replace(/\\./g, '') + '.' + A[1].replace(',', ''));
  const sob = [...document.querySelectorAll('#tab-resumo .v2-s1, #tab-resumo .v2-s2')].map((e, k) => [e, parseFloat(A[2][k].replace(/[^0-9,]/g, '').replace(/\\./g, '').replace(',', '.'))]);
  const tr = document.querySelector('#tab-resumo .v2-trilho'), sol = tr.querySelector('.v2-sol'), hac = tr.querySelector('.v2-hach'), wS = parseFloat(window.__w[0]), wH = parseFloat(window.__w[1]);
  window.__cH = 0; window.__cS = [];
  const p = () => { const u = Math.min(1, (performance.now() - t0) / D), e = 1 - Math.pow(1 - u, 3), e2 = 1 - Math.pow(1 - Math.min(1, Math.max(0, (u - .25) / .75)), 3);
    const cAlvo = Math.round(alvoH * 100), c = u >= 1 ? cAlvo : Math.min(cAlvo, Math.max(window.__cH || 0, Math.floor(cAlvo * e))); window.__cH = c;
    hi.textContent = Math.floor(c / 100).toLocaleString('pt-BR'); hc.textContent = ',' + String(c % 100).padStart(2, '0');
    sob.forEach(([el, a], k) => { const r = Math.round(a), w = u >= 1 ? r : Math.min(r, Math.max((window.__cS || [])[k] || 0, Math.floor(r * e))); (window.__cS = window.__cS || [])[k] = w; el.textContent = 'R$ ' + w.toLocaleString('pt-BR'); });
    sol.style.width = (wS * e) + '%'; hac.style.width = (wS * e + (wH - wS) * e2) + '%';
    if (u < 1) requestAnimationFrame(p); else ok(); }; p(); })"""
CONTA_H = """([de, ms]) => new Promise(ok => { const N = window.__N, D = ms * N, t0 = performance.now();
  const h = document.querySelector('#tab-resumo .v2-num'), hi = h.querySelector('.v2-int'), hc = h.querySelector('.v2-cent');
  const alvo = window.__alvoH != null ? window.__alvoH : parseFloat(hi.textContent.replace(/\\./g, '') + '.' + hc.textContent.replace(',', ''));
  const c0 = Math.round(de * 100), c1 = Math.round(alvo * 100); let ant = c0;
  const p = () => { const u = Math.min(1, (performance.now() - t0) / D), e = 1 - Math.pow(1 - u, 3);
    let c = u >= 1 ? c1 : Math.round(c0 + (c1 - c0) * e); c = c1 < c0 ? Math.min(ant, Math.max(c1, c)) : Math.max(ant, Math.min(c1, c)); ant = c;   /* só num sentido, crava no final */
    hi.textContent = Math.floor(c / 100).toLocaleString('pt-BR'); hc.textContent = ',' + String(c % 100).padStart(2, '0');
    if (u < 1) requestAnimationFrame(p); else ok(); }; p(); })"""
ZERA = """() => { const h = document.querySelector('#tab-resumo .v2-num'), hi = h.querySelector('.v2-int'), hc = h.querySelector('.v2-cent');
  window.__alvo = [hi.textContent, hc.textContent, [...document.querySelectorAll('#tab-resumo .v2-s1, #tab-resumo .v2-s2')].map(e => e.textContent)];
  const tr = document.querySelector('#tab-resumo .v2-trilho'); window.__w = [tr.querySelector('.v2-sol').style.width, tr.querySelector('.v2-hach').style.width];
  hi.textContent = '0'; hc.textContent = ',00'; document.querySelectorAll('#tab-resumo .v2-s1, #tab-resumo .v2-s2').forEach(e => e.textContent = 'R$ 0');
  tr.querySelector('.v2-sol').style.width = '0%'; tr.querySelector('.v2-hach').style.width = '0%'; }"""
SALVA_E_CONTA = """([de, ms]) => { const b = document.querySelector('#ew-folha [data-ew="salvar"]'), r = b.getBoundingClientRect();
  b.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }));   // círculo do toque, como nos outros toques
  b.click();                                                     // salva: o app recalcula e redesenha
  const t = document.getElementById('ew-toast'); if (t) t.style.opacity = 0;
  const h = document.querySelector('#tab-resumo .v2-num'), hi = h.querySelector('.v2-int'), hc = h.querySelector('.v2-cent');
  const alvo = parseFloat(hi.textContent.replace(/\\./g, '') + '.' + hc.textContent.replace(',', ''));
  window.__alvoH = alvo; const c0 = Math.round(de * 100);
  hi.textContent = Math.floor(c0 / 100).toLocaleString('pt-BR'); hc.textContent = ',' + String(c0 % 100).padStart(2, '0');   // no mesmo passo, antes de pintar
  setTimeout(() => { window.__cont = (""" + CONTA_H + """)([de, ms]); }, 350); }"""
BARRAS = """(ms) => { const N = window.__N; const is = [...document.querySelectorAll('#tab-saldos .v2-sl-b i')]; const w = is.map(i => i.style.width);
  is.forEach(i => { i.style.transition = 'none'; i.style.width = '0%'; }); void document.body.offsetWidth;
  is.forEach((i, k) => { i.style.transition = `width ${ms * N}ms cubic-bezier(.2,.8,.2,1) ${k * 90 * N}ms`; i.style.width = w[k]; }); }"""

async def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT): os.remove(os.path.join(OUT, f))
    idx, marcas = [], {}
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--force-device-scale-factor=2'])
        c = await b.new_context(viewport={'width': 440, 'height': 956}, device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion='no-preference')
        await c.add_init_script(INIT); await c.add_init_script(LENTO); await c.add_init_script(CSS)
        pg = await c.new_page(); cdp = await c.new_cdp_session(pg); n = [0]
        await cdp.send('Animation.enable'); await cdp.send('Animation.setPlaybackRate', {'playbackRate': 1 / N})
        def fr(ev):
            n[0] += 1; nome = f"{n[0]:05d}.jpg"
            open(os.path.join(OUT, nome), "wb").write(base64.b64decode(ev["data"])); idx.append([ev["metadata"]["timestamp"], nome])
            asyncio.ensure_future(cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]}))
        cdp.on("Page.screencastFrame", fr)
        W = lambda ms: pg.wait_for_timeout(ms * N)
        def M(k): marcas[k] = time.time()
        await pg.goto('http://127.0.0.1:8765/eyes-wide-app.html'); await W(900)
        # conta do dia confirmada antes de gravar (Resumo começa no herói)
        if await pg.locator('[data-ewconf="0"]').count(): await pg.tap('[data-ewconf="0"]'); await W(1500)
        await pg.evaluate("() => { const t = document.getElementById('ew-toast'); if (t) t.remove(); scrollTo(0, 0); }"); await W(300)
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 880, "maxHeight": 1912})
        M('inicio'); await W(400)
        await pg.evaluate(ZERA); await W(300)
        M('res'); await pg.evaluate(CONTA, 1900); await W(1600)
        M('sal'); await pg.tap('nav.tabs [data-tab="saldos"]'); await W(250); await pg.evaluate(BARRAS, 1100); await W(2600)
        M('lan0'); await pg.tap('nav.tabs [data-tab="resumo"]'); await W(700)
        de = await pg.evaluate("() => { const h = document.querySelector('#tab-resumo .v2-num'); return parseFloat(h.querySelector('.v2-int').textContent.replace(/\\./g, '') + '.' + h.querySelector('.v2-cent').textContent.replace(',', '')); }")
        M('lan1'); await pg.tap('#ew-add'); await W(650)
        M('lan2'); await pg.keyboard.type('8790', delay=120 * N); await W(350)
        # salvar e começar a contagem no MESMO instante: nenhum quadro mostra o valor novo antes de a contagem descer até ele
        M('lan3'); await pg.evaluate(SALVA_E_CONTA, [de, 1100]); await W(350)
        M('lan4'); await W(1500)
        M('fim')
        await cdp.send("Page.stopScreencast"); await W(300); await b.close()
    t0 = idx[0][0]
    idx = [[t0 + (t - t0) / N, nome] for t, nome in idx]; marcas = {k: t0 + (v - t0) / N for k, v in marcas.items()}
    json.dump({'frames': idx, 'marcas': marcas, 'lento': N}, open(os.path.join(OUT, 'idx.json'), 'w'))
    print(len(idx), 'frames', round(idx[-1][0] - idx[0][0], 1), 's', {k: round(v - t0, 2) for k, v in marcas.items()})
asyncio.run(main())
