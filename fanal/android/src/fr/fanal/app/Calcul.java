package fr.fanal.app;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

/** Les calculs purs : quand sonner, et ce qui est arrivé sur les comptes. Contrôlés sur l'ordinateur : python fanal/android/construire.py --test */
final class Calcul {
    static final long MINUTE = 60_000, HEURE = 60 * MINUTE;
    private static final Set<String> PIECES = new HashSet<>(Arrays.asList("BTC", "ETH", "USDT", "LTC", "DOGE", "BCH", "DASH", "DGB", "TRX", "ZEC", "SOL", "BNB", "FEY", "USDC", "TON", "XMR", "POL", "MATIC", "XRP", "ADA", "PEPE", "SHIB", "XLM"));

    private Calcul() {}

    // ---------- Les appels ----------

    static final class Programme { String id, nom; int heure, minute; final boolean[] jours = new boolean[7]; } // 0 = dimanche, comme dans les écrans

    static final class Appel {
        final String id; final long t; final int essai;
        Appel(String id, long t, int essai) { this.id = id; this.t = t; this.essai = essai; }
    }

    static Programme programme(String id, String nom, String heure, int... jours) {
        if (id == null || heure == null || !heure.matches("([01]\\d|2[0-3]):[0-5]\\d")) return null;
        Programme p = new Programme();
        p.id = id; p.nom = nom; p.heure = Integer.parseInt(heure.substring(0, 2)); p.minute = Integer.parseInt(heure.substring(3));
        for (int j : jours) if (j >= 0 && j < 7) p.jours[j] = true;
        return p;
    }

    /** Le prochain appel prévu, strictement après `t`. */
    static Appel prochain(List<Programme> l, long t, ZoneId z) {
        ZonedDateTime d = Instant.ofEpochMilli(t).atZone(z);
        Appel mieux = null;
        int rare = 8; // deux programmes à la même minute : celui qui a le moins de jours gagne, il a été choisi exprès
        for (Programme p : l) for (int k = 0; k <= 7; k++) {
            LocalDate j = d.toLocalDate().plusDays(k);
            if (!p.jours[j.getDayOfWeek().getValue() % 7]) continue;
            long q = j.atTime(p.heure, p.minute).atZone(z).toInstant().toEpochMilli();
            if (q <= t) continue;
            int n = 0;
            for (boolean x : p.jours) if (x) n++;
            if (mieux == null || q < mieux.t || q == mieux.t && n < rare) { mieux = new Appel(p.id, q, 0); rare = n; }
            break;
        }
        return mieux;
    }

    static Appel premier(Appel a, Appel b) { return a == null ? b : b == null || a.t <= b.t ? a : b; }

    /** Téléphone éteint à l'heure de l'appel : on appelle quand même s'il se rallume dans les deux heures. */
    static boolean rattrapable(long prevu, long maintenant) { return prevu > 0 && maintenant > prevu && maintenant - prevu < 2 * HEURE; }

    // ---------- Les comptes ----------

    static final class Recu {
        final String piece; final double montant;
        Recu(String p, double m) { piece = p; montant = m; }
    }

    /** Retrouve les soldes dans la réponse de FaucetPay, que ce soit une liste ou un dictionnaire de cryptos. */
    static Map<String, Double> soldes(Object o) { Map<String, Double> m = new TreeMap<>(); fouiller(o, null, m); return m; }

    private static void fouiller(Object o, String cle, Map<String, Double> m) {
        if (o instanceof List) { for (Object x : (List<?>) o) fouiller(x, null, m); return; }
        if (!(o instanceof Map)) return;
        Map<?, ?> d = (Map<?, ?>) o;
        String piece = null;
        for (String k : new String[] {"currency", "coin", "symbol", "acronym", "ticker", "code"}) {
            Object v = d.get(k);
            if (v instanceof String && ((String) v).matches("[A-Za-z0-9]{2,8}")) { piece = ((String) v).toUpperCase(Locale.ROOT); break; }
        }
        if (piece == null && cle != null && PIECES.contains(cle.toUpperCase(Locale.ROOT))) piece = cle.toUpperCase(Locale.ROOT);
        Double q = piece == null ? null : quantite(d);
        if (q != null) { m.put(piece, q); return; }
        for (Map.Entry<?, ?> e : d.entrySet()) {
            String k = String.valueOf(e.getKey());
            Double v = PIECES.contains(k.toUpperCase(Locale.ROOT)) ? enPieces(e.getValue()) : null;
            if (v != null) m.put(k.toUpperCase(Locale.ROOT), v); else fouiller(e.getValue(), k, m);
        }
    }

