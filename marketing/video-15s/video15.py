"""Vídeo 2 do EYES WIDE (15 s, 1080x1920, 30 fps). Mesma identidade do vídeo 1: símbolo oficial (traço contínuo), textos, fechamento."""
import math, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
sys.path.insert(0, '/tmp/claude-0/ad15'); from plano15 import *
W, H = 1080, 1920
FUNDO = (12, 13, 16); LIMA = (184, 230, 46); TX = (242, 243, 245); TX2 = (154, 157, 166)
CINZA = (34, 35, 39); CINZA2 = (48, 49, 54); TXC = (226, 227, 230); TXC2 = (140, 142, 148)
FD = '/tmp/claude-0/vid4/fonts/DMSans-%d.ttf'
fonte = lambda w, s: ImageFont.truetype(FD % w, s)
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def ease_out(x, p=3): x = min(1, max(0, x)); return 1 - (1 - x) ** p
def lerp(a, b, u): return a + (b - a) * u
PRETO = Image.new('RGB', (W, H), FUNDO)
def radial(cx, cy, r, cor, a):
    y, x = np.mgrid[0:H, 0:W]; d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    return (np.clip(1 - d, 0, 1) ** 2.2 * a)[..., None] * np.array(cor, float)
base = np.zeros((H, W, 3)) + np.array(FUNDO, float); G = radial(540, 1150, 950, LIMA, .07)
BGL = Image.fromarray(np.clip(base + G, 0, 255).astype(np.uint8)); BGL2 = Image.fromarray(np.clip(base + G * 2.2, 0, 255).astype(np.uint8))
topo = np.zeros((H, W, 4), np.uint8); a = np.concatenate([np.full(470, 255.0), np.linspace(1, 0, 90) ** 1.6 * 238]); topo[:560, :, 3] = a[:, None].astype(np.uint8); topo[:560, :, :3] = FUNDO
TOPO = Image.fromarray(topo, 'RGBA')       # faixa 100% opaca atrás do texto: nada da tela transparece (sem fantasmas)

# ---------- símbolo oficial: olho em contorno branco contínuo, íris verde-limão cheia (o do vídeo 1, corrigido) ----------
def bez(p0, p1, p2, p3, n=60):
    t = np.linspace(0, 1, n)[:, None]; return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3
P = lambda x, y: np.array([x, y], float)
CONTORNO = np.vstack([bez(P(2.5, 12), P(2.5, 12), P(5.9, 6.4), P(12, 6.4)), bez(P(12, 6.4), P(18.1, 6.4), P(21.5, 12), P(21.5, 12)),
                      bez(P(21.5, 12), P(21.5, 12), P(18.1, 17.6), P(12, 17.6)), bez(P(12, 17.6), P(5.9, 17.6), P(2.5, 12), P(2.5, 12))])
def olho(lado, aberto=1.0, iris=1.0, brilho=0.0, traco=1.9):
    S = 3; L = lado * S; c = Image.new('RGBA', (L, L), (0, 0, 0, 0)); d = ImageDraw.Draw(c); esc = L / 24; ay = max(.05, aberto)
    pts = np.array([(x * esc, (12 + (y - 12) * ay) * esc) for x, y in CONTORNO])
    msk = np.zeros((L, L), np.uint8); cv2.polylines(msk, [np.round(pts * 16).astype(np.int32).reshape(-1, 1, 2)], False, 255, thickness=max(1, int(round(traco * esc))), lineType=cv2.LINE_AA, shift=4)
    br = Image.new('RGBA', (L, L), TX + (255,)); br.putalpha(Image.fromarray(msk, 'L')); c.alpha_composite(br)
    if iris > 0 and aberto > .2:
        r = 3.25 * esc * (.6 + .4 * iris); ry = r * min(1, ay * 1.2)
        d.ellipse((12 * esc - r, 12 * esc - ry, 12 * esc + r, 12 * esc + ry), fill=LIMA + (int(255 * min(1, iris)),))
    c = c.resize((lado, lado), Image.LANCZOS)
    if iris > 0 or brilho > 0:
        h = Image.new('RGBA', (lado, lado), (0, 0, 0, 0)); rr = lado * (.16 + .12 * brilho)
        ImageDraw.Draw(h).ellipse((lado / 2 - rr, lado / 2 - rr, lado / 2 + rr, lado / 2 + rr), fill=LIMA + (int(min(255, 120 * iris + 150 * brilho)),))
        h = h.filter(ImageFilter.GaussianBlur(lado * .09)); h.alpha_composite(c); c = h
    return c
