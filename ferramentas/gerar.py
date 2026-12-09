"""Gera tudo a partir do código-fonte e espalha o mesmo HTML para as cascas.

    python3 ferramentas/gerar.py

1. build/build_app.py    -> build/app/eyes-wide-app.html   (app sem planilha)
2. build/build_painel.py -> painel-termometro.html          (versão da planilha)
3. copia o HTML do app para android/app/src/main/assets/index.html e ios/EyesWide/index.html
4. confere que as três cópias têm o mesmo MD5 (fonte única da verdade)
"""
import hashlib, pathlib, shutil, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
APP = RAIZ / "build" / "app" / "eyes-wide-app.html"
DESTINOS = [
    RAIZ / "android" / "app" / "src" / "main" / "assets" / "index.html",
    RAIZ / "ios" / "EyesWide" / "index.html",
]

def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()

for script in ("build_app.py", "build_painel.py"):
    subprocess.run([sys.executable, str(RAIZ / "build" / script)], check=True)

for d in DESTINOS:
    d.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(APP, d)

hashes = {str(p.relative_to(RAIZ)): md5(p) for p in [APP, *DESTINOS]}
for k, v in hashes.items():
    print(f"{v}  {k}")
if len(set(hashes.values())) != 1:
    sys.exit("ERRO: as cópias do HTML não batem")
print("ok: app, Android e iOS com o mesmo HTML")
