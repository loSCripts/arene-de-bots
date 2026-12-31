"""Témoins : un gain ne veut rien dire tant qu'on ne l'a pas comparé à « ne rien faire » et au hasard."""
import numpy as np


def jumeaux(variations, frais, nombre=2000, graine=7):
    """Gains de bots jumeaux : mêmes mises, mêmes moments, mêmes frais, seule la direction est tirée au sort.

    variations : gain avant frais du vrai bot sur chaque créneau de décision. Le tirage inverse ou non tout le
    portefeuille du créneau d'un coup, pour garder le fait que les actifs bougent ensemble.
    """
    v = np.asarray(variations, float)
    signes = np.random.default_rng(graine).choice([-1.0, 1.0], size=(nombre, len(v)))
    return signes @ v - frais


def part_battue(gain, variations, frais, nombre=2000):
    """Part des jumeaux que le bot bat (0 à 1). Un bot qui n'a rien fait ne bat personne."""
    if not len(variations) or not np.any(variations):
        return 0.0
    return float(np.mean(jumeaux(variations, frais, nombre) < gain - 1e-9))


def zone(series, nombre=600):
    """Zone où finissent 9 bots au hasard sur 10, créneau par créneau.

    series : [(variations, frais cumulés, capital)] des bots d'un même profil. Renvoie [(bas %, haut %)].
    """
    tirages = []
    for i, (variations, frais, capital) in enumerate(series):
        v = np.asarray(variations, float)
        signes = np.random.default_rng(11 + i).choice([-1.0, 1.0], size=(nombre, len(v)))
        tirages.append(100 * (np.cumsum(signes * v, axis=1) - np.asarray(frais, float)) / capital)
    if not tirages or not tirages[0].shape[1]:
        return []
    bas, haut = np.percentile(np.concatenate(tirages), [5, 95], axis=0)
    return [(round(float(b), 3), round(float(h), 3)) for b, h in zip(bas, haut)]
