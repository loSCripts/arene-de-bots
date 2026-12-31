"""Dessine les logos d'Étrave et de Fanal. Tout est calculé : mêmes angles, mêmes épaisseurs, que des lignes droites.

Usage : python marque/dessiner.py <dossier de sortie>
"""
import math
import sys
from pathlib import Path

NOIR, BLEU = "#000000", "#2f6bff"
PENTE = 1 / math.tan(math.radians(60))  # l'angle de la maison : 60 degrés


def d(points):
    """Un contour fermé, coordonnées arrondies au centième."""
    n = lambda v: f"{round(v, 2) + 0:g}"
    return "M" + " L".join(f"{n(x)} {n(y)}" for x, y in points) + " Z"


def svg(formes, titre, large=256, haut=256):
    corps = "\n".join(f'  <path fill="{c}" fill-rule="evenodd" d="{" ".join(d(p) for p in l)}"/>' for c, l in formes if l)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {large:g} {haut:g}" width="{large:g}" height="{haut:g}" role="img" aria-labelledby="t">\n  <title id="t">{titre}</title>\n{corps}\n</svg>\n'


def bouger(formes, dx=0, dy=0, k=1):
    return [[(x * k + dx, y * k + dy) for x, y in p] for p in formes]


# ---------- Les symboles ----------

def etrave(fut=50, barre=38, jour=16, bas=106, haut_e=88, accent=(18, 44)):
    """Le É est une coque : ses trois barres s'arrêtent sur une même oblique, l'étrave. L'accent est l'éclat qui en saute."""
    bas_y = haut_e + 3 * barre + 2 * jour
    x0 = (256 - bas - (bas_y - accent[0]) * PENTE) / 2
    proue = lambda y: x0 + bas + (bas_y - y) * PENTE
    y1, y2 = haut_e + barre, haut_e + barre + jour
    y3, y4 = y2 + barre, y2 + barre + jour
    e = [(x0, haut_e), (proue(haut_e), haut_e), (proue(y1), y1), (x0 + fut, y1), (x0 + fut, y2), (proue(y2), y2), (proue(y3), y3), (x0 + fut, y3), (x0 + fut, y4), (proue(y4), y4), (proue(bas_y), bas_y), (x0, bas_y)]
    a, large, b = accent[0], accent[1], haut_e - jour
    return [e], [[(proue(a) - large, a), (proue(a), a), (proue(b), b), (proue(b) - large, b)]]


def couper(forme, a, b):
    """Garde la partie d'une forme convexe à gauche de la droite qui va de a vers b."""
    cote = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    garde = []
    for p, q in zip(forme, forme[1:] + forme[:1]):
        u, v = cote(p), cote(q)
        if u <= 0:
            garde.append(p)
        if u * v < 0:
            garde.append((p[0] + (q[0] - p[0]) * u / (u - v), p[1] + (q[1] - p[1]) * u / (u - v)))
    return garde


def disque():
    """Une pièce fendue : le vide, large en bas et pointu en haut, est la lame."""
    r, c = 112, 128
    rond = [(c + r * math.cos(math.tau * i / 180), c + r * math.sin(math.tau * i / 180)) for i in range(180)]
    pointe, bas = (226, 10), 250
    x = pointe[0] - (bas - pointe[1]) * PENTE
    return [couper(rond, (x - 14, bas), pointe)], [couper(rond, pointe, (x + 34, bas))]


def lanterne(anse=True):
    """Un fanal : l'anse, le toit, la flamme, le socle. Le verre, de chaque côté, est aussi l'onde d'un appel."""
    m = lambda l: [[(256 - x, y) for x, y in reversed(p)] for p in l]
    c = 140 if anse else 128  # le centre de la flamme
    toit = [(128 - 40, c - 92), (128 + 40, c - 92), (128 + 40 + 32 * PENTE, c - 60), (128 - 40 - 32 * PENTE, c - 60)]
    socle = [(x, 2 * c - y) for x, y in reversed(toit)]
    flamme = [(128, c - 44), (128 + 44 * PENTE, c), (128, c + 44), (128 - 44 * PENTE, c)]
    x, demi, e = 34, 42, 24  # le verre : une pointe tournée vers l'extérieur
    verre = [(x, c), (x + demi * PENTE, c - demi), (x + demi * PENTE + e, c - demi), (x + e, c), (x + demi * PENTE + e, c + demi), (x + demi * PENTE, c + demi)]
    h0, h1, k = 12, 36, 14  # l'anse
    l0, l1 = 18, 18 + (h1 - h0) * PENTE  # demi-largeurs en haut et en bas
    i0, i1 = l1 - 17 - (h1 - h0 - k) * PENTE, l1 - 17
    poignee = [(128 - l0, h0), (128 + l0, h0), (128 + l1, h1), (128 + i1, h1), (128 + i0, h0 + k), (128 - i0, h0 + k), (128 - i1, h1), (128 - l1, h1)]
    return [*([poignee] if anse else []), toit, socle, verre, *m([verre])], [flamme]


