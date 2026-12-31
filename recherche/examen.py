"""Fait passer l'examen aux méthodes, selon REGLES-EXAMEN.md.   python -m recherche.examen

Écrit resultats.json. Les réglages des auteurs et leurs voisins sont fixés ici, avant le premier lancement.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from etrave import methodes as m
from recherche import donnees, libres, moteur

FRAIS, COUPURE = 0.002, int(np.datetime64("2016-01-01", "D").astype(int))
SECTEURS = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
MARCHES = {
    "indices": (["^GSPC", "^NDX"], "1970-01-01", "1970-01-01"),
    "secteurs": (SECTEURS, "1998-12-22", "1998-12-22"),
    "grandes": (donnees.GRANDES_2000, "1970-01-01", "2001-01-01"),  # l'historique d'avant 2001 sert seulement à calculer les signaux
    "direct": (donnees.DIRECT, "1970-01-01", "2012-01-01"),
    "pays": (donnees.PAYS, "1996-01-01", "1996-01-01"),
    # Fonds mélangeant actions, obligations, immobilier et matières premières : seulement pour les bots open source conçus ainsi
    "rotation": ("MDY IEV EEM ILF EPP EDV SHY".split(), "2001-10-01", "2001-10-01"),
    "classes": ("SPY EFA IEF VNQ GSG".split(), "2004-09-29", "2004-09-29"),
    "balance": ("SPY AGG".split(), "2003-09-29", "2003-09-29"),
}
DIVIDENDES = {"rotation", "classes", "balance"}
MOIS = lambda j: m.fins_de_mois(j)
TRIMESTRE = lambda j: m.fins_de_mois(j) & np.isin((j.astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12), (2, 5, 8, 11))
part = lambda f, n=None: np.nan_to_num(f) / (n or np.maximum(np.isfinite(f).sum(1, keepdims=True), 1))
vol = lambda g, n: m.agitation(g["cloture"], n) * np.sqrt(252)

# nom : (marché jugé, mises, réglages des auteurs, réglages voisins)
METHODES = {
    "Moyenne longue": ("indices", lambda j, g, duree: part(m.moyenne_longue(g["cloture"], j, duree)),
                       dict(duree=210), [dict(duree=d) for d in (150, 170, 190, 230, 250, 300)]),
    "Tendance": ("indices", lambda j, g, durees, cible: m.tailles(m.tendance(g["cloture"], durees), vol(g, 63), cible),
                 dict(durees=(21, 63, 252), cible=0.15),
                 [dict(durees=d) for d in ((21, 63, 126), (42, 84, 168), (21, 126, 252), (63, 126, 252), (10, 42, 189), (21, 63, 315))] + [dict(cible=c) for c in (0.10, 0.20)]),
    "Couloirs": ("secteurs", lambda j, g, haut, bas, largeur, cible: m.tailles(m.couloirs(g["cloture"], haut, bas, largeur), vol(g, 21), cible),
                 dict(haut=20, bas=40, largeur=2.0, cible=0.24),
                 [dict(haut=h) for h in (10, 15, 30, 40)] + [dict(bas=b) for b in (20, 30, 60, 80)] + [dict(largeur=l) for l in (1.5, 2.5, 3.0)]),
    "Records": ("grandes", lambda j, g, recul, n, cible: m.tailles(m.records(g["haut"], g["bas"], g["cloture"], recul, n), vol(g, 42), cible),
                dict(recul=10.0, n=42, cible=0.30), [dict(recul=r) for r in (5.0, 7.5, 12.5, 15.0)] + [dict(n=n) for n in (20, 63)] + [dict(cible=c) for c in (0.2, 0.4)]),
    "Élan": ("secteurs", lambda j, g, garde, regarde, saute, filtre: part(m.elan(g["cloture"], MOIS(j), regarde, saute, garde, filtre), garde),
             dict(garde=3, regarde=252, saute=0, filtre=None),
             [dict(garde=k) for k in (2, 4, 5)] + [dict(regarde=r) for r in (126, 189, 315)] + [dict(saute=21), dict(filtre=210)]),
    "Formule prudente": ("grandes", lambda j, g, garde, calme, regarde: part(m.formule_prudente(g["cloture"], TRIMESTRE(j), garde, calme, regarde), garde),
                         dict(garde=13, calme=0.5, regarde=252), [dict(garde=k) for k in (8, 10, 20, 30)] + [dict(calme=c) for c in (0.3, 0.4, 0.6, 0.7)] + [dict(regarde=r) for r in (126, 189)]),
    "Rebond": ("indices", lambda j, g, seuil, filtre, sortie, duree: part(m.rebond(g["cloture"], seuil, filtre, sortie, duree)),
               dict(seuil=10, filtre=200, sortie=5, duree=2),
               [dict(seuil=s) for s in (5, 15, 20)] + [dict(filtre=f) for f in (150, 250)] + [dict(sortie=s) for s in (4, 7, 10)] + [dict(duree=d) for d in (3, 4)]),
    "Fin de mois": ("indices", lambda j, g, avant, apres: part(m.fin_de_mois(g["cloture"], j, avant, apres)),
                    dict(avant=1, apres=3), [dict(avant=a, apres=b) for a, b in ((1, 2), (1, 4), (2, 3), (3, 3), (4, 3), (5, 3), (2, 2), (1, 5))]),
    "Volatilité maîtrisée": ("indices", lambda j, g, n, cible: part(m.calme(g["cloture"], MOIS(j), n, cible)),
                             dict(n=21, cible=0.15), [dict(n=n) for n in (10, 15, 42, 63)] + [dict(cible=c) for c in (0.10, 0.12, 0.20)]),
}
GEN = lambda **k: k
l = libres
TRIO = ((16, 64, 3.75), (32, 128, 2.65), (64, 256, 1.87))
# Bots open source : mêmes épreuves, avec les réglages trouvés dans leur code (certains parient aussi à la baisse, comme chez eux)
LIBRES = {
    "Carver (pysystemtrade)": ("indices", lambda j, g, **k: l.carver(g["cloture"], **k), GEN(paires=TRIO, poids=(0.42, 0.16, 0.42), cible=0.20),
                               [GEN(paires=((8, 32, 5.3),) + TRIO[:2], poids=(0.42, 0.16, 0.42)), GEN(paires=TRIO[1:], poids=(0.5, 0.5)), GEN(paires=TRIO[:1], poids=(1.0,)), GEN(paires=TRIO[1:2], poids=(1.0,)),
                                GEN(paires=TRIO[2:], poids=(1.0,)), GEN(cible=0.15), GEN(cible=0.25)]),
    "Rotation mondiale (Lean)": ("rotation", lambda j, g, **k: l.rotation(g["cloture"], j, **k), GEN(court=30, long=90, poids=(100, 75), tous=30),
                                 [GEN(court=20), GEN(court=40), GEN(long=60), GEN(long=120), GEN(tous=21), GEN(tous=45), GEN(poids=(1, 1)), GEN(poids=(1, 2))]),
    "MACD (Lean)": ("indices", lambda j, g, **k: l.macd(g["cloture"], **k), GEN(rapide=12, lente=26, signal=9, marge=0.0025),
                    [GEN(rapide=8, lente=17), GEN(rapide=19, lente=39), GEN(signal=5), GEN(signal=14), GEN(marge=0.001), GEN(marge=0.005)]),
    "Croisement de moyennes (Lean)": ("indices", lambda j, g, **k: l.croisement(g["cloture"], **k), GEN(rapide=15, lente=30), [GEN(rapide=a, lente=b) for a, b in ((10, 20), (10, 30), (20, 40), (20, 50), (15, 45), (12, 26))]),
    "Retour à la moyenne des pays (Lean)": ("pays", lambda j, g, **k: l.ibs(g["haut"], g["bas"], g["cloture"], **k), GEN(nombre=2), [GEN(nombre=n) for n in (1, 3, 4, 5)]),
    "Deux moyennes (Zipline)": ("indices", lambda j, g, **k: l.deux_moyennes(g["cloture"], **k), GEN(courte=100, longue=300), [GEN(courte=a, longue=b) for a, b in ((50, 200), (80, 240), (120, 360), (100, 200), (50, 300), (100, 250))]),
    "RSI extrêmes (Zipline)": ("grandes", lambda j, g, **k: l.rsi_extremes(g["cloture"], **k), GEN(n=15, nombre=3), [GEN(n=n) for n in (10, 20, 30)] + [GEN(nombre=k) for k in (2, 5, 10)]),
    "OLMAR (Zipline)": ("grandes", lambda j, g, **k: l.olmar(g["cloture"], **k), GEN(eps=1.0, n=5), [GEN(n=n) for n in (3, 10, 20)] + [GEN(eps=e) for e in (1.01, 1.05)]),
    "Rotation des secteurs (Quantpedia)": ("secteurs", lambda j, g, garde, regarde: part(m.elan(g["cloture"], MOIS(j), regarde, 0, garde, absolu=False), garde), GEN(garde=3, regarde=252),
                                           [GEN(garde=k) for k in (2, 4, 5)] + [GEN(regarde=r) for r in (126, 189, 315)]),
    "Classes d'actifs (Quantpedia)": ("classes", lambda j, g, **k: l.classes(g["cloture"], j, **k), GEN(duree=210), [GEN(duree=d) for d in (150, 170, 190, 230, 250, 300)]),
    "Actions ou obligations (Quantpedia)": ("balance", lambda j, g, **k: l.balance(g["cloture"], j, **k), GEN(regarde=62), [GEN(regarde=r) for r in (21, 42, 84, 126)] + [GEN(mois=x) for x in ((0, 3, 6, 9), (1, 4, 7, 10))]),
    "Semaine des options (Quantpedia)": ("indices", lambda j, g, **k: l.semaine_options(g["cloture"], j, **k), GEN(entree=0, sortie=4), [GEN(entree=a, sortie=b) for a, b in ((0, 3), (0, 5), (1, 4), (1, 5))]),
    "Retournement hebdomadaire (Quantpedia)": ("grandes", lambda j, g, **k: l.retour_court(g["cloture"], j, **k), GEN(nombre=10, perdants=5, gagnants=21), [GEN(nombre=n) for n in (5, 20)] + [GEN(perdants=p) for p in (3, 10)] + [GEN(gagnants=x) for x in (10, 42)]),
    "Actions calmes (Quantpedia)": ("grandes", lambda j, g, **k: l.peu_agitees(g["cloture"], j, **k), GEN(part=0.25, memoire=252), [GEN(part=x) for x in (0.10, 0.20, 0.33, 0.50)] + [GEN(memoire=x) for x in (126, 504, 756)]),
    "Heikin-Ashi (quant-trading)": ("indices", lambda j, g, **k: l.heikin_ashi(g["ouverture"], g["haut"], g["bas"], g["cloture"], **k), GEN(maximum=3), [GEN(maximum=x) for x in (1, 2, 4, 5)]),
    "Parabolic SAR (quant-trading)": ("indices", lambda j, g, **k: l.sar(g["haut"], g["bas"], g["cloture"], **k), GEN(pas=0.02, sommet=0.2), [GEN(pas=x) for x in (0.01, 0.015, 0.03)] + [GEN(sommet=x) for x in (0.1, 0.3)]),
    "Tortues (QuantResearch)": ("indices", lambda j, g, **k: l.tortue(g["haut"], g["bas"], g["cloture"], **k), GEN(entree=20, sortie=10, stop=2.0), [GEN(entree=a, sortie=b) for a, b in ((10, 5), (30, 15), (40, 20), (55, 20))] + [GEN(stop=x) for x in (1.5, 3.0)]),
    "Apprentissage automatique (Qlib)": ("grandes", lambda j, g, **k: l.topk(notes_qlib(), **k), GEN(garde=20, change=2), [GEN(garde=x) for x in (10, 30, 40)] + [GEN(change=x) for x in (1, 3, 5)]),
}
TOUTES = {**METHODES, **LIBRES}
PROFILS = {"Prudent": 0.5, "Équilibré": 1.0, "Agressif": 1.5}


@lru_cache(maxsize=None)
def notes_qlib():
    """Les notes de Qlib, apprises année après année. Calculées une fois, puis gardées sur le disque."""
    f = donnees.CACHE / "qlib.npy"
    j, g, _ = marche("grandes")
    if f.exists() and np.load(f, mmap_mode="r").shape == g["cloture"].shape:
        return np.load(f)
    n = l.predire(g["ouverture"], g["haut"], g["bas"], g["cloture"], g["volume"], j)
    np.save(f, n)
    return n


@lru_cache(maxsize=None)
def marche(nom):
    liste, depuis, joue = MARCHES[nom]
    j, g = donnees.grille([t for t in liste if t.replace("^", "_") in donnees.noms("actions")], int(np.datetime64(depuis, "D").astype(int)), copie=nom == "indices", dividendes=nom in DIVIDENDES)
    return j, g, int(np.searchsorted(j, int(np.datetime64(joue, "D").astype(int))))


def jouer(nom, reglages, lieu, frais=FRAIS, taille=1.0):
    """Les mises et le résultat quotidien d'une méthode, à partir du premier jour où elle peut jouer."""
    j, g, i = marche(lieu)
    w = np.nan_to_num(TOUTES[nom][1](j, g, **{**TOUTES[nom][2], **reglages})) * taille
    w[:i] = 0
    i = max(i, int(np.argmax(np.abs(w).sum(1) > 0)))
    r = moteur.simuler(w[i:], g["ouverture"][i:], g["cloture"][i:], frais)
    return j[i:], w[i:], g["cloture"][i:], r


