#!/usr/bin/env python3
"""Story Shorts: the cover picture. Covers show on the channel page and in search, not in the feed.

  .venv/bin/python tools/short_cover.py projects/<slug> --photo reference/photos/x.jpg --words "HE CLEARED|A ROOM" [--focus 0.5,0.4] [--zoom 1.0] [--accent "#b8412c"] [--credit "Photo: Name, CC BY 4.0"]

Uses one real, licensed photo from the project's reference folder: cropped, resized and darkened at the bottom, never
repainted. Words (two lines at most, split with |) and the subject stay inside the middle band, so 3:2, 16:9 and
square crops keep them. Writes output/cover.jpg at 2160 x 3840 and lowers the JPEG quality until it is under the size
limit in config/shorts.json. The last word of the last line takes the accent colour.
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config/shorts.json").read_text())["cover"]
FONTS = ["/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project"); ap.add_argument("--photo", required=True); ap.add_argument("--words", required=True)
    ap.add_argument("--focus", default="0.5,0.5"); ap.add_argument("--zoom", type=float, default=1.0); ap.add_argument("--accent", default="#b8412c"); ap.add_argument("--credit", default=""); ap.add_argument("--bottom-shade", type=float, default=0.78, help="how dark the picture gets under the words (0 to 0.9); lower keeps a subject at the bottom visible")
    a = ap.parse_args()
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    import numpy as np
    here = Path(a.project).resolve(); W, H = CFG["size"]
    im = ImageOps.exif_transpose(Image.open(here / a.photo)).convert("RGB")
    fx, fy = map(float, a.focus.split(",")); scale = max(W / im.width, H / im.height) * a.zoom
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    x0 = min(max(0, round(im.width * fx - W / 2)), im.width - W); y0 = min(max(0, round(im.height * fy - H / 2)), im.height - H)
    im = im.crop((x0, y0, x0 + W, y0 + H))
    band_top, band_bot = round(H * 0.342), round(H * 0.658)                      # the middle 16:9 band
    shade = np.interp(np.arange(H), [0, band_top + (band_bot - band_top) * .45, band_bot, H], [0.1, 0.1, a.bottom_shade, min(0.9, a.bottom_shade + 0.12)])
    arr = np.asarray(im).astype("float32") * (1 - shade)[:, None, None]; im = Image.fromarray(arr.clip(0, 255).astype("uint8")); d = ImageDraw.Draw(im)
    font_path = next((f for f in FONTS if Path(f).exists()), None)
    lines = [l.strip() for l in a.words.split("|")][:2]; size = 300
    font = lambda s: ImageFont.truetype(font_path, s) if font_path else ImageFont.load_default()
    while size > 120 and max(d.textlength(l, font=font(size)) for l in lines) > W * 0.86:
        size -= 10
    y = band_bot - round(size * 1.12) * len(lines) - 60
    for k, l in enumerate(lines):
        words = l.split(); last = k == len(lines) - 1; x = (W - d.textlength(l, font=font(size))) / 2
        for j, wd in enumerate(words):
            d.text((x, y), wd, font=font(size), fill=a.accent if last and j == len(words) - 1 else (246, 241, 230))
            x += d.textlength(wd + " ", font=font(size))
        y += round(size * 1.12)
    if a.credit:
        d.text((70, band_bot + 30), a.credit, font=font(44), fill=(220, 214, 200))
    out = here / "output"; out.mkdir(exist_ok=True); q = 92
    while True:
        im.save(out / "cover.jpg", quality=q, optimize=True)
        if (out / "cover.jpg").stat().st_size <= CFG["max_mb"] * 1024 * 1024 or q <= 60:
            break
        q -= 4
    print(f"wrote {out / 'cover.jpg'} at quality {q}, {(out / 'cover.jpg').stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
