"""Repeint du nom d'auteur : seule la zone du nom change, le nouveau nom est écrit en clair."""
import os

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image, ImageDraw  # noqa: E402

from dyonysos import couverture_auteur as ca  # noqa: E402

pytestmark = pytest.mark.skipif(not any(os.path.exists(p) for p in ca.POLICES), reason="police absente")


def test_repeint_limite_a_la_zone(tmp_path):
    src, dst = tmp_path / "a.jpg", tmp_path / "b.jpg"
    im = Image.new("RGB", (600, 950), (14, 42, 71))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 20, 949), fill=(30, 180, 160))
    d.text((46, 826), "Julien Daures", font=ca.police(24), fill=(245, 250, 250), anchor="ls")
    im.save(src, quality=95)
    couleur, fond = ca.repeindre(src, dst, (46, 810, 190, 830))
    a, b = Image.open(src).convert("RGB"), Image.open(dst).convert("RGB")
    assert min(couleur) > 200 and fond < 60
    # hors de la bande du nom, l'image est inchangée (à la recompression JPEG près)
    for y in (100, 500, 900):
        for x in (10, 300, 550):
            assert max(abs(i - j) for i, j in zip(a.getpixel((x, y)), b.getpixel((x, y)))) <= 6
    # du texte clair est bien présent dans la bande
    assert any(sum(b.getpixel((x, 820))) > 600 for x in range(46, 190))
