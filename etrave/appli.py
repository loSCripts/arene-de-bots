"""Prépare les résultats pour l'application du téléphone.   python -m etrave.appli DOSSIER [--etat DOSSIER]"""
import argparse
import copy
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

from fanal import publier as fanal
from outils import ecrans

from . import bots, bourse, moteur, prix

SOURCE = Path(__file__).parent.parent / "appli"
PREUVES = Path(__file__).parent.parent / "recherche" / "confirmation.json"
EXAMEN = {"ancre": "Patient", "boussole": "Moyenne longue", "voile": "Volatilité maîtrisée", "sillage": "Deux moyennes (Zipline)", "radar": "Croisement de moyennes (Lean)", "courant": "Élan", "equipage": "Formule prudente"}
NIVEAUX = {"prudent": "Prudent", "equilibre": "Équilibré", "offensif": "Offensif"}
SEANCES, ORDRES, PAR_BOT = 15, 150, 10  # séances annoncées d'avance, derniers ordres gardés, puis par bot


def version():
    """Numéro de la dernière application Android en ligne, pour proposer la mise à jour."""
    return json.loads((SOURCE / "version.json").read_text("utf-8"))["apk"]


def interface():
    """La liste des écrans et leur empreinte : l'application Android s'en sert pour se mettre à jour sans réinstaller."""
    return ecrans.liste(SOURCE, sauf=("sw.js",))


def preuves():
    """Ce que chaque bot aurait fait depuis 1928 : gain par an, pire baisse, part des périodes de 12 mois gagnantes, pire période, gain par an depuis 2016, et chaque année."""
    e = json.loads(PREUVES.read_text("utf-8"))["equipe"]
    court = lambda x: [*(round(x["tout"][k], 3) for k in ("gain_an", "pire_baisse", "douze_mois_gagnants", "pire_12_mois")), round(x["suite"]["gain_an"], 3), [round(g, 3) for g in x["annees"].values()]]
    return {"depuis": int(next(iter(e["niveaux"]["Prudent"]["annees"]))), "niveaux": {n: court(e["niveaux"][x]) for n, x in NIVEAUX.items()},
            "bots": {f"{b}-{n}": court(e["membres"][x][EXAMEN[b]]) for b in bots.BOTS for n, x in NIVEAUX.items()}}


def avenir(partie):
    """Les ordres qui partiraient si la bourse ouvrait aux derniers prix connus."""
    sortie = []
    for nom, b in partie["bots"].items():
        p = {t: partie["prix"].get(t, 1.0) for t in {**b["positions"], **b["cibles"]}}
        sortie += [[nom, o["titre"], o["montant"], o["raison"]] for o in moteur.ouvrir(copy.deepcopy(b), p, p, {}, "", partie["jour"])]
    return sortie


