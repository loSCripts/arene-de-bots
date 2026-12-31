package fr.arene.bots;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;
import android.os.PowerManager;
import android.os.SystemClock;
import android.util.Log;
import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.json.JSONException;

/**
 * Le suivi en direct. Bourse ouverte et écran allumé : les prix sont relus toutes les 5 secondes en Wi-Fi, 20 secondes sur le forfait mobile.
 * Écran éteint : le téléphone se réveille un instant toutes les 2 minutes (10 si Android économise la batterie) pour ne pas rater une alerte.
 * Bourse fermée : rien ne bouge, l'application se repose jusqu'à l'ouverture.
 */
public final class Suivi extends Service {
    private static final String T = "Arene";
    private static final long MINUTE = 60_000;
    private static volatile Suivi actif;

    private HandlerThread fil;
    private Handler h;
    private PowerManager energie;
    private PowerManager.WakeLock eveil;
    private Reglages r;
    private Calcul.Partie partie;
    private Map<String, double[]> cours = new HashMap<>();
    private long lu = -1, dernierPrix, derniereAlerte = -MINUTE; // dernierPrix : 0 tant qu'aucun prix n'est arrivé
    private int echecs;
    private volatile Notification montree;
    private final Runnable tour = this::tour;

    private final BroadcastReceiver ecran = new BroadcastReceiver() {
        @Override public void onReceive(Context c, Intent i) { bientot(); }
    };

    /** Démarre, met à jour ou arrête le suivi selon tes réglages. */
    static void lancer(Context c) {
        Reglages r = new Reglages(c);
        if (!r.direct() && !r.alertes()) { c.stopService(new Intent(c, Suivi.class)); return; }
        try { c.startForegroundService(new Intent(c, Suivi.class)); }
        catch (IllegalStateException e) { Log.w(T, "Android refuse de relancer le suivi pour l'instant : " + e); } // il repartira à l'ouverture de l'application
    }

    /** Appelé par le réveil, écran éteint : garde le téléphone éveillé le temps d'un tour. */
    static void reveiller(Context c) {
        Suivi s = actif;
        if (s == null) { lancer(c); return; }
        s.eveil.acquire(40_000);
        s.bientot();
    }

    static void presser() { Suivi s = actif; if (s != null) s.bientot(); }

    /** Le montant par bot a changé : tout est relu et recalculé. */
    static void oublier() { Suivi s = actif; if (s != null) s.h.post(() -> { s.partie = null; s.tour(); }); }

    @Override public void onCreate() {
        super.onCreate();
        r = new Reglages(this);
        energie = getSystemService(PowerManager.class);
        eveil = energie.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "arene:suivi"); eveil.setReferenceCounted(false);
        fil = new HandlerThread("suivi"); fil.start(); h = new Handler(fil.getLooper());
        IntentFilter f = new IntentFilter(Intent.ACTION_SCREEN_ON); f.addAction(Intent.ACTION_USER_PRESENT);
        registerReceiver(ecran, f); // messages envoyés par le système seulement
        actif = this;
    }

    @Override public int onStartCommand(Intent i, int drapeaux, int id) {
        Notification n = r.direct() && montree != null ? montree : Avis.veille(this, r.direct() ? "Lecture de tes gains…" : "Je te préviens dès que ça bouge.");
        if (Build.VERSION.SDK_INT >= 34) startForeground(Avis.DIRECT, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE); else startForeground(Avis.DIRECT, n);
        bientot();
        return START_STICKY;
    }

    @Override public void onDestroy() {
        actif = null;
        unregisterReceiver(ecran);
        getSystemService(AlarmManager.class).cancel(reveil());
        h.removeCallbacksAndMessages(null); fil.quitSafely();
        if (eveil.isHeld()) eveil.release();
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent i) { return null; }

    private void bientot() { h.removeCallbacks(tour); h.post(tour); }

    private void tour() {
        h.removeCallbacks(tour);
        boolean allume = energie.isInteractive(), enLigne = true;
        try {
            long t = SystemClock.elapsedRealtime();
            if (partie == null || t - lu > (allume ? 2 : 5) * MINUTE) {
                Reseau.Donnees d = Reseau.donnees(this);
                Calcul.Partie p = Reseau.partie(d.octets, r.montant());
                if (p != null) partie = p;
                if (!d.horsLigne) lu = t;
            }
            if (partie != null && Calcul.seance(partie, System.currentTimeMillis()) != null) {
                cours = Reseau.prix(partie.prix.keySet());
                dernierPrix = System.currentTimeMillis();
            }
            echecs = 0;
        } catch (IOException | JSONException | RuntimeException e) { // une réponse inattendue ne doit jamais arrêter le suivi
            enLigne = false; echecs++;
            Log.w(T, "Tour raté : " + e);
        }
        try { if (partie != null) montrer(enLigne); } catch (RuntimeException e) { Log.e(T, "Affichage impossible", e); }
        if (!allume) Log.i(T, "Tour écran éteint, " + (enLigne ? "à jour" : "sans réseau"));
        prevoir(allume);
        if (eveil.isHeld()) eveil.release();
    }

    private void montrer(boolean enLigne) {
        long ici = System.currentTimeMillis();
        List<Calcul.Vue> v = Calcul.vues(partie, cours, ici);
        if (v.isEmpty()) return;
        if (r.alertes() && enLigne && SystemClock.elapsedRealtime() - derniereAlerte >= MINUTE) {
            Map<String, String> m = Calcul.relire(r.p.getString("memoire", ""));
            List<Calcul.Evenement> l = Calcul.evenements(partie, v, m, r.sensibilite());
            r.p.edit().putString("memoire", Calcul.ecrire(m)).apply();
            if (!l.isEmpty()) { derniereAlerte = SystemClock.elapsedRealtime(); Avis.alerter(this, l); }
        }
        if (!r.direct()) { montree = null; return; }
        montree = Avis.direct(this, partie, v, ici, dernierPrix, enLigne);
        if (!r.masquee()) getSystemService(NotificationManager.class).notify(Avis.DIRECT, montree);
    }

    private PendingIntent reveil() { return PendingIntent.getBroadcast(this, 0, new Intent(this, Reveil.class).setAction(Reveil.TOUR), PendingIntent.FLAG_IMMUTABLE); }

    private void prevoir(boolean allume) {
        long ici = System.currentTimeMillis();
        if (allume) h.postDelayed(tour, Math.min(5 * MINUTE, (partie == null ? 15_000 : Calcul.attente(partie, ici, Reseau.limite(this) || Ecran.visible)) << Math.min(echecs, 5)));
        AlarmManager a = getSystemService(AlarmManager.class);
        boolean libre = energie.isIgnoringBatteryOptimizations(getPackageName());
        long quand = SystemClock.elapsedRealtime() + (allume || partie == null ? 15 * MINUTE : Calcul.sommeil(partie, ici, libre));
        if (libre && (Build.VERSION.SDK_INT < 31 || a.canScheduleExactAlarms())) a.setExactAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, quand, reveil());
        else a.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, quand, reveil());
    }
}
