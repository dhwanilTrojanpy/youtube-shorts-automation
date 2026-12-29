#!/usr/bin/env python3
"""Story Shorts: the cover picture. Three ideas for every Short, one picked, and a check that must pass.

  .venv/bin/python tools/short_cover.py make  projects/<slug>            three covers from projects/<slug>/cover_plan.json
  .venv/bin/python tools/short_cover.py check projects/<slug>            the pass-or-fail list; writes output/COVER.json
  .venv/bin/python tools/short_cover.py pick  projects/<slug> B --why "..."   the reviewer's choice becomes output/cover.jpg

Where a cover is seen: in search, on the home page's Shorts shelves and on the channel's Shorts tab. In the swipe feed
the video itself plays, so the first frame is the cover there (skills/short-review). Covers are 9:16 and get cropped,
so the words and the subject stay in the safe area set in config/shorts.json "cover".

cover_plan.json (written by the maker, one entry per idea, three ideas that really differ):
  {"ideas": [{"id": "A", "layout": "top" | "band" | "labels", "photo": "reference/ph/x.jpg", "words": "WHY THE|BRIDGE MOVED?",
              "accent": "#ffd43b", "focus": [0.5, 0.4], "at": [0.5, 0.6], "zoom": 1.2, "max_size": 400, "bottom": 0.7, "subject": [0.2, 0.35, 0.9, 0.72],
              "credit": "Photo: NASA", "licence": "public domain", "source": "https://...",
              "question": "the question the words raise", "answer": "where the video answers it",
              "overlay": {"file": "work/drawing.png", "at": [0.1, 0.4], "width": 0.6, "label": "our drawing"}}]}
layout   top: words above the subject on a darkened sky. band: words on a solid strip across the picture.
         labels: each line on its own tilted label, left-aligned, low in the safe area.
words    two to four words on one or two lines (split with |). The last line takes the accent colour.
focus    the point of the photo (shares of its width and height) that lands on the cover at "at"; zoom 1 fills the cover.
         With "at" given the photo is placed exactly there, even if that leaves part of the cover empty.
         A zoom under 1 leaves plain ground ("ground", black by default) around the photo: say "extended" in the credit.
max_size, bottom   optional: smaller letters (the size is for a 2160 px wide cover), and a higher lower edge for the words.
subject  the box (left, top, right, bottom as shares of the cover) that holds the one clear subject after the crop.
photo    one real, licensed picture from the project's reference folder: cropped, resized and darkened, never repainted.

The check (every row must pass before the Short may be queued):
  three ideas that differ, size and weight, two to four words, readable small, nothing over the words, inside the safe area, true to the story
  (each cover word is in the script, title or description), licence and source recorded, and not like our last covers.
"""
import argparse, datetime as dt, hashlib, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = [ROOT / "assets/fonts/Anton-Regular.ttf", Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
         Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]
SMALL = [Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/System/Library/Fonts/Supplemental/Arial.ttf")]
LAYOUTS = ("top", "band", "labels")
STOP = set("a an the of to in on at by for with from and or but is are was were be it its this that these those he she they his her their "
           "you your we our i my me what why how who when where which did does do not no one".split())
PAPER, INK = (246, 241, 230), (14, 14, 18)


def cfg():
    c = json.loads((ROOT / "config/shorts.json").read_text())["cover"]
    c.setdefault("safe", {"top": 0.078, "bottom": 0.75, "side": 0.06}); c.setdefault("words", [2, 4])
    c.setdefault("small_width", 120); c.setdefault("small_cap_px", 7); c.setdefault("contrast_min", 4.5)
    c.setdefault("differ_bits", 10); c.setdefault("look_back", 3)
    return c


def font(size, small=False):
    from PIL import ImageFont
    p = next((f for f in (SMALL if small else FONTS) if Path(f).exists()), None)
    return ImageFont.truetype(str(p), size) if p else ImageFont.load_default()


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lum(c):
    f = lambda v: (v / 255 / 12.92) if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + 0.05) / (lb + 0.05)


