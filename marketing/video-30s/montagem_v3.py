"""Monta o anúncio vertical 1080x1920 (30 fps): 6 takes, telas reais gravadas do EYES WIDE + gráficos da marca + audio.wav."""
import bisect, math, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
sys.path.insert(0, '/tmp/claude-0/ad5'); from plano import *
W, H = 1080, 1920
FUNDO = (12, 13, 16); LIMA = (184, 230, 46); TX = (242, 243, 245); TX2 = (154, 157, 166)
FD = '/tmp/claude-0/vid4/fonts/DMSans-%d.ttf'
fonte = lambda w, s: ImageFont.truetype(FD % w, s)
FR = CAP['frames']; TS = [f[0] - T0 for f in FR]
BANCO = Image.open('/tmp/claude-0/ad5/banco.png').convert('RGB')

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def ease_out(x, p=3): x = min(1, max(0, x)); return 1 - (1 - x) ** p
def ease_in(x, p=2.4): x = min(1, max(0, x)); return x ** p
def lerp(a, b, u): return a + (b - a) * u
def keys(t, ks):
    """interpola (t, z, fx, fy) com suavização; fora do intervalo, segura as pontas"""
    if t <= ks[0][0]: return ks[0][1:]
    for a, b in zip(ks, ks[1:]):
        if a[0] <= t <= b[0]:
            u = ease((t - a[0]) / max(1e-6, b[0] - a[0])); return tuple(lerp(a[i], b[i], u) for i in (1, 2, 3))
    return ks[-1][1:]

# ---------- fundo ----------
def radial(cx, cy, r, cor, a):
    y, x = np.mgrid[0:H, 0:W]; d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    return (np.clip(1 - d, 0, 1) ** 2.2 * a)[..., None] * np.array(cor, float)
base = np.zeros((H, W, 3)) + np.array(FUNDO, float)
PRETO = Image.fromarray(base.astype(np.uint8))
G = radial(540, 1150, 950, LIMA, .07)
BGL = Image.fromarray(np.clip(base + G, 0, 255).astype(np.uint8))
BGL2 = Image.fromarray(np.clip(base + G * 2.2, 0, 255).astype(np.uint8))
yy = np.linspace(0, 1, H)[:, None]
topo = np.zeros((H, W, 4), np.uint8); a = np.concatenate([np.full(470, 238.0), np.linspace(1, 0, 90) ** 1.6 * 238]); topo[:560, :, 3] = a[:, None].astype(np.uint8); topo[:560, :, :3] = FUNDO
TOPO = Image.fromarray(topo, 'RGBA')
# take 2: a faixa atrás da legenda é 100% opaca — o saldo não transparece atrás do texto (era o "fantasma")
topo2 = topo.copy(); topo2[:470, :, 3] = 255; TOPO2 = Image.fromarray(topo2, 'RGBA')
# vinheta de "miopia" do take 2 (bordas fechando)
yv, xv = np.mgrid[0:H, 0:W]; dv = np.sqrt(((xv - 540) / 540) ** 2 + ((yv - 1000) / 960) ** 2)
def vinheta(aperto):
    m = np.clip((dv - (1.05 - .45 * aperto)) / .35, 0, 1) ** 1.3
    return Image.fromarray((m * 255 * (.55 + .4 * aperto)).astype(np.uint8), 'L')

# ---------- logo: olho em contorno branco, íris verde-limão cheia ----------
def bez(p0, p1, p2, p3, n=60):
    t = np.linspace(0, 1, n)[:, None]; return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3
P = lambda x, y: np.array([x, y], float)
CONTORNO = np.vstack([bez(P(2.5, 12), P(2.5, 12), P(5.9, 6.4), P(12, 6.4)), bez(P(12, 6.4), P(18.1, 6.4), P(21.5, 12), P(21.5, 12)),
                      bez(P(21.5, 12), P(21.5, 12), P(18.1, 17.6), P(12, 17.6)), bez(P(12, 17.6), P(5.9, 17.6), P(2.5, 12), P(2.5, 12))])
