"""L'atelier : l'IA modifie les écrans de Fanal à ta demande, dans une copie. Rien n'en sort sans avoir été essayé dans un vrai navigateur."""
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

PUBLIC = os.environ.get("FANAL_PUBLIC", "https://github.com/loSCripts/arene-de-bots")  # le code de Fanal, sans aucune donnée
MODELE, OUTILS = ("claude-opus-5-6", "medium"), ("Read", "Edit", "Write", "Glob", "Grep")
NOM = re.compile(r"[a-z]+\.(html|css|js)")
ROUTES = ("accueil", "argent", "blocs", "journal", "reglages", "ia", "capsule")
INTOUCHABLES = {"app.js": "Pont.tel.pret();", "ia.js": 'tel.ecrans("avant")', "index.html": "Content-Security-Policy"}  # ce qui permet de démarrer, et de revenir en arrière

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["possible", "texte", "routes"], "properties": {
    "possible": {"type": "boolean"}, "texte": {"type": "string"}, "routes": {"type": "array", "items": {"type": "string"}}}}

CONSIGNES = """Tu modifies Fanal, une application Android en français qui appelle son propriétaire chaque jour, suit ses objectifs, ses projets et son argent. Le propriétaire n'est pas développeur : il décrit ce qu'il veut, tu le réalises entièrement.

Les écrans sont dans `ecrans/` : HTML, CSS et JavaScript, sans bibliothèque et sans Internet, affichés dans une WebView.
- `noyau.js` : les données (`neuf` décrit tout ce qui est enregistré, `reparer` complète les anciennes données), les dates, l'argent, les commandes vocales, les actions. `blocs.js` : les blocs des appels, façon Scratch.
- `pont.js` : le lien avec le téléphone. Ses méthodes sont fixes : tu ne peux pas en inventer. `outils.js` : les éléments d'interface à réutiliser (el, bouton, rond, feuille, bulle, champ, section…).
- `app.js` : les écrans et les réglages. `appel.js` : l'écran d'appel. `editeur.js` : l'éditeur de blocs. `recit.js` : la capsule de l'année. `ia.js` : l'échange avec toi. `app.css` : les styles.

Règles :
- Fais ce qui est demandé, tout ce qui est demandé, et rien d'autre. Lis d'abord les fichiers concernés, puis garde leur façon d'écrire.
- Fond noir avec de petits éclats bleus, jamais de blanc ni de bleu nuit en fond. Gains en vert, pertes en rouge. Texte bien lisible, boutons d'au moins 44 px, écran de téléphone de 360 à 430 px de large.
- Français simple, tutoiement, pas d'émoji.
- Une nouvelle donnée enregistrée s'ajoute dans `neuf`, avec une valeur de départ. Ne perds jamais une donnée existante.
- N'ajoute aucune adresse Internet. Un nouveau fichier porte un nom en minuscules sans chiffre, en .js ou .css, et se charge dans `index.html`.
- Ne touche pas à la ligne Content-Security-Policy, à `Pont.tel.pret()`, ni à ce qui permet de demander une modification ou de revenir aux écrans d'avant.
- `tests/` contient des contrôles lancés après toi. N'en change un que si la demande le rend faux.

Réponds avec : possible (false si l'application ne peut pas le faire, sans avoir rien modifié), texte (une ou deux phrases pour le propriétaire : ce qui a changé et où le trouver, ou pourquoi ce n'est pas possible), routes (les écrans où ça se voit, parmi accueil, argent, blocs, journal, reglages, ia, capsule, appel)."""

