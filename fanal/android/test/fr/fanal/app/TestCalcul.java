package fr.fanal.app;

import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Contrôles sur l'ordinateur : python fanal/android/construire.py --test */
public final class TestCalcul {
    private static int faits, rates;
    private static final ZoneId PARIS = ZoneId.of("Europe/Paris");

    private static void verifier(String quoi, Object attendu, Object obtenu) {
        faits++;
        if (!attendu.equals(obtenu)) { rates++; System.out.println("RATE  " + quoi + "\n   attendu : " + attendu + "\n   obtenu  : " + obtenu); }
    }

    private static long t(int a, int m, int j, int h, int mn) { return ZonedDateTime.of(a, m, j, h, mn, 0, 0, PARIS).toInstant().toEpochMilli(); }
    private static Map<String, Object> d(Object... x) { Map<String, Object> m = new LinkedHashMap<>(); for (int i = 0; i < x.length; i += 2) m.put((String) x[i], x[i + 1]); return m; }
    private static String quand(Calcul.Appel a) { return a == null ? "rien" : a.id + " " + java.time.Instant.ofEpochMilli(a.t).atZone(PARIS).toLocalDateTime(); }

    public static void main(String[] args) {
        int[] tous = {0, 1, 2, 3, 4, 5, 6};
        Calcul.Programme soir = Calcul.programme("soir", "Appel du soir", "19:00", tous), dimanche = Calcul.programme("dim", "Bilan", "18:00", 0), matin = Calcul.programme("matin", "Matin", "07:30", 1, 2, 3, 4, 5);
        List<Calcul.Programme> l = Arrays.asList(soir, dimanche, matin);
        verifier("ce soir", "soir 2027-01-01T19:00", quand(Calcul.prochain(l, t(2027, 1, 1, 12, 0), PARIS)));
        verifier("pile à l'heure, le suivant est après", "dim 2027-01-03T18:00", quand(Calcul.prochain(Arrays.asList(dimanche), t(2027, 1, 1, 12, 0), PARIS)));
        verifier("juste après l'appel", "soir 2027-01-02T19:00", quand(Calcul.prochain(l, t(2027, 1, 1, 19, 0), PARIS)));
        verifier("dimanche, deux appels", "dim 2027-01-03T18:00", quand(Calcul.prochain(l, t(2027, 1, 3, 9, 0), PARIS)));
        verifier("lundi matin", "matin 2027-01-04T07:30", quand(Calcul.prochain(l, t(2027, 1, 3, 19, 0), PARIS)));
        verifier("une seule fois par semaine, le jour même après l'heure", "dim 2027-01-10T18:00", quand(Calcul.prochain(Arrays.asList(dimanche), t(2027, 1, 3, 18, 0), PARIS)));
        verifier("deux appels à la même minute : le plus rare", "bilan 2027-01-03T19:00", quand(Calcul.prochain(Arrays.asList(soir, Calcul.programme("bilan", "", "19:00", 0), Calcul.programme("week-end", "", "19:00", 0, 6)), t(2027, 1, 3, 9, 0), PARIS)));
        verifier("aucun jour choisi", "rien", quand(Calcul.prochain(Arrays.asList(Calcul.programme("x", "", "10:00")), t(2027, 1, 1, 12, 0), PARIS)));
        verifier("aucun appel", "rien", quand(Calcul.prochain(Collections.emptyList(), t(2027, 1, 1, 12, 0), PARIS)));
        verifier("heure impossible", true, Calcul.programme("x", "", "25:00", 1) == null && Calcul.programme("x", "", "7:30", 1) == null && Calcul.programme("x", "", null, 1) == null);
        verifier("passage à l'heure d'été : toujours 19 h", "soir 2027-03-28T19:00", quand(Calcul.prochain(Arrays.asList(soir), t(2027, 3, 27, 19, 0), PARIS)));
        verifier("23 heures d'écart ce jour-là", 23 * Calcul.HEURE, Calcul.prochain(Arrays.asList(soir), t(2027, 3, 27, 19, 0), PARIS).t - t(2027, 3, 27, 19, 0));
        verifier("retour à l'heure d'hiver", 25 * Calcul.HEURE, Calcul.prochain(Arrays.asList(soir), t(2027, 10, 30, 19, 0), PARIS).t - t(2027, 10, 30, 19, 0));
        verifier("un appel repoussé passe devant", "a", Calcul.premier(new Calcul.Appel("b", 20, 0), new Calcul.Appel("a", 10, 1)).id);
        verifier("rien de repoussé", "b", Calcul.premier(new Calcul.Appel("b", 20, 0), null).id);
        verifier("rattrapage dans les deux heures", true, Calcul.rattrapable(t(2027, 1, 1, 19, 0), t(2027, 1, 1, 20, 30)));
        verifier("trop tard pour rattraper", false, Calcul.rattrapable(t(2027, 1, 1, 19, 0), t(2027, 1, 1, 21, 30)));
        verifier("pas encore l'heure", false, Calcul.rattrapable(t(2027, 1, 1, 19, 0), t(2027, 1, 1, 18, 0)));

        // FaucetPay : la forme exacte n'est pas documentée, toutes celles-ci doivent être comprises
        Map<String, Double> bon = new HashMap<>(); bon.put("BTC", 0.000499); bon.put("DOGE", 412.5);
        verifier("liste, satoshis et cryptos", bon, new HashMap<>(Calcul.soldes(d("success", true, "data", Arrays.asList(d("currency", "BTC", "balance", 49900, "balance_bitcoin", 0.000499), d("currency", "DOGE", "balance", 41250000000L, "balance_bitcoin", "412.50000000"))))));
        verifier("liste, satoshis seuls", bon, new HashMap<>(Calcul.soldes(d("data", d("balances", Arrays.asList(d("coin", "btc", "balance", 49900), d("coin", "doge", "balance", "41250000000")))))));
        verifier("dictionnaire de fiches", bon, new HashMap<>(Calcul.soldes(d("data", d("BTC", d("balance", 49900), "DOGE", d("balance", 41250000000L))))));
        verifier("dictionnaire de nombres", bon, new HashMap<>(Calcul.soldes(d("data", d("BTC", 49900, "DOGE", "412.5")))));
        verifier("réponse d'erreur", true, Calcul.soldes(d("success", false, "message", "Invalid", "data", null)).isEmpty());
        verifier("n'importe quoi", true, Calcul.soldes("bonjour").isEmpty() && Calcul.soldes(null).isEmpty());
        Map<String, Double> apres = new HashMap<>(bon); apres.put("DOGE", 415.7); apres.put("TRX", 1.1); apres.put("BTC", 0.0001);
        List<Calcul.Recu> r = Calcul.recus(bon, apres);
        r.sort((a, b) -> a.piece.compareTo(b.piece));
        verifier("reçu : le DOGE monte, le TRX est nouveau, le BTC baisse", "DOGE 3,2 TRX 1,1", r.get(0).piece + " " + Calcul.pieces(r.get(0).montant) + " " + r.get(1).piece + " " + Calcul.pieces(r.get(1).montant));
        verifier("rien de neuf", true, Calcul.recus(bon, bon).isEmpty());
        Map<String, Double> cours = new HashMap<>(); cours.put("DOGE", 0.0438); cours.put("TRX", 0.2715);
        String[] a = Calcul.annonce(r, cours);
        verifier("annonce", "2 paiements reçus / 3,2 DOGE, 1,1 TRX, environ 0,44 €", a[0] + " / " + a[1].replace('\u00a0', ' '));
        verifier("annonce d'un tout petit paiement", "Paiement reçu / 0,00000012 BTC, moins d'un centime", String.join(" / ", Calcul.annonce(Arrays.asList(new Calcul.Recu("BTC", 0.00000012)), Collections.singletonMap("BTC", 46576.0))));
        verifier("prix inconnu", "Paiement reçu / 5 FEY", String.join(" / ", Calcul.annonce(Arrays.asList(new Calcul.Recu("FEY", 5)), cours)));

        Map<String, Double> rev = new HashMap<>(); rev.put("2026-12-30", 0.53); rev.put("2026-12-31", 0.12);
        verifier("Adsterra", rev, new HashMap<>(Calcul.revenus(d("items", Arrays.asList(d("date", "2026-12-30", "impression", 120, "revenue", 0.53), d("date", "2026-12-31", "revenue", "0.12")), "dbLastUpdateTime", "x"))));
        verifier("Adsterra, erreur", true, Calcul.revenus(d("message", "Invalid token provided")).isEmpty());
        System.out.println(faits - rates + " contrôles réussis sur " + faits);
        if (rates > 0) System.exit(1);
    }
}
