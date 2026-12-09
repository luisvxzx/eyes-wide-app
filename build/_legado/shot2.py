import sys, json
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'file:///home/claude/painel-termometro.html'
with sync_playwright() as p:
    try: b=p.webkit.launch(); eng='webkit'
    except Exception as e: b=p.chromium.launch(); eng='chromium'
    ctx=b.new_context(viewport={'width':440,'height':956},device_scale_factor=2,is_mobile=True,has_touch=True,
        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    ctx.set_offline(True)
    pg=ctx.new_page(); errs=[]; reqs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append(m.text))
    pg.on('request',lambda r: reqs.append(r.url))
    pg.goto(url); pg.wait_for_timeout(900)
    def shot(n): pg.screenshot(path=f'/tmp/claude-0/m_{n}.png',full_page=True)
    shot('totais')
    pg.tap('nav.tabs button[data-tab=saldos]'); pg.wait_for_timeout(200); shot('saldos_mes')
    pg.tap('button[data-sv=horizonte]'); pg.wait_for_timeout(200); pg.screenshot(path='/tmp/claude-0/m_horiz.png')
    pg.tap('nav.tabs button[data-tab=simulacao]'); pg.wait_for_timeout(200)
    pg.tap('#sim-form .seg[data-g=forma] button[data-v=cartao]'); pg.wait_for_timeout(100)
    pg.fill('#sf-desc','Sofá'); pg.fill('#sf-valor','4.800,00')
    for i in range(5): pg.tap('#sim-form button[data-st="1"]'); pg.wait_for_timeout(50)
    pg.fill('#sf-desc','Sofá'); pg.fill('#sf-valor','4.800,00')
    pg.wait_for_timeout(100); pg.screenshot(path='/tmp/claude-0/m_simform.png')
    pg.tap('#sf-add'); pg.wait_for_timeout(300)
    pg.tap('#sim-form .seg[data-g=forma] button[data-v=debito]'); pg.fill('#sf-desc','Viagem'); pg.fill('#sf-valor','9000'); pg.fill('#sf-data','2026-12-03')
    pg.tap('#sf-add'); pg.wait_for_timeout(400); shot('sim')
    pg.tap('nav.tabs button[data-tab=cartao]'); pg.wait_for_timeout(200); shot('cartao')
    pg.tap('nav.tabs button[data-tab=mais]'); pg.wait_for_timeout(200); shot('mais')
    pg.tap('button[data-go=mov]'); pg.wait_for_timeout(200); pg.tap('button[data-fc=cartao]'); pg.wait_for_timeout(200); shot('mov')
    sw=pg.evaluate('document.documentElement.scrollWidth')
    print(eng,'erros',errs,'rede',[r for r in reqs if not r.startswith('file:')],'scrollWidth',sw)
    b.close()
