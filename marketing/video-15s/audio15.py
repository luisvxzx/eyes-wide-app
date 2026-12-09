"""Trilha do vídeo 2 (15 s): mesma batida e mesmo fechamento do vídeo 1 + os mesmos efeitos (tique-taque, cortes, ignição da íris)."""
import sys, numpy as np
from scipy.signal import fftconvolve
from scipy.io import wavfile
sys.path.insert(0, '/tmp/claude-0/ad15'); from plano15 import *
# funções de som do vídeo 1 (mesmo código): ajudantes, instrumentos e efeitos
src = open('/tmp/claude-0/ad5/musica.py', encoding='utf-8').read()
cab = src[:src.index('# ---------------- harmonia')]
efx = src[src.index('def oitocentos_seco'):src.index('put(fx, oitocentos_seco()')]
ns = {}; exec(cab, ns); exec(efx, ns)
SR = ns['SR']; at = lambda t: int(round(t * SR)); N = at(DUR)
V1 = np.load('/tmp/claude-0/ad15/musica_v1_sem_fx.npy')            # música do vídeo 1, sem efeitos, já com a automação dele
mus = np.zeros((N, 2)); fx = np.zeros((N, 2)); send = np.zeros((N, 2))
def cola(buf, sig, t, g=1.0, pan=0.0, s=0.0):
    if sig.ndim == 1: sig = np.stack([sig, sig], 1)
    i = at(t); j = min(N, i + len(sig)); x = sig[:j - i] * g
    L, R = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
    buf[i:j, 0] += x[:, 0] * L; buf[i:j, 1] += x[:, 1] * R
    if s: send[i:j, 0] += x[:, 0] * L * s; send[i:j, 1] += x[:, 1] * R * s
def trecho(a, b, fade_fim=.012):
    x = V1[at(a):at(b)].astype(float).copy(); k = at(fade_fim); x[-k:] *= np.linspace(1, 0, k)[:, None]; x[:at(.004)] *= np.linspace(0, 1, at(.004))[:, None]; return x
# batida: a virada do vídeo 1 (13,0 s) entra quando o olho abre; o fechamento do vídeo 1 (25,0 s) entra no take 4
cola(mus, trecho(13.0, 13.0 + (T4[0] - T3[0])), T3[0])
fecho = trecho(25.0, 25.0 + (DUR - T4[0]), fade_fim=.35); cola(mus, fecho, T4[0])
# tique-taque: baixo no take 1, cronômetro no take 2, para seco na virada
k = 0; t = T3[0] - B / 2
ticks = []
while t >= 0.05: ticks.append(t); t -= B / 2
for i, t in enumerate(sorted(ticks)):
    forte = (round((T3[0] - t) / (B / 2)) % 2 == 0)
    g = (.30 if t < T2[0] else .55) * (1 if forte else .75)
    cola(fx, ns['tique'](2900 if forte else 1700, 1.0), t, g, pan=-.2 if forte else .2)
for c in [T2[0]] + CORTES: cola(fx, ns['corte_seco'](), c, .8)          # cortes secos
cola(fx, ns['ignicao'](), T3[0], .55, s=.6)                            # o olho abre: a íris acende (assinatura do vídeo 1)
cola(fx, ns['ignicao'](), T4[0], .6, s=.8)                             # fechamento: a íris acende uma última vez
verb = fftconvolve(send, ns['ir'](3.4), axes=0)[:N]
mix = mus + fx + verb
mix = ns['hp'](mix, 25)
pk = np.max(np.abs(mix)); mix = np.tanh(mix / pk * 1.4) / np.tanh(1.4); mix *= .89 / np.max(np.abs(mix))
wavfile.write('/tmp/claude-0/ad15/audio_bruto.wav', SR, (mix * 32767).astype(np.int16)); print('ok', len(ticks), 'tiques; último', round(max(ticks), 3))
