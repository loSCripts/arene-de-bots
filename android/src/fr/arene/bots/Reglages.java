package fr.arene.bots;

import android.content.Context;
import android.content.SharedPreferences;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Ce que l'application retient : tes choix, la mémoire des alertes et les dernières alertes envoyées. */
final class Reglages {
    private static final int GARDE = 20;
    final SharedPreferences p;

    Reglages(Context c) { p = c.getSharedPreferences("reglages", Context.MODE_PRIVATE); }

    boolean direct() { return p.getBoolean("direct", true); }
    boolean alertes() { return p.getBoolean("alertes", true); }
    String sensibilite() { return p.getString("sensibilite", "normal"); }
    /** L'argent fictif de chaque bot, en dollars. */
    int montant() { return p.getInt("montant", 1000); }
    /** La notification en direct a été balayée : on la laisse cachée jusqu'à la prochaine ouverture. */
    boolean masquee() { return p.getBoolean("masquee", false); }
    void masquer(boolean oui) { p.edit().putBoolean("masquee", oui).apply(); }

    JSONArray historique() {
        try { return new JSONArray(p.getString("historique", "[]")); } catch (JSONException e) { return new JSONArray(); }
    }

    void noter(String titre, String texte, long t) {
        try {
            JSONArray avant = historique(), l = new JSONArray().put(new JSONObject().put("t", t).put("titre", titre).put("texte", texte));
            for (int i = 0; i < avant.length() && l.length() < GARDE; i++) l.put(avant.get(i));
            p.edit().putString("historique", l.toString()).apply();
        } catch (JSONException e) { throw new IllegalStateException(e); }
    }
}