def dhash(im):
    from PIL import Image
    g = im.convert("L").resize((9, 8), Image.LANCZOS); px = list(g.tobytes())
    return "".join("1" if px[r * 9 + c] > px[r * 9 + c + 1] else "0" for r in range(8) for c in range(8))


def bits(a, b):
    return sum(x != y for x, y in zip(a, b))


def word_list(words):
    return [w for w in re.findall(r"[A-Za-z0-9$%']+", words.replace("|", " "))]


def stem(w):
    w = w.lower().replace("'", "").replace("\u2019", "")
    for s in ("ing", "ed", "es", "s"):
        if len(w) > len(s) + 2 and w.endswith(s):
            return w[:-len(s)]
    return w


def crop(photo, W, H, focus, zoom, at=(0.5, 0.5), ground=(0, 0, 0), fill=True):
    """The photo scaled to fill the cover times zoom, with its focus point placed at `at`. A zoom under 1, or a focus
    near an edge, leaves part of the cover empty: that part is the plain ground colour and the photo's edge fades into it."""
    from PIL import Image, ImageOps, ImageFilter
    im = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    s = max(W / im.width, H / im.height) * zoom
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x0, y0 = round(W * at[0] - im.width * focus[0]), round(H * at[1] - im.height * focus[1])
    if fill and zoom >= 1:                          # no "at" in the plan: keep the cover filled
        x0 = min(0, max(W - im.width, x0)); y0 = min(0, max(H - im.height, y0))
    page = Image.new("RGB", (W, H), tuple(ground)); mask = Image.new("L", im.size, 255)
    if x0 > 0 or y0 > 0 or x0 + im.width < W or y0 + im.height < H:
        f = round(min(im.size) * 0.07); inner = Image.new("L", (im.width - 2 * f, im.height - 2 * f), 255)
        mask = Image.new("L", im.size, 0); mask.paste(inner, (f, f)); mask = mask.filter(ImageFilter.GaussianBlur(f / 2))
    page.paste(im, (x0, y0), mask); return page


def shade(im, stops):
    """Darkens rows: stops is [(share of height, darkness 0 to 1), ...]."""
    import numpy as np
    from PIL import Image
    H = im.height; k = np.interp(np.arange(H) / H, [s[0] for s in stops], [s[1] for s in stops])
    return Image.fromarray((np.asarray(im).astype("float32") * (1 - k)[:, None, None]).clip(0, 255).astype("uint8"))


def fit(d, lines, max_w, start, floor, k=1.0):
    """The largest letter size that fits the width. start and floor are for a 2160 px wide cover; k scales them."""
    size = round(start * k); floor = round(floor * k)
    while size > floor and max(d.textlength(l, font=font(size)) for l in lines) > max_w:
        size -= max(1, round(8 * k))
    return size


