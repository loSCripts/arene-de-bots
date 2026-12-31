package fr.arene.bots;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** Le calcul des gains et le choix des alertes. Rien d'Android ici : ce fichier se teste sur le PC. */
final class Calcul {
    private Calcul() {}

    static final class Position {
        String actif;
        double entree, connu, coupure = Double.NaN, qte;
    }

    static final class Bot {
        String nom, cerveau, profil, panier = "mixte";
        double capital, valeur, especes;
        boolean arret;
        final List<Position> positions = new ArrayList<>();
        double[] valeurs = {};

        boolean temoin() { return "tranquille".equals(cerveau); }
    }

    static final class Ordre {
        long t;
        String bot, actif, sens;
    }

    static final class Partie {
        long debut, passage;
        boolean enCours;
        final List<Bot> bots = new ArrayList<>();
        final List<Ordre> ordres = new ArrayList<>();
        final Set<String> actifs = new LinkedHashSet<>();
    }

    static final class Rang {
        final Bot bot;
        final double gain, part;
        Rang(Bot b, double valeur) { bot = b; gain = valeur - b.capital; part = 100 * gain / b.capital; }
    }

    /** Une photo de l'instant pour une partie (Crypto, Actions ou Mélange) : le total, le classement et la courbe. */
    static final class Vue {
        String panier;
        double capital, gain, part;
        int gagnants;
        final List<Rang> rangs = new ArrayList<>();
        double[] courbe = {};
    }

    static final class Evenement {
        final String titre, texte, route;
        final int sens;
        final boolean urgent;
        Evenement(String titre, String texte, String route, int sens, boolean urgent) {
            this.titre = titre; this.texte = texte; this.route = route; this.sens = sens; this.urgent = urgent;
        }
    }

    // ---------- L'argent, avec les prix du moment ----------

    /** Le prix du marché, arrêté à la coupure de perte. Un prix absent ou absurde est ignoré. */
    static double prix(Position p, Map<String, Double> cours) {
        Double x = cours.get(p.actif);
        if (x == null || !(x > 0) || Math.abs(x / p.connu - 1) > 0.4) return p.connu;
        if (Double.isNaN(p.coupure)) return x;
        return p.qte > 0 ? Math.max(x, p.coupure) : Math.min(x, p.coupure);
    }

    static double valeur(Bot b, Map<String, Double> cours, boolean enCours) {
        if (!enCours || b.positions.isEmpty()) return b.valeur;
        double v = b.especes;
        for (Position p : b.positions) v += p.qte * (prix(p, cours) - p.entree);
        return v;
    }

    /** Les trois parties séparées, toujours dans le même ordre. */
    static List<Vue> vues(Partie p, Map<String, Double> cours) {
        List<Vue> l = new ArrayList<>();
        for (String panier : Arrays.asList("crypto", "actions", "mixte")) {
            Vue v = vue(p, cours, panier);
            if (!v.rangs.isEmpty()) l.add(v);
        }
        return l;
    }

    static double somme(List<Vue> vues) {
        double x = 0;
        for (Vue v : vues) x += v.gain;
        return x;
    }

    static Vue vue(Partie p, Map<String, Double> cours, String panier) {
        Vue v = new Vue();
        v.panier = panier;
        int n = Integer.MAX_VALUE;
        for (Bot b : p.bots) {
            if (b.temoin() || !panier.equals(b.panier)) continue;
            Rang r = new Rang(b, valeur(b, cours, p.enCours));
            v.rangs.add(r);
            v.capital += b.capital;
            v.gain += r.gain;
            if (r.gain >= 0.005) v.gagnants++;
            n = Math.min(n, b.valeurs.length);
        }
        if (v.rangs.isEmpty()) return v;
        Collections.sort(v.rangs, (a, b) -> Double.compare(b.part, a.part));
        v.part = 100 * v.gain / v.capital;
        v.courbe = new double[n + 1];
        for (int i = 0; i < n; i++) for (Rang r : v.rangs) v.courbe[i] += r.bot.valeurs[i] - r.bot.capital;
        v.courbe[n] = v.gain;
        return v;
    }

    // ---------- Les alertes ----------

    /** Part du capital qui doit bouger pour prévenir : { total, un bot }. Les mêmes valeurs sont dans appli/app.js. */
    static double[] seuils(String sensibilite) {
        if ("calme".equals(sensibilite)) return new double[] {0.01, 0.03};
        if ("vif".equals(sensibilite)) return new double[] {0.002, 0.007};
        return new double[] {0.005, 0.015};
    }