ESPION = """/* Contrôle automatique : parcourt les écrans, passe un appel, et note tout ce qui casse. Jamais envoyé au téléphone. */
(() => {
  const maux = [], noter = (t) => maux.length < 25 && maux.push(String(t).slice(0, 300)), attendre = (ms) => new Promise((ok) => setTimeout(ok, ms)), avant = console.error;
  addEventListener("error", (e) => noter(e.message ? `${e.message} (${(e.filename || "").split("/").pop()}, ligne ${e.lineno})` : `Fichier introuvable : ${e.target?.src || e.target?.href}`), true);
  addEventListener("unhandledrejection", (e) => noter(e.reason?.stack || JSON.stringify(e.reason)));
  console.error = (...x) => { noter(x.join(" ")); avant(...x); };
  /* Un élément qui sort de l'écran par la droite, sauf dans une zone qui défile ou qui coupe exprès. */
  const coupe = (x) => { for (let p = x.parentElement; p && p.id !== "ecran" && p !== document.body; p = p.parentElement) if (getComputedStyle(p).overflowX !== "visible") return true; return false; };
  const etroit = (ou) => { const x = [...document.querySelectorAll("#ecran *:not(svg *)")].find((x) => { const c = x.getBoundingClientRect(); return c.width && c.right > innerWidth + 2 && !coupe(x); }); if (x) noter(`${ou} dépasse sur le côté : <${x.tagName.toLowerCase()} class="${x.getAttribute("class") || ""}"> va jusqu'à ${Math.round(x.getBoundingClientRect().right)} px, l'écran s'arrête à ${innerWidth} px`); };
  addEventListener("load", async () => {
    await attendre(3500);
    if (new URLSearchParams(location.search).get("demo") === "vide") { if (!document.querySelector(".bienvenue")) noter("Le premier lancement ne montre pas l'accueil de bienvenue"); }
    else {
      for (const r of ROUTES) { location.hash = "#/" + r; await attendre(700); const t = document.querySelector("#ecran")?.innerText || ""; if (t.trim().length < 20) noter(`L'écran « ${r} » est vide`); if (/\\[object |undefined|\\bNaN\\b/.test(t)) noter(`L'écran « ${r} » affiche du texte technique : ${t.match(/.{0,40}(\\[object |undefined|\\bNaN\\b).{0,40}/)[0]}`); etroit(`L'écran « ${r} »`); }
      location.hash = "#/accueil"; await attendre(500);
      try {
        Appel.commencer(S.programmes[0]); await attendre(300); if (!Appel.enCours()) noter("L'appel ne démarre pas");
        for (let i = 0; i < 400 && Appel.enCours(); i++) { await attendre(250); (document.querySelector("#appel .oui") || document.querySelector("#appel .appel-choix button") || document.querySelector("#appel .passer"))?.click(); }
        if (Appel.enCours()) noter("L'appel ne se termine jamais");
      } catch (e) { noter(`Pendant l'appel : ${e.stack || e}`); }
    }
    parent.document.documentElement.dataset.controle = JSON.stringify(maux); parent.document.documentElement.dataset.duree = Math.round(performance.now());
  });
})();
"""


def commande(*mots, **o):
    return subprocess.run([str(m) for m in mots], capture_output=True, encoding="utf-8", errors="replace", **o)


def chrome():
    for c in (os.environ.get("FANAL_CHROME"), shutil.which("google-chrome"), shutil.which("chromium"), "C:/Program Files/Google/Chrome/Application/chrome.exe"):
        if c and Path(c).exists():
            return c
    raise RuntimeError("aucun navigateur pour essayer les écrans")


def navigateur(ecrans, faire):
    """Sert les écrans en local, dans un cadre à la taille d'un téléphone, et rend `faire(adresse)`."""
    class Service(BaseHTTPRequestHandler):
        def do_GET(self):
            nom, _, question = self.path.lstrip("/").partition("?")
            types = {"js": "text/javascript", "css": "text/css", "html": "text/html"}
            if nom == "cadre.html":  # une page qui montre un ou plusieurs téléphones côte à côte
                corps = '<!DOCTYPE html><body style="margin:0;display:flex;gap:8px;background:#444">' + "".join(f'<iframe src="/?demo={html.escape(x)}" style="width:412px;height:915px;border:0;flex:none"></iframe>' for x in unquote(question).split("|"))
            elif nom == "espion.js":
                corps = ESPION.replace("ROUTES", json.dumps(ROUTES))
            elif not nom or NOM.fullmatch(nom):
                f = ecrans / (nom or "index.html")
                if not f.exists():
                    return self.send_error(404)
                corps = f.read_text("utf-8")
                if not nom and "espion" in question:
                    corps = corps.replace("<body>", '<body><script src="espion.js"></script>', 1)
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", types.get(nom.rpartition(".")[2], "text/html") + "; charset=utf-8")
            self.end_headers()
            self.wfile.write(corps.encode())

        def log_message(self, *x):
            pass

    service = ThreadingHTTPServer(("127.0.0.1", 0), Service)
    threading.Thread(target=service.serve_forever, daemon=True).start()
    try:
        return faire(f"http://127.0.0.1:{service.server_port}")
    finally:
        service.shutdown()


