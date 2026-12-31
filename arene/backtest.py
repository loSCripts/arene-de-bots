"""Rejoue le passé avec le même moteur : Règles, Apprenti, Tranquille et des bots au hasard. Usage : python -m arene.backtest

Impossible pour les IA (elles connaissent peut-être la suite), pour Copie et Opinion (pas d'historique fiable).
L'Apprenti avance dans l'ordre du temps : à chaque décision il ne connaît que les résultats déjà tombés. Ce qu'il a appris
sert ensuite de point de départ en direct (etat/memoire.json), sauf s'il a déjà une expérience réelle.
Simplifications : bougies d'une heure, écart achat/vente fixe de 0,02 %.
"""
import json
import random
import statistics
import sys
import time

from . import bilan, courtier, donnees, moteur, risque, temoins
from .cerveaux import apprenti, regles

ECART, FINANCEMENT = 0.0001, 0.0000125
PRESENTATION = {"regles": "Règles", "apprenti": "Apprenti", "melange": "Sans apprendre", "tranquille": "Tranquille", "hasard": "Au hasard"}


def charger(actifs):
    """5 000 dernières heures de chaque actif, gardées sur le disque pour ne pas les redemander."""
    cache = moteur.ETAT / "historique.json"
    d = moteur.lire_json(cache)
    if not d or time.time() - d["t"] > 12 * 3600 or set(d["bougies"]) != set(actifs) or "financements" not in d:
        fin = int(time.time() * 1000)
        debut = fin - 5000 * moteur.HEURE
        lues = donnees.en_parallele(lambda a: donnees.bougies(a, "1h", debut, fin), actifs, fils=3)
        d = {"t": time.time(), "bougies": lues, "financements": donnees.en_parallele(lambda a: donnees.financements_longs(a, debut), actifs, fils=1),
             "indices": donnees.peur_avidite_passe(220)}
        moteur.ecrire_json(cache, d)
    series = {a: {b[0]: tuple(b) for b in l} for a, l in d["bougies"].items()}
    # Taux de financement rangé par heure pleine, indice par jour.
    taux = {a: {round(t / moteur.HEURE) * moteur.HEURE: x for t, x in l} for a, l in d["financements"].items()}
    return series, taux, {int(j): v for j, v in d["indices"].items()}


def semaine(heures, series, taux, indices, config, memoires, nb_hasard, graine):
    """Une semaine complète. Renvoie {nom: (gain %, pire baisse %, verdict, part engagée, frais %)}."""
    actifs, r = list(series), random.Random(graine)
    profils = [(c, p) for p in config["profils"] for c in ("regles", *memoires, "tranquille")] + [(f"hasard{i}", "equilibre") for i in range(nb_hasard)]
    bots = {f"{c}_{p}": {"cerveau": c, "profil": p, **courtier.nouveau_portefeuille(1000)} for c, p in profils}
    partie, courbes, journal = {"config": config, "bots": bots}, [], []
    depart, pas = 200, config["decision_heures"]
    humeur = {n: {a: 0 for a in actifs} for n in bots if n.startswith("hasard")}
    leviers = {a: 10 for a in actifs}
    for h in range(0, 168, pas):
        i = depart + h
        t = heures[i]
        passe = {a: [series[a][x] for x in heures[i - 200 : i]] for a in actifs}
        prix = {a: series[a][t][1] for a in actifs}
        ctx = {a: {"prix": prix[a]} for a in actifs}
        agit = {a: risque.agitation(passe[a]) for a in actifs}
        dossier = {"peur_avidite": indices.get(t // (24 * moteur.HEURE) - 1), "actifs": {
            a: {"bougies": passe[a], "agitation": agit[a], "prix": prix[a], "financement": taux[a].get(heures[i - 1], FINANCEMENT)} for a in actifs}}
        avis = {"regles": regles.decider(dossier)}
        for nom, memoire in memoires.items():
            apprenti.apprendre(memoire, prix, t, config)
            avis[nom] = apprenti.decider(dossier, {"regles": avis["regles"]}, memoire, t)
        for n, etat in humeur.items():
            for a in actifs:
                if r.random() < 0.2:  # change d'avis environ une fois par jour, comme Règles
                    etat[a] = r.choice([-2, -1, 0, 1, 2])
            avis[bots[n]["cerveau"]] = (dict(etat), {a: "hasard" for a in actifs}, {})
        carnets = {a: ([(prix[a] * (1 - ECART), 1e9)], [(prix[a] * (1 + ECART), 1e9)]) for a in actifs}
        moteur.appliquer(partie, avis, agit, ctx, carnets, t, journal, h == 0)
        courbes.append({"creneau": h // pas, "valeurs": {n: courtier.valeur(b, prix) for n, b in bots.items()},
                        "frais": {n: b["frais"] for n, b in bots.items()}, "engage": {n: courtier.engage(b, prix) for n, b in bots.items()}})
        suite = heures[i : i + pas]
        lot = {a: [series[a][x] for x in suite] for a in actifs}
        versements = {a: [(x, taux[a].get(x, FINANCEMENT)) for x in suite] for a in actifs}
        for n, b in bots.items():
            arret = None if b["cerveau"] == "tranquille" else config["profils"][b["profil"]]["arret"]
            courtier.avancer(b, lot, versements, moteur.HEURE, arret, leviers, config, journal, n, prix)
    fin = {a: series[a][heures[depart + 167]][4] for a in actifs}
    carnets = {a: ([(fin[a] * (1 - ECART), 1e9)], [(fin[a] * (1 + ECART), 1e9)]) for a in actifs}
    moteur.cloturer(partie, fin, carnets, heures[depart + 167], journal)
    courbes.append({"creneau": 999, "valeurs": {n: b["especes"] for n, b in bots.items()}, "frais": {n: b["frais"] for n, b in bots.items()}})
    sortie, tranquille = {}, (bots["tranquille_equilibre"]["especes"] - 1000) / 10
    for n, b in bots.items():
        gain, note = (b["especes"] - 1000) / 10, None
        if b["profil"] == "equilibre" and b["cerveau"] != "tranquille":
            battus = temoins.part_battue(b["especes"] - 1000, bilan.variations_par_creneau(courbes, n), b["frais"], 1000)
            note = bilan.verdict(gain, tranquille, battus)[0]
        sortie[n] = (gain, 100 * b["pire_baisse"], note, statistics.mean(c["engage"][n] / 10 for c in courbes[:-1]), b["frais"] / 10)
    return sortie