    /**
     * Compare les photos à la mémoire et dit ce qui mérite une alerte, le plus important d'abord. Chaque partie a sa propre mémoire.
     * La mémoire retient le niveau de la dernière alerte : on prévient quand on s'en éloigne assez, jamais deux fois pour la même chose.
     */
    static List<Evenement> evenements(Partie p, List<Vue> vues, Map<String, String> m, String sensibilite) {
        List<Evenement> l = new ArrayList<>(), arrets = new ArrayList<>(), camps = new ArrayList<>(), sauts = new ArrayList<>(), bots = new ArrayList<>(), tetes = new ArrayList<>();
        if (vues.isEmpty()) return l;
        double[] s = seuils(sensibilite);
        boolean plusieurs = vues.size() > 1;
        String marque = p.debut + "/" + vues.size();
        if (!marque.equals(m.get("partie"))) { // nouvelle partie : on apprend, sans prévenir
            m.clear();
            m.put("partie", marque);
            m.put("ordres", String.valueOf(dernier(p)));
            m.put("fini", String.valueOf(!p.enCours));
            for (Vue v : vues) {
                m.put(v.panier + ":total", String.valueOf(v.gain));
                m.put(v.panier + ":signe", signe(v.gain) >= 0 ? "1" : "-1");
                m.put(v.panier + ":tete", v.rangs.get(0).bot.nom);
                for (Rang r : v.rangs) {
                    m.put("bot:" + r.bot.nom, String.valueOf(r.gain));
                    m.put("arret:" + r.bot.nom, String.valueOf(r.bot.arret));
                }
            }
            return l;
        }

        if (!p.enCours && !"true".equals(m.get("fini"))) {
            m.put("fini", "true");
            StringBuilder bilan = new StringBuilder();
            for (Vue v : vues) bilan.append(bilan.length() == 0 ? "" : ", ").append(plusieurs ? partie(v.panier) + " : " : "Total : ").append(ecart(v.gain));
            l.add(new Evenement("La partie est finie", bilan.append('.').toString(), "accueil", signe(somme(vues)), true));
        }
        for (Vue v : vues) {
            String ou = plusieurs ? " (" + partie(v.panier) + ")" : "", route = plusieurs ? "partie/" + v.panier : "accueil", c = v.panier + ":";
            String total = "Total : " + ecart(v.gain) + " (" + pourcent(v.part) + ").";
            for (Rang r : v.rangs) if (r.bot.arret && !"true".equals(m.get("arret:" + r.bot.nom))) {
                m.put("arret:" + r.bot.nom, "true");
                m.put("bot:" + r.bot.nom, String.valueOf(r.gain));
                arrets.add(new Evenement(nom(r.bot) + ou + " s'est arrêté", "Il a atteint sa limite de perte : " + ecart(r.gain) + ".", "bot/" + r.bot.nom, -1, true));
            }

            boolean avantGain = "1".equals(m.get(c + "signe")); // il faut dépasser zéro de 0,05 % pour changer de camp, sinon ça sonnerait sans arrêt
            if (Math.abs(v.gain) >= 0.0005 * v.capital && avantGain != v.gain > 0) {
                m.put(c + "signe", v.gain > 0 ? "1" : "-1");
                m.put(c + "total", String.valueOf(v.gain));
                camps.add(new Evenement(titre(v, plusieurs, v.gain > 0 ? "Tu passes en gain" : "Tu passes en perte"), total, route, signe(v.gain), true));
            }
            double saut = v.gain - lire(m, c + "total", v.gain);
            if (Math.abs(saut) >= s[0] * v.capital) {
                m.put(c + "total", String.valueOf(v.gain));
                String verbe = saut > 0 ? (v.gain >= 0 ? "Tu gagnes encore " : "Tu remontes de ") : (v.gain < 0 ? "Tu perds encore " : "Tu redescends de ");
                boolean encore = saut > 0 ? v.gain >= 0 : v.gain < 0; // un titre court, sinon Android coupe le montant
                sauts.add(new Evenement(plusieurs ? partie(v.panier) + " : " + (encore ? "encore " : "") + ecart(saut) : verbe + argent(Math.abs(saut)), total, route, signe(saut), false));
            }
            List<Rang> bouge = new ArrayList<>();
            for (Rang r : v.rangs) if (!r.bot.arret && Math.abs(r.gain - lire(m, "bot:" + r.bot.nom, r.gain)) >= s[1] * r.bot.capital) bouge.add(r);
            Collections.sort(bouge, (a, b) -> Double.compare(Math.abs(b.gain - lire(m, "bot:" + b.bot.nom, 0)), Math.abs(a.gain - lire(m, "bot:" + a.bot.nom, 0))));
            for (Rang r : bouge) {
                double d = r.gain - lire(m, "bot:" + r.bot.nom, r.gain);
                m.put("bot:" + r.bot.nom, String.valueOf(r.gain));
                bots.add(new Evenement(nom(r.bot) + ou + (d > 0 ? " gagne " : " perd ") + argent(Math.abs(d)), "Depuis le début : " + ecart(r.gain) + ".", "bot/" + r.bot.nom, signe(d), false));
            }
            Rang tete = v.rangs.get(0), avant = null;
            String ancien = m.get(c + "tete");
            if (!tete.bot.nom.equals(ancien)) {
                for (Rang r : v.rangs) if (r.bot.nom.equals(ancien)) avant = r;
                if (avant == null || tete.part - avant.part >= 0.3) {
                    m.put(c + "tete", tete.bot.nom);
                    tetes.add(new Evenement(nom(tete.bot) + ou + " prend la tête", ecart(tete.gain) + " depuis le début" + (avant == null ? "." : ", devant " + nom(avant.bot) + "."), "bot/" + tete.bot.nom, signe(tete.gain), false));
                }
            }
        }
        for (List<Evenement> x : Arrays.asList(arrets, camps, sauts, bots, tetes)) l.addAll(x);

        long vu = (long) lire(m, "ordres", 0), dernier = dernier(p);
        if (dernier > vu) {
            m.put("ordres", String.valueOf(dernier));
            int n = 0;
            Set<String> achats = new LinkedHashSet<>(), ventes = new LinkedHashSet<>();
            for (Ordre o : p.ordres) if (o.t > vu) { n++; ("achat".equals(o.sens) ? achats : ventes).add(actif(o.actif)); }
            String quoi = (achats.isEmpty() ? "" : "Achats : " + joindre(achats) + ".") + (achats.isEmpty() || ventes.isEmpty() ? "" : " ") + (ventes.isEmpty() ? "" : "Ventes : " + joindre(ventes) + ".");
            l.add(new Evenement(n == 1 ? "Un de tes bots a passé un ordre" : "Tes bots ont passé " + n + " ordres", quoi, "activite", 0, false));
        }
        return l;
    }

