#!/usr/bin/env python3
"""Draw the three placeholder pictures the fold demo uses. They are drawings, not photographs, so the repo carries no
third-party material. A real Short uses real, credited pictures and clips in their place.

  .venv/bin/python examples/fold-demo/make_placeholders.py      (writes remotion/public/jobs/demo/)
"""
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[2] / "remotion/public/jobs/demo"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1600, 2400


def sky(top, bottom):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im, d


def road():
    im, d = sky((196, 170, 132), (92, 78, 64)); random.seed(4)
    d.polygon([(W * .38, H * .42), (W * .62, H * .42), (W * 1.05, H), (-W * .05, H)], fill=(70, 66, 62))
    for k in range(9):
        y0 = H * (.45 + k * .065); w = 8 + k * 5
        d.rectangle([W / 2 - w / 2, y0, W / 2 + w / 2, y0 + 60 + k * 10], fill=(226, 214, 180))
    for _ in range(60):
        x, y = random.uniform(0, W), random.uniform(H * .2, H * .42); h = random.uniform(40, 220)
        d.rectangle([x, y - h, x + random.uniform(40, 120), H * .42], fill=tuple(random.randint(60, 110) for _ in range(3)))
    return im.filter(ImageFilter.GaussianBlur(1.2))


def hall():
    im, d = sky((44, 62, 54), (18, 26, 22)); random.seed(9)
    for r in range(14):
        y = H * (.35 + r * .04)
        for c in range(40):
            x = c * W / 40 + (r % 2) * 20
            d.ellipse([x, y, x + 26, y + 26], fill=random.choice([(212, 186, 120), (150, 60, 50), (90, 120, 150), (230, 226, 210)]))
    d.rectangle([W * .1, H * .12, W * .9, H * .3], fill=(232, 222, 190))
    return im.filter(ImageFilter.GaussianBlur(1.0))


def night():
    im, d = sky((10, 14, 34), (36, 30, 52)); random.seed(2)
    for _ in range(260):
        x, y = random.uniform(0, W), random.uniform(0, H * .6); r = random.uniform(1, 4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(240, 236, 214))
    d.ellipse([W * .62, H * .12, W * .82, H * .12 + W * .2], fill=(244, 236, 200))
    d.polygon([(0, H * .78), (W * .3, H * .6), (W * .55, H * .74), (W * .8, H * .58), (W, H * .7), (W, H), (0, H)], fill=(8, 10, 18))
    return im.filter(ImageFilter.GaussianBlur(1.4))


for name, fn in (("road.jpg", road), ("hall.jpg", hall), ("night.jpg", night)):
    fn().save(OUT / name, quality=88); print("wrote", OUT / name)
