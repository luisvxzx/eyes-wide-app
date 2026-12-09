"""Trilha original do anúncio: trap melódico escuro, 70 BPM meio-tempo, lá menor — tudo sintetizado aqui.
Piano em tom menor, 808 profundo, hi-hats esparsos, palmas no 3; começa quase em silêncio, cresce no take 3,
pico nos takes 4 e 5, resolve limpo no fechamento. Efeitos por cima. Sai em audio.wav (44,1 kHz, estéreo)."""
import sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
sys.path.insert(0, '/tmp/claude-0/ad5'); from plano import *

SR = 44100; N = int(SR * DUR); rng = np.random.default_rng(7)
mus = np.zeros((N, 2)); drums = np.zeros((N, 2)); fx = np.zeros((N, 2)); verb_send = np.zeros((N, 2))
at = lambda t: int(round(t * SR))
def put(buf, sig, t, g=1.0, pan=0.0, send=0.0):
    if sig.ndim == 1: sig = np.stack([sig, sig], 1)
    i = at(t)
    if i >= N: return
    if i < 0: sig = sig[-i:]; i = 0
    j = min(N, i + len(sig)); s = sig[:j - i] * g
    L, R = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
    buf[i:j, 0] += s[:, 0] * L; buf[i:j, 1] += s[:, 1] * R
    if send: verb_send[i:j, 0] += s[:, 0] * L * send; verb_send[i:j, 1] += s[:, 1] * R * send
lp = lambda x, f, o=2: sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x, axis=0)
hp = lambda x, f, o=2: sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x, axis=0)
bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x, axis=0)
noise = lambda n: rng.uniform(-1, 1, n)
def env(n, a, d, sus=0.0, curva=1.0):
    t = np.arange(n) / SR; e = sus + (1 - sus) * np.exp(-t / d) ** curva; na = max(1, int(a * SR)); e[:na] *= np.linspace(0, 1, na); return e
def fim_suave(x, ms=8):
    k = min(len(x), int(ms / 1000 * SR)); x = x.copy(); x[-k:] *= np.linspace(1, 0, k)[:, None] if x.ndim > 1 else np.linspace(1, 0, k); return x
nota = lambda nome: 440 * 2 ** ((nome - 69) / 12)   # MIDI → Hz

# ---------------- instrumentos ----------------
def piano(m, dur, vel=.6, brilho=1.0):
    f = nota(m); n = int((dur + 2.2) * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for k in range(1, 10):
        fk = f * k * (1 + .0004 * k * k)                 # leve inarmonicidade de corda
        if fk > 9000: break
        a = (1 / k ** 1.25) * (brilho if k > 3 else 1); dec = 1.6 / (1 + .55 * k)
        out += a * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t / dec)
    out += .5 * np.sin(2 * np.pi * f * 1.002 * t) * np.exp(-t / 1.4)   # batimento suave
    out *= env(n, .003, 9, 0)
    rel = int(dur * SR); out[rel:] *= np.exp(-np.arange(n - rel) / SR / .35)   # solta a tecla
    h = lp(noise(int(.02 * SR)), 2500) * env(int(.02 * SR), .0005, .006); out[:len(h)] += h * .3   # martelo
    st = np.stack([out, np.roll(out, int(.0007 * SR))], 1)
    return st * vel * .36
def b808(m, dur, vel=1.0, glide=None, punch=True):
    f = nota(m); n = int((dur + .05) * SR); t = np.arange(n) / SR
    fr = f * (1 + 1.6 * np.exp(-t / .028))                              # queda de pitch do ataque
    if glide is not None: fr = fr * np.where(t > glide[0], 2 ** ((glide[1]) * np.clip((t - glide[0]) / .12, 0, 1) / 12), 1)
    ph = 2 * np.pi * np.cumsum(fr) / SR; x = np.sin(ph)
    x = np.tanh(x * 2.2) / np.tanh(2.2)                                  # saturação: harmônicos audíveis no celular
    e = env(n, .002, dur * .55, 0); x *= e; x = fim_suave(x, 25)
    if punch: c = hp(noise(int(.006 * SR)), 1800) * .35; x[:len(c)] += c
    return lp(x, 900) * vel * .5
