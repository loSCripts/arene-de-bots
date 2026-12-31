"""Fabrique la sonnerie et les petits sons de Fanal, par calcul : aucun son emprunté. Usage : python fanal/android/sons.py"""
import math
import wave
from pathlib import Path

import numpy as np

ICI, HZ = Path(__file__).resolve().parent / "res" / "raw", 24000
NOTE = {n: i for i, n in enumerate(["do", "do#", "ré", "ré#", "mi", "fa", "fa#", "sol", "sol#", "la", "la#", "si"])}


def hauteur(nom):
    """« la4 » vaut 440 Hz."""
    return 440 * 2 ** ((NOTE[nom[:-1]] + 12 * int(nom[-1]) - NOTE["la"] - 48) / 12)


def lame(f, duree, fin=5.0):
    """Une lame de bois et de métal frappée doucement : le son de base, et des harmoniques qui s'éteignent vite."""
    t = np.arange(int(HZ * duree)) / HZ
    attaque = np.minimum(1, t / 0.004)
    return attaque * sum(a * np.sin(math.tau * f * r * t) * np.exp(-t * fin * v) for r, a, v in ((1, 1, 1), (2, 0.28, 1.6), (3.98, 0.3, 4), (9.1, 0.07, 9)))


def poser(piste, son, debut, force=1.0):
    i = int(debut * HZ)
    n = min(len(son), len(piste) - i)
    piste[i:i + n] += force * son[:n]


def echo(piste, ecart=0.19, force=0.3, fois=3, boucle=False):
    e, sortie = int(ecart * HZ), piste.copy()
    for k in range(1, fois + 1):
        d = np.roll(piste, e * k)
        if not boucle:
            d[:e * k] = 0
        sortie += d * force ** k
    return sortie


def ecrire(nom, piste, niveau):
    x = np.tanh(piste / np.max(np.abs(piste)) * 1.25)  # un peu plus dense, sans saturer
    x = (x / np.max(np.abs(x)) * niveau * 32767).astype("<i2")
    ICI.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ICI / f"{nom}.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(HZ), w.writeframes(x.tobytes())
    print(f"{nom}.wav : {len(x) / HZ:.2f} s, {len(x) * 2 / 1024:.0f} Ko")


def sonnerie():
    """Deux phrases qui montent, comme une lumière qui s'allume, puis un silence. Elle tourne en boucle sans accroc."""
    pas, piste = 0.15, np.zeros(int(HZ * 4.8))
    for depart, notes in ((0, ["ré5", "la5", "ré6", "fa#6", "mi6", "la5", "ré6", None]), (8, ["si4", "fa#5", "si5", "ré6", "do#6", "fa#5", "la5", None]), (16, ["sol5", "ré6", "sol6", None, "fa#6", None, "ré6", None])):
        for k, n in enumerate(notes):
            if n:
                poser(piste, lame(hauteur(n), 1.1, 5.5), (depart + k) * pas, 1 if k % 4 == 0 else 0.8)
        poser(piste, lame(hauteur({0: "ré4", 8: "si3", 16: "sol4"}[depart]), 1.4, 3), depart * pas, 0.5)
    ecrire("sonnerie", echo(piste, 0.225, 0.28, 3, boucle=True), 0.95)


def gong():
    t = np.arange(int(HZ * 2.6)) / HZ
    f = 196
    piste = np.minimum(1, t / 0.006) * sum(a * np.sin(math.tau * f * r * t + r) * np.exp(-t * v) for r, a, v in ((1, 1, 1.5), (2.01, 0.6, 2), (2.74, 0.45, 2.6), (3.76, 0.3, 3.4), (5.4, 0.18, 5)))
    piste *= np.minimum(1, (t[-1] - t) / 0.2)
    ecrire("gong", piste, 0.8)


def bravo():
    piste = np.zeros(int(HZ * 1.7))
    for k, n in enumerate(["ré5", "fa#5", "la5", "ré6"]):
        poser(piste, lame(hauteur(n), 1.2, 4), k * 0.1, 0.9)
    for n in ("fa#5", "la5", "ré6", "fa#6"):
        poser(piste, lame(hauteur(n), 1.2, 3.4), 0.46, 0.6)
    ecrire("bravo", echo(piste), 0.8)


def signal():
    piste = np.zeros(int(HZ * 0.7))
    poser(piste, lame(hauteur("la5"), 0.5, 9), 0)
    poser(piste, lame(hauteur("ré6"), 0.5, 9), 0.13)
    ecrire("signal", piste, 0.7)


if __name__ == "__main__":
    sonnerie(), gong(), bravo(), signal()
