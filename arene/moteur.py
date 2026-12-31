"""Un passage complet : regarder, vérifier les coupures, décider si c'est l'heure, exécuter, noter.

python -m arene.moteur                       un passage
python -m arene.moteur nouvelle essai        nouvelle partie d'essai
python -m arene.moteur nouvelle officielle   nouvelle partie qui compte
python -m arene.moteur arreter               arrête la partie, sans rien effacer
python -m arene.moteur a-faire               dit ce que demande le prochain passage (utilisé par GitHub)
"""
import copy
import json
import os
import shutil
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from . import courtier, donnees as sources, risque
from .cerveaux import apprenti, copie, ia, lecons, opinion, regles

RACINE = Path(__file__).parent.parent
ETAT = Path(os.environ.get("ARENE_ETAT", RACINE / "etat"))
MINUTE, HEURE = 60_000, 3_600_000
TEMOIN = "tranquille"
MIXTE = "mixte"  # le panier où crypto et actions partagent le même argent
FICHIERS_DE_PARTIE = ["partie.json", "journal.jsonl", "avis.jsonl", "courbes.jsonl", "passages.jsonl"]


def lire_json(chemin, defaut=None):
    return json.loads(chemin.read_text("utf-8")) if chemin.exists() else defaut


def ecrire_json(chemin, contenu, serre=False):
    """Écriture en une fois : une coupure de courant ne laisse jamais un fichier à moitié écrit."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tampon = chemin.with_suffix(".tmp")
    tampon.write_text(json.dumps(contenu, ensure_ascii=False, indent=None if serre else 1), "utf-8")
    os.replace(tampon, chemin)


def ajouter(nom, lignes):
    if lignes:
        with open(ETAT / nom, "a", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes)


def lire_lignes(nom, dossier=None):
    chemin = (dossier or ETAT) / nom
    return [json.loads(l) for l in chemin.read_text("utf-8").splitlines() if l.strip()] if chemin.exists() else []


def tous_actifs(config):
    return config["actifs"]["crypto"] + config["actifs"]["actions"]


def paniers(config):
    """Les parties séparées et les marchés de chacune. Chaque panier a ses propres bots et son propre argent."""
    return config.get("paniers") or {MIXTE: ["crypto", "actions"]}


def nom_bot(cerveau, profil, panier=MIXTE):
    return f"{cerveau}_{profil}" + ("" if panier == MIXTE else f"_{panier}")


def nouvelle_partie(genre, src=sources, maintenant=None):
    maintenant = maintenant or int(time.time() * 1000)
    config = lire_json(RACINE / "config.json")
    ancienne = lire_json(ETAT / "partie.json")
    if ancienne and ancienne["statut"] == "en_cours" and ancienne["genre"] == "officielle":
        raise SystemExit("Une partie officielle est en cours : arrête-la d'abord (python -m arene.moteur arreter).")
    traders = copie.choisir(config, src) if "copie" in config["cerveaux"] else {"traders": {}}
    if "copie" in config["cerveaux"] and not any(traders["traders"].values()):
        raise SystemExit("Aucun trader copiable trouvé : réessaie plus tard.")
    if ancienne:  # rien n'est effacé : l'ancienne partie est rangée
        archive = ETAT / "archives" / ancienne["id"]
        archive.mkdir(parents=True, exist_ok=True)
        for nom in FICHIERS_DE_PARTIE:
            if (ETAT / nom).exists():
                os.replace(ETAT / nom, archive / nom)
        if (ETAT / "memoire.json").exists():  # ce qui a été appris continue de servir ; on en garde seulement une photo
            shutil.copy(ETAT / "memoire.json", archive / "memoire.json")
    bots = {}
    for panier in paniers(config):
        for profil in config["profils"]:
            for cerveau in [*config["cerveaux"], TEMOIN]:
                capital = config["capitaux_speciaux"].get(f"{cerveau}_{profil}", config["capital_par_bot"])
                bots[nom_bot(cerveau, profil, panier)] = {"cerveau": cerveau, "profil": profil, "panier": panier, **courtier.nouveau_portefeuille(capital)}
    partie = {
        "id": f"{datetime.fromtimestamp(maintenant / 1000, timezone.utc):%Y%m%d-%H%M%S}-{genre}", "genre": genre, "statut": "en_cours",
        "debut": maintenant, "fin": maintenant + int(config["duree_jours"] * 24 * HEURE), "vu_jusqua": maintenant // (5 * MINUTE) * 5 * MINUTE,
        "dernier_creneau": -1, "config": config, "copie": traders, "bots": bots,
    }
    ecrire_json(ETAT / "partie.json", partie)
    return partie


def rassembler(partie, ctx, src, maintenant, erreurs):
    """Tout ce que les cerveaux ont le droit de savoir, pris une seule fois pour tous."""
    config, actifs = partie["config"], tous_actifs(partie["config"])
    historique = src.en_parallele(lambda a: src.bougies(a, "1h", maintenant - 9 * 24 * HEURE, maintenant), actifs)
    try:
        titres, pannes = src.actualites(actifs)
        erreurs += [f"actualités {n} : {e}" for n, e in pannes.items()]
    except Exception as e:
        titres = {a: [] for a in actifs}
        erreurs.append(f"actualités : {e}")
    try:
        indice = src.peur_avidite()
    except Exception as e:
        indice = None
        erreurs.append(f"indice peur/avidité : {e}")
    dossier = {
        "date": f"{datetime.fromtimestamp(maintenant / 1000, timezone.utc):%Y-%m-%d %H:%M} UTC", "peur_avidite": indice,
        "actifs": {a: {**ctx[a], "bougies": historique[a], "agitation": risque.agitation(historique[a]), "titres": titres[a]} for a in actifs},
    }
    if "copie" in config["cerveaux"]:
        try:
            dossier["traders"], dossier["traders_perdus"] = copie.lire_positions(partie["copie"]["traders"], config["actifs"], src)
        except sources.SourceIndisponible as e:
            erreurs.append(f"traders : {e}")
    return dossier


def lire_memoire():
    """Ce que l'Apprenti et l'IA à mémoire ont appris. Survit d'une partie à l'autre."""
    m = lire_json(ETAT / "memoire.json") or {"vecu": 0, "apprenti": None, "ia": None}
    return {**m, "apprenti": m["apprenti"] or apprenti.nouvelle_memoire(), "ia": m["ia"] or lecons.nouvelle_memoire()}


def _decider_ia(dossier, config, effort, demander=ia.demander, memoire=""):
    noms = {sources.symbole(a): a for a in dossier["actifs"]}
    r = demander(ia.preparer(dossier, memoire), list(noms), config["ia"]["modele"], effort, config["ia"]["delai_max_s"])
    meta = {k: r[k] for k in ("reflexion", "duree_s", "cout_equivalent")} | {"effort": effort}
    return {noms[s]: n for s, n in r["avis"].items()}, {noms[s]: t for s, t in r["raisons"].items()}, meta


def consulter(cerveaux, dossier, config, erreurs, demander=ia.demander, memoire=None, maintenant=0, ecrire=ia.ecrire_lecons):
    """Avis de chaque cerveau. Un cerveau en panne se tait, les autres continuent. Met à jour la mémoire de ceux qui apprennent."""
    memoire = memoire or {"apprenti": apprenti.nouvelle_memoire(), "ia": lecons.nouvelle_memoire()}
    prix = {a: d["prix"] for a, d in dossier["actifs"].items()}
    fonctions = {
        "regles": lambda: regles.decider(dossier), "opinion": lambda: opinion.decider(dossier), "copie": lambda: copie.decider(dossier),
        "ia_rapide": lambda: _decider_ia(dossier, config, config["ia"]["effort_rapide"], demander),
        "ia_reflechie": lambda: _decider_ia(dossier, config, config["ia"]["effort_reflechie"], demander),
    }
    avis, nouvelles, lancer, m = {}, None, [c for c in cerveaux if c in fonctions], memoire["ia"]
    if "ia_memoire" in cerveaux:
        lecons.noter(m, prix, maintenant)
        if m["actif"] is not None:
            fonctions["ia_memoire"] = lambda: _decider_ia(dossier, config, config["ia"]["effort_rapide"], demander, lecons.texte_memoire(m, sources.symbole))
            lancer.append("ia_memoire")
    with ThreadPoolExecutor(len(lancer) + 1) as ex:
        if "ia_memoire" in cerveaux and lecons.ecriture_due(m, maintenant):
            nouvelles = ex.submit(ecrire, lecons.consigne_ecriture(m, sources.symbole), config["ia"]["modele"], "xhigh", config["ia"]["delai_max_s"])  # « max » dépasse 7 minutes ici
        for nom, futur in {c: ex.submit(fonctions[c]) for c in lancer}.items():
            try:
                avis[nom] = futur.result()
            except Exception as e:
                erreurs.append(f"cerveau {nom} muet, ses bots gardent leurs positions : {type(e).__name__} {str(e)[:160]}")
    if "ia_memoire" in cerveaux and "ia_rapide" in avis:
        sans = avis["ia_rapide"]
        if m["actif"] is None:
            avis["ia_memoire"] = (dict(sans[0]), dict(sans[1]), {**sans[2], "cout_equivalent": 0, "sans_lecon": True})
        if "ia_memoire" in avis:
            lecons.retenir(m, dossier, avis["ia_memoire"][0], sans[0], avis["ia_memoire"][1], maintenant)
    if nouvelles:  # elles serviront dès la prochaine décision
        try:
            lecons.adopter(m, nouvelles.result(), maintenant)
        except Exception as e:
            erreurs.append(f"nouvelles leçons non écrites, l'IA à mémoire garde les anciennes : {type(e).__name__} {str(e)[:160]}")
    if "apprenti" in cerveaux:
        try:
            essai = copy.deepcopy(memoire["apprenti"])  # une erreur en route ne laisse pas une mémoire à moitié modifiée
            apprenti.apprendre(essai, prix, maintenant, config)
            avis["apprenti"] = apprenti.decider(dossier, avis, essai, maintenant)
            memoire["apprenti"] = essai
        except Exception as e:
            erreurs.append(f"cerveau apprenti muet, ses bots gardent leurs positions : {type(e).__name__} {str(e)[:160]}")
    if "ia_reflechie" in avis and avis["ia_reflechie"][2].get("reflexion") == 0:
        erreurs.append("ia_reflechie a répondu sans réfléchir : ses résultats ne valent pas mieux que ceux d'ia_rapide")
    return avis


def rattraper(partie, ctx, src, maintenant, journal):
    """Rejoue coupures et financement depuis le dernier passage, pour tous les bots."""
    config, actifs, depuis, duree = partie["config"], tous_actifs(partie["config"]), partie["vu_jusqua"], 5 * MINUTE
    if maintenant - depuis < duree:
        return
    fin = min(maintenant, partie["fin"])
    lues = src.en_parallele(lambda a: [b for b in src.bougies(a, "5m", depuis, fin) if b[0] >= depuis], actifs)
    jusqua = max((b[0] + duree for l in lues.values() for b in l), default=depuis)
    if jusqua == depuis:
        return
    versements = src.en_parallele(lambda a: [f for f in src.financements(a, depuis) if f[0] < jusqua], actifs)
    depart = {a: lues[a][0][1] if lues[a] else ctx[a]["prix"] for a in actifs}
    leviers = {a: ctx[a]["levier_max"] for a in actifs}
    for nom, bot in partie["bots"].items():
        arret = None if bot["cerveau"] == TEMOIN else config["profils"][bot["profil"]]["arret"]
        courtier.avancer(bot, lues, versements, duree, arret, leviers, config, journal, nom, depart)
    partie["vu_jusqua"] = jusqua


def appliquer(partie, avis, agitations, ctx, carnets, maintenant, journal, premier):
    """Transforme les avis en ordres. Tous les bots passent leurs ordres sur les mêmes carnets."""
    config, prix = partie["config"], {a: c["prix"] for a, c in ctx.items()}
    for nom, bot in partie["bots"].items():
        if bot["arret"]:
            continue
        marches = paniers(config)[bot.get("panier", MIXTE)]
        profil, temoin = risque.du_panier(config["profils"][bot["profil"]], config, marches), bot["cerveau"] == TEMOIN
        equite = courtier.valeur(bot, prix)
        if temoin:
            if not premier:
                continue
            part = profil["part_max"] * profil["part_marche"] * equite
            voulu = {a: part / len(config["actifs"][m]) for m in marches for a in config["actifs"][m]}
            niveaux, motif = {}, {a: "achat de départ, gardé jusqu'à la fin" for a in voulu}
        elif bot["cerveau"] in avis:
            brut, motif, _ = avis[bot["cerveau"]]  # le même avis sert aux trois paniers : l'IA n'est pas consultée plus souvent
            voulu, niveaux = risque.ordres(bot, {a: n for a, n in brut.items() if risque.marche(a) in marches}, prix, profil, config, equite)
        else:
            continue
        for a, montant in voulu.items():
            avant = bot["positions"].get(a, {}).get("qte", 0.0)
            delta = montant / prix[a] - avant if montant else -avant
            if abs(delta) * prix[a] < 0.01:
                continue
            obtenu = courtier.prix_carnet(carnets[a], delta * prix[a])
            courtier.executer(bot, a, delta, obtenu, maintenant, motif[a], config, journal, nom)
            p = bot["positions"].get(a)
            if p and not temoin and (avant * delta >= 0 or avant * p["qte"] < 0):  # ouverte, complétée ou inversée
                p["coupure"] = risque.coupure(p["entree"], p["qte"], agitations[a], config)
        bot["niveaux"].update(niveaux)


def cloturer(partie, prix, carnets, maintenant, journal):
    for nom, bot in partie["bots"].items():
        for a, p in list(bot["positions"].items()):
            obtenu = courtier.prix_carnet(carnets[a], -p["qte"] * prix[a])
            courtier.executer(bot, a, -p["qte"], obtenu, maintenant, "fin de la partie", partie["config"], journal, nom)
    partie["statut"] = "terminee"


def passage(src=sources, maintenant=None, demander=ia.demander, ecrire=ia.ecrire_lecons):
    """Fait un passage et renvoie son compte rendu. Rien n'est enregistré si une source essentielle est en panne."""
    horloge = (lambda: maintenant) if maintenant else (lambda: int(time.time() * 1000))
    partie = lire_json(ETAT / "partie.json")
    if not partie or partie["statut"] != "en_cours":
        return None
    debut, config, actifs = horloge(), partie["config"], tous_actifs(partie["config"])
    journal, erreurs, lignes_avis, memoire = [], [], [], None
    ctx = src.contexte(actifs)
    rattraper(partie, ctx, src, debut, journal)
    creneau = int((debut - partie["debut"]) // (config["decision_heures"] * HEURE))
    if debut >= partie["fin"]:
        cloturer(partie, {a: c["prix"] for a, c in ctx.items()}, src.en_parallele(src.carnet, actifs), debut, journal)
    elif creneau > partie["dernier_creneau"]:
        if creneau > partie["dernier_creneau"] + 1:
            erreurs.append(f"{creneau - partie['dernier_creneau'] - 1} décision(s) manquée(s)")
        dossier = rassembler(partie, ctx, src, debut, erreurs)
        memoire = lire_memoire()
        avis = consulter(config["cerveaux"], dossier, config, erreurs, demander, memoire, debut, ecrire)
        memoire["vecu"] += 1
        # L'IA a pu réfléchir plusieurs minutes : on reprend des prix frais, les mêmes pour tous, avant d'exécuter.
        ctx, carnets, instant = src.contexte(actifs), src.en_parallele(src.carnet, actifs), horloge()
        rattraper(partie, ctx, src, instant, journal)
        appliquer(partie, avis, {a: d["agitation"] for a, d in dossier["actifs"].items()}, ctx, carnets, instant, journal, partie["dernier_creneau"] < 0)
        partie["dernier_creneau"] = creneau
        prix = {a: c["prix"] for a, c in ctx.items()}
        lignes_avis = [{"t": instant, "creneau": creneau, "cerveau": c, "niveaux": n, "raisons": r, "meta": m, "prix": prix} for c, (n, r, m) in avis.items()]
    fin, prix = horloge(), {a: c["prix"] for a, c in ctx.items()}
    compte_rendu = {"t": fin, "duree_s": round((fin - debut) / 1000, 1), "decision": bool(lignes_avis), "creneau": creneau, "erreurs": erreurs}
    bots = partie["bots"]
    for b in bots.values():
        courtier.suivre_baisse(b, courtier.valeur(b, prix))  # compte aussi les frais des ordres de ce passage
    ajouter("journal.jsonl", journal)
    ajouter("avis.jsonl", lignes_avis)
    ajouter("courbes.jsonl", [{
        "t": fin, "creneau": creneau, "prix": prix, "valeurs": {n: round(courtier.valeur(b, prix), 4) for n, b in bots.items()},
        "frais": {n: round(b["frais"], 4) for n, b in bots.items()}, "engage": {n: round(courtier.engage(b, prix), 2) for n, b in bots.items()},
    }])
    ajouter("passages.jsonl", [compte_rendu])
    partie["dernier_passage"] = fin
    if memoire:
        ecrire_json(ETAT / "memoire.json", memoire, serre=True)
    ecrire_json(ETAT / "partie.json", partie)
    return compte_rendu


def a_faire(maintenant=None):
    """« ia » si une décision avec IA arrive, « simple » sinon, « finie » ou « aucune » s'il n'y a rien à suivre."""
    partie = lire_json(ETAT / "partie.json")
    if not partie:
        return "aucune"
    if partie["statut"] != "en_cours":
        return "finie"
    bientot = (maintenant or int(time.time() * 1000)) + 3 * MINUTE  # marge : l'heure de décision peut tomber juste après cette question
    decision = (bientot - partie["debut"]) // (partie["config"]["decision_heures"] * HEURE) > partie["dernier_creneau"]
    return "ia" if decision and any(c.startswith("ia_") for c in partie["config"]["cerveaux"]) else "simple"


class Verrou:
    """Empêche deux passages en même temps sur la même machine. Un verrou de plus de 20 min est considéré comme abandonné."""

    def __enter__(self):
        ETAT.mkdir(parents=True, exist_ok=True)
        self.fichier = ETAT / ".verrou"
        if self.fichier.exists() and time.time() - self.fichier.stat().st_mtime > 1200:
            self.fichier.unlink()
        try:
            os.close(os.open(self.fichier, os.O_CREAT | os.O_EXCL))
        except FileExistsError:
            raise SystemExit("Un passage est déjà en cours.") from None

    def __exit__(self, *_):
        self.fichier.unlink(missing_ok=True)


def principal(arguments):
    from . import bilan
    if arguments[:1] == ["a-faire"]:
        print(a_faire())
        return 0
    with Verrou():
        if arguments[:1] == ["nouvelle"]:
            genre = arguments[1] if len(arguments) > 1 else "essai"
            if genre not in ("essai", "officielle"):
                raise SystemExit("Choisis « essai » ou « officielle ».")
            p = nouvelle_partie(genre)
            print(f"Partie {p['id']} créée : {len(p['bots'])} portefeuilles, traders suivis : { {m: len(l) for m, l in p['copie']['traders'].items()} }")
        elif arguments[:1] == ["arreter"]:
            p = lire_json(ETAT / "partie.json")
            if p:
                p["statut"] = "arretee"
                ecrire_json(ETAT / "partie.json", p)
            print("Partie arrêtée, rien n'est effacé.")
            return 0
        try:
            r = passage()
        except sources.SourceIndisponible as e:
            print(f"Passage annulé, rien n'a été modifié, le prochain rattrapera : {e}")
            return 1
        except Exception:
            traceback.print_exc()
            return 1
        if r is None:
            print("Aucune partie en cours.")
            return 0
        print(json.dumps(r, ensure_ascii=False))
        bilan.ecrire_resume()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(principal(sys.argv[1:]))
