package fr.arene.bots;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.Date;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** Le calcul des gains, les horaires de la bourse et le choix des alertes. Rien d'Android ici : ce fichier se teste sur le PC. */
final class Calcul {
    static final long MINUTE = 60_000, JOUR = 1440 * MINUTE;
    private static final String[] NIVEAUX = {"prudent", "equilibre", "offensif"};
    private static final int CITES = 5; // noms d'actions écrits dans une alerte, avant « et 12 autres »

    private Calcul() {}

    static final class Position {
        final String titre;
        final double qte;
        Position(String titre, double qte) { this.titre = titre; this.qte = qte; }
    }

    static final class Bot {
        final String nom; // « courant-offensif » : la méthode, puis le niveau de risque
        double argent;
        final List<Position> positions = new ArrayList<>();
        double[] valeurs = {}; // à chaque clôture comptée

        Bot(String nom) { this.nom = nom; }

        String niveau() { return nom.substring(nom.indexOf('-') + 1); }
    }

    static final class Ordre {
        final String jour, titre;
        final boolean achat;
        Ordre(String jour, String titre, boolean achat) { this.jour = jour; this.titre = titre; this.achat = achat; }
    }

    static final class Partie {
        String debut;
        double capital; // par bot
        long[] t = {}; // la fin de chaque séance déjà comptée par les bots
        long[][] seances = {}; // les séances suivantes : ouverture, fermeture
        final Map<String, double[]> prix = new LinkedHashMap<>(); // dernier prix publié, clôture d'avant
        final Map<String, String> noms = new LinkedHashMap<>();
        final List<Bot> bots = new ArrayList<>();
        final List<Ordre> ordres = new ArrayList<>();
    }

    static final class Rang {
        final Bot bot;
        final double gain, part;
        Rang(Bot b, double valeur, double capital) { bot = b; gain = valeur - capital; part = 100 * gain / capital; }
    }

    /** Une photo de l'instant pour un niveau de risque : le total, le classement et la courbe. */
    static final class Vue {
        String niveau;
        double capital, gain, part, seance; // seance : gain de la dernière séance comptée
        final List<Rang> rangs = new ArrayList<>();
        double[] courbe = {};
    }

    static final class Evenement {
        final String titre, texte, route;
        final int sens;
        Evenement(String titre, String texte, String route, int sens) { this.titre = titre; this.texte = texte; this.route = route; this.sens = sens; }
    }

    // ---------- Les horaires de la bourse ----------

    /** La séance ouverte, ou finie mais pas encore comptée par les bots : { ouverture, fermeture }. null sinon. */
    static long[] seance(Partie p, long ici) {
        long[] s = null;
        for (long[] x : p.seances) if (x[0] <= ici) s = x;
        return s != null && s[0] > p.t[p.t.length - 1] ? s : null;
    }

    static boolean ouverte(Partie p, long ici) { long[] s = seance(p, ici); return s != null && ici < s[1]; }

    /** La prochaine ouverture, ou 0 si le calendrier reçu est trop vieux. */
    static long prochaine(Partie p, long ici) {
        for (long[] x : p.seances) if (x[0] > ici) return x[0];
        return 0;
    }

    /** Écran allumé : le temps jusqu'au prochain tour. Les prix ne bougent que pendant les séances. */
    static long attente(Partie p, long ici, boolean econome) {
        if (ouverte(p, ici)) return econome ? 20_000 : 5_000;
        long n = prochaine(p, ici);
        return n == 0 ? 5 * MINUTE : Math.min(5 * MINUTE, n - ici + 2_000);
    }

    /** Écran éteint : le temps jusqu'au prochain réveil. libre : Android laisse l'application se réveiller souvent. */
    static long sommeil(Partie p, long ici, boolean libre) {
        if (ouverte(p, ici)) return (libre ? 2 : 10) * MINUTE;
        long n = prochaine(p, ici);
        return seance(p, ici) != null || n == 0 ? 15 * MINUTE : Math.min(180 * MINUTE, n - ici + 2 * MINUTE);
    }

