"""Les 7 bots. Chacun applique une méthode publiée, reçue à l'examen (recherche/RESULTATS-EXAMEN.md), avec les réglages de ses auteurs.

Personne ne les corrige à la main : après chaque séance, decider() relit les prix et rend les mises voulues, avec la raison en français.
"""
import numpy as np

from . import bourse
from . import methodes as m
from .prix import date_de, jour

NIVEAUX = {"prudent": 0.5, "equilibre": 1.0, "offensif": 1.5}  # la même méthode, avec la moitié de l'argent, tout l'argent, ou un emprunt en plus
INDICES = {"SPY": "S&P 500", "QQQ": "Nasdaq 100"}
SECTEURS = {"XLB": "Matériaux", "XLC": "Communication", "XLE": "Énergie", "XLF": "Finance", "XLI": "Industrie", "XLK": "Technologie", "XLP": "Produits du quotidien",
            "XLRE": "Immobilier", "XLU": "Eau et électricité", "XLV": "Santé", "XLY": "Loisirs et achats"}
# Les 120 plus grandes entreprises américaines par valeur en bourse, relevées le 31/12/2026. La liste ne bouge plus de l'année.
GRANDES = dict(x.split("=") for x in """AAPL=Apple|MSFT=Microsoft|GOOGL=Google (Alphabet)|NVDA=Nvidia|AMZN=Amazon|AVGO=Broadcom|META=Meta (Facebook)|TSLA=Tesla|BRK.B=Berkshire Hathaway|LLY=Eli Lilly|WMT=Walmart
JPM=JPMorgan|V=Visa|MU=Micron|AMD=AMD|XOM=ExxonMobil|JNJ=Johnson & Johnson|MA=Mastercard|CSCO=Cisco|ABBV=AbbVie|PLTR=Palantir|COST=Costco|PANW=Palo Alto Networks|CVX=Chevron|KO=Coca-Cola|PG=Procter & Gamble|GE=GE Aerospace
ORCL=Oracle|MRK=Merck|BAC=Bank of America|HD=Home Depot|UNH=UnitedHealth|INTC=Intel|ANET=Arista Networks|PM=Philip Morris|RTX=RTX|CRWD=CrowdStrike|TMO=Thermo Fisher|IBM=IBM|CAT=Caterpillar|TXN=Texas Instruments|NFLX=Netflix
MS=Morgan Stanley|AMGN=Amgen|WFC=Wells Fargo|GS=Goldman Sachs|LIN=Linde|DIS=Disney|AMAT=Applied Materials|DELL=Dell|LRCX=Lam Research|VZ=Verizon|GEV=GE Vernova|GILD=Gilead|MCD=McDonald's|AXP=American Express|ABT=Abbott
PEP=PepsiCo|WELL=Welltower|APH=Amphenol|C=Citigroup|BLK=BlackRock|TMUS=T-Mobile|KLAC=KLA|NEE=NextEra Energy|UNP=Union Pacific|ADI=Analog Devices|QCOM=Qualcomm|DE=John Deere|DHR=Danaher|COP=ConocoPhillips|APP=AppLovin|T=AT&T
SCHW=Charles Schwab|FTNT=Fortinet|ACN=Accenture|TJX=TJX|PFE=Pfizer|ISRG=Intuitive Surgical|LMT=Lockheed Martin|CB=Chubb|STX=Seagate|MRVL=Marvell|SPGI=S&P Global|BX=Blackstone|PGR=Progressive|WDC=Western Digital
VRTX=Vertex|MO=Altria|ETN=Eaton|MCK=McKesson|BA=Boeing|ADP=ADP|PLD=Prologis|CRM=Salesforce|SBUX=Starbucks|UBER=Uber|LOW=Lowe's|PH=Parker-Hannifin|CME=CME Group|MDT=Medtronic|BMY=Bristol-Myers Squibb|SNOW=Snowflake
NEM=Newmont|SYK=Stryker|BKNG=Booking|SO=Southern Company|ABNB=Airbnb|REGN=Regeneron|HCA=HCA Healthcare|VLO=Valero|EQIX=Equinix|MPC=Marathon Petroleum|MAR=Marriott|GD=General Dynamics|PSX=Phillips 66|CVS=CVS Health
MRSH=Marsh McLennan|ICE=Intercontinental Exchange|COF=Capital One""".replace("\n", "|").split("|"))
NOMS = {"VTI": "Bourse américaine", **INDICES, **SECTEURS, **GRANDES}
PRESENTS = 0.95  # part des titres d'un bot dont il faut connaître le prix pour décider