    private static Double quantite(Map<?, ?> d) {
        for (String k : new String[] {"balance_bitcoin", "balance_coin", "balance_decimal", "balance_formatted", "formatted_balance"}) { Double v = nombre(d.get(k)); if (v != null) return v; }
        for (String k : new String[] {"balance", "available_balance", "available", "amount"}) { Double v = enPieces(d.get(k)); if (v != null) return v; }
        return null;
    }

    /** FaucetPay compte en satoshis : un nombre entier vaut cent millions de fois moins ; un nombre à virgule est déjà en cryptos. */
    static Double enPieces(Object o) {
        Double v = nombre(o);
        if (v == null) return null;
        boolean entier = o instanceof Integer || o instanceof Long || o instanceof String && !((String) o).contains(".");
        return entier ? v / 1e8 : v;
    }

    static Double nombre(Object o) {
        if (o instanceof Number) return ((Number) o).doubleValue();
        if (o instanceof String && ((String) o).trim().matches("-?\\d+(\\.\\d+)?([eE][-+]?\\d+)?")) return Double.valueOf(((String) o).trim());
        return null;
    }

    /** Ce qui est arrivé entre deux lectures : une crypto dont le solde a monté. */
    static List<Recu> recus(Map<String, Double> avant, Map<String, Double> apres) {
        List<Recu> l = new ArrayList<>();
        for (Map.Entry<String, Double> e : apres.entrySet()) {
            Double a = avant.get(e.getKey());
            double d = Math.rint((e.getValue() - (a == null ? 0 : a)) * 1e8) / 1e8;
            if (d >= 1e-8) l.add(new Recu(e.getKey(), d));
        }
        return l;
    }

    /** Les revenus de chaque jour dans la réponse d'Adsterra, en dollars. */
    static Map<String, Double> revenus(Object o) {
        Map<String, Double> m = new TreeMap<>();
        Object l = o instanceof Map ? ((Map<?, ?>) o).get("items") : o;
        if (l instanceof List) for (Object x : (List<?>) l) {
            if (!(x instanceof Map)) continue;
            Object j = ((Map<?, ?>) x).get("date");
            Double r = nombre(((Map<?, ?>) x).get("revenue"));
            if (j instanceof String && ((String) j).matches("\\d{4}-\\d{2}-\\d{2}.*") && r != null) m.merge(((String) j).substring(0, 10), r, Double::sum);
        }
        return m;
    }

    // ---------- Les mots ----------

    static String pieces(double n) {
        String s = String.format(Locale.ROOT, "%.8f", n).replaceAll("0+$", "").replaceAll("\\.$", "");
        return s.replace('.', ',');
    }

    static String euros(double n) { return n > 0 && n < 0.01 ? "moins d'un centime" : String.format(Locale.FRANCE, "%.2f\u00a0€", n); }

    /** Le titre et le texte de la notification de paiement. */
    static String[] annonce(List<Recu> l, Map<String, Double> cours) {
        StringBuilder s = new StringBuilder();
        double total = 0; boolean connu = true;
        for (Recu r : l) {
            s.append(s.length() == 0 ? "" : ", ").append(pieces(r.montant)).append(' ').append(r.piece);
            Double c = cours.get(r.piece);
            if (c == null) connu = false; else total += r.montant * c;
        }
        return new String[] {l.size() > 1 ? l.size() + " paiements reçus" : "Paiement reçu", s + (connu ? ", " + (total < 0.01 ? "" : "environ ") + euros(total) : "")};
    }
}
