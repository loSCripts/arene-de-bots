package fr.arene.bots;

import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Tests du calcul et des alertes, sur le PC : python android/construire.py --test */
public final class TestCalcul {
    private static int faits, rates;

    private static void verifier(String quoi, Object attendu, Object obtenu) {
        faits++;
        if (!attendu.equals(obtenu)) { rates++; System.out.println("RATE  " + quoi + "\n   attendu : " + attendu + "\n   obtenu  : " + obtenu); }
    }

    private static Calcul.Bot bot(String cerveau, String profil, double qte, double coupure) {
        Calcul.Bot b = new Calcul.Bot();
        b.nom = cerveau + "_" + profil; b.cerveau = cerveau; b.profil = profil; b.capital = b.valeur = b.especes = 1000; b.valeurs = new double[] {1000, 1000};
        Calcul.Position p = new Calcul.Position();
        p.actif = "BTC"; p.entree = p.connu = 100; p.qte = qte; p.coupure = coupure;
        b.positions.add(p);
        return b;
    }

    private static Calcul.Bot dans(String panier, Calcul.Bot b) { b.panier = panier; b.nom += "_" + panier; return b; }

    private static Calcul.Partie partie() {
        Calcul.Partie p = new Calcul.Partie();
        p.debut = 1; p.enCours = true; p.actifs.add("BTC");
        p.bots.add(bot("copie", "agressif", 10, 90)); p.bots.add(bot("regles", "prudent", -2, 110)); p.bots.add(bot("tranquille", "prudent", 50, Double.NaN));
        return p;
    }

    private static Map<String, Double> a(double prix) { Map<String, Double> m = new HashMap<>(); m.put("BTC", prix); return m; }

    private static String titres(List<Calcul.Evenement> l) { StringBuilder s = new StringBuilder(); for (Calcul.Evenement e : l) s.append(s.length() > 0 ? " | " : "").append(e.titre); return s.toString().replace('\u00a0', ' '); }

