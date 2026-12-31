"""L'équipe et son chef : comment partager l'argent entre les bots. Le chef apprend des résultats, mais il n'est encore qu'observé."""
from datetime import date

import numpy as np

from . import bots, bourse, prix
from . import methodes as m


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


def equipe(net, taux, jours, maniere="égal", frais=0.002):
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


def observer(marche, courbes, frais, repos, emprunt, regarde=252):
    """Ce que ferait le chef : à chaque fin de mois, il ne garde que les bots qui ont rapporté plus que l'argent à l'abri depuis un an.

    Pour l'année d'avant le départ, les résultats viennent d'une répétition sur les vrais prix. Ensuite, ce sont ceux des bots."""
    from recherche.moteur import simuler
    noms, j = list(bots.BOTS), marche.jours
    i = int(np.searchsorted(j, prix.jour(date.fromisoformat(courbes[0]["jour"]))))
    a = i - regarde
    avant = []
    for b in noms:
        titres, regle, *_ = bots.BOTS[b]
        k = [marche.ou[t] for t in titres if t in marche.ou]
        w = np.nan_to_num(regle(marche.ajuste[: i + 1, k], j[: i + 1]))[a:]
        avant.append(simuler(w, marche.ouverture[a : i + 1, k], marche.cloture[a : i + 1, k], frais, interet=marche.taux[a : i + 1] + emprunt, repos=marche.taux[a : i + 1] + repos)["net"])
    v = np.array([[c["valeurs"][f"{b}-equilibre"] for b in noms] for c in courbes])
    suite = [prix.jour(date.fromisoformat(c["jour"])) for c in courbes[1:]]
    # une ligne vide pour la séance suivante : elle dit si le mois est fini
    net = np.vstack([np.array(avant).T, v[1:] / v[:-1] - 1, np.zeros((1, len(noms)))])
    jours = np.concatenate([j[a : i + 1], suite, [prix.jour(bourse.suivante(date.fromisoformat(courbes[-1]["jour"])))]]).astype(int)
    taux = marche.taux[np.minimum(np.searchsorted(j, jours), len(j) - 1)]
    total = lambda maniere: round(float(1000 * np.prod(1 + equipe(net, taux, jours, maniere, frais)[regarde + 1 : -1])), 2)
    return {"jour": courbes[-1]["jour"], "parts": {b: round(float(p), 4) for b, p in zip(noms, partage(net, taux, jours, "élan")[-2])}, "avec": total("élan"), "sans": total("égal")}
