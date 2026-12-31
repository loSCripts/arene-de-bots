package fr.arene.bots;

import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TimeZone;

/** Tests du calcul et des alertes, sur le PC : python android/construire.py --test */
public final class TestCalcul {
    private static final long H = 3_600_000, LUNDI = 1_799_073_000_000L; // lundi 4 janvier 2027, 15 h 30 à Paris : la bourse ouvre
    private static int faits, rates;

    private static void verifier(String quoi, Object attendu, Object obtenu) {
        faits++;
        if (!attendu.equals(obtenu)) { rates++; System.out.println("RATE  " + quoi + "\n   attendu : " + attendu + "\n   obtenu  : " + obtenu); }
    }

    private static Calcul.Bot bot(String nom, double qte, double argent) {
        Calcul.Bot b = new Calcul.Bot(nom);
        b.argent = argent; b.valeurs = new double[] {1000, 1000};
        b.positions.add(new Calcul.Position("SPY", qte));
        return b;
    }

    /** Trois bots à 1 000 $, l'action vaut 100 $ : 5, 10 et 15 actions, donc la moitié placée, tout, ou un emprunt en plus. */
    private static Calcul.Partie partie() {
        Calcul.Partie p = new Calcul.Partie();
        p.debut = "2026-12-31"; p.capital = 1000; p.t = new long[] {LUNDI - 113 * H, LUNDI - 90 * H};
        p.seances = new long[][] {{LUNDI, LUNDI + 6 * H + H / 2}, {LUNDI + 24 * H, LUNDI + 30 * H + H / 2}};
        p.prix.put("SPY", new double[] {100, 100}); p.noms.put("SPY", "S&P 500"); p.noms.put("XLE", "Énergie");
        p.bots.add(bot("ancre-prudent", 5, 500)); p.bots.add(bot("ancre-equilibre", 10, 0)); p.bots.add(bot("courant-offensif", 15, -500));
        return p;
    }

    private static Map<String, double[]> a(double prix) { return a(prix, 100); }
    private static Map<String, double[]> a(double prix, double veille) { Map<String, double[]> m = new HashMap<>(); m.put("SPY", new double[] {prix, veille}); return m; }

    private static String gains(Calcul.Partie p, Map<String, double[]> cours, long ici) {
        StringBuilder s = new StringBuilder();
        for (Calcul.Vue v : Calcul.vues(p, cours, ici)) s.append(s.length() > 0 ? " " : "").append(v.niveau).append(' ').append(Math.round(v.gain * 100) / 100.0);
        return s.toString();
    }

    private static List<Calcul.Evenement> voir(Calcul.Partie p, double prix, Map<String, String> m, String sensibilite) { return Calcul.evenements(p, Calcul.vues(p, a(prix), LUNDI + H), m, sensibilite); }
    private static String titres(List<Calcul.Evenement> l) { StringBuilder s = new StringBuilder(); for (Calcul.Evenement e : l) s.append(s.length() > 0 ? " | " : "").append(e.titre); return propre(s.toString()); }
    private static String propre(String s) { return s.replace('\u00a0', ' ').replace('\u202f', ' '); }