    public static void main(String[] args) {
        Calcul.Partie p = partie();
        // L'argent
        verifier("hausse : +10 x 5 et -2 x 5", 40.0, Calcul.vues(p, a(105)).get(0).gain);
        verifier("coupure de perte respectée", -100.0, Calcul.vues(p, a(80)).get(0).rangs.get(1).gain);
        verifier("prix absurde ignoré", 0.0, Calcul.vues(p, a(1)).get(0).gain);
        verifier("prix absent ignoré", 0.0, Calcul.vues(p, new HashMap<>()).get(0).gain);
        verifier("le témoin ne compte pas", 2000.0, Calcul.vues(p, a(105)).get(0).capital);
        verifier("le meilleur est en tête", "copie_agressif", Calcul.vues(p, a(105)).get(0).rangs.get(0).bot.nom);
        verifier("la courbe finit sur l'instant présent", 40.0, Calcul.vues(p, a(105)).get(0).courbe[2]);
        p.enCours = false;
        verifier("partie finie : valeur officielle", 0.0, Calcul.vues(p, a(105)).get(0).gain);

        // Les mots
        verifier("gain", "+1 234,50 $", Calcul.ecart(1234.5).replace('\u00a0', ' ').replace('\u202f', ' '));
        verifier("perte", "\u22120,97 %", Calcul.pourcent(-0.97).replace('\u00a0', ' '));
        verifier("zéro sans signe", "0,00 $", Calcul.ecart(-0.001).replace('\u00a0', ' '));

        // Les alertes
        p = partie();
        Map<String, String> m = new LinkedHashMap<>();
        verifier("premier regard : silence", "", titres(Calcul.evenements(p, Calcul.vues(p, a(100)), m, "normal")));
        verifier("rien ne bouge : silence", "", titres(Calcul.evenements(p, Calcul.vues(p, a(100)), m, "normal")));
        verifier("perte", "Tu passes en perte | Copie agressif perd 20,00 $ | Règles prudent prend la tête", titres(Calcul.evenements(p, Calcul.vues(p, a(98)), m, "normal")));
        verifier("même prix : pas de répétition", "", titres(Calcul.evenements(p, Calcul.vues(p, a(98)), m, "normal")));
        verifier("encore une perte", "Tu perds encore 16,00 $ | Copie agressif perd 20,00 $", titres(Calcul.evenements(p, Calcul.vues(p, a(96)), m, "normal")));
        m = Calcul.relire(Calcul.ecrire(m)); // la mémoire survit à un redémarrage
        verifier("remontée", "Tu remontes de 16,00 $ | Copie agressif gagne 20,00 $", titres(Calcul.evenements(p, Calcul.vues(p, a(98)), m, "normal")));
        verifier("autour de zéro : silence", "", titres(Calcul.evenements(p, Calcul.vues(p, a(100.1)), m, "calme")));
        verifier("retour en gain", "Tu passes en gain | Copie agressif gagne 40,00 $ | Copie agressif prend la tête", titres(Calcul.evenements(p, Calcul.vues(p, a(102)), m, "normal")));
        Calcul.Ordre o = new Calcul.Ordre(); o.t = 5; o.bot = "copie_agressif"; o.actif = "xyz:NVDA"; o.sens = "achat"; p.ordres.add(o);
        List<Calcul.Evenement> l = Calcul.evenements(p, Calcul.vues(p, a(102)), m, "normal");
        verifier("nouvel ordre", "Un de tes bots a passé un ordre", titres(l)); verifier("détail de l'ordre", "Achats : Nvidia.", l.get(0).texte);
        p.bots.get(0).arret = true;
        verifier("bot arrêté", "Copie agressif s'est arrêté", titres(Calcul.evenements(p, Calcul.vues(p, a(102)), m, "normal")));
        p.enCours = false;
        l = Calcul.evenements(p, Calcul.vues(p, a(102)), m, "normal");
        verifier("fin de partie", "La partie est finie", l.get(0).titre); verifier("fin annoncée une seule fois", "", titres(Calcul.evenements(p, Calcul.vues(p, a(102)), m, "normal")));
        p = partie(); p.debut = 2;
        verifier("nouvelle partie : silence", "", titres(Calcul.evenements(p, Calcul.vues(p, a(105)), m, "vif")));

        // Les trois parties séparées
        p = partie();
        p.bots.add(dans("crypto", bot("copie", "agressif", 10, 50))); p.bots.add(dans("actions", bot("copie", "agressif", -10, 200)));
        List<Calcul.Vue> v = Calcul.vues(p, a(110));
        verifier("trois parties, toujours dans le même ordre", "crypto actions mixte", v.get(0).panier + " " + v.get(1).panier + " " + v.get(2).panier);
        verifier("les gains ne se mélangent pas", "100.0 -100.0 80.0", v.get(0).gain + " " + v.get(1).gain + " " + v.get(2).gain);
        verifier("le capital non plus", 1000.0, v.get(0).capital);
        m = new LinkedHashMap<>();
        verifier("trois parties : silence au premier regard", "", titres(Calcul.evenements(p, Calcul.vues(p, a(100)), m, "normal")));
        l = Calcul.evenements(p, Calcul.vues(p, a(102)), m, "normal");
        verifier("chaque alerte dit sa partie", "Actions : tu passes en perte | Crypto : tu gagnes encore 20,00 $ | Mélange : tu gagnes encore 16,00 $ | Copie agressif (Crypto) gagne 20,00 $ | Copie agressif (Actions) perd 20,00 $ | Copie agressif (Mélange) gagne 20,00 $", titres(l));
        verifier("elle ouvre la bonne partie", "partie/actions", l.get(0).route); verifier("ou le bon bot", "bot/copie_agressif_crypto", l.get(3).route);
        verifier("trois parties : pas de répétition", "", titres(Calcul.evenements(p, Calcul.vues(p, a(102)), m, "normal")));
        p.enCours = false; for (Calcul.Bot b : p.bots) b.valeur = b.capital + 1;
        verifier("fin : un total par partie", "Crypto : +1,00 $, Actions : +1,00 $, Mélange : +2,00 $.", Calcul.evenements(p, Calcul.vues(p, a(102)), m, "normal").get(0).texte.replace('\u00a0', ' '));
        System.out.println(faits - rates + " contrôles réussis sur " + faits);
        if (rates > 0) System.exit(1);
    }
}
