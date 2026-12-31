package fr.fanal.app;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.NotificationManager;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.graphics.Insets;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.provider.Settings;
import android.util.Log;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.window.OnBackInvokedDispatcher;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import org.json.JSONException;
import org.json.JSONObject;

/** L'écran de Fanal : les pages rangées dans le téléphone, et tout ce qu'elles ont le droit de lui demander. */
public final class Ecran extends Activity {
    /** Adresse réservée par Google aux pages contenues dans une application : elle n'existe pas sur Internet. */
    private static final String HOTE = "appassets.androidplatform.net", ETRAVE = "fr.arene.bots";
    private static final int EXPORTER = 1, IMPORTER = 2, DEMARRAGE = 15_000;
    private static volatile Ecran actif;
    static volatile boolean visible;

    private final Handler h = new Handler(Looper.getMainLooper());
    private final Runnable releve = this::relever, garde = this::surveiller, muette = this::pageMuette;
    private WebView page;
    private Voix voix;
    private int version, volumeAvant = -1;
    private File ecrans;
    private volatile String marges = "0,0";
    private boolean enLigne, venuSonner;
    private AudioFocusRequest silence;

    /** Prévient la page, si elle est là : recevoir("dit", …). */
    static void dire(String type, Object d) {
        Ecran e = actif;
        if (e != null) e.h.post(() -> { if (e.page != null) e.page.evaluateJavascript("window.recevoir&&recevoir(" + JSONObject.quote(type) + "," + (d == null ? "null" : d instanceof String ? JSONObject.quote((String) d) : d.toString()) + ")", null); });
    }

    /** Un appel sonne alors que l'application est déjà à l'écran. */
    static void sonner() { Ecran e = actif; if (e != null) e.h.post(() -> { e.parDessus(true); dire("appel", Sonnerie.appel()); }); }

