package fr.fanal.app;

import android.app.Notification;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.VibrationAttributes;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.util.Log;
import java.io.IOException;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import org.json.JSONException;
import org.json.JSONObject;

/** Fait sonner le téléphone comme un vrai appel, puis garde l'appel en vie pendant que vous parlez. */
public final class Sonnerie extends Service {
    private static final String SONNER = "sonner", DECROCHER = "decrocher";
    private static final int ATTENTE = 45_000, RAPPEL = 10;
    private static volatile Sonnerie actif;
    private static volatile String id;
    private static volatile boolean decroche;
    static volatile boolean vue; // l'écran de l'appel s'est affiché

    private final Handler h = new Handler(Looper.getMainLooper());
    private final Runnable manque = this::manquer;
    private final BroadcastReceiver ecranEteint = new BroadcastReceiver() { @Override public void onReceive(Context c, Intent i) { if (!decroche && (allume || vue)) taire(); } }; // bouton marche : la sonnerie se tait, comme pour un vrai appel
    private int essai;
    private boolean allume;
    private MediaPlayer musique;
    private Vibrator vibreur;
    private PowerManager.WakeLock eveil;

    // ---------- Ce que le reste de l'application demande ----------

    static boolean occupee() { return id != null; }
    static boolean sonne() { return id != null && !decroche; }

    /** L'appel du moment, pour les écrans. */
    static JSONObject appel() {
        String i = id;
        try { return i == null ? null : new JSONObject().put("id", i).put("decroche", decroche); } catch (JSONException e) { return null; }
    }

    /** Un vrai appel (téléphone, WhatsApp…) sonne ou est en cours. */
    static boolean autreAppel(Context c) { int m = c.getSystemService(AudioManager.class).getMode(); return m == AudioManager.MODE_IN_CALL || m == AudioManager.MODE_IN_COMMUNICATION || m == AudioManager.MODE_RINGTONE; }

    static void sonner(Context c, String i, int essai) {
        id = i; decroche = vue = false;
        if (!lancer(c, new Intent(c, Sonnerie.class).setAction(SONNER).putExtra("essai", essai))) Avis.manque(c, i, Planning.nom(c, i), ". Ton téléphone a bloqué la sonnerie.");
    }

    static void decrocher(Context c, String i) { if (id == null) id = i; decroche = true; lancer(c, new Intent(c, Sonnerie.class).setAction(DECROCHER)); }

    private static boolean lancer(Context c, Intent i) {
        try { c.startForegroundService(i); return true; } catch (RuntimeException e) { Log.e("Fanal", "Appel impossible : " + e); id = null; decroche = false; return false; }
    }

    /** Refusé, raccroché ou terminé. */
    static void finir(boolean prevenir) {
        Sonnerie s = actif;
        boolean parlait = decroche;
        id = null; decroche = false;
        if (s != null) s.arreter();
        if (prevenir) Ecran.dire(parlait ? "raccroche" : "fini", null);
    }

    static void plusTard(Context c) { String i = id; if (i == null || decroche) return; Planning.repousser(c, i, RAPPEL, 0); finir(true); }

    static void muette() { Sonnerie s = actif; if (s != null) s.taire(); }

    // ---------- Le service ----------

