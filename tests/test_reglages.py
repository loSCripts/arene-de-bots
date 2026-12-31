"""Réglages refusés ou acceptés, et protection du serveur local."""
import copy
import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer

from arene import moteur, reglages
from tableau import serveur

BASE = moteur.lire_json(moteur.RACINE / "config.json")


def envoi(**changements):
    c = copy.deepcopy(BASE)
    c["actifs"]["actions"] = [a.split(":")[1] for a in c["actifs"]["actions"]]
    c.update(changements)
    return c


class Reglages(unittest.TestCase):
    def verifier(self, **c):
        return reglages.verifier(envoi(**c), BASE, verifier_actifs=False)

    def test_sans_changement(self):
        self.assertEqual(self.verifier(), (BASE, []))

    def test_montants(self):
        c, a = self.verifier(capital_par_bot=200, capitaux_speciaux={"ia_rapide_agressif": 5000, "inconnu": 3})
        self.assertEqual((c["capital_par_bot"], c["capitaux_speciaux"]), (200, {"ia_rapide_agressif": 5000}))
        self.assertIn("300 $", a[0])

    def test_refus(self):
        profils = copy.deepcopy(BASE["profils"])
        profils["prudent"]["part_max_actif"] = 0.9
        for mauvais in ({"capital_par_bot": -5}, {"capital_par_bot": "1000"}, {"capital_par_bot": True}, {"duree_jours": 0}, {"decision_heures": 5},
                        {"cerveaux": []}, {"profils": profils}, {"actifs": {"crypto": [], "actions": ["NVDA"]}},
                        {"actifs": {"crypto": ["BTC", "btc"], "actions": ["NVDA"]}}, {"actifs": {"crypto": ["../x"], "actions": ["NVDA"]}},
                        {"ia": {"effort_rapide": "low; rm", "effort_reflechie": "max"}}):
            with self.assertRaises(reglages.ReglageInvalide, msg=str(mauvais)):
                self.verifier(**mauvais)

    def test_avertit_si_les_ia_sont_identiques(self):
        self.assertIn("même effort", self.verifier(ia={"effort_rapide": "low", "effort_reflechie": "low"})[1][0])

    def test_champs_inconnus_ignores(self):
        self.assertNotIn("piege", self.verifier(piege=1)[0])


class Serveur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = ThreadingHTTPServer(("127.0.0.1", 0), serveur.Page)
        cls.port = cls.s.server_address[1]
        threading.Thread(target=cls.s.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()

    def appel(self, methode, chemin, corps=None, **entetes):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(methode, chemin, corps, {"Host": f"127.0.0.1:{self.port}", **entetes})
        r = c.getresponse()
        return r.status, r.read()

    def test_page_et_donnees(self):
        self.assertEqual(self.appel("GET", "/")[0], 200)
        self.assertEqual(self.appel("GET", "/api/etat")[0], 200)
        self.assertEqual(self.appel("GET", "/../config.json")[0], 404)
        self.assertEqual(self.appel("GET", "/api/bot?nom=nimporte")[0], 404)

    def test_un_autre_site_ne_peut_rien_faire(self):
        j = {"Content-Type": "application/json"}
        self.assertEqual(self.appel("POST", "/api/action", '{"action":"arreter"}', Origin="https://exemple.com", **j)[0], 403)
        self.assertEqual(self.appel("POST", "/api/action", '{"action":"arreter"}', **{"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(self.appel("GET", "/api/etat", Host="exemple.com")[0], 403)
        self.assertEqual(self.appel("POST", "/api/action", '{"action":"format"}', **j)[0], 404)
        self.assertEqual(self.appel("POST", "/api/reglages", json.dumps(envoi(capital_par_bot=-1)), **j)[0], 400)
        self.assertEqual(moteur.lire_json(moteur.RACINE / "config.json"), BASE)


if __name__ == "__main__":
    unittest.main()
