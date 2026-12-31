"""Contrôle des réglages venus de la page. La partie en cours garde toujours ses réglages de départ."""
from . import donnees, moteur

CERVEAUX = ["regles", "opinion", "copie", "ia_rapide", "ia_reflechie", "ia_memoire", "apprenti"]
EFFORTS = ["low", "medium", "high", "xhigh", "max"]


class ReglageInvalide(ValueError):
    pass


def _nombre(valeur, nom, mini, maxi):
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)) or not mini <= valeur <= maxi:
        raise ReglageInvalide(f"{nom} : choisis un nombre entre {mini:g} et {maxi:g}.")
    return valeur


def verifier(recu, actuel, verifier_actifs=True):
    """Renvoie (nouvelle configuration, avertissements). Seuls les champs prévus sont repris."""
    c, avertissements = {**actuel}, []
    c["capital_par_bot"] = _nombre(recu["capital_par_bot"], "Argent fictif par bot", 10, 1_000_000)
    c["duree_jours"] = _nombre(recu["duree_jours"], "Durée en jours", 1, 28)
    c["decision_heures"] = _nombre(recu["decision_heures"], "Heures entre deux décisions", 1, 24)
    if 24 % c["decision_heures"]:
        raise ReglageInvalide("Heures entre deux décisions : choisis 1, 2, 3, 4, 6, 8, 12 ou 24.")
    c["coupure_multiple"] = _nombre(recu["coupure_multiple"], "Distance de coupure", 0.5, 10)
    c["cerveaux"] = [x for x in CERVEAUX if x in recu["cerveaux"]]
    if not c["cerveaux"]:
        raise ReglageInvalide("Garde au moins un cerveau.")
    if "ia_memoire" in c["cerveaux"] and "ia_rapide" not in c["cerveaux"]:
        raise ReglageInvalide("L'IA à mémoire se compare à IA rapide pour savoir si ses leçons servent : garde les deux, ou retire les deux.")
    c["profils"] = {}
    for nom in actuel["profils"]:
        p, titre = recu["profils"][nom], {"prudent": "Prudent", "equilibre": "Équilibré", "agressif": "Agressif"}.get(nom, nom)
        part = _nombre(p["part_max"], f"{titre}, part engagée", 0.05, 5)
        c["profils"][nom] = {
            "part_max": part, "part_max_actif": _nombre(p["part_max_actif"], f"{titre}, maximum par actif", 0.01, part),
            "arret": _nombre(p["arret"], f"{titre}, arrêt complet", 0.01, 0.95),
        }
    noms = {f"{b}_{p}" for b in [*CERVEAUX, moteur.TEMOIN] for p in c["profils"]}
    c["capitaux_speciaux"] = {n: _nombre(v, f"Montant de {n}", 10, 1_000_000) for n, v in recu.get("capitaux_speciaux", {}).items() if n in noms}
    c["ia"] = {**actuel["ia"]}
    for cle in ("effort_rapide", "effort_reflechie"):
        if recu["ia"][cle] not in EFFORTS:
            raise ReglageInvalide("Effort de l'IA inconnu.")
        c["ia"][cle] = recu["ia"][cle]
    c["actifs"] = {}
    for m, prefixe in (("crypto", ""), ("actions", "xyz:")):
        symboles = [str(s).strip().upper() for s in recu["actifs"][m] if str(s).strip()]
        if not 1 <= len(symboles) <= 8 or any(not s.isalnum() or len(s) > 10 for s in symboles) or len(set(symboles)) != len(symboles):
            raise ReglageInvalide(f"Actifs ({m}) : de 1 à 8 symboles différents, par exemple BTC ou NVDA.")
        c["actifs"][m] = [prefixe + s for s in symboles]
    if verifier_actifs and c["actifs"] != actuel["actifs"]:
        try:
            donnees.contexte(moteur.tous_actifs(c))
        except donnees.SourceIndisponible as e:
            raise ReglageInvalide(f"Actif introuvable sur Hyperliquid : {e}") from None
    if min([c["capital_par_bot"], *c["capitaux_speciaux"].values()]) < 300:
        avertissements.append("Sous 300 $ par bot, les mises du profil Prudent deviennent très petites.")
    if c["ia"]["effort_rapide"] == c["ia"]["effort_reflechie"]:
        avertissements.append("Les deux IA ont le même effort : les comparer n'apprendra rien.")
    elif c["ia"]["effort_reflechie"] != "max":
        avertissements.append("Lors des tests, seul l'effort « max » faisait vraiment réfléchir l'IA.")
    if any(p["part_max"] > 1 for n, p in c["profils"].items() if n != "agressif"):
        avertissements.append("Au-dessus de 100 %, un profil utilise du levier : ses pertes aussi sont multipliées.")
    return c, avertissements
