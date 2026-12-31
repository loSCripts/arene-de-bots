"""L'application du téléphone reçoit les bons chiffres, et tous ses fichiers existent."""
import json
import re
import unittest
from pathlib import Path

from arene import appli, bilan, moteur
from tests import test_moteur
from tests.test_moteur import H, MN, T0


class Appli(unittest.TestCase):
    setUp, tearDown, jouer = test_moteur.Partie.setUp, test_moteur.Partie.tearDown, test_moteur.Partie.jouer

    def test_memes_chiffres_que_le_bilan(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer(range(T0, T0 + 30 * H, 15 * MN))
        dossier = Path(self.tmp.name) / "site"
        appli.publier(dossier)
        d, b = json.loads((dossier / "donnees.json").read_text("utf-8")), bilan.calculer()
        self.assertEqual(len(d["bots"]), 72)
        self.assertLessEqual(len(d["t"]), appli.POINTS + 1)
        for l in b["lignes"]:
            r = d["bots"][l["nom"]]
            self.assertAlmostEqual(r["valeur"], l["valeur"], places=2)
            self.assertAlmostEqual(r["valeurs"][-1], l["valeur"], places=2)
            self.assertEqual(r["valeurs"][0], l["capital"])
            # Ce que le téléphone recalcule avec les prix en direct doit retomber sur la même valeur.
            self.assertAlmostEqual(r["especes"] + sum(p[6] * (p[4] - p[3]) for p in r["positions"]), l["valeur"], places=2)
            self.assertEqual(len(r["valeurs"]), len(d["t"]))
        for o in d["ordres"]:
            self.assertFalse(o[1].startswith("tranquille"))
            self.assertLess(o[7], len(d["motifs"]))
        self.assertEqual(d["ordres"], sorted(d["ordres"], key=lambda o: -o[0]))

    def test_total_pour_fanal(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer(range(T0, T0 + 30 * H, 15 * MN))
        d = appli.resume()
        t = appli.total({**d, "maj": d["t"][-1]})
        self.assertAlmostEqual(t["total"], sum(l["valeur"] for l in bilan.calculer()["lignes"] if l["cerveau"] != moteur.TEMOIN), places=1)
        self.assertAlmostEqual(t["total"] - t["capital"], t["gain"], places=2)
        self.assertEqual(appli.total(appli.resume() | {"bots": {}, "t": []})["total"], 0)

    def test_paniers_separes(self):
        moteur.nouvelle_partie("essai", self.m, T0)
        self.jouer([T0])
        d = appli.resume()
        self.assertEqual(list(d["paniers"]), ["crypto", "actions", "mixte"])
        for b in d["bots"].values():
            self.assertLessEqual({p[0] for p in b["positions"]}, set(d["paniers"][b["panier"]]))
        for panier in d["paniers"]:  # chaque partie de l'application a ses propres derniers ordres
            self.assertTrue(any(d["bots"][o[1]]["panier"] == panier for o in d["ordres"]))

    def test_sans_partie(self):
        self.assertIsNone(appli.resume()["partie"])

    def test_tous_les_fichiers_existent(self):
        s = appli.SOURCE
        self.assertFalse((s / "donnees.json").exists(), "les résultats ne se rangent pas avec le code")
        cites = re.findall(r'(?:href|src)="([^"#]+)"', (s / "index.html").read_text("utf-8"))
        cites += [i["src"] for i in json.loads((s / "manifest.webmanifest").read_text("utf-8"))["icons"]]
        coquille = re.search(r"COQUILLE = (\[.*?\])", (s / "sw.js").read_text("utf-8")).group(1)
        for f in {*cites, *json.loads(coquille)} - {"./"}:
            self.assertTrue((s / f).is_file(), f)