def resume(partie, maintenant, direct=None):
    """Tout ce que l'application affiche. direct : ce que rend prix.direct(), ou None s'il ne répond pas."""
    courbes, ordres = moteur.lire("courbes.jsonl"), moteur.lire("ordres.jsonl")
    temps, vifs = direct or ([], {})
    seance = str(datetime.fromtimestamp(temps[0] / 1000, timezone.utc).date()) if temps else ""  # le jour de ces derniers prix
    raisons = {}
    numero = lambda r: raisons.setdefault(r, len(raisons))

    def nombre(t, v):
        """Combien d'actions. Une entreprise qui divise ses actions change leur prix : les cotations le montrent avant que le moteur ne compte la séance."""
        connu = partie["prix"][t]
        r = connu / vifs[t]["veille"] if t in vifs and seance > max(partie["jour"], partie["ouverte"] or "") else 1
        return round(v / connu * (1 if 0.8 < r < 1.25 else r), 8)

    jours, d = [], prix.date.fromisoformat(partie["jour"])  # les séances pas encore comptées, puis les suivantes
    while len(jours) < SEANCES or jours[-1][2] < maintenant:
        d = bourse.suivante(d)
        jours.append([str(d), *bourse.horaires(d)])
    vus, garde = {}, []
    for o in reversed(ordres):
        vus[o["bot"]] = vus.get(o["bot"], 0) + 1
        if len(garde) < ORDRES or vus[o["bot"]] <= PAR_BOT:
            garde.append([o["jour"], o["bot"], o["titre"], o["montant"], o["prix"], o["gain"], numero(o["raison"])])
    fiches = {}
    for nom, b in partie["bots"].items():
        fiches[nom] = {"argent": round(b["argent"], 4), "positions": [[t, nombre(t, v), round(mise, 2)] for t, (v, mise) in b["positions"].items()],
                       "valeurs": [round(c["valeurs"][nom], 2) for c in courbes], "ordres": b["ordres"], **{k: round(b[k], 2) for k in ("frais", "dividendes", "interets")}, "pire_baisse": round(b["pire_baisse"], 4),
                       "avis": [[t, round(part, 4), numero(r), soir] for t, (part, r, soir) in b["cibles"].items()]}
    prevus = [[n, t, m, numero(r)] for n, t, m, r in avenir(partie)]
    titres = list(dict.fromkeys(["SPY", "QQQ", "VTI", *(p[0] for f in fiches.values() for p in f["positions"]), *(o[1] for o in prevus)]))
    # une séance déjà comptée garde ses prix officiels de clôture ; sinon, ce sont les derniers échanges
    officiel = {} if seance > partie["jour"] else partie["prix"]
    connu = {t: [officiel.get(t, vifs[t]["dernier"]), vifs[t]["veille"]] if t in vifs else [partie["prix"][t]] * 2 for t in titres if t in vifs or t in partie["prix"]}
    minutes = None
    if temps and all(p[0] in vifs for f in fiches.values() for p in f["positions"]):
        minutes = {"t": temps, "bots": {n: [round(f["argent"] + sum(q * vifs[t]["points"][i] for t, q, _ in f["positions"]), 2) for i in range(len(temps))] for n, f in fiches.items()}}
    return {"maj": maintenant, "apk": version(), "capital": partie["capital"], "debut": partie["debut"], "jour": partie["jour"], "ouverte": partie["ouverte"], "seances": jours, "taux": round(partie["taux"], 5),
            "t": [bourse.horaires(prix.date.fromisoformat(c["jour"]))[1] for c in courbes], "prix": {t: [round(x, 4) for x in p] for t, p in connu.items()}, "bots": fiches, "minutes": minutes,
            "ordres": garde, "avenir": prevus, "raisons": list(raisons), "noms": {t: bots.NOMS.get(t, t) for t in dict.fromkeys([*titres, *(o[2] for o in garde), *(a[0] for f in fiches.values() for a in f["avis"])])},
            "chef": moteur.lire("chef.json"), "preuves": preuves(), "avant": avant()}


def ancienne():
    """La première partie, avec les cryptos, finie le 31/12/2026. Les applications Android pas encore mises à jour la lisent toujours."""
    f = SOURCE / "ancienne.json"
    return json.loads(f.read_text("utf-8")) if f.exists() else None


def avant():
    """Son résultat final, sans les témoins : [gain, argent de départ]."""
    l = [b for b in (ancienne() or {"bots": {}})["bots"].values() if b["cerveau"] != "tranquille"]
    return [round(sum(b["valeur"] - b["capital"] for b in l), 2), sum(b["capital"] for b in l)] if l else None


def total(d):
    """L'argent fictif de tous les bots ensemble : c'est tout ce que Fanal en lit."""
    vaut = lambda f, k: f["argent"] + sum(q * d["prix"][t][k] for t, q, _ in f["positions"])
    valeur, capital = sum(vaut(f, 0) for f in d["bots"].values()), d["capital"] * len(d["bots"])
    veille = sum(f["valeurs"][-2 if len(f["valeurs"]) > 1 and d["ouverte"] == d["jour"] else -1] for f in d["bots"].values())
    return {"maj": d["maj"], "total": round(valeur, 2), "capital": capital, "gain": round(valeur - capital, 2), "jour": round(valeur - veille, 2), "bots": len(d["bots"])}


def _ecrire(f, d):
    f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), "utf-8", newline="\n")


def publier(dossier, maintenant=None):
    """Copie l'application dans `dossier`, y ajoute les derniers résultats, et Fanal à côté."""
    dossier, partie = Path(dossier), moteur.lire("partie.json")
    if dossier.resolve() != SOURCE.resolve():
        shutil.copytree(SOURCE, dossier, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.json"))
    d = {"maj": int(1000 * time.time()), "apk": version(), "bots": None}
    if partie:
        d = resume(partie, maintenant or d["maj"], prix.direct(list(dict.fromkeys(["SPY", "QQQ", "VTI", *sorted(moteur.suivis(partie))]))))
        _ecrire(dossier / "resume.json", total(d))
    _ecrire(dossier / "bourse.json", d)
    _ecrire(dossier / "interface.json", interface())
    if a := ancienne():
        _ecrire(dossier / "donnees.json", {**a, "maj": d["maj"], "apk": version()})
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
