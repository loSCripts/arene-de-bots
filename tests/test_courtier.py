"""Calculs refaits à la main. Lancer : python -m unittest discover tests"""
import json
import unittest
from pathlib import Path

from arene import courtier, risque

CONFIG = json.loads((Path(__file__).parent.parent / "config.json").read_text("utf-8"))
LEV = {"BTC": 40, "ETH": 25, "SOL": 20, "xyz:NVDA": 10}
MN = 300_000


def avancer(pf, bougies, fin=None, arret=None, journal=None):
    depart = {a: b[0][1] for a, b in bougies.items()}
    courtier.avancer(pf, bougies, fin or {}, MN, arret, LEV, CONFIG, journal if journal is not None else [], "x", depart)


def ouvrir(pf, actif, qte, prix, coupure=None, t=0):
    courtier.executer(pf, actif, qte, prix, t, "test", CONFIG, [], "x")
    pf["positions"][actif]["coupure"] = coupure


class Calculs(unittest.TestCase):
    def test_aller_retour_perd_exactement_frais_et_ecart(self):
        pf = courtier.nouveau_portefeuille(1000)
        carnet = ([(99.0, 100)], [(101.0, 100)])
        achat = courtier.prix_carnet(carnet, 202)
        self.assertEqual(achat, 101)
        ouvrir(pf, "BTC", 2, achat)
        courtier.executer(pf, "BTC", -2, courtier.prix_carnet(carnet, -198), 1, "", CONFIG, [], "x")
        self.assertAlmostEqual(pf["especes"], 1000 - 2 * 2 - (202 + 198) * 0.00045)
        self.assertEqual(pf["positions"], {})

    def test_carnet_sur_plusieurs_niveaux(self):
        # 100 $ à 10 puis 100 $ à 20 : 10 + 5 unités pour 200 $
        self.assertAlmostEqual(courtier.prix_carnet(([], [(10, 10), (20, 50)]), 200), 200 / 15)
        with self.assertRaises(ValueError):
            courtier.prix_carnet(([], [(10, 1)]), 200)

    def test_pari_a_la_baisse_gagne_quand_ca_baisse(self):
        pf = courtier.nouveau_portefeuille(1000)
        ouvrir(pf, "xyz:NVDA", -5, 100)
        self.assertAlmostEqual(courtier.valeur(pf, {"xyz:NVDA": 90}), 1000 + 50 - 500 * 0.0009)

    def test_completer_reduire_puis_inverser(self):
        pf = courtier.nouveau_portefeuille(1000)
        ouvrir(pf, "ETH", 1, 100)
        courtier.executer(pf, "ETH", 1, 200, 1, "", CONFIG, [], "x")
        self.assertAlmostEqual(pf["positions"]["ETH"]["entree"], 150)
        courtier.executer(pf, "ETH", -3, 180, 2, "", CONFIG, [], "x")  # ferme 2 (gain 60), ouvre -1
        self.assertAlmostEqual(pf["positions"]["ETH"]["qte"], -1)
        self.assertAlmostEqual(pf["positions"]["ETH"]["entree"], 180)
        self.assertAlmostEqual(pf["especes"], 1000 + 60 - (100 + 200 + 540) * 0.00045)

    def test_financement(self):
        for qte, attendu in ((2, -2 * 100 * 0.001), (-2, 2 * 100 * 0.001)):
            pf = courtier.nouveau_portefeuille(1000)
            ouvrir(pf, "BTC", qte, 100)
            avant = pf["especes"]
            avancer(pf, {"BTC": [(0, 100, 100, 100, 100)]}, {"BTC": [(75, 0.001)]})
            self.assertAlmostEqual(pf["especes"] - avant, attendu)
            self.assertAlmostEqual(pf["financement"], attendu)

    def test_financement_avant_ouverture_ignore(self):
        pf = courtier.nouveau_portefeuille(1000)
        ouvrir(pf, "BTC", 2, 100, t=100)
        avancer(pf, {"BTC": [(0, 100, 100, 100, 100)]}, {"BTC": [(75, 0.001)]})
        self.assertEqual(pf["financement"], 0)

    def test_coupure_touchee_dans_la_bougie(self):
        pf, journal = courtier.nouveau_portefeuille(1000), []
        ouvrir(pf, "BTC", 2, 100, coupure=95)
        avancer(pf, {"BTC": [(0, 100, 101, 94, 99)]}, journal=journal)
        self.assertEqual(pf["positions"], {})
        self.assertAlmostEqual(journal[0]["prix"], 95 * 0.999)
        self.assertEqual(pf["bloques"], {"BTC": 1})

    def test_coupure_sur_un_trou_de_prix_sort_au_pire(self):
        pf, journal = courtier.nouveau_portefeuille(1000), []
        ouvrir(pf, "BTC", -2, 100, coupure=105)
        avancer(pf, {"BTC": [(0, 110, 112, 109, 111)]}, journal=journal)
        self.assertAlmostEqual(journal[0]["prix"], 110 * 1.001)

    def test_coupure_ignore_ce_qui_precede_l_ouverture(self):
        pf = courtier.nouveau_portefeuille(1000)
        ouvrir(pf, "BTC", 2, 100, coupure=95, t=1000)
        avancer(pf, {"BTC": [(0, 100, 101, 90, 100)]})
        self.assertIn("BTC", pf["positions"])

    def test_arret_complet(self):
        pf = courtier.nouveau_portefeuille(1000)
        ouvrir(pf, "BTC", 10, 100)
        avancer(pf, {"BTC": [(0, 100, 100, 80, 80), (MN, 80, 200, 80, 200)]}, arret=0.15)
        self.assertEqual(pf["arret"], "perte maximale atteinte")
        self.assertAlmostEqual(pf["especes"], 1000 + 10 * (80 * 0.999 - 100) - (1000 + 799.2) * 0.00045)
        self.assertGreater(pf["pire_baisse"], 0.19)

    def test_liquidation_avec_levier(self):
        pf = courtier.nouveau_portefeuille(1000)
        ouvrir(pf, "xyz:NVDA", 30, 100)
        avancer(pf, {"xyz:NVDA": [(0, 100, 100, 68, 68)]})  # -960 $ : il reste moins que la garantie exigée (5 %)
        self.assertEqual((pf["arret"], pf["especes"], pf["positions"]), ("liquidé", 0.0, {}))
        self.assertEqual(pf["pire_baisse"], 1.0)

    def test_retard_ou_ponctuel_donne_le_meme_resultat(self):
        import copy, random
        r, prix, b = random.Random(4), 100.0, []
        for i in range(200):
            o = prix
            prix *= 1 + r.gauss(0, 0.004)
            b.append((i * MN, o, max(o, prix) * 1.002, min(o, prix) * 0.998, prix))
        fin = {"BTC": [(i * 12 * MN + 50, 0.0001) for i in range(17)]}
        un = courtier.nouveau_portefeuille(1000)
        ouvrir(un, "BTC", 9, 100, coupure=93)
        trois = copy.deepcopy(un)
        avancer(un, {"BTC": b}, fin, arret=0.15)
        for morceau in (b[:3], b[3:120], b[120:]):
            avancer(trois, {"BTC": morceau}, fin, arret=0.15)
        self.assertEqual(un, trois)


