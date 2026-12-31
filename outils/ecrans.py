"""La liste des écrans d'une application et leur empreinte : le téléphone s'en sert pour se mettre à jour sans réinstaller."""
import hashlib


def liste(dossier, sauf=()):
    fichiers = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(dossier.iterdir()) if f.suffix in (".html", ".css", ".js") and f.name not in sauf}
    return {"version": hashlib.sha256("".join(fichiers.values()).encode()).hexdigest()[:16], "fichiers": fichiers}
