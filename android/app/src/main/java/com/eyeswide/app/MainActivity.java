package com.eyeswide.app;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.KeyguardManager;
import android.app.NotificationManager;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.hardware.biometrics.BiometricManager;
import android.hardware.biometrics.BiometricPrompt;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.SystemClock;
import android.util.AtomicFile;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.JsResult;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.Toast;
import android.window.OnBackInvokedDispatcher;

import androidx.webkit.WebViewAssetLoader;

import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * EYES WIDE: o app é o mesmo HTML do painel, servido de dentro do APK.
 * O endereço é https://appassets.androidplatform.net (origem https de verdade),
 * para o armazenamento local (localStorage) ser confiável; em file:// ele não é.
 */
public class MainActivity extends Activity {
    private static final String INICIO = "https://appassets.androidplatform.net/assets/index.html";
    private static final int PEDE_ARQUIVO = 1, SALVA_BACKUP = 2, PEDE_AVISOS = 3, CONFERE_PESSOA = 4;
    private static final long FORA_SEM_TRANCAR = 60_000;   // sair rapidinho (copiar um valor, responder alguém) não pede de novo

    private WebView web;
    private FrameLayout moldura;   // a cor dela aparece atrás das barras do sistema
    private ValueCallback<Uri[]> escolhaPendente;
    private String backupPendente;
    private Button cadeado;        // tela por cima do app enquanto trancado; null = destrancado
    private Runnable aoConferir;   // o que fazer quando a digital, o rosto ou a senha conferir
    private long saiuEm;

