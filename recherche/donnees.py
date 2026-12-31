"""Vrais prix du passé, gardés sur le disque. Lecture publique : aucun compte, aucune clé.

python -m recherche.donnees     télécharge tout (environ 20 s)

Actions, secteurs et indices américains : Yahoo Finance, depuis 1970 au mieux.
"""
import io
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np

CACHE = Path(__file__).parent / "cache"
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/"
INDICES = ["^GSPC", "^NDX", "^IXIC", "^DJI", "^RUT", "SPY", "QQQ", "IWM", "DIA", "EFA", "EEM", "EWJ", "EWG", "EWU", "EWZ", "EWY", "FXI", "INDA"]
PAYS = "ECH EEM EFA EPHE EPP EWA EWC EWG EWH EWI EWJ EWL EWM EWO EWP EWQ EWS EWT EWU EWY EWZ EZA FXI GXG IDX ILF QQQ RSX SPY THD".split()
FONDS = "MDY IEV ILF EPP EDV SHY EFA IEF VNQ GSG AGG SPY EEM TLT GLD".split()  # actions, obligations, immobilier, matières premières
# Bourses étrangères, gardées pour le contre-examen
MONDE = "^N225 ^FTSE ^GDAXI ^FCHI ^HSI ^AXJO ^GSPTSE ^SSMI ^IBEX ^AEX ^BFX ^KS11 ^TWII ^BSESN ^STI ^JKSE ^MXX ^BVSP ^NZ50 FTSEMIB.MI ^ATX ^KLSE ^OMX".split()
SECTEURS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "XLRE", "XLC", "SMH", "IBB"]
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


def _garder(dossier, nom, **colonnes):
    (CACHE / dossier).mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE / dossier / f"{nom.replace('^', '_').replace('=', '_')}.npz", **colonnes)


def francais(nom):
    """Rendements quotidiens des secteurs américains depuis 1926, entreprises disparues comprises (Kenneth French, Dartmouth).

    Rend les jours, les colonnes et les valeurs en fraction ; nan quand un secteur n'existe pas encore."""
    f = CACHE / "french" / f"{nom}.npz"
    if not f.exists():
        r = _client.get(f"https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{nom}_CSV.zip")
        r.raise_for_status()
        z = zipfile.ZipFile(io.BytesIO(r.content))
        jours, valeurs, titres = [], [], None
        for ligne in z.read(z.namelist()[0]).decode("latin-1").splitlines():
            c = [x.strip() for x in ligne.split(",")]
            if len(c[0]) == 8 and c[0].isdigit():
                jour = int(np.datetime64(f"{c[0][:4]}-{c[0][4:6]}-{c[0][6:]}", "D").astype(int))
                if jours and jour <= jours[-1]:
                    break  # deuxième tableau du fichier : les mêmes secteurs, calculés autrement
                jours.append(jour)
                valeurs.append([float(x) for x in c[1:] if x])
            elif not jours and c[0] == "" and len(c) > 2:
                titres = c[1:]
        _garder("french", nom, jours=np.array(jours), titres=np.array(titres), valeurs=np.array(valeurs))
    d = lire("french", nom)
    return d["jours"], [str(t) for t in d["titres"]], np.where(d["valeurs"] <= -99, np.nan, d["valeurs"] / 100)


def actions(liste=None):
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
    tout = list(dict.fromkeys(liste or [*INDICES, *SECTEURS, *PAYS, *FONDS, *GRANDES_2000, *DIRECT, *MONDE]))
    with ThreadPoolExecutor(4) as ex:
        r = dict(ex.map(un, tout))
    print("actions :", sum(isinstance(v, int) and v > 0 for v in r.values()), "gardées sur", len(tout), "| ratées :", {k: v for k, v in r.items() if isinstance(v, str)})


def lire(dossier, nom):
    with np.load(CACHE / dossier / f"{nom.replace('^', '_').replace('=', '_')}.npz") as f:
        return {k: f[k] for k in f.files}


def noms(dossier):
    return sorted(p.stem for p in (CACHE / dossier).glob("*.npz"))


def grille(liste, debut=None, copie=False, dividendes=False):
    """Prix [jours × titres] sur le calendrier de la bourse américaine : ouverture, haut, bas, clôture.

    Avant la cotation, nan. Un jour isolé sans cotation garde le dernier prix.
    dividendes : les ajoute aux prix (utile aux obligations, dont presque tout le gain vient de là).
    copie : l'ouverture qui n'est qu'une copie de la clôture de la veille est remplacée par la clôture du jour.
    """
    jours = lire("actions", "^GSPC")["jour"]
    jours = jours[jours >= (debut or 0)]
    g = {k: np.full((len(jours), len(liste)), np.nan) for k in ("ouverture", "haut", "bas", "cloture", "volume")}
    for i, n in enumerate(liste):
        d = lire("actions", n)
        ici = np.searchsorted(jours, d["jour"])
        bon = (ici < len(jours)) & (jours[np.minimum(ici, len(jours) - 1)] == d["jour"])
        aj = d["ajuste"] / d["cloture"] if dividendes else 1.0
        for k in g:
            g[k][ici[bon], i] = (d[k] * (aj if k != "volume" else 1.0))[bon]
        c = g["cloture"][:, i]
        cotes = np.flatnonzero(np.isfinite(c))
        for t in cotes[0] + np.flatnonzero(~np.isfinite(c[cotes[0] : cotes[-1]])):
            for k in g:
                g[k][t, i] = 0.0 if k == "volume" else c[t - 1]
        if copie:
            meme = np.append(False, np.abs(g["ouverture"][1:, i] / c[:-1] - 1) < 1e-6)
            g["ouverture"][meme, i] = c[meme]
    return jours, g


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    actions()
