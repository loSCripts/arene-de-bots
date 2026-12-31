"""Faux courtier : exécute au vrai prix, prélève les vrais frais, applique coupures, financement et liquidation."""
from .risque import marche


def nouveau_portefeuille(capital):
    return {
        "capital": capital, "especes": capital, "positions": {}, "niveaux": {}, "bloques": {}, "frais": 0.0, "financement": 0.0,
        "ordres": 0, "sommet": capital, "pire_baisse": 0.0, "arret": None,
    }


def valeur(pf, prix):
    """Argent total : espèces + gains ou pertes en cours."""
    return pf["especes"] + sum(p["qte"] * (prix[a] - p["entree"]) for a, p in pf["positions"].items())


def engage(pf, prix):
    return sum(abs(p["qte"]) * prix[a] for a, p in pf["positions"].items())


def prix_carnet(carnet, montant):
    """Prix moyen réellement obtenu en consommant le carnet : on achète aux vendeurs, on vend aux acheteurs."""
    reste, cout, quantite = abs(montant), 0.0, 0.0
    for prix, taille in carnet[1] if montant > 0 else carnet[0]:
        pris = min(reste, prix * taille)
        cout, quantite, reste = cout + pris, quantite + pris / prix, reste - pris
        if reste <= 1e-9:
            return cout / quantite
    raise ValueError("carnet trop mince pour cette mise")


def executer(pf, actif, delta, prix, t, motif, config, journal, nom):
    """Ajoute `delta` unités (négatif = vente). Solde la partie fermée, puis ouvre ou complète le reste."""
    if abs(delta) * prix < 0.01:
        return
    p = pf["positions"].get(actif)
    gain, avant = 0.0, p["qte"] if p else 0.0
    if p and avant * delta < 0:
        ferme = min(abs(delta), abs(avant)) * (1 if avant > 0 else -1)
        gain = ferme * (prix - p["entree"])
    apres = avant + delta
    if abs(apres) * prix < 0.01:
        pf["positions"].pop(actif, None)
    elif not p or avant * apres < 0:
        pf["positions"][actif] = {"qte": apres, "entree": prix, "coupure": None, "ouvert_ms": t}
    else:
        if abs(apres) > abs(avant):
            p["entree"] = (avant * p["entree"] + delta * prix) / apres
        p["qte"] = apres
    frais = abs(delta) * prix * config["frais"][marche(actif)]
    pf["especes"] += gain - frais
    pf["frais"] += frais
    pf["ordres"] += 1
    journal.append({
        "t": t, "bot": nom, "actif": actif, "sens": "achat" if delta > 0 else "vente", "montant": round(abs(delta) * prix, 2),
        "prix": prix, "frais": round(frais, 4), "gain": round(gain, 4), "motif": motif,
    })


def suivre_baisse(pf, equite):
    pf["sommet"] = max(pf["sommet"], equite)
    pf["pire_baisse"] = max(pf["pire_baisse"], 1 - equite / pf["sommet"] if pf["sommet"] > 0 else 1.0)


def avancer(pf, bougies, financements, duree_ms, arret, leviers, config, journal, nom, prix_depart):
    """Rejoue dans l'ordre tout ce qui s'est passé depuis le dernier passage, même s'il a eu du retard.

    bougies : {actif: [(t, ouverture, haut, bas, clôture)]} terminées ; financements : {actif: [(t, taux)]} ;
    arret : perte totale qui stoppe le bot (None pour les témoins Tranquille).
    """
    par_t = {}
    for a, liste in bougies.items():
        for b in liste:
            par_t.setdefault(b[0], {})[a] = b
    clotures, glisse = dict(prix_depart), config["glissement_coupure"]
    for t in sorted(par_t):
        lot = par_t[t]
        for a, liste in financements.items():
            for tf, taux in liste:
                p = pf["positions"].get(a)
                if p and a in lot and t <= tf < t + duree_ms and tf >= p["ouvert_ms"]:
                    cout = p["qte"] * lot[a][1] * taux  # taux positif : les parieurs à la hausse paient
                    pf["especes"] -= cout
                    pf["financement"] -= cout
        for a, (_, ouverture, haut, bas, cloture) in lot.items():
            clotures[a] = cloture
            p = pf["positions"].get(a)
            if not p or p["coupure"] is None or t < p["ouvert_ms"]:
                continue
            if p["qte"] > 0 and bas <= p["coupure"]:
                sortie = min(ouverture, p["coupure"]) * (1 - glisse)
            elif p["qte"] < 0 and haut >= p["coupure"]:
                sortie = max(ouverture, p["coupure"]) * (1 + glisse)
            else:
                continue
            pf["bloques"][a], pf["niveaux"][a] = (1 if p["qte"] > 0 else -1), 0
            executer(pf, a, -p["qte"], sortie, t + duree_ms, "coupure de perte", config, journal, nom)
        if not pf["positions"]:
            suivre_baisse(pf, pf["especes"])
        else:
            equite = valeur(pf, clotures)
            garantie = sum(abs(p["qte"]) * clotures[a] / (2 * leviers[a]) for a, p in pf["positions"].items())
            if equite <= garantie:
                journal.append({"t": t + duree_ms, "bot": nom, "actif": "", "sens": "liquidation", "montant": 0, "prix": 0,
                                "frais": 0, "gain": round(-pf["especes"], 4), "motif": "levier : tout le capital restant est perdu"})
                pf.update(positions={}, niveaux={}, especes=0.0, arret="liquidé")
                equite = 0.0
            suivre_baisse(pf, equite)
        if arret is not None and not pf["arret"] and valeur(pf, clotures) <= pf["capital"] * (1 - arret):
            for a in list(pf["positions"]):
                q = pf["positions"][a]["qte"]
                executer(pf, a, -q, clotures[a] * (1 - glisse if q > 0 else 1 + glisse), t + duree_ms, "arrêt complet du bot", config, journal, nom)
            pf.update(niveaux={}, arret="perte maximale atteinte")