    @Override public void onCreate() {
        super.onCreate();
        eveil = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "fanal:appel"); eveil.setReferenceCounted(false);
        registerReceiver(ecranEteint, new IntentFilter(Intent.ACTION_SCREEN_OFF)); // message envoyé par le système seulement
        actif = this;
    }

    @Override public int onStartCommand(Intent i, int drapeaux, int numero) {
        String i0 = id;
        if (i == null || i0 == null) { devant(Avis.encours(this, System.currentTimeMillis())); arreter(); return START_NOT_STICKY; } // raccroché avant même d'avoir démarré
        h.removeCallbacks(manque);
        Avis.effacer(this, Avis.MANQUE);
        if (SONNER.equals(i.getAction()) && !decroche) {
            essai = i.getIntExtra("essai", 0); allume = getSystemService(PowerManager.class).isInteractive();
            boolean ici = Ecran.visible;
            devant(Avis.sonne(this, i0, Planning.nom(this, i0), ici));
            eveil.acquire(ATTENTE + 15_000);
            h.postDelayed(manque, ATTENTE);
            retentir();
            if (ici) Ecran.sonner();
        } else { taire(); devant(Avis.encours(this, System.currentTimeMillis())); eveil.acquire(2 * Calcul.HEURE); }
        return START_NOT_STICKY;
    }

    private void devant(Notification n) { if (Build.VERSION.SDK_INT >= 34) startForeground(Avis.APPEL, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE); else startForeground(Avis.APPEL, n); }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public void onDestroy() {
        actif = null;
        h.removeCallbacks(manque); taire(); unregisterReceiver(ecranEteint);
        if (eveil.isHeld()) eveil.release();
        super.onDestroy();
    }

    private void arreter() { h.removeCallbacks(manque); taire(); stopForeground(STOP_FOREGROUND_REMOVE); stopSelf(); }

    /** Personne n'a répondu : on le dit, et on rappelle si c'est réglé ainsi. */
    private void manquer() {
        String i = id;
        if (i == null || decroche) return;
        String suite = ".";
        if (essai < Planning.reglages(this).optInt("rappels", 1)) {
            Planning.repousser(this, i, RAPPEL, essai + 1);
            suite = ". Je te rappelle à " + LocalTime.now().plusMinutes(RAPPEL).format(DateTimeFormatter.ofPattern("H'\u00a0h\u00a0'mm")) + ".";
        }
        Avis.manque(this, i, Planning.nom(this, i), suite);
        finir(true);
    }

    // ---------- Le bruit ----------

    /** Sonne et vibre selon le mode du téléphone, sauf si tu as demandé qu'il sonne même en silencieux. */
    private void retentir() {
        JSONObject r = Planning.reglages(this);
        int mode = getSystemService(AudioManager.class).getRingerMode();
        boolean force = r.optBoolean("force", false);
        if (force || mode == AudioManager.RINGER_MODE_NORMAL) {
            Uri u = "telephone".equals(r.optString("sonnerie")) ? RingtoneManager.getActualDefaultRingtoneUri(this, RingtoneManager.TYPE_RINGTONE) : null;
            if (u == null || !jouer(u, force)) jouer(Uri.parse("android.resource://" + getPackageName() + "/" + R.raw.sonnerie), force);
        }
        if (r.optBoolean("vibrer", true) && (force || mode != AudioManager.RINGER_MODE_SILENT)) {
            vibreur = getSystemService(Vibrator.class);
            VibrationEffect e = VibrationEffect.createWaveform(new long[] {0, 500, 250, 500, 1600}, 0);
            if (Build.VERSION.SDK_INT >= 33) vibreur.vibrate(e, VibrationAttributes.createForUsage(force ? VibrationAttributes.USAGE_ALARM : VibrationAttributes.USAGE_RINGTONE)); else vibreur.vibrate(e, usage(force));
        }
    }

    private static AudioAttributes usage(boolean force) { return new AudioAttributes.Builder().setUsage(force ? AudioAttributes.USAGE_ALARM : AudioAttributes.USAGE_NOTIFICATION_RINGTONE).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build(); }

    private boolean jouer(Uri u, boolean force) {
        MediaPlayer m = new MediaPlayer();
        try { m.setAudioAttributes(usage(force)); m.setDataSource(this, u); m.setLooping(true); m.prepare(); m.start(); musique = m; return true; }
        catch (IOException | RuntimeException e) { Log.w("Fanal", "Sonnerie illisible : " + e); m.release(); return false; }
    }

    private void taire() {
        if (musique != null) { musique.release(); musique = null; }
        if (vibreur != null) { vibreur.cancel(); vibreur = null; }
    }
}
