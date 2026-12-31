"""Les méthodes publiées. Le test sur le passé et les bots en direct utilisent exactement ce même code.

Chaque fonction reçoit des grilles [jours × actifs] et rend une grille de forces entre -1 et +1 : la ligne t n'utilise que
les prix connus à la clôture du jour t. Un actif pas encore coté, ou disparu, vaut nan.
"""
import numpy as np


def _fenetres(x, n):
    return np.lib.stride_tricks.sliding_window_view(x, n, axis=0)


def _glissant(x, n, f):
    """f sur les n derniers jours, jour présent compris. nan tant qu'il n'y a pas n jours."""
    s = np.full_like(x, np.nan)
    if len(x) >= n:
        s[n - 1 :] = f(_fenetres(x, n), -1)
    return s


def moyenne(x, n):
    c = np.cumsum(np.concatenate([np.zeros((1, x.shape[1])), np.nan_to_num(x)]), 0)
    k = np.cumsum(np.concatenate([np.zeros((1, x.shape[1])), np.isfinite(x)]), 0)
    s = np.full_like(x, np.nan)
    if len(x) >= n:
        plein = k[n:] - k[:-n] == n
        s[n - 1 :] = np.where(plein, (c[n:] - c[:-n]) / n, np.nan)
    return s


def _retour(C, n):
    r = np.full_like(C, np.nan)
    r[n:] = C[n:] / C[:-n] - 1
    return r


def _suiveur(C, entree, seuil_du_jour):
    """Entre quand `entree` est vrai, puis sort quand la clôture passe sous un seuil qui ne fait que monter."""
    dedans, seuil, f = np.zeros(C.shape[1], bool), np.full(C.shape[1], -np.inf), np.full_like(C, np.nan)
    for t in range(len(C)):
        connu = np.isfinite(C[t]) & np.isfinite(seuil_du_jour[t])
        seuil = np.where(dedans & connu, np.maximum(seuil, seuil_du_jour[t]), seuil)
        reste = dedans & np.isfinite(C[t]) & (C[t] > seuil)
        entre = connu & ~reste & entree[t] & (C[t] > seuil_du_jour[t])
        seuil = np.where(entre, seuil_du_jour[t], np.where(reste, seuil, -np.inf))
        dedans = reste | entre
        f[t] = np.where(connu, dedans.astype(float), np.nan)
    return f


def couloirs(C, haut=20, bas=40, largeur=2.0):
    """Zarattini, Antonacci (2024) : entrée au-dessus du plus proche de deux couloirs (Donchian et Keltner), sortie sous le plus
    proche des deux couloirs du bas."""
    pas = np.abs(np.diff(C, axis=0, prepend=np.full((1, C.shape[1]), np.nan)))
    dessus = np.fmin(_glissant(C, haut, np.max), moyenne(C, haut) + largeur * 1.4 * moyenne(pas, haut))
    dessous = np.fmax(_glissant(C, bas, np.min), moyenne(C, bas) - largeur * 1.4 * moyenne(pas, bas))
    return _suiveur(C, C >= dessus, dessous)


def mouvement(H, B, C, n=42):
    """Mouvement quotidien moyen, en prix (« average true range » de Wilder, en moyenne simple)."""
    veille = np.concatenate([np.full((1, C.shape[1]), np.nan), C[:-1]])
    return moyenne(np.fmax(H - B, np.fmax(np.abs(H - veille), np.abs(B - veille))), n)


def records(H, B, C, recul=10.0, n=42):
    """Wilcox, Crittenden (2005) et Zarattini, Pagani, Wilcox (2025) : acheter au plus haut historique, sortir après un recul
    de `recul` fois le mouvement quotidien."""
    sommet = np.fmax.accumulate(np.where(np.isfinite(C), C, -np.inf), 0)
    age = np.cumsum(np.isfinite(C), 0)
    return _suiveur(C, (C >= sommet) & (age > 252), C - recul * mouvement(H, B, C, n))


def tendance(C, durees=(21, 63, 252), baisse=False):
    """Moskowitz, Ooi, Pedersen (2012) et Hurst, Ooi, Pedersen (2017) : le sens des 1, 3 et 12 derniers mois."""
    f = np.nanmean(np.stack([np.where(np.isfinite(_retour(C, n)), np.sign(_retour(C, n)), 0.0) for n in durees]), 0)
    f = np.where(np.isfinite(_retour(C, max(durees))), f, np.nan)
    return f if baisse else np.where(np.isfinite(f), np.maximum(f, 0), np.nan)