def phare():
    """Trois tranches : le toit, la lumière, le socle, et deux rayons."""
    toit = [(82, 40), (174, 40), (174 + 40 * PENTE, 80), (82 - 40 * PENTE, 80)]
    lumiere = [(92, 98), (164, 98), (164, 158), (92, 158)]
    socle = [(82 - 0, 176), (174, 176), (174 + 40 * PENTE, 216), (82 - 40 * PENTE, 216)]
    rayon = [(74, 112), (74, 144), (18, 166), (18, 90)]
    return [toit, socle, rayon, [(256 - x, y) for x, y in reversed(rayon)]], [lumiere]


def potence(fut=50, barre=38, jour=16):
    """Le F de Fanal, frère du É : la barre du milieu est la flamme."""
    x0, y0, bas_y = 46, 28, 228
    proue = lambda y, l: x0 + l - (y - y0) * PENTE
    f = [(x0, y0), (proue(y0, 188), y0), (proue(y0 + barre + 6, 188), y0 + barre + 6), (x0 + fut, y0 + barre + 6), (x0 + fut, bas_y), (x0, bas_y)]
    y1 = y0 + barre + 6 + jour + 4; y2 = y1 + 48
    return [f], [[(x0 + fut + jour + 28, y1), (proue(y1, 188), y1), (proue(y2, 188), y2), (x0 + fut + jour, y2)]]


# ---------- Les lettres ----------

class Lettres:
    """Un alphabet réduit, en lignes droites : hauteur h, montant w, barre b, bouts coupés à 60 degrés."""

    def __init__(self, h=120, w=26, b=23, angle=70):
        self.h, self.w, self.b, self.p = h, w, b, 1 / math.tan(math.radians(angle))
        self.c = b * PENTE  # le décalage d'une coupe sur l'épaisseur d'une barre

    def E(self, l=88):
        h, w, b, c = self.h, self.w, self.b, self.c
        m = (h - b) / 2
        return [[(0, 0), (l, 0), (l - c, b), (w, b), (w, m), (l - 6, m), (l - 6 - c, m + b), (w, m + b), (w, h - b), (l, h - b), (l - c, h), (0, h)]], l

    def F(self, l=86):
        h, w, b, c = self.h, self.w, self.b, self.c
        m = (h - b) / 2 + 3
        return [[(0, 0), (l, 0), (l - c, b), (w, b), (w, m), (l - 8, m), (l - 8 - c, m + b), (w, m + b), (w, h), (0, h)]], l

    def L(self, l=82):
        h, w, b, c = self.h, self.w, self.b, self.c
        return [[(0, 0), (w, 0), (w, h - b), (l, h - b), (l - c, h), (0, h)]], l

    def T(self, l=100):
        h, w, b, c = self.h, self.w, self.b, self.c
        g = (l - w) / 2
        return [[(c, 0), (l, 0), (l - c, b), (g + w, b), (g + w, h), (g, h), (g, b), (0, b)]], l

    def R(self, l=94):
        h, w, b = self.h, self.w, self.b
        t, k, s = h * 0.62, 20, 9  # bas de la boucle, coins coupés dehors et dedans
        jambe = l - k + 2 + (h - t + 1) * PENTE  # la jambe suit l'angle de la maison
        corps = [(0, 0), (l - k, 0), (l, k), (l, t - k), (l - k + 2, t - 1), (jambe, h), (jambe - w * 1.18, h), (jambe - w * 1.18 - (h - t) * PENTE, t), (w, t), (w, h), (0, h)]
        trou = [(w, b), (l - w - s, b), (l - w, b + s), (l - w, t - b - s), (l - w - s, t - b), (w, t - b)]
        return [corps, trou], jambe

    def A(self, plein=False):
        h, w, p = self.h, self.w, self.p
        t, large = w / math.sin(math.atan(1 / p)), 2 * h * p + w
        g, dr = lambda y: t + (h - y) * p, lambda y: large - t - (h - y) * p
        y1 = h * 0.60; y2 = y1 + self.b * 0.9
        sommet = h - (h + (w - 2 * t) / (2 * p))
        if plein:
            return [[(0, h), (h * p, 0), (h * p + w, 0), (large, h), (large - t, h), (large / 2, sommet), (t, h)]], large
        return [[(0, h), (h * p, 0), (h * p + w, 0), (large, h), (large - t, h), (dr(y2), y2), (g(y2), y2), (t, h)], [(large / 2, sommet), (dr(y1), y1), (g(y1), y1)]], large

    def V(self):
        f, l = self.A(True)
        return [[(x, self.h - y) for x, y in reversed(f[0])]], l

    def N(self, l=98):
        h, w = self.h, self.w
        k = w * 1.12
        return [[(0, 0), (k, 0), (l - w, h * 0.62), (l - w, 0), (l, 0), (l, h), (l - k, h), (w, h * 0.38), (w, h), (0, h)]], l

    def mot(self, texte, jeu=17, serre=None):
        """Pose les lettres. `serre` rapproche les paires qui laissent un trou."""
        x, formes, accent = 0, [], []
        serre = serre or {}
        for i, c in enumerate(texte):
            f, l = getattr(self, {"É": "E"}.get(c, c))()
            if c == "É":
                a, e = self.h * 0.27, self.w * 1.15
                accent = [[(x + l - 12 - e - a * PENTE + a * PENTE, -a - 12), (x + l - 12 + 0, -a - 12), (x + l - 12 - a * PENTE, -12), (x + l - 12 - e - a * PENTE, -12)]]
            formes += bouger(f, x)
            x += l + jeu + serre.get(texte[i:i + 2], 0)
        return formes, accent, x - jeu


