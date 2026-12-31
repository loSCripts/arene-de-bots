"""Un passage. Il rattrape chaque séance de bourse depuis le dernier, une par une, sans jamais regarder plus loin que le jour traité.

python -m etrave.moteur             un passage (sans effet s'il n'y a rien de nouveau)
python -m etrave.moteur nouvelle    range la partie en cours et en commence une autre
python -m etrave.moteur quoi        dit ce qu'il y a à faire : tout, direct ou rien
python -m etrave.moteur encore      dit s'il faut repasser dans un quart d'heure : oui ou non

Mêmes calculs que recherche/moteur.py, celui de l'examen : tests/test_etrave.py vérifie que les deux donnent le même résultat.
À l'ouverture : la nuit passe, les dividendes tombent, les ordres décidés la veille partent. À la clôture : on compte, puis on décide.
"""
import json
import sys
import time
from datetime import date
from pathlib import Path

from . import bots, bourse, equipe, prix

ETAT = Path(__file__).parent.parent / "etat"
AN = 252  # séances par an
FRAIS = 0.002  # par ordre : commission, change et écart entre prix d'achat et de vente
BANDE = 0.2  # une mise qui s'écarte de moins de 20 % de sa cible n'est pas retouchée : cela évite des frais inutiles
DIVIDENDE = 0.85  # ce qui reste après l'impôt américain
REPOS, EMPRUNT = -0.001, 0.015  # l'argent qui attend et l'argent emprunté, autour du taux des bons du Trésor
DISPARU, PATIENCE = 0.10, 5  # un titre qui n'est plus coté depuis 5 séances est vendu 10 % moins cher


def noms():
    return [f"{b}-{n}" for b in bots.BOTS for n in bots.NIVEAUX]


def valeur(b):
    return b["argent"] + sum(v for v, _ in b["positions"].values())


def suivis(partie):
    """Les titres que les bots possèdent ou veulent."""
    return {x for b in partie["bots"].values() for x in [*b["positions"], *b["cibles"]]}


def noter(partie, marche, t):
    """Les prix de clôture qui servent à l'affichage, et le taux de l'argent à l'abri. Un titre disparu garde son dernier prix connu."""
    vus = {**partie.get("prix", {}), **marche.prix(marche.cloture, t, sorted(x for x in suivis(partie) if x in marche.ou))}
    partie["prix"], partie["taux"] = {x: vus[x] for x in sorted(suivis(partie)) if x in vus}, float(marche.taux[t])


def viser(partie, choix, jour):
    """Note les mises voulues pour la prochaine ouverture, à chaque niveau de risque : {titre: [part, raison, soir où cette part a été décidée]}."""
    for nom, b in partie["bots"].items():
        c, n = nom.split("-")
        voulu = {**{t: (0.0, bots.SORTIE[c]) for t in b["positions"] if t not in choix[c]}, **choix[c]}
        avant = b["cibles"]
        b["cibles"] = {t: [p * bots.NIVEAUX[n], r, avant[t][2] if t in avant and avant[t][0] == p * bots.NIVEAUX[n] else jour] for t, (p, r) in voulu.items()}


def nouvelle(marche, capital=1000):
    """Une partie neuve, qui décide avec la dernière clôture connue et achète à l'ouverture suivante."""
    t = marche.fini
    choix = bots.decider(marche, t)
    if choix is None:
        raise prix.Indisponible("trop de prix manquent pour commencer")
    partie = {"capital": capital, "debut": str(prix.date_de(marche.jours[t])), "jour": str(prix.date_de(marche.jours[t])), "ouverte": None, "absents": {},
              "bots": {n: {"argent": float(capital), "positions": {}, "cibles": {}, "frais": 0.0, "dividendes": 0.0, "interets": 0.0, "ordres": 0, "sommet": float(capital), "pire_baisse": 0.0} for n in noms()}}
    viser(partie, choix, partie["debut"])
    noter(partie, marche, t)
    return partie


