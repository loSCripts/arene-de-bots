"""Prépare les résultats pour l'application du téléphone. Usage : python -m arene.appli DOSSIER [--etat DOSSIER]"""
import argparse
import shutil
import time
from pathlib import Path

from fanal import publier as fanal
from outils import ecrans

from . import bilan, moteur
from .cerveaux import apprenti

SOURCE = moteur.ETAT.parent / "appli"
POINTS, ORDRES, ORDRES_PAR_BOT = 240, 80, 8  # derniers ordres gardés : par panier, puis par bot


def _alleger(liste, maximum):
    """Garde au plus `maximum` éléments, régulièrement espacés, dernier compris."""
    if len(liste) <= maximum:
        return liste
    return [liste[round(i * (len(liste) - 1) / (maximum - 1))] for i in range(maximum)]


def _ordres(journal, panier_de):
    """Les derniers ordres de chaque panier, plus les derniers de chacun. Les raisons, souvent répétées, sont rangées à part."""
    journal = sorted(journal, key=lambda l: -l["t"])
    vus, garde = {}, []
    for l in (l for l in journal if not l["bot"].startswith("tranquille")):
        panier = panier_de[l["bot"]]
        vus[l["bot"]], vus[panier] = vus.get(l["bot"], 0) + 1, vus.get(panier, 0) + 1
        if vus[panier] <= ORDRES or vus[l["bot"]] <= ORDRES_PAR_BOT:
            garde.append(l)
    motifs = {}
    return [[l["t"], l["bot"], l["actif"], l["sens"], round(l["montant"], 2), l["prix"], round(l["gain"], 2),
             motifs.setdefault(l["motif"], len(motifs))] for l in garde], list(motifs)


def version():
    """Numéro de la dernière application Android en ligne, pour proposer la mise à jour."""
    return moteur.lire_json(SOURCE / "version.json", {"apk": 0})["apk"]


def interface():
    """La liste des écrans et leur empreinte : l'application Android s'en sert pour se mettre à jour sans réinstaller."""
    return ecrans.liste(SOURCE, sauf=("sw.js",))


def resume():
    d = bilan.calculer()
    if not d:
        return {"maj": int(time.time() * 1000), "partie": None, "apk": version()}
    partie, courbes = moteur.lire_json(moteur.ETAT / "partie.json"), moteur.lire_lignes("courbes.jsonl")
    config, prix = partie["config"], courbes[-1]["prix"] if courbes else {}
    points = _alleger(courbes, POINTS)
    bots = {}
    for l in d["lignes"]:
        b = partie["bots"][l["nom"]]
        bots[l["nom"]] = {
            **{k: l[k] for k in ("cerveau", "profil", "panier", "capital", "ordres", "arret")},
            **{k: round(l[k], 3) for k in ("valeur", "pire_baisse_pct", "frais", "engage_pct")},
            "especes": round(b["especes"], 4),
            "valeurs": [l["capital"], *(round(c["valeurs"][l["nom"]], 2) for c in points)],
            "positions": [[a, round(p["qte"] * prix[a], 2), round(p["qte"] * (prix[a] - p["entree"]), 2), p["entree"], prix[a], p["coupure"], p["qte"]]
                          for a, p in b["positions"].items() if a in prix],
        }
    avis = {}
    for a in moteur.lire_lignes("avis.jsonl"):
        avis[a["cerveau"]] = {"t": a["t"], "niveaux": a["niveaux"], "raisons": a["raisons"]}
    ordres, motifs = _ordres(moteur.lire_lignes("journal.jsonl"), {n: b["panier"] for n, b in bots.items()})
    memoire, appris = moteur.lire_memoire(), {}
    if "apprenti" in config["cerveaux"]:
        joue = memoire["apprenti"]["maitre"]["joue"]
        appris["apprenti"] = {"utilise": bool(apprenti.VITESSE[joue] > 0), "preuve": round(apprenti.candidat(memoire["apprenti"])[1], 2)}
    if "ia_memoire" in config["cerveaux"]:
        jeu = next((j for j in memoire["ia"]["jeux"] if j["id"] == memoire["ia"]["actif"]), None)
        appris["lecons"] = jeu["lecons"] if jeu else []
    return {
        "maj": int(time.time() * 1000), "apk": version(), "partie": d["partie"], "decisions": d["sante"]["decisions"], "actifs": moteur.tous_actifs(config),
        "paniers": {p: [a for m in marches for a in config["actifs"][m]] for p, marches in moteur.paniers(config).items()}, "prix": prix, "duree_jours": config["duree_jours"],
        "cerveaux": config["cerveaux"], "profils": config["profils"], "t": [partie["debut"], *(c["t"] for c in points)],
        "bots": bots, "avis": avis, "ordres": ordres, "motifs": motifs, "appris": appris,
        "verdicts": [{k: v[k] for k in ("cerveau", "panier", "verdict")} for v in d["verdicts"]],
    }


def total(d):
    """L'argent fictif de tous les bots ensemble : c'est tout ce que Fanal en lit."""
    bots = [b for b in d.get("bots", {}).values() if b["cerveau"] != moteur.TEMOIN]
    capital, valeur = sum(b["capital"] for b in bots), sum(b["valeur"] for b in bots)
    veille = max((i for i, t in enumerate(d.get("t", [])) if t <= d["maj"] - 24 * 3600 * 1000), default=0)
    return {"maj": d["maj"], "total": round(valeur, 2), "capital": capital, "gain": round(valeur - capital, 2), "jour": round(valeur - sum(b["valeurs"][veille] for b in bots), 2)}


def publier(dossier):
    """Copie l'application dans `dossier`, y ajoute les derniers résultats, et Fanal à côté."""
    dossier = Path(dossier)
    if dossier.resolve() != SOURCE.resolve():
        shutil.copytree(SOURCE, dossier, dirs_exist_ok=True, ignore=shutil.ignore_patterns("donnees.json", "interface.json"))
    d = resume()
    moteur.ecrire_json(dossier / "donnees.json", d, serre=True)
    moteur.ecrire_json(dossier / "resume.json", total(d), serre=True)
    moteur.ecrire_json(dossier / "interface.json", interface(), serre=True)
    if (fanal.ICI / "fanal.apk").exists():
        fanal.publier(dossier / "fanal")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("dossier")
    a.add_argument("--etat", help="autre dossier d'état, pour la démonstration")
    o = a.parse_args()
    if o.etat:
        moteur.ETAT = Path(o.etat).resolve()
    publier(o.dossier)
