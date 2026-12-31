"""Fabrique une fausse semaine pour essayer le tableau de bord. Usage : python -m tests.demo DOSSIER [heures]"""
import shutil
import sys
import time
from pathlib import Path

from arene import moteur
from tests import test_moteur
from tests.test_moteur import H, MN, FauxMarche, ia_simulee

moteur.ETAT = Path(sys.argv[1]).resolve()
if moteur.ETAT.exists() and not (moteur.ETAT / ".demo").exists():
    raise SystemExit("Ce dossier n'est pas une démonstration : je n'y touche pas.")
shutil.rmtree(moteur.ETAT, ignore_errors=True)
moteur.ETAT.mkdir(parents=True)
(moteur.ETAT / ".demo").touch()
duree = int(sys.argv[2]) if len(sys.argv) > 2 else 169
T0 = test_moteur.T0 = (int(time.time() * 1000) - duree * H) // (5 * MN) * 5 * MN  # finit maintenant
LECONS = [
    ["Quand la peur domine et que le prix monte déjà, reste à la hausse au lieu de chercher le retournement.", "Sur Tesla, un titre négatif isolé ne suffit pas : attends que le prix confirme."],
    ["Si crypto et actions se contredisent, choisis neutre plutôt qu'un petit avis.", "Après un mouvement de plus de deux fois l'habitude, n'attends pas la même chose le lendemain."],
    ["Tes avis à la baisse sur Apple se trompent souvent : demande deux raisons, pas une."],
]


def ecrire(texte, *_):
    return {"lecons": LECONS[texte.count(", écart ") % 3], "methode": "Je pars des erreurs qui se répètent sur plusieurs jours, pas des plus grosses."}


m = FauxMarche(graine=5, agitation=0.0012)
moteur.nouvelle_partie("officielle", m, T0)
for t in range(T0, T0 + duree * H + 1, 15 * MN):
    m.maintenant = t
    moteur.passage(m, t, ia_simulee, ecrire)
print("démonstration prête dans", moteur.ETAT)
