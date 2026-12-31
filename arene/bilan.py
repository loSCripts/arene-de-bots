"""Classement, note de justesse et verdict. Écrit RESULTATS.md, lisible depuis un téléphone."""
import time
from datetime import datetime, timezone

from . import moteur, temoins
from .cerveaux import apprenti
from .donnees import symbole

NOMS = {"regles": "Règles", "opinion": "Opinion", "copie": "Copie", "ia_rapide": "IA rapide", "ia_reflechie": "IA réfléchie", "ia_memoire": "IA à mémoire", "apprenti": "Apprenti", "tranquille": "Tranquille"}
PROFILS = {"prudent": "Prudent", "equilibre": "Équilibré", "agressif": "Agressif"}
PROFIL_JUGE, SEUIL = "equilibre", 0.99  # règle fixée avant le départ
TROP_TOT = 24 * moteur.HEURE  # avant ça, un verdict provisoire ne montrerait que les frais d'entrée


def variations_par_creneau(courbes, nom):
    """Gain avant frais sur chaque créneau de décision."""
    reperes = {}
    for c in courbes:
        reperes.setdefault(c["creneau"], c["valeurs"][nom] + c["frais"][nom])
    if courbes:
        reperes["fin"] = courbes[-1]["valeurs"][nom] + courbes[-1]["frais"][nom]
    v = list(reperes.values())
    return [b - a for a, b in zip(v, v[1:])]


def justesse(avis, courbes):
    """Part des avis non neutres qui se sont révélés justes 24 h plus tard."""
    notes, i = {}, 0
    for a in sorted(avis, key=lambda x: x["t"]):
        cible = a["t"] + 24 * moteur.HEURE
        while i < len(courbes) and courbes[i]["t"] < cible:
            i += 1
        if i == len(courbes):
            break
        if courbes[i]["t"] > cible + moteur.HEURE:
            continue
        for actif, n in a["niveaux"].items():
            if n:
                note = notes.setdefault(a["cerveau"], [0, 0])
                note[0] += (courbes[i]["prix"][actif] - a["prix"][actif]) * n > 0
                note[1] += 1
    return {c: {"justes": j, "total": t, "part": j / t} for c, (j, t) in notes.items()}


def seuil(nombre_de_cerveaux):
    """5 % de chances en tout qu'un cerveau sans talent passe pour bon, quel que soit le nombre de cerveaux jugés."""
    return 1 - (1 - SEUIL) * 5 / max(nombre_de_cerveaux, 5)


def verdict(gain, gain_tranquille, battus, exige=SEUIL):
    if gain <= 0:
        return "Éliminé", "perd de l'argent après frais"
    if gain <= gain_tranquille:
        return "Éliminé", "fait moins bien que Tranquille"
    if battus < exige:
        return "À prolonger", f"bat {100 * battus:.0f} % de ses jumeaux au hasard, il en faut {100 * exige:.1f} %".replace(".", ",")
    return "Prometteur", f"bat Tranquille et {100 * battus:.1f} % de ses jumeaux au hasard"