    /** « à 15:30 », « demain à 15:30 », « lundi à 15:30 » ou « le 4 janvier à 15:30 ». */
    static String bientot(long t, long ici) {
        long j = Math.round((minuit(t) - minuit(ici)) / (double) JOUR);
        String quand = j <= 0 ? "" : j == 1 ? "demain " : j < 7 ? new SimpleDateFormat("EEEE ", Locale.FRANCE).format(new Date(t)) : new SimpleDateFormat("'le' d MMMM ", Locale.FRANCE).format(new Date(t));
        return quand + new SimpleDateFormat("'à' HH:mm", Locale.FRANCE).format(new Date(t));
    }

    private static long minuit(long t) {
        Calendar c = Calendar.getInstance();
        c.setTimeInMillis(t);
        for (int x : new int[] {Calendar.HOUR_OF_DAY, Calendar.MINUTE, Calendar.SECOND, Calendar.MILLISECOND}) c.set(x, 0);
        return c.getTimeInMillis();
    }

    // ---------- L'argent, avec les prix du moment ----------

    /** Le prix du marché ; cours : dernier échange et clôture d'avant. Une action divisée en deux coûte deux fois moins cher : on corrige. Un prix absent ou absurde est ignoré. */
    static double prix(Partie p, String titre, Map<String, double[]> cours) {
        double[] connu = p.prix.get(titre), c = cours.get(titre);
        if (connu == null) return 0;
        if (c == null || !(c[0] > 0) || !(c[1] > 0)) return connu[0];
        boolean pareil = Math.abs(connu[0] / c[1] - 1) < 0.2 || Math.abs(connu[1] / c[1] - 1) < 0.2;
        double x = pareil ? c[0] : c[0] * connu[0] / c[1];
        return Math.abs(x / connu[0] - 1) < 0.5 ? x : connu[0];
    }

    /** Pendant une séance, le prix du moment. Sinon, le compte officiel de la dernière clôture. */
    static double valeur(Partie p, Bot b, Map<String, double[]> cours, boolean enSeance) {
        if (!enSeance) return b.valeurs[b.valeurs.length - 1];
        double v = b.argent;
        for (Position x : b.positions) v += x.qte * prix(p, x.titre, cours);
        return v;
    }

    /** Les trois niveaux de risque, toujours dans le même ordre. */
    static List<Vue> vues(Partie p, Map<String, double[]> cours, long ici) {
        boolean enSeance = seance(p, ici) != null;
        int n = p.t.length;
        List<Vue> l = new ArrayList<>();
        for (String niveau : NIVEAUX) {
            Vue v = new Vue();
            v.niveau = niveau; v.courbe = new double[n + 1];
            for (Bot b : p.bots) {
                if (!niveau.equals(b.niveau())) continue;
                Rang r = new Rang(b, valeur(p, b, cours, enSeance), p.capital);
                v.rangs.add(r); v.capital += p.capital; v.gain += r.gain;
                for (int i = 0; i < n; i++) v.courbe[i] += b.valeurs[i] - p.capital;
                if (n > 1) v.seance += b.valeurs[n - 1] - b.valeurs[n - 2];
            }
            if (v.rangs.isEmpty()) continue;
            Collections.sort(v.rangs, (a, b) -> Double.compare(b.part, a.part));
            v.part = 100 * v.gain / v.capital; v.courbe[n] = v.gain;
            l.add(v);
        }
        return l;
    }

    static double somme(List<Vue> vues) {
        double x = 0;
        for (Vue v : vues) x += v.gain;
        return x;
    }

    // ---------- Les alertes ----------

    /** Part du capital qui doit bouger pour prévenir : { un niveau, un bot }. Les mêmes valeurs sont dans appli/app.js. */
    static double[] seuils(String sensibilite) {
        if ("calme".equals(sensibilite)) return new double[] {0.01, 0.03};
        if ("vif".equals(sensibilite)) return new double[] {0.002, 0.007};
        return new double[] {0.005, 0.015};
    }