def bilan(j, net):
    avant = j < COUPURE
    return {"tout": moteur.mesures(net, 252), "etude": moteur.mesures(net[avant], 252), "examen": moteur.mesures(net[~avant], 252), "annees": moteur.par_annee(net, j)}


def garder(lieu, debut):
    """Le marché lui-même : les mêmes titres, à parts égales, revus une fois par an."""
    j, g, _ = marche(lieu)
    i = int(np.searchsorted(j, debut))
    an = j.astype("datetime64[D]").astype("datetime64[Y]").astype(int)
    w = m._figer(np.where(np.isfinite(g["cloture"]), 1.0, np.nan), np.append(an[1:] != an[:-1], False) | (np.arange(len(j)) == i))
    w = np.where(np.isfinite(g["cloture"]), np.nan_to_num(w), 0)[i:]
    r = moteur.simuler(w / np.maximum(w.sum(1, keepdims=True), 1), g["ouverture"][i:], g["cloture"][i:], FRAIS)
    return j[i:], r["net"]


def juger(nom):
    debut, (lieu, _, auteurs, voisins) = time.time(), TOUTES[nom]
    j, w, C, r = jouer(nom, {}, lieu)
    b, ref = bilan(j, r["net"]), bilan(*garder(lieu, j[0]))
    double = bilan(j, jouer(nom, {}, lieu, 2 * FRAIS)[3]["net"])["tout"]
    autour = [{"reglage": v, "examen": bilan(*(lambda x: (x[0], x[3]["net"]))(jouer(nom, v, lieu)))["examen"]["gain_an"]} for v in voisins]
    hasard = moteur.jumeaux(w, C)
    epreuves = {
        "gagner": b["etude"]["gain_an"] > 0 and b["examen"]["gain_an"] > 0,
        "souvent": b["tout"]["douze_mois_gagnants"] >= 0.75 and b["examen"]["douze_mois_gagnants"] >= 0.65,
        "hasard": hasard["battus"] >= 0.95,
        "voisins": np.mean([x["examen"] > 0 for x in autour]) >= 0.8,
        "frais": double["gain_an"] > 0,
        "proteger": b["tout"]["pire_baisse"] < ref["tout"]["pire_baisse"],
    }
    profils = {}
    for p, taille in PROFILS.items() if nom in METHODES else ():
        x = jouer(nom, {}, lieu, taille=taille)
        profils[p] = bilan(x[0], x[3]["net"])
    ailleurs = {}
    for autre in ("indices", "secteurs", "grandes", "direct"):
        if autre != lieu and nom in METHODES:
            x = jouer(nom, {}, autre)
            ailleurs[autre] = {"methode": bilan(x[0], x[3]["net"]), "garder": bilan(*garder(autre, x[0][0]))}
    return nom, {"marche": lieu, "debut": str(np.datetime64(int(j[0]), "D")), "reglages": auteurs, "bilan": b, "garder": ref, "double": double, "voisins": autour, "hasard": hasard,
                 "ordres_par_an": float(np.mean(r["tourne"]) * 252), "engage": float(np.mean(r["engage"])), "epreuves": {k: bool(v) for k, v in epreuves.items()}, "recue": bool(all(epreuves.values())),
                 "profils": profils, "ailleurs": ailleurs, "duree_calcul": time.time() - debut}, (j, r["net"])