def palma(vel=1.0):
    n = int(.45 * SR); x = np.zeros(n)
    for k, d in enumerate((0, .009, .018, .028)):
        i = int(d * SR); b = bp(noise(n - i), 900, 4200) * env(n - i, .0005, .012 if k < 3 else .09); x[i:] += b * (1 if k == 3 else .8)
    return np.stack([x, np.roll(x, 40)], 1) * vel * .5
def hat(vel=1.0, aberto=False):
    n = int((.22 if aberto else .05) * SR); x = hp(noise(n), 7000, 4) * env(n, .0003, .07 if aberto else .012)
    return x * vel * .32
def caixa_rufo(vel):
    n = int(.12 * SR); x = bp(noise(n), 1200, 6000) * env(n, .0005, .03) + np.sin(2 * np.pi * 190 * np.arange(n) / SR) * env(n, .001, .03) * .4
    return x * vel * .45

# reverb: resposta ao impulso sintética (cauda escura, estéreo descorrelacionado)
def ir(seg, escuro=5000):
    n = int(seg * SR); t = np.arange(n) / SR; e = np.exp(-t / (seg / 6.5))
    return np.stack([lp(noise(n) * e, escuro), lp(noise(n) * e, escuro)], 1) * .06

# ---------------- harmonia (lá menor): Am – F – Dm – E ----------------
ACORDES = {'Am': [57, 60, 64], 'F': [53, 57, 60], 'Dm': [50, 53, 57], 'E': [52, 56, 59]}
RAIZ = {'Am': 33, 'F': 29, 'Dm': 26, 'E': 28}          # 808: A1, F1, D1, E1
ARP = {'Am': [76, 72, 69, 72, 76, 79, 76, 72], 'F': [77, 72, 69, 72, 77, 81, 77, 72],
       'Dm': [74, 69, 65, 69, 74, 77, 74, 69], 'E': [76, 71, 68, 71, 76, 80, 76, 71]}
compasso = lambda m: DROP + m * 4 * B                   # início do compasso m (0 = a virada)
SEQ = {-3: 'Am', -2: 'F', -1: 'Dm', 0: 'Am', 1: 'F', 2: 'Dm', 3: 'E'}
E8 = B / 2

# take 1: quase silêncio — só uma nota longa e grave de piano depois da ignição
put(mus, piano(45, 2.0, .35, .6), IGNICAO_1 + .05, send=.5)
# piano: takes 2 a 5
for m, ac in SEQ.items():
    t0 = compasso(m)
    if t0 >= T6[0]: continue
    sec = 'baixo' if t0 < T3[0] else 'meio' if t0 < DROP else 'cheio'
    g = {'baixo': .55, 'meio': .8, 'cheio': 1.0}[sec]
    for nn in ACORDES[ac]: put(mus, piano(nn - 12, 4 * B * .95, .5 * g, .7), t0, send=.35)       # acorde grave no 1
    passos = [0, 2, 3, 5, 6] if sec == 'baixo' else [0, 1, 2, 3, 5, 6, 7] if sec == 'meio' else list(range(8))
    for k in passos:
        tk = t0 + k * E8
        if tk >= T6[0] - .02: break
        if m == -1 and k >= 4: ac2 = 'E'
        else: ac2 = ac
        v = (.55 if k % 2 == 0 else .38) * g * (1.0 if k != 0 else 1.15)
        put(mus, piano(ARP[ac2][k], E8 * 1.6, v, 1.0), tk, pan=-.25 if k % 2 else .25, send=.45)
    if m == -1: [put(mus, piano(nn - 12, 2 * B * .9, .45 * g, .7), t0 + 2 * B, send=.35) for nn in ACORDES['E']]
# almofada grave (sub-pad) que sobe no take 3
n = N; t = np.arange(n) / SR
pad = np.zeros(n)
for f in (nota(45), nota(52), nota(57)):
    pad += np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 2.003 * t)
cur = np.interp(t, [0, 3, T3[0], DROP - .1, DROP, T6[0], T6[0] + .1, DUR], [0, .02, .05, .16, .07, .07, .0, 0])
mus += np.stack([lp(pad * cur, 900)] * 2, 1) * .18

