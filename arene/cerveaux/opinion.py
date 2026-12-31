"""Cerveau 2, Opinion : suit l'humeur. Titres d'actualité, sens des paris de la foule, indice peur/avidité (crypto)."""
import math
import re

POSITIFS = """surge surges surged soar soars soared rally rallies rallied jump jumps jumped gain gains gained rise rises rising rose climb climbs
climbed beat beats record high highs bullish upgrade upgrades upgraded buy outperform strong growth boost boosts boosted approval approved
approves partnership wins win won expands expansion inflows inflow rebound rebounds recovers recovery optimism breakthrough tops topped
profit profits adoption accumulate accumulates raises raised momentum demand""".split()
NEGATIFS = """plunge plunges plunged crash crashes crashed drop drops dropped fall falls falling fell slump slumps slumped slide slides slid tumble
tumbles tumbled loss losses lose loses lost bearish downgrade downgrades downgraded sell selloff underperform weak weakness miss misses
missed lawsuit sues sued probe investigation ban bans banned hack hacked exploit fraud outflow outflows fear fears warning warns warned cut
cuts risk risks recall layoffs decline declines declined low lows liquidation liquidations liquidated delay delays delayed concern concerns
bubble antitrust fine fined""".split()
_POS, _NEG = (re.compile(rf"\b({'|'.join(m)})\b", re.I) for m in (POSITIFS, NEGATIFS))
FINANCEMENT_NORMAL = {"crypto": 0.0000125, "actions": 0.00000625}  # taux horaire quand la foule est neutre


def note_titres(titres):
    """De -1 à +1. Un titre récent compte plus qu'un titre d'hier ; il faut plusieurs titres pour une note forte."""
    total = poids = 0.0
    for t in titres:
        p, n = len(_POS.findall(t["titre"])), len(_NEG.findall(t["titre"]))
        if p != n:
            w = 0.5 ** (t["age_h"] / 12)
            total, poids = total + (w if p > n else -w), poids + w
    return total / max(poids, 1.5)


def decider(donnees):
    niveaux, raisons = {}, {}
    for a, d in donnees["actifs"].items():
        crypto = ":" not in a
        titres = note_titres(d["titres"])
        foule = math.tanh((d["financement"] - FINANCEMENT_NORMAL["crypto" if crypto else "actions"]) / 0.00002)
        parts, morceaux = [(0.75, titres), (0.25, foule)], [f"titres {titres:+.2f}", f"foule {foule:+.2f}"]
        if crypto and donnees.get("peur_avidite") is not None:
            indice = (donnees["peur_avidite"] - 50) / 50
            parts = [(0.6, titres), (0.2, foule), (0.2, indice)]
            morceaux.append(f"indice peur/avidité {indice:+.2f}")
        score = sum(p * v for p, v in parts)
        n = 2 if abs(score) >= 0.45 else 1 if abs(score) >= 0.15 else 0
        niveaux[a] = n if score > 0 else -n
        raisons[a] = f"Humeur {score:+.2f} ({', '.join(morceaux)} ; {len(d['titres'])} titres lus)"
    return niveaux, raisons, {}
