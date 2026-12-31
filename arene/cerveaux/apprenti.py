"""Cerveau 6, Apprenti : il ne prédit rien lui-même, il apprend à qui faire confiance.

Trois étages, tous nourris uniquement par de vrais résultats déjà connus au moment de décider :
1. Les sources : les autres cerveaux et des signaux simples. Chacune est notée à chaque décision sur ce que son avis
   aurait vraiment rapporté depuis la précédente, frais compris. « Ne rien faire » est aussi une source.
2. Les élèves : 27 façons de s'en servir (apprendre plus ou moins vite, mémoire courte ou longue, crypto et actions
   ensemble ou à part, mises timides ou franches). Le premier n'apprend rien : il écoute tout le monde à parts égales.
   Le dernier attend sans jouer.
3. Le maître : il note les élèves sur leurs propres résultats et choisit celui qui joue. Il commence par celui qui n'apprend
   rien. Un autre ne prend la main que s'il a fait nettement mieux, et la perd dès que son avance disparaît. C'est la partie
   qui améliore ce qui améliore.

Pourquoi tant de prudence : deux versions qui changeaient d'élève plus librement ont fait moins bien que « ne rien
apprendre » sur de vrais prix passés. Elles couraient après la chance.
"""
import math

import numpy as np

from ..risque import marche

HEURE = 3_600_000
SOURCES = {
    "regles": "Règles", "opinion": "Opinion", "copie": "Copie", "ia_rapide": "IA rapide", "ia_reflechie": "IA réfléchie", "ia_memoire": "IA à mémoire",
    "tendance_courte": "Tendance courte", "tendance_longue": "Tendance longue", "elan": "Élan du jour", "retour": "Retour après un excès",
    "retour_rapide": "Retour rapide", "contre_foule": "Contre la foule", "contre_indice": "Contre la peur/avidité", "hausse": "Toujours à la hausse",
    "rien": "Ne rien faire",
}
NOMS, MARCHES = list(SOURCES), ("crypto", "actions")
ELEVES = [(0.0, 252, False, m) for m in (1.0, 2.5)] + [
    (vitesse, memoire, separe, mise) for vitesse in (0.05, 0.2, 0.8) for memoire in (42, 252) for separe in (False, True) for mise in (1.0, 2.5)
] + [(0.0, 252, False, 0.0)]  # le dernier attend
VITESSE, MEMOIRE, SEPARE, MISE = (np.array(x) for x in zip(*ELEVES))
ECART, BORNE = 0.0002, 3.0
PREUVE, OUBLI = 3.0, 0.5 ** (1 / 252)  # avance exigée en écarts-types (27 élèves : il faut être sévère) ; mémoire du maître, 6 semaines


def nouvelle_memoire(apprendre=True):
    """apprendre=False donne le même mélange de sources sans aucun apprentissage, pour comparer."""
    return {
        "apprend": apprendre, "poids": np.zeros((len(ELEVES), 2, len(NOMS))).tolist(), "maitre": {"joue": 0, "somme": [0.0] * len(ELEVES), "produits": np.zeros((len(ELEVES),) * 2).tolist()},
        "attente": None, "score": {"apprenti": 0.0, "sans_apprendre": 0.0, "n": 0, "sources": {n: [0.0, 0] for n in NOMS}}, "historique": [],
    }


def signaux_simples(dossier):
    """Signaux de -2 à +2 calculés sur les prix, le financement et l'indice."""
    s = {n: {} for n in NOMS if n not in ("regles", "opinion", "copie", "ia_rapide", "ia_reflechie", "ia_memoire")}
    indice = dossier.get("peur_avidite")
    for a, d in dossier["actifs"].items():
        c, sigma, crypto = [b[4] for b in d["bougies"]], d["agitation"], marche(a) == "crypto"
        moyenne = lambda n: sum(c[-n:]) / n
        doux = lambda x: 2 * math.tanh(x)
        s["tendance_courte"][a] = doux((moyenne(8) / moyenne(24) - 1) / sigma / 0.35)
        s["tendance_longue"][a] = doux((moyenne(50) / moyenne(150) - 1) / sigma / 0.85)
        s["elan"][a] = doux((c[-1] / c[-25] - 1) / sigma)
        s["retour"][a] = -s["elan"][a]
        s["retour_rapide"][a] = -doux((c[-1] / c[-5] - 1) / (sigma * math.sqrt(4 / 24)) / 1.5)
        normal = 0.0000125 if crypto else 0.00000625
        s["contre_foule"][a] = -doux((d.get("financement", normal) - normal) / 0.00002)
        if indice is not None:
            s["contre_indice"][a] = -2 * (indice - 50) / 50 if crypto else 0.0
        s["hausse"][a], s["rien"][a] = 2.0, 0.0
    return {n: v for n, v in s.items() if v}


