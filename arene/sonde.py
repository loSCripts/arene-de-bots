"""Mini-test : vérifie que toutes les sources répondent depuis cette machine. Usage : python -m arene.sonde [--ia]"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import donnees
from .cerveaux import ia


def principal(avec_ia):
    config = json.loads((Path(__file__).parent.parent / "config.json").read_text("utf-8"))
    actifs = config["actifs"]["crypto"] + config["actifs"]["actions"]
    essentiels_ok, maintenant = True, int(time.time() * 1000)

    def essai(nom, fonction, essentiel=True):
        nonlocal essentiels_ok
        debut = time.time()
        try:
            detail, ok = fonction(), True
        except Exception as e:
            detail, ok = f"{type(e).__name__}: {str(e)[:200]}", False
            essentiels_ok &= not essentiel
        print(f"{'OK    ' if ok else 'ECHEC ' if essentiel else 'ALERTE'} {nom:22s} {time.time() - debut:5.1f}s  {detail}", flush=True)

    essai("Prix", lambda: ", ".join(f"{donnees.symbole(a)} {d['prix']:.6g}" for a, d in donnees.contexte(actifs).items()))
    essai("Bougies 5 min", lambda: f"{len(donnees.bougies(actifs[-1], '5m', maintenant - 3_600_000))} bougies sur 1 h")
    essai("Carnet d'ordres", lambda: f"meilleur acheteur {donnees.carnet(actifs[0])[0][0][0]}")
    essai("Financement", lambda: f"{len(donnees.financements(actifs[0], maintenant - 6 * 3_600_000))} versements sur 6 h")
    essai("Peur/avidité", donnees.peur_avidite, essentiel=False)

    def titres():
        par_actif, pannes = donnees.actualites(actifs)
        return f"{ {donnees.symbole(a): len(t) for a, t in par_actif.items()} } | pannes : {pannes or 'aucune'}"

    essai("Actualités", titres, essentiel=False)
    essai("Classement traders", lambda: f"{len(donnees.classement())} traders", essentiel=False)
    if avec_ia:
        def appel():
            r = ia.demander(
                f"Date : {datetime.now(timezone.utc):%Y-%m-%d}. Test de connexion : le Bitcoin est stable. Donne un avis.",
                ["BTC"], config["ia"]["modele"], "low", 120,
            )
            return f"répond en {r['duree_s']} s, avis {r['avis']}"
        essai("IA (Claude Code)", appel)
    print("\nTout l'essentiel répond." if essentiels_ok else "\nUne source essentielle ne répond pas : ne pas lancer la partie ici.")
    return 0 if essentiels_ok else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(principal("--ia" in sys.argv))
