"""Lê números da tela gravada sem OCR genérico: segmenta glifos e compara com os algarismos da DM Sans (fonte do app)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
FD = '/tmp/claude-0/vid4/fonts/DMSans-700.ttf'
def binar(im):
    a = np.asarray(im.convert('RGB')).astype(float); return a.max(2) > 120         # texto claro (lima/branco) sobre fundo escuro
def glifos(b):
    cols = b.any(0); out = []; i = 0
    while i < len(cols):
        if cols[i]:
            j = i
            while j < len(cols) and cols[j]: j += 1
            sub = b[:, i:j]; rows = np.where(sub.any(1))[0]; out.append(sub[rows[0]:rows[-1] + 1]); i = j
        else: i += 1
    return out
def norm(g): return np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((24, 36), Image.BILINEAR)).astype(float) / 255
TPL = {}
for tam in (60, 100):
    f = ImageFont.truetype(FD, tam)
    for d in '0123456789':
        im = Image.new('L', (tam, tam * 2), 0); ImageDraw.Draw(im).text((5, 5), d, font=f, fill=255, stroke_width=1, stroke_fill=255)
        b = np.asarray(im) > 120; g = glifos(b)[0]; TPL.setdefault(d, []).append(norm(g))
def ler(im):
    b = binar(im); gs = glifos(b)
    if not gs: return ''
    hmax = max(g.shape[0] for g in gs); s = ''
    for g in gs:
        if g.shape[0] < hmax * .45: s += '.' if g.shape[0] < hmax * .25 and g.shape[1] < hmax * .35 else ','   # ponto/vírgula
        else:
            n = norm(g); s += max(TPL, key=lambda d: max(-np.abs(n - t).mean() for t in TPL[d]))
    return s
if __name__ == '__main__':
    im = Image.open('/tmp/claude-0/ad5/crop4.png')
    for i in range(4):
        row = im.crop((0, 95 * i, 700, 95 * i + 95)); print(ler(row.crop((112 - 60 + 6, 0, 330, 95))), ler(row.crop((480, 0, 700, 95))))
