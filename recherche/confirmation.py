"""Contre-examen : les méthodes encore en course, sur des marchés jamais regardés, selon REGLES-EXAMEN.md.

python -m recherche.confirmation           les 11 méthodes, une par une
python -m recherche.confirmation equipe    l'équipe des méthodes confirmées, le chef et les niveaux de risque
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from arene import methodes as m
from recherche import donnees, moteur
from recherche.examen import FRAIS, TOUTES

JOUR = lambda d: int(np.datetime64(d, "D").astype(int))
AVANT = ("1926-07-01", "1970-01-01")
APRES = ("1970-01-01", "2027-01-01")
TOUT = ("1926-07-01", "2027-01-01")
MARCHE = [("marche", AVANT), ("monde", APRES)]
TITRES10, TITRES49 = [("secteurs10", AVANT), ("secteurs10", APRES)], [("secteurs49", AVANT), ("secteurs49", APRES)]
# méthode : (ses deux terrains, ce qui change par rapport au premier examen)
CANDIDATS = {
    "Moyenne longue": (MARCHE, {}), "Volatilité maîtrisée": (MARCHE, {}), "Deux moyennes (Zipline)": (MARCHE, {}),
    "Croisement de moyennes (Lean)": (MARCHE, {}), "Carver (pysystemtrade)": (MARCHE, {}),
    "Élan": (TITRES10, {}), "Rotation des secteurs (Quantpedia)": (TITRES10, {}),
    "Records": (TITRES49, {}), "Formule prudente": (TITRES49, dict(garde=5)), "Actions calmes (Quantpedia)": (TITRES49, {}), "OLMAR (Zipline)": (TITRES49, {}),
}
NIVEAUX = {"Prudent": 0.5, "Équilibré": 1.0, "Offensif": 1.5}


@lru_cache(maxsize=None)
def terrain(nom):
    """Jours, prix, taux annuel des bons du Trésor."""
    if nom == "monde":
        liste = [t for t in donnees.MONDE if t.replace("^", "_") in donnees.noms("actions")]
        j, g = donnees.grille(liste, JOUR("1970-01-01"))
        g["cloture"][j < JOUR("1995-01-01"), liste.index("^BVSP")] = np.nan  # hyperinflation
        for k in ("haut", "bas"):
            g[k][~np.isfinite(g["cloture"])] = np.nan
        g["ouverture"] = g["cloture"]  # exécution à la clôture du lendemain
        return j, g, np.zeros(len(j))
    jt, titres, v = donnees.francais("F-F_Research_Data_Factors_daily")
    taux = v[:, titres.index("RF")] * 252
    if nom == "marche":
        j, r = jt, (v[:, titres.index("Mkt-RF")] + v[:, titres.index("RF")])[:, None]
    else:
        j, _, r = donnees.francais(nom.replace("secteurs", "") + "_Industry_Portfolios_daily")
        taux = taux[np.minimum(np.searchsorted(jt, j), len(jt) - 1)]
    cote = np.cumsum(np.isfinite(r), 0) > 0
    C = np.where(cote, 100 * np.cumprod(1 + np.nan_to_num(r), 0), np.nan)
    veille = np.concatenate([C[:1], C[:-1]])
    pas = np.abs(C - veille)
    return j, {"cloture": C, "ouverture": C, "haut": np.fmax(C, veille) + 0.2 * pas, "bas": np.fmin(C, veille) - 0.2 * pas, "volume": np.ones_like(C)}, taux


def simuler(w, C, taux, taille=1.0, frais=FRAIS):
    return moteur.simuler(w * taille, C, C, frais, interet=taux + 0.015, repos=taux)["net"]


def mises(nom, lieu, change):
    j, g, _ = terrain(lieu)
    return np.nan_to_num(TOUTES[nom][1](j, g, **{**TOUTES[nom][2], **change}))


def tenir(j, C):
    """Les mêmes titres à parts égales, revus une fois par an."""
    an = j.astype("datetime64[D]").astype("datetime64[Y]").astype(int)
    f = m._figer(np.where(np.isfinite(C), 1.0, np.nan), np.append(an[1:] != an[:-1], False) | (np.arange(len(j)) == 0))
    f = np.where(np.isfinite(C), np.nan_to_num(f), 0)
    return f / np.maximum(f.sum(1, keepdims=True), 1)


def chiffres(net, taux):
    x = moteur.mesures(net, 252)
    return {**x, "note": float((net - taux / 252).mean() / net.std() * np.sqrt(252)) if net.std() > 0 else 0.0}


def juger(nom):
    lieux, change = CANDIDATS[nom]
    sortie = []
    for lieu, (debut, fin) in lieux:
        j, g, taux = terrain(lieu)
        w = mises(nom, lieu, change)
        a, b = np.searchsorted(j, JOUR(debut)), np.searchsorted(j, JOUR(fin))
        a += int(np.argmax(np.abs(w[a:b]).sum(1) > 0))
        C, t = g["cloture"][a:b], taux[a:b]
        x, y = chiffres(simuler(w[a:b], C, t), t), chiffres(simuler(tenir(j[a:b], C), C, t), t)
        ok = {"gagner": x["gain_an"] > 0 and x["douze_mois_gagnants"] >= 0.65, "utile": x["note"] >= y["note"], "proteger": x["pire_baisse"] < y["pire_baisse"]}
        sortie.append({"terrain": lieu, "de": str(np.datetime64(int(j[a]), "D")), "a": str(np.datetime64(int(j[b - 1]), "D")), "methode": x, "tenir": y, "epreuves": {k: bool(v) for k, v in ok.items()}})
    return nom, {"terrains": sortie, "confirmee": all(all(s["epreuves"].values()) for s in sortie)}


def partage(net, taux, jours, maniere, regarde=252):
    """La part de chaque membre, jour après jour : décidée en fin de mois avec les résultats déjà connus."""
    T, K = net.shape
    fin, parts, p = m.fins_de_mois(jours), np.zeros((T, K)), np.full(K, 1 / K)
    for t in range(T):
        if fin[t] and t >= regarde and maniere != "égal":
            x = net[t - regarde + 1 : t + 1]
            if maniere == "risque":
                p = 1 / np.maximum(x.std(0), 1e-6)
                p = p / p.sum()
            else:
                bons = np.prod(1 + x, 0) > np.prod(1 + taux[t - regarde + 1 : t + 1] / 252)
                p = bons / max(1, bons.sum())
        parts[t] = p
    return parts


def equipe(net, taux, jours, maniere="égal", frais=FRAIS):
    """Le résultat de l'équipe : chacun fait vivre sa part, remise à niveau chaque fin de mois (ou si le chef change les parts)."""
    parts, fin = partage(net, taux, jours, maniere), m.fins_de_mois(jours)
    a, sortie = parts[0].copy(), np.zeros(len(net))
    for t in range(1, len(net)):
        attend = 1 - a.sum()
        g = 1 + a @ net[t] + attend * taux[t] / 252
        a = a * (1 + net[t]) / g
        if fin[t]:
            g *= 1 - np.abs(parts[t] - a).sum() * frais
            a = parts[t].copy()
        sortie[t] = g - 1
    return sortie


