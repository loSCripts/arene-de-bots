package fr.fanal.app;

import android.content.Context;
import android.util.Log;
import java.io.IOException;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Lit tes comptes en ligne : FaucetPay, Adsterra, les prix des cryptos et les bots Étrave. Lecture seule : rien ici ne peut envoyer d'argent. */
final class Comptes {
    private static final Object VERROU = new Object();
    private static final int RECUS = 300;
    private static final String FAUCETPAY = "https://faucetpay.io/api/v2/", ADSTERRA = "https://api3.adsterratools.com/publisher/stats.json";
    private static final List<String> CRYPTOS = Arrays.asList("BTC", "ETH", "USDT", "LTC", "DOGE", "BCH", "DASH", "DGB", "TRX", "ZEC", "SOL", "BNB", "FEY", "USDC");
    private static final String[][] AILLEURS = {{"digibyte", "DGB"}, {"tron", "TRX"}, {"feyorra", "FEY"}}; // absentes chez Coinbase

    private Comptes() {}

    /** Une lecture de tout ce qui est relié. Chaque site a son délai, pour ne jamais le déranger trop souvent. */
    static void relever(Context c) {
        synchronized (VERROU) {
            JSONObject l = Memoire.releves(c);
            boolean faucet = Memoire.aCle(c, "faucetpay"), pub = Memoire.aCle(c, "adsterra");
            try {
                if (ancien(l, "cours", faucet || pub ? 3 * Calcul.MINUTE : Calcul.HEURE)) cours(l, faucet);
                if (faucet && ancien(l, "faucetpay", 25_000)) faucetpay(c, l);
                if (pub && ancien(l, "adsterra", 15 * Calcul.MINUTE)) adsterra(c, l);
                if (ancien(l, "etrave", 2 * Calcul.MINUTE)) etrave(l);
                Memoire.releves(c, l.put("maj", System.currentTimeMillis()));
            } catch (JSONException e) { Log.w("Fanal", "Relevés : " + e); }
        }
    }

    /** Une clé vient d'être posée ou retirée : on repart de zéro pour ce compte. */
    static void changer(Context c, String compte) {
        synchronized (VERROU) {
            JSONObject l = Memoire.releves(c);
            l.remove(compte);
            try { if (Memoire.aCle(c, compte)) l.put(compte, new JSONObject().put("cle", true)); } catch (JSONException e) { throw new IllegalStateException(e); }
            Memoire.releves(c, l);
        }
    }

    private static JSONObject partie(JSONObject l, String nom) throws JSONException { JSONObject o = l.optJSONObject(nom); if (o == null) l.put(nom, o = new JSONObject()); return o; }

    private static boolean ancien(JSONObject l, String nom, long delai) { JSONObject o = l.optJSONObject(nom); return o == null || Math.abs(System.currentTimeMillis() - o.optLong("essai")) >= delai; }

    /** Site muet : on garde les derniers chiffres, et on le dit seulement si ça dure. */
    private static void panne(JSONObject o, String site, Exception e) throws JSONException {
        Log.w("Fanal", site + " : " + e);
        if (System.currentTimeMillis() - o.optLong("maj") > 20 * Calcul.MINUTE) o.put("erreur", site + " ne répond pas pour l'instant.");
    }

    private static Map<String, Double> nombres(JSONObject o) { Map<String, Double> m = new HashMap<>(); if (o != null) for (Iterator<String> i = o.keys(); i.hasNext(); ) { String k = i.next(); m.put(k, o.optDouble(k)); } return m; }

    // ---------- FaucetPay ----------

    private static Map<String, Double> soldes(String cle) throws IOException, JSONException {
        Reseau.Reponse r = Reseau.demander("POST", FAUCETPAY + "balances", "{}", "Authorization", "Bearer " + cle);
        if (r.code == 401 || r.code == 403) return null;
        if (r.code != 200) throw new IOException("Réponse " + r.code);
        JSONObject j = r.json();
        if (!j.optBoolean("success", j.optInt("status", 200) == 200)) return null;
        return Calcul.soldes(Memoire.deplier(j));
    }

    /** Secours si la liste complète n'est pas comprise : une demande par crypto. */
    private static Map<String, Double> unParUn(String cle) throws IOException, JSONException {
        Map<String, Double> m = new TreeMap<>();
        for (String x : CRYPTOS) {
            Reseau.Reponse r = Reseau.demander("POST", FAUCETPAY + "balance", new JSONObject().put("currency", x).toString(), "Authorization", "Bearer " + cle);
            if (r.code != 200) continue;
            Object d = Memoire.deplier(r.json());
            Map<String, Object> range = new HashMap<>();
            range.put(x, d instanceof Map && ((Map<?, ?>) d).get("data") != null ? ((Map<?, ?>) d).get("data") : d);
            m.putAll(Calcul.soldes(range));
        }
        return m;
    }

