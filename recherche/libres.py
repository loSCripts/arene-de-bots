"""Les règles de bots open source connus, recopiées à la main depuis leur code public. Leur code n'est jamais exécuté.

Projets : pysystemtrade (Rob Carver, GPL-3), Lean (QuantConnect, Apache-2.0), zipline (Apache-2.0), awesome-systematic-trading
(Paper with Backtest, d'après Quantpedia), quant-trading (je-suis-tm, Apache-2.0), QuantResearch (letianzj, MIT), Qlib
(Microsoft, MIT). Chaque fonction rend des mises [jours × titres] : la ligne t n'utilise que ce qui est connu à la clôture de t.
"""
import numpy as np

from arene import methodes as m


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


def carver(C, paires=((16, 64, 3.75), (32, 128, 2.65), (64, 256, 1.87)), poids=(0.42, 0.16, 0.42), cible=0.20, agite=35, ensemble=1.05):
    """pysystemtrade, chapitre 15, sans la partie « carry » propre aux contrats à terme : écart entre deux moyennes, réglé selon
    l'agitation, à la hausse comme à la baisse."""
    d = np.diff(C, axis=0, prepend=np.full((1, C.shape[1]), np.nan))
    v = np.sqrt(np.maximum(ema(d * d, agite) - ema(d, agite) ** 2, 1e-12))
    f = sum(p * np.clip(k * (ema(C, a) - ema(C, b)) / v, -20, 20) for p, (a, b, k) in zip(poids, paires))
    w = np.clip(ensemble * f, -20, 20) / 10 * cible / (v / C * 16) / suivi(C)
    w = np.where(np.cumsum(np.isfinite(C), 0) > 256, np.nan_to_num(w), 0.0)
    return w / np.maximum(np.abs(w).sum(1, keepdims=True), 1)


def rotation(C, jours, court=30, long=90, poids=(100, 75), tous=30):
    """Lean, ETFGlobalRotation : tous les 30 jours, tout sur le meilleur fonds, ou rien s'il baisse."""
    note = (poids[0] * m._retour(C, court) + poids[1] * m._retour(C, long)) / sum(poids)
    w, actuel, dernier = np.zeros(C.shape), np.zeros(C.shape[1]), None
    for t in range(len(C)):
        if np.isfinite(note[t]).any() and (dernier is None or jours[t] - dernier > tous):
            dernier, actuel = jours[t], np.zeros(C.shape[1])
            i = int(np.nanargmax(note[t]))
            actuel[i] = note[t, i] > 0
        w[t] = actuel
    return w


def macd(C, rapide=12, lente=26, signal=9, marge=0.0025):
    """Lean, MACDTrend : achète quand le MACD passe au-dessus de son signal, vend dans le cas inverse."""
    a, b = ema(C, rapide), ema(C, lente)
    ecart = (a - b - ema(a - b, signal)) / a
    return _bascule(ecart > marge, ecart < -marge, np.cumsum(np.isfinite(C), 0) > lente + signal) / suivi(C)


def croisement(C, rapide=15, lente=30, marge=0.00015):
    """Lean, MovingAverageCross : moyenne exponentielle rapide au-dessus de la lente."""
    a, b = ema(C, rapide), ema(C, lente)
    return _bascule(a > b * (1 + marge), a < b, np.cumsum(np.isfinite(C), 0) > lente) / suivi(C)


def _extremes(note, haut, bas, signe=1):
    """Parts égales : achat des `haut` meilleures notes, pari à la baisse sur les `bas` pires."""
    w = np.zeros(note.shape)
    for t in range(len(note)):
        ok = np.flatnonzero(np.isfinite(note[t]))
        if len(ok) >= 2 * max(haut, bas, 1):
            o = ok[np.argsort(-signe * note[t, ok], kind="stable")]
            w[t, o[:haut]] = 1
            if bas:
                w[t, o[-bas:]] = -1
    return w


def ibs(H, B, C, nombre=2):
    """Lean, GlobalEquityMeanReversionIBS : achète les pays qui clôturent au plus bas de leur journée, parie contre les plus hauts."""
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.where(H > B, (C - B) / (H - B), np.nan)
    return _extremes(x, nombre, nombre, -1) / (2 * nombre)


def deux_moyennes(C, courte=100, longue=300):
    """Zipline, dual_moving_average : moyenne de 100 jours au-dessus de celle de 300."""
    a, b = m.moyenne(C, courte), m.moyenne(C, longue)
    return np.where(np.isfinite(b), a > b, 0.0) / suivi(C)


