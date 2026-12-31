package fr.fanal.app;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.util.Log;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Les heures : la prochaine sonnerie, les appels repoussés et les petits rappels. Tout survit à un redémarrage. */
final class Planning {
    private Planning() {}

    /** Ce que les écrans ont réglé : les programmes d'appel, la sonnerie, la voix. */
    static JSONObject reglages(Context c) { try { return new JSONObject(Memoire.p(c).getString("planning", "{}")); } catch (JSONException e) { return new JSONObject(); } }

    static void recevoir(Context c, String json) {
        try { new JSONObject(json); } catch (JSONException e) { return; }
        Memoire.p(c).edit().putString("planning", json).apply();
        prevoir(c);
    }

    private static List<Calcul.Programme> programmes(Context c) {
        List<Calcul.Programme> l = new ArrayList<>();
        JSONArray a = reglages(c).optJSONArray("programmes");
        for (int i = 0; a != null && i < a.length(); i++) {
            JSONObject o = a.optJSONObject(i);
            JSONArray j = o == null ? null : o.optJSONArray("jours");
            if (j == null) continue;
            int[] jours = new int[j.length()];
            for (int k = 0; k < jours.length; k++) jours[k] = j.optInt(k, -1);
            Calcul.Programme p = Calcul.programme(o.optString("id"), o.optString("nom"), o.optString("heure"), jours);
            if (p != null) l.add(p);
        }
        return l;
    }

    static String nom(Context c, String id) { for (Calcul.Programme p : programmes(c)) if (p.id.equals(id)) return p.nom; return "Appel"; }

    private static AlarmManager reveil(Context c) { return c.getSystemService(AlarmManager.class); }

    static boolean exact(Context c) { return Build.VERSION.SDK_INT < 31 || reveil(c).canScheduleExactAlarms(); }

    private static PendingIntent ordre(Context c, String action) { return PendingIntent.getBroadcast(c, 1, new Intent(c, Reveil.class).setAction(action), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT); }

    // ---------- Les appels ----------

    static void prevoir(Context c) { prevoir(c, System.currentTimeMillis()); }

    /** Programme la prochaine sonnerie après `t`, comme un réveil : elle part à l'heure même si le téléphone dort. */
    private static synchronized void prevoir(Context c, long t) {
        SharedPreferences p = Memoire.p(c);
        Calcul.Appel repousse = p.contains("repousse") ? new Calcul.Appel(p.getString("repousse", ""), p.getLong("repousse_t", 0), p.getInt("repousse_essai", 0)) : null;
        Calcul.Appel a = Calcul.premier(repousse, Calcul.prochain(programmes(c), t, ZoneId.systemDefault()));
        PendingIntent i = ordre(c, Reveil.SONNER);
        if (a == null) { reveil(c).cancel(i); p.edit().remove("prevu").remove("prevu_t").remove("prevu_essai").apply(); return; }
        p.edit().putString("prevu", a.id).putLong("prevu_t", a.t).putInt("prevu_essai", a.essai).apply();
        long quand = Math.max(a.t, System.currentTimeMillis() + 500);
        if (exact(c)) reveil(c).setAlarmClock(new AlarmManager.AlarmClockInfo(quand, Avis.ecran(c, "accueil")), i); else reveil(c).setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, quand, i);
    }

    static void repousser(Context c, String id, int minutes, int essai) {
        Memoire.p(c).edit().putString("repousse", id).putLong("repousse_t", System.currentTimeMillis() + Math.max(1, Math.min(minutes, 1440)) * Calcul.MINUTE).putInt("repousse_essai", essai).apply();
        prevoir(c);
    }

    /** L'heure est venue : rend l'appel à faire, et prépare le suivant. */
    static Calcul.Appel sonner(Context c) {
        SharedPreferences p = Memoire.p(c);
        if (!p.contains("prevu")) return null;
        Calcul.Appel a = new Calcul.Appel(p.getString("prevu", ""), p.getLong("prevu_t", 0), p.getInt("prevu_essai", 0));
        if (a.t > System.currentTimeMillis() + Calcul.MINUTE) { prevoir(c); return null; } // l'heure du téléphone a changé entre-temps
        if (p.getLong("repousse_t", 0) == a.t) p.edit().remove("repousse").remove("repousse_t").remove("repousse_essai").apply();
        prevoir(c, Math.max(a.t, System.currentTimeMillis()));
        return a;
    }

    /** Après un redémarrage ou une mise à jour : un appel raté de peu est refait dans la minute. */
    static void reprendre(Context c) {
        SharedPreferences p = Memoire.p(c);
        if (Calcul.rattrapable(p.getLong("prevu_t", 0), System.currentTimeMillis())) repousser(c, p.getString("prevu", ""), 1, p.getInt("prevu_essai", 0));
        else { if (p.getLong("repousse_t", Long.MAX_VALUE) < System.currentTimeMillis()) p.edit().remove("repousse").remove("repousse_t").remove("repousse_essai").apply(); prevoir(c); }
        rappeler(c);
    }

    // ---------- Les petits rappels demandés par un bloc ----------

    static synchronized void prevenir(Context c, String texte, int minutes) {
        try {
            JSONArray l = new JSONArray(Memoire.p(c).getString("messages", "[]"));
            l.put(new JSONObject().put("t", System.currentTimeMillis() + Math.max(0, Math.min(minutes, 1440)) * Calcul.MINUTE).put("texte", texte.length() > 400 ? texte.substring(0, 400) : texte));
            Memoire.p(c).edit().putString("messages", l.toString()).apply();
        } catch (JSONException e) { Log.w("Fanal", "Rappel perdu : " + e); }
        rappeler(c);
    }

    /** Affiche les rappels arrivés à l'heure et programme le suivant. */
    static synchronized void rappeler(Context c) {
        try {
            JSONArray l = new JSONArray(Memoire.p(c).getString("messages", "[]")), reste = new JSONArray();
            long t = System.currentTimeMillis(), suivant = Long.MAX_VALUE;
            for (int i = 0; i < l.length(); i++) {
                JSONObject o = l.getJSONObject(i);
                long q = o.getLong("t");
                if (q <= t + 1000) Avis.rappel(c, (int) (q / 1000 % 1000), o.getString("texte")); else { reste.put(o); suivant = Math.min(suivant, q); }
            }
            Memoire.p(c).edit().putString("messages", reste.toString()).apply();
            PendingIntent i = ordre(c, Reveil.PREVENIR);
            if (suivant == Long.MAX_VALUE) reveil(c).cancel(i);
            else if (exact(c)) reveil(c).setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, suivant, i); else reveil(c).setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, suivant, i);
        } catch (JSONException e) { Memoire.p(c).edit().remove("messages").apply(); }
    }
}
