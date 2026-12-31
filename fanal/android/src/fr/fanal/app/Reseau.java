package fr.fanal.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Log;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.Iterator;
import org.json.JSONException;
import org.json.JSONObject;

/** Les échanges avec Internet. Ils partent tous d'ici, jamais des écrans, et seulement vers des adresses écrites dans l'application. */
final class Reseau {
    static final String SITE = "https://loscripts.github.io/arene-de-bots/";
    private static final int DELAI = 10_000;
    private static final Object VERROU_ECRANS = new Object();

    private Reseau() {}

    static final class Reponse {
        final int code; final String texte; final HttpURLConnection h;
        Reponse(int c, String t, HttpURLConnection h) { code = c; texte = t; this.h = h; }
        JSONObject json() throws JSONException { return new JSONObject(texte); }
    }

    static byte[] tout(InputStream e, int maximum) throws IOException {
        ByteArrayOutputStream s = new ByteArrayOutputStream();
        byte[] b = new byte[16384];
        for (int n; (n = e.read(b)) > 0; ) { s.write(b, 0, n); if (s.size() > maximum) throw new IOException("Réponse trop grosse"); }
        return s.toByteArray();
    }

    /** Une demande, avec ses en-têtes par paires (nom, valeur). Une réponse d'erreur du site est rendue, pas une panne. */
    static Reponse demander(String methode, String url, String corps, String... entetes) throws IOException {
        if (!url.startsWith("https://")) throw new IOException("Adresse refusée");
        HttpURLConnection h = (HttpURLConnection) new URL(url).openConnection();
        h.setConnectTimeout(DELAI); h.setReadTimeout(DELAI); h.setUseCaches(false); h.setInstanceFollowRedirects(false);
        h.setRequestMethod(methode); h.setRequestProperty("User-Agent", "Fanal"); h.setRequestProperty("Accept", "application/json");
        for (int i = 0; i + 1 < entetes.length; i += 2) h.setRequestProperty(entetes[i], entetes[i + 1]);
        if (corps != null) {
            byte[] o = corps.getBytes(StandardCharsets.UTF_8);
            h.setDoOutput(true); h.setRequestProperty("Content-Type", "application/json"); h.setFixedLengthStreamingMode(o.length);
            h.getOutputStream().write(o);
        }
        int code = h.getResponseCode();
        try (InputStream e = code < 400 ? h.getInputStream() : h.getErrorStream()) { return new Reponse(code, e == null ? "" : new String(tout(e, 16 << 20), StandardCharsets.UTF_8), h); }
    }

    static JSONObject lire(String url) throws IOException, JSONException {
        Reponse r = demander("GET", url, null);
        if (r.code != 200) throw new IOException("Réponse " + r.code);
        return r.json();
    }

    // ---------- Les écrans : ils se mettent à jour sans réinstaller ----------

    /** Le dossier des écrans plus récents que ceux de l'installation, ou null. */
    static File ecrans(Context c, int version) {
        SharedPreferences p = Memoire.p(c);
        if (p.getInt("ecrans_pour", 0) != version) { // application réinstallée : ses écrans sont plus récents, sauf ceux que l'IA a modifiés pour toi
            SharedPreferences.Editor e = p.edit().putInt("ecrans_pour", version).remove("ecrans_essais");
            if (!p.getBoolean("ecrans_perso", false)) e.remove("ecrans").remove("ecrans_avant");
            e.commit();
        }
        if (p.getInt("ecrans_essais", 0) >= 2) { Log.w("Fanal", "Ces écrans n'ont pas démarré deux fois de suite : retour à ceux d'avant"); revenir(c); }
        String nom = p.getString("ecrans", null);
        File d = nom == null ? null : new File(c.getFilesDir(), "ecrans-" + nom);
        if (d == null || !d.isDirectory()) return null;
        if (!nom.equals(p.getString("ecrans_surs", ""))) p.edit().putInt("ecrans_essais", p.getInt("ecrans_essais", 0) + 1).commit(); // remis à zéro dès que la page dit qu'elle marche
        return d;
    }

