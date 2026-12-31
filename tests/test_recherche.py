"""Le simulateur ne doit pas pouvoir tricher : calcul à la main, aucun regard vers le futur, hasard neutre."""
import numpy as np

from etrave import equipe
from etrave import methodes as m
from recherche import libres as l
from recherche import moteur


def marche(T=900, N=4, graine=0, derive=0.0003):
    h = np.random.default_rng(graine)
    C = 100 * np.exp(np.cumsum(h.normal(derive, 0.012, (T, N)), 0))
    O = C * np.exp(h.normal(0, 0.003, (T, N)))
    H, B = np.maximum(O, C) * 1.004, np.minimum(O, C) * 0.996
    C[:150, 3] = O[:150, 3] = H[:150, 3] = B[:150, 3] = np.nan  # un titre coté plus tard
    return O, H, B, C


JOURS = np.arange(np.datetime64("2015-01-01"), np.datetime64("2022-01-01")).astype(int)
JOURS = JOURS[(JOURS + 3) % 7 < 5][:900]  # jours de semaine


def test_calcul_a_la_main():
    # 1 titre. Signal au soir du jour 0, achat à l'ouverture du jour 1, vente à l'ouverture du jour 3.
    C, O = np.array([[100.0], [110.0], [121.0], [120.0]]), np.array([[100.0], [105.0], [111.0], [118.0]])
    w = np.array([[1.0], [1.0], [0.0], [0.0]])
    r = moteur.simuler(w, O, C, 0.01)["net"]
    assert np.allclose(r[0], 0)
    assert np.allclose(r[1], (1 - 0.01) * (110 / 105) - 1)       # frais, puis hausse de l'ouverture à la clôture
    assert np.allclose(r[2], 121 / 110 - 1)
    part = 1.0
    assert np.allclose(r[3], (118 / 121) * (1 - 0.01 * part) - 1)  # baisse de la nuit, puis frais de vente


def test_levier_et_disparition():
    C = O = np.array([[100.0], [100.0], [100.0]])
    r = moteur.simuler(np.full((3, 1), 1.5), O, C, 0.0, interet=0.252)["net"]
    assert np.allclose(r[1], -0.5 * 0.252 / 252)                 # intérêts seulement sur la moitié empruntée
    C = O = np.array([[100.0], [100.0], [np.nan]])
    r = moteur.simuler(np.full((3, 1), 1.0), O, C, 0.0)["net"]
    assert np.allclose(r[2], -0.10)                              # titre disparu : sortie avec pénalité


def test_aucun_regard_vers_le_futur():
    """Couper l'histoire au jour t ne doit rien changer à ce qui a été décidé au jour t."""
    O, H, B, C = marche()
    mois = m.fins_de_mois(JOURS)
    essais = {
        "moyenne": lambda n: m.moyenne_longue(C[:n], JOURS[:n], 100), "tendance": lambda n: m.tendance(C[:n], (10, 40, 120)),
        "couloirs": lambda n: m.couloirs(C[:n]), "records": lambda n: m.records(H[:n], B[:n], C[:n]), "elan": lambda n: m.elan(C[:n], mois[:n], 120, 5, 2),
        "prudente": lambda n: m.formule_prudente(C[:n], mois[:n], 1, 0.5, 120, 10, 200), "rebond": lambda n: m.rebond(C[:n], 20, 60),
        "calme": lambda n: m.calme(C[:n], mois[:n]), "tailles": lambda n: m.tailles(m.couloirs(C[:n]), m.agitation(C[:n], 21) * 16, 0.2),
    }
    for nom, f in essais.items():
        entier = f(len(C))
        assert np.nansum(np.abs(entier)) > 0, nom
        for n in (300, 451, 612, 777, 899):
            coupe = f(n)
            # le dernier jour d'une histoire coupée peut être une fin de mois encore inconnue : on compare la veille
            assert np.allclose(coupe[n - 2], entier[n - 2], equal_nan=True), (nom, n)


def test_les_bots_open_source_non_plus():
    O, H, B, C = marche()
    V = np.random.default_rng(1).uniform(1e6, 5e6, C.shape)
    essais = {
        "carver": lambda n: l.carver(C[:n]), "rotation": lambda n: l.rotation(C[:n], JOURS[:n]), "macd": lambda n: l.macd(C[:n]), "croisement": lambda n: l.croisement(C[:n]),
        "ibs": lambda n: l.ibs(H[:n], B[:n], C[:n], 1), "moyennes": lambda n: l.deux_moyennes(C[:n], 50, 150), "rsi": lambda n: l.rsi_extremes(C[:n], 15, 1), "olmar": lambda n: l.olmar(C[:n]),
        "classes": lambda n: l.classes(C[:n], JOURS[:n], 100), "balance": lambda n: l.balance(C[:n], JOURS[:n]), "options": lambda n: l.semaine_options(C[:n], JOURS[:n]),
        "retournement": lambda n: l.retour_court(C[:n], JOURS[:n], 1), "calmes": lambda n: l.peu_agitees(C[:n], JOURS[:n], 0.5, 126), "heikin": lambda n: l.heikin_ashi(O[:n], H[:n], B[:n], C[:n]),
        "sar": lambda n: l.sar(H[:n], B[:n], C[:n]), "tortue": lambda n: l.tortue(H[:n], B[:n], C[:n]),
        "qlib": lambda n: l.topk(l.predire(O[:n], H[:n], B[:n], C[:n], V[:n], JOURS[:n], 2017, 2015), 2, 1),
    }
    for nom, f in essais.items():
        entier = f(len(C))
        assert np.nansum(np.abs(entier)) > 0, nom
        for n in (612, 777, 899):
            assert np.allclose(f(n)[n - 2], entier[n - 2], equal_nan=True), (nom, n)


