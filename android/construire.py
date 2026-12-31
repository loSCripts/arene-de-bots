"""Fabrique l'application Android. Usage : python android/construire.py [--test]

Sans Gradle ni bibliothèque : les outils officiels de Google et Java, dans ../outils-android.
La clé de signature reste dans android/cle/, jamais publiée. Sans elle, Android refuse de mettre à jour l'application déjà installée.
"""
import json
import os
import secrets
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(RACINE))
from arene import appli  # noqa: E402

OUTILS = Path(os.environ.get("OUTILS_ANDROID", RACINE.parent / "outils-android"))
KIT, JAR = OUTILS / "build-tools/android-16", OUTILS / "plateforme/android-36/android.jar"
JAVA = next(OUTILS.glob("jdk/*/bin"))
SORTIE, CLE = ICI / "sortie", ICI / "cle"
MINI, CIBLE = "26", "36"
HORS_APPLI = {"arene.apk", "version.json", "donnees.json", "sw.js", "manifest.webmanifest", "icones"}


def lancer(*commande):
    subprocess.run([str(c) for c in commande], check=True)


def java(*commande):
    lancer(JAVA / "java", "-Xmx512m", *commande)


def compiler(sources, dossier, *options):
    dossier.mkdir(parents=True, exist_ok=True)
    lancer(JAVA / "javac", "-nowarn", "-encoding", "UTF-8", "-d", dossier, *options, *sources)


def tester():
    compiler([ICI / "src/fr/arene/bots/Calcul.java", *ICI.glob("test/**/*.java")], SORTIE / "test")
    java("-Dstdout.encoding=UTF-8", "-cp", SORTIE / "test", "fr.arene.bots.TestCalcul")


def cle():
    """La clé qui signe l'application, créée une seule fois."""
    magasin, secret = CLE / "arene.p12", CLE / "mot-de-passe.txt"
    if not magasin.exists():
        CLE.mkdir(exist_ok=True)
        secret.write_text(secrets.token_urlsafe(24), "ascii")
        lancer(JAVA / "keytool", "-genkeypair", "-keystore", magasin, "-storetype", "PKCS12", "-storepass:file", secret, "-alias", "arene",
               "-keyalg", "RSA", "-keysize", "3072", "-validity", "12000", "-dname", "CN=Arene de bots")
    return magasin, secret


def construire():
    shutil.rmtree(SORTIE, ignore_errors=True)
    pages = SORTIE / "pages"
    pages.mkdir(parents=True)
    for f in appli.SOURCE.iterdir():
        if f.name not in HORS_APPLI:
            shutil.copy(f, pages)
    (pages / "interface.json").write_text(json.dumps(appli.interface()), "utf-8")
    version = appli.version()
    lancer(KIT / "aapt2", "compile", "--dir", ICI / "res", "-o", SORTIE / "res.zip")
    brut = SORTIE / "brut.apk"
    lancer(KIT / "aapt2", "link", "-o", brut, "-I", JAR, "--manifest", ICI / "AndroidManifest.xml", "-A", pages, "--java", SORTIE / "gen",
           "--min-sdk-version", MINI, "--target-sdk-version", CIBLE, "--version-code", version, "--version-name", f"1.{version}", SORTIE / "res.zip")
    sources = [*ICI.glob("src/**/*.java"), *SORTIE.glob("gen/**/*.java")]
    compiler(sources, SORTIE / "classes", "-source", "8", "-target", "8", "-Xlint:-options", "-bootclasspath", os.pathsep.join(map(str, (JAR, KIT / "core-lambda-stubs.jar"))))
    java("-cp", KIT / "lib/d8.jar", "com.android.tools.r8.D8", "--release", "--min-api", MINI, "--lib", JAR, "--output", SORTIE, *SORTIE.glob("classes/**/*.class"))
    with zipfile.ZipFile(brut, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(SORTIE / "classes.dex", "classes.dex")
    pret, magasin, secret = SORTIE / "arene.apk", *cle()
    lancer(KIT / "zipalign", "-f", "4", brut, pret)
    java("-jar", KIT / "lib/apksigner.jar", "sign", "--ks", magasin, "--ks-pass", f"file:{secret}", "--v4-signing-enabled", "false", pret)
    java("-jar", KIT / "lib/apksigner.jar", "verify", "--min-sdk-version", MINI, pret)
    shutil.copy(pret, appli.SOURCE / "arene.apk")
    print(f"Application version {version} prête : {appli.SOURCE / 'arene.apk'} ({pret.stat().st_size / 1024:.0f} Ko)")


if __name__ == "__main__":
    tester()
    if "--test" not in sys.argv:
        construire()