# ---------------- bateria (meio-tempo): takes 4 e 5 ----------------
HATS = [0, 2, 4, 6, 8, 10, 12, 13, 14, 15]          # 16 avos; rolo no fim do compasso
for m in range(0, 4):
    t0 = compasso(m); ac = SEQ[m]; s16 = B / 4
    if t0 >= T6[0]: break
    # 808: 1 (longo), 2e (curto), 3a (com glide de volta) — padrão de trap meio-tempo
    for passo, dur, vel, gl in ((0, 1.9, 1.0, None), (7, .45, .8, None), (10, .9, .85, (.35, -2) if m % 2 else None)):
        tt = t0 + passo * s16
        if tt < T6[0] - .05: put(drums, b808(RAIZ[ac], min(dur, T6[0] - tt), vel, gl), tt)
    tc = t0 + 8 * s16
    if tc < T6[0]: put(drums, palma(1.0), tc, send=.35)                      # palma no 3
    for k in HATS:
        th = t0 + k * s16
        if th >= T6[0] - .02: continue
        if k >= 12 and m in (1, 3):                                         # rolo em tercinas
            for r in range(3): put(drums, hat(.55 + .15 * r), th + r * s16 / 1.5, pan=.3)
        elif k < 12 or k == 12:
            put(drums, hat(.8 if k % 4 == 0 else .55), th, pan=.3 if k % 4 else -.1)
    if m == 1: put(drums, hat(.5, True), t0 + 6 * s16, pan=-.3)
# take 3: entram hats esparsos, rufo acelerando até a virada
for k in range(6): put(drums, hat(.35 + .05 * k), bt(-3) + k * B / 2, pan=.25)
ru = []; tt = bt(-1.5)
while tt < DROP - .03:
    u = (tt - bt(-1.5)) / (DROP - bt(-1.5)); ru.append((tt, .25 + .75 * u)); tt += (B / 4) * (1 - .55 * u)
for tt, v in ru: put(drums, caixa_rufo(v), tt, send=.25)
# riser: ruído filtrado subindo do take 3 até a virada
n = at(DROP) - at(ABRE_OLHO); x = noise(n); u = np.linspace(0, 1, n); out = np.zeros(n); seg = 24
for i in range(seg):
    a_, b_ = i * n // seg, (i + 1) * n // seg; f = 300 * (20 ** ((i + .5) / seg)); out[a_:b_] = bp(x, f * .7, min(f * 1.5, 16000))[a_:b_]
put(mus, out * u ** 2.2 * .5, ABRE_OLHO, send=.3)

# ---------------- fechamento: acorde de lá menor limpo + 808 final com cauda ----------------
for nn in (45, 57, 60, 64, 69): put(mus, piano(nn, 3.6, .55, .8), T6[0], send=.8)
put(drums, b808(33, 3.2, 1.1), T6[0])

# ---------------- efeitos ----------------
def oitocentos_seco(): return b808(33, .85, 1.0)
def tique(f, v):
    n = int(.03 * SR); tt = np.arange(n) / SR; return (np.sin(2 * np.pi * f * tt) * .6 + hp(noise(n), 3000) * .4) * env(n, .0003, .005) * v
def corte_seco():
    n = int(.14 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * (70 + 60 * np.exp(-tt / .02)) * tt) * env(n, .001, .045) * .9 + hp(noise(n), 2500) * env(n, .0003, .008) * .5)
def whoosh_grave(dur=1.35):
    n = int(dur * SR); x = noise(n); u = np.linspace(0, 1, n); out = np.zeros(n); seg = 16
    for i in range(seg):
        a_, b_ = i * n // seg, (i + 1) * n // seg; f = 1400 * (.08 ** ((i + .5) / seg)); out[a_:b_] = bp(x, max(40, f * .6), f * 1.6)[a_:b_]
    sub = np.sin(2 * np.pi * np.cumsum(90 - 50 * u) / SR) * np.sin(np.pi * u) ** 2 * .6
    return (out * np.sin(np.pi * u ** .6) ** 1.5 * 1.4 + sub)
def clique_ui(v=1.0):
    n = int(.04 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1900 * tt) * .5 + hp(noise(n), 4000) * .5 + np.sin(2 * np.pi * 180 * tt) * .5) * env(n, .0003, .007) * v