def ouvrir(adresse, *options, delai=90):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profil:
        return commande(chrome(), "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--hide-scrollbars", "--mute-audio", f"--user-data-dir={profil}", *options, adresse, timeout=delai).stdout


def essayer(ecrans):
    """Parcourt tous les écrans, passe un appel entier, et joue le premier lancement. Rend ce qui ne va pas."""
    def visite(adresse):
        m = re.search(r'data-controle="([^"]*)"', ouvrir(adresse, "--window-size=800,915", "--virtual-time-budget=130000", "--dump-dom"))
        return json.loads(html.unescape(m[1])) if m else ["Les écrans ne démarrent pas : aucune réponse du contrôle"]

    def faire(adresse):
        with ThreadPoolExecutor(2) as deux:
            return [x for l in deux.map(visite, (f"{adresse}/cadre.html?1&espion", f"{adresse}/cadre.html?vide&espion")) for x in l]
    return navigateur(ecrans, faire)


def photographier(ecrans, routes, image):
    """Une seule image avec, côte à côte, les écrans où le changement se voit."""
    r = [x for x in dict.fromkeys(routes) if re.fullmatch(r"[a-z]{1,20}", x)][:4] or ["accueil"]
    navigateur(ecrans, lambda a: ouvrir(f"{a}/cadre.html?" + "|".join(f"1#/{'accueil' if x == 'appel' else x}" for x in r).replace("#", "%23"), f"--window-size={420 * len(r)},915", "--virtual-time-budget=9000", f"--screenshot={image}"))
    return image.exists()


def controler(ecrans, tests, officiels):
    """Tout ce qui doit être vrai avant d'envoyer des écrans au téléphone. Rend la liste de ce qui ne va pas."""
    fichiers, maux = [f for f in sorted(ecrans.iterdir())], []
    for f in fichiers:
        if not f.is_file() or not NOM.fullmatch(f.name):
            maux.append(f"{f.name} : ce nom n'est pas accepté par le téléphone")
        elif re.search(r"^(<{7}|>{7}) ", f.read_text("utf-8"), re.M):
            maux.append(f"{f.name} : il reste des marques de fusion")
        elif f.suffix == ".js" and (r := commande("node", "--check", f)).returncode:
            maux.append(f"{f.name} : {r.stderr.strip()[:500]}")
    if sum(f.stat().st_size for f in fichiers) > 3_000_000:
        maux.append("les écrans sont devenus trop lourds")
    for nom, bout in INTOUCHABLES.items():
        ligne = next(x for x in (officiels / nom).read_text("utf-8").splitlines() if bout in x) if nom == "index.html" else bout
        if not (ecrans / nom).exists() or ligne not in (ecrans / nom).read_text("utf-8"):
            maux.append(f"{nom} : « {ligne.strip()[:120]} » doit rester")
    if maux:
        return maux
    r = commande("node", "--test", "--test-reporter=tap", *sorted(tests.glob("*.test.mjs")), cwd=tests)
    if r.returncode:
        maux += ["les contrôles de `tests/` échouent :\n" + "\n".join(x for x in r.stdout.splitlines() if re.search(r"not ok|error:|expected|actual|at .*mjs", x))[:2500]]
    return maux + essayer(ecrans)


def reunir(perso, base, neufs, ou):
    """Garde les modifications déjà faites pour toi par-dessus la dernière version officielle. Rend les fichiers où les deux se gênent."""
    genes = []
    for nom in sorted({f.name for d in (perso, neufs) for f in d.iterdir() if NOM.fullmatch(f.name)}):
        p, b, n = perso / nom, base / nom, neufs / nom
        if p.exists() and n.exists() and b.exists():
            r = subprocess.run(["git", "merge-file", "-p", "-L", "écrans modifiés", "-L", "avant", "-L", "nouvelle version", str(p), str(b), str(n)], capture_output=True)
            (ou / nom).write_bytes(r.stdout)
            if r.returncode:
                genes.append(nom)
        elif p.exists() or not b.exists():  # créé pour toi, ou nouveau dans la version officielle
            shutil.copy(p if p.exists() else n, ou / nom)
    return genes


