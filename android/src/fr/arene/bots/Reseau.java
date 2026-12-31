package fr.arene.bots;

import android.content.Context;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.os.SystemClock;
import android.util.Log;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Lit les résultats des bots et les prix publics. Aucun compte, aucune clé : seulement de la lecture. */
final class Reseau {
    static final String SITE = "https://loscripts.github.io/arene-de-bots/";
    private static final String PRIX = "https://api.hyperliquid.xyz/info";
    private static final int DELAI = 8000, TAILLE_MAX = 4 << 20;
    private static final Object VERROU_ECRANS = new Object();
    private static long verifie = -1; // dernière fois que le site a confirmé que la copie est à jour

    private Reseau() {}

    static final class Donnees {
        final byte[] octets; final boolean horsLigne;
        Donnees(byte[] o, boolean h) { octets = o; horsLigne = h; }
    }

    static boolean limite(Context c) {
        ConnectivityManager m = c.getSystemService(ConnectivityManager.class);
        return m != null && m.isActiveNetworkMetered();
    }

    private static HttpURLConnection ouvrir(String url) throws IOException {
        HttpURLConnection h = (HttpURLConnection) new URL(url).openConnection();
        h.setConnectTimeout(DELAI); h.setReadTimeout(DELAI); h.setUseCaches(false);
        h.setRequestProperty("User-Agent", "ArenedeBots");
        return h;
    }

    static byte[] tout(InputStream e) throws IOException {
        ByteArrayOutputStream s = new ByteArrayOutputStream();
        byte[] b = new byte[8192];
        for (int n; (n = e.read(b)) > 0; ) { s.write(b, 0, n); if (s.size() > TAILLE_MAX) throw new IOException("Réponse trop grosse"); }
        return s.toByteArray();
    }

    private static byte[] lire(HttpURLConnection h) throws IOException {
        if (h.getResponseCode() != 200) throw new IOException("Réponse " + h.getResponseCode());
        try (InputStream e = h.getInputStream()) { return tout(e); }
    }

    private static void ecrire(File f, byte[] o) throws IOException {
        File neuf = new File(f.getPath() + ".neuf");
        try (FileOutputStream s = new FileOutputStream(neuf)) { s.write(o); }
        if (!neuf.renameTo(f)) throw new IOException("Écriture impossible : " + f);
    }

    /** Les derniers résultats publiés par les bots, ou la copie gardée sur le téléphone si le réseau manque. */
    static synchronized Donnees donnees(Context c) throws IOException {
        File f = new File(c.getFilesDir(), "donnees.json");
        SharedPreferences p = new Reglages(c).p;
        long t = SystemClock.elapsedRealtime();
        if (verifie >= 0 && t - verifie < 30_000 && f.exists()) return new Donnees(garde(f), false); // l'écran et le suivi partagent la même lecture
        try {
            HttpURLConnection h = ouvrir(SITE + "donnees.json");
            String marque = p.getString("marque", null);
            if (marque != null && f.exists()) h.setRequestProperty("If-None-Match", marque);
            if (h.getResponseCode() != 304) {
                byte[] o = lire(h);
                new JSONObject(new String(o, StandardCharsets.UTF_8)); // on ne garde jamais une réponse abîmée
                ecrire(f, o);
                p.edit().putString("marque", h.getHeaderField("ETag")).apply();
                verifie = t;
                return new Donnees(o, false);
            }
            verifie = t;
            return new Donnees(garde(f), false);
        } catch (IOException | JSONException e) {
            if (f.exists()) return new Donnees(garde(f), true);
            throw e instanceof IOException ? (IOException) e : new IOException(e);
        }
    }

    private static byte[] garde(File f) throws IOException {
        try (InputStream e = new FileInputStream(f)) { return tout(e); }
    }

    private static String demander(String corps) throws IOException {
        HttpURLConnection h = ouvrir(PRIX);
        h.setDoOutput(true); h.setRequestProperty("Content-Type", "application/json");
        byte[] o = corps.getBytes(StandardCharsets.UTF_8);
        h.setFixedLengthStreamingMode(o.length);
        h.getOutputStream().write(o);
        return new String(lire(h), StandardCharsets.UTF_8);
    }

    /** Le prix du moment de chaque actif : le milieu entre le meilleur acheteur et le meilleur vendeur. */
    static Map<String, Double> prix(Set<String> actifs) throws IOException, JSONException {
        Map<String, Double> m = new HashMap<>();
        JSONObject actions = null;
        for (String a : actifs) {
            if (!a.matches("[A-Za-z0-9:]{1,20}")) continue;
            if (a.startsWith("xyz:")) {
                if (actions == null) actions = new JSONObject(demander("{\"type\":\"allMids\",\"dex\":\"xyz\"}"));
                if (actions.has(a)) m.put(a, actions.getDouble(a));
            } else {
                JSONArray l = new JSONObject(demander("{\"type\":\"l2Book\",\"coin\":\"" + a + "\"}")).getJSONArray("levels");
                m.put(a, (l.getJSONArray(0).getJSONObject(0).getDouble("px") + l.getJSONArray(1).getJSONObject(0).getDouble("px")) / 2);
            }
        }
        return m;
    }

