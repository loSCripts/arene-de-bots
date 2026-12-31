"""Vrais prix du passé, gardés sur le disque. Lecture publique : aucun compte, aucune clé.

python -m recherche.donnees crypto | actions | financement | perpetuels     télécharge un paquet

Crypto : toutes les paires contre USDT de Binance, y compris celles qui n'existent plus, pour ne pas tester
seulement sur les gagnantes. Actions, indices, matières premières et devises : Yahoo Finance, depuis 1970 au mieux.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np

CACHE = Path(__file__).parent / "cache"
JOUR = 86_400_000
BINANCE, BINANCE_PERP = "https://data-api.binance.vision", "https://fapi.binance.com"
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/"
STABLES = {"USDC", "BUSD", "TUSD", "USDP", "PAX", "DAI", "FDUSD", "USDS", "USDSB", "SUSD", "UST", "USTC", "AEUR", "EUR", "GBP", "AUD", "TRY", "BRL", "RUB", "BIDR",
           "IDRT", "UAH", "NGN", "ZAR", "PLN", "RON", "ARS", "JPY", "MXN", "CZK", "COP", "XUSD", "USD1", "USDE", "BFUSD", "EURI", "PAXG", "XAUT", "WBTC", "WBETH", "BETH",
           "BNSOL", "RLUSD", "U", "KGST"}

INDICES = ["^GSPC", "^NDX", "^IXIC", "^DJI", "^RUT", "SPY", "QQQ", "IWM", "DIA", "EFA", "EEM", "EWJ", "EWG", "EWU", "EWZ", "EWY", "FXI", "INDA"]
SECTEURS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "XLRE", "XLC", "SMH", "IBB"]
AUTRES = ["TLT", "IEF", "LQD", "HYG", "GLD", "SLV", "CPER", "USO", "UNG", "DBC", "UUP", "FXE", "FXY", "VNQ", "GC=F", "SI=F", "HG=F", "CL=F", "BZ=F", "NG=F", "PL=F", "EURUSD=X", "JPY=X", "BTC-USD", "ETH-USD"]
# Les grandes entreprises américaines du début des années 2000, gagnantes comme perdantes : choisies sans regarder la suite.
GRANDES_2000 = """MSFT GE CSCO XOM WMT INTC C IBM ORCL PFE HD KO T MRK BMY JNJ AIG PG VZ JPM BAC TXN QCOM ABT AMGN LLY CVX WFC MO DIS HPQ F GM PEP AXP MCD
MMM BA CAT DD IP HON AA NKE SBUX COST TGT LOW CVS WBA MDT UNH AMAT ADBE CMCSA EBAY AMZN YUM KMB CL GIS K SO DUK EXC AEP D NEE SLB HAL COP OXY EMR DE ITW GD LMT NOC RTX
UNP CSX NSC FDX UPS LUV GS MS SCHW USB PNC BK MET ALL TRV XRX GLW MU LRCX KLAC ADI NTAP VRSN CTSH PAYX ADP CI HUM BAX SYK BDX TMO DHR WM NEM FCX NUE WY PCG EIX CTL LUMN BBY KSS M GPS HRB""".split()
# Les actions américaines qu'on peut suivre en direct aujourd'hui. Attention : cette liste est connue après coup.
DIRECT = "NVDA AAPL GOOGL AMZN TSLA MSFT META AMD INTC MU NFLX PLTR AVGO TSM ORCL COIN MSTR HOOD CRCL COST LLY JPM V UNH SNDK MRVL PANW CRWD NET HIMS RIVN BABA".split()

_client = httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (recherche personnelle)"})


def _json(url, **params):
    erreur = None
    for i in range(6):
        try:
            r = _client.get(url, params=params)
            if r.status_code == 200:
                return r.json()
            erreur = f"HTTP {r.status_code} {r.text[:120]}"
            if r.status_code in (400, 404):
                break
            if r.status_code in (418, 429):
                time.sleep(float(r.headers.get("Retry-After", 20)))
        except httpx.HTTPError as e:
            erreur = repr(e)
        time.sleep(1.5 * 2**i)
    raise RuntimeError(f"{url} {params} : {erreur}")


def _pages(lire, debut, taille):
    """Enchaîne les pages d'une source qui répond par morceaux."""
    tout, t = [], debut
    while True:
        lot = lire(t)
        tout += lot
        if len(lot) < taille:
            return tout
        t = lot[-1][0] + 1


def _garder(dossier, nom, **colonnes):
    (CACHE / dossier).mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE / dossier / f"{nom.replace('^', '_').replace('=', '_')}.npz", **colonnes)