def render(idea, here, c):
    """Returns (picture, record). The record holds what the check needs: text boxes, colours, letter height."""
    from PIL import Image, ImageDraw
    W, H = c["size"]; safe = c["safe"]; accent = rgb(idea.get("accent", "#ffd43b"))
    im = crop(here / idea["photo"], W, H, idea.get("focus", [0.5, 0.5]), idea.get("zoom", 1.0), idea.get("at", [0.5, 0.5]), rgb(idea.get("ground", "#000000")), fill="at" not in idea)
    lines = [l.strip().upper() for l in idea["words"].split("|") if l.strip()][:2]
    lay = idea.get("layout", "top"); side = round(W * (safe["side"] + 0.01)); max_w = W - 2 * side
    top, bot = round(H * safe["top"]), round(H * min(safe["bottom"], idea.get("bottom", 1))); boxes = []; d = ImageDraw.Draw(im); k = W / 2160
    if lay == "top":
        im = shade(im, [(0, .78), (.32, .7), (.46, .12), (.7, .05), (.8, .45), (1, .7)]); d = ImageDraw.Draw(im)
        size = fit(d, lines, max_w, idea.get("max_size", 520), 200, k); y = top + round(H * .012)
        for n, l in enumerate(lines):
            col = accent if n == len(lines) - 1 else PAPER; f = font(size); x = (W - d.textlength(l, font=f)) / 2
            d.text((x, y), l, font=f, fill=col, stroke_width=round(size * .035), stroke_fill=INK)
            boxes.append({"box": list(d.textbbox((x, y), l, font=f)), "ink": col, "ground": None}); y += round(size * 1.13)
    elif lay == "band":
        im = shade(im, [(0, .3), (.2, .05), (.6, .05), (.76, .5), (1, .75)]); d = ImageDraw.Draw(im)
        size = fit(d, lines, max_w - round(60 * k), idea.get("max_size", 350), 200, k); lh = round(size * 1.16); bh = lh * len(lines) + round(size * .34)
        y0 = bot - bh - round(H * .012); d.rectangle((0, y0, W, y0 + bh), fill=accent)
        e = round(18 * k); d.rectangle((0, y0 - e, W, y0), fill=INK); d.rectangle((0, y0 + bh, W, y0 + bh + e), fill=INK); y = y0 + round(size * .08)
        for l in lines:
            f = font(size); x = (W - d.textlength(l, font=f)) / 2; d.text((x, y), l, font=f, fill=INK)
            boxes.append({"box": list(d.textbbox((x, y), l, font=f)), "ink": INK, "ground": accent}); y += lh
    elif lay == "labels":
        im = shade(im, [(0, .35), (.25, .05), (.5, .1), (.78, .6), (1, .8)]); d = ImageDraw.Draw(im)
        size = fit(d, lines, max_w - round(150 * k), idea.get("max_size", 440), 200, k); lh = round(size * 1.42); y = bot - lh * len(lines) - round(H * .01)
        for n, l in enumerate(lines):
            last = n == len(lines) - 1; ground = accent if last else PAPER; f = font(size)
            tw = round(d.textlength(l, font=f)); pad = round(size * .2)
            lab = Image.new("RGBA", (tw + 2 * pad, round(size * 1.3)), ground + (255,)); ld = ImageDraw.Draw(lab)
            bb = ld.textbbox((0, 0), l, font=f); ld.text((pad, (lab.height - (bb[3] - bb[1])) / 2 - bb[1]), l, font=f, fill=INK)
            rot = lab.rotate(-3 if n % 2 == 0 else 2, Image.BICUBIC, expand=True); x = side
            sh = Image.new("RGBA", rot.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 150), mask=rot.getchannel("A")); im.paste(sh, (x + round(16 * k), y + round(20 * k)), sh)
            im.paste(rot, (x, y), rot); boxes.append({"box": [x, y, x + rot.width, y + rot.height], "ink": INK, "ground": ground}); y += lh
        d = ImageDraw.Draw(im)
    else:
        sys.exit(f"unknown layout {lay!r}: use one of {LAYOUTS}")
    ov = idea.get("overlay"); over = None
    if ov:
        o = Image.open(here / ov["file"]).convert("RGBA"); w = round(W * ov.get("width", .5)); o = o.resize((w, round(o.height * w / o.width)), Image.LANCZOS)
        if ov.get("turn"):
            o = o.rotate(ov["turn"], Image.BICUBIC, expand=True)
        ox, oy = round(W * ov["at"][0]), round(H * ov["at"][1]); im.paste(o, (ox, oy), o); d = ImageDraw.Draw(im)
        ink = o.getchannel("A").getbbox() or (0, 0, o.width, o.height); over = [ox + ink[0], oy + ink[1], ox + ink[2], oy + ink[3]]
    credit = idea.get("credit", "") + (f"  {ov['label'].capitalize()}." if ov and ov.get("label") else "")
    if credit.strip():
        f = font(round(46 * k), small=True); cy = round(H * safe["bottom"] + 34 * k) if lay != "top" else round(H * .725)
        d.text((side, cy), credit, font=f, fill=(228, 222, 208), stroke_width=max(1, round(5 * k)), stroke_fill=(0, 0, 0))
    f = font(size); cap = f.getbbox("H")[3] - f.getbbox("H")[1]
    return im, {"size": size, "cap": cap, "boxes": boxes, "lines": lines, "layout": lay, "overlay": over}


