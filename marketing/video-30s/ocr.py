import sys, json, bisect, subprocess, os
sys.path.insert(0, '/tmp/claude-0/ad5'); from plano import *
from PIL import Image, ImageOps
from leitor import ler
FRM = CAP['frames']; TS = [f[0] - T0 for f in FRM]
def src_de(t):
    for (a, sa), (b, sb) in zip(MAPA, MAPA[1:]):
        if a <= t < b: return sa + (t - a) * (sb - sa) / (b - a)
    return MAPA[-1][1]
def nome(src): return FRM[max(0, bisect.bisect_right(TS, src) - 1)][1]
def ocr(im):
    g = ImageOps.invert(im.convert('L')).resize((im.width * 3, im.height * 3), Image.LANCZOS).point(lambda v: 0 if v < 140 else 255)
    g.save('/tmp/claude-0/ad5/_o.png')
    r = subprocess.run(['tesseract', '/tmp/claude-0/ad5/_o.png', '-', '--psm', '7', '-c', 'tessedit_char_whitelist=0123456789.,'], capture_output=True, text=True).stdout.strip()
    return r
import re
def val(s, cent):
    s0 = s.replace(' ', '')
    if cent and not re.fullmatch(r'\d{1,3}([.,]\d{3})?[.,]\d{2}', s0): return ('ILEGÍVEL', s0)
    if not cent and not re.fullmatch(r'\d{1,3}(\.\d{3})?', s0): return ('ILEGÍVEL', s0)
    s = s.replace('.', '').replace(' ', '')
    if cent:
        dg = ''.join(ch for ch in s0 if ch.isdigit()); return int(dg) / 100   # os 2 últimos dígitos são os centavos
    return float(s.replace(',', '')) if s.replace(',', '').isdigit() else None
cache = {}
def leituras(t0, t1, campos):
    out = []
    for i in range(int(t0 * FPS), int(t1 * FPS) + 1):
        t = i / FPS; n = nome(src_de(t))
        if n not in cache: cache[n] = Image.open('/tmp/claude-0/ad5/cap/' + n).convert('RGB')
        im = cache[n]; out.append((round(t, 3), [val(ler(im.crop(box)), cent) for box, cent in campos]))
    return out
HERO = ((133, 405, 520, 505), True); S1 = ((118, 882, 340, 958), False); S2 = ((560, 882, 780, 958), False)
r4 = leituras(T4[0], T4[0] + 2.7, [HERO, S1, S2])
r5 = leituras(bt(11) - .3, bt(11) + 1.9, [HERO])
json.dump({'t4': r4, 't5': r5}, open('/tmp/claude-0/ad5/ocr.json', 'w'))
def checa(rs, k, sobe, final):
    il = [(t, v[k]) for t, v in rs if isinstance(v[k], tuple)]
    if il: print('  ilegíveis:', il[:6])
    vs = [(t, v[k]) for t, v in rs if v[k] is not None and not isinstance(v[k], tuple)]
    ruins = [(a, b) for a, b in zip(vs, vs[1:]) if (b[1] < a[1] - 1e-6 if sobe else b[1] > a[1] + 1e-6)]
    return len(vs), len(rs), ruins[:5], vs[-1]
print('herói take 4 (lidos, total, quebras, último):', checa(r4, 0, True, 1957.86))
print('sobra lançada:', checa(r4, 1, True, 2017)); print('sobra estimativas:', checa(r4, 2, True, 652))
print('herói take 5:', checa(r5, 0, False, 1869.96))
print('primeiros:', r4[:3]); print('take5 primeiro/último:', r5[0], r5[-1])