def _bougies_binance(racine, chemin, paire):
    lignes = _pages(lambda t: _json(racine + chemin, symbol=paire, interval="1d", startTime=t, limit=1000), 0, 1000)
    maintenant = int(time.time() * 1000)
    m = np.array([[float(x) for x in (l[0], l[1], l[2], l[3], l[4], l[7])] for l in lignes if l[6] < maintenant])
    if len(m):
        return dict(jour=(m[:, 0] // JOUR).astype(int), ouverture=m[:, 1], haut=m[:, 2], bas=m[:, 3], cloture=m[:, 4], volume=m[:, 5])


def crypto():
    paires = [s["baseAsset"] for s in _json(BINANCE + "/api/v3/exchangeInfo")["symbols"] if s["quoteAsset"] == "USDT"]
    paires = [b for b in paires if b not in STABLES and not (b.endswith(("UP", "DOWN", "BULL", "BEAR")) and b not in ("JUP", "SYRUP"))]

    def un(b):
        try:
            d = _bougies_binance(BINANCE, "/api/v3/klines", b + "USDT")
            if d:
                _garder("crypto", b, **d)
            return b, len(d["jour"]) if d else 0
        except Exception as e:
            return b, str(e)[:100]
    with ThreadPoolExecutor(5) as ex:
        r = dict(ex.map(un, paires))
    print("crypto :", sum(isinstance(v, int) and v > 0 for v in r.values()), "paires gardées sur", len(paires), "| ratées :", {k: v for k, v in r.items() if isinstance(v, str)})


def actions():
    def un(s):
        try:
            d = _json(YAHOO + s.replace("^", "%5E"), period1=0, period2=int(time.time()), interval="1d", events="div,splits")["chart"]["result"][0]
            q, t = d["indicators"]["quote"][0], np.array(d["timestamp"]) + d["meta"].get("gmtoffset", 0)
            c = {k: np.array([np.nan if x is None else x for x in q[k]], float) for k in ("open", "high", "low", "close", "volume")}
            aj = np.array([np.nan if x is None else x for x in d["indicators"]["adjclose"][0]["adjclose"]], float) if "adjclose" in d["indicators"] else c["close"]
            bon = np.isfinite(c["close"]) & (c["close"] > 0)
            jour, garde = np.unique((t // 86400)[bon], return_index=True)
            col = {k: v[bon][garde] for k, v in {**c, "ajuste": aj}.items()}
            aujourd_hui = int(time.time() // 86400)
            fini = jour < aujourd_hui  # la séance du jour n'est peut-être pas terminée
            for k in ("open", "high", "low"):
                col[k] = np.where(np.isfinite(col[k]) & (col[k] > 0), col[k], col["close"])
            _garder("actions", s, jour=jour[fini].astype(int), ouverture=col["open"][fini], haut=col["high"][fini], bas=col["low"][fini], cloture=col["close"][fini],
                    volume=np.nan_to_num(col["volume"][fini]), ajuste=col["ajuste"][fini])
            return s, int(fini.sum())
        except Exception as e:
            return s, str(e)[:100]
    tout = list(dict.fromkeys([*INDICES, *SECTEURS, *AUTRES, *GRANDES_2000, *DIRECT]))
    with ThreadPoolExecutor(4) as ex:
        r = dict(ex.map(un, tout))
    print("actions :", sum(isinstance(v, int) and v > 0 for v in r.values()), "gardées sur", len(tout), "| ratées :", {k: v for k, v in r.items() if isinstance(v, str)})


PERPETUELS = "BTC ETH SOL BNB XRP ADA DOGE LTC LINK AVAX DOT BCH TRX EOS ETC UNI ATOM NEAR AAVE SUI".split()


def financement():
    """Ce que les parieurs à la hausse ont payé aux parieurs à la baisse, toutes les 8 heures, depuis 2019."""
    def un(b):
        try:
            l = _pages(lambda t: [(x["fundingTime"], float(x["fundingRate"])) for x in _json(BINANCE_PERP + "/fapi/v1/fundingRate", symbol=b + "USDT", startTime=t, limit=1000)], 1_560_000_000_000, 1000)
            _garder("financement", b, t=np.array([x[0] for x in l]), taux=np.array([x[1] for x in l]))
            return b, len(l)
        except Exception as e:
            return b, str(e)[:100]
    with ThreadPoolExecutor(2) as ex:
        print("financement :", dict(ex.map(un, PERPETUELS)))


def perpetuels():
    def un(b):
        try:
            lignes = _pages(lambda t: _json(BINANCE_PERP + "/fapi/v1/klines", symbol=b + "USDT", interval="1d", startTime=t, limit=1000), 1_560_000_000_000, 1000)
            m = np.array([[float(x) for x in (l[0], l[1], l[2], l[3], l[4], l[7])] for l in lignes if l[6] < time.time() * 1000])
            _garder("perpetuels", b, jour=(m[:, 0] // JOUR).astype(int), ouverture=m[:, 1], haut=m[:, 2], bas=m[:, 3], cloture=m[:, 4], volume=m[:, 5])
            return b, len(m)
        except Exception as e:
            return b, str(e)[:100]
    with ThreadPoolExecutor(2) as ex:
        print("perpétuels :", dict(ex.map(un, PERPETUELS)))


def lire(dossier, nom):
    with np.load(CACHE / dossier / f"{nom.replace('^', '_').replace('=', '_')}.npz") as f:
        return {k: f[k] for k in f.files}


def noms(dossier):
    return sorted(p.stem for p in (CACHE / dossier).glob("*.npz"))


def tableau(dossier, liste, champ="cloture", debut=None, fin=None, jours=None):
    """Grille [jours × actifs]. Un trou reste un trou (nan) : jamais de prix inventé avant la cotation ou après la disparition."""
    d = {n: lire(dossier, n) for n in liste}
    if jours is None:
        jours = np.unique(np.concatenate([x["jour"] for x in d.values()]))
        jours = jours[(jours >= (debut or 0)) & (jours <= (fin or 10**9))]
    m = np.full((len(jours), len(liste)), np.nan)
    for i, n in enumerate(liste):
        ici = np.searchsorted(jours, d[n]["jour"])
        bon = (ici < len(jours)) & (jours[np.minimum(ici, len(jours) - 1)] == d[n]["jour"])
        m[ici[bon], i] = d[n][champ][bon]
    return jours, m


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for nom in sys.argv[1:]:
        depart = time.time()
        {"crypto": crypto, "actions": actions, "financement": financement, "perpetuels": perpetuels}[nom]()
        print(f"{nom} : {time.time() - depart:.0f} s")