def afficher(tout):
    pc = lambda x: f"{100 * x:6.1f}"
    print(f"{'':38}|  gain/an étude examen | 12 mois + : tout examen | hasard (gain) | voisins | double | pire baisse (marché) | gain marché | reçue")
    for n, x in tout.items():
        b, e = x["bilan"], x["epreuves"]
        v = np.mean([a["examen"] > 0 for a in x["voisins"]])
        print(f"{n:38}| {pc(b['tout']['gain_an'])} {pc(b['etude']['gain_an'])} {pc(b['examen']['gain_an'])} | {pc(b['tout']['douze_mois_gagnants'])} {pc(b['examen']['douze_mois_gagnants'])} | "
              f"{pc(x['hasard']['battus'])} ({pc(x['hasard']['battus_gain'])}) | {pc(v)} | {pc(x['double']['gain_an'])} | {pc(b['tout']['pire_baisse'])} ({pc(x['garder']['tout']['pire_baisse'])}) | "
              f"{pc(x['garder']['tout']['gain_an'])} | {'OUI' if x['recue'] else 'non : ' + ', '.join(k for k, ok in e.items() if not ok)}")


def main():
    # Les plus longues d'abord, pour que les trois processus finissent ensemble
    ordre = sorted(TOUTES, key=lambda n: TOUTES[n][0] != "grandes")
    with ProcessPoolExecutor(3) as ex:
        r = {n: (x, serie) for n, x, serie in ex.map(juger, ordre)}
    tout = {n: r[n][0] for n in TOUTES}
    (Path(__file__).parent / "resultats.json").write_text(json.dumps(tout, ensure_ascii=False, indent=1, default=float), "utf-8", newline="\n")
    np.savez_compressed(donnees.CACHE / "series.npz", **{f"{n}|{k}": r[n][1][i] for n in TOUTES for i, k in enumerate(("jours", "net"))})
    afficher(tout)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
