"""film_grain.png (RGBA noise tile) and desk_blotter.png (dark desk surface) for FoldTorch. Own work, seeded.   ../../../.venv/bin/python make_torch_textures.py"""
import numpy as np
from pathlib import Path
from PIL import Image, ImageFilter
H = Path(__file__).resolve().parent; r = np.random.default_rng(1969)
n = 640; g = r.normal(0, 1, (n, n)); g = np.asarray(Image.fromarray(((g * 30) + 128).clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.55)), float) - 128
a = (np.abs(g) * 5.0).clip(0, 255); rgba = np.zeros((n, n, 4), "uint8"); rgba[..., :3] = np.where(g > 0, 255, 0)[..., None]; rgba[..., 3] = a.astype("uint8")
Image.fromarray(rgba).save(H / "film_grain.png")
W, T = 1500, 1900; f = lambda b, s: (lambda x: (x - x.mean()) / x.std())(np.asarray(Image.fromarray((r.random((T // s, W // s)) * 255).astype("uint8")).resize((W, T), Image.BICUBIC).filter(ImageFilter.GaussianBlur(b)), float))
y = np.arange(T)[:, None] / T; x = np.arange(W)[None, :]
grain = f(0.6, 1) * 5 + np.repeat(f(1.2, 1)[:, :1], W, 1) * 0 + f(3, 6) * 4 + f(40, 60) * 7
fib = np.asarray(Image.fromarray((r.random((T, W // 30)) * 255).astype("uint8")).resize((W, T), Image.BICUBIC), float); fib = (fib - 127) / 60 * 7   # long horizontal fibres
d = 74 + grain + fib
for _ in range(90):
    yy, xx, l = r.integers(0, T), r.integers(0, W), r.integers(40, 340); s = r.uniform(-0.5, 0.5)
    for k in range(l):
        p, q = int(yy + s * k) % T, (xx + k) % W; d[p, q] += r.uniform(6, 20)
Image.fromarray(np.stack([d * 1.0, d * 0.97, d * 0.93], -1).clip(0, 255).astype("uint8")).save(H / "desk_blotter.png")
