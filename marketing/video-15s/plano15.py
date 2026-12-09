"""Vídeo 2 (15 s, 9:16): tempos presos à grade de 70 BPM do vídeo 1; a batida entra exatamente na abertura do olho (7,0 s)."""
BPM = 70; B = 60 / BPM
DUR = 15.0; FPS = 30
VIRADA = 7.0
def bt(n): return round(VIRADA + n * B, 4)
T1 = (0.0, 3.0)                 # pergunta no preto, tique-taque baixo
T2 = (3.0, VIRADA)              # cortes secos no tique-taque: banco, calendário, lista
T3 = (VIRADA, bt(6))            # olho abre + batida; Saldos real
T4 = (bt(6), DUR)               # fechamento (o do vídeo 1)
CORTES = [bt(-3), bt(-2), bt(-1)]   # 4,43 · 5,29 · 6,14
OLHO_FIM = VIRADA + .78         # o olho abre e cede lugar à tela real
LEG3 = (OLHO_FIM + .3, T4[0] - .14, "Ele já sabe\nmeses antes.")
FECHO = [(T4[0] + .5, 13.72, 'tag'), (13.82, 14.78, 'perfil')]
CORTA_PRETO = 14.9