    public static void main(String[] args) {
        TimeZone.setDefault(TimeZone.getTimeZone("Europe/Paris"));
        Calcul.Partie p = partie();
        // L'argent
        verifier("les trois niveaux, dans l'ordre", "prudent 25.0 equilibre 50.0 offensif 75.0", gains(p, a(105), LUNDI + H));
        verifier("prix absurde ignoré", "prudent 0.0 equilibre 0.0 offensif 0.0", gains(p, a(1), LUNDI + H));
        verifier("prix absent ignoré", "prudent 0.0 equilibre 0.0 offensif 0.0", gains(p, new HashMap<>(), LUNDI + H));
        verifier("action divisée en deux : rien de perdu", "prudent 10.0 equilibre 20.0 offensif 30.0", gains(p, a(51, 50), LUNDI + H));
        verifier("bourse fermée : compte officiel", "prudent 0.0 equilibre 0.0 offensif 0.0", gains(p, a(105), LUNDI - 1));
        verifier("la courbe finit sur l'instant présent", 50.0, Calcul.vues(p, a(105), LUNDI + H).get(1).courbe[2]);
        // Les horaires
        verifier("avant l'ouverture", "false " + LUNDI, Calcul.ouverte(p, LUNDI - 1) + " " + Calcul.prochaine(p, LUNDI - 1));
        verifier("pendant la séance", "true " + (LUNDI + 24 * H), Calcul.ouverte(p, LUNDI) + " " + Calcul.prochaine(p, LUNDI));
        verifier("après, tant que les bots n'ont pas compté", "false true", Calcul.ouverte(p, LUNDI + 7 * H) + " " + (Calcul.seance(p, LUNDI + 7 * H) != null));
        p.t = new long[] {LUNDI - 90 * H, LUNDI + 6 * H + H / 2};
        verifier("après, quand ils ont compté", true, Calcul.seance(p, LUNDI + 7 * H) == null);
        p = partie();
        verifier("les prix sont lus toutes les 5 secondes, 20 sur le forfait", "5000 20000", Calcul.attente(p, LUNDI, false) + " " + Calcul.attente(p, LUNDI, true));
        verifier("bourse fermée : au calme, mais présent à l'ouverture", "300000 62000", Calcul.attente(p, LUNDI - 5 * H, false) + " " + Calcul.attente(p, LUNDI - 60_000, false));
        verifier("écran éteint", "2 10 180 12 15", Calcul.sommeil(p, LUNDI, true) / 60_000 + " " + Calcul.sommeil(p, LUNDI, false) / 60_000 + " " + Calcul.sommeil(p, LUNDI - 60 * H, true) / 60_000 + " " + Calcul.sommeil(p, LUNDI - 600_000, true) / 60_000 + " " + Calcul.sommeil(p, LUNDI + 7 * H, true) / 60_000);
        verifier("les mots du calendrier", "à 15:30, demain à 15:30, lundi à 15:30, le 4 janvier à 15:30", Calcul.bientot(LUNDI, LUNDI - H) + ", " + Calcul.bientot(LUNDI, LUNDI - 24 * H) + ", " + Calcul.bientot(LUNDI, LUNDI - 89 * H) + ", " + Calcul.bientot(LUNDI, LUNDI - 240 * H));
        // Les mots
        verifier("gain", "+1 234,50 $", propre(Calcul.ecart(1234.5)));
        verifier("perte", "\u22120,97 %", propre(Calcul.pourcent(-0.97)));
        verifier("zéro sans signe", "0,00 $", propre(Calcul.ecart(-0.001)));

        // Les alertes
        Map<String, String> m = Calcul.relire("partie\t1798731029000/3\ncrypto:total\t-12\n"); // la mémoire de l'ancienne version
        verifier("premier regard : silence", "", titres(voir(p, 100, m, "normal")));
        verifier("rien ne bouge : silence", "", titres(voir(p, 100, m, "normal")));
        List<Calcul.Evenement> l = voir(p, 98, m, "normal");
        verifier("les trois niveaux ensemble : une seule phrase", "Tes 3 niveaux passent en perte | Ancre (Équilibré) perd 20,00 $ | Courant (Offensif) perd 30,00 $", titres(l));
        verifier("et le total de chacun dessous", "Total : Prudent \u221210,00 $, Équilibré \u221220,00 $, Offensif \u221230,00 $.", propre(l.get(0).texte));
        verifier("chaque alerte ouvre le bon écran", "accueil bot/courant-offensif", l.get(0).route + " " + l.get(2).route);
        verifier("même prix : pas de répétition", "", titres(voir(p, 98, m, "normal")));
        m = Calcul.relire(Calcul.ecrire(m)); // la mémoire survit à un redémarrage
        verifier("la baisse continue", "Ça baisse : \u221230,00 $ | Ancre (Prudent) perd 15,00 $ | Courant (Offensif) perd 15,00 $", titres(voir(p, 97, m, "normal")));
        verifier("un niveau seul : son nom, et « encore »", "Offensif : encore \u22126,00 $", titres(voir(p, 96.6, new LinkedHashMap<>(m), "normal")));
        l = voir(p, 96.6, new LinkedHashMap<>(m), "normal");
        verifier("il ouvre son niveau", "niveau/offensif Total : \u221251,00 $ (\u22125,10 %).", l.get(0).route + " " + propre(l.get(0).texte));
        verifier("deux niveaux sur trois", "Ça baisse : \u221212,50 $", propre(voir(p, 96.5, new LinkedHashMap<>(m), "normal").get(0).titre));
        verifier("remontée", "Ça monte : +60,00 $ | Courant (Offensif) gagne 30,00 $", titres(voir(p, 99, m, "normal")));
        Map<String, String> seul = new LinkedHashMap<>(m); seul.put("prudent:total", "0"); seul.put("equilibre:total", "0");
        verifier("de la perte au gain, d'un coup : jamais « encore »", "Offensif : +15,30 $", propre(voir(p, 100.02, seul, "normal").get(0).titre));
        voir(p, 99.6, m, "vif");
        verifier("autour de zéro : silence", "", titres(voir(p, 100.02, m, "calme")));
        p.ordres.add(new Calcul.Ordre("2027-01-04", "SPY", true)); p.ordres.add(new Calcul.Ordre("2027-01-04", "SPY", true)); p.ordres.add(new Calcul.Ordre("2027-01-04", "XLE", false));
        l = voir(p, 99, m, "calme");
        verifier("nouveaux ordres", "Tes bots ont passé 3 ordres", titres(l)); verifier("détail des ordres", "Achats : S&P 500. Ventes : Énergie.", l.get(0).texte);
        verifier("ordres annoncés une seule fois", "", titres(voir(p, 99, m, "calme")));
        for (String x : "A B C D E F G".split(" ")) p.ordres.add(new Calcul.Ordre("2027-01-05", x, true));
        verifier("beaucoup d'ordres", "Achats : A, B, C, D, E et 2 autres.", voir(p, 99, m, "calme").get(0).texte);
        p.t = new long[] {LUNDI - 113 * H, LUNDI - 90 * H, LUNDI + 6 * H + H / 2};
        for (Calcul.Bot b : p.bots) b.valeurs = new double[] {1000, 1000, 990};
        l = Calcul.evenements(p, Calcul.vues(p, a(99), LUNDI + 7 * H), m, "calme");
        verifier("bilan du soir", "Bilan du jour : \u221230,00 $", titres(l)); verifier("détail du bilan", "Prudent : \u221210,00 $, Équilibré : \u221210,00 $, Offensif : \u221210,00 $.", propre(l.get(0).texte));
        p = partie(); p.debut = "2027-12-31";
        verifier("nouvelle partie : silence", "", titres(voir(p, 105, m, "vif")));
        p.bots.add(bot("equipage-equilibre", 0, 1030)); m.clear(); voir(p, 100, m, "normal");
        verifier("changement de tête", "Ça monte : +300,00 $ | Ancre (Équilibré) gagne 100,00 $ | Ancre (Équilibré) prend la tête", titres(voir(p, 110, m, "normal")).replaceAll("Ancre \\(Prudent\\)[^|]*\\| |Courant[^|]*\\| ", ""));
        System.out.println(faits - rates + " contrôles réussis sur " + faits);
        if (rates > 0) System.exit(1);
    }
}