def cola(img, el, cx, cy, alpha=1.0):
    if alpha <= .003: return
    if alpha < 1: el = el.copy(); el.putalpha(el.getchannel('A').point(lambda v: int(v * alpha)))
    img.paste(el, (int(round(cx - el.width / 2)), int(round(cy - el.height / 2))), el)

# ---------- textos (mesma receita do vídeo 1) ----------
_tc = {}
def texto_img(txt, tam=92, cor=TX, peso=700, esp=0, grosso=2):
    key = (txt, tam, cor, esp, grosso)
    if key in _tc: return _tc[key]
    linhas = txt.split('\n'); f = fonte(peso, tam)
    larg = lambda s: sum(f.getlength(ch) + esp for ch in s) if esp else f.getlength(s)
    while max(larg(l) for l in linhas) > 920 and tam > 40: tam -= 2; f = fonte(peso, tam)
    lw = int(max(larg(l) for l in linhas)) + 60; lh = int(tam * 1.18); alt = lh * len(linhas) + 60
    im = Image.new('RGBA', (lw, alt), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(linhas):
        x = (lw - larg(l)) / 2; y = 30 + i * lh
        if esp:
            for ch in l: d.text((x, y), ch, font=f, fill=cor + (255,), stroke_width=grosso, stroke_fill=cor + (255,)); x += f.getlength(ch) + esp
        else: d.text((x, y), l, font=f, fill=cor + (255,), stroke_width=grosso, stroke_fill=cor + (255,))
    s = Image.new('RGBA', im.size, (0, 0, 0, 0)); s.paste((0, 0, 0, 170), (0, 0), im.getchannel('A'))
    s = s.filter(ImageFilter.GaussianBlur(14)); s.alpha_composite(im); _tc[key] = s; return s

# ---------- celular (moldura grafite; zoom máx. 15%, sempre inteiro no quadro) ----------
RAIO = 124; BORDA = 18; ARO = 8
K0 = 1130 / (1912 + 2 * (BORDA + ARO)); X0 = (W - 880 * K0) / 2; Y0 = 560
ZMAX = 1.15; MX, MTOPO, MBASE = 40, 540, 40
def camera(z, fx, fy):
    z = min(ZMAX, max(1.0, z)); k = K0 * z; X = X0 + fx * K0 - fx * k; Y = Y0 + fy * K0 - fy * k
    o = (BORDA + ARO + 6) * k
    X = min(max(X, MX + o), W - MX - o - 880 * k); Y = min(max(Y, MTOPO + o), H - MBASE - o - 1912 * k)
    return k, X, Y
def decorar(fr):
    g = fr.copy(); d = ImageDraw.Draw(g); cor = (255, 255, 255)
    d.text((112, 59), '9:41', font=fonte(700, 34), fill=cor, anchor='lm')
    for k, h in enumerate((10, 15, 20, 25)): d.rounded_rectangle((640 + k * 11, 72 - h, 647 + k * 11, 72), radius=2, fill=cor)
    for r, w in ((26, 5), (17, 5)): d.arc((717 - r, 72 - r, 717 + r, 72 + r), 225, 315, fill=cor, width=w)
    d.ellipse((713, 63, 721, 71), fill=cor)
    d.rounded_rectangle((748, 46, 798, 72), radius=8, outline=cor, width=3); d.rounded_rectangle((753, 51, 793, 67), radius=4, fill=cor)
    d.rounded_rectangle((801, 54, 805, 64), radius=2, fill=cor); d.rounded_rectangle((315, 22, 565, 96), radius=37, fill=(0, 0, 0))
    d.rounded_rectangle((296, 1886, 584, 1896), radius=5, fill=(255, 255, 255)); return g
BANCO = decorar(Image.open('/tmp/claude-0/ad5/banco.png').convert('RGB'))
SALDOS = decorar(Image.open('/tmp/claude-0/ad15/tela_saldos.png').convert('RGB'))
def celular(img, tela, z, fx, fy):
    k, X, Y = camera(z, fx, fy); sw, sh = 880 * k, 1912 * k; o = BORDA + ARO
    S = 2; m = (o + 8) * k; cx0, cy0 = int(X - m), int(Y - m); cx1, cy1 = int(math.ceil(X + sw + m)), int(math.ceil(Y + sh + m))
    lay = Image.new('RGBA', ((cx1 - cx0) * S, (cy1 - cy0) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    q = lambda x0, y0, x1, y1: (((X + x0 * k) - cx0) * S, ((Y + y0 * k) - cy0) * S, ((X + x1 * k) - cx0) * S, ((Y + y1 * k) - cy0) * S)
    for y0, y1, lado in ((300, 380, -1), (450, 580, -1), (610, 740, -1), (520, 720, 1)):
        x0, x1 = ((-o - 5, -o + 4) if lado < 0 else (880 + o - 4, 880 + o + 5)); d.rounded_rectangle(q(x0, y0, x1, y1), radius=3 * k * S, fill=(74, 76, 82, 255))
    d.rounded_rectangle(q(-o, -o, 880 + o, 1912 + o), radius=(RAIO + o) * k * S, fill=(78, 80, 86, 255))
    d.rounded_rectangle(q(-o + 2.5, -o + 2.5, 880 + o - 2.5, 1912 + o - 2.5), radius=(RAIO + o - 2.5) * k * S, fill=(36, 37, 41, 255))
    d.rounded_rectangle(q(-BORDA, -BORDA, 880 + BORDA, 1912 + BORDA), radius=(RAIO + BORDA) * k * S, fill=(2, 2, 3, 255))
    lay = lay.resize((cx1 - cx0, cy1 - cy0), Image.LANCZOS); img.paste(lay, (cx0, cy0), lay)
    x0, y0, x1, y1 = int(X), int(Y), int(math.ceil(X + sw)), int(math.ceil(Y + sh))
    t_ = tela.resize((x1 - x0, y1 - y0), Image.LANCZOS, box=(max(0, (x0 - X) / k), max(0, (y0 - Y) / k), min(880, (x1 - X) / k), min(1912, (y1 - Y) / k)))
    mk = Image.new('L', ((x1 - x0) * 2, (y1 - y0) * 2), 0)
    ImageDraw.Draw(mk).rounded_rectangle(((X - x0) * 2, (Y - y0) * 2, (X - x0 + sw) * 2, (Y - y0 + sh) * 2), radius=RAIO * k * 2, fill=255)
    img.paste(t_, (x0, y0), mk.resize((x1 - x0, y1 - y0), Image.BILINEAR))
    return k, X, Y

# ---------- take 1: a pergunta ----------
def take1(t):
    img = PRETO.copy()
    u = ease_out((t - .15) / .35); cola(img, texto_img('Quanto dinheiro vai sobrar\npra você em dezembro?', 88), 540, 860 + 30 * (1 - u), u)
    v = ease_out((t - 1.55) / .35); cola(img, texto_img('Quase ninguém sabe responder.', 50, TX2, peso=500, grosso=0), 540, 1085 + 20 * (1 - v), v)
    return img

# ---------- take 2: ninguém acha a resposta (cortes secos no tique-taque) ----------
MESES_CAL = [('OUTUBRO', 31, 4), ('NOVEMBRO', 30, 0), ('DEZEMBRO', 31, 2)]   # (nome, dias, dia da semana do dia 1, dom=0)
def calendario(mes, dias, ini, flip=0.0):
    c = Image.new('RGBA', (720, 760), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, 719, 759), radius=44, fill=CINZA + (255,))
    d.rounded_rectangle((0, 0, 719, 170), radius=44, fill=CINZA2 + (255,)); d.rectangle((0, 120, 719, 170), fill=CINZA2 + (255,))
    d.text((360, 62), '2026', font=fonte(500, 34), fill=TXC2, anchor='mm'); d.text((360, 122), mes, font=fonte(700, 64), fill=TXC, anchor='mm')
    for i, s in enumerate('DSTQQSS'): d.text((70 + i * 96, 220), s, font=fonte(600, 28), fill=TXC2, anchor='mm')
    for n in range(dias):
        p = ini + n; x = 70 + (p % 7) * 96; y = 290 + (p // 7) * 84
        d.text((x, y), str(n + 1), font=fonte(500, 34), fill=TXC if not (mes == 'DEZEMBRO' and n + 1 == 25) else (214, 104, 96), anchor='mm')
    if flip > 0: c = c.resize((720, max(2, int(760 * (1 - flip)))), Image.BILINEAR)    # página virando (achata e troca)
    return c
ITENS = ['Presentes', 'Festa da firma', 'Viagem', 'IPVA (janeiro)']
def lista(n_itens, total=False, pulso=0.0):
    c = Image.new('RGBA', (760, 820), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, 759, 819), radius=44, fill=CINZA + (255,))
    d.text((56, 70), 'Fim de ano', font=fonte(700, 52), fill=TXC)
    for i in range(n_itens):
        y = 190 + i * 110; d.rounded_rectangle((56, y + 10, 92, y + 46), radius=8, outline=TXC2, width=4)
        d.text((122, y + 28), ITENS[i], font=fonte(500, 40), fill=TXC, anchor='lm'); d.text((704, y + 28), 'R$ ?', font=fonte(600, 40), fill=TXC2, anchor='rm')
    if total:
        d.line((56, 650, 704, 650), fill=CINZA2, width=3)
        d.text((56, 730), 'Sobra em dezembro', font=fonte(600, 40), fill=TXC, anchor='lm')
        f = fonte(700, int(84 * (1 + .12 * pulso))); d.text((704, 728), '?', font=f, fill=(214, 104, 96), anchor='rm')
    return c
# calendário: o banco sai, só então o calendário entra; cada mês ~0,4 s parado, viradas desacelerando, pausa em DEZEMBRO
SAI_BANCO = (CORTES[0], CORTES[0] + .13)        # 4,43 → 4,56: o app do banco sai de cena (sozinho)
ENTRA_CAL = (SAI_BANCO[1], SAI_BANCO[1] + .12)  # 4,56 → 4,68: o calendário entra (sozinho)
VIRAS = [(5.04, 5.13), (5.52, 5.72)]            # OUT→NOV rápida; NOV→DEZ mais lenta (desacelera chegando em dezembro)
# OUTUBRO parado 4,68–5,04 · NOVEMBRO 5,13–5,52 · DEZEMBRO pousa em 5,72 e fica até o corte (6,14)
def pagina(i, achata=0.0):
    c = calendario(*MESES_CAL[i], flip=achata); z = 1.22
    return c.resize((int(c.width * z), max(2, int(c.height * z))), Image.LANCZOS)
def take2(t):
    img = PRETO.copy()
    if t < CORTES[0]:                                                   # abre o app do banco
        u = (t - T2[0]) / (CORTES[0] - T2[0]); celular(img, BANCO, 1.0 + .06 * u, 440, 420)
        g = Image.fromarray(np.asarray(ImageEnhance.Color(img).enhance(.55)))
        if 3.35 <= t < 3.95:                                            # toque no saldo
            w = (t - 3.35) / .6; k, X, Y = camera(1.0 + .06 * u, 440, 420); cx, cy = X + 440 * k, Y + 430 * k
            o = Image.new('RGBA', (W, H), (0, 0, 0, 0)); r = 30 + 40 * w
            ImageDraw.Draw(o).ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, int(90 * (1 - w))), outline=(255, 255, 255, int(220 * (1 - w))), width=4)
            g = g.convert('RGBA'); g.alpha_composite(o); g = g.convert('RGB')
        return g
    if t < SAI_BANCO[1]:                                                # o banco sai: só ele na tela, apagando no preto
        celular(img, BANCO, 1.06, 440, 420); img = Image.fromarray(np.asarray(ImageEnhance.Color(img).enhance(.55)))
        return Image.blend(img, PRETO, ease((t - SAI_BANCO[0]) / (SAI_BANCO[1] - SAI_BANCO[0])))
    if t < CORTES[2]:                                                   # calendário: só ele na tela
        if t < ENTRA_CAL[1]:
            v = ease_out((t - ENTRA_CAL[0]) / (ENTRA_CAL[1] - ENTRA_CAL[0])); cola(img, pagina(0), 540, 1000 + 24 * (1 - v), v); return img
        i = 0
        for k, (a, b) in enumerate(VIRAS):
            if t >= b: i = k + 1
            elif t >= a:                                               # virando: a página que sai some inteira antes da próxima aparecer
                m = (a + b) / 2
                if t < m: cola(img, pagina(k, achata=ease((t - a) / (m - a)) * .98), 540, 1000)
                else: cola(img, pagina(k + 1, achata=(1 - ease((t - m) / (b - m))) * .98), 540, 1000)
                return img
        cola(img, pagina(i), 540, 1000); return img
    # lista de fim de ano: os itens entram e a pergunta fica sem resposta
    u = t - CORTES[2]; n = min(4, 1 + int(u / .08)); tot = u >= .36
    L_ = lista(n, total=tot, pulso=math.sin(max(0, u - .36) / (T3[0] - CORTES[2] - .36) * math.pi * 2) ** 2 if tot else 0)
    cola(img, L_.resize((int(L_.width * 1.18), int(L_.height * 1.18)), Image.LANCZOS), 540, 1000); return img