SEGL = np.r_[0, np.cumsum(np.linalg.norm(np.diff(CONTORNO, axis=0), axis=1))]; SEGL /= SEGL[-1]
def olho(lado, desenho=1.0, aberto=1.0, iris=1.0, brilho=0.0, traco=1.9):
    """lado: px do quadrado; desenho: fração do contorno traçada; aberto: pálpebra; iris: 0..1 acende; brilho: halo extra"""
    S = 3; L = lado * S; c = Image.new('RGBA', (L, L), (0, 0, 0, 0)); d = ImageDraw.Draw(c); esc = L / 24
    ay = max(.05, aberto)
    pts = np.array([(x * esc, (12 + (y - 12) * ay) * esc) for x, y in CONTORNO])
    if desenho < 1: k = max(2, int(np.searchsorted(SEGL, desenho))); pts = pts[:k]
    if len(pts) > 1:
        # traço contínuo e liso: polígono grosso com junções e pontas redondas (sem as emendas pretas do desenho segmento a segmento)
        msk = np.zeros((L, L), np.uint8); q = np.round(pts * 16).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(msk, [q], False, 255, thickness=max(1, int(round(traco * esc))), lineType=cv2.LINE_AA, shift=4)
        branco = Image.new('RGBA', (L, L), TX + (255,)); branco.putalpha(Image.fromarray(msk, 'L')); c.alpha_composite(branco)
    if iris > 0 and aberto > .2:
        r = 3.25 * esc * (.6 + .4 * iris); ry = r * min(1, ay * 1.2)
        d.ellipse((12 * esc - r, 12 * esc - ry, 12 * esc + r, 12 * esc + ry), fill=LIMA + (int(255 * min(1, iris)),))
    c = c.resize((lado, lado), Image.LANCZOS)
    if iris > 0 or brilho > 0:
        h = Image.new('RGBA', (lado, lado), (0, 0, 0, 0)); rr = lado * (.16 + .12 * brilho)
        ImageDraw.Draw(h).ellipse((lado / 2 - rr, lado / 2 - rr, lado / 2 + rr, lado / 2 + rr), fill=LIMA + (int(min(255, 120 * iris + 150 * brilho)),))
        h = h.filter(ImageFilter.GaussianBlur(lado * .09)); h.alpha_composite(c); c = h
    return c
def cola(img, el, cx, cy, alpha=1.0, escala=1.0):
    if alpha <= 0.003: return
    if escala != 1: el = el.resize((max(1, int(el.width * escala)), max(1, int(el.height * escala))), Image.LANCZOS)
    if alpha < 1: el = el.copy(); el.putalpha(el.getchannel('A').point(lambda v: int(v * alpha)))
    img.paste(el, (int(round(cx - el.width / 2)), int(round(cy - el.height / 2))), el)

# ---------- textos (curtos, pesados, um por vez) ----------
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
    sombra = Image.new('RGBA', im.size, (0, 0, 0, 0)); sombra.paste((0, 0, 0, 170), (0, 0), im.getchannel('A'))
    sombra = sombra.filter(ImageFilter.GaussianBlur(14)); sombra.alpha_composite(im); _tc[key] = sombra; return sombra
def legenda(img, t, y=372):
    for a, b, txt in LEG:
        if a <= t < b:
            u = ease_out((t - a) / .3); s = ease((b - t) / .14)
            cola(img, texto_img(txt), 540, y + 34 * (1 - u), min(u, s))

# ---------- celular (moldura grafite, sem azul) ----------
RAIO = 124; BORDA = 18; ARO = 8
K0 = 1130 / (1912 + 2 * (BORDA + ARO)); X0 = (W - 880 * K0) / 2; Y0 = 560
def camera(t, z, fx, fy, cx=540, cy=1090):
    k = K0 * z; bx, by = X0 + fx * K0, Y0 + fy * K0; w = ease((z - 1) / .35)
    px, py = bx + (cx - bx) * w, by + (cy - by) * w
    return k, px - fx * k, py - fy * k
_cache = {}
def quadro(src):
    i = max(0, bisect.bisect_right(TS, src) - 1); nome = FR[i][1]
    if nome not in _cache:
        if len(_cache) > 8: _cache.clear()
        _cache[nome] = decorar(Image.open('/tmp/claude-0/ad5/cap/' + nome).convert('RGB'))
    return _cache[nome]
