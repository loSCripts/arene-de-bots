"""Fabrique l'application Fanal. Usage : python fanal/android/construire.py [--test | --essai]"""
import json
import shutil
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1]))
from fanal import publier  # noqa: E402
from outils import apk  # noqa: E402


def remplir(pages):
    publier.poser_ecrans(pages)
    (pages / "interface.json").write_text(json.dumps(publier.interface()), "utf-8")


if __name__ == "__main__":
    apk.tester(ICI, "fr.fanal.app")
    if "--test" not in sys.argv:
        essai = "--essai" in sys.argv
        pret = apk.construire(ICI, "fanal", "Fanal", publier.version(), remplir, essai)
        if not essai:
            shutil.copy(pret, publier.ICI / "fanal.apk")