class Mises(unittest.TestCase):
    P = CONFIG["profils"]

    def test_exemple_du_plan(self):
        # « forte hausse » sur le Bitcoin avec 1 000 $ : 100 / 250 / 750 $
        for nom, attendu in (("prudent", 100), ("equilibre", 250), ("agressif", 750)):
            self.assertAlmostEqual(risque.cibles({"BTC": 2}, self.P[nom], CONFIG, 1000)["BTC"], attendu)
        self.assertAlmostEqual(risque.coupure(100, 1, 0.028, CONFIG), 94.4)
        self.assertAlmostEqual(risque.coupure(100, -1, 0.028, CONFIG), 105.6)

    def test_plafonds_respectes(self):
        actifs = CONFIG["actifs"]["crypto"] + CONFIG["actifs"]["actions"]
        for profil in self.P.values():
            c = risque.cibles({a: 2 if i % 2 else -2 for i, a in enumerate(actifs)}, profil, CONFIG, 1000)
            self.assertLessEqual(sum(map(abs, c.values())), profil["part_max"] * 1000 + 1e-6)
            for m in ("crypto", "actions"):
                self.assertLessEqual(sum(abs(v) for a, v in c.items() if risque.marche(a) == m), profil["part_max"] * 500 + 1e-6)

    def test_pas_d_ordre_si_l_avis_ne_change_pas(self):
        pf = courtier.nouveau_portefeuille(1000)
        ouvrir(pf, "BTC", 2.4, 100)
        pf["niveaux"] = {"BTC": 2}
        self.assertEqual(risque.ordres(pf, {"BTC": 2}, {"BTC": 101}, self.P["equilibre"], CONFIG, 1002)[0], {})

    def test_pas_de_retour_apres_coupure_tant_que_l_avis_reste(self):
        pf = courtier.nouveau_portefeuille(1000)
        pf["bloques"] = {"BTC": 1}
        p = self.P["equilibre"]
        self.assertEqual(risque.ordres(pf, {"BTC": 1}, {"BTC": 100}, p, CONFIG, 1000)[0], {})
        self.assertAlmostEqual(risque.ordres(pf, {"BTC": -2}, {"BTC": 100}, p, CONFIG, 1000)[0]["BTC"], -250)
        self.assertAlmostEqual(risque.ordres(pf, {"BTC": 2}, {"BTC": 100}, p, CONFIG, 1000)[0]["BTC"], 250)

    def test_sans_avis_aucun_ordre(self):
        pf = courtier.nouveau_portefeuille(1000)
        self.assertEqual(risque.ordres(pf, {"BTC": 0, "xyz:NVDA": 0}, {"BTC": 1, "xyz:NVDA": 1}, self.P["agressif"], CONFIG, 1000)[0], {})


if __name__ == "__main__":
    unittest.main()
