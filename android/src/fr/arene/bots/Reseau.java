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
import java.util.Collection;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Lit les résultats des bots et les prix publics. Aucun compte, aucune clé : seulement de la lecture. */
final class Reseau {
    static final String SITE = "https://loscripts.github.io/arene-de-bots/";
    private static final String COTES = "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?requestMethod=itv&noform=1&partnerId=2&fund=0&exthrs=0&output=json&symbols=";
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
        h.setRequestProperty("User-Agent", "Etrave/3 (application personnelle, lecture seule)");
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
        File f = new File(c.getFilesDir(), "bourse.json");
        SharedPreferences p = new Reglages(c).p;
        long t = SystemClock.elapsedRealtime();
        if (verifie >= 0 && t - verifie < 30_000 && f.exists()) return new Donnees(garde(f), false); // l'écran et le suivi partagent la même lecture
        try {
            HttpURLConnection h = ouvrir(SITE + "bourse.json");
            String marque = p.getString("marque_bourse", null);
            if (marque != null && f.exists()) h.setRequestProperty("If-None-Match", marque);
            if (h.getResponseCode() != 304) {
                byte[] o = lire(h);
                new JSONObject(new String(o, StandardCharsets.UTF_8)); // on ne garde jamais une réponse abîmée
                ecrire(f, o);
                p.edit().putString("marque_bourse", h.getHeaderField("ETag")).apply();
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

    /** Le dernier prix échangé et la clôture d'avant, pour chaque titre, en une seule demande. */
    static Map<String, double[]> prix(Collection<String> titres) throws IOException, JSONException {
        StringBuilder l = new StringBuilder();
        for (String t : titres) if (t.matches("[A-Z]{1,5}(\\.[A-Z])?")) l.append(l.length() == 0 ? "" : "%7C").append(t);
        JSONArray cotes = new JSONObject(new String(lire(ouvrir(COTES + l)), StandardCharsets.UTF_8)).getJSONObject("FormattedQuoteResult").getJSONArray("FormattedQuote");
        Map<String, double[]> m = new HashMap<>();
        for (int k = 0; k < cotes.length(); k++) {
            JSONObject x = cotes.getJSONObject(k);
            try { m.put(x.getString("symbol"), new double[] {nombre(x.optString("last")), nombre(x.optString("previous_day_closing"))}); }
            catch (NumberFormatException e) { Log.w("Arene", "Prix illisible : " + x.optString("symbol")); } // ce titre garde son dernier prix publié
        }
        return m;
    }

    private static double nombre(String x) { return Double.parseDouble(x.replace(",", "")); }

    /** Les résultats publiés, pour le montant par bot que tu as choisi. Les gains sont proportionnels : il suffit de tout multiplier. */
    static Calcul.Partie partie(byte[] octets, double montant) throws JSONException {
        JSONObject d = new JSONObject(new String(octets, StandardCharsets.UTF_8));
        if (d.isNull("bots")) return null;
        double fois = montant / d.getDouble("capital");
        Calcul.Partie p = new Calcul.Partie();
        p.debut = d.getString("debut"); p.capital = montant;
        JSONArray t = d.getJSONArray("t"), s = d.getJSONArray("seances"), o = d.getJSONArray("ordres");
        p.t = new long[t.length()]; p.seances = new long[s.length()][];
        for (int k = 0; k < t.length(); k++) p.t[k] = t.getLong(k);
        for (int k = 0; k < s.length(); k++) p.seances[k] = new long[] {s.getJSONArray(k).getLong(1), s.getJSONArray(k).getLong(2)};
        JSONObject prix = d.getJSONObject("prix"), noms = d.getJSONObject("noms"), bots = d.getJSONObject("bots");
        for (Iterator<String> i = prix.keys(); i.hasNext(); ) { String x = i.next(); p.prix.put(x, new double[] {prix.getJSONArray(x).getDouble(0), prix.getJSONArray(x).getDouble(1)}); }
        for (Iterator<String> i = noms.keys(); i.hasNext(); ) { String x = i.next(); p.noms.put(x, noms.getString(x)); }
        for (Iterator<String> i = bots.keys(); i.hasNext(); ) {
            Calcul.Bot b = new Calcul.Bot(i.next());
            JSONObject x = bots.getJSONObject(b.nom);
            JSONArray v = x.getJSONArray("valeurs"), l = x.getJSONArray("positions");
            b.argent = fois * x.getDouble("argent"); b.valeurs = new double[v.length()];
            for (int k = 0; k < v.length(); k++) b.valeurs[k] = fois * v.getDouble(k);
            for (int k = 0; k < l.length(); k++) b.positions.add(new Calcul.Position(l.getJSONArray(k).getString(0), fois * l.getJSONArray(k).getDouble(1)));
            p.bots.add(b);
        }
        for (int k = 0; k < o.length(); k++) p.ordres.add(new Calcul.Ordre(o.getJSONArray(k).getString(0), o.getJSONArray(k).getString(2), o.getJSONArray(k).getDouble(3) > 0));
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
