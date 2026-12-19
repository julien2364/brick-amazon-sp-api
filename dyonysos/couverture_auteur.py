#!/usr/bin/env python3
"""Repeint le nom d'auteur d'une couverture de livre Le Fil Indépendant (image Odoo image_1920).

Pourquoi : le 19/12/2026, Julien a fixé l'auteur de tous les livres au nom de plume « Raul Jensen ».
Le gabarit d'origine des couvertures (octobre 2026) n'est pas versionné : on ne touche donc qu'à la
zone du nom, le reste de l'image reste identique au pixel près.

Méthode : dans la boîte du nom d'origine (relevée par OCR tesseract), les pixels nettement plus clairs
que le fond forment le texte ; ils sont effacés par interpolation horizontale avec le fond voisin
(ce qui garde le grain d'une photo sous un bandeau sombre), puis le nouveau nom est écrit sur la même
ligne de base, au même corps (hauteur de capitale mesurée : 16 px pour 950 px de haut), dans la
couleur du texte d'origine (90e centile des pixels clairs). Police : Times New Roman Bold sur Mac,
Liberation Serif Bold ailleurs (mêmes métriques) — c'est la police des couvertures d'origine.

Usage :
    python3 couverture_auteur.py entree.jpg sortie.jpg X0 Y0 X1 Y1 [--nom "Raul Jensen"] [--corps 24]
X0 Y0 X1 Y1 : boîte de l'ancien nom (gauche, haut des capitales, droite, bas des jambages).
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

POLICES = [
    "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/liberation-serif/LiberationSerif-Bold.ttf",
]
HAUTEUR_CAPITALE = 16


def police(corps, chemin=None):
    for p in ([chemin] if chemin else []) + POLICES:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, corps)
    raise SystemExit("police introuvable : Times New Roman Bold ou Liberation Serif Bold")


def _lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


def repeindre(src, dst, boite, nom="Raul Jensen", corps=24, chemin_police=None):
    """Renvoie (couleur du texte, luminance du fond)."""
    im = Image.open(src).convert("RGB")
    W, H = im.size
    px = im.load()
    x0, y0, x1, y1 = boite
    X0, Y0, X1, Y1 = max(x0 - 6, 1), max(y0 - 5, 1), min(x1 + 6, W - 8), min(y1 + 5, H - 4)
    bord = [px[x, Y0] for x in range(X0, X1)] + [px[x, Y1] for x in range(X0, X1)]
    fond = sorted(_lum(p) for p in bord)[len(bord) // 2]
    masque = Image.new("L", (W, H), 0)
    m = masque.load()
    clairs = []
    for y in range(Y0, Y1):
        for x in range(X0, X1):
            if _lum(px[x, y]) > fond + 18:
                m[x, y] = 255
                clairs.append(px[x, y])
    if not clairs:
        raise SystemExit("aucun texte clair dans la boîte : vérifier les coordonnées")
    masque = masque.filter(ImageFilter.MaxFilter(5))
    m = masque.load()
    clairs.sort(key=_lum)
    couleur = clairs[int(len(clairs) * 0.9)]
    for y in range(Y0 - 3, Y1 + 3):
        x = X0 - 3
        while x < X1 + 3:
            if m[x, y]:
                a, b = x - 1, x
                while b < X1 + 6 and m[b, y]:
                    b += 1
                pa, pb = px[a, y], px[b, y]
                for k in range(a + 1, b):
                    t = (k - a) / (b - a)
                    px[k, y] = tuple(int(pa[i] * (1 - t) + pb[i] * t) for i in range(3))
                x = b
            else:
                x += 1
    flou = im.filter(ImageFilter.GaussianBlur(1.2))
    im.paste(flou.crop((X0, Y0, X1, Y1)), (X0, Y0), masque.crop((X0, Y0, X1, Y1)))
    F = police(corps, chemin_police)
    gauche = x0 - F.getbbox(nom[0], anchor="ls")[0]
    ImageDraw.Draw(im).text((gauche, y0 + HAUTEUR_CAPITALE), nom, font=F, fill=couleur, anchor="ls")
    im.save(dst, quality=95, subsampling=0)
    return couleur, fond


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("entree")
    ap.add_argument("sortie")
    ap.add_argument("boite", nargs=4, type=int)
    ap.add_argument("--nom", default="Raul Jensen")
    ap.add_argument("--corps", type=int, default=24)
    ap.add_argument("--police")
    a = ap.parse_args()
    print(repeindre(a.entree, a.sortie, tuple(a.boite), a.nom, a.corps, a.police))


if __name__ == "__main__":
    main()