def _souple(x, eveil):
    """Confiance (somme = 1) entre les sources éveillées."""
    x = np.where(eveil, x, -np.inf)
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def _avances(maitre, reference):
    """Avance de chaque élève sur l'élève de référence, en écarts-types."""
    somme, c = np.array(maitre["somme"]), np.array(maitre["produits"])
    hasard = np.sqrt(np.maximum(np.diag(c) + c[reference, reference] - 2 * c[reference], 1e-9))
    return (somme - somme[reference]) / np.maximum(hasard, 0.05)


def _choisir(maitre):
    if maitre["joue"] and _avances(maitre, 0)[maitre["joue"]] <= 0:
        maitre["joue"] = 0  # la confiance se perd plus vite qu'elle ne se gagne
    avances = _avances(maitre, maitre["joue"])
    if avances.max() >= PREUVE:
        maitre["joue"] = int(avances.argmax())


def _arrondir(avant, voulu):
    """Demi-crans, et on ne bouge que si le changement en vaut les frais."""
    return np.where(np.abs(voulu - avant) < 0.35, avant, np.round(voulu * 2) / 2) + 0.0


def apprendre(memoire, prix, maintenant, config):
    """Note la décision précédente avec les prix d'aujourd'hui. Renvoie False s'il n'y avait rien à apprendre."""
    att = memoire["attente"]
    if not att:
        return False
    heures = (maintenant - att["t"]) / HEURE
    if heures < 0.5 or heures > 3 * config["decision_heures"] or any(a not in prix for a in att["actifs"]):
        return False
    actifs, eveil = att["actifs"], np.array(att["eveil"])
    echelle = np.array(att["agitation"]) * math.sqrt(heures / 24)
    x = np.clip((np.array([prix[a] for a in actifs]) / np.array(att["prix"]) - 1) / echelle, -BORNE, BORNE)
    u = np.array([config["frais"][marche(a)] + ECART for a in actifs]) / echelle
    note = lambda s, bouge: np.array(s) / 2 * x - np.array(bouge) / 2 * u
    sources, eleves = note(att["sources"], att["sources_bouge"]), note(att["eleves"], att["eleves_bouge"])
    du_marche = np.array([[marche(a) == m for a in actifs] for m in MARCHES])
    tout = sources.mean(axis=1)
    par_marche = np.stack([sources[:, k].mean(axis=1) if k.any() else tout for k in du_marche])

    if memoire["apprend"]:
        poids = np.array(memoire["poids"])
        recu = np.where(SEPARE[:, None, None], par_marche[None], tout[None, None])
        # Une source muette reçoit la note du mélange : elle n'est ni punie ni récompensée pour son absence.
        moyenne = (_souple(poids, eveil) * np.where(eveil, recu, 0)).sum(axis=-1, keepdims=True)
        memoire["poids"] = np.round(0.5 ** (1 / MEMOIRE)[:, None, None] * poids + VITESSE[:, None, None] * np.where(eveil, recu, moyenne), 6).tolist()
        m, notes = memoire["maitre"], eleves.mean(axis=1)
        m["somme"] = np.round(OUBLI * np.array(m["somme"]) + notes, 6).tolist()
        m["produits"] = np.round(OUBLI * np.array(m["produits"]) + np.outer(notes, notes), 6).tolist()
        _choisir(m)

    s = memoire["score"]
    s["n"] += 1
    s["apprenti"] = round(s["apprenti"] + float(note(att["final"], att["final_bouge"]).mean()), 6)
    s["sans_apprendre"] = round(s["sans_apprendre"] + float(eleves[0].mean()), 6)
    for i, n in enumerate(NOMS):
        if eveil[i]:
            s["sources"][n] = [round(s["sources"][n][0] + float(tout[i]), 6), s["sources"][n][1] + 1]
    memoire["historique"] = (memoire["historique"] + [[maintenant, s["apprenti"], s["sans_apprendre"]]])[-2000:]
    return True