def calculer(dossier=None):
    """Tout ce que le tableau de bord et le résumé affichent."""
    partie = moteur.lire_json((dossier or moteur.ETAT) / "partie.json")
    if not partie:
        return None
    courbes, avis, passages = (moteur.lire_lignes(f, dossier) for f in ("courbes.jsonl", "avis.jsonl", "passages.jsonl"))
    derniere = courbes[-1] if courbes else None
    lignes = []
    for nom, b in partie["bots"].items():
        valeur = derniere["valeurs"][nom] if derniere else b["capital"]
        gain = valeur - b["capital"]
        lignes.append({
            "nom": nom, "cerveau": b["cerveau"], "profil": b["profil"], "titre": f"{NOMS[b['cerveau']]} · {PROFILS.get(b['profil'], b['profil'])}",
            "capital": b["capital"], "valeur": valeur, "gain": gain, "gain_pct": 100 * gain / b["capital"], "pire_baisse_pct": 100 * b["pire_baisse"],
            "gain_par_risque": gain / b["capital"] / b["pire_baisse"] if b["pire_baisse"] > 1e-4 else None,
            "frais": b["frais"], "financement": b["financement"], "ordres": b["ordres"], "arret": b["arret"],
            "engage_pct": 100 * derniere["engage"][nom] / valeur if derniere and valeur > 0 else 0,
        })
    par_nom = {l["nom"]: l for l in lignes}
    ecoule = (derniere["t"] if derniere else partie["debut"]) - partie["debut"]
    notes, verdicts = justesse(avis, courbes), []
    for cerveau in partie["config"]["cerveaux"]:
        l = par_nom[f"{cerveau}_{PROFIL_JUGE}"]
        t = par_nom[f"tranquille_{PROFIL_JUGE}"]
        v = variations_par_creneau(courbes, l["nom"])
        battus = temoins.part_battue(l["gain"], v, l["frais"])
        # Comparaison en % : les capitaux peuvent être différents d'un bot à l'autre.
        etiquette, raison = verdict(l["gain_pct"], t["gain_pct"], battus, seuil(len(partie["config"]["cerveaux"])))
        if partie["statut"] != "terminee" and ecoule < TROP_TOT:
            etiquette, raison = "Trop tôt", "première tendance après 24 h de jeu"
        verdicts.append({"cerveau": cerveau, "titre": NOMS[cerveau], "gain_pct": l["gain_pct"], "tranquille_pct": t["gain_pct"],
                         "jumeaux_battus": battus, "verdict": etiquette, "raison": raison, "justesse": notes.get(cerveau)})
    attendus = int(ecoule // (partie["config"]["passage_minutes"] * moteur.MINUTE)) + 1
    return {
        "partie": {k: partie.get(k) for k in ("id", "genre", "statut", "debut", "fin", "dernier_passage")},
        "lignes": sorted(lignes, key=lambda l: -l["gain_pct"]), "verdicts": verdicts,
        "sante": {"passages": len(passages), "attendus": attendus, "decisions": sum(p["decision"] for p in passages),
                  "erreurs": [{"t": p["t"], "texte": e} for p in passages for e in p["erreurs"]]},
    }


def _nombre(x, signe=False, unite=" %"):
    return (f"{x:+.2f}" if signe else f"{x:.2f}").replace(".", ",") + unite


def _appris(cerveaux):
    """Ce que les deux bots qui apprennent ont retenu, en quelques lignes."""
    m, t = moteur.lire_memoire(), []
    if "apprenti" in cerveaux:
        a = m["apprenti"]
        joue, (rival, preuve) = a["maitre"]["joue"], apprenti.candidat(a)
        t.append(f"- **Apprenti** : pour l'instant, il choisit d'{apprenti.decrire(joue)}.")
        if not apprenti.VITESSE[joue]:
            t.append(f"  Son meilleur élève à l'essai a réuni {100 * preuve:.0f} % de la preuve exigée pour prendre la main.")
    if "ia_memoire" in cerveaux:
        i = m["ia"]
        j = next((x for x in i["jeux"] if x["id"] == i["actif"]), None)
        if j:
            effet = f"effet mesuré {j['ecart'] / j['n']:+.3f} par avis sur {j['n']} avis" if j["n"] else "pas encore de résultat"
            t += [f"- **IA à mémoire** : leçons en service, statut « {j['statut']} », {effet}."] + [f"  - {x}" for x in j["lecons"]]
        else:
            t.append(f"- **IA à mémoire** : aucune leçon en service, {len(i['notes'])} avis notés, {len(i['jeux'])} jeux de leçons déjà essayés.")
    return ["", "## Ce que les bots ont appris", "", *t] if t else []


def ecrire_resume():
    d = calculer()
    if not d:
        return
    p, s = d["partie"], d["sante"]
    heure = lambda ms: f"{datetime.fromtimestamp(ms / 1000, timezone.utc):%d/%m %H:%M} UTC"
    finie = p["statut"] == "terminee"
    t = [
        f"# Arène de bots : {'bilan final' if finie else 'en cours'}", "",
        f"Argent **fictif**. Partie {'officielle' if p['genre'] == 'officielle' else 'd’essai'}, du {heure(p['debut'])} au {heure(p['fin'])}.",
        f"Dernier passage : **{heure(p['dernier_passage'])}**. Passages : {s['passages']} sur {s['attendus']} attendus. Décisions : {s['decisions']}.", "",
        "## Classement", "", "| | Bot | Gain | Pire baisse | Frais | Argent |", "|---|---|---|---|---|---|",
    ]
    for i, l in enumerate(d["lignes"], 1):
        fin = f" ({l['arret']})" if l["arret"] else ""
        t.append(f"| {i} | {l['titre']}{fin} | {_nombre(l['gain_pct'], True)} | {_nombre(l['pire_baisse_pct'])} | {_nombre(l['frais'], unite=' $')} | {_nombre(l['valeur'], unite=' $')} |")
    t += ["", f"## Verdict {'final' if finie else 'provisoire'} (profil Équilibré)", "", "| Cerveau | Verdict | Pourquoi | Avis justes après 24 h |", "|---|---|---|---|"]
    for v in d["verdicts"]:
        j = v["justesse"]
        t.append(f"| {v['titre']} | **{v['verdict']}** | {v['raison']} | {f'{j['justes']} sur {j['total']} ({100 * j['part']:.0f} %)' if j else 'pas encore'} |")
    if not finie:
        t += ["", "*Le verdict ne compte qu'à la fin de la partie.*"]
    t += _appris(moteur.lire_json(moteur.ETAT / "partie.json")["config"]["cerveaux"])
    if s["erreurs"]:
        t += ["", "## Incidents récents", ""] + [f"- {heure(e['t'])} : {e['texte']}" for e in s["erreurs"][-10:]]
    (moteur.ETAT.parent / "RESULTATS.md").write_text("\n".join(t) + "\n", "utf-8")