    /**
     * Compare les photos à la mémoire et dit ce qui mérite une alerte, le plus important d'abord. Chaque niveau a sa propre mémoire.
     * La mémoire retient la dernière alerte : on prévient quand on s'en éloigne assez, jamais deux fois pour la même chose.
     */
    static List<Evenement> evenements(Partie p, List<Vue> vues, Map<String, String> m, String sensibilite) {
        List<Evenement> l = new ArrayList<>(), camps = new ArrayList<>(), sauts = new ArrayList<>(), bots = new ArrayList<>(), tetes = new ArrayList<>();
        if (vues.isEmpty()) return l;
        double[] s = seuils(sensibilite);
        double bond = 0; // la somme des écarts depuis la dernière alerte de chaque niveau
        String comptee = String.valueOf(p.t[p.t.length - 1]);
        if (!p.debut.equals(m.get("partie"))) { // nouvelle partie : on apprend, sans prévenir
            m.clear();
            m.put("partie", p.debut); m.put("seance", comptee); m.put("ordres", dernier(p));
            for (Vue v : vues) {
                m.put(v.niveau + ":total", String.valueOf(v.gain));
                m.put(v.niveau + ":signe", signe(v.gain) >= 0 ? "1" : "-1");
                m.put(v.niveau + ":tete", v.rangs.get(0).bot.nom);
                for (Rang r : v.rangs) m.put("bot:" + r.bot.nom, String.valueOf(r.gain));
            }
            return l;
        }

        if (!comptee.equals(m.get("seance"))) {
            m.put("seance", comptee);
            double jour = 0;
            StringBuilder detail = new StringBuilder();
            for (Vue v : vues) { jour += v.seance; detail.append(detail.length() == 0 ? "" : ", ").append(niveau(v.niveau)).append(" : ").append(ecart(v.seance)); }
            l.add(new Evenement("Bilan du jour : " + ecart(jour), detail.append('.').toString(), "accueil", signe(jour)));
        }
        for (Vue v : vues) {
            String c = v.niveau + ":", route = "niveau/" + v.niveau, nom = niveau(v.niveau), total = "Total : " + ecart(v.gain) + " (" + pourcent(v.part) + ").";
            boolean avantGain = "1".equals(m.get(c + "signe")); // il faut dépasser zéro de 0,05 % pour changer de camp, sinon ça sonnerait sans arrêt
            if (Math.abs(v.gain) >= 0.0005 * v.capital && avantGain != v.gain > 0) {
                m.put(c + "signe", v.gain > 0 ? "1" : "-1");
                m.put(c + "total", String.valueOf(v.gain));
                camps.add(new Evenement(nom + (v.gain > 0 ? " : tu passes en gain" : " : tu passes en perte"), total, route, signe(v.gain)));
            }
            double avant = lire(m, c + "total", v.gain), saut = v.gain - avant; // « encore » : on s'éloigne de zéro, du même côté qu'à la dernière alerte
            if (Math.abs(saut) >= s[0] * v.capital) {
                m.put(c + "total", String.valueOf(v.gain)); bond += saut;
                sauts.add(new Evenement(nom + " : " + (avant * saut > 0 ? "encore " : "") + ecart(saut), total, route, signe(saut))); // un titre court, sinon Android coupe le montant
            }
            List<Rang> bouge = new ArrayList<>();
            for (Rang r : v.rangs) if (Math.abs(r.gain - lire(m, "bot:" + r.bot.nom, r.gain)) >= s[1] * p.capital) bouge.add(r);
            Collections.sort(bouge, (a, b) -> Double.compare(Math.abs(b.gain - lire(m, "bot:" + b.bot.nom, 0)), Math.abs(a.gain - lire(m, "bot:" + a.bot.nom, 0))));
            for (Rang r : bouge) {
                double d = r.gain - lire(m, "bot:" + r.bot.nom, r.gain);
                m.put("bot:" + r.bot.nom, String.valueOf(r.gain));
                bots.add(new Evenement(nom(r.bot) + (d > 0 ? " gagne " : " perd ") + argent(Math.abs(d)), "Depuis le début : " + ecart(r.gain) + ".", "bot/" + r.bot.nom, signe(d)));
            }
            Rang tete = v.rangs.get(0), passe = null;
            String ancien = m.get(c + "tete");
            if (!tete.bot.nom.equals(ancien)) {
                for (Rang r : v.rangs) if (r.bot.nom.equals(ancien)) passe = r;
                if (passe == null || tete.part - passe.part >= 0.3) {
                    m.put(c + "tete", tete.bot.nom);
                    tetes.add(new Evenement(nom(tete.bot) + " prend la tête", ecart(tete.gain) + " depuis le début" + (passe == null ? "." : ", devant " + methode(passe.bot) + "."), "bot/" + tete.bot.nom, signe(tete.gain)));
                }
            }
        }

        String vu = m.get("ordres"), dernier = dernier(p);
        if (vu != null && dernier.compareTo(vu) > 0) {
            m.put("ordres", dernier);
            int n = 0;
            Set<String> achats = new LinkedHashSet<>(), ventes = new LinkedHashSet<>();
            for (Ordre o : p.ordres) if (o.jour.compareTo(vu) > 0) { n++; (o.achat ? achats : ventes).add(p.noms.containsKey(o.titre) ? p.noms.get(o.titre) : o.titre); }
            String quoi = (achats.isEmpty() ? "" : "Achats : " + joindre(achats) + ".") + (achats.isEmpty() || ventes.isEmpty() ? "" : " ") + (ventes.isEmpty() ? "" : "Ventes : " + joindre(ventes) + ".");
            l.add(new Evenement(n == 1 ? "Un de tes bots a passé un ordre" : "Tes bots ont passé " + n + " ordres", quoi, "activite", 0));
        }
        ensemble(camps, vues, (camps.size() == vues.size() ? "Tes " : "") + camps.size() + " niveaux passent en ", "gain", "perte");
        ensemble(sauts, vues, "Ça ", "monte : " + ecart(bond), "baisse : " + ecart(bond));
        for (List<Evenement> x : Arrays.asList(camps, sauts, bots, tetes)) l.addAll(x);
        return l;
    }

