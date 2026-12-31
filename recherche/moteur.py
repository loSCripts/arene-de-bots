"""Rejoue une méthode jour après jour sur les vrais prix, avec des coûts sévères, puis mesure ce qu'elle vaut."""
import numpy as np

AN = 252  # jours de bourse par an


def simuler(poids, ouverture, cloture, frais, bande=0.2, interet=0.11, disparition=0.10, repos=0.0):
    """Résultat net de chaque jour.

    poids[t] : part du capital voulue pour chaque actif, décidée avec la clôture du jour t et exécutée à l'ouverture de t+1.
    bande : on ne touche pas à une mise qui s'écarte de moins de 20 % de sa cible (évite des frais inutiles).
    interet : coût annuel de l'argent emprunté, quand les mises dépassent 100 % du capital (un nombre, ou un taux par jour coté).
    repos : ce que rapporte par an l'argent qui attend (même forme).
    disparition : perte supplémentaire si un actif cesse d'être coté alors qu'on le possède.
    """
    T, N = cloture.shape
    frais = np.broadcast_to(np.asarray(frais, float), N)
    avant = np.concatenate([np.full((1, N), np.nan), cloture[:-1]])
    existe = np.isfinite(cloture) & np.isfinite(avant) & np.isfinite(ouverture)
    with np.errstate(invalid="ignore", divide="ignore"):
        nuit, jour = np.where(existe, ouverture / avant - 1, 0.0), np.where(existe, cloture / ouverture - 1, 0.0)
    cibles = np.where(existe[1:], np.nan_to_num(poids[:-1]), 0.0)
    trous = ~existe.all(1)
    emprunt, repos = np.broadcast_to(np.asarray(interet, float) / AN, T), np.broadcast_to(np.asarray(repos, float) / AN, T)
    w, net, tourne, brut = np.zeros(N), np.zeros(T), np.zeros(T), np.zeros(T)
    for t in range(1, T):
        gain = 1.0
        if trous[t]:
            perdu = (w != 0) & ~existe[t]
            if perdu.any():  # l'actif n'est plus coté : on sort au dernier prix, avec une pénalité
                gain -= np.abs(w[perdu]).sum() * disparition
                w = np.where(perdu, 0.0, w)
        g = 1 + w @ nuit[t]
        w, gain, cible = w * (1 + nuit[t]) / g, gain * g, cibles[t - 1]
        delta = cible - w
        delta[np.abs(delta) <= bande * np.maximum(np.abs(cible), np.abs(w))] = 0.0
        tourne[t] = np.abs(delta).sum()
        w, gain = w + delta, gain * (1 - np.abs(delta) @ frais)
        total = np.abs(w).sum()
        g = 1 + w @ jour[t] - max(0.0, total - 1) * emprunt[t] + max(0.0, 1 - total) * repos[t]
        w, gain, brut[t] = w * (1 + jour[t]) / g, gain * g, np.abs(w).sum()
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


def jumeaux(poids, cloture, nombre=1000, graine=1):
    """Compare la méthode à ses jumeaux : mêmes mises, mêmes durées, mêmes frais, mais posées à d'autres dates.

    Décaler les dates garde tout (combien, combien de temps, combien d'ordres) et casse le seul lien qui nous intéresse :
    avoir été investi au bon moment. Rend la part des jumeaux battus, à risque égal et en gain moyen.
    """
    r = np.concatenate([np.zeros((1, cloture.shape[1])), cloture[1:] / cloture[:-1] - 1])
    w = np.concatenate([np.zeros((1, cloture.shape[1])), np.nan_to_num(poids[:-1])])
    debut = int(np.argmax(np.abs(w).sum(1) > 0))
    w, r, C = w[debut:], np.nan_to_num(r[debut:]), cloture[debut:]
    T, N = w.shape
    naissance, vie = np.argmax(np.isfinite(C), 0), np.isfinite(C).sum(0)
    plein = vie == T
    wp, rp, autres = w[:, plein], r[:, plein], np.flatnonzero(~plein & (vie > 0) & (np.abs(w).sum(0) > 0))

    def decale(e):
        """Résultat quotidien des mêmes mises, face aux rendements de e jours plus tard (en boucle sur la vie de chaque titre)."""
        x = np.concatenate([np.einsum("ij,ij->i", wp[: T - e], rp[e:]), np.einsum("ij,ij->i", wp[T - e :], rp[:e])])
        for c in autres:
            d, v = naissance[c], vie[c]
            x[d : d + v] += w[d : d + v, c] * np.roll(r[d : d + v, c], -(e % v))
        return x
    note = lambda x: (x.mean() / x.std() if x.std() > 0 else 0.0, x.mean())
    vrai = note(np.einsum("ij,ij->i", w, r))
    faux = np.array([note(decale(int(e))) for e in np.random.default_rng(graine).integers(60, T - 60, nombre)])
    return {"battus": float((faux[:, 0] < vrai[0]).mean()), "battus_gain": float((faux[:, 1] < vrai[1]).mean())}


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