def _pct(x, signe=True):
    return f"{100 * x:{'+' if signe else ''}.1f} %".replace(".", ",").replace("-", "−")


def _trimestre(j):
    return m.fins_de_mois(j) & np.isin(j.astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12, (2, 5, 8, 11))


def _chaque_soir(j):
    return np.ones(len(j), bool)


# Chaque règle reçoit les prix de ses titres et rend les mises [jours × titres], qui font au plus 100 % de l'argent.
def _ancre(C, j):
    return np.isfinite(C).astype(float)


def _boussole(C, j):
    return m.moyenne_longue(C, j) / 2


def _voile(C, j):
    return m.calme(C, m.fins_de_mois(j)) / 2


def _sillage(C, j):
    return m.deux_moyennes(C)


def _radar(C, j):
    return m.croisement(C)


def _courant(C, j):
    return m.elan(C, m.fins_de_mois(j)) / 3


def _equipage(C, j):
    return m.formule_prudente(C, _trimestre(j)) / 13


# Et ce que chaque bot répond quand on lui demande pourquoi, avec les prix du soir où il a décidé.
def _compare(x, y, quoi):
    ecart = lambda e: _pct(e, False) if e >= 0.0005 else "à peine"
    return [f"{ecart(abs(a / b - 1))} {'au-dessus' if a > b else 'en dessous'} de {quoi}" for a, b in zip(x[-1], y[-1])]


def _dire_boussole(C, w):
    return [x[0].upper() + x[1:] for x in _compare(C, m.moyenne(C, 210), "sa moyenne des 10 derniers mois")]


def _dire_voile(C, w):
    return [f"Bouge d'environ {_pct(x, False)} par jour : voile à {200 * p:.0f} %" for x, p in zip(m.agitation(C, 21)[-1], w)]


def _dire_sillage(C, w):
    return ["Moyenne de 100 jours " + x for x in _compare(m.moyenne(C, 100), m.moyenne(C, 300), "celle de 300 jours")]


def _dire_radar(C, w):
    return ["Moyenne de 15 jours " + x for x in _compare(m.ema(C, 15), m.ema(C, 30), "celle de 30 jours")]


def _dire_courant(C, w):
    monte = C[-1] / C[-253] - 1
    rang = np.argsort(np.argsort(-np.nan_to_num(monte, nan=-9))) + 1
    return [f"{_pct(x)} en un an, {r}{'er' if r == 1 else 'e'} secteur sur {len(monte)}" for x, r in zip(monte, rang)]


def _dire_equipage(C, w):
    return [f"Action calme, {_pct(x)} en un an" for x in C[-22] / C[-253] - 1]


# bot : (ses titres, sa règle, les soirs où elle décide, ses raisons)
BOTS = {
    "ancre": (["VTI"], _ancre, _chaque_soir, lambda C, w: ["Achète une fois pour toutes"]),
    "boussole": (list(INDICES), _boussole, m.fins_de_mois, _dire_boussole),
    "voile": (list(INDICES), _voile, m.fins_de_mois, _dire_voile),
    "sillage": (list(INDICES), _sillage, _chaque_soir, _dire_sillage),
    "radar": (list(INDICES), _radar, _chaque_soir, _dire_radar),
    "courant": (list(SECTEURS), _courant, m.fins_de_mois, _dire_courant),
    "equipage": (list(GRANDES), _equipage, _trimestre, _dire_equipage),
}
SORTIE = {"courant": "N'est plus parmi les 3 secteurs les plus forts", "equipage": "N'est plus parmi ses 13 actions calmes qui montent"}
TITRES = list(dict.fromkeys(t for titres, *_ in BOTS.values() for t in titres))


def decider(marche, t):
    """Les mises voulues après la clôture du jour t, avec seulement les prix connus ce soir-là : {bot: {titre: (part, raison)}}.

    La date de la séance suivante vient du calendrier : elle dit si le mois est fini."""
    j = np.append(marche.jours[: t + 1], jour(bourse.suivante(date_de(marche.jours[t]))))
    sortie = {}
    for nom, (titres, regle, quand, dire) in BOTS.items():
        la = [x for x in titres if x in marche.ou]
        if len(la) < PRESENTS * len(titres):
            return None
        C = marche.ajuste[: t + 1, [marche.ou[x] for x in la]]
        w = np.nan_to_num(regle(np.vstack([C, C[-1:]]), j)[-2])
        soir = np.flatnonzero(quand(j)[:-1])[-1]
        with np.errstate(invalid="ignore"):
            sortie[nom] = {x: (float(p), r) for x, p, r in zip(la, w, dire(C[: soir + 1], w)) if p > 0 or len(titres) < 3}
    return sortie
