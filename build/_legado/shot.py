import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,offline=True)
    pg=ctx.new_page(); errs=[]; reqs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append(m.text))
    pg.on('request',lambda r: reqs.append(r.url))
    pg.goto('file:///home/claude/painel-termometro.html'); pg.wait_for_timeout(900)
    for t in ['principal','cartao','performance','economias']:
        pg.click(f'nav.tabs button[data-tab={t}]'); pg.wait_for_timeout(300)
        pg.screenshot(path=f'/tmp/claude-0/s_{t}.png',full_page=True)
    sw=pg.evaluate('document.documentElement.scrollWidth')
    print('erros',errs,'requests',[r for r in reqs if not r.startswith('file:')],'scrollWidth',sw)
    b.close()
