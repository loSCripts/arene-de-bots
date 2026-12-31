"""Les vrais prix de la bourse américaine, lus chez Yahoo Finance. Lecture publique : aucun compte, aucune clé."""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import httpx
import numpy as np

from . import bourse

YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/"
TAUX = "^IRX"  # le taux des bons du Trésor américain à 3 mois
CALME = 20 * 60_000  # le prix de clôture officiel arrive quelques minutes après la fermeture


class Indisponible(Exception):
    """Des prix manquent : on ne décide rien, le passage suivant rattrapera."""


class Inconnu(Exception):
    """Yahoo ne connaît pas, ou plus, ce titre."""


def jour(d):
    return (d - date(1970, 1, 1)).days


def date_de(j):
    return date.fromordinal(int(j) + date(1970, 1, 1).toordinal())


def _demander(client, titre, essais=4, **quoi):
    erreur = None
    for i in range(essais):
        if i:
            time.sleep(2**i)
        try:
            r = client.get(YAHOO + titre.replace("^", "%5E").replace(".", "-"), params=quoi)
            if r.status_code == 200:
                return r.json()["chart"]["result"][0]
            erreur = f"réponse {r.status_code}"
        except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError) as e:
            erreur = type(e).__name__
            continue
        if r.status_code == 404:
            raise Inconnu(titre)
    raise Indisponible(f"{titre} : {erreur}")


def _tous(titres, faire):
    with httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (Etrave, projet personnel)"}) as client, ThreadPoolExecutor(4) as ex:
        def un(t):
            try:
                return t, faire(client, t)
            except (Indisponible, Inconnu) as e:
                return t, e
        return dict(ex.map(un, titres))


class Marche:
    """Les prix de chaque séance : grilles [jours × titres], nan avant la cotation. La dernière séance peut être en cours."""

    def __init__(self, jours, titres, ouverture, cloture, ajuste, taux, dividendes=None, cote=None, fini=None):
        self.jours, self.titres = np.asarray(jours), list(titres)
        self.ouverture, self.cloture, self.ajuste, self.taux = ouverture, cloture, ajuste, taux
        self.dividendes = dividendes or {}  # {(jour, titre): dollars par action}
        self.cote = np.isfinite(cloture) if cote is None else cote  # faux : pas d'échange ce jour-là, les prix sont ceux d'avant
        self.fini = len(self.jours) - 1 if fini is None else fini  # la dernière séance terminée
        self.ou = {t: i for i, t in enumerate(self.titres)}

    def prix(self, quoi, i, titres):
        return {t: float(quoi[i, self.ou[t]]) for t in titres}


def _colonnes(r):
    """Une série de Yahoo : jour, ouverture, clôture, clôture avec dividendes."""
    q, decalage = r["indicators"]["quote"][0], r["meta"].get("gmtoffset", 0)
    nombre = lambda l: np.array([np.nan if x is None else x for x in l], float)
    t, c = (np.array(r["timestamp"]) + decalage) // 86400, nombre(q["close"])
    a, o = nombre(r["indicators"]["adjclose"][0]["adjclose"]) if "adjclose" in r["indicators"] else c, nombre(q["open"])
    bon = np.isfinite(c) & (c > 0)
    j, garde = np.unique(t[bon][::-1], return_index=True)  # deux lignes pour un même jour : la dernière est la bonne
    o, c, a = (x[bon][::-1][garde] for x in (o, c, a))
    return j, np.where(np.isfinite(o) & (o > 0), o, c), c, np.where(np.isfinite(a), a, c)


def charger(titres, maintenant, repere="SPY", duree="5y"):
    """Cinq ans de prix. Les divisions d'actions sont déjà corrigées par Yahoo ; les titres qu'il ne connaît plus sont laissés de côté."""
    r = _tous([*dict.fromkeys([repere, TAUX, *titres])], lambda c, t: _demander(c, t, range=duree, interval="1d", events="div,splits"))
    pannes = [t for t, x in r.items() if isinstance(x, Indisponible)]
    if pannes or isinstance(r[repere], Inconnu) or isinstance(r[TAUX], Inconnu):
        raise Indisponible(f"sans réponse pour {', '.join(pannes[:5]) or repere}")
    titres = [t for t in titres if not isinstance(r[t], Inconnu)]
    jours = _colonnes(r[repere])[0]
    ouverture, cloture, ajuste, cote = (np.full((len(jours), len(titres)), np.nan) for _ in range(4))
    dividendes = {}

    def poser(serie):
        """Range une série sur les jours de bourse. Un jour sans échange garde le dernier prix connu."""
        j, *valeurs = serie
        ou = np.searchsorted(j, jours, "right") - 1
        exact = (ou >= 0) & (j[np.maximum(ou, 0)] == jours)
        o, c, a = (np.where(ou >= 0, v[np.maximum(ou, 0)], np.nan) for v in valeurs)
        return np.where(exact, o, c), c, a, exact

    for i, t in enumerate(titres):
        ouverture[:, i], cloture[:, i], ajuste[:, i], cote[:, i] = poser(_colonnes(r[t]))
        decalage = r[t]["meta"].get("gmtoffset", 0)
        for x in r[t].get("events", {}).get("dividends", {}).values():
            dividendes[int((x["date"] + decalage) // 86400), t] = float(x["amount"])
    fin = bourse.horaires(date_de(jours[-1]))[1] + CALME
    return Marche(jours, titres, ouverture, cloture, ajuste, np.nan_to_num(poser(_colonnes(r[TAUX]))[1]) / 100, dividendes, cote > 0, len(jours) - 1 - (maintenant < fin))


def direct(titres):
    """La dernière séance, de 5 minutes en 5 minutes : les instants, puis pour chaque titre son dernier prix, la clôture d'avant et ses prix."""
    r = {t: x for t, x in _tous(titres, lambda c, t: _demander(c, t, essais=2, range="1d", interval="5m")).items() if isinstance(x, dict) and x.get("timestamp")}
    if not r:
        return [], {}
    temps = sorted({t - t % 300 for x in r.values() for t in x["timestamp"] if t >= x["meta"]["currentTradingPeriod"]["regular"]["start"] or t < x["meta"]["currentTradingPeriod"]["pre"]["start"]})
    sortie = {}
    for n, x in r.items():
        connus = {t - t % 300: p for t, p in zip(x["timestamp"], x["indicators"]["quote"][0]["close"]) if p}
        veille = x["meta"].get("chartPreviousClose") or x["meta"]["regularMarketPrice"]
        points, dernier = [], next((connus[t] for t in temps if t in connus), veille)
        for t in temps:
            points.append(dernier := connus.get(t, dernier))
        sortie[n] = {"dernier": float(x["meta"]["regularMarketPrice"]), "veille": float(veille), "points": points}
    return [1000 * (t + 300) for t in temps], sortie  # une barre de 5 minutes donne le prix de sa fin