    @Override protected void onCreate(Bundle etat) {
        super.onCreate(etat);
        actif = this;
        Avis.canaux(this);
        try { version = getPackageManager().getPackageInfo(getPackageName(), 0).versionCode; } catch (PackageManager.NameNotFoundException e) { throw new IllegalStateException(e); }
        ecrans = Reseau.ecrans(this, version);
        voix = new Voix(this);
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        else getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::retour);
        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true); // version d'essai seulement
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        appel(getIntent());
        ouvrirPage(Sonnerie.occupee() ? "accueil" : route(getIntent()));
        Planning.prevoir(this); Planning.rappeler(this); Releve.planifier(this);
        new Thread(() -> { Reseau.rafraichir(getApplicationContext(), installee()); dire("etat", null); }).start();
    }

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    private void ouvrirPage(String route) {
        page = new WebView(this);
        page.setBackgroundColor(getColor(R.color.nuit));
        page.setOverScrollMode(View.OVER_SCROLL_NEVER);
        page.setVerticalScrollBarEnabled(false);
        WebSettings s = page.getSettings();
        s.setJavaScriptEnabled(true); s.setAllowFileAccess(false); s.setAllowContentAccess(false); s.setGeolocationEnabled(false);
        s.setTextZoom(Math.min(s.getTextZoom(), 130)); // au-delà, les gros montants sortiraient de l'écran
        page.addJavascriptInterface(new Pont(), "Telephone");
        page.setWebViewClient(new Pages());
        page.setOnApplyWindowInsetsListener((v, i) -> { poserMarges(i); return i; });
        setContentView(page);
        page.loadUrl("https://" + HOTE + "/#/" + route);
        h.removeCallbacks(muette); h.postDelayed(muette, DEMARRAGE);
    }

    /** La page n'a pas dit qu'elle marche : si ce sont de nouveaux écrans, on revient tout de suite à ceux d'avant. */
    private void pageMuette() {
        if (ecrans == null || isFinishing()) return;
        Log.w("Fanal", "Les écrans ne répondent pas");
        Reseau.revenir(this); recharger();
    }

    private void recharger() { ecrans = Reseau.ecrans(this, version); if (page != null) { WebView p = page; page = null; p.destroy(); } ouvrirPage("accueil"); }

    /** La version des écrans livrés avec l'application. */
    private String installee() {
        try (InputStream e = getAssets().open("interface.json")) { return new JSONObject(new String(Reseau.tout(e, 1 << 20), StandardCharsets.UTF_8)).getString("version"); }
        catch (IOException | JSONException x) { return ""; }
    }

    private void poserMarges(WindowInsets i) {
        int haut, bas;
        if (Build.VERSION.SDK_INT >= 30) {
            Insets x = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()), clavier = i.getInsets(WindowInsets.Type.ime());
            haut = x.top; bas = clavier.bottom > 0 ? 0 : x.bottom;
            page.setPadding(0, 0, 0, 0); ((View) page.getParent()).setPadding(0, 0, 0, clavier.bottom); // la page remonte au-dessus du clavier
        } else { haut = i.getSystemWindowInsetTop(); bas = i.getSystemWindowInsetBottom(); }
        float d = getResources().getDisplayMetrics().density;
        String m = String.format(Locale.US, "%.1f,%.1f", haut / d, bas / d);
        if (!m.equals(marges)) { marges = m; page.evaluateJavascript("window.poserMarges&&poserMarges()", null); }
    }

    // ---------- La vie de l'écran ----------

    private static String route(Intent i) { String x = i == null ? null : i.getStringExtra("route"); return x != null && x.matches("[a-z]{1,20}(/[A-Za-z0-9_-]{1,40})?") ? x : "accueil"; }

    /** Un appel sonne, ou tu viens de répondre depuis la notification. Rend vrai s'il y a un appel à montrer. */
    private boolean appel(Intent i) {
        String r = route(i);
        if (r.startsWith("decroche/")) { Avis.effacer(this, Avis.MANQUE); Sonnerie.decrocher(this, r.substring(9)); }
        if (!Sonnerie.occupee()) return false;
        if (!visible && Sonnerie.sonne()) venuSonner = true;
        parDessus(true);
        return true;
    }

    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i); setIntent(i);
        if (appel(i)) dire("appel", Sonnerie.appel());
        else if (i.hasExtra("route")) page.evaluateJavascript("window.ouvrir&&ouvrir(" + JSONObject.quote(route(i).startsWith("appel/") ? "accueil" : route(i)) + ")", null);
    }

    /** Pendant un appel, l'écran s'allume et passe par-dessus le verrouillage. Ensuite, plus rien ne se voit sans déverrouiller. */
    private void parDessus(boolean oui) {
        if (Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(oui); setTurnScreenOn(oui); }
        int f = WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | (Build.VERSION.SDK_INT >= 27 ? 0 : WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
        if (oui) getWindow().addFlags(f); else getWindow().clearFlags(f);
    }

    @Override protected void onStart() { super.onStart(); actif = this; visible = true; if (Sonnerie.sonne()) Sonnerie.vue = true; h.removeCallbacks(releve); h.post(releve); }

    @Override protected void onResume() { super.onResume(); page.onResume(); dire("etat", null); }

    @Override protected void onPause() { page.onPause(); super.onPause(); }

    @Override protected void onStop() { visible = false; h.removeCallbacks(releve); if (enLigne) dire("pause", null); super.onStop(); }

    @Override protected void onDestroy() {
        h.removeCallbacksAndMessages(null);
        if (enLigne) { ligne(false); Sonnerie.finir(false); }
        voix.fermer();
        if (actif == this) actif = null;
        if (page != null) { page.destroy(); page = null; }
        super.onDestroy();
    }

    /** Toutes les trente secondes tant que l'application est ouverte : les paiements arrivent presque en direct. */
    private void relever() {
        new Thread(() -> { Comptes.relever(getApplicationContext()); dire("releves", null); }).start();
        h.removeCallbacks(releve); h.postDelayed(releve, 30_000);
    }

    private void retour() { page.evaluateJavascript("!!(window.retour&&retour())", x -> { if (!"true".equals(x)) moveTaskToBack(true); }); }

    @Override public void onBackPressed() { retour(); }

    /** Les boutons du volume font taire la sonnerie, comme pour un vrai appel. */
    @Override public boolean onKeyDown(int k, KeyEvent e) {
        if (Sonnerie.sonne() && (k == KeyEvent.KEYCODE_VOLUME_DOWN || k == KeyEvent.KEYCODE_VOLUME_UP)) { Sonnerie.muette(); return true; }
        return super.onKeyDown(k, e);
    }

    // ---------- Pendant l'appel ----------

    /** Prépare le son au début de l'appel, et remet tout comme avant à la fin. */
    private void ligne(boolean oui) {
        if (enLigne == oui) return;
        enLigne = oui;
        AudioManager a = getSystemService(AudioManager.class);
        int max = a.getStreamMaxVolume(AudioManager.STREAM_MUSIC), mini = Math.round(max * 0.4f);
        try {
            if (oui) {
                silence = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT).setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()).build();
                a.requestAudioFocus(silence); // la musique se met en pause
                int v = a.getStreamVolume(AudioManager.STREAM_MUSIC);
                if (v < mini) { volumeAvant = v; a.setStreamVolume(AudioManager.STREAM_MUSIC, mini, 0); } // son coupé : on n'entendrait rien
                h.postDelayed(garde, 1000);
            } else {
                h.removeCallbacks(garde);
                if (silence != null) a.abandonAudioFocusRequest(silence);
                if (volumeAvant >= 0 && a.getStreamVolume(AudioManager.STREAM_MUSIC) == mini) a.setStreamVolume(AudioManager.STREAM_MUSIC, volumeAvant, 0);
                volumeAvant = -1;
            }
        } catch (SecurityException e) { Log.w("Fanal", "Volume : " + e); }
        if (oui) parDessus(true);
    }

    /** Un vrai appel téléphonique arrive pendant qu'on parle : Fanal se met en pause. */
    private void surveiller() {
        if (!enLigne) return;
        if (Sonnerie.autreAppel(this) && !(voix.ecoute() && getSystemService(AudioManager.class).getMode() == AudioManager.MODE_IN_COMMUNICATION)) dire("pause", null);
        h.postDelayed(garde, 1000);
    }

    // ---------- Les autorisations ----------

    private void aller(Intent i) { try { startActivity(i); } catch (ActivityNotFoundException | SecurityException e) { try { startActivity(new Intent(Settings.ACTION_SETTINGS)); } catch (ActivityNotFoundException x) { Log.w("Fanal", "Aucun réglage : " + x); } } }

    private Uri moi() { return Uri.parse("package:" + getPackageName()); }

    /** Demande l'autorisation ; si Android ne la propose plus, ouvre les réglages du téléphone. */
    private void permission(String nom, Intent reglages) {
        String cle = "demande_" + nom;
        boolean deja = Memoire.p(this).getBoolean(cle, false);
        if (deja && !shouldShowRequestPermissionRationale(nom)) { aller(reglages); return; }
        Memoire.p(this).edit().putBoolean(cle, true).apply();
        requestPermissions(new String[] {nom}, 1);
    }

    @SuppressLint("BatteryLife")
    private void demander(String quoi) {
        Intent notifs = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()), fiche = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, moi());
        switch (quoi) {
            case "notifications": if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) permission(Manifest.permission.POST_NOTIFICATIONS, notifs); else aller(notifs); break;
            case "micro": permission(Manifest.permission.RECORD_AUDIO, fiche); break;
            case "ecran": if (Build.VERSION.SDK_INT >= 34) aller(new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, moi())); break;
            case "alarme": if (Build.VERSION.SDK_INT >= 31) aller(new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, moi())); break;
            case "batterie": aller(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, moi())); break;
            default:
        }
    }

    @Override public void onRequestPermissionsResult(int code, String[] noms, int[] reponses) { dire("etat", null); }

    // ---------- Sauvegarder et restaurer ----------

    @Override protected void onActivityResult(int code, int resultat, Intent d) {
        if (resultat != RESULT_OK || d == null || d.getData() == null) return;
        Uri u = d.getData();
        new Thread(() -> {
            try {
                if (code == EXPORTER) {
                    try (OutputStream s = getContentResolver().openOutputStream(u, "wt")) { s.write(Memoire.lire(this).getBytes(StandardCharsets.UTF_8)); }
                    Memoire.p(this).edit().putLong("sauve", System.currentTimeMillis()).apply();
                    dire("sauve", true); dire("etat", null);
                } else if (code == IMPORTER) try (InputStream e = getContentResolver().openInputStream(u)) { dire("importe", new String(Reseau.tout(e, 64 << 20), StandardCharsets.UTF_8)); }
            } catch (IOException | RuntimeException e) { Log.w("Fanal", "Fichier : " + e); if (code == EXPORTER) dire("sauve", false); else dire("importe", ""); }
        }).start();
    }

    private void fichier(Intent i, int code) { try { startActivityForResult(i, code); } catch (ActivityNotFoundException e) { dire(code == EXPORTER ? "sauve" : "importe", code == EXPORTER ? (Object) false : ""); } }

    // ---------- Ce que les pages peuvent demander. Rien d'autre n'est accessible. ----------

    private final class Pont {
        private final Context c = getApplicationContext();

        @JavascriptInterface public String marges() { return marges; }
        @JavascriptInterface public String lire() { return Memoire.lire(c); }
        @JavascriptInterface public void ecrire(String x) { Memoire.ecrire(c, x); }
        @JavascriptInterface public String releves() { return Memoire.releves(c).toString(); }
        @JavascriptInterface public void relever() { h.post(Ecran.this::relever); }
        @JavascriptInterface public String voix() { return voix.liste(); }

        @JavascriptInterface public String etat() {
            NotificationManager n = getSystemService(NotificationManager.class);
            JSONObject a = Sonnerie.appel();
            try {
                return new JSONObject().put("version", version).put("apk", Memoire.p(c).getInt("apk", 0)).put("notifications", Avis.permises(c)).put("micro", checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED)
                    .put("ecran", Build.VERSION.SDK_INT < 34 || n.canUseFullScreenIntent()).put("alarme", Planning.exact(c)).put("batterie", getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(getPackageName()))
                    .put("ecoute", voix.entend()).put("parole", voix.parle()).put("ia", Boite.reliee(c) ? "prete" : "absente").put("boite", Memoire.p(c).getString("boite", "")).put("appel", a == null ? JSONObject.NULL : a)
                    .put("ecransAvant", Memoire.p(c).contains("ecrans_avant")).put("ecrans", Memoire.p(c).getBoolean("ecrans_perso", false) ? Memoire.p(c).getString("ecrans", "") : "").put("sauve", Memoire.p(c).getLong("sauve", 0)).toString();
            } catch (JSONException e) { throw new IllegalStateException(e); }
        }

        /** Enregistre une clé, chiffrée. Les pages peuvent la poser ou l'effacer, jamais la relire. */
        @JavascriptInterface public void cle(String nom, String valeur) {
            if (!Arrays.asList("faucetpay", "adsterra", "github").contains(nom) || valeur.length() > 400) return;
            Memoire.cle(c, nom, valeur.trim());
            if (!"github".equals(nom)) Comptes.changer(c, nom);
            Releve.planifier(c);
            new Thread(() -> { if ("github".equals(nom)) Ecran.dire("boite-reliee", Boite.relier(c)); Ecran.dire("etat", null); h.post(Ecran.this::relever); }).start();
        }

        @JavascriptInterface public void planning(String x) { Planning.recevoir(c, x); }
        @JavascriptInterface public void demander(String quoi) { h.post(() -> Ecran.this.demander(quoi)); }
        @JavascriptInterface public void dire(String id, String texte) { h.post(() -> voix.dire(id, texte)); }
        @JavascriptInterface public void taire() { h.post(voix::taire); }
        @JavascriptInterface public void ecouter(String genre) { h.post(voix::ecouter); }
        @JavascriptInterface public void silence() { h.post(voix::silence); }

        /** « decroche », « refuse », « essai », « fin », puis « range » quand l'écran d'appel se ferme. */
        @JavascriptInterface public void appel(String quoi) {
            h.post(() -> {
                switch (quoi) {
                    case "decroche": venuSonner = false; ligne(true); Sonnerie.decrocher(Ecran.this, "main"); break;
                    case "essai": ligne(true); break;
                    case "refuse": Sonnerie.finir(false); break;
                    case "fin": ligne(false); Sonnerie.finir(false); break;
                    case "range": if (Sonnerie.occupee()) break; parDessus(false); if (venuSonner) { venuSonner = false; moveTaskToBack(true); } break;
                    default:
                }
            });
        }

        @JavascriptInterface public void rappeler(String id, int minutes) { Planning.repousser(c, id, minutes, 0); }
        @JavascriptInterface public void prevenir(String texte, int minutes) { Planning.prevenir(c, texte, minutes); }
        @JavascriptInterface public void vibrer() { getSystemService(Vibrator.class).vibrate(VibrationEffect.createWaveform(new long[] {0, 220, 120, 220}, -1)); }

        @JavascriptInterface public void son(String nom) {
            int r = "gong".equals(nom) ? R.raw.gong : "bravo".equals(nom) ? R.raw.bravo : R.raw.signal;
            h.post(() -> { MediaPlayer m = MediaPlayer.create(Ecran.this, r); if (m != null) { m.setOnCompletionListener(MediaPlayer::release); m.start(); } });
        }

        @JavascriptInterface public void partager(String texte) { h.post(() -> aller(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, texte), null))); }
        @JavascriptInterface public void exporter() { h.post(() -> fichier(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/json").putExtra(Intent.EXTRA_TITLE, "fanal-" + LocalDate.now() + ".json"), EXPORTER)); }
        @JavascriptInterface public void importer() { h.post(() -> fichier(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), IMPORTER)); }

        @JavascriptInterface public void ouvrir(String ou) {
            Intent etrave = "etrave".equals(ou) ? getPackageManager().getLaunchIntentForPackage(ETRAVE) : null;
            String u = "etrave".equals(ou) ? Reseau.SITE : ou;
            if (etrave != null) h.post(() -> aller(etrave)); else if (u.matches("https://\\S{4,500}")) h.post(() -> aller(new Intent(Intent.ACTION_VIEW, Uri.parse(u))));
        }

        /** Une demande à ta boîte privée ; la réponse arrive par recevoir("boite", {id, code, texte}). */
        @JavascriptInterface public void boite(String id, String methode, String chemin, String corps) {
            new Thread(() -> {
                int code = 0; String texte = "";
                try { Reseau.Reponse r = Boite.demander(c, methode, chemin, corps == null || corps.isEmpty() ? null : corps); code = r.code; texte = r.texte; } catch (IOException e) { Log.i("Fanal", "Boîte : " + e); }
                try { Ecran.dire("boite", new JSONObject().put("id", id).put("code", code).put("texte", texte)); } catch (JSONException e) { throw new IllegalStateException(e); }
            }).start();
        }

        /** Le quota de l'IA revient à cette heure-là : le téléphone la réveillera, même application fermée. */
        @JavascriptInterface public void reveil(double ms) { Memoire.p(c).edit().putLong("ia_reveil", (long) ms).apply(); }

        /** « appli » : la nouvelle version à télécharger. « ia » : les écrans que l'IA vient de modifier. */
        @JavascriptInterface public void installer(String quoi) {
            if ("appli".equals(quoi)) h.post(() -> aller(new Intent(Intent.ACTION_VIEW, Uri.parse(Reseau.SITE + "fanal/fanal.apk"))));
            else new Thread(() -> { boolean ok = Boite.installer(c); if (ok) h.post(Ecran.this::recharger); else Ecran.dire("installe", false); }).start();
        }

        @JavascriptInterface public void ecrans(String quoi) { if ("avant".equals(quoi)) { Reseau.revenir(c); h.post(Ecran.this::recharger); } }

        /** La page a démarré sans erreur. */
        @JavascriptInterface public void pret() { h.removeCallbacks(muette); Reseau.surs(c); }
    }

    private final class Pages extends WebViewClient {
        @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest q) { return !HOTE.equals(q.getUrl().getHost()); } // aucune autre page ne s'ouvre ici

        @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest q) {
            Uri u = q.getUrl();
            String nom = u.getPath() == null || u.getPath().length() < 2 ? "index.html" : u.getPath().substring(1);
            Map<String, String> entetes = new HashMap<>();
            entetes.put("Cache-Control", "no-store");
            if (HOTE.equals(u.getHost()) && nom.matches("[a-z]+\\.(html|css|js)")) try {
                File f = ecrans == null ? null : new File(ecrans, nom);
                InputStream e = f != null && f.isFile() ? new FileInputStream(f) : getAssets().open(nom);
                return new WebResourceResponse(nom.endsWith("html") ? "text/html" : nom.endsWith("css") ? "text/css" : "text/javascript", "utf-8", 200, "OK", entetes, e);
            } catch (IOException e) { Log.w("Fanal", "Page absente : " + nom); }
            return new WebResourceResponse("text/plain", "utf-8", 404, "Absent", entetes, new ByteArrayInputStream(new byte[0])); // les pages ne parlent jamais directement à Internet
        }

        @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) { Log.w("Fanal", "Page arrêtée par le téléphone"); if (enLigne) { ligne(false); Sonnerie.finir(false); } page = null; v.destroy(); ouvrirPage("accueil"); return true; }
    }
}
