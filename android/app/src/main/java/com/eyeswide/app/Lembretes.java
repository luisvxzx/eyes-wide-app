package com.eyeswide.app;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.time.LocalDateTime;
import java.time.ZoneId;

/**
 * Lembretes no celular. O HTML entrega a lista dos próximos avisos ({quando: "2026-11-09T09:00", titulo, texto}, na hora do aparelho);
 * aqui ela fica guardada e um alarme só, o do próximo aviso, acorda este receptor. Sem internet e sem alarme exato (pode atrasar alguns minutos).
 */
public class Lembretes extends BroadcastReceiver {
    private static final String CANAL = "lembretes", LISTA = "lista", ULTIMO = "ultimo";
    private static final long ATRASO_MAXIMO = 12 * 60 * 60 * 1000L;   // celular desligado por mais que isso: o aviso já não serve

    private static SharedPreferences guardado(Context c) { return c.getSharedPreferences("lembretes", Context.MODE_PRIVATE); }

    static synchronized void troca(Context c, String lista) {
        guardado(c).edit().putString(LISTA, lista).putLong(ULTIMO, System.currentTimeMillis()).apply();
        marcaProximo(c);
    }

    @Override
    public void onReceive(Context c, Intent i) { mostraVencidos(c); marcaProximo(c); }

    private static JSONArray lista(Context c) {
        try { return new JSONArray(guardado(c).getString(LISTA, "[]")); } catch (JSONException e) { return new JSONArray(); }
    }
    private static long hora(JSONObject o) {
        try { return LocalDateTime.parse(o.getString("quando")).atZone(ZoneId.systemDefault()).toInstant().toEpochMilli(); }
        catch (Exception e) { return 0; }
    }

    private static void marcaProximo(Context c) {
        long agora = System.currentTimeMillis(), proximo = Long.MAX_VALUE;
        JSONArray l = lista(c);
        for (int n = 0; n < l.length(); n++) { long h = hora(l.optJSONObject(n)); if (h > agora && h < proximo) proximo = h; }
        AlarmManager a = c.getSystemService(AlarmManager.class);
        PendingIntent p = PendingIntent.getBroadcast(c, 0, new Intent(c, Lembretes.class), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        if (proximo == Long.MAX_VALUE) a.cancel(p); else a.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, proximo, p);
    }

    private static synchronized void mostraVencidos(Context c) {
        long agora = System.currentTimeMillis(), ultimo = Math.max(guardado(c).getLong(ULTIMO, agora), agora - ATRASO_MAXIMO);
        NotificationManager m = c.getSystemService(NotificationManager.class);
        m.createNotificationChannel(new NotificationChannel(CANAL, "Lembretes", NotificationManager.IMPORTANCE_DEFAULT));
        Intent abre = c.getPackageManager().getLaunchIntentForPackage(c.getPackageName());
        PendingIntent toque = PendingIntent.getActivity(c, 1, abre, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        JSONArray l = lista(c);
        for (int n = 0; n < l.length(); n++) {
            JSONObject o = l.optJSONObject(n);
            long h = hora(o);
            if (h <= ultimo || h > agora) continue;
            String texto = o.optString("texto");
            // mesmo título = mesmo aviso: o de hoje entra no lugar do de ontem em vez de empilhar
            m.notify(o.optString("titulo").hashCode(), new Notification.Builder(c, CANAL).setSmallIcon(R.drawable.ic_aviso).setContentTitle(o.optString("titulo"))
                    .setContentText(texto).setStyle(new Notification.BigTextStyle().bigText(texto)).setContentIntent(toque).setAutoCancel(true).build());
        }
        guardado(c).edit().putLong(ULTIMO, agora).apply();
    }
}
