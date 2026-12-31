"""Un passage lancé par Windows toutes les 15 minutes, sans fenêtre. Le compte rendu va dans etat/pc.log."""
import os
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
os.chdir(ICI)
sys.path.insert(0, str(ICI))
from arene import moteur  # noqa: E402

moteur.ETAT.mkdir(parents=True, exist_ok=True)
with open(moteur.ETAT / "pc.log", "a", encoding="utf-8") as sortie:
    sys.stdout = sys.stderr = sortie
    try:
        moteur.principal([])
    except SystemExit as e:
        print(e)