def decorar(fr):
    g = fr.copy(); d = ImageDraw.Draw(g); cor = (255, 255, 255)
    d.text((112, 59), '9:41', font=fonte(700, 34), fill=cor, anchor='lm')
    for k, h in enumerate((10, 15, 20, 25)): d.rounded_rectangle((640 + k * 11, 72 - h, 647 + k * 11, 72), radius=2, fill=cor)
    for r, w in ((26, 5), (17, 5)): d.arc((717 - r, 72 - r, 717 + r, 72 + r), 225, 315, fill=cor, width=w)
    d.ellipse((713, 63, 721, 71), fill=cor)
    d.rounded_rectangle((748, 46, 798, 72), radius=8, outline=cor, width=3); d.rounded_rectangle((753, 51, 793, 67), radius=4, fill=cor)
    d.rounded_rectangle((801, 54, 805, 64), radius=2, fill=cor)
    d.rounded_rectangle((315, 22, 565, 96), radius=37, fill=(0, 0, 0))
    d.rounded_rectangle((296, 1886, 584, 1896), radius=5, fill=(255, 255, 255))
    return g
BANCO_D = decorar(BANCO)
_chrome = {}
def aparelho(k, X, Y):
    key = (round(k, 4), round(X, 1), round(Y, 1))
    if key in _chrome: return _chrome[key]
    if len(_chrome) > 4: _chrome.clear()
    S = 2; m = (BORDA + ARO + 8) * k
    bx0, by0, bx1, by1 = X - m, Y - m, X + 880 * k + m, Y + 1912 * k + m
    cx0, cy0, cx1, cy1 = max(0, int(bx0)), max(0, int(by0)), min(W, int(math.ceil(bx1))), min(H, int(math.ceil(by1)))
    if cx1 <= cx0 or cy1 <= cy0: _chrome[key] = None; return None
    lay = Image.new('RGBA', ((cx1 - cx0) * S, (cy1 - cy0) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    q = lambda x0, y0, x1, y1: (((X + x0 * k) - cx0) * S, ((Y + y0 * k) - cy0) * S, ((X + x1 * k) - cx0) * S, ((Y + y1 * k) - cy0) * S)
    o = BORDA + ARO
    for y0, y1, lado in ((300, 380, -1), (450, 580, -1), (610, 740, -1), (520, 720, 1)):
        x0, x1 = ((-o - 5, -o + 4) if lado < 0 else (880 + o - 4, 880 + o + 5))
        d.rounded_rectangle(q(x0, y0, x1, y1), radius=3 * k * S, fill=(74, 76, 82, 255))
    d.rounded_rectangle(q(-o, -o, 880 + o, 1912 + o), radius=(RAIO + o) * k * S, fill=(78, 80, 86, 255))       # aro grafite
    d.rounded_rectangle(q(-o + 2.5, -o + 2.5, 880 + o - 2.5, 1912 + o - 2.5), radius=(RAIO + o - 2.5) * k * S, fill=(36, 37, 41, 255))
    d.rounded_rectangle(q(-BORDA, -BORDA, 880 + BORDA, 1912 + BORDA), radius=(RAIO + BORDA) * k * S, fill=(2, 2, 3, 255))
    lay = lay.resize((cx1 - cx0, cy1 - cy0), Image.LANCZOS); _chrome[key] = (lay, cx0, cy0); return _chrome[key]
def celular(img, tela, z, fx, fy):
    k, X, Y = camera(0, z, fx, fy); sw, sh = 880 * k, 1912 * k
    ch = aparelho(k, X, Y)
    if ch: img.paste(ch[0], (ch[1], ch[2]), ch[0])
    x0, y0, x1, y1 = max(0, int(X)), max(0, int(Y)), min(W, int(math.ceil(X + sw))), min(H, int(math.ceil(Y + sh)))
    if x1 <= x0 or y1 <= y0: return
    sx0, sy0, sx1, sy1 = max(0, (x0 - X) / k), max(0, (y0 - Y) / k), min(880, (x1 - X) / k), min(1912, (y1 - Y) / k)
    t_ = tela.resize((x1 - x0, y1 - y0), Image.LANCZOS if k < 1 else Image.BICUBIC, box=(sx0, sy0, sx1, sy1))
    m = Image.new('L', ((x1 - x0) * 2, (y1 - y0) * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle(((X - x0) * 2, (Y - y0) * 2, (X - x0 + sw) * 2, (Y - y0 + sh) * 2), radius=RAIO * k * 2, fill=255)
    img.paste(t_, (x0, y0), m.resize((x1 - x0, y1 - y0), Image.BILINEAR))

def src_de(t):
    for (a, sa), (b, sb) in zip(MAPA, MAPA[1:]):
        if a <= t < b: return sa + (t - a) * (sb - sa) / (b - a)
    return MAPA[-1][1] if t >= MAPA[-1][0] else MAPA[0][1]

# ---------- take 1: o olho desperta ----------
def take1(t):
    img = PRETO.copy()
    des = ease_out((t - .35) / 1.75, 2.2)
    ign = ease_out((t - IGNICAO_1) / .22) if t >= IGNICAO_1 else 0
    flash = math.exp(-(t - IGNICAO_1) / .18) if t >= IGNICAO_1 else 0
    if des > 0: cola(img, olho(560, desenho=des, aberto=1, iris=ign, brilho=flash * 1.2), 540, 960)
    return img

# ---------- take 2: o problema (banco genérico, cortes secos no tique-taque) ----------
TAKES2 = [(3.0, (1.0, 440, 980), (1.12, 440, 980)), (CORTES_T2[0], (2.15, 440, 420), (2.3, 440, 420)), (CORTES_T2[1], (2.0, 440, 1060), (2.12, 440, 1060)),
          (CORTES_T2[2], (1.7, 440, 1230), (1.8, 440, 1200)), (CORTES_T2[3], (2.6, 400, 440), (2.8, 400, 440)), (CORTES_T2[4], (1.25, 440, 960), (1.38, 440, 960)),
          (CORTES_T2[5], (1.45, 440, 960), (1.55, 440, 960))]
_dess = {}
def take2(t):
    i = max(k for k, s in enumerate(TAKES2) if s[0] <= t); a = TAKES2[i][0]; b = TAKES2[i + 1][0] if i + 1 < len(TAKES2) else T3[0]
    u = (t - a) / (b - a); z, fx, fy = (lerp(TAKES2[i][1][j], TAKES2[i][2][j], u) for j in range(3))
    img = PRETO.copy(); celular(img, BANCO_D, z, fx, fy)
    img = ImageEnhance.Color(img).enhance(.55)                                     # frio, sem vida
    ap = ease((t - 3) / 5.7)
    bl = img.filter(ImageFilter.GaussianBlur(9 + 8 * ap)); img = Image.composite(bl, img, vinheta(ap))   # miopia: bordas fora de foco
    escuro = Image.new('RGB', (W, H), FUNDO); img = Image.composite(escuro, img, vinheta(ap).point(lambda v: int(v * .75)))
    img = img.convert('RGBA'); img.alpha_composite(TOPO2); img = img.convert('RGB'); legenda(img, t)
    return img

# ---------- take 3: a virada (o olho abre, os meses voam) ----------
MESES = ['nov', 'dez', 'jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
YL = 1130
def take3(t):
    # fundo: o celular do take 2 apagando sob o olho
    if t < ABRE_OLHO + .3:
        img = take2_fundo(t)
    else: img = PRETO.copy()
    abre = ease_out((t - ABRE_OLHO) / .3) if t >= ABRE_OLHO else 0
    entra = ease_out((t - T3[0]) / .35)
    mov = ease((t - (ABRE_OLHO + .3)) / .55)                                       # o olho vai para a esquerda e vira a origem da linha
    lado = lerp(lerp(700, 640, entra), 250, mov); cx = lerp(540, 150, mov); cy = lerp(1000, YL, mov)
    flash = math.exp(-(t - ABRE_OLHO) / .2) if t >= ABRE_OLHO else 0
    # linha do tempo
    if t > ABRE_OLHO + .45:
        ul = ease_out((t - ABRE_OLHO - .45) / .45); x_ini = cx + lado * .14; x_fim = lerp(x_ini, W + 40, ul)
        d = ImageDraw.Draw(img); d.line((x_ini, YL, x_fim, YL), fill=LIMA, width=6)
        # meses passando cada vez mais rápido (a câmera viaja para a frente)
        tt = t - (ABRE_OLHO + .65)
        if tt > 0:
            vel = 900 + 2600 * ease_in(tt / (DROP - ABRE_OLHO - .65), 1.8); desl = 900 * tt + 1300 * ease_in(tt / (DROP - ABRE_OLHO - .65), 2.6) * (DROP - ABRE_OLHO - .65)
            for i, m in enumerate(MESES):
                x = 480 + i * 330 - desl
                if -200 < x < W + 200 and x > x_ini + 40:
                    cola(img, texto_img(m, 112, LIMA, grosso=2), round(x), YL - 120, min(1, (x - x_ini - 40) / 120))   # uma cópia só: letras íntegras, sem rastro
                    d.ellipse((x - 12, YL - 12, x + 12, YL + 12), fill=LIMA)
    cola(img, olho(int(lado), aberto=lerp(.05, 1, abre), iris=abre, brilho=flash * 1.4), cx, cy, entra)
    if t > DROP - .25: img = Image.blend(img, Image.new('RGB', (W, H), LIMA), .35 * ease((t - (DROP - .25)) / .25))
    img = img.convert('RGBA'); img.alpha_composite(TOPO); img = img.convert('RGB'); legenda(img, t)
    return img
def take2_fundo(t):
    img = PRETO.copy(); celular(img, BANCO_D, 1.55 + .3 * ease((t - T3[0]) / .6), 440, 960)
    img = ImageEnhance.Color(img).enhance(.4); img = img.filter(ImageFilter.GaussianBlur(4 + 14 * ease((t - T3[0]) / .55)))
    return Image.blend(img, PRETO, min(1, .45 + .55 * ease((t - T3[0]) / .55)))

# ---------- takes 4 e 5: o produto (telas reais) ----------
CAM4 = [(T4[0], 2.05, 440, 300), (T4[0] + 1.3, 2.12, 440, 350), (T4[0] + 2.6, 2.3, 440, 570), (SALDOS - .01, 2.26, 440, 595),
        (SALDOS, 1.95, 440, 330), (SALDOS + 1.4, 2.05, 440, 380), (T5[0] - .01, 2.22, 440, 455)]
CAM5 = [(T5[0], 1.2, 440, 1000), (TOQUES[0] - .1, 1.2, 440, 1000), (TOQUES[0] + .45, 1.38, 440, 1250), (TOQUES[1] + .1, 1.4, 440, 1260),
        (TOQUES[1] + .55, 2.1, 440, 310), (T6[0], 2.16, 440, 310)]
def pulso(t):
    if not (DROP <= t < T6[0]): return 0
    n = math.floor((t - DROP) / (2 * B)); return math.exp(-(t - (DROP + n * 2 * B)) / .22)
def take45(t):
    img = Image.blend(BGL, BGL2, .5 * pulso(t))
    z, fx, fy = keys(t, CAM4 if t < T5[0] else CAM5)
    celular(img, quadro(src_de(t)), z, fx, fy)
    img = img.convert('RGBA'); img.alpha_composite(TOPO); img = img.convert('RGB'); legenda(img, t)
    return img

# ---------- take 6: fechamento ----------
TAG = None
def take6(t):
    img = PRETO.copy()
    flash = math.exp(-(t - T6[0]) / .25)
    ign = ease_out((t - T6[0]) / .2)
    if t < CORTA_PRETO:
        cola(img, olho(500, aberto=1, iris=ign, brilho=flash * 1.5), 540, 860)
        for a, b, qual in FECHO:
            if a <= t < b:
                u = ease_out((t - a) / .3); s = ease((b - t) / .16)
                el = {'tag': texto_img('VEJA ALÉM DOS NÚMEROS.', 50, LIMA, esp=7, grosso=1),
                      'marca': marca_img(), 'perfil': texto_img('@useeyeswide · Em breve', 54, TX, grosso=1)}[qual]
                cola(img, el, 540, 1250 + 26 * (1 - u), min(u, s))
    return img
_mc = {}
def marca_img():
    if 'm' in _mc: return _mc['m']
    f = fonte(700, 132); a = f.getlength('EYES WIDE'); b = f.getlength('.')
    im = Image.new('RGBA', (int(a + b) + 60, 210), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((30, 20), 'EYES WIDE', font=f, fill=TX + (255,), stroke_width=2, stroke_fill=TX + (255,)); d.text((30 + a, 20), '.', font=f, fill=LIMA + (255,), stroke_width=2, stroke_fill=LIMA + (255,))
    _mc['m'] = im; return im

def render(t):
    if t < T2[0]: return take1(t)
    if t < T3[0]: return take2(t)
    if t < DROP: return take3(t)
    if t < T6[0]: return take45(t)
    return take6(t)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'teste':
        for t in map(float, sys.argv[2:]): render(t).save(f'/tmp/claude-0/ad5/t_{t:05.2f}.png')
        sys.exit()
    out = '/tmp/claude-0/ad5/eyes-wide-anuncio-v4.mp4'
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', '/tmp/claude-0/ad5/audio.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    n = int(round(DUR * FPS))
    for i in range(n):
        ff.stdin.write(render(i / FPS).tobytes())
        if i % 150 == 0: print(i, '/', n, flush=True)
    ff.stdin.close(); ff.wait(); print('ok', out)
