"""Roteiro do anúncio (30 s, 9:16). Tempos em segundos do vídeo final, presos à grade de 70 BPM (virada exata em 13,0 s)."""
import json
BPM = 70; B = 60 / BPM                 # 0,857 s por tempo
DROP = 13.0                            # entra a batida cheia (take 4)
def bt(n): return round(DROP + n * B, 4)   # n tempos depois (ou antes) da virada
DUR = 30.0; FPS = 30

# takes
T1 = (0.0, 3.0)                        # abertura: o olho se desenha, a íris acende
T2 = (3.0, 9.0)                        # o problema: app de banco genérico, cortes no tique-taque
T3 = (9.0, DROP)                       # a virada: o olho abre, a linha do tempo dos meses
T4 = (DROP, bt(9))                     # o produto: Resumo (previsão) → Saldos
T5 = (bt(9), bt(14))                   # ritmo: lançar em 3 toques, previsão atualiza
T6 = (bt(14), DUR)                     # fechamento: logo, textos, preto
SALDOS = bt(5)                         # troca do Resumo para Saldos dentro do take 4

IGNICAO_1 = 2.25                       # íris acende na abertura
CORTES_T2 = [bt(-10), bt(-9), bt(-8), bt(-7), bt(-6), bt(-5)]   # cortes secos no tique-taque
ABRE_OLHO = bt(-4)                     # 9,57: o olho "abre" e a linha do tempo dispara (whoosh)

# legendas: (início, fim, texto) — uma por vez
LEG = [
    (3.55, CORTES_T2[-1] - .05, "Seu saldo só mostra o hoje."),
    (ABRE_OLHO + .35, DROP - .12, "E se você enxergasse\nos próximos meses?"),
    (DROP + .25, SALDOS - .1, "Previsão dos meses que vêm."),
    (SALDOS + .2, T5[0] - .1, "Qual mês aperta\nantes de ele chegar."),
    (T5[0] + .25, T6[0] - .12, "Lançou, previu."),
]
FECHO = [(T6[0] + .55, 26.75, 'tag'), (26.85, 27.95, 'marca'), (28.05, 29.0, 'perfil')]
CORTA_PRETO = 29.9

# gravação real (cap/idx.json): trechos da gravação → tempo do vídeo (lineares por partes)
CAP = json.load(open('/tmp/claude-0/ad5/cap/idx.json'))
T0 = CAP['frames'][0][0]; M = {k: v - T0 for k, v in CAP['marcas'].items()}
# âncoras (tempo do vídeo, tempo da gravação)
MAPA = [
    (T4[0], M['res'] - .15), (T4[0] + 2.4, M['res'] + 1.9), (SALDOS, M['sal'] - .02),
    (SALDOS + .1, M['sal'] + .08), (T5[0], M['lan0'] - .02),
    (T5[0] + .01, M['lan1'] - .45), (bt(9.5), M['lan1']), (bt(10), M['lan2']), (bt(11), M['lan3']),
    (bt(11) + .35, M['lan4']), (bt(11) + 1.6, M['lan4'] + 1.15), (T6[0], M['fim']),
]
TOQUES = [bt(9.5), bt(11)]                              # + e salvar
TECLAS = [bt(10) + i * .12 * 1 for i in range(4)]       # 4 dígitos (8790)
CONTA_1 = (T4[0] + .05, T4[0] + 2.4)                    # contador subindo
CONTA_2 = (bt(11) + .35, bt(11) + 1.6)                  # previsão recalculando
CLIQUE_SALDOS = SALDOS