def confiances(memoire, eveil=None, eleve=None):
    """Confiance accordée à chaque source par un élève (celui qui joue si rien n'est précisé), par marché : {marché: {source: part}}."""
    eveil = np.ones(len(NOMS), bool) if eveil is None else np.array(eveil)
    w = _souple(np.array(memoire["poids"])[memoire["maitre"]["joue"] if eleve is None else eleve], eveil)
    return {m: dict(zip(NOMS, map(float, w[i]))) for i, m in enumerate(MARCHES)}


def candidat(memoire):
    """L'élève qui apprend le mieux placé pour prendre la main : (numéro, part de la preuve déjà réunie, de 0 à 1)."""
    m = memoire["maitre"]
    avances = _avances(m, m["joue"])
    avances[(VITESSE == 0) | (np.arange(len(ELEVES)) == m["joue"])] = -np.inf
    k = int(avances.argmax())
    return k, max(0.0, min(1.0, float(avances[k]) / PREUVE))


def decrire(k):
    v, m, separe, mise = ELEVES[k]
    if not mise:
        return "attendre sans jouer"
    if not v:
        return "écouter toutes les sources à parts égales" + (", mises franches" if mise > 1 else "")
    return (f"apprendre {'lentement' if v < 0.1 else 'vite' if v > 0.5 else 'à vitesse moyenne'}, mémoire de {'1 semaine' if m == 42 else '6 semaines'}, "
            f"{'crypto et actions à part' if separe else 'crypto et actions ensemble'}, mises {'franches' if mise > 1 else 'timides'}")


def decider(dossier, avis, memoire, maintenant):
    """Mélange les avis selon la confiance apprise, et garde de quoi se noter la prochaine fois."""
    actifs = list(dossier["actifs"])
    vus = {**signaux_simples(dossier), **{c: a[0] for c, a in avis.items() if c in SOURCES}}
    eveil = np.array([n in vus and all(a in vus[n] for a in actifs) for n in NOMS])
    s = np.array([[float(vus[n][a]) if e else 0.0 for a in actifs] for n, e in zip(NOMS, eveil)])
    precedent = memoire["attente"] if memoire["attente"] and memoire["attente"]["actifs"] == actifs else None
    avant = {k: np.array(precedent[k]) if precedent else np.zeros(forme) for k, forme in
             (("sources", s.shape), ("eleves", (len(ELEVES), len(actifs))), ("final", (len(actifs),)))}
    w = _souple(np.array(memoire["poids"]), eveil)
    rang = [MARCHES.index(marche(a)) for a in actifs]
    voulu = np.clip(MISE[:, None] * np.einsum("kan,na->ka", w[:, rang, :], s), -2, 2)
    eleves = _arrondir(avant["eleves"], voulu)
    final = eleves[memoire["maitre"]["joue"]]
    memoire["attente"] = {
        "t": maintenant, "actifs": actifs, "prix": [dossier["actifs"][a]["prix"] for a in actifs], "agitation": [dossier["actifs"][a]["agitation"] for a in actifs],
        "eveil": eveil.tolist(), "sources": np.round(s, 4).tolist(), "sources_bouge": np.round(np.abs(s - avant["sources"]), 4).tolist(),
        "eleves": eleves.tolist(), "eleves_bouge": np.abs(eleves - avant["eleves"]).tolist(), "final": final.tolist(), "final_bouge": np.abs(final - avant["final"]).tolist(),
    }
    parts, raisons = confiances(memoire, eveil), {}
    for i, a in enumerate(actifs):
        p = parts[marche(a)]
        utiles = sorted((n for j, n in enumerate(NOMS) if eveil[j] and s[j, i] * final[i] > 0), key=lambda n: -p[n] * abs(s[NOMS.index(n), i]))[:2]
        raisons[a] = ("Suit surtout " + " et ".join(f"{SOURCES[n]} (confiance {100 * p[n]:.0f} %)" for n in utiles)) if utiles else "Les avis se compensent : pas de mise"
    return {a: float(final[i]) for i, a in enumerate(actifs)}, raisons, {"eleve": decrire(memoire["maitre"]["joue"]), "sources": int(eveil.sum())}
