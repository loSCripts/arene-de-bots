"""Les leçons de l'IA à mémoire sont gardées si elles servent, retirées sinon."""
import json
import random
import unittest

from arene import moteur
from arene.cerveaux import ia, lecons
from arene.donnees import symbole

CONFIG = moteur.lire_json(moteur.RACINE / "config.json")
ACTIFS = moteur.tous_actifs(CONFIG)
H, H4 = moteur.HEURE, 4 * moteur.HEURE


def vie(pas, effet, graine=1, ecrire=None):
    """effet : ce que les leçons changent aux avis (+ = elles aident, - = elles nuisent, 0 = rien)."""
    r, m, prix, appels = random.Random(graine), lecons.nouvelle_memoire(), {a: 100.0 for a in ACTIFS}, []
    futurs = [{a: r.gauss(0, 0.012) for a in ACTIFS} for _ in range(pas + 7)]

    def demander(texte, symboles, modele, effort, delai):
        appels.append("Leçons que tu en as tirées" in texte)
        avis = {}
        for a in ACTIFS:
            suite = sum(futurs[demander.k + i][a] for i in range(6))
            base = random.Random(f"{demander.k}{a}{graine}").gauss(0, 1)
            avis[symbole(a)] = max(-2, min(2, round(base + (effet * suite / 0.03 if appels[-1] else 0))))
        return {"avis": avis, "raisons": {s: "raison" for s in symboles}, "reflexion": 0, "duree_s": 1, "cout_equivalent": 0.06}

    memoire, erreurs, textes = {"apprenti": None, "ia": m}, [], []

    def ecrit(texte, modele, effort, delai):
        textes.append(texte)
        return (ecrire or (lambda: {"lecons": [f"Leçon {len(textes)}", " "], "methode": f"Méthode {len(textes)}"}))()

    for k in range(pas):
        demander.k = k
        dossier = {"date": "x", "actifs": {a: {"prix": prix[a], "agitation": 0.03, "financement": 0.0, "bougies": [(0, 0, 0, 0, 100.0)] * 48, "titres": []} for a in ACTIFS}}
        avis = moteur.consulter(["ia_rapide", "ia_memoire"], dossier, CONFIG, erreurs, demander, memoire, k * H4 + 1, ecrit)
        prix = {a: p * (1 + futurs[k][a]) for a, p in prix.items()}
    return json.loads(json.dumps(m)), appels, textes, erreurs, avis


class Lecons(unittest.TestCase):
    def test_rien_avant_24h_et_aucun_appel_en_trop(self):
        m, appels, textes, erreurs, avis = vie(6, 0)
        self.assertEqual((m["notes"], textes, erreurs), ([], [], []))
        self.assertEqual(appels, [False] * 6)
        self.assertEqual(avis["ia_memoire"][0], avis["ia_rapide"][0])
        self.assertEqual(avis["ia_memoire"][2]["cout_equivalent"], 0)

    def test_lecons_utiles_validees_et_methode_transmise(self):
        m, _, textes, _, _ = vie(60, 1.5)
        self.assertEqual(m["jeux"][0]["statut"], "validé")
        self.assertGreater(m["jeux"][0]["ecart"], 0)
        self.assertGreaterEqual(len(textes), 2)
        self.assertIn("Méthode 1", textes[1])  # la façon d'écrire s'appuie sur la précédente
        self.assertIn("validé, écart +", textes[1])  # et sur son résultat mesuré

    def test_lecons_nuisibles_retirees(self):
        m, *_ = vie(60, -1.5)
        juges = [j for j in m["jeux"] if j["n"] >= lecons.ESSAI_MIN]
        self.assertGreaterEqual(len(juges), 2)
        self.assertEqual({j["statut"] for j in juges}, {"retiré"})
        self.assertTrue(all(j["n"] <= lecons.ESSAI_MIN + 6 * len(ACTIFS) for j in juges))  # et vite, pas à la fin

    def test_lecons_inutiles_rarement_validees(self):
        """Des leçons qui changent les avis au hasard ne doivent presque jamais passer pour bonnes."""
        r, valides, essais = random.Random(4), 0, 400
        for _ in range(essais):
            m = lecons.nouvelle_memoire()
            lecons.adopter(m, {"lecons": ["x"], "methode": ""}, 1)
            j = m["jeux"][0]
            while j["statut"] == "à l'essai":
                commun = r.gauss(0, 0.8)  # les 8 actifs bougent en partie ensemble
                total = sum((r.choice([-1, 0, 0, 0, 1])) / 2 * (commun + r.gauss(0, 0.6)) for _ in ACTIFS)
                j["n"], j["ecart"], j["carres"] = j["n"] + len(ACTIFS), j["ecart"] + total, j["carres"] + total**2
                lecons.juger(m)
            valides += j["statut"] == "validé"
        print(f"\nleçons inutiles validées par chance : {100 * valides / essais:.1f} %")
        self.assertLess(valides / essais, 0.15)

    def test_longs_textes_coupes_a_une_phrase(self):
        texte = "Première phrase utile. " * 30
        court = lecons._couper(texte, 400)
        self.assertLessEqual(len(court), 400)
        self.assertTrue(court.endswith("utile."))
        self.assertTrue(lecons._couper("mot " * 300, 400).endswith("mot…"))

    def test_retour_au_dernier_jeu_prouve(self):
        m = lecons.nouvelle_memoire()
        m["jeux"] = [{"id": 1, "lecons": ["a"], "methode": "", "statut": "validé", "ecart": 9.0, "carres": 9.0, "n": 80}, {"id": 2, "lecons": ["b"], "methode": "", "statut": "à l'essai", "ecart": -1.0, "carres": 2.0, "n": 30}]
        m["actif"] = 2
        lecons.juger(m)
        self.assertEqual((m["actif"], m["jeux"][1]["statut"]), (1, "retiré"))

    def test_ecriture_en_panne_sans_consequence(self):
        def panne():
            raise TimeoutError("limite")
        m, _, _, erreurs, avis = vie(12, 0, ecrire=panne)
        self.assertEqual(m["jeux"], [])
        self.assertTrue(any("leçons non écrites" in e for e in erreurs))
        self.assertIn("ia_memoire", avis)

    def test_sans_lecon_la_consigne_est_identique(self):
        d = {"date": "x", "actifs": {"BTC": {"prix": 1.0, "agitation": 0.03, "financement": 0.0, "bougies": [(0, 0, 0, 0, 1.0)], "titres": []}}}
        self.assertEqual(ia.preparer(d), ia.preparer(d, lecons.texte_memoire(lecons.nouvelle_memoire(), symbole)))


if __name__ == "__main__":
    unittest.main()
