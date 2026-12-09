"""Gera o EYES WIDE em modo app (sem planilha): app/eyes-wide-app.html"""
import re, pathlib
B = pathlib.Path(__file__).resolve().parent
t = (B / 'template2.html').read_text(encoding='utf-8')
INI, FIM = '/* ===== DADOS-TERMOMETRO-INICIO ===== */', '/* ===== DADOS-TERMOMETRO-FIM ===== */'
CARREGA = """
const DADOS = (function () {
  const pad = n => String(n).padStart(2, "0"), agora = new Date();
  let hj = pad(agora.getDate()) + "/" + pad(agora.getMonth() + 1) + "/" + agora.getFullYear();
  try { const t = localStorage.getItem("eyeswide.hoje"); if (t) hj = t; } catch (e) {}       /* só para testes */
  let d = null; try { d = JSON.parse(localStorage.getItem("eyeswide.dados.v1")); } catch (e) {}
  if (!d || typeof d !== "object" || !Array.isArray(d.lancamentos)) d = { meta: { novo: true }, config: {}, cartoes: [], fixos: [], lancamentos: [], conciliacoes: [] };
  d.meta = Object.assign({}, d.meta, { planilha: "EYES WIDE", origem: "app", dataReferencia: hj, geradoEm: hj });
  return d;
})();
"""
a, b = t.find(INI), t.find(FIM)
t = t[:a + len(INI)] + CARREGA + t[b:]
t = t.replace('/*EW-APP-CSS*/', (B / 'app/app.css').read_text(encoding='utf-8'), 1)
t = t.replace('<!--EW-APP-->', '<script>\n' + (B / 'app/app.js').read_text(encoding='utf-8') + '\n</script>', 1)
t = t.replace('<title>EYES WIDE</title>', '<title>EYES WIDE</title>', 1)
# UI v2 (D1): slogan em português direto no HTML do app (a versão da planilha continua com o dela)
assert '<p class="ew-tagline">SEE BEYOND THE NUMBERS.</p>' in t
t = t.replace('<p class="ew-tagline">SEE BEYOND THE NUMBERS.</p>', '<p class="ew-tagline">VEJA ALÉM DOS NÚMEROS.</p>', 1)
(B / 'app/eyes-wide-app.html').write_text(t, encoding='utf-8')
print('ok', len(t))
