package fr.fanal.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;
import android.util.Log;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Iterator;
import org.json.JSONException;
import org.json.JSONObject;

/** Ta boîte aux lettres privée sur GitHub : c'est par elle que l'application et l'IA se parlent. La clé ne sort jamais d'ici. */
final class Boite {
    private static final String API = "https://api.github.com/", DEPOT = "fanal-boite", REPONSES = "?ref=reponses";

    private Boite() {}

    private static Reseau.Reponse appeler(Context c, String methode, String chemin, String corps, String accepte) throws IOException {
        String cle = Memoire.cle(c, "github");
        if (cle == null) return new Reseau.Reponse(401, "", null);
        return Reseau.demander(methode, API + chemin, corps, "Authorization", "Bearer " + cle, "Accept", accepte, "X-GitHub-Api-Version", "2022-11-28");
    }

    /** Une demande des écrans, limitée à ta boîte : aucun autre dépôt n'est accessible par ici. */
    static Reseau.Reponse demander(Context c, String methode, String chemin, String corps) throws IOException {
        String depot = Memoire.p(c).getString("boite", "");
        if (depot.isEmpty() || !methode.matches("GET|PUT|POST|DELETE") || !chemin.matches("[A-Za-z0-9_./?=&%-]{0,300}") || chemin.contains("..")) return new Reseau.Reponse(400, "", null);
        return appeler(c, methode, "repos/" + depot + (chemin.isEmpty() ? "" : "/" + chemin), corps, "application/vnd.github+json");
    }

    /** Après la pose de la clé : trouve ton compte et ta boîte. Rend "" si tout va bien, sinon ce qui manque. */
    static String relier(Context c) {
        SharedPreferences p = Memoire.p(c);
        p.edit().remove("boite").apply();
        if (!Memoire.aCle(c, "github")) return "";
        try {
            Reseau.Reponse r = appeler(c, "GET", "user", null, "application/vnd.github+json");
            if (r.code == 401) return "GitHub refuse cette clé.";
            if (r.code != 200) return "GitHub ne répond pas pour l'instant.";
            String depot = r.json().getString("login") + "/" + DEPOT;
            r = appeler(c, "GET", "repos/" + depot, null, "application/vnd.github+json");
            if (r.code != 200) return "La clé marche, mais elle n'ouvre pas la boîte « " + DEPOT + " ».";
            if (!r.json().optBoolean("private")) return "La boîte « " + DEPOT + " » est publique. Passe-la en privé d'abord.";
            p.edit().putString("boite", depot).apply();
            return "";
        } catch (IOException | JSONException e) { return "Pas de réponse de GitHub. Vérifie ta connexion."; }
    }

    static boolean reliee(Context c) { return Memoire.aCle(c, "github") && Memoire.p(c).contains("boite"); }

    private static byte[] fichier(Context c, String chemin) throws IOException {
        Reseau.Reponse r = appeler(c, "GET", "repos/" + Memoire.p(c).getString("boite", "") + "/contents/" + chemin + REPONSES, null, "application/vnd.github.raw+json");
        if (r.code != 200) throw new IOException("Réponse " + r.code + " pour " + chemin);
        return r.texte.getBytes(StandardCharsets.UTF_8);
    }

    /** Ton quota est revenu : demande à l'IA de lire ce qui l'attendait. */
    static void reveiller(Context c) {
        SharedPreferences p = Memoire.p(c);
        long quand = p.getLong("ia_reveil", 0), t = System.currentTimeMillis();
        if (quand == 0 || t < quand || !reliee(c)) return;
        try {
            String id = "r" + t, m = Base64.encodeToString(new JSONObject().put("id", id).put("t", t).put("genre", "reprise").toString().getBytes(StandardCharsets.UTF_8), Base64.NO_WRAP);
            int code = appeler(c, "PUT", "repos/" + p.getString("boite", "") + "/contents/reveil/" + id + ".json", new JSONObject().put("message", "reprise").put("branch", "entree").put("content", m).toString(), "application/vnd.github+json").code;
            if (code == 201) p.edit().remove("ia_reveil").apply(); else Log.w("Fanal", "Réveil de l'IA refusé : " + code);
        } catch (IOException | JSONException e) { Log.i("Fanal", "Réveil de l'IA reporté : " + e); }
    }

    /** L'IA a fini un travail pendant que l'application était fermée : on te prévient, une seule fois. */
    static void avis(Context c) {
        if (!reliee(c)) return;
        try {
            JSONObject a = new JSONObject(new String(fichier(c, "avis.json"), StandardCharsets.UTF_8));
            String id = a.optString("id"), route = a.optString("route", "accueil");
            if (id.isEmpty() || id.equals(Memoire.p(c).getString("avis_vu", ""))) return;
            Memoire.p(c).edit().putString("avis_vu", id).apply();
            if (!Ecran.visible) Avis.ia(c, a.optString("titre", "Fanal"), a.optString("texte"), route.matches("[a-z]{1,20}") ? route : "accueil");
        } catch (IOException | JSONException e) { Log.i("Fanal", "Pas d'avis de l'IA : " + e.getMessage()); }
    }

    /** Télécharge les écrans que l'IA a modifiés pour toi, les vérifie un par un, et les met en place. */
    static boolean installer(Context c) {
        if (!reliee(c)) return false;
        try {
            JSONObject l = new JSONObject(new String(fichier(c, "ecrans/interface.json"), StandardCharsets.UTF_8)), f = l.getJSONObject("fichiers");
            String version = l.getString("version");
            if (!version.matches("[0-9a-f]{8,64}")) throw new IOException("version inattendue");
            File d = new File(c.getFilesDir(), "ecrans-" + version);
            if (!d.isDirectory() && !d.mkdirs()) throw new IOException("Dossier impossible : " + d);
            for (Iterator<String> i = f.keys(); i.hasNext(); ) {
                String nom = i.next();
                if (!nom.matches("[a-z]+\\.(html|css|js)")) throw new IOException("Fichier inattendu : " + nom);
                byte[] o = fichier(c, "ecrans/" + nom);
                if (!Reseau.empreinte(o).equals(f.getString(nom))) throw new IOException("Fichier incomplet : " + nom);
                Memoire.remplacer(new File(d, nom), o);
            }
            Reseau.poser(c, version, true);
            return true;
        } catch (IOException | JSONException | GeneralSecurityException e) { Log.w("Fanal", "Écrans de l'IA non installés : " + e); return false; }
    }
}