SERRE = {"RA": -7, "AV": -31, "VE": -6, "TR": 0, "FA": -20, "AN": -7, "NA": -7, "AL": -7, "ÉT": -5}


def cote_a_cote(symbole, texte, titre, h=104, y=88, ecart=36):
    """Le symbole suivi du nom."""
    corps, eclat = symbole
    x = max(px for p in corps + eclat for px, _ in p) + ecart
    lettres = Lettres(h, h * 0.2, h * 0.178)
    f, a, l = lettres.mot(texte, h * 0.15, {k: v * h / 120 for k, v in SERRE.items()})
    return svg([(NOIR, corps + bouger(f, x, y)), (BLEU, eclat + bouger(a, x, y))], titre, round(x + l + 20), 256)


# ---------- Les fichiers ----------

CLAIR = "#f5f6f8"
SYMBOLES = {"etrave": etrave, "fanal": lanterne}


def image(symbole, cote, part, rayon=0.0, fond="#000000", encre=CLAIR, monte=0.0):
    """Une icône en PNG : le symbole occupe `part` du carré, centré sur sa masse."""
    from PIL import Image, ImageDraw
    n = 4 * cote
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); dessin = ImageDraw.Draw(im)
    if fond:
        dessin.rounded_rectangle((0, 0, n - 1, n - 1), rayon * n, fill=fond)
    corps, eclat = symbole
    xs = [x for p in corps + eclat for x, _ in p]; ys = [y for p in corps + eclat for _, y in p]
    k = part * n / max(max(xs) - min(xs), max(ys) - min(ys))
    ox, oy = n / 2 - k * (max(xs) + min(xs)) / 2, n / 2 - k * (max(ys) + min(ys)) / 2 - monte * n
    for formes, couleur in ((corps, encre), (eclat, BLEU)):
        for p in formes:
            dessin.polygon([(x * k + ox, y * k + oy) for x, y in p], fill=couleur)
    return im.resize((cote, cote), Image.LANCZOS)