    static Calcul.Partie partie(byte[] octets) throws JSONException {
        JSONObject d = new JSONObject(new String(octets, StandardCharsets.UTF_8));
        if (d.isNull("partie")) return null;
        Calcul.Partie p = new Calcul.Partie();
        JSONObject e = d.getJSONObject("partie");
        p.debut = e.getLong("debut"); p.passage = e.getLong("dernier_passage"); p.enCours = "en_cours".equals(e.getString("statut"));
        JSONObject bots = d.getJSONObject("bots");
        for (Iterator<String> i = bots.keys(); i.hasNext(); ) {
            Calcul.Bot b = new Calcul.Bot();
            b.nom = i.next();
            JSONObject x = bots.getJSONObject(b.nom);
            b.cerveau = x.getString("cerveau"); b.profil = x.getString("profil"); b.panier = x.optString("panier", "mixte"); b.capital = x.getDouble("capital");
            b.valeur = x.getDouble("valeur"); b.especes = x.getDouble("especes"); b.arret = !x.isNull("arret");
            JSONArray v = x.getJSONArray("valeurs"), l = x.getJSONArray("positions");
            b.valeurs = new double[v.length()];
            for (int k = 0; k < v.length(); k++) b.valeurs[k] = v.getDouble(k);
            for (int k = 0; k < l.length(); k++) {
                JSONArray y = l.getJSONArray(k); // actif, montant, gain, prix d'entrée, prix connu, coupure, quantité
                Calcul.Position q = new Calcul.Position();
                q.actif = y.getString(0); q.entree = y.getDouble(3); q.connu = y.getDouble(4); q.qte = y.getDouble(6);
                if (!y.isNull(5)) q.coupure = y.getDouble(5);
                b.positions.add(q); p.actifs.add(q.actif);
            }
            p.bots.add(b);
        }
        JSONArray o = d.getJSONArray("ordres");
        for (int k = 0; k < o.length(); k++) {
            JSONArray y = o.getJSONArray(k);
            Calcul.Ordre r = new Calcul.Ordre();
            r.t = y.getLong(0); r.bot = y.getString(1); r.actif = y.getString(2); r.sens = y.getString(3);
            p.ordres.add(r);
        }
        return p;
    }

    // ---------- Les écrans de l'application : ils se mettent à jour sans réinstaller ----------

    /** Le dossier des écrans plus récents que ceux de l'installation, ou null. */
    static File ecrans(Context c, int version) {
        SharedPreferences p = new Reglages(c).p;
        if (p.getInt("ecrans_pour", 0) != version) { p.edit().putInt("ecrans_pour", version).remove("ecrans").apply(); return null; }
        String nom = p.getString("ecrans", null);
        File d = nom == null ? null : new File(c.getFilesDir(), "ecrans-" + nom);
        return d != null && d.isDirectory() ? d : null;
    }

    /** Télécharge les nouveaux écrans s'il y en a. Chaque fichier est vérifié ; ils serviront à la prochaine ouverture, tous ensemble. */
    static void rafraichir(Context c, String installee) {
        synchronized (VERROU_ECRANS) { try {
            SharedPreferences p = new Reglages(c).p;
            JSONObject l = new JSONObject(new String(lire(ouvrir(SITE + "interface.json")), StandardCharsets.UTF_8)), fichiers = l.getJSONObject("fichiers");
            String version = l.getString("version");
            if (!version.matches("[0-9a-f]{8,64}") || version.equals(p.getString("ecrans", installee))) return;
            File d = new File(c.getFilesDir(), "ecrans-" + version);
            if (!d.isDirectory() && !d.mkdirs()) throw new IOException("Dossier impossible : " + d);
            for (Iterator<String> i = fichiers.keys(); i.hasNext(); ) {
                String nom = i.next();
                if (!nom.matches("[a-z]+\\.(html|css|js)")) throw new IOException("Fichier inattendu : " + nom);
                byte[] o = lire(ouvrir(SITE + nom));
                if (!empreinte(o).equals(fichiers.getString(nom))) throw new IOException("Fichier incomplet : " + nom);
                ecrire(new File(d, nom), o);
            }
            String ancien = p.getString("ecrans", null);
            p.edit().putString("ecrans", version).apply();
            File vieux = ancien == null ? null : new File(c.getFilesDir(), "ecrans-" + ancien);
            File[] reste = vieux == null ? null : vieux.listFiles();
            if (reste != null) { for (File f : reste) f.delete(); vieux.delete(); }
        } catch (IOException | JSONException | GeneralSecurityException e) { Log.w("Arene", "Écrans non mis à jour : " + e); } }
    }

    private static String empreinte(byte[] o) throws GeneralSecurityException {
        StringBuilder s = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(o)) s.append(String.format("%02x", b));
        return s.toString();
    }
}
