"""Les fichiers de Fanal à mettre en ligne : sa page, son application et ses écrans. Que du code, aucune donnée personnelle."""
import json
import shutil
from pathlib import Path

from outils import ecrans

ICI = Path(__file__).resolve().parent
ECRANS = ICI / "ecrans"


def version():
    return json.loads((ICI / "version.json").read_text("utf-8"))["apk"]


def interface():
    return {**ecrans.liste(ECRANS), "apk": version()}


def poser_ecrans(dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in interface()["fichiers"]:
        shutil.copy(ECRANS / nom, dossier)


def publier(dossier):
    dossier = Path(dossier)
    shutil.copytree(ICI / "site", dossier, dirs_exist_ok=True)
    page = dossier / "index.html"
    page.write_text(page.read_text("utf-8").replace("{version}", str(version())), "utf-8")
    shutil.copytree(ECRANS / "icones", dossier / "icones", dirs_exist_ok=True)
    shutil.copy(ICI / "fanal.apk", dossier)
    poser_ecrans(dossier / "ecrans")
    (dossier / "interface.json").write_text(json.dumps(interface()), "utf-8")
