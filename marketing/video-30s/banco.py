"""Take 2: tela de um app de banco GENÉRICO (sem marca, cinza frio) — saldo baixo e contas vencendo. 880x1912 (mesma escala da gravação)."""
from PIL import Image, ImageDraw, ImageFont
FD = '/tmp/claude-0/vid4/fonts/DMSans-%d.ttf'
f = lambda w, s: ImageFont.truetype(FD % w, s)
W, H = 880, 1912
BG = (22, 23, 26); CARD = (34, 35, 39); LINHA = (48, 49, 54); TX = (226, 227, 230); TX2 = (140, 142, 148); ALERTA = (214, 104, 96)
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
# topo
d.text((56, 150), 'Conta corrente', font=f(500, 30), fill=TX2)
d.text((56, 192), 'Agência 0001 · Conta 12345-6', font=f(400, 26), fill=(100, 102, 108))
d.ellipse((760, 140, 824, 204), fill=CARD); d.text((792, 172), '•••', font=f(700, 22), fill=TX2, anchor='mm')
# saldo
d.rounded_rectangle((40, 270, 840, 560), radius=36, fill=CARD)
d.text((84, 320), 'Saldo disponível', font=f(500, 32), fill=TX2)
d.text((84, 372), 'R$ 312,48', font=f(700, 104), fill=TX)
d.text((84, 500), 'Atualizado hoje, 21 de outubro', font=f(400, 26), fill=(110, 112, 118))
# ações
for i, nome in enumerate(['Transferir', 'Pagar', 'Extrato', 'Cartões']):
    cx = 130 + i * 207
    d.ellipse((cx - 56, 610, cx + 56, 722), fill=CARD)
    d.rounded_rectangle((cx - 18, 650, cx + 18, 684), radius=6, outline=TX2, width=4)
    d.text((cx, 762), nome, font=f(500, 26), fill=TX2, anchor='mm')
# contas a vencer
d.text((56, 850), 'Contas a vencer', font=f(700, 38), fill=TX)
contas = [('Energia', 'vence hoje', 'R$ 176,90', True), ('Aluguel', 'vence amanhã', 'R$ 1.500,00', True),
          ('Cartão de crédito', 'vence em 3 dias', 'R$ 1.284,90', False), ('Internet', 'vence em 7 dias', 'R$ 99,90', False),
          ('Condomínio', 'vence em 9 dias', 'R$ 404,00', False)]
y = 920
for nome, quando, valor, urg in contas:
    d.rounded_rectangle((40, y, 840, y + 132), radius=28, fill=CARD)
    d.ellipse((76, y + 34, 140, y + 98), fill=LINHA)
    d.text((168, y + 36), nome, font=f(600, 34), fill=TX)
    d.text((168, y + 82), quando, font=f(500, 27), fill=ALERTA if urg else TX2)
    d.text((806, y + 66), valor, font=f(700, 34), fill=TX, anchor='rm')
    y += 152
# barra inferior
d.rectangle((0, 1700, W, H), fill=(18, 19, 22)); d.line((0, 1700, W, 1700), fill=LINHA, width=2)
for i, nome in enumerate(['Início', 'Pagar', 'Cartões', 'Perfil']):
    cx = 110 + i * 220
    d.rounded_rectangle((cx - 22, 1740, cx + 22, 1784), radius=10, outline=TX if i == 0 else (90, 92, 98), width=4)
    d.text((cx, 1814), nome, font=f(500, 24), fill=TX if i == 0 else (90, 92, 98), anchor='mm')
im.save('/tmp/claude-0/ad5/banco.png'); print('ok')
