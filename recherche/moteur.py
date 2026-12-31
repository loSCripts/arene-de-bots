"""Rejoue une méthode jour après jour sur les vrais prix, avec des coûts sévères, puis mesure ce qu'elle vaut."""
import numpy as np

AN = {"crypto": 365, "actions": 252}


def simuler(poids, ouverture, cloture, frais, bande=0.2, portage=None, disparition=0.10):
    """Résultat net de chaque jour.

    poids[t] : part du capital voulue pour chaque actif, décidée avec la clôture du jour t et exécutée à l'ouverture de t+1.
    bande : on ne touche pas à une mise qui s'écarte de moins de 20 % de sa cible (évite des frais inutiles).
    portage[t] : coût journalier (positif = payé par ceux qui parient à la hausse) par unité de mise.
    disparition : perte supplémentaire si un actif cesse d'être coté alors qu'on le possède.
    """
    T, N = cloture.shape
    frais = np.broadcast_to(np.asarray(frais, float), N)
    w, net, tourne, brut = np.zeros(N), np.zeros(T), np.zeros(T), np.zeros(T)
    for t in range(1, T):
        avant = cloture[t - 1]
        existe = np.isfinite(cloture[t]) & np.isfinite(avant) & np.isfinite(ouverture[t])
        perdu = (w != 0) & ~existe
        gain = 1.0
        if perdu.any():  # l'actif n'est plus coté : on sort au dernier prix, avec une pénalité
            gain -= np.abs(w[perdu]).sum() * disparition
            w = np.where(perdu, 0.0, w)
        nuit = np.where(existe, ouverture[t] / np.where(existe, avant, 1) - 1, 0.0)
        g = 1 + w @ nuit
        w, gain = w * (1 + nuit) / g, gain * g
        cible = np.where(existe & np.isfinite(poids[t - 1]), poids[t - 1], 0.0)
        bouge = (np.abs(cible - w) > bande * np.maximum(np.abs(cible), np.abs(w))) | ((cible == 0) & (w != 0))
        delta = np.where(bouge, cible - w, 0.0)
        cout = np.abs(delta) @ frais
        w, gain, tourne[t] = w + delta, gain * (1 - cout), np.abs(delta).sum()
        jour = np.where(existe, cloture[t] / np.where(existe, ouverture[t], 1) - 1, 0.0)
        porte = 0.0 if portage is None else np.nansum(w * portage[t])
        g = 1 + w @ jour - porte
        w, gain, brut[t] = w * (1 + jour) / g, gain * g, np.abs(w).sum()
        net[t] = gain - 1
        if gain <= 0:
            net[t:] = 0
            net[t] = -1
            break
    return {"net": net, "tourne": tourne, "engage": brut}


def mesures(net, an):
    """Les chiffres qui comptent, à partir des résultats journaliers."""
    n = len(net)
    if n < 20:
        return None
    courbe = np.cumprod(1 + net)
    baisse = 1 - courbe / np.maximum.accumulate(np.concatenate([[1.0], courbe]))[1:]
    vol = net.std() * np.sqrt(an)
    fen = courbe[an:] / np.concatenate([[1.0], courbe])[:-an - 1][: n - an] - 1 if n > an else np.array([])
    return {
        "annees": n / an, "gain_an": courbe[-1] ** (an / n) - 1 if courbe[-1] > 0 else -1.0, "total": courbe[-1] - 1, "vol": vol,
        "sharpe": net.mean() * an / vol if vol > 0 else 0.0, "pire_baisse": baisse.max(), "douze_mois_gagnants": float((fen > 0).mean()) if len(fen) else np.nan,
        "pire_12_mois": float(fen.min()) if len(fen) else np.nan,
    }


def par_annee(net, jours):
    """Gain de chaque année civile."""
    annees = (np.asarray(jours) * 86400).astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    return {int(a): float(np.prod(1 + net[annees == a]) - 1) for a in np.unique(annees)}


def jumeaux(poids, ouverture, cloture, tourne, frais, nombre=1000, graine=1, portage=None):
    """Gain moyen de la méthode et de ses jumeaux : mêmes mises, mêmes durées, mais décalées à d'autres dates.

    Décaler toute la grille des mises garde leur forme (combien, combien de temps, combien d'ordres) et casse le seul lien
    qui nous intéresse : avoir été investi au bon moment, sur le bon actif.
    """
    r = np.nan_to_num(cloture[1:] / cloture[:-1] - 1)
    if portage is not None:
        r = r - np.nan_to_num(portage[1:])
    w = np.nan_to_num(poids[:-1])
    actif = np.flatnonzero(np.abs(w).sum(1) > 0)
    if len(actif) < 100:
        return 0.0, np.zeros(nombre)
    w, r = w[actif[0]:], r[actif[0]:]
    vrai, hasard, T = (w * r).sum() / len(w), np.random.default_rng(graine), len(w)
    ecarts = hasard.integers(30, T - 30, nombre)
    faux = np.array([np.einsum("ij,ij->", w, np.roll(r, -int(e), axis=0)) / T for e in ecarts])
    return vrai, faux


def volatilite(cloture, duree=90, an=365):
    """Agitation annuelle de chaque actif, calculée seulement avec le passé."""
    r = np.full_like(cloture, np.nan)
    r[1:] = np.log(cloture[1:] / cloture[:-1])
    return ecart_type(r, duree) * np.sqrt(an)


def ecart_type(x, duree, minimum=None):
    minimum = minimum or max(20, duree // 2)
    bon = np.isfinite(x)
    z = np.where(bon, x, 0.0)
    cumul = lambda a: np.concatenate([np.zeros((1,) + a.shape[1:]), np.cumsum(a, 0)])
    s, s2, n = cumul(z), cumul(z * z), cumul(bon.astype(float))
    i = np.arange(1, len(x) + 1)
    j = np.maximum(i - duree, 0)
    k = n[i] - n[j]
    with np.errstate(invalid="ignore", divide="ignore"):
        m = (s[i] - s[j]) / k
        v = np.maximum((s2[i] - s2[j]) / k - m * m, 0)
    return np.where(k >= minimum, np.sqrt(v), np.nan)


def viser(poids, cloture, cible, plafond, an, duree=90, chacun=None):
    """Règle la taille totale pour que l'agitation prévue du portefeuille atteigne `cible`, sans dépasser `plafond`.

    Tient compte du fait que les actifs bougent ensemble. N'utilise que le passé.
    """
    w = np.nan_to_num(poids)
    r = np.nan_to_num(np.concatenate([np.zeros((1, cloture.shape[1])), cloture[1:] / cloture[:-1] - 1]))
    r = np.clip(r, -0.5, 0.5)
    sortie = np.zeros_like(w)
    for t in np.flatnonzero(np.abs(w).sum(1) > 0):
        ici = np.flatnonzero(w[t])
        passe = r[max(0, t - duree + 1) : t + 1][:, ici]
        sigma = (passe @ w[t, ici]).std() * np.sqrt(an)
        k = cible / sigma if sigma > 1e-6 else 0.0
        x = w[t, ici] * k
        if chacun:
            x = np.clip(x, -chacun, chacun)
        total = np.abs(x).sum()
        sortie[t, ici] = x * min(1.0, plafond / total) if total else 0.0
    return sortie