def ouvrir(b, veille, ouverture, dividendes, jour, hier):
    """La nuit, les dividendes, puis les ordres au prix d'ouverture. veille et ouverture : {titre: prix}, sans les titres muets ce jour-là.
    hier : la séance d'avant. Une part décidée plus tôt et retouchée aujourd'hui a simplement dérivé avec les prix."""
    for t, p in b["positions"].items():
        if t in ouverture:
            if t in dividendes:
                recu = p[0] * DIVIDENDE * dividendes[t] / veille[t]
                b["argent"], b["dividendes"] = b["argent"] + recu, b["dividendes"] + recu
            p[0] *= ouverture[t] / veille[t]
    total, ecarts = valeur(b), {}
    for t in {**b["positions"], **b["cibles"]}:
        a, cible = b["positions"].get(t, (0.0, 0.0))[0] / total, b["cibles"].get(t, (0.0,))[0]
        if t in ouverture and abs(cible - a) > BANDE * max(abs(cible), abs(a)):
            ecarts[t] = cible - a
    cout = FRAIS * sum(abs(e) for e in ecarts.values())
    ordres = []
    for t in list(dict.fromkeys([*b["positions"], *ecarts])):
        v, mise = b["positions"].get(t, (0.0, 0.0))
        e = ecarts.get(t, 0.0) * total
        vendu = min(1.0, -e / v) if e < 0 else 0.0
        if e:
            gain = vendu * (v - mise) - FRAIS * -e if vendu else None
            _, raison, soir = b["cibles"][t]
            if v and soir != hier:
                raison = "A pris trop de place : ramené à sa part" if e < 0 else "A perdu de la place : ramené à sa part"
            ordres.append({"jour": jour, "titre": t, "montant": round(e, 2), "prix": round(ouverture[t], 4), "gain": None if gain is None else round(gain, 2), "raison": raison})
        # les frais sont prélevés sur l'ensemble, comme à l'examen
        b["positions"][t] = [(v + e) * (1 - cout), (mise * (1 - vendu) + max(e, 0.0)) * (1 - cout)]
        if vendu == 1.0 or v + e <= 1e-9 * total:
            del b["positions"][t]
    b["argent"] = total * (1 - cout) - sum(v for v, _ in b["positions"].values())
    b["frais"] += total * cout
    b["ordres"] += len(ordres)
    return ordres


def fermer(b, ouverture, cloture, taux):
    """La journée : les titres bougent, l'argent qui attend rapporte un peu, l'argent emprunté coûte."""
    b["interets"] += (i := b["argent"] * (taux + (REPOS if b["argent"] > 0 else EMPRUNT)) / AN)
    b["argent"] += i
    for t, p in b["positions"].items():
        if t in cloture:
            p[0] *= cloture[t] / ouverture[t]
    v = valeur(b)
    b["sommet"] = max(b["sommet"], v)
    b["pire_baisse"] = max(b["pire_baisse"], 1 - v / b["sommet"])


def _cotes(marche, t, titres):
    """Ceux qui sont cotés ce jour-là et la veille."""
    return {x for x in titres if x in marche.ou and marche.cote[t, marche.ou[x]] and marche.cloture[t - 1, marche.ou[x]] > 0}


def rattraper(partie, marche):
    """Joue toutes les séances qui manquent. Rend les ordres passés et les valeurs de chaque clôture."""
    ordres, courbes = [], []
    for t in range(1, len(marche.jours)):
        jour = str(prix.date_de(marche.jours[t]))
        if jour <= partie["jour"]:
            continue
        utiles = suivis(partie)
        la = _cotes(marche, t, utiles)
        veille, ouverture, cloture = (marche.prix(g, i, la) for g, i in ((marche.cloture, t - 1), (marche.ouverture, t), (marche.cloture, t)))
        if partie["ouverte"] != jour:
            partie["absents"] = {x: partie["absents"].get(x, 0) + 1 for x in sorted(utiles - la)}
            dividendes = {x: marche.dividendes[int(marche.jours[t]), x] for x in la if (int(marche.jours[t]), x) in marche.dividendes}
            for nom, b in partie["bots"].items():
                for x in [x for x in b["positions"] if partie["absents"].get(x, 0) >= PATIENCE]:
                    v, mise = b["positions"].pop(x)
                    b["argent"] += v * (1 - DISPARU)
                    ordres.append({"jour": jour, "bot": nom, "titre": x, "montant": round(-v, 2), "prix": None, "gain": round(v * (1 - DISPARU) - mise, 2), "raison": "N'est plus coté : vendu 10 % sous son dernier prix"})
                ordres += [{**o, "bot": nom} for o in ouvrir(b, veille, ouverture, dividendes, jour, partie["jour"])]
            partie["ouverte"], partie["prix"] = jour, {**partie["prix"], **ouverture}
        if t > marche.fini:
            break
        # Yahoo corrige parfois l'ouverture d'un cheveu dans la soirée : le prix payé le matin reste le bon
        paye = {x: p if abs(p / ouverture[x] - 1) < 0.02 else ouverture[x] for x, p in partie["prix"].items() if x in ouverture}
        choix = bots.decider(marche, t)
        if choix is None:
            raise prix.Indisponible("trop de prix manquent pour décider")
        for b in partie["bots"].values():
            fermer(b, {**ouverture, **paye}, cloture, float(marche.taux[t]))
        viser(partie, choix, jour)
        partie["jour"] = jour
        noter(partie, marche, t)
        courbes.append({"jour": jour, "valeurs": {n: round(valeur(b), 4) for n, b in partie["bots"].items()}})
    return ordres, courbes


