"""Gera a versão da planilha (painel-termometro.html) a partir do template, mantendo os dados de exemplo atuais."""
import re, pathlib
B = pathlib.Path(__file__).resolve().parent
RAIZ = B.parent
prod = open(RAIZ / 'painel-termometro.html', encoding='utf-8').read()
i = prod.index('const DADOS = '); j = prod.index('\n};\n', i) + 3
dados = prod[i:j]
t = open(B / 'template2.html', encoding='utf-8').read().replace('/*EW-MOTOR*/\n', open(B / 'motor.js', encoding='utf-8').read(), 1)
assert 'const DADOS = __DADOS__;' in t
out = t.replace('const DADOS = __DADOS__;', dados.rstrip('\n').rstrip(';') + ';', 1)
open(RAIZ / 'painel-termometro.html', 'w', encoding='utf-8').write(out)
print('ok', len(out))