    /** Les niveaux achètent les mêmes choses à des doses différentes, donc ils bougent presque toujours ensemble : une phrase pour tous, et le total de chacun dessous. */
    private static void ensemble(List<Evenement> l, List<Vue> vues, String titre, String gain, String perte) {
        if (l.size() < 2) return;
        int sens = l.get(0).sens;
        for (Evenement e : l) if (e.sens != sens) return;
        StringBuilder totaux = new StringBuilder("Total : ");
        for (Vue v : vues) totaux.append(totaux.length() == 8 ? "" : ", ").append(niveau(v.niveau)).append(' ').append(ecart(v.gain));
        l.clear();
        l.add(new Evenement(titre + (sens > 0 ? gain : perte), totaux.append('.').toString(), "accueil", sens));
    }

    private static String dernier(Partie p) {
        String j = "";
        for (Ordre o : p.ordres) if (o.jour.compareTo(j) > 0) j = o.jour;
        return j;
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
        int i = 0;
        for (String x : l) {
            if (i == CITES && l.size() > CITES + 1) return s.append(" et ").append(l.size() - CITES).append(" autres").toString();
            s.append(i++ == 0 ? "" : ", ").append(x);
        }
        return s.toString();
    }

    static String niveau(String n) { return "prudent".equals(n) ? "Prudent" : "offensif".equals(n) ? "Offensif" : "Équilibré"; }

    private static String methode(Bot b) {
        String m = b.nom.substring(0, b.nom.indexOf('-'));
        return "equipage".equals(m) ? "Équipage" : Character.toUpperCase(m.charAt(0)) + m.substring(1);
    }

    static String nom(Bot b) { return methode(b) + " (" + niveau(b.niveau()) + ")"; }
}
