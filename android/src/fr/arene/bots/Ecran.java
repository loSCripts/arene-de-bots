package fr.arene.bots;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.NotificationManager;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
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
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import org.json.JSONException;
import org.json.JSONObject;

/** L'écran de l'application : les mêmes pages que le site, rangées dans le téléphone pour s'ouvrir tout de suite. */
public final class Ecran extends Activity {
    /** Adresse réservée par Google aux pages contenues dans une application : elle n'existe pas sur Internet. */
    private static final String HOTE = "appassets.androidplatform.net";
    static volatile boolean visible;

    private WebView page;
    private Reglages r;
    private int version;
    private File ecrans;
    private volatile String marges = "0,0";

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override protected void onCreate(Bundle etat) {
        super.onCreate(etat);
        r = new Reglages(this);
        Avis.canaux(this);
        try { version = getPackageManager().getPackageInfo(getPackageName(), 0).versionCode; } catch (PackageManager.NameNotFoundException e) { throw new IllegalStateException(e); }
        ecrans = Reseau.ecrans(this, version);
        page = new WebView(this);
        page.setBackgroundColor(getColor(R.color.nuit));
        page.setOverScrollMode(View.OVER_SCROLL_NEVER);
        page.setVerticalScrollBarEnabled(false);
        WebSettings s = page.getSettings();
        s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true); s.setAllowFileAccess(false); s.setAllowContentAccess(false); s.setGeolocationEnabled(false);
        s.setTextZoom(Math.min(s.getTextZoom(), 115)); // au-delà, les gros montants sortiraient de l'écran
        page.addJavascriptInterface(new Pont(), "Telephone");
        page.setWebViewClient(new Pages());
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        else getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        page.setOnApplyWindowInsetsListener((v, i) -> { poserMarges(i); return i; });
        setContentView(page);
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::retour);
        page.loadUrl("https://" + HOTE + "/#/" + route(getIntent()));
        if (Build.VERSION.SDK_INT >= 33 && !r.p.getBoolean("demande", false)) { r.p.edit().putBoolean("demande", true).apply(); requestPermissions(new String[] {Manifest.permission.POST_NOTIFICATIONS}, 1); }
        new Thread(() -> Reseau.rafraichir(getApplicationContext(), installee())).start();
    }

    /** La version des écrans livrés avec l'application. */
    private String installee() {
        try (InputStream e = getAssets().open("interface.json")) { return new JSONObject(new String(Reseau.tout(e), StandardCharsets.UTF_8)).getString("version"); }
        catch (IOException | JSONException x) { return ""; }
    }

    private void poserMarges(WindowInsets i) {
        int haut, bas;
        if (Build.VERSION.SDK_INT >= 30) { Insets x = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()); haut = x.top; bas = x.bottom; }
        else { haut = i.getSystemWindowInsetTop(); bas = i.getSystemWindowInsetBottom(); }
        float d = getResources().getDisplayMetrics().density;
        String m = String.format(Locale.US, "%.1f,%.1f", haut / d, bas / d);
        if (!m.equals(marges)) { marges = m; dire("poserMarges"); }
    }

    /** Appelle une fonction de la page, si elle est déjà là. */
    private void dire(String fonction, String... arguments) {
        StringBuilder a = new StringBuilder();
        for (String x : arguments) a.append(a.length() == 0 ? "" : ",").append(JSONObject.quote(x));
        page.evaluateJavascript("window." + fonction + "&&" + fonction + "(" + a + ")", null);
    }

    private static String route(Intent i) {
        String x = i.getStringExtra("route");
        return x != null && x.matches("[a-z]{1,20}(/[a-z-]{1,40})?") ? x : "accueil";
    }

    @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); setIntent(i); if (i.hasExtra("route")) dire("ouvrir", route(i)); }

    @Override protected void onResume() {
        super.onResume();
        page.onResume();
        r.masquer(false);
        Suivi.lancer(this);
        dire("reglagesChanges");
    }

    @Override protected void onPause() { page.onPause(); super.onPause(); }

    /** Volet des notifications baissé ou application quittée : le suivi reprend tout de suite son rythme rapide. */
    @Override public void onWindowFocusChanged(boolean oui) { super.onWindowFocusChanged(oui); visible = oui; if (!oui) Suivi.presser(); }

    @Override protected void onDestroy() { page.destroy(); super.onDestroy(); }

    @Override public void onRequestPermissionsResult(int code, String[] noms, int[] reponses) { Suivi.lancer(this); dire("reglagesChanges"); }

    private void retour() { if (page.canGoBack()) page.goBack(); else moveTaskToBack(true); }

    @Override public void onBackPressed() { retour(); }

    private void aller(Intent i) { try { startActivity(i); } catch (ActivityNotFoundException e) { startActivity(new Intent(Settings.ACTION_SETTINGS)); } }

    /** Ce que la page peut demander au téléphone. Rien d'autre n'est accessible. */
    private final class Pont {
        @JavascriptInterface public String marges() { return marges; }

        @JavascriptInterface public String lire() {
            try {
                return new JSONObject().put("version", version).put("direct", r.direct()).put("alertes", r.alertes()).put("sensibilite", r.sensibilite()).put("montant", r.montant())
                    .put("autorise", getSystemService(NotificationManager.class).areNotificationsEnabled())
                    .put("batterie", getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(getPackageName()))
                    .put("historique", r.historique()).toString();
            } catch (JSONException e) { throw new IllegalStateException(e); }
        }

        @JavascriptInterface public void regler(String cle, String valeur) {
            if ("direct".equals(cle) || "alertes".equals(cle)) r.p.edit().putBoolean(cle, "true".equals(valeur)).remove("alertes".equals(cle) ? "memoire" : "").apply(); // alertes rallumées : on repart de maintenant
            else if ("sensibilite".equals(cle) && Arrays.asList("calme", "normal", "vif").contains(valeur)) r.p.edit().putString(cle, valeur).apply();
            else if ("montant".equals(cle) && valeur.matches("[1-9][0-9]{1,6}")) { r.p.edit().putInt(cle, Integer.parseInt(valeur)).remove("memoire").apply(); Suivi.oublier(); }
            else return;
            runOnUiThread(() -> Suivi.lancer(Ecran.this));
        }

        @JavascriptInterface public void autoriser() {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= 33 && shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS)) requestPermissions(new String[] {Manifest.permission.POST_NOTIFICATIONS}, 1);
                else aller(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()));
            });
        }

        @SuppressLint("BatteryLife")
        @JavascriptInterface public void batterie() { runOnUiThread(() -> aller(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName())))); }

        @JavascriptInterface public void essai() {
            runOnUiThread(() -> {
                Avis.alerter(Ecran.this, Collections.singletonList(new Calcul.Evenement("Alerte d'essai", "Les notifications marchent sur ton téléphone.", "reglages", 1)));
                dire("reglagesChanges");
            });
        }

        @JavascriptInterface public void telecharger() { runOnUiThread(() -> aller(new Intent(Intent.ACTION_VIEW, Uri.parse(Reseau.SITE + "arene.apk")))); }
    }

    private final class Pages extends WebViewClient {
        @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest q) { return !HOTE.equals(q.getUrl().getHost()); } // aucune autre page ne s'ouvre ici

        @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest q) {
            Uri u = q.getUrl();
            if (!HOTE.equals(u.getHost())) return null; // les prix en direct ; la page elle-même interdit toute autre adresse
            String nom = u.getPath() == null || u.getPath().length() < 2 ? "index.html" : u.getPath().substring(1);
            Map<String, String> entetes = new HashMap<>();
            entetes.put("Cache-Control", "no-store");
            try {
                InputStream e;
                if ("bourse.json".equals(nom)) {
                    Reseau.Donnees d = Reseau.donnees(getApplicationContext());
                    if (d.horsLigne) entetes.put("X-Hors-Ligne", "1");
                    e = new ByteArrayInputStream(d.octets);
                } else {
                    File f = ecrans == null || !nom.matches("[a-z]+\\.(html|css|js)") ? null : new File(ecrans, nom);
                    e = f != null && f.isFile() ? new FileInputStream(f) : getAssets().open(nom);
                }
                return new WebResourceResponse(type(nom), "utf-8", 200, "OK", entetes, e);
            } catch (IOException e) { return new WebResourceResponse("text/plain", "utf-8", "bourse.json".equals(nom) ? 503 : 404, "Indisponible", entetes, new ByteArrayInputStream(new byte[0])); }
        }

        private String type(String nom) {
            String x = nom.substring(nom.lastIndexOf('.') + 1);
            return x.equals("html") ? "text/html" : x.equals("css") ? "text/css" : x.equals("js") ? "text/javascript" : x.equals("png") ? "image/png" : "application/json";
        }
    }
}