    /** La page a démarré sans erreur : ces écrans sont bons. */
    static void surs(Context c) { SharedPreferences p = Memoire.p(c); if (p.getInt("ecrans_essais", 0) > 0) p.edit().putString("ecrans_surs", p.getString("ecrans", "")).remove("ecrans_essais").apply(); }

    /** Télécharge les nouveaux écrans s'il y en a. Chaque fichier est vérifié ; ils servent à la prochaine ouverture, tous ensemble. */
    static void rafraichir(Context c, String installee) {
        synchronized (VERROU_ECRANS) { try {
            SharedPreferences p = Memoire.p(c);
            JSONObject l = lire(SITE + "fanal/interface.json"), fichiers = l.getJSONObject("fichiers");
            p.edit().putInt("apk", l.optInt("apk")).apply();
            if (p.getBoolean("ecrans_perso", false)) return; // l'IA a modifié les écrans à ta demande : on ne les écrase pas
            String version = l.getString("version");
            if (!version.matches("[0-9a-f]{8,64}") || version.equals(p.getString("ecrans", installee)) || version.equals(p.getString("ecrans_refuses", ""))) return;
            File d = new File(c.getFilesDir(), "ecrans-" + version);
            if (!d.isDirectory() && !d.mkdirs()) throw new IOException("Dossier impossible : " + d);
            for (Iterator<String> i = fichiers.keys(); i.hasNext(); ) {
                String nom = i.next();
                if (!nom.matches("[a-z]+\\.(html|css|js)")) throw new IOException("Fichier inattendu : " + nom);
                Reponse r = demander("GET", SITE + "fanal/ecrans/" + nom, null);
                byte[] o = r.texte.getBytes(StandardCharsets.UTF_8);
                if (r.code != 200 || !empreinte(o).equals(fichiers.getString(nom))) throw new IOException("Fichier incomplet : " + nom);
                Memoire.remplacer(new File(d, nom), o);
            }
            poser(c, version, false);
        } catch (IOException | JSONException | GeneralSecurityException e) { Log.w("Fanal", "Écrans non mis à jour : " + e); } }
    }

    /** Active des écrans déjà téléchargés, et garde ceux d'avant pour pouvoir y revenir. */
    static void poser(Context c, String version, boolean perso) {
        SharedPreferences p = Memoire.p(c);
        String avant = p.getString("ecrans", "");
        if (version.equals(avant)) return;
        p.edit().putString("ecrans", version).putString("ecrans_avant", avant).putBoolean("ecrans_perso_avant", p.getBoolean("ecrans_perso", false)).putBoolean("ecrans_perso", perso).remove("ecrans_essais").commit();
        File[] l = c.getFilesDir().listFiles((d, n) -> n.startsWith("ecrans-") && !n.equals("ecrans-" + version) && !n.equals("ecrans-" + avant));
        if (l != null) for (File d : l) { File[] f = d.listFiles(); if (f != null) for (File x : f) x.delete(); d.delete(); }
    }

    /** Revient aux écrans d'avant, et ne reprend plus tout seul ceux qui ne plaisaient pas. */
    static void revenir(Context c) {
        SharedPreferences p = Memoire.p(c);
        if (!p.contains("ecrans_avant")) return;
        String avant = p.getString("ecrans_avant", ""), refuses = p.getString("ecrans", "");
        SharedPreferences.Editor e = p.edit().remove("ecrans_avant").remove("ecrans_essais").putString("ecrans_refuses", refuses).putBoolean("ecrans_perso", p.getBoolean("ecrans_perso_avant", false));
        if (avant.isEmpty()) e.remove("ecrans"); else e.putString("ecrans", avant);
        e.commit();
    }

    static String empreinte(byte[] o) throws GeneralSecurityException {
        StringBuilder s = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(o)) s.append(String.format("%02x", b));
        return s.toString();
    }
}
