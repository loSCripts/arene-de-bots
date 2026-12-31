"""L'Apprenti doit trouver une source qui a du talent, et ne pas en inventer quand il n'y en a pas."""
import copy
import json
import math
import unittest

import numpy as np

from arene import moteur
from arene.cerveaux import apprenti

CONFIG = moteur.lire_json(moteur.RACINE / "config.json")
ACTIFS = moteur.tous_actifs(CONFIG)
H4 = 4 * moteur.HEURE


def monde(pas, graine, talent=0.0, change_a=None):
    """Prix au hasard. « copie » devine la suite avec un peu de talent, « opinion » se trompe d'autant, les autres tirent au sort."""
    r = np.random.default_rng(graine)
    sigma4 = 0.03 * math.sqrt(4 / 24)
    futurs = r.standard_t(5, (pas + 1, len(ACTIFS))) * sigma4 * 0.77
    prix, passe = np.full(len(ACTIFS), 100.0), [np.exp(np.cumsum(r.normal(0, 0.006, 200))) * 100 for _ in ACTIFS]
    for k in range(pas):
        bon, mauvais = ("copie", "opinion") if change_a is None or k < change_a else ("opinion", "copie")
        devine = np.clip(np.round(talent * futurs[k] / sigma4 * 2 + r.normal(0, 1, len(ACTIFS))), -2, 2)
        avis = {c: ({a: int(x) for a, x in zip(ACTIFS, r.integers(-2, 3, len(ACTIFS)))}, {}, {}) for c in ("regles", "ia_rapide", "ia_reflechie")}
        avis[bon], avis[mauvais] = [({a: int(s * x) for a, x in zip(ACTIFS, devine)}, {}, {}) for s in (1, -1)]
        dossier = {"peur_avidite": 50, "actifs": {a: {"bougies": [(0, 0, 0, 0, c) for c in passe[i]], "agitation": 0.03, "prix": prix[i], "financement": 0.0} for i, a in enumerate(ACTIFS)}}
        yield k * H4, dict(zip(ACTIFS, prix)), dossier, avis
        prix = prix * np.exp(futurs[k])


def vivre(pas, graine, **k):
    m, sans = apprenti.nouvelle_memoire(), apprenti.nouvelle_memoire(apprendre=False)
    for t, prix, dossier, avis in monde(pas, graine, **k):
        for x in (m, sans):
            apprenti.apprendre(x, prix, t + 1, CONFIG)
            apprenti.decider(dossier, avis, x, t + 1)
    return m, sans


class Apprenti(unittest.TestCase):
    def test_trouve_la_source_qui_a_du_talent(self):
        m, sans = vivre(400, 1, talent=0.35)
        c = apprenti.confiances(m)["crypto"]
        self.assertEqual(max(c, key=c.get), "copie")
        self.assertGreater(c["copie"], 5 * c["opinion"])
        self.assertGreater(m["score"]["apprenti"], sans["score"]["apprenti"] + 5)

    def test_sans_talent_il_reste_prudent(self):
        """Sur du pur hasard, il ne doit ni gagner ni perdre beaucoup : moins que suivre une source au hasard."""
        notes = [vivre(250, g)[0]["score"] for g in range(6)]
        moyenne = np.mean([n["apprenti"] / n["n"] for n in notes])
        au_hasard = np.mean([n["sources"]["ia_rapide"][0] / n["n"] for n in notes])
        self.assertLess(abs(moyenne), 0.03)
        self.assertGreater(moyenne, au_hasard)

    def test_ne_prend_la_main_que_sur_preuve(self):
        """Sans talent à trouver, aucun élève qui apprend ne doit jouer (attendre est permis : jouer au hasard coûte des frais)."""
        for g in range(4):
            self.assertEqual(apprenti.VITESSE[vivre(250, 20 + g)[0]["maitre"]["joue"]], 0)
        m, _ = vivre(400, 1, talent=0.35)
        self.assertGreater(apprenti.VITESSE[m["maitre"]["joue"]], 0)

    def test_change_de_favori_quand_le_talent_change_de_camp(self):
        m, _ = vivre(700, 2, talent=0.5, change_a=300)
        c = apprenti.confiances(m)["actions"]
        self.assertGreater(c["opinion"], c["copie"])

    def test_ne_connait_jamais_la_suite(self):
        """Changer l'avenir ne change pas les décisions déjà prises."""
        def decisions(futur):
            m, sortie = apprenti.nouvelle_memoire(), []
            for k, (t, prix, dossier, avis) in enumerate(monde(40, 5, talent=0.3)):
                prix = {a: p * (futur if k >= 30 else 1) for a, p in prix.items()}
                apprenti.apprendre(m, prix, t + 1, CONFIG)
                sortie.append(apprenti.decider(dossier, avis, m, t + 1)[0])
            return sortie
        self.assertEqual(decisions(1)[:30], decisions(1.5)[:30])

    def test_source_muette_et_memoire_enregistrable(self):
        m = apprenti.nouvelle_memoire()
        for t, prix, dossier, avis in monde(30, 3, talent=0.3):
            if t > 10 * H4:
                avis.pop("copie")
            apprenti.apprendre(m, prix, t + 1, CONFIG)
            niveaux, raisons, meta = apprenti.decider(dossier, avis, m, t + 1)
            self.assertTrue(all(-2 <= n <= 2 and n * 2 == int(n * 2) for n in niveaux.values()))
            m = json.loads(json.dumps(m, allow_nan=False))
        self.assertAlmostEqual(sum(apprenti.confiances(m)["crypto"].values()), 1)

    def test_deux_passages_trop_proches_n_apprennent_rien(self):
        m = apprenti.nouvelle_memoire()
        t, prix, dossier, avis = next(monde(3, 3))
        apprenti.decider(dossier, avis, m, t + 1)
        avant = copy.deepcopy(m)
        self.assertFalse(apprenti.apprendre(m, prix, t + 60_000, CONFIG))
        self.assertEqual(avant, m)


if __name__ == "__main__":
    unittest.main()
