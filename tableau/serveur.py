"""Tableau de bord local, accessible uniquement depuis cet ordinateur. Usage : python tableau/serveur.py [--port 8765]"""
import argparse
import json
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from arene import bilan, moteur, reglages, temoins  # noqa: E402
from arene.cerveaux import apprenti  # noqa: E402

PORT = 8765
travail = {"nom": None, "sortie": "", "code": None}
verrou = threading.Lock()


def heberge_sur_github():
    if not (RACINE / ".git").exists() or (RACINE / "etat/.pc").exists():  # .pc : le secours PC a pris le relais
        return False
    r = subprocess.run(["git", "remote"], cwd=RACINE, capture_output=True, text=True)
    return bool(r.stdout.strip())


GITHUB = heberge_sur_github()


def apprentissage(cerveaux):
    """Ce que les deux bots qui apprennent savent aujourd'hui, et si ça leur sert."""
    m, sortie = moteur.lire_memoire(), {}
    if "apprenti" in cerveaux:
        a = m["apprenti"]
        eveil = a["attente"]["eveil"] if a["attente"] else None
        joue, (rival, preuve) = a["maitre"]["joue"], apprenti.candidat(a)
        apprend = apprenti.VITESSE[joue] > 0
        parts, s, h = apprenti.confiances(a, eveil, joue if apprend else rival), a["score"], a["historique"]
        pas = max(1, len(h) // 400)
        sortie["apprenti"] = {
            "joue": apprenti.decrire(joue), "apprend": bool(apprend), "candidat": apprenti.decrire(rival), "preuve": round(preuve, 3), "n": s["n"], "ecole": (a.get("ecole") or {}).get("n", 0), "historique": h[::pas] + (h[-1:] if h and (len(h) - 1) % pas else []),
            "sources": sorted(({"nom": apprenti.SOURCES[n], "crypto": parts["crypto"][n], "actions": parts["actions"][n], "note": s["sources"][n][0], "n": s["sources"][n][1]}
                               for i, n in enumerate(apprenti.NOMS) if eveil is None or eveil[i]), key=lambda x: -(x["crypto"] + x["actions"])),
        }
    if "ia_memoire" in cerveaux:
        i = m["ia"]
        sortie["ia"] = {"jeux": [{k: j[k] for k in ("id", "lecons", "methode", "statut", "ecart", "n")} for j in i["jeux"]][::-1], "actif": i["actif"], "notes": len(i["notes"])}
    return sortie


def etat(panier=None):
    """Tout ce que la page affiche, pour un seul panier. Les noms des bots y sont donnés sans le panier."""
    d = bilan.calculer()
    base = {"github": GITHUB, "travail": travail, "maintenant": int(time.time() * 1000), "backtest": moteur.lire_json(moteur.ETAT / "backtest.json")}
    if not d:
        return {**base, "partie": None}
    courbes, config = moteur.lire_lignes("courbes.jsonl"), moteur.lire_json(moteur.ETAT / "partie.json")["config"]
    paniers = list(moteur.paniers(config))
    panier = panier if panier in paniers else paniers[0]
    d["lignes"] = [{**l, "nom": moteur.nom_bot(l["cerveau"], l["profil"])} for l in d["lignes"] if l["panier"] == panier]
    d["verdicts"] = [v for v in d["verdicts"] if v["panier"] == panier]
    complet = {l["nom"]: moteur.nom_bot(l["cerveau"], l["profil"], panier) for l in d["lignes"]}
    capitaux = {l["nom"]: l["capital"] for l in d["lignes"]}
    pas = max(1, len(courbes) // 700)
    points = [c for i, c in enumerate(courbes) if i % pas == 0 or i == len(courbes) - 1]
    d["courbes"] = {"t": [c["t"] for c in points], "gains": {n: [round(100 * (c["valeurs"][complet[n]] / k - 1), 3) for c in points] for n, k in capitaux.items()}}
    # Zone du hasard : un repère par créneau de décision.
    reperes, zones = {}, {}
    for c in courbes:
        reperes.setdefault(c["creneau"], c)
    instants = [*reperes.values(), courbes[-1]] if courbes else []
    for profil in config["profils"]:
        noms = [f"{c}_{profil}" for c in config["cerveaux"]]
        series = [(bilan.variations_par_creneau(courbes, complet[n]), [c["frais"][complet[n]] for c in instants[1:]], capitaux[n]) for n in noms]
        zones[profil] = [[c["t"], *z] for c, z in zip(instants[1:], temoins.zone(series))]
    return {**base, **d, "panier": panier, "paniers": paniers, "zones": zones, "cerveaux": config["cerveaux"], "profils": config["profils"], "apprentissage": apprentissage(config["cerveaux"]), "creneaux_total": int(config["duree_jours"] * 24 / config["decision_heures"])}


def fiche(nom, panier):
    partie = moteur.lire_json(moteur.ETAT / "partie.json")
    nom += "" if panier == moteur.MIXTE else f"_{panier}"
    if not partie or nom not in partie["bots"]:
        return None
    b, courbes = partie["bots"][nom], moteur.lire_lignes("courbes.jsonl")
    prix = courbes[-1]["prix"] if courbes else {}
    avis = [a for a in moteur.lire_lignes("avis.jsonl") if a["cerveau"] == b["cerveau"]]
    config = partie["config"]
    permis = {a for m in moteur.paniers(config)[b.get("panier", moteur.MIXTE)] for a in config["actifs"][m]}
    return {
        "nom": nom, "suivis": partie["copie"].get("traders") if b["cerveau"] == "copie" else None,
        "positions": [{"actif": a, "montant": p["qte"] * prix[a], "entree": p["entree"], "prix": prix[a], "coupure": p["coupure"],
                       "gain": p["qte"] * (prix[a] - p["entree"])} for a, p in b["positions"].items()],
        "avis": {**avis[-1], "niveaux": {a: n for a, n in avis[-1]["niveaux"].items() if a in permis}} if avis else None, "nb_avis": len(avis),
        "journal": [l for l in moteur.lire_lignes("journal.jsonl") if l["bot"] == nom][-80:][::-1],
    }


def lancer(nom, arguments):
    """Lance une commande du moteur en arrière-plan ; une seule à la fois."""
    with verrou:
        if travail["nom"] and travail["code"] is None:
            return False
        travail.update(nom=nom, sortie="", code=None)

    def tourner():
        r = subprocess.run([sys.executable, "-m", "arene.moteur", *arguments], cwd=RACINE, capture_output=True, encoding="utf-8", errors="replace")
        travail.update(sortie=(r.stdout + r.stderr)[-1500:], code=r.returncode)

    threading.Thread(target=tourner, daemon=True).start()
    return True


ACTIONS = {
    "essai": ("Nouvelle partie d'essai", ["nouvelle", "essai"]), "officielle": ("Départ officiel", ["nouvelle", "officielle"]),
    "passage": ("Passage manuel", []), "arreter": ("Arrêt de la partie", ["arreter"]),
}


class Page(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def repondre(self, contenu, code=200, genre="application/json"):
        corps = contenu if isinstance(contenu, bytes) else json.dumps(contenu, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", f"{genre}; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src data:; form-action 'none'; frame-ancestors 'self' http://localhost:* http://127.0.0.1:*")
        self.end_headers()
        self.wfile.write(corps)

    def local(self):
        """Refuse les demandes venues d'un autre site ouvert dans le navigateur."""
        port = self.server.server_address[1]
        permis = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origine = self.headers.get("Origin")
        return self.headers.get("Host") in permis and (origine is None or urlparse(origine).netloc in permis)

    def do_GET(self):
        if not self.local():
            return self.repondre({"erreur": "accès refusé"}, 403)
        u = urlparse(self.path)
        try:
            if u.path == "/":
                return self.repondre((RACINE / "tableau/index.html").read_bytes(), genre="text/html")
            if u.path == "/api/etat":
                return self.repondre(etat(parse_qs(u.query).get("panier", [None])[0]))
            if u.path == "/api/reglages":
                return self.repondre(moteur.lire_json(RACINE / "config.json"))
            if u.path == "/api/bot":
                f = fiche(*(parse_qs(u.query).get(k, [d])[0] for k, d in (("nom", ""), ("panier", moteur.MIXTE))))
                return self.repondre(f or {"erreur": "bot inconnu"}, 200 if f else 404)
        except Exception as e:
            return self.repondre({"erreur": f"{type(e).__name__} : {e}"}, 500)
        self.repondre({"erreur": "introuvable"}, 404)

    def do_POST(self):
        if not self.local() or not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self.repondre({"erreur": "accès refusé"}, 403)
        try:
            recu = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 100_000)))
            if self.path == "/api/reglages":
                config, avertissements = reglages.verifier(recu, moteur.lire_json(RACINE / "config.json"))
                moteur.ecrire_json(RACINE / "config.json", config)
                return self.repondre({"ok": True, "avertissements": avertissements})
            if self.path == "/api/action" and recu.get("action") in ACTIONS:
                if GITHUB:
                    return self.repondre({"erreur": "La partie tourne sur GitHub : lance cette action depuis l'onglet Actions de ton dépôt."}, 409)
                if not lancer(*ACTIONS[recu["action"]]):
                    return self.repondre({"erreur": "Une action est déjà en cours."}, 409)
                return self.repondre({"ok": True})
        except reglages.ReglageInvalide as e:
            return self.repondre({"erreur": str(e)}, 400)
        except (KeyError, TypeError, ValueError) as e:
            return self.repondre({"erreur": f"Réglage incomplet ou illisible : {e}"}, 400)
        self.repondre({"erreur": "introuvable"}, 404)


def suivre_github():
    """Récupère les derniers résultats toutes les 3 minutes, sans jamais écraser un fichier local."""
    while True:
        subprocess.run(["git", "pull", "--ff-only", "--quiet"], cwd=RACINE, capture_output=True)
        time.sleep(180)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--port", type=int, default=PORT)
    a.add_argument("--etat", help="autre dossier d'état, pour la démonstration")
    a.add_argument("--sans-navigateur", action="store_true")
    o = a.parse_args()
    if o.etat:
        moteur.ETAT, GITHUB = Path(o.etat).resolve(), False
    if GITHUB:
        threading.Thread(target=suivre_github, daemon=True).start()
    serveur = ThreadingHTTPServer(("127.0.0.1", o.port), Page)
    print(f"Tableau de bord : http://127.0.0.1:{o.port}  (ferme cette fenêtre pour l'arrêter)", flush=True)
    if not o.sans_navigateur:
        webbrowser.open(f"http://127.0.0.1:{o.port}")
    serveur.serve_forever()