    /** « Tu passes en gain » devient « Crypto : tu passes en gain » quand il y a plusieurs parties. */
    private static String titre(Vue v, boolean plusieurs, String x) { return plusieurs ? partie(v.panier) + " : " + Character.toLowerCase(x.charAt(0)) + x.substring(1) : x; }

    private static long dernier(Partie p) {
        long t = 0;
        for (Ordre o : p.ordres) t = Math.max(t, o.t);
        return t;
    }

    private static double lire(Map<String, String> m, String cle, double defaut) {
        String x = m.get(cle);
        return x == null ? defaut : Double.parseDouble(x);
    }

    static String ecrire(Map<String, String> m) {
        StringBuilder s = new StringBuilder();
        for (Map.Entry<String, String> e : m.entrySet()) s.append(e.getKey()).append('\t').append(e.getValue()).append('\n');
        return s.toString();
    }

    static Map<String, String> relire(String s) {
        Map<String, String> m = new LinkedHashMap<>();
        for (String ligne : s.split("\n")) { int i = ligne.indexOf('\t'); if (i > 0) m.put(ligne.substring(0, i), ligne.substring(i + 1)); }
        return m;
    }

    // ---------- Les mots et les nombres ----------

    static int signe(double x) { return Math.abs(x) < 0.005 ? 0 : x > 0 ? 1 : -1; }

    private static String nombre(double x) { return String.format(Locale.FRANCE, "%,.2f", Math.abs(signe(x) == 0 ? 0 : x)); }

    private static String prefixe(double x) { return signe(x) > 0 ? "+" : signe(x) < 0 ? "\u2212" : ""; }

    static String argent(double x) { return (signe(x) < 0 ? "\u2212" : "") + nombre(x) + "\u00a0$"; }

    static String ecart(double x) { return prefixe(x) + nombre(x) + "\u00a0$"; }

    static String pourcent(double x) { return prefixe(x) + nombre(x) + "\u00a0%"; }

    private static String joindre(Set<String> l) {
        StringBuilder s = new StringBuilder();
        for (String x : l) s.append(s.length() == 0 ? "" : ", ").append(x);
        return s.toString();
    }

    static String partie(String panier) { return "crypto".equals(panier) ? "Crypto" : "actions".equals(panier) ? "Actions" : "Mélange"; }

    static String nom(Bot b) {
        String c = b.cerveau, p = b.profil;
        switch (b.cerveau) {
            case "regles": c = "Règles"; break;
            case "opinion": c = "Opinion"; break;
            case "copie": c = "Copie"; break;
            case "ia_rapide": c = "IA rapide"; break;
            case "ia_reflechie": c = "IA réfléchie"; break;
            case "ia_memoire": c = "IA à mémoire"; break;
            case "apprenti": c = "Apprenti"; break;
            case "tranquille": return "Le témoin";
            default: break;
        }
        return c + " " + ("equilibre".equals(p) ? "équilibré" : p);
    }

    static String actif(String a) {
        switch (a.substring(a.indexOf(':') + 1)) {
            case "BTC": return "Bitcoin";
            case "ETH": return "Ethereum";
            case "SOL": return "Solana";
            case "NVDA": return "Nvidia";
            case "AAPL": return "Apple";
            case "GOOGL": return "Google";
            case "AMZN": return "Amazon";
            case "TSLA": return "Tesla";
            default: return a.substring(a.indexOf(':') + 1);
        }
    }
}
