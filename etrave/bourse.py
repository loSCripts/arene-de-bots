"""Les jours et les horaires de la bourse de New York. Calculés, sans rien télécharger : l'application en a besoin des semaines à l'avance."""
from datetime import date, datetime, timedelta, timezone

UN = timedelta(1)


def _paques(a):
    b, c = divmod(a, 100)
    h = (19 * (a % 19) + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    l = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m, j = divmod(h + l - 7 * ((a % 19 + 11 * h + 22 * l) // 451) + 114, 31)
    return date(a, m, j + 1)


def _nieme(a, mois, jour, n):
    """Le n-ième lundi (0), jeudi (3)... du mois ; n = -1 : le dernier."""
    if n < 0:
        d = date(a, mois + 1, 1) - UN
        return d - UN * ((d.weekday() - jour) % 7)
    d = date(a, mois, 1)
    return d + UN * ((jour - d.weekday()) % 7 + 7 * (n - 1))


def _decale(d):
    """Une fête qui tombe un samedi est avancée au vendredi, un dimanche repoussée au lundi."""
    return d - UN if d.weekday() == 5 else d + UN if d.weekday() == 6 else d


def fetes(a):
    an = date(a, 1, 1)
    return {_decale(an) if an.weekday() != 5 else None, _nieme(a, 1, 0, 3), _nieme(a, 2, 0, 3), _paques(a) - 2 * UN, _nieme(a, 5, 0, -1), _decale(date(a, 6, 19)) if a >= 2022 else None,
            _decale(date(a, 7, 4)), _nieme(a, 9, 0, 1), _nieme(a, 11, 3, 4), _decale(date(a, 12, 25))}


def ouvre(d):
    return d.weekday() < 5 and d not in fetes(d.year)


def suivante(d):
    """La première séance après ce jour."""
    d += UN
    while not ouvre(d):
        d += UN
    return d


def horaires(d):
    """Ouverture et fermeture de la séance, en millisecondes : 9 h 30 et 16 h à New York, ou 13 h la veille de certaines fêtes."""
    ete = _nieme(d.year, 3, 6, 2) <= d < _nieme(d.year, 11, 6, 1)
    courte = d == _nieme(d.year, 11, 3, 4) + UN or (d.month, d.day) in ((7, 3), (12, 24))
    ici = datetime(d.year, d.month, d.day, tzinfo=timezone(timedelta(hours=-4 if ete else -5)))
    return tuple(int(1000 * (ici + timedelta(hours=h)).timestamp()) for h in (9.5, 13 if courte else 16))
