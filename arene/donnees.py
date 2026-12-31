"""Lecture des données publiques : prix, carnets, financement, actualités, traders. Aucun compte, aucune clé."""
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime

import httpx

HYPERLIQUID = "https://api.hyperliquid.xyz/info"  # lecture seule : le point « exchange » (ordres) n'est jamais utilisé
CLASSEMENT = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"
PEUR_AVIDITE = "https://api.alternative.me/fng/?limit=1"
FLUX_GENERAUX = {
    "CoinDesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "Cointelegraph": "https://cointelegraph.com/rss",
    "CNBC": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "MarketWatch": "https://feeds.content.dowjones.io/public/rss/mw_topstories",
}
FLUX_YAHOO = "https://feeds.finance.yahoo.com/rss/2.0/headline?s={}&region=US&lang=en-US"
MOTS_CLES = {
    "BTC": r"bitcoin|btc", "ETH": r"ethereum|ether|eth", "SOL": r"solana", "BNB": r"bnb", "AVAX": r"avalanche|avax",
    "XRP": r"xrp|ripple", "DOGE": r"dogecoin|doge",
    "NVDA": r"nvidia|nvda", "AAPL": r"apple|aapl", "GOOGL": r"google|alphabet|googl", "AMZN": r"amazon|amzn",
    "TSLA": r"tesla|tsla",
}

_client = httpx.Client(timeout=25, follow_redirects=True, headers={"User-Agent": "arene-bots/1.0 (simulation personnelle)"})


class SourceIndisponible(Exception):
    pass


def symbole(actif):
    """xyz:NVDA -> NVDA"""
    return actif.split(":")[-1]


def _demander(corps, essais=4):
    erreur = None
    for i in range(essais):
        try:
            r = _client.post(HYPERLIQUID, json=corps)
            if r.status_code == 200:
                return r.json()
            erreur = f"HTTP {r.status_code}"
            if r.status_code not in (429, 500, 502, 503, 504):
                break
        except httpx.HTTPError as e:
            erreur = repr(e)
        time.sleep(1.5 * 2**i)
    raise SourceIndisponible(f"Hyperliquid {corps.get('type')} : {erreur}")


def contexte(actifs):
    """Prix milieu, financement horaire et levier maximal de chaque actif, pris au même instant."""
    sortie = {}
    for dex in sorted({a.split(":")[0] if ":" in a else "" for a in actifs}):
        meta, ctx = _demander({"type": "metaAndAssetCtxs", **({"dex": dex} if dex else {})})
        for u, c in zip(meta["universe"], ctx):
            if u["name"] in actifs and not u.get("isDelisted"):
                sortie[u["name"]] = {
                    "prix": float(c["midPx"] or c["markPx"]),
                    "financement": float(c["funding"]),
                    "levier_max": u["maxLeverage"],
                }
    manquants = set(actifs) - set(sortie)
    if manquants:
        raise SourceIndisponible(f"pas de prix pour {sorted(manquants)}")
    return sortie


def carnet(actif):
    """Carnet d'ordres : ([(prix, quantité)] acheteurs, [(prix, quantité)] vendeurs)."""
    achats, ventes = _demander({"type": "l2Book", "coin": actif})["levels"]
    lire = lambda cote: [(float(n["px"]), float(n["sz"])) for n in cote]
    return lire(achats), lire(ventes)


def bougies(actif, intervalle, debut_ms, fin_ms=None):
    """Bougies terminées uniquement : [(début_ms, ouverture, haut, bas, clôture)]."""
    fin_ms = fin_ms or int(time.time() * 1000)
    brut = _demander({"type": "candleSnapshot", "req": {"coin": actif, "interval": intervalle, "startTime": int(debut_ms), "endTime": fin_ms}})
    return [(b["t"], float(b["o"]), float(b["h"]), float(b["l"]), float(b["c"])) for b in brut if b["T"] < fin_ms]


def financements(actif, debut_ms):
    """Taux de financement déjà versés, un par heure : [(heure_ms, taux)]."""
    brut = _demander({"type": "fundingHistory", "coin": actif, "startTime": int(debut_ms)})
    return [(f["time"], float(f["fundingRate"])) for f in brut]


