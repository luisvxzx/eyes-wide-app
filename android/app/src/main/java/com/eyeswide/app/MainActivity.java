package com.eyeswide.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.Window;
import android.webkit.JavascriptInterface;
import android.webkit.JsResult;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import androidx.webkit.WebViewAssetLoader;

import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * EYES WIDE: o app é o mesmo HTML do painel, servido de dentro do APK.
 * O endereço é https://appassets.androidplatform.net (origem https de verdade),
 * para o armazenamento local (localStorage) ser confiável; em file:// ele não é.
 */
public class MainActivity extends Activity {
    private static final String INICIO = "https://appassets.androidplatform.net/assets/index.html";
    private static final int PEDE_ARQUIVO = 1, SALVA_BACKUP = 2;

    private WebView web;
    private ValueCallback<Uri[]> escolhaPendente;
    private String backupPendente;

    @Override
    protected void onCreate(Bundle salvo) {
        super.onCreate(salvo);
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0C0D10"));
        setContentView(web);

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
    }

    /** O que o HTML pode pedir ao Android. */
    public class Ponte {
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
        View d = w.getDecorView();
        int f = d.getSystemUiVisibility();
        f = escuro ? (f & ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR) : (f | View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        f = escuro ? (f & ~View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR) : (f | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
        d.setSystemUiVisibility(f);
    }

    @Override
    protected void onActivityResult(int pedido, int resultado, Intent dados) {
        super.onActivityResult(pedido, resultado, dados);
        if (pedido == PEDE_ARQUIVO) {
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
    @Override
    public void onBackPressed() {
        web.evaluateJavascript("(window.EW_APP && EW_APP.voltar) ? EW_APP.voltar() : false", v -> {
            if (!"true".equals(v)) MainActivity.super.onBackPressed();
        });
    }

    @Override
    protected void onDestroy() { if (web != null) { web.destroy(); } super.onDestroy(); }
}