def principal(nb_hasard=40):
    config = moteur.lire_json(moteur.RACINE / "config.json")
    series, taux, indices = charger(moteur.tous_actifs(config))
    heures = sorted(set.intersection(*(set(s) for s in series.values())))
    departs = range(0, len(heures) - 200 - 168, 168)
    memoires = {"apprenti": apprenti.nouvelle_memoire(), "melange": apprenti.nouvelle_memoire(apprendre=False)}
    resultats = [semaine(heures[d : d + 368], series, taux, indices, config, memoires, nb_hasard, d) for d in departs]
    print(f"{len(resultats)} semaines rejouées, sans aucune en commun\n")
    print(f"{'Bot':26s} {'gain médian':>11s} {'pire':>8s} {'meilleure':>9s} {'perdantes':>9s} {'pire baisse':>11s} {'engagé':>7s} {'frais':>6s}")
    groupes = {}
    for r in resultats:
        for n, v in r.items():
            groupes.setdefault(("hasard_" + n.split("_")[1]) if n.startswith("hasard") else n, []).append(v)
    resume = {}
    for n, v in groupes.items():
        g = [x[0] for x in v]
        c, p = n.split("_")
        resume[n] = {"median": statistics.median(g), "min": min(g), "max": max(g), "perdantes": sum(x < 0 for x in g) / len(g), "semaines": g if len(g) < 60 else None}
        print(f"{PRESENTATION[c] + ' · ' + bilan.PROFILS[p]:26s} {statistics.median(g):+10.1f}% {min(g):+7.1f}% {max(g):+8.1f}% {100 * resume[n]['perdantes']:8.0f}% "
              f"{max(x[1] for x in v):10.1f}% {statistics.mean(x[3] for x in v):6.0f}% {statistics.mean(x[4] for x in v):5.1f}%")
    print("\nVerdicts qu'aurait donnés la règle du bilan (profil Équilibré) :")
    for n in ("regles_equilibre", "apprenti_equilibre", "hasard_equilibre"):
        notes = [x[2] for x in groupes[n]]
        print(f"  {PRESENTATION[n.split('_')[0]]:12s}", ", ".join(f"{k} {100 * notes.count(k) / len(notes):.1f} %" for k in ("Éliminé", "À prolonger", "Prometteur")), f"({len(notes)} semaines)")
    s = memoires["apprenti"]["score"]
    duel = [a["apprenti_equilibre"][0] - a["melange_equilibre"][0] for a in resultats]
    print(f"\nApprenti contre le même mélange sans apprendre : mieux {sum(x > 0 for x in duel)} semaines sur {len(duel)}, écart moyen {statistics.mean(duel):+.2f} point")
    print("Façon de faire à la fin :", apprenti.decrire(memoires["apprenti"]["maitre"]["joue"]), "| candidat : %s (%.0f %% de la preuve)" % (apprenti.decrire((c := apprenti.candidat(memoires["apprenti"]))[0]), 100 * c[1]))
    for m, c in apprenti.confiances(memoires["apprenti"], [v[1] > 0 for v in s["sources"].values()]).items():
        print(f"Confiance ({m}) :", ", ".join(f"{apprenti.SOURCES[n]} {100 * p:.0f} %" for n, p in sorted(c.items(), key=lambda x: -x[1])[:5]))
    moteur.ecrire_json(moteur.ETAT / "backtest.json", {**resume, "duel": duel})
    memoire = moteur.lire_json(moteur.ETAT / "memoire.json")
    if not memoire or not memoire["vecu"]:
        ecole = memoires["apprenti"]
        moteur.ecrire_json(moteur.ETAT / "memoire.json", {"vecu": 0, "apprenti": {**ecole, "attente": None, "historique": [], "ecole": {"n": s["n"], "apprenti": s["apprenti"], "sans_apprendre": s["sans_apprendre"]},
                           "score": apprenti.nouvelle_memoire()["score"]}, "ia": None})
        print("Mémoire de départ de l'Apprenti enregistrée.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    principal()