def membre(x):
    nom, taille = x
    lieu, change = ("marche", {}) if nom == "Patient" else (CANDIDATS[nom][0][0][0], CANDIDATS[nom][1])
    j, g, taux = terrain(lieu)
    w = np.ones_like(g["cloture"]) if nom == "Patient" else mises(nom, lieu, change)
    return j, simuler(w, g["cloture"], taux, taille)


def jouer_equipe():
    ici = Path(__file__).parent
    noms = ["Patient"] + [n for n, x in json.loads((ici / "confirmation.json").read_text("utf-8"))["methodes"].items() if x["confirmee"]]
    with ProcessPoolExecutor(3) as ex:
        r = dict(zip([(n, p) for n in noms for p in NIVEAUX], ex.map(membre, [(n, t) for n in noms for t in NIVEAUX.values()])))
    jt, _, taux = terrain("marche")
    debut, coupure = JOUR("1928-01-03"), JOUR("2016-01-01")
    jours = jt[jt >= debut]
    for j, _ in r.values():
        jours = np.intersect1d(jours, j)
    grille = {p: np.stack([r[n, p][1][np.searchsorted(r[n, p][0], jours)] for n in noms], 1) for p in NIVEAUX}
    t, avant = taux[np.searchsorted(jt, jours)], jours < coupure
    trois = lambda x: {"tout": chiffres(x, t), "etude": chiffres(x[avant], t[avant]), "suite": chiffres(x[~avant], t[~avant]), "annees": moteur.par_annee(x, jours)}
    sortie = {"noms": noms, "membres": {n: trois(grille["Équilibré"][:, i]) for i, n in enumerate(noms)}, "chef": {x: trois(equipe(grille["Équilibré"], t, jours, x)) for x in ("égal", "risque", "élan")},
              "niveaux": {p: trois(equipe(grille[p], t, jours)) for p in NIVEAUX}, "liens": np.corrcoef(grille["Équilibré"].T).round(2).tolist()}
    return sortie, jours, equipe(grille["Équilibré"], t, jours)


def ligne(x):
    return f"{100 * x['gain_an']:5.1f} %/an | note {x['note']:.2f} | pire baisse {100 * x['pire_baisse']:4.1f} | 12 mois + {100 * x['douze_mois_gagnants']:4.1f} | pire 12 mois {100 * x['pire_12_mois']:6.1f}"


def main():
    ici = Path(__file__).parent / "confirmation.json"
    if sys.argv[1:] == ["equipe"]:
        e, jours, net = jouer_equipe()
        tout = json.loads(ici.read_text("utf-8")) | {"equipe": e}
        np.savez_compressed(donnees.CACHE / "equipe.npz", jours=jours, net=net)
        print("Membres :", ", ".join(e["noms"]))
        for titre in ("membres", "chef", "niveaux"):
            print(f"--- {titre}")
            for n, x in e[titre].items():
                print(f"{n:36} {ligne(x['tout'])}   || jusqu'en 2015 : note {x['etude']['note']:.2f}, ensuite : note {x['suite']['note']:.2f}, {100 * x['suite']['gain_an']:.1f} %/an")
        print("liens entre eux :", *e["liens"], sep="\n  ")
    else:
        with ProcessPoolExecutor(3) as ex:
            r = dict(ex.map(juger, CANDIDATS))
        tout = {"methodes": {n: r[n] for n in CANDIDATS}}
        for n, x in tout["methodes"].items():
            print(f"{n} : {'CONFIRMÉE' if x['confirmee'] else 'non confirmée'}")
            for s in x["terrains"]:
                print(f"   {s['terrain']:10} {s['de'][:4]}-{s['a'][:4]}  {ligne(s['methode'])}\n{'':24}tenir : {ligne(s['tenir'])}   {'ok' if all(s['epreuves'].values()) else 'échoue : ' + ', '.join(k for k, v in s['epreuves'].items() if not v)}")
    ici.write_text(json.dumps(tout, ensure_ascii=False, indent=1, default=float), "utf-8", newline="\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