    private static void faucetpay(Context c, JSONObject l) throws JSONException {
        JSONObject o = partie(l, "faucetpay");
        long t = System.currentTimeMillis();
        o.put("essai", t);
        try {
            String cle = Memoire.cle(c, "faucetpay");
            Map<String, Double> neuf = cle == null ? null : soldes(cle);
            if (neuf == null) { o.put("erreur", "FaucetPay refuse cette clé. Vérifie-la, ou crées-en une nouvelle."); return; }
            if (neuf.isEmpty() && t - o.optLong("detail") > 6 * Calcul.HEURE) { o.put("detail", t); neuf = unParUn(cle); }
            if (neuf.isEmpty() && o.optJSONObject("soldes") != null && o.getJSONObject("soldes").length() > 0) throw new IOException("réponse vide");
            if (o.has("soldes")) {
                List<Calcul.Recu> arrives = Calcul.recus(nombres(o.getJSONObject("soldes")), neuf);
                if (!arrives.isEmpty()) {
                    JSONArray avant = o.optJSONArray("recus"), tous = new JSONArray();
                    for (Calcul.Recu r : arrives) tous.put(new JSONObject().put("t", t).put("coin", r.piece).put("montant", r.montant));
                    for (int i = 0; avant != null && i < avant.length() && tous.length() < RECUS; i++) tous.put(avant.get(i));
                    o.put("recus", tous);
                    String[] a = Calcul.annonce(arrives, nombres(partie(l, "cours").optJSONObject("eur")));
                    Avis.paiement(c, a[0], a[1]);
                }
            }
            o.put("cle", true).put("maj", t).put("soldes", new JSONObject(neuf)).remove("erreur");
        } catch (IOException | JSONException e) { panne(o, "FaucetPay", e); }
    }

    // ---------- Adsterra ----------

    private static void adsterra(Context c, JSONObject l) throws JSONException {
        JSONObject o = partie(l, "adsterra");
        o.put("essai", System.currentTimeMillis());
        try {
            String cle = Memoire.cle(c, "adsterra");
            LocalDate fin = LocalDate.now(ZoneOffset.UTC), debut = o.has("jours") ? fin.minusDays(10) : fin.minusDays(364); // les derniers jours peuvent encore être corrigés
            Reseau.Reponse r = cle == null ? null : Reseau.demander("GET", ADSTERRA + "?start_date=" + debut + "&finish_date=" + fin + "&group_by=date", null, "X-API-Key", cle);
            if (r == null || r.code == 401 || r.code == 403) { o.put("erreur", "Adsterra refuse cette clé. Vérifie-la, ou crées-en une nouvelle."); return; }
            if (r.code != 200) throw new IOException("Réponse " + r.code);
            JSONObject jours = partie(o, "jours");
            for (Map.Entry<String, Double> e : Calcul.revenus(Memoire.deplier(r.json())).entrySet()) jours.put(e.getKey(), e.getValue());
            o.put("cle", true).put("maj", System.currentTimeMillis()).remove("erreur");
        } catch (IOException | JSONException e) { panne(o, "Adsterra", e); }
    }

    // ---------- Les prix, en euros ----------

    private static void cours(JSONObject l, boolean cryptos) throws JSONException {
        JSONObject o = partie(l, "cours"), eur = partie(o, "eur");
        o.put("essai", System.currentTimeMillis());
        try {
            JSONObject r = Reseau.lire("https://api.coinbase.com/v2/exchange-rates?currency=EUR").getJSONObject("data").getJSONObject("rates");
            double dollar = r.optDouble("USD");
            if (dollar > 0) eur.put("USD", 1 / dollar);
            for (String x : CRYPTOS) { double v = r.optDouble(x); if (v > 0) eur.put(x, 1 / v); }
            o.put("maj", System.currentTimeMillis());
            if (!cryptos) return;
            StringBuilder noms = new StringBuilder();
            for (String[] x : AILLEURS) noms.append(noms.length() == 0 ? "" : ",").append(x[0]);
            JSONObject a = Reseau.lire("https://api.coingecko.com/api/v3/simple/price?ids=" + noms + "&vs_currencies=eur");
            for (String[] x : AILLEURS) { double v = a.optJSONObject(x[0]) == null ? 0 : a.getJSONObject(x[0]).optDouble("eur"); if (v > 0) eur.put(x[1], v); }
        } catch (IOException | JSONException e) { Log.w("Fanal", "Prix : " + e); }
    }

    // ---------- Les bots Étrave ----------

    private static void etrave(JSONObject l) throws JSONException {
        JSONObject o = partie(l, "etrave");
        o.put("essai", System.currentTimeMillis());
        try {
            JSONObject r = Reseau.lire(Reseau.SITE + "resume.json");
            for (String k : new String[] {"maj", "total", "capital", "gain", "jour"}) { double v = r.optDouble(k); if (!Double.isNaN(v)) o.put(k, v); }
        } catch (IOException | JSONException e) { Log.w("Fanal", "Étrave : " + e); }
    }
}
