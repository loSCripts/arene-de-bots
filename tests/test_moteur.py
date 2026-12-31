"""Parties complètes jouées avec un faux marché : robustesse, équité, absence de doublons."""
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

import numpy as np

from arene import bilan, moteur, temoins, risque
from arene.donnees import SourceIndisponible

H, MN = moteur.HEURE, moteur.MINUTE
T0 = 1_800_000_000_000 // (5 * MN) * 5 * MN


class FauxMarche:
    """Prix au hasard mais reproductibles, à la minute 5 près."""

    def __init__(self, graine=1, derive=0.0, agitation=0.0015):
        r = random.Random(graine)
        self.prix, self.t0, self.en_panne, self.lectures = {}, T0 - 10 * 24 * H, set(), 0
        for a in moteur.tous_actifs(moteur.lire_json(moteur.RACINE / "config.json")):
            p, serie = 100.0, []
            for _ in range(12 * 24 * 20):
                serie.append(p)
                p *= math.exp(derive + r.gauss(0, agitation))
            self.prix[a] = serie
        self.maintenant = T0

    def _a(self, a, t):
        return self.prix[a][int((t - self.t0) // (5 * MN))]

    def contexte(self, actifs):
        if "prix" in self.en_panne:
            raise SourceIndisponible("test")
        self.lectures += 1
        return {a: {"prix": self._a(a, self.maintenant), "financement": 0.00001, "levier_max": 10} for a in actifs}

    def carnet(self, a):
        p = self._a(a, self.maintenant)
        return [(p * 0.9999, 1e6)], [(p * 1.0001, 1e6)]

    def bougies(self, a, intervalle, debut, fin):
        pas = 5 * MN if intervalle == "5m" else H
        sortie, t = [], int(math.ceil(max(debut, self.t0) / pas) * pas)
        while t + pas <= fin:
            o, c = self._a(a, t), self._a(a, t + pas)
            sortie.append((t, o, max(o, c), min(o, c), c))
            t += pas
        return sortie

    def financements(self, a, debut):
        return [(t, 0.00001) for t in range(int(math.ceil(debut / H) * H), self.maintenant, H)]

    def en_parallele(self, f, elements, fils=1):
        return {e: f(e) for e in elements}

    def actualites(self, actifs):
        if "actualites" in self.en_panne:
            raise RuntimeError("panne")
        return {a: [{"titre": "Stock surges to record high", "age_h": 1.0, "source": "x"}] * 3 for a in actifs}, {}

    def peur_avidite(self):
        if "indice" in self.en_panne:
            raise RuntimeError("panne")
        return 50

    def classement(self):
        perf = {k: {"pnl": 1.0, "roi": 0.2, "vlm": 1.0} for k in ("day", "week", "month", "allTime")}
        return [{"adresse": f"0x{i}", "capital": 2e5, "perf": perf} for i in range(12)]

    def positions(self, adresse, dex=""):
        if "traders" in self.en_panne:
            raise SourceIndisponible("test")
        return {"xyz:NVDA": 5e4, "xyz:TSLA": -5e4} if dex else {"BTC": 5e4, "ETH": -5e4}


def ia_simulee(texte, symboles, modele, effort, delai):
    r = random.Random(hash((effort, len(texte), texte[:40])))
    return {"avis": {s: r.choice([-2, -1, 0, 1, 2]) for s in symboles}, "raisons": {s: "test" for s in symboles},
            "reflexion": 0 if effort == "low" else 900, "duree_s": 1, "cout_equivalent": 0}


def lecons_simulees(texte, modele, effort, delai):
    return {"lecons": ["Reste prudent quand le marché hésite."], "methode": "regarder les avis faux d'abord"}


class Partie(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.avant, moteur.ETAT = moteur.ETAT, Path(self.tmp.name) / "etat"
        self.m = FauxMarche()

    def tearDown(self):
        moteur.ETAT = self.avant
        self.tmp.cleanup()

    def jouer(self, instants, demander=ia_simulee, ecrire=lecons_simulees):
        sorties = []
        for t in instants:
            self.m.maintenant = t
            sorties.append(moteur.passage(self.m, t, demander, ecrire))
        return sorties

    def partie(self):
        return moteur.lire_json(moteur.ETAT / "partie.json")

    def test_semaine_complete(self):
        moteur.nouvelle_partie("officielle", self.m, T0)
        self.jouer(range(T0, T0 + 7 * 24 * H + 15 * MN, 15 * MN))
        p, courbes, journal = self.partie(), moteur.lire_lignes("courbes.jsonl"), moteur.lire_lignes("journal.jsonl")
        self.assertEqual(p["statut"], "terminee")
        self.assertEqual(len(p["bots"]), 72)
        self.assertEqual(len(moteur.lire_lignes("avis.jsonl")), 42 * 7)
        for nom, b in p["bots"].items():
            self.assertEqual(b["positions"], {}, nom)
            lignes = [l for l in journal if l["bot"] == nom]
            # L'argent final doit se retrouver ligne par ligne dans le journal.
            self.assertAlmostEqual(b["especes"], b["capital"] + sum(l["gain"] - l["frais"] for l in lignes) + b["financement"], places=1)
            self.assertAlmostEqual(courbes[-1]["valeurs"][nom], b["especes"], places=3)
            self.assertGreaterEqual(b["pire_baisse"] + 1e-9, 1 - b["especes"] / b["capital"], nom)
        bilan.ecrire_resume()
        texte = (moteur.ETAT.parent / "RESULTATS.md").read_text("utf-8")
        self.assertIn("bilan final", texte)
        self.assertIsNone(moteur.passage(self.m, T0 + 8 * 24 * H, ia_simulee))
        self.assertEqual(bilan.calculer()["sante"]["decisions"], 42)
        m = moteur.lire_memoire()
        self.assertEqual(m["vecu"], 42)
        self.assertEqual(m["apprenti"]["score"]["n"], 41)
        self.assertGreaterEqual(len(m["ia"]["jeux"]), 1)
        # Une nouvelle partie repart de zéro en argent, pas en expérience.
        self.assertTrue(all(b["capital"] == 1000 and not b["ordres"] for b in moteur.nouvelle_partie("essai", self.m, T0 + 9 * 24 * H)["bots"].values()))
        self.assertEqual(moteur.lire_memoire(), m)

    def test_deux_passages_au_meme_instant_sans_doublon(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer([T0])
        p1, n = self.partie(), len(moteur.lire_lignes("journal.jsonl"))
        self.jouer([T0])
        self.assertEqual(n, len(moteur.lire_lignes("journal.jsonl")))
        self.assertEqual(p1["bots"], self.partie()["bots"])

    def test_passages_sautes_meme_portefeuille(self):
        resultats = []
        for pas in (15, 60, 240):
            (moteur.ETAT / "memoire.json").unlink(missing_ok=True)  # même expérience de départ pour les trois
            moteur.nouvelle_partie("essai", self.m, T0)
            self.jouer(range(T0, T0 + 24 * H + 1, pas * MN))
            resultats.append({n: (b["especes"], b["positions"]) for n, b in self.partie()["bots"].items()})
        for autre in resultats[1:]:
            for nom, (especes, positions) in resultats[0].items():
                self.assertAlmostEqual(especes, autre[nom][0], places=6, msg=nom)
                self.assertEqual(positions.keys(), autre[nom][1].keys())

    def test_trop_tot_pour_un_verdict(self):
        """Avant 24 h, on ne dit pas « Éliminé » à des bots qui n'ont payé que leurs frais d'entrée."""
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer([T0])
        self.assertEqual({v["verdict"] for v in bilan.calculer()["verdicts"]}, {"Trop tôt"})
        self.jouer([T0 + 25 * H])
        self.assertNotIn("Trop tôt", {v["verdict"] for v in bilan.calculer()["verdicts"]})

    def test_resume_lisible_avec_ce_que_les_bots_ont_appris(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        moteur.passage(self.m, T0, ia_simulee)
        bilan.ecrire_resume()
        texte = (moteur.ETAT.parent / "RESULTATS.md").read_text("utf-8")
        self.assertIn("## Ce que les bots ont appris", texte)
        self.assertIn("**Apprenti** : pour l'instant, il choisit d'écouter toutes les sources à parts égales.", texte)
        self.assertIn("aucune leçon en service", texte)

    def test_ce_que_github_doit_preparer(self):
        self.assertEqual(moteur.a_faire(T0), "aucune")
        moteur.nouvelle_partie("essai", self.m, T0)
        self.assertEqual(moteur.a_faire(T0), "ia")
        self.jouer([T0])
        self.assertEqual(moteur.a_faire(T0 + 15 * MN), "simple")
        self.assertEqual(moteur.a_faire(T0 + 4 * H - 2 * MN), "ia")  # l'heure tombe pendant l'installation
        p = self.partie()
        p["statut"] = "terminee"
        moteur.ecrire_json(moteur.ETAT / "partie.json", p)
        self.assertEqual(moteur.a_faire(T0 + 5 * H), "finie")

    def test_decision_manquee_signalee(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        r = self.jouer([T0, T0 + 9 * H])
        self.assertIn("1 décision(s) manquée(s)", r[1]["erreurs"])

    def test_pannes_secondaires_ne_bloquent_pas(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        self.m.en_panne = {"actualites", "indice", "traders"}

        def ia_en_panne(*_):
            raise TimeoutError("limite atteinte")

        r = self.jouer([T0], ia_en_panne)[0]
        bots = self.partie()["bots"]
        self.assertEqual({a["cerveau"] for a in moteur.lire_lignes("avis.jsonl")}, {"regles", "opinion", "apprenti"})
        self.assertGreaterEqual(len(r["erreurs"]), 5)
        self.assertTrue(bots["tranquille_equilibre"]["positions"])
        self.assertEqual(bots["ia_rapide_equilibre"]["ordres"], 0)

    def test_panne_des_prix_ne_modifie_rien_puis_rattrape(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer([T0])
        avant = (moteur.ETAT / "partie.json").read_bytes()
        self.m.en_panne = {"prix"}
        with self.assertRaises(SourceIndisponible):
            self.jouer([T0 + 15 * MN])
        self.assertEqual(avant, (moteur.ETAT / "partie.json").read_bytes())
        self.m.en_panne = set()
        self.assertIsNotNone(self.jouer([T0 + 30 * MN])[0])

    def test_memes_conditions_pour_tous(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer([T0])
        journal = moteur.lire_lignes("journal.jsonl")
        for a in {l["actif"] for l in journal}:
            for sens in ("achat", "vente"):
                prix = {round(l["prix"], 9) for l in journal if l["actif"] == a and l["sens"] == sens}
                self.assertLessEqual(len(prix), 1)
        self.assertEqual({b["capital"] for b in self.partie()["bots"].values()}, {1000})

    def test_tranquille_respecte_chaque_profil(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer([T0])
        engage = moteur.lire_lignes("courbes.jsonl")[0]["engage"]
        for profil, attendu in (("prudent", 400), ("equilibre", 1000), ("agressif", 3000)):
            for panier in ("", "_crypto", "_actions"):
                self.assertAlmostEqual(engage[f"tranquille_{profil}{panier}"], attendu, delta=1)

    def test_paniers_separes(self):
        """Un bot Crypto n'achète jamais d'action, un bot Actions jamais de crypto, et chacun respecte ses limites."""
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer(range(T0, T0 + 24 * H, 4 * H))
        p, journal = self.partie(), moteur.lire_lignes("journal.jsonl")
        marches = {n: {risque.marche(l["actif"]) for l in journal if l["bot"] == n} for n in p["bots"]}
        for nom, b in p["bots"].items():
            self.assertLessEqual(marches[nom], set(p["config"]["paniers"][b["panier"]]), nom)
        for panier, attendu in (("crypto", {"crypto"}), ("actions", {"actions"}), ("mixte", {"crypto", "actions"})):
            self.assertEqual(set().union(*(marches[n] for n, b in p["bots"].items() if b["panier"] == panier)), attendu)
        for ligne in moteur.lire_lignes("courbes.jsonl"):
            for nom, b in p["bots"].items():
                self.assertLess(ligne["engage"][nom], 1.15 * p["config"]["profils"][b["profil"]]["part_max"] * ligne["valeurs"][nom] + 1, nom)

    def test_meme_avis_meme_sens_dans_chaque_panier(self):
        """Les trois paniers suivent le même avis : seule la mise change."""
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer([T0])
        bots = self.partie()["bots"]
        for panier in ("crypto", "actions"):
            for a, q in bots[f"regles_equilibre_{panier}"]["positions"].items():
                self.assertGreater(q["qte"] * bots["regles_equilibre"]["positions"][a]["qte"], 0)

    def test_ancienne_partie_sans_paniers(self):
        """Une partie lancée avant la séparation continue comme avant."""
        moteur.nouvelle_partie("essai", self.m, T0)
        p = self.partie()
        del p["config"]["paniers"]
        p["bots"] = {n: {k: v for k, v in b.items() if k != "panier"} for n, b in p["bots"].items() if b["panier"] == "mixte"}
        moteur.ecrire_json(moteur.ETAT / "partie.json", p)
        self.jouer([T0, T0 + 4 * H])
        self.assertEqual({v["panier"] for v in bilan.calculer()["verdicts"]}, {"mixte"})

    def test_partie_officielle_protegee_et_ancienne_archivee(self):
        p = moteur.nouvelle_partie("essai", self.m, T0)
        moteur.ecrire_json(moteur.ETAT / "backtest.json", {})
        moteur.nouvelle_partie("officielle", self.m, T0 + H)
        self.assertTrue((moteur.ETAT / "archives" / p["id"] / "partie.json").exists())
        self.assertTrue((moteur.ETAT / "backtest.json").exists())
        with self.assertRaises(SystemExit):
            moteur.nouvelle_partie("essai", self.m, T0 + 2 * H)


class Hasard(unittest.TestCase):
    def test_un_bot_sans_talent_passe_rarement(self):
        """Le seuil de 99 % doit laisser passer environ 1 % des bots sans talent, pas plus."""
        r = np.random.default_rng(3)
        essais = [r.standard_t(4, 42) * r.uniform(0.2, 3, 42) for _ in range(3000)]
        passes = np.mean([temoins.part_battue(v.sum() - 5, v, 5, 1000) >= 0.99 for v in essais])
        self.assertLess(passes, 0.016)
        self.assertGreater(passes, 0.004)

    def test_talent_reconnu_et_inaction_non(self):
        r = np.random.default_rng(3)
        v = r.normal(0.8, 1, 42)
        self.assertGreater(temoins.part_battue(v.sum(), v, 0), 0.99)
        self.assertEqual(temoins.part_battue(0, [0] * 42, 0), 0.0)

    def test_seuil_plus_dur_avec_plus_de_cerveaux(self):
        self.assertAlmostEqual(bilan.seuil(5), 0.99)
        self.assertAlmostEqual(7 * (1 - bilan.seuil(7)), 0.05)

    def test_verdicts(self):
        self.assertEqual(bilan.verdict(-1, -5, 1)[0], "Éliminé")
        self.assertEqual(bilan.verdict(1, 2, 1)[0], "Éliminé")
        self.assertEqual(bilan.verdict(3, 2, 0.9)[0], "À prolonger")
        self.assertEqual(bilan.verdict(3, 2, 0.995)[0], "Prometteur")


if __name__ == "__main__":
    unittest.main()