def financements_longs(actif, debut_ms):
    """Comme financements, mais sur plusieurs mois : la source ne donne que 500 heures par demande."""
    tout, t = [], debut_ms
    while lot := financements(actif, t):
        tout += lot
        t = lot[-1][0] + 1
        time.sleep(2.6)  # le serveur limite ces demandes à une vingtaine par minute
    return tout


def en_parallele(fonction, elements, fils=4):
    with ThreadPoolExecutor(fils) as ex:
        return dict(zip(elements, ex.map(fonction, elements)))


def peur_avidite():
    r = _client.get(PEUR_AVIDITE)
    r.raise_for_status()
    return int(r.json()["data"][0]["value"])


def peur_avidite_passe(jours):
    """{numéro du jour depuis 1970: indice}"""
    r = _client.get(PEUR_AVIDITE, params={"limit": jours})
    r.raise_for_status()
    return {int(x["timestamp"]) // 86400: int(x["value"]) for x in r.json()["data"]}


def _lire_flux(url):
    r = _client.get(url)
    if r.status_code != 200 or len(r.content) > 5_000_000:
        raise SourceIndisponible(f"HTTP {r.status_code}, {len(r.content)} octets")
    titres = []
    for element in ET.fromstring(r.content).iter("item"):
        titre = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", element.findtext("title") or "")).strip()[:180]
        try:
            age = (time.time() - parsedate_to_datetime(element.findtext("pubDate")).timestamp()) / 3600
        except (TypeError, ValueError):
            continue
        if titre and -1 <= age <= 24:
            titres.append({"titre": titre, "age_h": round(max(age, 0), 1)})
    return titres


def actualites(actifs):
    """Titres de moins de 24 h par actif, et liste des flux en panne. Un flux en panne ne bloque pas les autres."""
    urls = dict(FLUX_GENERAUX)
    for a in actifs:
        s = symbole(a)
        urls[f"Yahoo {s}"] = FLUX_YAHOO.format(s if ":" in a else f"{s}-USD")

    def lire(nom):
        try:
            return _lire_flux(urls[nom])
        except Exception as e:  # réseau, XML invalide, blocage : on continue sans ce flux
            return f"{type(e).__name__}: {e}"[:160]

    resultats = en_parallele(lire, list(urls), fils=8)
    pannes = {n: r for n, r in resultats.items() if isinstance(r, str)}
    par_actif = {}
    for a in actifs:
        s, vus = symbole(a), {}
        mot = re.compile(rf"\b({MOTS_CLES.get(s, re.escape(s.lower()))})\b", re.I)
        for nom, titres in resultats.items():
            if isinstance(titres, str):
                continue
            for t in titres:
                # Les flux Yahoo d'un actif contiennent aussi des articles voisins : on garde ceux qui le citent.
                if mot.search(t["titre"]):
                    vus.setdefault(t["titre"].lower(), {**t, "source": nom})
        par_actif[a] = sorted(vus.values(), key=lambda t: t["age_h"])
    return par_actif, pannes


def classement():
    """Classement public complet des traders (environ 40 Mo)."""
    r = _client.get(CLASSEMENT, timeout=90)
    r.raise_for_status()
    lignes = []
    for t in r.json()["leaderboardRows"]:
        perf = {nom: {k: float(v) for k, v in p.items()} for nom, p in t["windowPerformances"]}
        lignes.append({"adresse": t["ethAddress"], "capital": float(t["accountValue"]), "perf": perf})
    return lignes


def positions(adresse, dex=""):
    """Positions publiques d'un trader : {actif: valeur signée en $}."""
    etat = _demander({"type": "clearinghouseState", "user": adresse, **({"dex": dex} if dex else {})})
    sortie = {}
    for p in etat["assetPositions"]:
        p = p["position"]
        signe = 1 if float(p["szi"]) > 0 else -1
        sortie[p["coin"]] = signe * abs(float(p["positionValue"]))
    return sortie
