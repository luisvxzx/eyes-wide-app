import sys; sys.argv = ['x']
sys.path.insert(0, '/tmp/claude-0/ad5')
from plano import *
import montagem as MG
pior = []
for i in range(int(DUR * FPS)):
    t = i / FPS
    if T2[0] <= t < T3[0]:
        k_ = max(j for j, s in enumerate(MG.TAKES2) if s[0] <= t); a = MG.TAKES2[k_][0]; b = MG.TAKES2[k_ + 1][0] if k_ + 1 < len(MG.TAKES2) else T3[0]
        u = (t - a) / (b - a); z, fx, fy = (MG.lerp(MG.TAKES2[k_][1][j], MG.TAKES2[k_][2][j], u) for j in range(3))
    elif T3[0] <= t < ABRE_OLHO + .3: z, fx, fy = 1.07 + .06 * MG.ease((t - T3[0]) / .6), 440, 960
    elif DROP <= t < T6[0]: z, fx, fy = MG.keys(t, MG.CAM4 if t < T5[0] else MG.CAM5)
    else: continue
    k, X, Y = MG.camera(0, z, fx, fy); o = (MG.BORDA + MG.ARO + 6) * k
    box = (X - o, Y - o, X + 880 * k + o, Y + 1912 * k + o)
    marg = min(box[0], box[1] - 470, MG.W - box[2], MG.H - box[3])
    pior.append((marg, round(t, 2), round(min(z, 1.15), 3)))
pior.sort()
print('menor margem (px) entre aparelho e borda/texto:', pior[:3]); print('zoom máximo:', max(p[2] for p in pior))