def android(symbole, dp=108, part=0.47, mono=False):
    """Le symbole au format des dessins d'Android."""
    corps, eclat = symbole
    xs = [x for p in corps + eclat for x, _ in p]; ys = [y for p in corps + eclat for _, y in p]
    k = part * dp / max(max(xs) - min(xs), max(ys) - min(ys))
    ox, oy = dp / 2 - k * (max(xs) + min(xs)) / 2, dp / 2 - k * (max(ys) + min(ys)) / 2
    trait = lambda c, l: f'    <path android:fillColor="{c}" android:pathData="{" ".join(d(p) for p in bouger(l, ox, oy, k))}" />'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="{dp}dp" android:height="{dp}dp" android:viewportWidth="{dp}" android:viewportHeight="{dp}">
{trait(CLAIR if not mono else "#ffffff", corps)}
{trait(BLEU if not mono else "#ffffff", eclat)}
</vector>
'''


def tranches():
    """Le É coupé en trois lames, pour l'animation d'ouverture. Elles se chevauchent un peu : aucun joint visible."""
    (e,), eclat = etrave()
    x0, fut = e[0][0], e[3][0] - e[0][0]
    y0, y1, y2, y3, y4, y5 = e[0][1], e[2][1], e[4][1], e[6][1], e[8][1], e[10][1]
    return [[(x0, y0), e[1], e[2], (x0 + fut, y1), (x0 + fut, y2 + 5), (x0, y2 + 5)], [(x0, y2), e[5], e[6], (x0 + fut, y3), (x0 + fut, y4 + 5), (x0, y4 + 5)], [(x0, y4), e[9], e[10], (x0, y5)]], eclat


def nom(texte):
    """Chaque lettre à part, pour les faire apparaître l'une après l'autre."""
    lettres, l = Lettres(120, 24, 21.4), []
    for i in range(1, len(texte) + 1):
        f, a, large = lettres.mot(texte[:i], 18, SERRE)
        l.append(f[sum(len(x) for x in l):] if not l else f[deja:]); deja = len(f)
    return l, a, large


def ecrans(cle, texte):
    """Les tracés dont l'application se sert, en JavaScript."""
    import json
    lettres, accent, large = nom(texte)
    chemin = lambda l: " ".join(d(p) for p in l)
    corps, eclat = SYMBOLES[cle]()
    morceaux = [d(p) for p in (tranches()[0] if cle == "etrave" else corps)]
    lettres = [chemin(l) for l in lettres]
    if accent:
        lettres[0] += " " + chemin(accent)
    return json.dumps({"genre": cle, "corps": morceaux, "eclat": chemin(eclat), "lettres": lettres, "large": round(large, 1)}, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    sortie = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    sortie.mkdir(parents=True, exist_ok=True)
    ecrire = lambda nom, texte: (sortie / f"{nom}.svg").write_text(texte, "utf-8", newline="\n")
    for cle, texte in (("etrave", "ÉTRAVE"), ("fanal", "FANAL")):
        s, titre = SYMBOLES[cle](), texte.capitalize()
        noir, long = svg([(NOIR, s[0]), (BLEU, s[1])], titre), cote_a_cote(s, texte, titre, 104, 128 if cle == "etrave" else 88)
        ecrire(f"{cle}-symbole-noir", noir); ecrire(f"{cle}-symbole-blanc", noir.replace(NOIR, CLAIR))
        ecrire(f"{cle}-complet-noir", long); ecrire(f"{cle}-complet-blanc", long.replace(NOIR, CLAIR))
    # Les pistes écartées, gardées pour comparer.
    pistes = sortie / "pistes"; pistes.mkdir(exist_ok=True)
    for cle, s, titre in (("etrave-b", disque(), "Étrave"), ("fanal-b", potence(), "Fanal"), ("fanal-c", phare(), "Fanal")):
        (pistes / f"{cle}.svg").write_text(svg([(CLAIR, s[0]), (BLEU, s[1])], titre), "utf-8", newline="\n")
    lettres = Lettres(120, 28, 25)
    f, accent, l = lettres.mot("ÉTRAVE", 18, {**SERRE, "AV": -2})
    xa, p = lettres.mot("ÉTRA", 18, SERRE)[2], lettres.p  # la lame passe entre le A et le V, deux lettres jumelles
    lame = [[(xa - 154 * p + 9, -34), (xa - 154 * p + 24, -34), (xa + 24 + 34 * p, 154), (xa + 9 + 34 * p, 154)]]
    (pistes / "etrave-c.svg").write_text(svg([(CLAIR, bouger(f + accent, 20, 84)), (BLEU, bouger(lame, 20, 84))], "Étrave", round(l + 40), 256), "utf-8", newline="\n")
    if len(sys.argv) > 1:
        sys.exit()
    # Tout ce dont les applications ont besoin : écrans, icônes du site et icônes d'Android.
    racine, modele = sortie.parent, (sortie / "ouverture.js").read_text("utf-8")
    for cle, texte, ecran, tel, part in (("etrave", "ÉTRAVE", racine / "appli", racine / "android", 0.5), ("fanal", "FANAL", racine / "fanal" / "ecrans", racine / "fanal" / "android", 0.53)):
        s = SYMBOLES[cle]()
        for dossier in (ecran / "icones", tel / "res" / "drawable"):
            dossier.mkdir(parents=True, exist_ok=True)
        (ecran / "ouverture.js").write_text(modele.replace("const LOGO = null;", f"const LOGO = {ecrans(cle, texte)};"), "utf-8", newline="\n")
        image(s, 192, part + 0.14, 0.22).save(ecran / "icones" / "icone-192.png", optimize=True)
        image(s, 512, part + 0.14, 0.22).save(ecran / "icones" / "icone-512.png", optimize=True)
        image(s, 512, part + 0.04).save(ecran / "icones" / "masque-512.png", optimize=True)
        image(s, 180, part + 0.1).convert("RGB").save(ecran / "icones" / "apple-180.png", optimize=True)
        (tel / "res" / "drawable" / "icone_dessin.xml").write_text(android(s, part=part), "utf-8", newline="\n")
        (tel / "res" / "drawable" / "icone_mono.xml").write_text(android(s, part=part, mono=True), "utf-8", newline="\n")
