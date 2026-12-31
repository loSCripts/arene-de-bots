"""Cerveau 1, Règles : suit la tendance. Prix moyen des 20 dernières heures contre celui des 50 dernières."""

SEUIL, SEUIL_FORT = 0.2, 0.6  # en part du mouvement quotidien habituel ; fixés avant tout test sur le passé


def niveau_tendance(clotures, sigma):
    court, long = sum(clotures[-20:]) / 20, sum(clotures[-50:]) / 50
    force = (court / long - 1) / sigma
    n = 2 if abs(force) >= SEUIL_FORT else 1 if abs(force) >= SEUIL else 0
    return (n if force > 0 else -n), 100 * (court / long - 1)


def decider(donnees):
    niveaux, raisons = {}, {}
    for a, d in donnees["actifs"].items():
        niveaux[a], ecart = niveau_tendance([b[4] for b in d["bougies"]], d["agitation"])
        raisons[a] = f"Prix moyen sur 20 h {'au-dessus' if ecart > 0 else 'en dessous'} de celui sur 50 h de {abs(ecart):.2f} %"
    return niveaux, raisons, {}
