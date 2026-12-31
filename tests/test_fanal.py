"""La boîte de Fanal : messages, réponses, quota, et modifications des écrans. Un faux Claude répond, le dépôt git est vrai."""
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ICI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ICI / "fanal/boite"))
import atelier  # noqa: E402
import travail  # noqa: E402


def git(*mots, ou):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false", *mots], cwd=ou, check=True, capture_output=True, encoding="utf-8").stdout.strip()


class FauxClaude:
    """Rend les réponses prévues, dans l'ordre. Une exception prévue est levée ; une fonction reçoit (texte, dossier)."""
    reponses, dits, ouverts = [], [], 0

    def __init__(self, systeme, schema, modele=None, dossier=None, outils=()):
        self.dossier = dossier
        FauxClaude.ouverts += 1

    def dire(self, texte, delai=60):
        FauxClaude.dits.append(texte)
        r = FauxClaude.reponses.pop(0)
        r = r(texte, self.dossier) if callable(r) else r
        if isinstance(r, Exception):
            raise r
        return r

    def fermer(self):
        FauxClaude.ouverts -= 1


class AvecBoite(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        git("init", "-q", "--bare", "-b", "main", "boite.git", ou=self.d)
        git("clone", "-q", "boite.git", "tel", ou=self.d)
        self.tel = self.d / "tel"
        (self.tel / "travail.py").write_text("# le programme\n", "utf-8")
        git("add", "-A", ou=self.tel)
        git("commit", "-qm", "départ", ou=self.tel)
        git("push", "-q", "origin", "HEAD:main", "HEAD:entree", ou=self.tel)
        FauxClaude.reponses, FauxClaude.dits, FauxClaude.ouverts = [], [], 0
        p = mock.patch.object(travail, "Claude", FauxClaude)
        p.start()
        self.addCleanup(p.stop)
        self.nouvelle()

    def nouvelle(self):
        """Comme GitHub : une copie neuve du dépôt à chaque réveil."""
        c = self.d / f"copie{time.time_ns()}"
        git("clone", "-q", "--depth=1", "-b", "main", (self.d / "boite.git").as_uri(), c.name, ou=self.d)
        self.boite = travail.Boite(c)
        self.travail = travail.Travail(self.boite)

    def poster(self, *messages, dossier="m"):
        git("fetch", "-q", "origin", "entree", ou=self.tel)
        git("checkout", "-q", "--detach", "FETCH_HEAD", ou=self.tel)
        for m in messages:
            f = self.tel / dossier / f"{m['id']}.json"
            f.parent.mkdir(exist_ok=True)
            f.write_text(json.dumps({"t": time.time() * 1000, **m}), "utf-8")
        git("add", "-A", ou=self.tel)
        git("commit", "-qm", "message", ou=self.tel)
        git("push", "-q", "origin", "HEAD:entree", ou=self.tel)

    def recu(self, nom):
        git("fetch", "-q", "origin", "+reponses:refs/remotes/origin/reponses", ou=self.tel)
        return json.loads(git("show", f"origin/reponses:{nom}", ou=self.tel))

    def branche(self, nom):
        git("fetch", "-q", "origin", f"+{nom}:refs/remotes/origin/{nom}", ou=self.tel)
        return git("ls-tree", "-r", "--name-only", f"origin/{nom}", ou=self.tel).split()

    def tourner(self):
        return [self.travail.traiter(m) for m in self.boite.messages()]


class TestBoite(AvecBoite):
    def test_messages_dans_l_ordre_et_une_seule_fois(self):
        self.poster({"id": "b", "t": 2, "genre": "resume"}, {"id": "a", "t": 1, "genre": "resume"}, {"id": "../x", "t": 0, "genre": "resume"} | {"id": "c c"})
        self.assertEqual([m["id"] for m in self.boite.messages()], ["a", "b"])
        self.assertEqual(self.boite.messages(), [])
        self.poster({"id": "d", "genre": "fin"}, dossier="reveil")
        self.assertEqual([m["id"] for m in self.boite.messages()], ["d"])

    def test_ranger_efface_tout_sauf_les_reponses(self):
        self.poster({"id": "a", "genre": "resume", "donnees": "journée"})
        FauxClaude.reponses = [{"texte": "Belle journée.", "actions": []}]
        self.assertEqual(self.tourner(), [True])
        self.assertTrue(self.boite.ranger(False))
        self.assertEqual(self.branche("entree"), ["travail.py"])
        self.assertEqual(self.branche("reponses"), ["r/a.json"])
        self.assertEqual(git("rev-list", "--count", "origin/reponses", ou=self.tel), "1")
        self.assertEqual(self.recu("r/a.json")["texte"], "Belle journée.")

    def test_un_message_arrive_au_dernier_moment(self):
        self.boite.messages()
        self.poster({"id": "tard", "genre": "resume", "donnees": ""})
        self.assertFalse(self.boite.ranger(False))
        self.assertEqual([m["id"] for m in self.boite.messages()], ["tard"])


class TestTravail(AvecBoite):
    def test_conversation(self):
        dit = {"texte": "Alors ?", "actions": [], "fin": False}
        FauxClaude.reponses = [dit, dit, {**dit, "fin": True}]
        self.poster({"id": "s-0", "genre": "tour", "sujet": "ma journée", "contexte": "Prénom : Sam"}, dossier="reveil")
        self.poster({"id": "s-1", "genre": "tour", "sujet": "ma journée", "historique": [["fanal", "Alors ?"], ["moi", "ça avance"]], "appel": "Toi : Salut"})
        self.assertEqual(self.tourner(), [True, True])
        self.assertIn("Prénom : Sam", FauxClaude.dits[0])
        self.assertIn("Réponse : ça avance", FauxClaude.dits[1])
        self.assertIn("Toi : Salut", FauxClaude.dits[1])
        self.assertEqual(FauxClaude.ouverts, 1)  # le même Claude tout au long de l'appel
        self.assertTrue(self.travail.en_appel)
        self.poster({"id": "s-2", "genre": "tour", "historique": [["moi", "non merci"]], "dernier": True})
        self.tourner()
        self.assertIn("conclus en une phrase", FauxClaude.dits[2])
        self.assertFalse(self.travail.en_appel)
        self.poster({"id": "s-fin", "genre": "fin"})
        self.tourner()
        self.assertEqual(FauxClaude.ouverts, 0)

    def test_claude_reprend_apres_une_coupure(self):
        FauxClaude.reponses = [travail.Panne("coupé"), {"texte": "Reprenons.", "actions": [], "fin": False}]
        self.poster({"id": "s-0", "genre": "tour", "contexte": "Prénom : Sam"})
        self.tourner()
        self.assertEqual(self.recu("r/s-0.json")["etat"], "panne")
        self.poster({"id": "s-1", "genre": "tour", "historique": [["moi", "tu es là ?"]]})
        self.tourner()
        self.assertIn("Prénom : Sam", FauxClaude.dits[1])
        self.assertEqual(self.recu("r/s-1.json")["texte"], "Reprenons.")

    def test_quota_atteint_puis_revenu(self):
        fin = 1000 * (time.time() + 3600)
        FauxClaude.reponses = [travail.Limite(fin), {"texte": "Je t'ai lu.", "actions": []}]
        self.poster({"id": "d", "genre": "discussion", "donnees": "…"})
        self.assertEqual(self.tourner(), [False])
        self.assertEqual((self.recu("r/d.json")["etat"], self.recu("r/d.json")["reprise"]), ("limite", int(fin)))
        self.assertTrue(self.boite.ranger(True))
        self.assertIn("m/d.json", self.branche("entree"))  # le message attend la fin du quota
        self.nouvelle()
        self.assertEqual(self.tourner(), [True])
        self.assertEqual(self.recu("r/d.json")["texte"], "Je t'ai lu.")
        self.assertEqual(self.recu("avis.json")["route"], "journal")  # le téléphone préviendra

    def test_une_panne_ne_bloque_pas_les_autres(self):
        FauxClaude.reponses = [ValueError("oups"), {"texte": "Bien.", "actions": []}]
        self.poster({"id": "a", "t": 1, "genre": "resume", "donnees": ""}, {"id": "b", "t": 2, "genre": "resume", "donnees": ""})
        self.assertEqual(self.tourner(), [True, True])
        self.assertEqual((self.recu("r/a.json")["etat"], self.recu("r/b.json")["etat"]), ("panne", "ok"))

    def test_demande_de_donnees(self):
        FauxClaude.reponses = [{"genre": "donnees", "texte": "C'est fait.", "actions": [{"type": "heure_appel", "heure": "20:00"}]}]
        self.poster({"id": "d", "genre": "demande", "texte": "appelle-moi à 20 h", "donnees": "…"})
        self.tourner()
        r = self.recu("r/d.json")
        self.assertEqual((r["genre"], r["actions"][0]["heure"]), ("donnees", "20:00"))
        self.assertEqual(self.recu("avis.json")["route"], "ia")


class TestAtelier(AvecBoite):
    """Les modifications d'écrans, avec une petite version publique."""

    def setUp(self):
        super().setUp()
        self.public = self.d / "public"
        (self.public / "fanal/ecrans").mkdir(parents=True)
        (self.public / "fanal/tests").mkdir()
        self.officiel("app.js", "un\ndeux\ntrois\nquatre\ncinq\n")
        self.officiel("app.css", "a\n")
        git("init", "-q", "-b", "main", ou=self.public)
        self.publier()
        self.maux = []
        for quoi, par in (("PUBLIC", str(self.public)), ("controler", lambda *x: self.maux.pop(0) if self.maux else []), ("photographier", lambda e, r, image: True)):
            p = mock.patch.object(atelier, quoi, par)
            p.start()
            self.addCleanup(p.stop)

    def officiel(self, nom, texte):
        (self.public / "fanal/ecrans" / nom).write_text(texte, "utf-8", newline="\n")

    def publier(self):
        (self.public / "fanal/tests/x.test.mjs").write_text("", "utf-8")
        git("add", "-A", ou=self.public)
        git("commit", "-qm", "version", ou=self.public)

    def demander(self, i, a, b, ecrans="", fichier="app.js", t=None):
        """Une demande où Claude remplace `a` par `b`."""
        def modifie(texte, dossier):
            f = dossier / "ecrans" / fichier
            self.vu = f.read_text("utf-8")
            f.write_text(self.vu.replace(a, b), "utf-8", newline="\n")
            return {"possible": True, "texte": "Voilà.", "routes": ["accueil"]}
        FauxClaude.reponses = [{"genre": "ecrans", "texte": "", "actions": []}, modifie] + [{"possible": True, "texte": "Voilà.", "routes": ["accueil"]}] * 3
        self.poster({"id": i, "genre": "demande", "texte": "change", "donnees": "", "ecrans": ecrans, **({"t": t} if t else {})})
        self.tourner()
        r = self.recu(f"r/{i}.json")
        self.assertEqual(r["etat"], "ok", r.get("erreur"))
        self.assertEqual(r["version"], self.recu("ecrans/interface.json")["version"])
        return r["version"], git("show", "origin/reponses:ecrans/app.js", ou=self.tel)

    def test_les_modifications_s_ajoutent_et_suivent_les_nouvelles_versions(self):
        v1, ecran = self.demander("d1", "un\n", "UN\n")
        self.assertEqual(ecran, "UN\ndeux\ntrois\nquatre\ncinq")
        self.officiel("app.js", "un\ndeux\ntrois\nquatre\nCINQ\n")
        self.officiel("neuf.js", "nouveau\n")
        self.publier()
        v2, ecran = self.demander("d2", "trois", "TROIS", ecrans=v1)
        self.assertEqual(ecran, "UN\ndeux\nTROIS\nquatre\nCINQ")  # l'ancienne demande, la nouvelle, et la version officielle
        self.assertIn("neuf.js", self.recu("ecrans/interface.json")["fichiers"])
        _, ecran = self.demander("d3", "deux", "DEUX", ecrans=v1)  # revenu aux écrans d'avant : on repart de ceux-là
        self.assertEqual(ecran, "UN\nDEUX\ntrois\nquatre\nCINQ")
        _, ecran = self.demander("d4", "deux", "DEUX", ecrans="")  # revenu aux écrans d'origine
        self.assertEqual(ecran, "un\nDEUX\ntrois\nquatre\nCINQ")

    def test_deux_demandes_a_la_suite(self):
        t = time.time() * 1000
        self.demander("d1", "un\n", "UN\n", t=t)
        _, ecran = self.demander("d2", "deux", "DEUX", ecrans="", t=t + 1)  # envoyée avant que la première soit prête
        self.assertEqual(ecran, "UN\nDEUX\ntrois\nquatre\ncinq")

    def test_un_conflit_est_confie_a_claude(self):
        v1, _ = self.demander("d1", "deux", "DEUX")
        self.officiel("app.js", "un\nd e u x\ntrois\nquatre\ncinq\n")
        self.publier()
        self.demander("d2", "cinq", "CINQ", ecrans=v1)
        self.assertIn("<<<<<<< écrans modifiés", self.vu)
        self.assertIn("se gênent dans app.js", FauxClaude.dits[-2])

    def test_controles_rates(self):
        self.maux = [["app.js : faute"]]
        self.demander("d1", "un\n", "UN\n")
        self.assertIn("app.js : faute", FauxClaude.dits[2])
        self.maux = [["encore"]] * 9
        FauxClaude.reponses = [{"genre": "ecrans", "texte": "", "actions": []}] + [{"possible": True, "texte": "", "routes": []}] * 5
        self.poster({"id": "d2", "genre": "demande", "texte": "x", "donnees": ""})
        self.tourner()
        self.assertEqual(self.recu("r/d2.json")["etat"], "panne")

    def test_impossible(self):
        FauxClaude.reponses = [{"genre": "ecrans", "texte": "", "actions": []}, {"possible": False, "texte": "Le téléphone ne sait pas le faire.", "routes": []}]
        self.poster({"id": "d1", "genre": "demande", "texte": "x", "donnees": ""})
        self.tourner()
        self.assertEqual((self.recu("r/d1.json")["genre"], self.recu("r/d1.json")["texte"]), ("impossible", "Le téléphone ne sait pas le faire."))
        self.assertNotIn("ecrans/interface.json", self.branche("reponses"))


class TestPassage(AvecBoite):
    def test_du_message_a_la_reponse_avec_un_jeton_coupe(self):
        """Tout le programme, comme chez GitHub : il lit, répond, range et s'arrête tout seul."""
        self.poster({"id": "p", "genre": "resume", "donnees": "journée"}, dossier="reveil")
        vus = []
        FauxClaude.reponses = [lambda *_: vus.append(travail.os.environ["CLAUDE_CODE_OAUTH_TOKEN"]) or {"texte": "Bien reçu.", "actions": []}]
        copie = self.d / "github"
        git("clone", "-q", "--depth=1", "-b", "main", (self.d / "boite.git").as_uri(), copie.name, ou=self.d)
        with mock.patch.dict(travail.os.environ, {"FANAL_DEPOT": str(copie), "CLAUDE_CODE_OAUTH_TOKEN": "abc-\n123"}), mock.patch.object(travail, "REPOS", 0.5):
            travail.principal()
        self.assertEqual(vus, ["abc-123"])
        self.assertEqual(self.recu("r/p.json")["texte"], "Bien reçu.")
        self.assertEqual(self.branche("entree"), ["travail.py"])


class Jeton(unittest.TestCase):
    def test_un_jeton_coupe_en_deux_lignes_est_recolle(self):
        for colle in ("abc-123_XYZ", "abc-\n123_XYZ\n", " abc-\r\n  123_XYZ "):
            with mock.patch.dict(travail.os.environ, {"CLAUDE_CODE_OAUTH_TOKEN": colle}):
                travail.nettoyer_jeton()
                self.assertEqual(travail.os.environ["CLAUDE_CODE_OAUTH_TOKEN"], "abc-123_XYZ")

    def test_sans_jeton_on_le_dit(self):
        with mock.patch.dict(travail.os.environ, {"CLAUDE_CODE_OAUTH_TOKEN": "", "GITHUB_ACTIONS": "true"}), mock.patch("builtins.print") as dire:
            travail.nettoyer_jeton()
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", dire.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
