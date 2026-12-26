"""Gera o EYES WIDE em modo app (sem planilha): app/eyes-wide-app.html"""
import pathlib
B = pathlib.Path(__file__).resolve().parent
t = (B / 'template2.html').read_text(encoding='utf-8').replace('/*EW-MOTOR*/\n', (B / 'motor.js').read_text(encoding='utf-8'), 1)
INI, FIM = '/* ===== DADOS-TERMOMETRO-INICIO ===== */', '/* ===== DADOS-TERMOMETRO-FIM ===== */'
CARREGA = """
const DADOS = (function () {
  const pad = n => String(n).padStart(2, "0"), agora = new Date();
  let hj = pad(agora.getDate()) + "/" + pad(agora.getMonth() + 1) + "/" + agora.getFullYear();
  try { const t = localStorage.getItem("eyeswide.hoje"); if (t) hj = t; } catch (e) {}       /* só para testes */
  let d = null, texto = null; try { texto = localStorage.getItem("eyeswide.dados.v1"); d = JSON.parse(texto); } catch (e) {}
  if (!d || typeof d !== "object" || !Array.isArray(d.lancamentos)) {
    d = { meta: { novo: true }, config: {}, cartoes: [], fixos: [], lancamentos: [], conciliacoes: [] };
    /* havia dados, mas não dá para ler: guarda uma cópia e o app avisa, em vez de abrir como se fosse a primeira vez */
    if (texto) { d.meta.danificado = true; try { localStorage.setItem("eyeswide.dados.danificado", texto); } catch (e) {} }
  }
  d.meta = Object.assign({}, d.meta, { planilha: "EYES WIDE", origem: "app", dataReferencia: hj, geradoEm: hj });
  return d;
})();
"""
# Android: se o armazenamento do navegador interno foi perdido, devolve os dados da segunda cópia antes de qualquer outra coisa
# (no iPhone quem faz isso é o Tela.swift)
VOLTA = """</title>
<script>
try { if (window.EWAndroid && EWAndroid.lerEspelho) { const E = JSON.parse(EWAndroid.lerEspelho() || "{}");
  for (const k in E) if (localStorage.getItem(k) === null) localStorage.setItem(k, E[k]); } } catch (e) {}
</script>"""
t = t.replace('</title>', VOLTA, 1)
a, b = t.find(INI), t.find(FIM)
t = t[:a + len(INI)] + CARREGA + t[b:]
t = t.replace('/*EW-APP-CSS*/', (B / 'app/app.css').read_text(encoding='utf-8'), 1)
t = t.replace('<!--EW-APP-->', '<script>\n' + (B / 'app/app.js').read_text(encoding='utf-8') + '\n</script>', 1)
# UI v2 (D1): slogan em português direto no HTML do app (a versão da planilha continua com o dela)
assert '<p class="ew-tagline">SEE BEYOND THE NUMBERS.</p>' in t
t = t.replace('<p class="ew-tagline">SEE BEYOND THE NUMBERS.</p>', '<p class="ew-tagline">VEJA ALÉM DOS NÚMEROS.</p>', 1)
(B / 'app/eyes-wide-app.html').write_text(t, encoding='utf-8')
print('ok', len(t))