def blip(f, v=1.0):
    n = int(.028 * SR); tt = np.arange(n) / SR; return np.sign(np.sin(2 * np.pi * f * tt)) * env(n, .0005, .008) * v * .25
def ignicao():
    n = int(1.6 * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for f, a in ((2637, .5), (3951, .35), (5274, .25), (7040, .15)): x += a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / .35)
    x += hp(noise(n), 6000) * np.exp(-tt / .12) * .35
    sw = np.sin(2 * np.pi * np.cumsum(200 + 1800 * (1 - np.exp(-tt / .08))) / SR) * np.exp(-tt / .1) * .25   # "acende"
    return np.stack([x + sw, np.roll(x, 90) + sw], 1) * env(n, .004, 9)[:, None]

put(fx, oitocentos_seco(), .08, .95)                           # hit seco na abertura
put(fx, ignicao(), IGNICAO_1, .55, send=.6)                    # íris acende
for k in range(int((T3[0] - 3.0) / (B / 2)) + 1):              # tique-taque sutil no take 2
    tt = bt(-11.5) + k * B / 2
    if 3.05 <= tt < T3[0]: put(fx, tique(2900 if k % 2 == 0 else 1700, .5 if k % 2 == 0 else .38), tt, pan=.2 if k % 2 else -.2)
for c in CORTES_T2: put(fx, corte_seco(), c, .8)               # cortes secos
put(fx, whoosh_grave(), ABRE_OLHO - .2, .75, send=.4)           # linha do tempo se expande
put(fx, clique_ui(.8), CLIQUE_SALDOS)                          # toque na aba Saldos
for tq in TOQUES: put(fx, clique_ui(1.0), tq)
for tc in TECLAS: put(fx, clique_ui(.65), tc)
for (a_, b_), sobe in ((CONTA_1, True), (CONTA_2, False)):     # contador digital
    tt = a_; i = 0
    while tt < b_:
        u = (tt - a_) / (b_ - a_); f = (900 + 1500 * u) if sobe else (2200 - 900 * u)
        put(fx, blip(f, .55 * (1 - .6 * u)), tt); tt += .045 + .09 * u ** 2; i += 1
put(fx, ignicao(), T6[0], .6, send=.8)                         # íris acende uma última vez

ar_sala = lp(noise(at(3.2)), 600) * .004; put(mus, ar_sala * np.interp(np.arange(len(ar_sala)) / SR, [0, .4, 2.6, 3.2], [0, 1, 1, 0]), 0)
# ---------------- mix ----------------
verb = fftconvolve(verb_send, ir(3.4), axes=0)[:N]
music = mus + drums * 1.0 + verb
# sidechain leve do piano/pad sob o 808 (respiração do trap)
sc = np.ones(N)
for m in range(0, 4):
    for passo in (0, 7, 10):
        i = at(compasso(m) + passo * B / 4)
        if i < at(T6[0]):
            k = min(N - i, int(.25 * SR)); sc[i:i + k] = np.minimum(sc[i:i + k], 1 - .35 * np.exp(-np.arange(k) / SR / .08))
mix = (mus + verb) * sc[:, None] + drums   # sem os efeitos do vídeo 1
# automação: quase silêncio no take 1, cresce no 3, pico 4–5, resolve no 6
g = np.interp(np.arange(N) / SR, [0, 2.9, 3.0, T3[0], DROP - .01, DROP, T6[0] - .01, T6[0], DUR - .5, DUR], [1, 1, .85, .62, .8, 1.25, 1.25, 1.05, .95, 0])
mix *= g[:, None]
mix = hp(mix, 25)
np.save('/tmp/claude-0/ad15/musica_v1_sem_fx.npy', mix.astype(np.float32)); raise SystemExit
pk = np.max(np.abs(mix)); mix = np.tanh(mix / pk * 1.4) / np.tanh(1.4)          # limitador suave
mix *= .89 / np.max(np.abs(mix))
wavfile.write('/tmp/claude-0/ad5/audio_bruto.wav', SR, (mix * 32767).astype(np.int16))
print('ok', round(DUR, 2), 's')