# ---------- take 3: o olho abre, a batida entra, a tela real responde ----------
def pulso_batida(t):
    if not (T3[0] <= t < T4[0]): return 0
    n = math.floor((t - T3[0]) / (2 * B)); return math.exp(-(t - (T3[0] + n * 2 * B)) / .22)
def take3(t):
    if t < OLHO_FIM:
        img = PRETO.copy(); ab = ease_out((t - T3[0]) / .3); fl = math.exp(-(t - T3[0]) / .2)
        cola(img, olho(640, aberto=lerp(.05, 1, ab), iris=ab, brilho=fl * 1.4), 540, 1000); return img
    img = Image.blend(BGL, BGL2, .5 * pulso_batida(t))
    u = ease((t - OLHO_FIM) / (T4[0] - OLHO_FIM)); celular(img, SALDOS, 1.0 + .12 * u, 440, lerp(520, 640, u))
    img = img.convert('RGBA'); img.alpha_composite(TOPO); img = img.convert('RGB')
    a, b, txt = LEG3
    if a <= t < b: v = ease_out((t - a) / .3); s = ease((b - t) / .14); cola(img, texto_img(txt), 540, 372 + 34 * (1 - v), min(v, s))
    return img

# ---------- take 4: fechamento (o do vídeo 1) ----------
def take4(t):
    img = PRETO.copy()
    if t >= CORTA_PRETO: return img
    fl = math.exp(-(t - T4[0]) / .25); ig = ease_out((t - T4[0]) / .2)
    cola(img, olho(500, aberto=1, iris=ig, brilho=fl * 1.5), 540, 860)
    for a, b, q in FECHO:
        if a <= t < b:
            u = ease_out((t - a) / .3); s = ease((b - t) / .16)
            el = texto_img('VEJA ALÉM DOS NÚMEROS.', 50, LIMA, esp=7, grosso=1) if q == 'tag' else texto_img('@useeyeswide · Em breve', 54, TX, grosso=1)
            cola(img, el, 540, 1250 + 26 * (1 - u), min(u, s))
    return img

def render(t):
    if t < T2[0]: return take1(t)
    if t < T3[0]: return take2(t)
    if t < T4[0]: return take3(t)
    return take4(t)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'teste':
        for t in map(float, sys.argv[2:]): render(t).save(f'/tmp/claude-0/ad15/t_{t:05.2f}.png')
        sys.exit()
    out = '/tmp/claude-0/ad15/eyes-wide-video2-v2.mp4'
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', '/tmp/claude-0/ad15/audio.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    for i in range(int(round(DUR * FPS))): ff.stdin.write(render(i / FPS).tobytes())
    ff.stdin.close(); ff.wait(); print('ok', out)