def test_indicateurs_de_qlib():
    """Quelques-uns des 158 indicateurs, recalculés à la main sur un jour."""
    O, H, B, C = marche(200)
    V = np.random.default_rng(1).uniform(1e6, 5e6, C.shape)
    X = l._bloc(O, H, B, C, V)
    assert X.shape[-1] == 158
    t, i, x = 150, 0, C[131:151, 0]  # 20 derniers jours
    rang = lambda nom, d: 13 + 5 * "ROC MA STD BETA RSQR RESI MAX MIN QTLU QTLD RANK RSV IMAX IMIN IMXD CORR CORD CNTP CNTN CNTD SUMP SUMN SUMD VMA VSTD WVMA VSUMP VSUMN VSUMD".split().index(nom) + (5, 10, 20, 30, 60).index(d)
    pente, base = np.polyfit(np.arange(20), x, 1)
    attendu = {"ROC": C[130, 0] / x[-1], "MA": x.mean() / x[-1], "STD": x.std(ddof=1) / x[-1], "BETA": pente / x[-1], "RESI": (x[-1] - base - 19 * pente) / x[-1], "RSQR": np.corrcoef(np.arange(20), x)[0, 1] ** 2,
               "QTLU": np.quantile(x, 0.8) / x[-1], "QTLD": np.quantile(x, 0.2) / x[-1], "RANK": (x <= x[-1]).mean(), "IMAX": (H[131:151, 0].argmax() + 1) / 20, "CORR": np.corrcoef(x, np.log(V[131:151, 0] + 1))[0, 1],
               "CNTP": (np.diff(C[130:151, 0]) > 0).mean(), "VSTD": V[131:151, 0].std(ddof=1) / V[150, 0]}
    for nom, v in attendu.items():
        assert np.isclose(X[t, i, rang(nom, 20)], v, rtol=2e-4, atol=2e-5), (nom, X[t, i, rang(nom, 20)], v)


def test_argent_qui_attend_et_emprunt():
    """Rien ne bouge : seuls comptent le taux de l'argent qui attend et celui de l'emprunt."""
    C = np.full((253, 1), 100.0)
    x = moteur.simuler(np.full((253, 1), 0.5), C, C, 0.0, interet=0.05, repos=0.04)["net"]
    assert np.isclose(np.prod(1 + x), (1 + 0.5 * 0.04 / 252) ** 252, atol=2e-4), np.prod(1 + x)
    x = moteur.simuler(np.full((253, 1), 1.5), C, C, 0.0, interet=np.full(253, 0.05), repos=0.04)["net"]
    assert np.isclose(np.prod(1 + x), (1 - 0.5 * 0.05 / 252) ** 252, atol=3e-3), np.prod(1 + x)


def test_equipe_et_chef():
    """Deux membres : parts égales vérifiées à la main, et le chef ne regarde jamais la suite."""
    from recherche import confirmation as c
    h = np.random.default_rng(5)
    net, taux = h.normal([0.0006, 0.0002], [0.01, 0.004], (900, 2)), np.full(900, 0.02)
    net[0] = 0
    fin = np.flatnonzero(m.fins_de_mois(JOURS[:900]))[0]
    x = equipe.equipe(net, taux, JOURS[:900])
    attendu = 0.5 * np.prod(1 + net[: fin + 1], 0).sum()
    ecart = np.abs(0.5 - 0.5 * np.prod(1 + net[: fin + 1], 0) / attendu).sum() * c.FRAIS
    assert np.isclose(np.prod(1 + x[: fin + 1]), attendu * (1 - ecart)), "parts égales"
    for maniere in ("risque", "élan"):
        entier = equipe.partage(net, taux, JOURS[:900], maniere)
        for n in (400, 650, 800):
            assert np.allclose(equipe.partage(net[:n], taux[:n], JOURS[:n], maniere)[: n - 1], entier[: n - 1]), (maniere, n)
        assert np.all(entier.sum(1) <= 1 + 1e-9)


def test_fin_de_mois_suit_le_calendrier():
    _, _, _, C = marche()
    f = m.fin_de_mois(C, JOURS, 1, 3)[:, 0]
    investi = np.flatnonzero(f[:-1] == 1) + 1  # décidé la veille
    d = JOURS.astype("datetime64[D]")
    mois = d.astype("datetime64[M]")
    for t in investi[3:-3]:
        rang = (mois[:t + 1] == mois[t]).sum()
        dernier = mois[t + 1] != mois[t]
        assert rang <= 3 or dernier


def test_le_hasard_est_neutre():
    """Des mises tirées au sort ne battent pas leurs jumeaux ; un devin les bat tous."""
    O, H, B, C = marche(graine=3)
    C[:150, 3] = 100.0
    h = np.random.default_rng(5)
    parts = [moteur.jumeaux(np.repeat(h.integers(0, 2, (90, 4)), 10, 0) / 4.0, C, 200, g)["battus"] for g in range(12)]
    assert 0.2 < np.mean(parts) < 0.8, parts
    demain = np.append(C[1:] > C[:-1], np.zeros((1, 4), bool), 0) / 4.0
    assert moteur.jumeaux(demain, C, 200)["battus"] == 1.0


def test_mesures():
    net = np.full(504, 0.001)
    x = moteur.mesures(net, 252)
    assert np.allclose(x["gain_an"], 1.001**252 - 1) and x["pire_baisse"] < 1e-12 and x["douze_mois_gagnants"] == 1.0
    net[100] = -0.5
    assert np.allclose(moteur.mesures(net, 252)["pire_baisse"], 0.5)


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f(); print("ok", nom)