def fins_de_mois(jours):
    """Vrai le dernier jour coté de chaque mois."""
    m = (np.asarray(jours) * 86400).astype("datetime64[s]").astype("datetime64[M]").astype(int)
    return np.append(m[1:] != m[:-1], False)


def _figer(f, quand):
    """La force ne change que les jours choisis ; entre deux, on garde la dernière décidée."""
    sortie, derniere = np.full_like(f, np.nan), np.full(f.shape[1], np.nan)
    for t in range(len(f)):
        if quand[t]:
            derniere = f[t].copy()
        sortie[t] = np.where(np.isfinite(f[t]), derniere, np.nan)
    return sortie


def moyenne_longue(C, jours, duree=210):
    """Faber (2007) : investi si, en fin de mois, le prix dépasse sa moyenne des 10 derniers mois."""
    m = moyenne(C, duree)
    return _figer(np.where(np.isfinite(m), (C > m).astype(float), np.nan), fins_de_mois(jours))


def elan(C, quand, regarde=252, saute=0, garde=3, filtre=None, absolu=True, eligible=None):
    """Jegadeesh, Titman (1993) ; pour les secteurs, Faber (2010) et Antonacci (2014) : les `garde` plus forts des 12 derniers
    mois, et seulement ceux qui montent vraiment (`absolu`)."""
    passe = np.full_like(C, np.nan)
    passe[regarde:] = C[regarde - saute : len(C) - saute] / C[: len(C) - regarde] - 1
    m = moyenne(C, filtre) if filtre else None
    note = passe if eligible is None else np.where(eligible, passe, np.nan)
    choix = np.full_like(C, np.nan)
    for t in np.flatnonzero(quand):
        ligne = np.where(np.isfinite(C[t]), 0.0, np.nan)
        ok = np.flatnonzero(np.isfinite(note[t]))
        x = ok[np.argsort(-note[t, ok], kind="stable")][:garde]
        if absolu:
            x = x[note[t, x] > 0]
        if m is not None:
            x = x[C[t, x] > m[t, x]]
        ligne[x] = 1.0
        choix[t] = ligne
    return _figer(np.where(np.isfinite(C), np.nan_to_num(choix), np.nan), quand)


def agitation(C, n):
    """Écart-type des variations quotidiennes sur les n derniers jours."""
    r = np.full_like(C, np.nan)
    r[1:] = np.log(C[1:] / C[:-1])
    m1, m2 = moyenne(r, n), moyenne(r * r, n)
    return np.sqrt(np.maximum(m2 - m1 * m1, 0))


def formule_prudente(C, quand, garde=13, calme=0.5, regarde=252, saute=21, memoire=756):
    """Blitz, van Vliet (2007, 2018) : la moitié la plus calme des actions sur 3 ans, puis celles qui ont le plus monté."""
    a = agitation(C, memoire)
    with np.errstate(invalid="ignore"):
        limite = np.array([np.nanquantile(l, calme) if q and np.isfinite(l).any() else np.nan for l, q in zip(a, quand)])[:, None]
        return elan(C, quand, regarde, saute, garde, absolu=False, eligible=a <= limite)


def calme(C, quand, n=21, cible=0.15, an=252):
    """Moreira, Muir (2017) : chaque mois, miser à l'inverse de la variance du mois passé, sans dépasser 100 %."""
    a = agitation(C, n) * np.sqrt(an)
    with np.errstate(invalid="ignore", divide="ignore"):
        return _figer(np.where(np.isfinite(a), np.minimum(1, (cible / a) ** 2), np.nan), quand)


def rsi(C, n=2):
    """Indice de force relative de Wilder : 0 = que des baisses récentes, 100 = que des hausses."""
    d = np.diff(C, axis=0, prepend=np.full((1, C.shape[1]), np.nan))
    hausse, chute = np.full(C.shape[1], np.nan), np.full(C.shape[1], np.nan)
    s = np.full_like(C, np.nan)
    for t in range(1, len(C)):
        ok = np.isfinite(d[t])
        neuf = ok & ~np.isfinite(hausse)
        h, b = np.maximum(d[t], 0), np.maximum(-d[t], 0)
        hausse = np.where(neuf, h, np.where(ok, (hausse * (n - 1) + h) / n, np.nan))
        chute = np.where(neuf, b, np.where(ok, (chute * (n - 1) + b) / n, np.nan))
        with np.errstate(invalid="ignore", divide="ignore"):
            s[t] = np.where(hausse + chute > 0, 100 * hausse / (hausse + chute), 50.0)
        s[t] = np.where(ok, s[t], np.nan)
    return s