def lire(nom):
    f = ETAT / nom
    if not f.exists():
        return None if nom.endswith(".json") else []
    texte = f.read_text("utf-8")
    return json.loads(texte) if nom.endswith(".json") else [json.loads(l) for l in texte.splitlines()]


def _ajouter(nom, lignes):
    if lignes:
        with open(ETAT / nom, "a", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes)


def enregistrer(partie, ordres=(), courbes=()):
    """Les listes d'abord, la partie en dernier : si tout s'arrête au milieu, le passage suivant retrouve ses marques."""
    ETAT.mkdir(exist_ok=True)
    _ajouter("ordres.jsonl", ordres)
    _ajouter("courbes.jsonl", courbes)
    neuf = ETAT / "partie.neuf"
    neuf.write_text(json.dumps(partie, ensure_ascii=False, indent=1), "utf-8", newline="\n")
    neuf.replace(ETAT / "partie.json")


def titres(partie):
    """Tous ceux que les bots surveillent, et ceux qu'ils possèdent encore."""
    return list(dict.fromkeys([*bots.TITRES, *sorted({x for b in partie["bots"].values() for x in b["positions"]} if partie else ())]))


def a_faire(partie, maintenant):
    """« tout » quand une séance vient d'ouvrir ou de finir, « direct » tant qu'elle dure, « rien » le reste du temps."""
    if partie is None:
        return "tout"
    seance = bourse.suivante(date.fromisoformat(partie["jour"]))
    ouvre, ferme = bourse.horaires(seance)
    if maintenant >= ferme + prix.CALME or (maintenant >= ouvre + 2 * 60_000 and partie["ouverte"] != str(seance)):
        return "tout"
    return "direct" if maintenant >= ouvre else "rien"


def encore(partie, maintenant):
    """Faut-il repasser dans un quart d'heure ? Oui dès qu'une séance approche, et jusqu'à ce qu'elle soit comptée."""
    return partie is None or maintenant >= bourse.horaires(bourse.suivante(date.fromisoformat(partie["jour"])))[0] - 45 * 60_000


def passage(maintenant=None, recommencer=False):
    """Rend la partie, et s'il y a eu du nouveau."""
    maintenant = maintenant or int(1000 * time.time())
    partie = lire("partie.json")
    if a_faire(partie, maintenant) != "tout" and not recommencer:
        return partie, False
    marche = prix.charger(titres(partie), maintenant)
    if partie is None or recommencer:
        if partie:
            ranger(partie)
        partie = nouvelle(marche)
        ordres, courbes = [], [{"jour": partie["jour"], "valeurs": {n: partie["capital"] for n in partie["bots"]}}]
    else:
        avant = json.dumps(partie, sort_keys=True)
        ordres, courbes = rattraper(partie, marche)
        if json.dumps(partie, sort_keys=True) == avant:
            return partie, False
    enregistrer(partie, ordres, courbes)
    if courbes:  # une séance de plus : le chef en tire la leçon
        (ETAT / "chef.json").write_text(json.dumps(equipe.observer(marche, lire("courbes.jsonl"), FRAIS, REPOS, EMPRUNT), ensure_ascii=False), "utf-8", newline="\n")
    return partie, True


def ranger(partie):
    """Une partie finie n'est jamais effacée : elle part dans etat/archives."""
    dossier = ETAT / "archives" / f"{partie['debut']}-au-{partie['jour']}"
    dossier.mkdir(parents=True, exist_ok=True)
    for f in ETAT.glob("*.json*"):
        f.rename(dossier / f.name)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "quoi" in sys.argv[1:] or "encore" in sys.argv[1:]:
        partie, maintenant = lire("partie.json"), int(1000 * time.time())
        print(a_faire(partie, maintenant) if "quoi" in sys.argv[1:] else "oui" if encore(partie, maintenant) else "non")
        return
    try:
        partie, neuf = passage(recommencer="nouvelle" in sys.argv[1:])
    except prix.Indisponible as e:
        print(f"Pas de prix complets pour l'instant ({e}). Rien n'a changé, le prochain passage rattrapera.")
        return
    total = sum(valeur(b) for b in partie["bots"].values())
    print(f"{'Du nouveau' if neuf else 'Rien de nouveau'}. Dernière séance comptée : {partie['jour']}. Ensemble : {total:.2f} $ pour {partie['capital'] * len(partie['bots'])} $ au départ.")


if __name__ == "__main__":
    main()
