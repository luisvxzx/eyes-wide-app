#!/usr/bin/env python3
"""Gera eyes-wide-teste.html na raiz: o app montado (build/app/eyes-wide-app.html) com dados de demonstração.

    python3 ferramentas/gerar_teste.py

Rode DEPOIS de ferramentas/gerar.py. O arquivo é só para abrir no navegador antes de instalar no celular:
o armazenamento fica em memória (ferramentas/teste_demo.js), então ele não lê nem grava os dados reais.
Não entra nas cascas nem no git.
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
APP = RAIZ / "build" / "app" / "eyes-wide-app.html"
DEMO = RAIZ / "ferramentas" / "teste_demo.js"
SAIDA = RAIZ / "eyes-wide-teste.html"

html = APP.read_text(encoding="utf-8")
i = html.find("</title>")
assert i > 0 and html.find("<script") > i, "o <title> precisa vir antes do primeiro <script> do app"
i += len("</title>")
# o aviso "Aberto como arquivo" fala de perder dados; aqui não há dados reais para perder
extra = "\n<style>#ew-arq{display:none!important}</style>\n<script>\n" + DEMO.read_text(encoding="utf-8") + "</script>"
SAIDA.write_text(html[:i] + extra + html[i:], encoding="utf-8")
print("ok", SAIDA.name, SAIDA.stat().st_size)