def rebond(C, seuil=10, filtre=200, sortie=5, duree=2):
    """Connors, Alvarez (2008) : dans un marché au-dessus de sa moyenne longue, acheter une chute brutale et revendre au premier
    retour au-dessus de la moyenne de 5 jours."""
    r, longue, courte = rsi(C, duree), moyenne(C, filtre), moyenne(C, sortie)
    dedans, f = np.zeros(C.shape[1], bool), np.full_like(C, np.nan)
    for t in range(len(C)):
        connu = np.isfinite(longue[t]) & np.isfinite(r[t])
        dedans = connu & ((dedans & (C[t] <= courte[t])) | ((r[t] < seuil) & (C[t] > longue[t])))
        f[t] = np.where(connu, dedans.astype(float), np.nan)
    return f


def fin_de_mois(C, jours, avant=1, apres=3):
    """Lakonishok, Smidt (1988) : investi du dernier jour d'un mois au troisième du suivant. Le calendrier est connu d'avance."""
    m = (np.asarray(jours) * 86400).astype("datetime64[s]").astype("datetime64[M]").astype(int)
    T = len(m)
    rang, reste = np.zeros(T, int), np.zeros(T, int)
    for t in range(T):
        rang[t] = rang[t - 1] + 1 if t and m[t] == m[t - 1] else 1
    for t in range(T - 1, -1, -1):
        reste[t] = reste[t + 1] + 1 if t < T - 1 and m[t] == m[t + 1] else 1
    demain_dedans = np.zeros(T, bool)
    demain_dedans[:-1] = (reste[1:] <= avant) | (rang[1:] <= apres)
    return np.where(np.isfinite(C), demain_dedans[:, None].astype(float), np.nan)


def tailles(force, vol, cible, nombre=None, chacun=1.0, plafond=1.0):
    """De la force à la mise : chaque actif reçoit la même part de risque. Plus il s'agite, moins on y met.

    nombre : entre combien d'actifs le risque est partagé (par défaut, tous ceux qui sont suivis ce jour-là)."""
    n = nombre if nombre else np.maximum(np.isfinite(force).sum(1, keepdims=True), 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        w = np.where(np.isfinite(force) & (vol > 0), force * cible / vol / n, 0.0)
    w = np.clip(np.nan_to_num(w), -chacun, chacun)
    total = np.abs(w).sum(1, keepdims=True)
    return w * np.minimum(1, plafond / np.maximum(total, 1e-12))


# Deux règles de bots open source, recopiées à la main depuis leur code public (voir recherche/libres.py).

def ema(x, duree):
    a, e, s = 2 / (duree + 1), np.full(x.shape[1], np.nan), np.full_like(x, np.nan)
    for t in range(len(x)):
        ok = np.isfinite(x[t])
        e = np.where(ok, np.where(np.isfinite(e), e + a * (x[t] - e), x[t]), e)
        s[t] = np.where(ok, e, np.nan)
    return s


def suivi(C):
    """Combien de titres sont cotés chaque jour."""
    return np.maximum(np.isfinite(C).sum(1, keepdims=True), 1)


def _bascule(entre, sort, connu):
    """1 après une entrée, 0 après une sortie, inchangé entre les deux."""
    f, dedans = np.zeros(entre.shape), np.zeros(entre.shape[1], bool)
    for t in range(len(f)):
        dedans = connu[t] & np.where(dedans, ~sort[t], entre[t])
        f[t] = dedans
    return f


def croisement(C, rapide=15, lente=30, marge=0.00015):
    """Lean, MovingAverageCross : moyenne exponentielle rapide au-dessus de la lente."""
    a, b = ema(C, rapide), ema(C, lente)
    return _bascule(a > b * (1 + marge), a < b, np.cumsum(np.isfinite(C), 0) > lente) / suivi(C)


def deux_moyennes(C, courte=100, longue=300):
    """Zipline, dual_moving_average : moyenne de 100 jours au-dessus de celle de 300."""
    a, b = moyenne(C, courte), moyenne(C, longue)
    return np.where(np.isfinite(b), a > b, 0.0) / suivi(C)
