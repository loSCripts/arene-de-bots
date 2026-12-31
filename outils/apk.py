"""Fabrique une application Android sans Gradle ni bibliothèque : les outils officiels de Google et Java, dans ../outils-android.

Chaque application a son dossier : AndroidManifest.xml, res/, src/, test/. Sa clé de signature reste dans cle/, jamais publiée.
Sans elle, Android refuse de mettre à jour l'application déjà installée.
"""
import os
import secrets
import shutil
import subprocess
import zipfile
from pathlib import Path

OUTILS = Path(os.environ.get("OUTILS_ANDROID", Path(__file__).resolve().parents[2] / "outils-android"))
KIT, JAR = OUTILS / "build-tools/android-16", OUTILS / "plateforme/android-36/android.jar"
MINI, CIBLE = "26", "36"


def lancer(*commande):
    subprocess.run([str(c) for c in commande], check=True)


def outil(nom):
    return next(OUTILS.glob("jdk/*/bin")) / nom


def java(*commande):
    lancer(outil("java"), "-Xmx512m", *commande)


def compiler(sources, dossier, *options):
    dossier.mkdir(parents=True, exist_ok=True)
    lancer(outil("javac"), "-nowarn", "-encoding", "UTF-8", "-d", dossier, *options, *sources)


def tester(ici, paquet):
    """Contrôle les calculs sur l'ordinateur, sans téléphone."""
    compiler([ici / "src" / paquet.replace(".", "/") / "Calcul.java", *ici.glob("test/**/*.java")], ici / "sortie/test")
    java("-Dstdout.encoding=UTF-8", "-cp", ici / "sortie/test", paquet + ".TestCalcul")


def cle(dossier, nom, titre):
    """La clé qui signe l'application, créée une seule fois."""
    magasin, secret = dossier / f"{nom}.p12", dossier / "mot-de-passe.txt"
    if not magasin.exists():
        dossier.mkdir(parents=True, exist_ok=True)
        secret.write_text(secrets.token_urlsafe(24), "ascii")
        lancer(outil("keytool"), "-genkeypair", "-keystore", magasin, "-storetype", "PKCS12", "-storepass:file", secret, "-alias", nom,
               "-keyalg", "RSA", "-keysize", "3072", "-validity", "12000", "-dname", f"CN={titre}")
    return magasin, secret


def construire(ici, nom, titre, version, remplir, essai=False):
    """Rend le chemin de l'application signée. `remplir(dossier)` y pose les pages. `essai` : version de contrôle, avec une clé jetable."""
    sortie = ici / "sortie"
    shutil.rmtree(sortie, ignore_errors=True)
    pages, brut, pret = sortie / "pages", sortie / "brut.apk", sortie / f"{nom}.apk"
    pages.mkdir(parents=True)
    remplir(pages)
    lancer(KIT / "aapt2", "compile", "--dir", ici / "res", "-o", sortie / "res.zip")
    lancer(KIT / "aapt2", "link", "-o", brut, "-I", JAR, "--manifest", ici / "AndroidManifest.xml", "-A", pages, "--java", sortie / "gen", *(["--debug-mode"] if essai else []),
           "--min-sdk-version", MINI, "--target-sdk-version", CIBLE, "--version-code", version, "--version-name", f"1.{version}", sortie / "res.zip")
    compiler([*ici.glob("src/**/*.java"), *sortie.glob("gen/**/*.java")], sortie / "classes", "-source", "8", "-target", "8", "-Xlint:-options",
             "-bootclasspath", os.pathsep.join(map(str, (JAR, KIT / "core-lambda-stubs.jar"))))
    java("-cp", KIT / "lib/d8.jar", "com.android.tools.r8.D8", "--release", "--min-api", MINI, "--lib", JAR, "--output", sortie, *sortie.glob("classes/**/*.class"))
    with zipfile.ZipFile(brut, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(sortie / "classes.dex", "classes.dex")
    magasin, secret = cle(sortie / "cle" if essai else ici / "cle", nom, titre)
    lancer(KIT / "zipalign", "-f", "4", brut, pret)
    java("-jar", KIT / "lib/apksigner.jar", "sign", "--ks", magasin, "--ks-pass", f"file:{secret}", "--v4-signing-enabled", "false", pret)
    java("-jar", KIT / "lib/apksigner.jar", "verify", "--min-sdk-version", MINI, pret)
    print(f"{titre}, version {version}{' de contrôle' if essai else ''} : {pret.stat().st_size / 1024:.0f} Ko")
    return pret
