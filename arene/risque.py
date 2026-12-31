"""Profils de risque : transforment un avis (-2 à +2) en mise. Seule la taille change d'un profil à l'autre."""
import math
import statistics


def agitation(bougies_1h):
    """Mouvement quotidien habituel (écart-type des variations horaires sur 7 jours, ramené à 24 h)."""
    clotures = [b[4] for b in bougies_1h[-169:]]
    variations = [math.log(b / a) for a, b in zip(clotures, clotures[1:])]
    if len(variations) < 24:
        raise ValueError("moins de 24 h d'historique")
    return max(statistics.pstdev(variations) * math.sqrt(24), 0.003)


def marche(actif):
    return "actions" if ":" in actif else "crypto"


def du_panier(profil, config, marches):
    """Le profil de risque adapté à un panier. Avec un seul marché, toute la mise permise peut y aller ; le panier mélangé garde moitié-moitié."""
    if len(marches) > 1:
        return {**profil, "part_marche": config["part_max_par_marche"]}
    return {**profil, "part_marche": 1.0, "part_max_actif": max(profil["part_max_actif"], profil["part_max"] / len(config["actifs"][marches[0]]))}


def _part_marche(profil, config):
    return profil.get("part_marche", config["part_max_par_marche"])


def _plafonner(montants, profil, config, equite):
    """Réduit les mises d'un marché si elles dépassent sa part autorisée."""
    limite = profil["part_max"] * _part_marche(profil, config) * equite
    totaux = {}
    for a, m in montants.items():
        totaux[marche(a)] = totaux.get(marche(a), 0) + abs(m)
    return {a: m * min(1, limite / totaux[marche(a)]) if m else 0.0 for a, m in montants.items()}


def cibles(niveaux, profil, config, equite):
    """Mise visée en $ pour chaque actif (négative = pari à la baisse)."""
    return _plafonner({a: n / 2 * profil["part_max_actif"] * equite for a, n in niveaux.items()}, profil, config, equite)


def ordres(pf, niveaux, prix, profil, config, equite):
    """Mises à changer : uniquement les actifs dont l'avis a changé, sauf si une limite est dépassée."""
    retenus = {}
    for a, n in niveaux.items():
        signe = (n > 0) - (n < 0)
        if pf["bloques"].get(a) and pf["bloques"][a] != signe:
            del pf["bloques"][a]  # l'avis a changé de sens : on a de nouveau le droit d'y aller
        retenus[a] = 0 if pf["bloques"].get(a) else n
    visees = cibles(retenus, profil, config, equite)
    actuelles = {a: pf["positions"][a]["qte"] * prix[a] if a in pf["positions"] else 0.0 for a in niveaux}
    change = {a for a in niveaux if retenus[a] != pf["niveaux"].get(a, 0)}
    prevues = {a: visees[a] if a in change else actuelles[a] for a in niveaux}
    limite = profil["part_max"] * _part_marche(profil, config) * equite
    for m in {marche(a) for a in niveaux}:
        if sum(abs(v) for a, v in prevues.items() if marche(a) == m) > 1.05 * limite:
            for a in niveaux:
                if marche(a) == m and abs(prevues[a]) > abs(visees[a]):
                    prevues[a] = visees[a]
                    change.add(a)
    return {a: prevues[a] for a in niveaux if a in change}, retenus


def coupure(entree, qte, sigma, config):
    """Prix auquel on arrête les pertes : 2 fois le mouvement quotidien habituel de l'actif."""
    ecart = config["coupure_multiple"] * sigma
    return entree * (1 - ecart if qte > 0 else 1 + ecart)
