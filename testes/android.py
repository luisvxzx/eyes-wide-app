#!/usr/bin/env python3
"""
Confere a casca do Android num emulador ou aparelho ligado (adb), com o APK de teste:

    python3 testes/android.py android/app/build/outputs/apk/debug/app-debug.apk

Instala, abre e verifica: a página não fica atrás das barras do sistema; o voltar navega e só depois sai; os dados voltam da
segunda cópia quando o armazenamento do navegador interno se perde. APAGA os dados do EYES WIDE do aparelho em que rodar.
Requer: pip install websocket-client
"""
import json, re, subprocess, sys, time, urllib.request
from pathlib import Path
import websocket

PACOTE, SAIDA = "com.eyeswide.app", Path(__file__).resolve().parent / "saida"
SAIDA.mkdir(exist_ok=True)
def adb(*a): return subprocess.run(["adb", *a], check=True, capture_output=True, text=True).stdout.strip()
def tela(nome): (SAIDA / f"android_{nome}.png").write_bytes(subprocess.run(["adb", "exec-out", "screencap", "-p"], check=True, capture_output=True).stdout)
def espera(f, msg, limite=60):
    fim = time.time() + limite; erro = None
    while time.time() < fim:
        try:
            v = f()
            if v: return v
        except Exception as e: erro = e
        time.sleep(1)
    tela("falha"); sys.exit(f"FALHOU: {msg} ({erro})")
def js(expr):
    """Avalia no WebView do app pela porta de depuração (só existe no APK de teste)."""
    adb("forward", "tcp:9333", "localabstract:webview_devtools_remote_" + adb("shell", "pidof", PACOTE))
    pag = next(p for p in json.load(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5)) if p["type"] == "page")
    ws = websocket.create_connection(pag["webSocketDebuggerUrl"], timeout=10, suppress_origin=True)
    try:
        ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
        while True:
            m = json.loads(ws.recv())
            if m.get("id") == 1: break
    finally: ws.close()
    if "exceptionDetails" in m["result"]: raise RuntimeError(m["result"]["exceptionDetails"])
    return m["result"]["result"].get("value")
def abre():
    adb("shell", "am", "start", "-W", "-n", PACOTE + "/.MainActivity"); espera(lambda: js("!!(window.EW_APP && EW.R)"), "o app não abriu")
ABERTO = "['ew-ob','ew-entenda','ew-cd','ew-imp','ew-dan'].filter(i => document.getElementById(i)).join()"
na_frente = lambda: PACOTE in adb("shell", "dumpsys activity activities | grep -E 'ResumedActivity' || true")
def ok(cond, msg):
    if not cond: tela("falha"); sys.exit("FALHOU: " + msg)
    print("  ✓", msg)

adb("install", "-r", sys.argv[1]); adb("shell", "pm", "clear", PACOTE); abre()
ok(js("!!document.getElementById('ew-ob')"), "aparelho novo abre na configuração inicial")
time.sleep(3); tela("inicio")

larg, alt = map(int, adb("shell", "wm", "size").split()[-1].split("x")); dentro = js("Math.round(innerHeight * devicePixelRatio)")
ok(alt * 0.8 < dentro < alt - 20, f"a página fica fora das barras do sistema ({dentro} de {alt} px)")

DADOS = {"meta": {}, "config": {"inicioApp": "01/10/2026", "semMeta": True}, "cartoes": [], "fixos": [], "conciliacoes": [{"data": "01/10/2026", "tipo": "Saldo inicial", "valorReal": 5000, "ateId": 0}],
  "lancamentos": [{"id": 1, "data": "02/10/2026", "descricao": "Padaria", "valor": 25, "valorAssinado": 25, "sinal": "+", "categoria": "Diário", "origem": "App"}]}