def rsi_extremes(C, n=15, nombre=3):
    """Zipline, momentum_pipeline : chaque jour, achète les 3 actions au RSI le plus haut et parie contre les 3 plus basses."""
    d = np.diff(C, axis=0, prepend=np.full((1, C.shape[1]), np.nan))
    h, b = m.moyenne(np.where(np.isfinite(d), np.maximum(d, 0), np.nan), n - 1), m.moyenne(np.where(np.isfinite(d), np.maximum(-d, 0), np.nan), n - 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return _extremes(100 - 100 / (1 + h / b), nombre, nombre) / nombre


def olmar(C, eps=1.0, n=5):
    """Zipline, OLMAR (Li, Hoi, 2012) : pousse chaque jour vers les actions tombées sous leur moyenne de 5 jours."""
    x = m.moyenne(C, n) / C
    w, b = np.zeros(C.shape), None
    for t in range(len(C)):
        ok = np.isfinite(x[t])
        if ok.sum() < 2:
            continue
        if b is None:
            b = ok / ok.sum()
            w[t] = b
            continue
        b = np.where(ok, b, 0)
        ecart = np.where(ok, x[t] - x[t, ok].mean(), 0)
        pas = max(0, (eps - b @ np.where(ok, x[t], 0)) / max(ecart @ ecart, 1e-12))
        v = np.maximum(b + pas * ecart, 0) * ok
        u = np.sort(v[ok])[::-1]
        s = np.cumsum(u)
        k = np.flatnonzero(u > (s - 1) / np.arange(1, len(u) + 1))[-1]
        b = np.where(ok, np.maximum(v - max(0, (s[k] - 1) / (k + 1)), 0), 0)
        w[t] = b
    return w


def classes(C, jours, duree=210):
    """Quantpedia, asset class trend following : à parts égales entre les fonds au-dessus de leur moyenne de 10 mois."""
    f = np.nan_to_num(m.moyenne_longue(C, jours, duree))
    return f / np.maximum(f.sum(1, keepdims=True), 1)


def balance(C, jours, regarde=62, mois=(2, 5, 8, 11)):
    """Quantpedia, paired switching : chaque trimestre, tout sur celui des deux fonds qui a le mieux fait."""
    r, quand = m._retour(C, regarde), m.fins_de_mois(jours) & np.isin(jours.astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12, mois)
    w, a = np.zeros(C.shape), np.zeros(C.shape[1])
    for t in range(len(C)):
        if quand[t] and np.isfinite(r[t]).all():
            a = np.zeros(C.shape[1])
            a[int(np.argmax(r[t]))] = 1
        w[t] = a
    return w


def semaine_options(C, jours, entree=0, sortie=4):
    """Quantpedia, option expiration week : investi du lundi au vendredi matin de la semaine du troisième vendredi du mois."""
    lundi = jours - (jours + 3) % 7
    vendredi = (lundi + 4).astype("datetime64[D]")
    rang = (vendredi - vendredi.astype("datetime64[M]")).astype(int) // 7  # 2 = troisième vendredi
    # Décision du soir pour le lendemain : on regarde le jour de bourse suivant, connu d'avance par le calendrier.
    demain, jour = np.append(rang[1:], -1), np.append((jours[1:] + 3) % 7, 9)
    dedans = (demain == 2) & (jour >= entree) & (jour < sortie)
    return np.where(np.isfinite(C), dedans[:, None], 0.0) / suivi(C)


def retour_court(C, jours, nombre=10, perdants=5, gagnants=21):
    """Quantpedia, short-term reversal : chaque semaine, achète les 10 pires de la semaine, parie contre les 10 meilleures du mois."""
    fin = np.append((jours[1:] + 3) % 7 < (jours[:-1] + 3) % 7, False)
    w = (_extremes(m._retour(C, perdants), nombre, 0, -1) - _extremes(m._retour(C, gagnants), nombre, 0)) / (2 * nombre)
    return np.nan_to_num(m._figer(np.where(np.isfinite(C), w, np.nan), fin))


def peu_agitees(C, jours, part=0.25, memoire=252):
    """Quantpedia, low volatility : chaque mois, le quart des actions les plus calmes de l'année."""
    a = m.agitation(C, memoire)
    with np.errstate(invalid="ignore"):
        f = np.stack([l <= np.nanquantile(l, part) if np.isfinite(l).any() else np.zeros(len(l), bool) for l in a]).astype(float)
    f = np.nan_to_num(m._figer(np.where(np.isfinite(a), f, np.nan), m.fins_de_mois(jours)))
    return f / np.maximum(f.sum(1, keepdims=True), 1)


def heikin_ashi(O, H, B, C, maximum=3):
    """quant-trading : bougies Heikin-Ashi, renforce jusqu'à 3 fois dans la baisse, revend tout à la reprise."""
    c = (O + H + B + C) / 4
    o = np.full_like(C, np.nan)
    for t in range(len(C)):
        o[t] = O[t] if t == 0 else np.where(np.isfinite(o[t - 1]), (o[t - 1] + c[t - 1]) / 2, O[t])
    haut, bas, corps = np.fmax(np.fmax(o, c), H), np.fmin(np.fmin(o, c), B), np.abs(o - c)
    w, n = np.zeros(C.shape), np.zeros(C.shape[1])
    for t in range(1, len(C)):
        achat = (o[t] > c[t]) & (o[t] == haut[t]) & (corps[t] > corps[t - 1]) & (o[t - 1] > c[t - 1])
        vente = (o[t] < c[t]) & (o[t] == bas[t]) & (o[t - 1] < c[t - 1])
        n = np.where(achat, np.minimum(n + 1, maximum), np.where(vente, 0, n))
        w[t] = n / maximum
    return w / suivi(C)


def sar(H, B, C, pas=0.02, sommet=0.2):
    """quant-trading : « Parabolic SAR » de Wilder, investi quand le prix est au-dessus du point d'arrêt."""
    w = np.zeros(C.shape)
    for i in range(C.shape[1]):
        d = np.flatnonzero(np.isfinite(C[:, i]))[0]
        h, b, c = H[d:, i], B[d:, i], C[d:, i]
        sens = 1 if c[1] > c[0] else -1
        s, ep, af = (h[0], h[1], pas) if sens > 0 else (b[0], b[1], pas)
        for t in range(2, len(c)):
            x = s + af * (ep - s)
            if sens < 0:
                s, neuf = max(x, h[t - 1], h[t - 2]), None
                neuf = 1 if s < h[t] else sens - 1
            else:
                s = min(x, b[t - 1], b[t - 2])
                neuf = -1 if s > b[t] else sens + 1
            avant = ep
            if abs(neuf) == 1:
                ep, reel, af = (b[t] if neuf < 0 else h[t]), avant, pas
                s = reel
            else:
                ep = min(b[t], ep) if neuf < 0 else max(h[t], ep)
                af = af if ep == avant else min(sommet, af + pas)
            sens = neuf
            w[d + t, i] = s < c[t]
    return w / suivi(C)


def tortue(H, B, C, entree=20, sortie=10, stop=2.0, n=14):
    """QuantResearch : les « tortues » de Richard Dennis. Achat au plus haut de 20 jours, renforts, sortie au plus bas de 10 jours."""
    veille = lambda x: np.concatenate([np.full((1, C.shape[1]), np.nan), x[:-1]])
    haut, bas, atr = veille(m._glissant(H, entree, np.max)), veille(m._glissant(B, sortie, np.min)), m.mouvement(H, B, C, n)
    w, u, prix = np.zeros(C.shape), np.zeros(C.shape[1]), np.full(C.shape[1], np.nan)
    for t in range(len(C)):
        connu = np.isfinite(haut[t]) & np.isfinite(atr[t])
        sort = (u > 0) & ((C[t] < bas[t]) | (C[t] < prix - stop * atr[t]))
        achat = connu & (u == 0) & (C[t] > haut[t])
        plus = connu & (u > 0) & (u < 4) & ~sort & (C[t] > prix + 0.5 * atr[t])
        prix = np.where(achat | plus, C[t], prix)
        u = np.where(sort, 0, np.where(achat, 1, u + plus))
        w[t] = np.where(connu, np.minimum(1, u * 0.01 * C[t] / atr[t]), 0)
    return w / suivi(C)


# --- Qlib : les 158 indicateurs « Alpha158 », une régression ré-apprise chaque année, puis « TopkDropout »

def _somme(x, n):
    return m.moyenne(x, n) * n


def _bloc(O, H, B, C, V, durees=(5, 10, 20, 30, 60)):
    """Les 158 indicateurs, dans l'ordre de Qlib. Prix moyen pondéré absent chez nous : remplacé par (haut + bas + clôture) / 3."""
    e, r1 = 1e-12, lambda x: np.concatenate([np.full((1, x.shape[1]), np.nan), x[:-1]])
    haut, bas, gamme = np.fmax(O, C), np.fmin(O, C), H - B + e
    X = [(C - O) / O, (H - B) / O, (C - O) / gamme, (H - haut) / O, (H - haut) / gamme, (bas - B) / O, (bas - B) / gamme, (2 * C - H - B) / O, (2 * C - H - B) / gamme,
         O / C, H / C, B / C, (H + B + C) / 3 / C]
    veille, vveille = r1(C), r1(V)
    d, dv = C - veille, V - vveille
    rend, lv, lr = C / veille, np.log(V + 1), np.log(V / np.where(vveille > 0, vveille, np.nan) + 1)
    agit = np.abs(rend - 1) * V
    F = {k: [] for k in "ROC MA STD BETA RSQR RESI MAX MIN QTLU QTLD RANK RSV IMAX IMIN IMXD CORR CORD CNTP CNTN CNTD SUMP SUMN SUMD VMA VSTD WVMA VSUMP VSUMN VSUMD".split()}

    def std(x, n):
        return np.sqrt(np.maximum(m.moyenne(x * x, n) - m.moyenne(x, n) ** 2, 0) * n / (n - 1))

    def corr(x, y, n):
        ok = np.isfinite(x) & np.isfinite(y)
        x, y = np.where(ok, x, np.nan), np.where(ok, y, np.nan)
        mx, my = m.moyenne(x, n), m.moyenne(y, n)
        cx, cy = m.moyenne(x * x, n) - mx * mx, m.moyenne(y * y, n) - my * my
        return np.where((cx > 1e-14) & (cy > 1e-14), (m.moyenne(x * y, n) - mx * my) / np.sqrt(np.maximum(cx * cy, 1e-30)), np.nan)
    T = len(C)
    rang = np.arange(T, dtype=float)[:, None] * np.ones((1, C.shape[1]))
    for n in durees:
        ref = np.concatenate([np.full((min(n, T), C.shape[1]), np.nan), C[:-n]]) if T > n else np.full_like(C, np.nan)
        mc, s = m.moyenne(C, n), std(C, n)
        # Pente, qualité et reste d'une droite ajustée sur n jours
        tx = m.moyenne(np.where(np.isfinite(C), rang, np.nan) * C, n) - (rang - (n - 1) / 2) * mc
        pente = tx / ((n * n - 1) / 12)
        varc = np.maximum(m.moyenne(C * C, n) - mc * mc, 1e-14)
        F["ROC"].append(ref / C); F["MA"].append(mc / C); F["STD"].append(s / C); F["BETA"].append(pente / C)
        F["RSQR"].append(np.clip(tx * tx / ((n * n - 1) / 12) / varc, 0, 1)); F["RESI"].append((C - mc - pente * (n - 1) / 2) / C)
        fc = np.lib.stride_tricks.sliding_window_view(C, n, axis=0) if T >= n else None
        fh, fb = (np.lib.stride_tricks.sliding_window_view(x, n, axis=0) for x in (H, B))
        g = lambda v: np.concatenate([np.full((n - 1, C.shape[1]), np.nan), v])
        mh, mb = g(fh.max(-1)), g(fb.min(-1))
        tri = np.sort(fc, -1)
        q = lambda p: tri[..., int(np.floor(p * (n - 1)))] * (1 - (p * (n - 1)) % 1) + tri[..., min(n - 1, int(np.floor(p * (n - 1))) + 1)] * ((p * (n - 1)) % 1)
        ih, ib = g(fh.argmax(-1) + 1.0), g(fb.argmin(-1) + 1.0)
        F["MAX"].append(mh / C); F["MIN"].append(mb / C); F["QTLU"].append(g(q(0.8)) / C); F["QTLD"].append(g(q(0.2)) / C)
        F["RANK"].append(g((fc <= fc[..., -1:]).mean(-1))); F["RSV"].append((C - mb) / (mh - mb + e))
        F["IMAX"].append(ih / n); F["IMIN"].append(ib / n); F["IMXD"].append((ih - ib) / n)
        F["CORR"].append(corr(C, lv, n)); F["CORD"].append(corr(rend, lr, n))
        nan = np.where(np.isfinite(d), 1.0, np.nan)
        plus, moins = m.moyenne((d > 0) * nan, n), m.moyenne((d < 0) * nan, n)
        F["CNTP"].append(plus); F["CNTN"].append(moins); F["CNTD"].append(plus - moins)
        a, p, b = _somme(np.abs(d), n) + e, _somme(np.maximum(d, 0), n), _somme(np.maximum(-d, 0), n)
        F["SUMP"].append(p / a); F["SUMN"].append(b / a); F["SUMD"].append((p - b) / a)
        F["VMA"].append(m.moyenne(V, n) / (V + 1)); F["VSTD"].append(std(V, n) / (V + 1)); F["WVMA"].append(std(agit, n) / (m.moyenne(agit, n) + e))
        a, p, b = _somme(np.abs(dv), n) + e, _somme(np.maximum(dv, 0), n), _somme(np.maximum(-dv, 0), n)
        F["VSUMP"].append(p / a); F["VSUMN"].append(b / a); F["VSUMD"].append((p - b) / a)
    return np.stack(X + [x for k in F for x in F[k]], -1).astype(np.float32)


def predire(O, H, B, C, V, jours, premiere=2001, apprentissage=1995):
    """Note de chaque action chaque jour. La régression de l'année A n'apprend que sur ce qui était connu fin A - 1."""
    an = jours.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    N, notes = C.shape[1], np.full(C.shape, np.nan)
    cible = np.full_like(C, np.nan)
    cible[:-2] = C[2:] / C[1:-1] - 1
    ordre = np.argsort(np.argsort(np.where(np.isfinite(cible), cible, np.inf), 1), 1)
    y = np.where(np.isfinite(cible), (ordre + 1) / np.maximum(np.isfinite(cible).sum(1, keepdims=True), 1) - 0.5, np.nan) * 3.46
    XX, Xy, centre, echelle, attente = np.zeros((159, 159)), np.zeros(159), None, None, None
    for a in range(apprentissage, an[-1] + 1):
        i, f = np.searchsorted(an, a), np.searchsorted(an, a, "right")
        if f <= i:
            continue
        d = max(0, i - 65)
        X = _bloc(O[d:f], H[d:f], B[d:f], C[d:f], V[d:f])[i - d:]
        if centre is None:  # échelles fixées une fois pour toutes sur la première année d'apprentissage
            plat = X.reshape(-1, X.shape[-1])
            centre = np.nanmedian(plat, 0)
            echelle = 1.4826 * np.nanmedian(np.abs(plat - centre), 0) + 1e-9
        X = np.nan_to_num(np.clip((X - centre) / echelle, -3, 3), nan=0.0)
        X = np.concatenate([X, np.ones(X.shape[:2] + (1,), np.float32)], -1).astype(np.float64)
        cote = np.isfinite(C[i:f])
        if attente is not None:  # les deux derniers jours de l'année passée ont maintenant leur réponse, mais on les ignore
            XX, Xy = XX + attente[0], Xy + attente[1]
        if a >= premiere:
            coef = np.linalg.solve(XX + 1e-6 * np.trace(XX) / 159 * np.eye(159), Xy)
            notes[i:f] = np.where(cote, X @ coef, np.nan)
        ok = np.isfinite(y[i:f]) & cote
        ok[-2:] = False  # leur résultat n'est connu que l'année suivante
        A, b = X[ok], y[i:f][ok]
        attente = (A.T @ A, A.T @ b)
    return notes


def topk(notes, garde=20, change=2, investi=0.95):
    """TopkDropout : garde les 20 mieux notées, n'en change que 2 par jour."""
    w, tenus = np.zeros(notes.shape), []
    for t in range(len(notes)):
        s = notes[t]
        tenus = [i for i in tenus if np.isfinite(s[i])]
        ok = np.flatnonzero(np.isfinite(s))
        if len(ok) >= garde:
            classe = ok[np.argsort(-s[ok], kind="stable")]
            neufs = [i for i in classe if i not in set(tenus)][: change + garde - len(tenus)]
            tous = sorted(tenus + neufs, key=lambda i: -s[i])
            dehors = set(tous[-change:]) & set(tenus)
            tenus = [i for i in tenus if i not in dehors] + neufs[: len(dehors) + garde - len(tenus)]
        w[t, tenus] = investi / garde
    return w