def liste(dossier):
    f = {x.name: hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(dossier.iterdir()) if NOM.fullmatch(x.name)}
    return {"version": hashlib.sha256("".join(f.values()).encode()).hexdigest()[:16], "t": int(time.time() * 1000), "fichiers": f}


def en_place(sortie, version, t):
    """Les écrans déjà modifiés dont il faut repartir : ceux du téléphone, ou plus récents que sa demande. None : les officiels."""
    for d in (sortie, sortie / "passe"):
        f = d / "ecrans/interface.json"
        if f.exists() and ((i := json.loads(f.read_text("utf-8")))["version"] == version or (d == sortie and i["t"] > t)):
            return d
    return None


def modifier(demande, sortie, version, t, Claude):
    """Réalise la demande. Rend (fichiers à envoyer, texte), ou (None, explication) si ce n'est pas possible."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as racine:
        racine = Path(racine).resolve()  # sous Windows, un nom de dossier raccourci ferait refuser les fichiers à Claude
        atelier = racine / "atelier"
        r = commande("git", "clone", "-q", "--depth=1", "-c", "core.autocrlf=false", PUBLIC, racine / "public")
        if r.returncode:
            raise RuntimeError("le code de Fanal est introuvable : " + r.stderr[:200])
        neufs, ecrans, tests, avant = racine / "public/fanal/ecrans", atelier / "ecrans", atelier / "tests", en_place(sortie, version, t)
        ecrans.mkdir(parents=True)
        shutil.copytree(racine / "public/fanal/tests", tests)
        genes = reunir(avant / "ecrans", avant / "base", neufs, ecrans) if avant else reunir(neufs, neufs, neufs, ecrans)
        texte = f"Demande du propriétaire : « {demande} »"
        if genes:
            texte += f"\n\nLes écrans déjà modifiés pour lui et la nouvelle version officielle se gênent dans {', '.join(genes)} : règle d'abord les marques de fusion (<<<<<<<, =======, >>>>>>>) en gardant les deux."
        c, vu, maux = Claude(CONSIGNES, SCHEMA, MODELE, atelier, OUTILS), False, []
        try:
            for _ in range(5):
                r = c.dire(texte, 900)
                if not r["possible"]:
                    return None, r["texte"]
                maux = controler(ecrans, tests, neufs)
                print("Atelier :", maux or "tout marche", flush=True)
                if maux:
                    texte = "Les contrôles automatiques trouvent ceci :\n- " + "\n- ".join(maux) + "\n\nCorrige, puis réponds de nouveau au format demandé."
                elif vu or not photographier(ecrans, r["routes"], atelier / "apercu.png"):
                    break
                else:
                    vu, texte = True, "Tout marche. Regarde maintenant le résultat avec Read : `apercu.png` (données d'exemple). Si quelque chose est mal placé, coupé, illisible ou ne répond pas à la demande, corrige. Puis réponds de nouveau au format demandé."
        finally:
            c.fermer()
        if maux:
            raise RuntimeError("la modification ne passe pas les contrôles : " + " ; ".join(maux)[:200])
        i = liste(ecrans)
        fichiers = {f"ecrans/{n}": (ecrans / n).read_text("utf-8") for n in i["fichiers"]} | {f"base/{f.name}": f.read_text("utf-8") for f in neufs.iterdir() if NOM.fullmatch(f.name)}
        if (sortie / "ecrans/interface.json").exists():  # gardés au cas où tu reviendrais aux écrans d'avant
            fichiers |= {f"passe/{d}/{f.name}": f.read_text("utf-8") for d in ("ecrans", "base") for f in (sortie / d).iterdir()}
        return {**fichiers, "ecrans/interface.json": json.dumps(i)}, r["texte"]