PREFS = {"entendaVisto": True}   # sem isso, a explicação do primeiro número abre por cima e o voltar fecha ela antes
js("localStorage.setItem('eyeswide.prefs.v1', %s); localStorage.setItem('eyeswide.dados.v1', %s); location.reload()" % tuple(json.dumps(json.dumps(x)) for x in (PREFS, DADOS))); time.sleep(4)
espera(lambda: "Padaria" in js("EWAndroid.lerEspelho()"), "a segunda cópia não nasceu na abertura")
js("localStorage.clear()"); time.sleep(6)   # o WebView grava no disco com atraso
adb("shell", "am", "force-stop", PACOTE); abre()
ok(js("JSON.parse(localStorage.getItem('eyeswide.dados.v1')).lancamentos[0].descricao") == "Padaria", "os dados voltam da segunda cópia")
time.sleep(3); tela("resumo")

js("EW.mostra('saldos')"); time.sleep(1); adb("shell", "input", "keyevent", "BACK"); time.sleep(1)
estado = f"{js('EW.UI.tab')}, app na frente: {na_frente()}, aberto por cima: {js(ABERTO)}"
ok(js("EW.UI.tab") == "resumo" and na_frente(), f"voltar navega dentro do app ({estado})"); adb("shell", "input", "keyevent", "BACK"); time.sleep(2)
ok(not na_frente(), "no Resumo, voltar sai do app"); abre(); ok(na_frente(), "e ele reabre")

adb("shell", "pm", "grant", PACOTE, "android.permission.POST_NOTIFICATIONS")
js("""EWAndroid.lembretes(JSON.stringify([{ titulo: 'Vence amanhã', texto: 'Aluguel de teste', quando: (d => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 19))(new Date(Date.now() + 5000)) }]))""")
espera(lambda: "Aluguel de teste" in adb("shell", "dumpsys", "notification", "--noredact"), "o lembrete não apareceu", 150); ok(True, "lembrete aparece na hora marcada")

# apaga antes: quando a leitura da tela falha, o uiautomator não avisa e o arquivo antigo pareceria a tela de agora
textos = lambda: (adb("shell", "rm", "-f", "/sdcard/t.xml"), adb("shell", "uiautomator", "dump", "/sdcard/t.xml"), adb("shell", "cat", "/sdcard/t.xml"))[2]
def visivel(): return " | ".join(t for t in re.findall(r' text="([^"]+)"', textos()))
def espera_tela(f, msg):
    """Como espera(), mas diz no registro o que estava na tela: as imagens nem sempre estão à mão."""
    visto = []
    for _ in range(15):
        try:
            visto.append(visivel())
            if f(visto[-1]): return
        except Exception as e: visto.append(repr(e))
        time.sleep(1)
    tela("falha"); sys.exit(f"FALHOU: {msg}\n  app na frente: {na_frente()}\n  na tela: " + "\n  depois: ".join(dict.fromkeys(visto)))
def senha():
    espera_tela(lambda t: "Confirme que é você" in t, "o pedido de senha não apareceu")
    adb("shell", "input", "text", "1234"); adb("shell", "input", "keyevent", "ENTER")
ok(js("EWAndroid.travaLigada()") is False, "a trava nasce desligada"); adb("shell", "locksettings", "set-pin", "1234")
try:
    js("EWAndroid.trava(true)"); senha(); espera(lambda: js("EWAndroid.travaLigada()"), "a senha do celular não ligou a trava", 20); ok(True, "ligar a trava pede a senha do celular")
    adb("shell", "am", "force-stop", PACOTE); abre(); espera_tela(lambda t: "Confirme que é você" in t, "abrir trancado não pediu a senha"); tela("trancado"); adb("shell", "input", "keyevent", "BACK")
    espera_tela(lambda t: "Toque para desbloquear" in t, "cancelar a senha não deixou o app trancado")
    ok("Toque para desbloquear" in textos() and "Padaria" not in textos(), "reaberto, o app fica trancado e a página não aparece")
    adb("shell", "input", "tap", str(larg // 2), str(alt // 2)); senha()
    espera_tela(lambda t: "Toque para desbloquear" not in t and "Confirme que é você" not in t and na_frente(), "a senha não destrancou"); tela("destrancado"); ok(js("document.visibilityState") == "visible", "a senha destranca")
finally: adb("shell", "locksettings", "clear", "--old", "1234")
print("Android conferido.")