def save(im, path, max_mb):
    q = 92
    while True:
        im.save(path, quality=q, optimize=True, subsampling=0 if q > 80 else 2)
        if path.stat().st_size <= max_mb * 1024 * 1024 or q <= 56:
            return q
        q -= 4


def sheet(pics, out, small_w):
    """One page: the covers side by side, and under them the same covers at the size a phone shows them in a shelf."""
    from PIL import Image, ImageDraw
    n = len(pics); w, h = 540, 960; pad = 40; sw = small_w; shh = round(sw * 16 / 9)
    page = Image.new("RGB", (pad + n * (w + pad), pad + h + 110 + shh + 90), (24, 24, 28)); d = ImageDraw.Draw(page)
    for i, (name, im) in enumerate(pics):
        x = pad + i * (w + pad); page.paste(im.resize((w, h), Image.LANCZOS), (x, pad))
        d.text((x, pad + h + 14), name, font=font(54), fill=PAPER)
        page.paste(im.resize((sw, shh), Image.LANCZOS), (x + (w - sw) // 2, pad + h + 100))
    d.text((pad, page.height - 56), f"lower row: {small_w} px wide, as in a Shorts shelf on a phone", font=font(30, small=True), fill=(180, 176, 166))
    page.save(out, quality=90)


def plan(here):
    p = here / "cover_plan.json"
    if not p.exists():
        sys.exit(f"no {p}: write three ideas first (see the top of tools/short_cover.py)")
    return json.loads(p.read_text())


def make(here):
    c = cfg(); pl = plan(here); out = here / "output" / "covers"; out.mkdir(parents=True, exist_ok=True); pics = []; made = {}
    for idea in pl["ideas"]:
        im, rec = render(idea, here, c); path = out / f"{idea['id']}.jpg"; q = save(im, path, c["max_mb"])
        rec.update(file=str(path.relative_to(here)), quality=q, hash=dhash(im)); made[idea["id"]] = rec; pics.append((idea["id"], im))
        print(f"wrote {path} at quality {q}, {path.stat().st_size / 1e6:.2f} MB")
    (out / "made.json").write_text(json.dumps(made, indent=1)); sheet(pics, out / "covers_sheet.jpg", c["small_width"])
    print("wrote", out / "covers_sheet.jpg")


def story_words(here):
    text = []
    for name in ("script.json", "lines.json", "output/upload.json"):
        p = here / name
        if p.exists():
            text.append(json.dumps(json.loads(p.read_text()), ensure_ascii=False))
    return {stem(w) for w in re.findall(r"[A-Za-z0-9$%']+", " ".join(text))}


def past_covers(here, n):
    """The picked covers of the last n other projects, newest first."""
    rows = []
    for p in (ROOT / "projects").glob("*/output/COVER.json"):
        if p.parent.parent.resolve() != here:
            try:
                r = json.loads(p.read_text())
            except ValueError:
                continue
            if r.get("pick"):
                rows.append(r)
    return sorted(rows, key=lambda r: r.get("at", ""), reverse=True)[:n]


def check(here, write=True):
    from PIL import Image
    c = cfg(); pl = plan(here); W, H = c["size"]; safe = c["safe"]; rows = []
    add = lambda name, ok, detail="": rows.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})
    mp = here / "output/covers/made.json"; made = json.loads(mp.read_text()) if mp.exists() else {}
    ideas = pl.get("ideas", []); ids = [i["id"] for i in ideas]
    add("three ideas", len(ideas) >= 3 and all(i in made for i in ids), f"{len(ideas)} in the plan, {len(made)} made")
    pairs = [(a, b) for k, a in enumerate(ideas) for b in ideas[k + 1:]]
    same = [f"{a['id']}/{b['id']}" for a, b in pairs if a["words"].upper() == b["words"].upper() or (a["photo"] == b["photo"] and a.get("layout") == b.get("layout"))
            or (a["id"] in made and b["id"] in made and bits(made[a["id"]]["hash"], made[b["id"]]["hash"]) < c["differ_bits"])]
    add("the ideas differ", not same, "too alike: " + ", ".join(same) if same else "different words, and a different picture or layout each")
    story = story_words(here); past = past_covers(here, c["look_back"])
    for i in ideas:
        m = made.get(i["id"]); tag = f"{i['id']}: "
        if not m:
            add(tag + "made", False, "run make first"); continue
        f = here / m["file"]; im = Image.open(f)
        add(tag + "size and weight", im.size == (W, H) and f.stat().st_size <= c["max_mb"] * 1024 * 1024, f"{im.size[0]} x {im.size[1]}, {f.stat().st_size / 1e6:.2f} MB (limit {c['max_mb']})")
        ws = word_list(i["words"]); lo, hi = c["words"]
        add(tag + "two to four words", lo <= len(ws) <= hi and len(m["lines"]) <= 2, f"{len(ws)} words on {len(m['lines'])} line(s)")
        cap_small = m["cap"] * c["small_width"] / W
        small = im.convert("RGB").resize((c["small_width"], round(c["small_width"] * H / W)), Image.LANCZOS); worst = 99
        for b in m["boxes"]:
            x0, y0, x1, y1 = [round(v * c["small_width"] / W) for v in b["box"]]
            if b["ground"]:
                ground = tuple(b["ground"])
            else:                                         # words straight on the picture: the darkest tenth of the box is the ground they sit on
                reg = small.crop((x0, y0, max(x1, x0 + 1), max(y1, y0 + 1))).tobytes(); px = sorted((tuple(reg[k:k + 3]) for k in range(0, len(reg), 3)), key=lum); px = px[: max(1, len(px) // 2)]
                ground = tuple(sorted(v[k] for v in px)[len(px) // 2] for k in range(3))
            worst = min(worst, contrast(tuple(b["ink"]), ground))
        add(tag + "readable small", cap_small >= c["small_cap_px"] and worst >= c["contrast_min"], f"letters {cap_small:.1f} px tall at {c['small_width']} px wide (need {c['small_cap_px']}), contrast {worst:.1f} (need {c['contrast_min']})")
        lim = (W * safe["side"], H * safe["top"], W * (1 - safe["side"]), H * safe["bottom"]); out_box = []
        for b in m["boxes"]:
            x0, y0, x1, y1 = b["box"]
            if x0 < lim[0] - 2 or y0 < lim[1] - 2 or x1 > lim[2] + 2 or y1 > lim[3] + 2:
                out_box.append("words")
        o = m.get("overlay")
        if o and (o[0] < lim[0] - 2 or o[2] > lim[2] + 2 or o[1] < lim[1] - 2 or o[3] > lim[3] + 2):
            out_box.append("drawing")
        hit = [b for b in m["boxes"] if o and min(o[2], b["box"][2]) - max(o[0], b["box"][0]) > 0 and min(o[3], b["box"][3]) - max(o[1], b["box"][1]) > 0.12 * (b["box"][3] - b["box"][1])]
        add(tag + "nothing covers the words", not hit, "the drawing lies over the words: move it" if hit else "words clear")
        s = i.get("subject")
        if not s:
            out_box.append("no subject box in the plan")
        elif s[0] * W < lim[0] - 2 or s[1] * H < lim[1] - 2 or s[2] * W > lim[2] + 2 or s[3] * H > lim[3] + 2:
            out_box.append("subject")
        add(tag + "inside the safe area", not out_box, "outside: " + ", ".join(out_box) if out_box else f"words and subject between {safe['top']:.0%} and {safe['bottom']:.0%} of the height")
        missing = [w for w in ws if w.lower() not in STOP and stem(w) not in story]
        add(tag + "true to the story", not missing and bool(i.get("question")) and bool(i.get("answer")), ("words not in the script, title or description: " + ", ".join(missing)) if missing else ("question and where it is answered are recorded" if i.get("question") and i.get("answer") else "the plan does not say which question the words raise and where the video answers it"))
        add(tag + "licence recorded", bool(i.get("licence")) and bool(i.get("source")) and (here / i["photo"]).exists() and "reference" in Path(i["photo"]).parts, f"{i.get('licence') or 'no licence'}; {i.get('source') or 'no source'}")
        alike = [p.get("project", "?") for p in past[:1] if p.get("layout") == m["layout"]] + [p.get("project", "?") for p in past if p.get("hash") and bits(p["hash"], m["hash"]) < c["differ_bits"]]
        alike += [p.get("project", "?") for p in past if p.get("words", "").split("|")[0].split()[:1] == i["words"].upper().split("|")[0].split()[:1]]
        add(tag + "not like our last covers", not alike, ("like " + ", ".join(sorted(set(alike))) + ": change the layout, picture or first word") if alike else f"compared with the last {len(past)} cover(s)")
    pick = pl.get("pick"); ok_pick = pick in ids and bool(pl.get("pick_why"))
    add("a reviewer picked one", ok_pick, f"{pick}: {pl.get('pick_why')}" if ok_pick else "no pick yet: a fresh reviewer ranks the three at small size, then run pick")
    picked_ok = ok_pick and all(r["result"] == "PASS" for r in rows if r["check"].startswith(f"{pick}: "))
    common_ok = all(r["result"] == "PASS" for r in rows if ":" not in r["check"])
    cover = here / "output/cover.jpg"; rec = {"pass": bool(picked_ok and common_ok and cover.exists()), "pick": pick, "rows": rows, "at": dt.datetime.now().isoformat(timespec="seconds"), "project": here.name}
    if ok_pick and pick in made and cover.exists():
        idea = next(i for i in ideas if i["id"] == pick)
        rec.update(sha256=hashlib.sha256(cover.read_bytes()).hexdigest(), layout=made[pick]["layout"], hash=made[pick]["hash"], words=idea["words"].upper(),
                   credit=idea.get("credit", ""), licence=idea.get("licence", ""), source=idea.get("source", ""))
        if rec["sha256"] != hashlib.sha256((here / made[pick]["file"]).read_bytes()).hexdigest():
            rec["pass"] = False; rows.append({"check": "cover.jpg is the picked idea", "result": "FAIL", "detail": "output/cover.jpg differs from the picked file: run pick again"})
    if write:
        (here / "output").mkdir(exist_ok=True); (here / "output/COVER.json").write_text(json.dumps(rec, indent=1))
    for r in rows:
        print(f"{r['result']:4} {r['check']}: {r['detail']}")
    print("COVER CHECK:", "PASS" if rec["pass"] else "FAIL (only the picked idea and the shared rows must pass)")
    return rec


def pick(here, which, why):
    pl = plan(here); made = json.loads((here / "output/covers/made.json").read_text())
    if which not in made:
        sys.exit(f"no made cover {which}")
    pl["pick"] = which; pl["pick_why"] = why; (here / "cover_plan.json").write_text(json.dumps(pl, indent=1, ensure_ascii=False))
    shutil.copy2(here / made[which]["file"], here / "output/cover.jpg"); print(f"output/cover.jpg is now idea {which}")


def passed(project_out, cover_file):
    """True when COVER.json beside the cover says pass and was written for this very file. Used by short_queue.py add."""
    p = Path(project_out) / "COVER.json"
    if not p.exists() or not Path(cover_file).exists():
        return False
    r = json.loads(p.read_text())
    return bool(r.get("pass")) and r.get("sha256") == hashlib.sha256(Path(cover_file).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0]); ap.add_argument("what", choices=["make", "check", "pick"]); ap.add_argument("project")
    ap.add_argument("which", nargs="?"); ap.add_argument("--why", default="")
    a = ap.parse_args(); here = Path(a.project).resolve()
    if a.what == "make":
        make(here)
    elif a.what == "pick":
        if not a.which or not a.why:
            sys.exit("pick needs the idea's letter and --why")
        pick(here, a.which, a.why)
    else:
        sys.exit(0 if check(here)["pass"] else 1)


if __name__ == "__main__":
    main()
