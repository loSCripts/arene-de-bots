"""Fabrique l'application Étrave. Usage : python android/construire.py [--test]"""
import json
import shutil
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
from etrave import appli  # noqa: E402
from outils import apk  # noqa: E402

HORS_APPLI = {"arene.apk", "version.json", "ancienne.json", "bourse.json", "resume.json", "sw.js", "manifest.webmanifest", "icones"}


def remplir(pages):
    for f in appli.SOURCE.iterdir():
        if f.name not in HORS_APPLI:
            shutil.copy(f, pages)
    (pages / "interface.json").write_text(json.dumps(appli.interface()), "utf-8")


if __name__ == "__main__":
    apk.tester(ICI, "fr.arene.bots")
    if "--test" not in sys.argv:
        shutil.copy(apk.construire(ICI, "arene", "Arene de bots", appli.version(), remplir), appli.SOURCE / "arene.apk")
