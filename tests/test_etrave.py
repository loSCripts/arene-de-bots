"""Le moteur en direct doit donner exactement le résultat de celui de l'examen.   python -m tests.test_etrave"""
import copy
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

import numpy as np

from etrave import appli, bots, bourse, equipe, moteur, prix
from recherche import examen
from recherche import moteur as examinateur


def marche(n=1100, graine=1, debut=date(2022, 6, 1), dividendes=None, muets=(), jusque=None, fini=None):
    """Une bourse inventée : 134 titres qui bougent au hasard, avec des entreprises plus calmes que d'autres."""
    d, jours = debut, []
    while len(jours) < n:
        if bourse.ouvre(d):
            jours.append(prix.jour(d))
        d += bourse.UN
    h, N = np.random.default_rng(graine), len(bots.TITRES)
    force = h.uniform(0.004, 0.025, N)
    C = 100 * np.exp(np.cumsum(h.normal(0.0004, 1, (n, N)) * force, 0))
    O = np.vstack([C[:1], C[:-1]]) * np.exp(h.normal(0, 0.4, (n, N)) * force)
    C[: n // 2, bots.TITRES.index("GEV")] = np.nan  # entreprise cotée depuis peu
    O[: n // 2, bots.TITRES.index("GEV")] = np.nan
    cote = np.isfinite(C)
    for t, i in muets:
        cote[i, bots.TITRES.index(t)] = False
    k = jusque or n
    return prix.Marche(jours[:k], bots.TITRES, O[:k], C[:k], C[:k], 0.03 + 0.01 * np.sin(np.arange(k) / 50), dividendes, cote[:k], fini)


def partie_de(m, i):
    return moteur.nouvelle(prix.Marche(m.jours[: i + 1], m.titres, m.ouverture[: i + 1], m.cloture[: i + 1], m.ajuste[: i + 1], m.taux[: i + 1], m.dividendes, m.cote[: i + 1]))


def test_calendrier():
    """Les dates publiées par la bourse de New York pour 2026 et 2027."""
    assert {str(x) for x in bourse.fetes(2027) if x} == {"2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"}
    assert {str(x) for x in bourse.fetes(2026) if x} == {"2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"}
    assert bourse.suivante(date(2026, 12, 31)) == date(2027, 1, 4) and bourse.ouvre(date(2021, 12, 31))
    utc = lambda d: [str(np.datetime64(x, "ms"))[11:16] for x in bourse.horaires(d)]
    assert utc(date(2027, 1, 4)) == ["14:30", "21:00"] and utc(date(2027, 3, 12)) == ["14:30", "21:00"] and utc(date(2027, 3, 15)) == ["13:30", "20:00"]
    assert utc(date(2027, 11, 5)) == ["13:30", "20:00"] and utc(date(2027, 11, 8)) == ["14:30", "21:00"] and utc(date(2027, 11, 26)) == ["14:30", "18:00"]


def test_meme_resultat_que_l_examen():
    """21 bots, 130 séances, jour après jour : au milliardième près, le moteur de l'examen trouve la même chose."""
    m, i = marche(), 960
    partie = partie_de(m, i)
    ordres, courbes = moteur.rattraper(partie, m)
    colonnes = lambda t: [m.ou[x] for x in t]
    j, methode = m.jours, {"boussole": "Moyenne longue", "voile": "Volatilité maîtrisée", "sillage": "Deux moyennes (Zipline)", "radar": "Croisement de moyennes (Lean)", "courant": "Élan", "equipage": "Formule prudente"}
    for b, (titres, *_) in bots.BOTS.items():
        k = colonnes(titres)
        C, O = m.cloture[:, k], m.ouverture[:, k]
        w = np.ones_like(C) if b == "ancre" else np.nan_to_num(examen.TOUTES[methode[b]][1](j, {"cloture": C}, **examen.TOUTES[methode[b]][2]))
        for n, x in bots.NIVEAUX.items():
            r = examinateur.simuler(w[i:] * x, O[i:], C[i:], moteur.FRAIS, interet=m.taux[i:] + moteur.EMPRUNT, repos=m.taux[i:] + moteur.REPOS)
            attendu, obtenu = 1000 * np.cumprod(1 + r["net"])[1:], np.array([c["valeurs"][f"{b}-{n}"] for c in courbes])
            assert np.abs(moteur.valeur(partie["bots"][f"{b}-{n}"]) / attendu[-1] - 1) < 1e-9, (b, n)
            assert np.allclose(obtenu, attendu, atol=1e-4), (b, n)
    assert len(courbes) == 1100 - 961 and len(ordres) > 100
    assert {o["bot"].split("-")[0] for o in ordres} == set(bots.BOTS)


def test_en_deux_temps():
    """Un passage le matin et un le soir, ou un seul après des jours d'absence : même partie, au centime près."""
    m, i = marche(), 1040
    d_un_coup = partie_de(m, i)
    ordres, courbes = moteur.rattraper(d_un_coup, m)
    petit, o2, c2 = partie_de(m, i), [], []
    for t in range(i + 1, 1100):
        for fini in (t - 1, t - 1, t, t):  # chaque passage est lancé deux fois : le second ne doit rien changer
            o, c = moteur.rattraper(petit, prix.Marche(m.jours[: t + 1], m.titres, m.ouverture[: t + 1], m.cloture[: t + 1], m.ajuste[: t + 1], m.taux[: t + 1], cote=m.cote[: t + 1], fini=fini))
            o2, c2 = o2 + o, c2 + c
    assert ordres == o2 and courbes == c2 and json.dumps(d_un_coup) == json.dumps(petit)


def test_pas_de_regard_vers_le_futur():
    m = marche()
    avant = bots.decider(m, 1000)
    m.ajuste[1001:] *= np.random.default_rng(5).uniform(0.5, 2, m.ajuste[1001:].shape)
    assert bots.decider(m, 1000) == avant


def bot(argent=0.0, positions=None, cibles=None):
    return {"argent": argent, "positions": positions or {}, "cibles": cibles or {}, "frais": 0.0, "dividendes": 0.0, "interets": 0.0, "ordres": 0, "sommet": 1000.0, "pire_baisse": 0.0}


def test_calcul_a_la_main():
    # achat : 1000 $, moitié en VTI ; 500 $ d'ordre coûtent 1 $, pris sur l'ensemble
    b = bot(1000.0, cibles={"VTI": [0.5, "essai", "h"]})
    o = moteur.ouvrir(b, {"VTI": 100}, {"VTI": 101}, {}, "2027-01-04", "h")
    assert o == [{"jour": "2027-01-04", "titre": "VTI", "montant": 500.0, "prix": 101, "gain": None, "raison": "essai"}]
    assert np.isclose(moteur.valeur(b), 999) and np.isclose(b["frais"], 1) and np.allclose(b["positions"]["VTI"], 499.5)
    # la journée : +2 %, et l'argent qui attend rapporte 5,2 % par an
    moteur.fermer(b, {"VTI": 101}, {"VTI": 103.02}, 0.053)
    assert np.isclose(moteur.valeur(b), 999 + 9.99 + 499.5 * 0.052 / 252)
    # la nuit : dividende de 1 $ par action (0,85 $ après impôt), et l'écart de moins de 20 % n'est pas retouché
    v, a = b["positions"]["VTI"][0], b["argent"]
    assert moteur.ouvrir(b, {"VTI": 103.02}, {"VTI": 102.02}, {"VTI": 1.0}, "x", "h") == []
    assert np.isclose(b["positions"]["VTI"][0], v * 102.02 / 103.02) and np.isclose(b["argent"], a + v / 103.02 * 0.85)
    # tout revendre : le gain est celui de la position, moins les frais de la vente
    v, mise = b["positions"]["VTI"]
    b["cibles"] = {"VTI": [0.0, "fini", "h"]}
    o = moteur.ouvrir(b, {"VTI": 1.0}, {"VTI": 1.0}, {}, "x", "h")
    assert not b["positions"] and np.isclose(o[0]["gain"], v - mise - 0.002 * v, atol=0.01) and np.isclose(b["frais"], 1 + 0.002 * v)


def test_raisons():
    """Une décision du soir garde sa raison ; une part qui a dérivé avec les prix est dite comme telle ; une sortie aussi."""
    b = bot(600.0, {"KO": [250.0, 200.0], "PEP": [50.0, 100.0], "T": [100.0, 100.0]}, {"KO": [0.1, "vieille raison", "avant"], "PEP": [0.1, "vieille raison", "avant"], "T": [0.0, "sortie", "h"], "MO": [0.1, "neuve", "h"]})
    p = dict.fromkeys(b["cibles"], 10.0)
    assert {o["titre"]: (round(o["montant"]), o["raison"].split(" :")[0], o["gain"] is None) for o in moteur.ouvrir(b, p, p, {}, "x", "h")} == {
        "KO": (-150, "A pris trop de place", False), "PEP": (50, "A perdu de la place", True), "T": (-100, "sortie", False), "MO": (100, "neuve", True)}
    partie = {"bots": {"courant-prudent": bot(0.0, {"XLK": [500.0, 500.0], "XLE": [500.0, 500.0]}, {"XLK": [0.5, "r", "lundi"], "XLE": [0.5, "r", "lundi"]})}}
    moteur.viser(partie, {"courant": {"XLK": (1.0, "encore"), "XLF": (0.4, "nouveau")}}, "mardi")
    assert partie["bots"]["courant-prudent"]["cibles"] == {"XLE": [0.0, bots.SORTIE["courant"], "mardi"], "XLK": [0.5, "encore", "lundi"], "XLF": [0.2, "nouveau", "mardi"]}


def test_emprunt():
    """Offensif : 1 500 $ de titres pour 1 000 $. La baisse compte une fois et demie, et l'emprunt coûte."""
    b = bot(1000.0, cibles={"VTI": [1.5, "", "h"]})
    moteur.ouvrir(b, {"VTI": 100}, {"VTI": 100}, {}, "x", "h")
    assert np.isclose(moteur.valeur(b), 997) and np.isclose(b["argent"], -498.5)
    moteur.fermer(b, {"VTI": 100}, {"VTI": 90}, 0.05)
    assert np.isclose(moteur.valeur(b), 997 - 149.55 - 498.5 * 0.065 / 252) and np.isclose(b["pire_baisse"], 1 - moteur.valeur(b) / 1000)


def test_titre_qui_se_tait():
    """Un jour sans échange : la valeur attend. Cinq jours : le titre est vendu 10 % moins cher, une seule fois."""
    m = marche(muets=[("VTI", i) for i in range(1062, 1100)])
    partie = partie_de(m, 1060)
    ordres, courbes = moteur.rattraper(partie, m)
    vendus = [o for o in ordres if o["prix"] is None]
    assert len(vendus) == 3 and {o["jour"] for o in vendus} == {str(prix.date_de(m.jours[1066]))} and partie["absents"]["VTI"] == 38
    v = [c["valeurs"]["ancre-equilibre"] for c in courbes]
    assert v[1] == v[0] == v[4] and np.isclose(v[5], v[4] * 0.9, rtol=1e-3) and not partie["bots"]["ancre-equilibre"]["positions"]
    m = marche(muets=[("VTI", 1062)])
    partie = partie_de(m, 1060)
    assert all(o["prix"] for o in moteur.rattraper(partie, m)[0]) and not partie["absents"]


def test_quand_travailler():
    """La bourse ouvre à 15 h 30 et ferme à 22 h à Paris : tout au début et à la fin, seulement les prix entre les deux."""
    p, h = {"jour": "2026-12-31", "ouverte": "2026-12-31"}, bourse.horaires(date(2027, 1, 4))
    quoi = lambda t: moteur.a_faire(p, t)
    assert moteur.a_faire(None, 0) == "tout" and [quoi(t) for t in (h[0] - 1, h[0] + 60_000, h[0] + 120_000)] == ["rien", "direct", "tout"]
    p["ouverte"] = "2027-01-04"
    assert [quoi(t) for t in (h[0] + 120_000, h[1], h[1] + prix.CALME - 1, h[1] + prix.CALME, h[1] + 5 * 864e5)] == ["direct", "direct", "direct", "tout", "tout"]
    assert [moteur.encore(p, t) for t in (h[0] - 46 * 60_000, h[0] - 45 * 60_000, h[1] + 5 * 864e5)] == [False, True, True] and moteur.encore(None, 0)
    p["jour"] = "2027-01-04"
    assert quoi(h[1] + prix.CALME) == "rien" and not moteur.encore(p, h[1] + prix.CALME)


def test_passage_et_pannes():
    """Un passage complet dans un dossier vide, puis une panne de prix : rien ne bouge."""
    vrai, etat, m = prix.charger, moteur.ETAT, marche()
    vue = {}
    prix.charger = lambda titres, maintenant: vue["m"]
    couper = lambda k, fini: prix.Marche(m.jours[:k], m.titres, m.ouverture[:k], m.cloture[:k], m.ajuste[:k], m.taux[:k], cote=m.cote[:k], fini=fini)
    a = lambda i, quoi: bourse.horaires(prix.date_de(m.jours[i]))[quoi] + prix.CALME
    try:
        with tempfile.TemporaryDirectory() as d:
            moteur.ETAT = Path(d) / "etat"
            vue["m"] = couper(1051, None)
            partie, neuf = moteur.passage(a(1050, 1))
            assert neuf and not any(b["positions"] for b in partie["bots"].values()) and len(moteur.lire("courbes.jsonl")) == 1
            assert moteur.lire("chef.json") == {"jour": partie["jour"], "parts": moteur.lire("chef.json")["parts"], "avec": 1000.0, "sans": 1000.0} and np.isclose(sum(moteur.lire("chef.json")["parts"].values()), 1, atol=1e-3)
            assert not moteur.passage(a(1050, 1))[1] and not moteur.passage(a(1051, 1))[1]  # Yahoo n'a pas encore la nouvelle séance
            vue["m"] = couper(1052, 1050)  # la bourse vient d'ouvrir
            partie, neuf = moteur.passage(a(1051, 0))
            assert neuf and partie["ouverte"] and len(moteur.lire("ordres.jsonl")) > 21 and len(moteur.lire("courbes.jsonl")) == 1
            assert not moteur.passage(a(1051, 0))[1]
            avant = (moteur.ETAT / "partie.json").read_text("utf-8")

            def panne(*a):
                raise prix.Indisponible("essai")
            prix.charger = panne
            try:
                moteur.passage(a(1051, 1))
                raise AssertionError("la panne est passée inaperçue")
            except prix.Indisponible:
                assert (moteur.ETAT / "partie.json").read_text("utf-8") == avant
            prix.charger = lambda titres, maintenant: couper(1100, None)
            assert moteur.passage(a(1099, 1))[1] and len(moteur.lire("courbes.jsonl")) == 50
            assert moteur.passage(a(1099, 1), recommencer=True)[1] and len(list((moteur.ETAT / "archives").glob("*/partie.json"))) == 1 and moteur.lire("ordres.jsonl") == []
    finally:
        prix.charger, moteur.ETAT = vrai, etat


def test_chef():
    """Le chef ne garde que les bots qui ont battu l'argent à l'abri depuis un an, et ne lit jamais l'avenir."""
    m, i = marche(), 1040
    partie = partie_de(m, i)
    courbes = [{"jour": partie["jour"], "valeurs": dict.fromkeys(partie["bots"], 1000)}] + moteur.rattraper(partie, m)[1]
    voir = lambda n: equipe.observer(m, courbes[:n], moteur.FRAIS, moteur.REPOS, moteur.EMPRUNT)
    tout = voir(len(courbes))
    assert voir(1)["avec"] == voir(1)["sans"] == 1000 and tout["avec"] != tout["sans"] and abs(tout["sans"] / 1000 - np.mean([moteur.valeur(partie["bots"][f"{b}-equilibre"]) for b in bots.BOTS]) / 1000) < 0.01
    bons = [b for b, p in tout["parts"].items() if p]
    assert np.allclose([tout["parts"][b] for b in bons], 1 / len(bons), atol=1e-3)


def test_publication():
    """L'application retrouve l'argent des bots avec les prix publiés, même si une action est divisée en deux ou n'est pas cotée un jour."""
    m, i, etat = marche(muets=[("VTI", 1062)]), 1060, moteur.ETAT
    couper = lambda k, fini: prix.Marche(m.jours[: k + 1], m.titres, m.ouverture[: k + 1], m.cloture[: k + 1], m.ajuste[: k + 1], m.taux[: k + 1], cote=m.cote[: k + 1], fini=fini)
    horaire = lambda k: bourse.horaires(prix.date_de(m.jours[k]))
    vaut = lambda r, n: r["bots"][n]["argent"] + sum(q * r["prix"][t][0] for t, q, _ in r["bots"][n]["positions"])

    def cotes(k, **divise):
        """Les derniers prix de la séance k, comme Yahoo les donne."""
        f = lambda t: 1 / divise.get(t, 1)
        return [horaire(k)[0] + 300_000, horaire(k)[1]], {t: {"dernier": m.cloture[k, x] * f(t), "veille": m.cloture[k - 1, x] * f(t), "points": [m.ouverture[k, x] * f(t), m.cloture[k, x] * f(t)]} for t, x in m.ou.items() if m.cote[k, x]}
    try:
        with tempfile.TemporaryDirectory() as d:
            moteur.ETAT = Path(d)
            partie = partie_de(m, i)
            moteur.enregistrer(partie, (), [{"jour": partie["jour"], "valeurs": dict.fromkeys(partie["bots"], 1000)}])
            r = appli.resume(partie, horaire(i)[1] + prix.CALME, cotes(i))
            assert [s[1:] for s in r["seances"][:2]] == [list(horaire(i + 1)), list(horaire(i + 2))] and len(r["seances"]) == appli.SEANCES and {vaut(r, n) for n in r["bots"]} == {1000}
            o, c = moteur.rattraper(partie, couper(i + 1, i))  # l'ouverture : les ordres partis sont ceux qui étaient annoncés
            assert sorted(a[:3] for a in r["avenir"]) == sorted([x["bot"], x["titre"], x["montant"]] for x in o) and len(o) > 40
            moteur.enregistrer(partie, o, c)
            r = appli.resume(partie, horaire(i + 1)[1] + 60_000, cotes(i + 1))
            assert r["seances"][0][2] == horaire(i + 1)[1] and not r["avenir"] and r["minutes"] and len(r["ordres"]) == len(o)  # finie mais pas encore comptée : elle reste affichée
            o, c = moteur.rattraper(partie, couper(i + 1, i + 1))
            moteur.enregistrer(partie, o, c)
            r = appli.resume(partie, horaire(i + 1)[1] + prix.CALME, cotes(i + 1))
            assert all(abs(vaut(r, n) - b["valeurs"][-1]) < 0.01 for n, b in r["bots"].items()) and abs(appli.total(r)["gain"] - sum(b["valeurs"][-1] - 1000 for b in r["bots"].values())) < 0.1
            tient = r["bots"]["equipage-offensif"]["positions"][0][0]
            normal, divise = (appli.resume(partie, horaire(i + 2)[0] + 600_000, cotes(i + 2, **x)) for x in ({}, {tient: 2}))
            assert divise["prix"][tient][0] * 2 - normal["prix"][tient][0] < 1e-3 and all(abs(vaut(normal, n) - vaut(divise, n)) < 0.01 for n in normal["bots"])
            for t in (i + 2, i + 3):  # Ancre possède VTI, muet ce jour-là
                for fini in (t - 1, t):
                    moteur.enregistrer(partie, *moteur.rattraper(partie, couper(t, fini)))
                    r = appli.resume(partie, horaire(t)[fini - t + 1] + prix.CALME, cotes(t))
                    assert abs(vaut(r, "ancre-equilibre") / moteur.valeur(partie["bots"]["ancre-equilibre"]) - 1) < 0.05
            assert appli.resume(partie, horaire(i + 3)[1] + prix.CALME, None)["minutes"] is None  # Yahoo se tait
    finally:
        moteur.ETAT = etat


def test_lecture_de_yahoo():
    """Division d'action, dividende, jour manquant, séance en cours."""
    j = [prix.jour(d) for d in (date(2027, 1, 4), date(2027, 1, 5), date(2027, 1, 6))]
    serie = lambda o, c, qui=(0, 1, 2), **e: {"meta": {"gmtoffset": -18000}, "timestamp": [j[k] * 86400 + 52200 for k in qui], "indicators": {"quote": [{"open": o, "close": c}], "adjclose": [{"adjclose": c}]}, "events": e}
    faux = {"SPY": serie([1, 2, 3], [1.5, 2.5, 3.5], dividends={"a": {"amount": 0.5, "date": j[1] * 86400 + 52200}}), "^IRX": serie([4, 4, 4], [4.1, None, 4.3]), "KO": serie([10, 12], [11, 13], (0, 2)), "PEP": prix.Inconnu("PEP")}
    vrai, prix._tous = prix._tous, lambda titres, faire: {t: faux[t] for t in titres}
    try:
        m = prix.charger(["SPY", "KO", "PEP"], bourse.horaires(date(2027, 1, 6))[1])
        assert m.titres == ["SPY", "KO"] and m.fini == 1 and m.dividendes == {(j[1], "SPY"): 0.5} and np.allclose(m.taux, [0.041, 0.041, 0.043])
        assert m.cloture[:, 1].tolist() == [11, 11, 13] and m.ouverture[:, 1].tolist() == [10, 11, 12] and m.cote[:, 1].tolist() == [True, False, True]
        assert prix.charger(["SPY"], bourse.horaires(date(2027, 1, 6))[1] + prix.CALME).fini == 2
        faux["KO"] = prix.Indisponible("KO : réponse 500")
        try:
            prix.charger(["SPY", "KO"], 0)
            raise AssertionError("une panne doit arrêter le passage")
        except prix.Indisponible:
            pass
    finally:
        prix._tous = vrai


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for nom, f in list(globals().items()):
        if nom.startswith("test_") and (not sys.argv[1:] or any(a in nom for a in sys.argv[1:])):
            f()
            print("ok", nom)
