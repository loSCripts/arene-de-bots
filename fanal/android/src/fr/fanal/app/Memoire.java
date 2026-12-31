package fr.fanal.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import android.util.Log;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Tout ce qui reste dans le téléphone : tes données, les relevés de tes comptes, et tes clés, chiffrées. */
final class Memoire {
    private static final String T = "Fanal", COFFRE = "fanal";
    private static final int SAUVEGARDES = 10;
    private static final Object VERROU = new Object();

    private Memoire() {}

    static SharedPreferences p(Context c) { return c.getSharedPreferences("fanal", Context.MODE_PRIVATE); }

    // ---------- Tes données ----------

    private static boolean valable(String x) {
        try { JSONObject o = new JSONObject(x); return o.optJSONArray("objectifs") != null && o.optJSONObject("jours") != null; } catch (JSONException e) { return false; }
    }

    static String texte(File f) throws IOException { try (InputStream e = new FileInputStream(f)) { return new String(Reseau.tout(e, 64 << 20), StandardCharsets.UTF_8); } }

    /** Écrit à côté puis remplace d'un coup : une coupure au mauvais moment n'abîme jamais le fichier. */
    static void remplacer(File f, byte[] o) throws IOException {
        File neuf = new File(f.getPath() + ".neuf");
        try (FileOutputStream s = new FileOutputStream(neuf)) { s.write(o); s.getFD().sync(); }
        if (!neuf.renameTo(f)) throw new IOException("Écriture impossible : " + f);
    }

    private static File[] sauvegardes(Context c) {
        File[] l = c.getFilesDir().listFiles((d, n) -> n.matches("sauve-\\d{4}-\\d{2}-\\d{2}\\.json"));
        if (l == null) return new File[0];
        Arrays.sort(l, (a, b) -> b.getName().compareTo(a.getName()));
        return l;
    }

    /** Tes données, ou la dernière sauvegarde en bon état si le fichier est abîmé. */
    static String lire(Context c) {
        synchronized (VERROU) {
            List<File> l = new ArrayList<>();
            l.add(new File(c.getFilesDir(), "donnees.json")); l.addAll(Arrays.asList(sauvegardes(c)));
            for (File f : l) try { if (f.exists()) { String x = texte(f); if (valable(x)) return x; Log.w(T, "Données illisibles : " + f.getName()); } } catch (IOException e) { Log.w(T, "Lecture impossible : " + e); }
            return "";
        }
    }

    static void ecrire(Context c, String x) {
        if (!valable(x)) { Log.w(T, "Données refusées : incomplètes"); return; }
        synchronized (VERROU) {
            File f = new File(c.getFilesDir(), "donnees.json"), jour = new File(c.getFilesDir(), "sauve-" + LocalDate.now() + ".json");
            try {
                if (f.exists() && !jour.exists()) { String avant = texte(f); if (valable(avant)) remplacer(jour, avant.getBytes(StandardCharsets.UTF_8)); }
                remplacer(f, x.getBytes(StandardCharsets.UTF_8));
                File[] l = sauvegardes(c);
                for (int i = SAUVEGARDES; i < l.length; i++) l[i].delete();
            } catch (IOException e) { Log.e(T, "Données non enregistrées", e); }
        }
    }

    // ---------- Les relevés des comptes ----------

    static JSONObject releves(Context c) {
        synchronized (VERROU) { try { File f = new File(c.getFilesDir(), "comptes.json"); return f.exists() ? new JSONObject(texte(f)) : new JSONObject(); } catch (IOException | JSONException e) { return new JSONObject(); } }
    }

    static void releves(Context c, JSONObject o) {
        synchronized (VERROU) { try { remplacer(new File(c.getFilesDir(), "comptes.json"), o.toString().getBytes(StandardCharsets.UTF_8)); } catch (IOException e) { Log.w(T, "Relevés non enregistrés : " + e); } }
    }

    /** Du JSON d'Android vers des listes et des dictionnaires ordinaires, que Calcul sait lire. */
    static Object deplier(Object o) {
        if (o instanceof JSONObject) { Map<String, Object> m = new LinkedHashMap<>(); JSONObject x = (JSONObject) o; for (Iterator<String> i = x.keys(); i.hasNext(); ) { String k = i.next(); m.put(k, deplier(x.opt(k))); } return m; }
        if (o instanceof JSONArray) { List<Object> l = new ArrayList<>(); for (int i = 0; i < ((JSONArray) o).length(); i++) l.add(deplier(((JSONArray) o).opt(i))); return l; }
        return o == JSONObject.NULL ? null : o;
    }

    // ---------- Les clés : chiffrées par la puce de sécurité du téléphone, jamais rendues à l'écran ----------

    private static SecretKey coffre() throws GeneralSecurityException, IOException {
        KeyStore k = KeyStore.getInstance("AndroidKeyStore");
        k.load(null);
        if (k.containsAlias(COFFRE)) return (SecretKey) k.getKey(COFFRE, null);
        KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(COFFRE, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT).setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).setKeySize(256).build());
        return g.generateKey();
    }

    static void cle(Context c, String nom, String valeur) {
        if (valeur == null || valeur.isEmpty()) { p(c).edit().remove("cle_" + nom).apply(); return; }
        try {
            Cipher x = Cipher.getInstance("AES/GCM/NoPadding");
            x.init(Cipher.ENCRYPT_MODE, coffre());
            byte[] iv = x.getIV(), o = x.doFinal(valeur.getBytes(StandardCharsets.UTF_8));
            p(c).edit().putString("cle_" + nom, Base64.encodeToString(iv, Base64.NO_WRAP) + ":" + Base64.encodeToString(o, Base64.NO_WRAP)).apply();
        } catch (GeneralSecurityException | IOException e) { Log.e(T, "Clé non enregistrée : " + e.getClass().getSimpleName()); }
    }

    static boolean aCle(Context c, String nom) { return p(c).contains("cle_" + nom); }

    static String cle(Context c, String nom) {
        String s = p(c).getString("cle_" + nom, null);
        if (s == null) return null;
        try {
            String[] m = s.split(":");
            Cipher x = Cipher.getInstance("AES/GCM/NoPadding");
            x.init(Cipher.DECRYPT_MODE, coffre(), new GCMParameterSpec(128, Base64.decode(m[0], Base64.NO_WRAP)));
            return new String(x.doFinal(Base64.decode(m[1], Base64.NO_WRAP)), StandardCharsets.UTF_8);
        } catch (GeneralSecurityException | IOException | RuntimeException e) { Log.e(T, "Clé illisible : " + e.getClass().getSimpleName()); return null; }
    }
}