    @Override
    protected void onCreate(Bundle salvo) {
        super.onCreate(salvo);
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0C0D10"));
        moldura = new FrameLayout(this);
        moldura.setBackgroundColor(Color.parseColor("#0C0D10"));
        moldura.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(moldura);
        respeitaBarras();

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setTextZoom(100);   // o tamanho de fonte do sistema não quebra o layout
        s.setMediaPlaybackRequiresUserGesture(true);

        final WebViewAssetLoader carregador = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                return carregador.shouldInterceptRequest(r.getUrl());
            }
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if ("appassets.androidplatform.net".equals(u.getHost())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception e) { }
                return true;   // nada de fora abre dentro do app
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (escolhaPendente != null) escolhaPendente.onReceiveValue(null);
                escolhaPendente = cb;
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");   // backup .json nem sempre vem marcado como JSON
                try { startActivityForResult(i, PEDE_ARQUIVO); }
                catch (Exception e) { escolhaPendente = null; cb.onReceiveValue(null); return false; }
                return true;
            }
            @Override
            public boolean onJsConfirm(WebView v, String url, String msg, final JsResult r) {
                new AlertDialog.Builder(MainActivity.this).setMessage(msg).setCancelable(true)
                        .setPositiveButton("OK", (d, w) -> r.confirm())
                        .setNegativeButton("Cancelar", (d, w) -> r.cancel())
                        .setOnCancelListener(d -> r.cancel()).show();
                return true;
            }
            @Override
            public boolean onJsAlert(WebView v, String url, String msg, final JsResult r) {
                new AlertDialog.Builder(MainActivity.this).setMessage(msg)
                        .setPositiveButton("OK", (d, w) -> r.confirm())
                        .setOnCancelListener(d -> r.confirm()).show();
                return true;
            }
        });

        web.addJavascriptInterface(new Ponte(), "EWAndroid");
        web.loadUrl(INICIO);
        protegePrevia();
        if (travaLigada()) tranca();

        // Android 13+: com a API 36 o sistema não chama mais onBackPressed; o voltar chega por aqui
        if (Build.VERSION.SDK_INT >= 33)
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::voltar);
    }

    /**
     * Do Android 15 em diante o app ocupa a tela inteira, inclusive atrás das barras e do teclado.
     * A moldura devolve esse espaço para a página não ficar coberta. Antes do Android 11 o sistema já faz isso.
     */
    private void respeitaBarras() {
        if (Build.VERSION.SDK_INT < 30) return;
        getWindow().setDecorFitsSystemWindows(false);
        moldura.setOnApplyWindowInsetsListener((v, i) -> {
            Insets b = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
            v.setPadding(b.left, b.top, b.right, b.bottom);
            return WindowInsets.CONSUMED;
        });
    }

    /**
     * Segunda cópia dos dados, em arquivos do próprio app (um por chave), como o iPhone já tem.
     * Se o armazenamento do navegador interno for perdido, o HTML lê daqui ao abrir. Sai junto se o app for desinstalado.
     */
    private File arquivoEspelho(String chave) {
        if (chave == null || !chave.matches("[A-Za-z0-9_-][A-Za-z0-9._-]{0,80}")) return null;
        File pasta = new File(getFilesDir(), "espelho");
        return pasta.isDirectory() || pasta.mkdirs() ? new File(pasta, chave) : null;
    }

    // ---------- abrir com digital, rosto ou a senha do celular ----------
    private SharedPreferences ajustes() { return getSharedPreferences("ajustes", MODE_PRIVATE); }
    private boolean travaLigada() { return ajustes().getBoolean("trava", false); }
    private boolean celularTemSenha() { return getSystemService(KeyguardManager.class).isDeviceSecure(); }

    /** Com a trava ligada, a miniatura da lista de apps recentes não mostra os números. */
    private void protegePrevia() {
        if (Build.VERSION.SDK_INT >= 33) setRecentsScreenshotEnabled(!travaLigada());
        else if (travaLigada()) getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
    }

    private void tranca() {
        if (cadeado != null || !celularTemSenha()) return;   // tirar a senha do celular já exige a senha: sem ela não há o que conferir
        web.setVisibility(View.INVISIBLE);
        cadeado = new Button(this);
        cadeado.setText("EYES WIDE trancado\n\nToque para desbloquear");
        cadeado.setAllCaps(false);
        cadeado.setTextSize(17);
        cadeado.setTextColor(Color.parseColor("#B8E62E"));
        cadeado.setGravity(Gravity.CENTER);
        cadeado.setBackgroundColor(Color.parseColor("#0C0D10"));
        cadeado.setOnClickListener(v -> confere(this::destranca));
        moldura.addView(cadeado, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        moldura.post(() -> confere(this::destranca));
    }
    private void destranca() {
        if (cadeado == null) return;
        moldura.removeView(cadeado);
        cadeado = null;
        web.setVisibility(View.VISIBLE);
    }

    @SuppressWarnings("deprecation")   // createConfirmDeviceCredentialIntent: só até o Android 10, onde o caminho novo não aceita a senha como alternativa
    private void confere(Runnable certo) {
        aoConferir = certo;
        if (Build.VERSION.SDK_INT >= 30) {
            new BiometricPrompt.Builder(this).setTitle("EYES WIDE").setSubtitle("Confirme que é você")
                    .setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_WEAK | BiometricManager.Authenticators.DEVICE_CREDENTIAL).build()
                    .authenticate(new CancellationSignal(), getMainExecutor(), new BiometricPrompt.AuthenticationCallback() {
                        @Override
                        public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult r) { conferiu(); }
                    });
            return;
        }
        Intent i = getSystemService(KeyguardManager.class).createConfirmDeviceCredentialIntent("EYES WIDE", "Confirme que é você");
        if (i != null) startActivityForResult(i, CONFERE_PESSOA);
    }
    private void conferiu() { Runnable r = aoConferir; aoConferir = null; if (r != null) r.run(); }

    @Override
    protected void onStop() { super.onStop(); saiuEm = SystemClock.elapsedRealtime(); }
    @Override
    protected void onStart() {
        super.onStart();
        if (saiuEm > 0 && SystemClock.elapsedRealtime() - saiuEm > FORA_SEM_TRANCAR && travaLigada()) tranca();
        saiuEm = 0;
    }

    // ---------- lembretes ----------
    @Override
    public void onRequestPermissionsResult(int pedido, String[] quais, int[] respostas) {
        super.onRequestPermissionsResult(pedido, quais, respostas);
        if (pedido == PEDE_AVISOS) respondeAvisos();
    }
    private void respondeAvisos() { avisaPagina("lembretesOk(" + getSystemService(NotificationManager.class).areNotificationsEnabled() + ")"); }
    private void avisaPagina(String chamada) { web.evaluateJavascript("window.EW_APP && EW_APP." + chamada, null); }

    /** O que o HTML pode pedir ao Android. */
    public class Ponte {
        /** Troca a lista de avisos: [{"quando": "2026-11-09T09:00", "titulo", "texto"}]. */
        @JavascriptInterface
        public void lembretes(String lista) { Lembretes.troca(getApplicationContext(), lista); }
        @JavascriptInterface
        public void pedeLembretes() {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                    requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS}, PEDE_AVISOS);
                else respondeAvisos();
            });
        }
        @JavascriptInterface
        public boolean travaLigada() { return MainActivity.this.travaLigada(); }
        /** Ligar e desligar também pedem a digital, o rosto ou a senha. */
        @JavascriptInterface
        public void trava(boolean ligar) {
            runOnUiThread(() -> {
                Runnable muda = () -> { ajustes().edit().putBoolean("trava", ligar).apply(); protegePrevia(); avisaPagina("travaMudou(" + ligar + ")"); };
                if (celularTemSenha()) confere(muda); else if (ligar) avisaPagina("travaMudou(false, true)"); else muda.run();
            });
        }
        @JavascriptInterface
        public void salvarBackup(String nome, String texto) {
            runOnUiThread(() -> {
                backupPendente = texto;
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("application/json");
                i.putExtra(Intent.EXTRA_TITLE, nome);
                try { startActivityForResult(i, SALVA_BACKUP); }
                catch (Exception e) { backupPendente = null; Toast.makeText(MainActivity.this, "Não foi possível abrir o seletor de arquivos.", Toast.LENGTH_LONG).show(); }
            });
        }
        @JavascriptInterface
        public synchronized void espelho(String chave, String valor) {
            File f = arquivoEspelho(chave);
            if (f == null) return;
            AtomicFile a = new AtomicFile(f);   // ou grava tudo, ou fica como estava
            if (valor == null) { a.delete(); return; }
            FileOutputStream o = null;
            try { o = a.startWrite(); o.write(valor.getBytes(StandardCharsets.UTF_8)); a.finishWrite(o); }
            catch (IOException e) { if (o != null) a.failWrite(o); }
        }
        /** Tudo o que está na segunda cópia, em JSON: {"chave": "texto"}. */
        @JavascriptInterface
        public synchronized String lerEspelho() {
            JSONObject tudo = new JSONObject();
            File[] fs = new File(getFilesDir(), "espelho").listFiles();
            if (fs != null) for (File f : fs) {
                if (f.getName().endsWith(".new") || f.getName().endsWith(".bak")) continue;   // sobra de gravação interrompida
                try { tudo.put(f.getName(), new String(new AtomicFile(f).readFully(), StandardCharsets.UTF_8)); } catch (Exception e) { }
            }
            return tudo.toString();
        }
        @JavascriptInterface
        public void tema(boolean escuro) {
            runOnUiThread(() -> {
                aplicaBarras(escuro);
                // Android 13+: a abertura do sistema das próximas vezes já sai no tema escolhido no app
                if (Build.VERSION.SDK_INT >= 33) {
                    try { getSplashScreen().setSplashScreenTheme(escuro ? R.style.TemaEscuro : R.style.TemaClaro); } catch (Exception e) { }
                }
            });
        }
    }

    private void aplicaBarras(boolean escuro) {
        Window w = getWindow();
        int cor = Color.parseColor(escuro ? "#0C0D10" : "#F5F6F8");
        w.setStatusBarColor(cor);
        w.setNavigationBarColor(cor);
        web.setBackgroundColor(cor);
        moldura.setBackgroundColor(cor);
        if (Build.VERSION.SDK_INT >= 30) {
            int claras = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            WindowInsetsController c = w.getInsetsController();
            if (c != null) c.setSystemBarsAppearance(escuro ? 0 : claras, claras);
            return;
        }
        View d = w.getDecorView();
        int f = d.getSystemUiVisibility();
        f = escuro ? (f & ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR) : (f | View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        f = escuro ? (f & ~View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR) : (f | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
        d.setSystemUiVisibility(f);
    }

    @Override
    protected void onActivityResult(int pedido, int resultado, Intent dados) {
        super.onActivityResult(pedido, resultado, dados);
        if (pedido == CONFERE_PESSOA) {
            if (resultado == RESULT_OK) conferiu();
        } else if (pedido == PEDE_ARQUIVO) {
            if (escolhaPendente == null) return;
            Uri u = (resultado == RESULT_OK && dados != null) ? dados.getData() : null;
            escolhaPendente.onReceiveValue(u != null ? new Uri[]{u} : null);
            escolhaPendente = null;
        } else if (pedido == SALVA_BACKUP) {
            String texto = backupPendente; backupPendente = null;
            if (resultado != RESULT_OK || dados == null || dados.getData() == null || texto == null) return;
            try (OutputStream o = getContentResolver().openOutputStream(dados.getData(), "wt")) {
                o.write(texto.getBytes(StandardCharsets.UTF_8));
                web.evaluateJavascript("window.EW_APP && EW_APP.backupFeito && EW_APP.backupFeito()", null);
            } catch (Exception e) {
                Toast.makeText(this, "Não foi possível salvar o backup.", Toast.LENGTH_LONG).show();
            }
        }
    }

    /** Botão voltar: o app fecha o que estiver aberto; só sai quando já está no Resumo. */
    private void voltar() {
        if (cadeado != null) { moveTaskToBack(true); return; }
        web.evaluateJavascript("(window.EW_APP && EW_APP.voltar) ? EW_APP.voltar() : false", v -> {
            if (!"true".equals(v)) moveTaskToBack(true);
        });
    }
    /** Só até o Android 12; do 13 em diante vale o registro feito no onCreate. */
    @SuppressLint("GestureBackNavigation")
    @Override
    public void onBackPressed() { voltar(); }

    @Override
    protected void onDestroy() { if (web != null) { web.destroy(); } super.onDestroy(); }
}
