"""Cerveau 3, Copie : suit la position moyenne de traders réels, choisis avant le départ puis figés."""
import hashlib

from .. import donnees as sources
from ..risque import marche


def _acceptable(t, r):
    p, capital = t["perf"], t["capital"]
    return (
        capital >= r["capital_min"] and p["week"]["pnl"] > 0 and p["month"]["pnl"] > 0 and p["allTime"]["pnl"] > 0
        and r["roi_mois_min"] <= p["month"]["roi"] <= r["roi_mois_max"] and p["week"]["vlm"] > 0
        and p["month"]["vlm"] <= capital * r["rotation_max"]  # écarte les robots teneurs de marché
    )


def choisir(config, src=sources, a_examiner=260):
    """10 traders qui détiennent nos cryptos et 10 qui détiennent nos actions : les plus exposés, donc les plus copiables."""
    r = config["copie"]
    eligibles = [t for t in src.classement() if _acceptable(t, r)]
    # Ordre sans rapport avec le gain affiché, mais reproductible : on évite « le premier du classement ».
    eligibles.sort(key=lambda t: hashlib.sha256(t["adresse"].encode()).hexdigest())
    examines = eligibles[:a_examiner]
    choix = {}
    for m, actifs in config["actifs"].items():
        if not actifs:
            continue
        dex = actifs[0].split(":")[0] if ":" in actifs[0] else ""

        def exposition(t):
            try:
                pos = src.positions(t["adresse"], dex)
            except sources.SourceIndisponible:
                return 0
            return sum(abs(v) for a, v in pos.items() if a in actifs) / t["capital"]

        parts = src.en_parallele(lambda i: exposition(examines[i]), range(len(examines)), fils=5)
        retenus = sorted((i for i in parts if parts[i] >= 0.02), key=lambda i: -parts[i])[: r["traders_par_marche"]]
        choix[m] = [{"adresse": examines[i]["adresse"], "capital": round(examines[i]["capital"]),
                     "roi_mois": round(examines[i]["perf"]["month"]["roi"], 3)} for i in retenus]
    return {"traders": choix, "eligibles": len(eligibles), "examines": len(examines)}


def lire_positions(traders, actifs, src=sources):
    """{marché: [positions de chaque trader]} ; un trader illisible est ignoré pour cette fois."""
    sortie, perdus = {}, 0
    for m, liste in traders.items():
        dex = actifs[m][0].split(":")[0] if ":" in actifs[m][0] else ""

        def lire(adresse):
            try:
                return src.positions(adresse, dex)
            except sources.SourceIndisponible:
                return None

        lues = list(src.en_parallele(lire, [t["adresse"] for t in liste]).values())
        perdus += lues.count(None)
        sortie[m] = [p for p in lues if p is not None]
    if traders and not any(sortie.values()):
        raise sources.SourceIndisponible("aucun trader lisible")
    return sortie, perdus


def decider(donnees):
    niveaux, raisons = {}, {}
    for a in donnees["actifs"]:
        pos = [p[a] for p in donnees["traders"].get(marche(a), []) if a in p]
        hausse, baisse = sum(v > 0 for v in pos), sum(v < 0 for v in pos)
        accord = (hausse - baisse) / max(4, hausse + baisse)  # il faut 2 traders d'accord pour un avis, 3 pour un avis fort
        n = 2 if abs(accord) >= 0.6 else 1 if abs(accord) > 0.25 else 0
        niveaux[a] = n if accord > 0 else -n
        raisons[a] = f"{hausse} trader(s) à la hausse, {baisse} à la baisse, sur {len(donnees['traders'].get(marche(a), []))} suivis"
    return niveaux, raisons, {"traders_illisibles": donnees.get("traders_perdus", 0)}
