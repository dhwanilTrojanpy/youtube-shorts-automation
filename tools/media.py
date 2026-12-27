#!/usr/bin/env python3
"""Visuals: finds or generates one image per shot, all free.

Order tried for each shot (configurable in config/channel.json -> image_priority):
  1. "archive"  - The Met museum (public-domain art, CC0), then
                  Wikimedia Commons and Openverse (public domain / CC0 / CC-BY only).
                  No key needed. Real historical material.
  2. "ai"       - Pollinations.ai image generation. Works without a key at about
                  1 image per 45 s; with a free key in .env (POLLINATIONS_API_KEY)
                  it is fast.
  3. "procedural" - an animated-looking abstract background drawn locally, so a
                  video is never blocked by the internet.
Every downloaded image's licence and author are recorded so the description can
credit them (required for CC-BY).
"""
import hashlib, io, json, math, os, random, time, urllib.parse
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "faceless-channel-pipeline/1.0 (personal, non-commercial research tool)"}
PACE_FILE = ROOT / ".cache" / "pollinations_last"
OK_LICENSES = {"cc0", "pdm", "by"}


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()


STATE = {"openverse_off": False, "openverse_token": None}


def _openverse_headers():
    """Optional free Openverse registration raises the daily limit a lot:
    put OPENVERSE_CLIENT_ID and OPENVERSE_CLIENT_SECRET in .env."""
    cid, sec = os.environ.get("OPENVERSE_CLIENT_ID"), os.environ.get("OPENVERSE_CLIENT_SECRET")
    if not (cid and sec):
        return {}
    if not STATE["openverse_token"]:
        try:
            r = requests.post("https://api.openverse.org/v1/auth_tokens/token/", headers=UA, timeout=20,
                              data={"grant_type": "client_credentials", "client_id": cid, "client_secret": sec})
            STATE["openverse_token"] = r.json().get("access_token")
        except Exception:
            return {}
    return {"Authorization": "Bearer " + STATE["openverse_token"]} if STATE["openverse_token"] else {}


import threading
_LOCKS, _LAST = {}, {}
# minimum seconds between API calls per site (be polite: these are free public services)
_SPACING = {"commons.wikimedia.org": 1.5, "api.openverse.org": 1.0, "collectionapi.metmuseum.org": 0.3,
            "upload.wikimedia.org": 0.5, "archive.org": 1.0, "images-api.nasa.gov": 0.5}


def _throttle(url):
    host = urllib.parse.urlparse(url).netloc
    gap = _SPACING.get(host)
    if not gap:
        return
    lock = _LOCKS.setdefault(host, threading.Lock())
    with lock:
        wait = gap - (time.time() - _LAST.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _LAST[host] = time.time()


def _get(url, **kw):
    kw.setdefault("timeout", 40)
    headers = dict(UA); headers.update(kw.pop("headers", {}))
    for attempt in range(3):
        try:
            _throttle(url)
            r = requests.get(url, headers=headers, **kw)
            if r.status_code == 200:
                return r
            if r.status_code == 429 and "openverse" in url:
                if not STATE["openverse_off"]:
                    print("[media] Openverse daily limit reached; using Wikimedia Commons for the rest of this run", flush=True)
                STATE["openverse_off"] = True
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep((10 if r.status_code == 429 else 2) + 5 * attempt); continue
            return r
        except requests.RequestException:
            time.sleep(2 + 3 * attempt)
    return None


def _as_image(content, min_w=640):
    try:
        im = Image.open(io.BytesIO(content)); im.load()
        im = im.convert("RGB")
        if im.width < min_w or im.height < 360:
            return None
        return im
    except Exception:
        return None


import re
GENERIC = {"painting", "paintings", "engraving", "engravings", "antique", "old", "century", "portrait", "photo",
           "photograph", "image", "picture", "illustration", "drawing", "print", "the", "and", "with", "of",
           "vintage", "historic", "historical", "pile", "stack", "close", "view", "18th", "17th", "19th", "16th"}


def relevant(query, text):
    """Does a found image actually match the search? Proper nouns (John Law, Venice) must all
    appear in the image's title/description; otherwise at least one meaningful word must."""
    text = " " + re.sub(r"[^a-z0-9]+", " ", (text or "").lower()) + " "
    words = re.findall(r"[A-Za-z][A-Za-z']+", query)
    # runs of capitalised words are names ("John Law", "Rue Quincampoix"): the whole name must appear
    phrases, cur = [], []
    for w in words + ["x"]:
        if w[0].isupper() and w.lower() not in GENERIC:
            cur.append(w.lower())
        else:
            if cur:
                phrases.append(" ".join(cur)); cur = []
    if phrases:
        return all(" " + p + " " in text or " " + p + "s " in text for p in phrases)
    content = [w.lower() for w in words if len(w) > 3 and w.lower() not in GENERIC]
    return any(w[:5] in text for w in content) if content else True


def in_era(year, era):
    if not era or year is None:
        return True
    return era[0] - 10 <= year <= era[1] + 10


def _year(text):
    m = re.search(r"\b(1[0-9]{3}|20[0-2][0-9])\b", re.sub("<[^>]+>", " ", text or ""))
    return int(m.group(1)) if m else None


def met(query, used, min_w=800, era=None):
    """The Metropolitan Museum of Art open-access API: public-domain objects (CC0), no key."""
    r = _get("https://collectionapi.metmuseum.org/public/collection/v1.1/search",
             params={"q": query, "hasImages": "true", "isPublicDomain": "true", "limit": 15})
    if not r or r.status_code != 200:
        return None
    for oid in (r.json().get("objectIDs") or [])[:12]:
        o = _get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}")
        if not o or o.status_code != 200:
            continue
        o = o.json()
        url = o.get("primaryImage")
        if not o.get("isPublicDomain") or not url or url in used:
            continue
        desc = " ".join(str(o.get(k) or "") for k in ("title", "objectName", "artistDisplayName", "culture",
                                                      "medium", "objectDate", "country", "city"))
        desc += " " + " ".join(t.get("term", "") for t in (o.get("tags") or []))
        if not relevant(query, desc):
            continue
        if era and o.get("objectEndDate") and not in_era(int(o["objectEndDate"]), era):
            continue
        img_r = _get(url, timeout=40)
        im = _as_image(img_r.content, min_w) if img_r and img_r.status_code == 200 else None
        if im:
            used.add(url)
            if im.width > 2400:
                im.thumbnail((2400, 2400))
            return im, {"source": "The Metropolitan Museum of Art", "title": o.get("title"),
                        "creator": o.get("artistDisplayName") or "", "license": "CC0 (public domain)",
                        "url": o.get("objectURL") or ""}
    return None


def archive(query, used, era=None):
    for fn in (met, wikimedia, openverse):
        try:
            got = fn(query, used, era=era)
        except Exception as e:
            print(f"[media] {fn.__name__} error: {e}", flush=True); got = None
        if got:
            return got
    return None


def openverse(query, used, min_w=800, era=None):
    if STATE["openverse_off"]:
        return None
    params = {"q": query, "license": ",".join(sorted(OK_LICENSES)), "page_size": 20, "mature": "false"}
    r = _get("https://api.openverse.org/v1/images/", params=params, headers=_openverse_headers())
    if not r or r.status_code != 200:
        return None
    for res in r.json().get("results", []):
        url = res.get("url")
        if not url or url in used:
            continue
        if res.get("width") and res["width"] < min_w:
            continue
        desc = (res.get("title") or "") + " " + " ".join(t.get("name", "") for t in (res.get("tags") or []))
        if not relevant(query, desc):
            continue
        if era and not (_year(res.get("title")) and in_era(_year(res.get("title")), era)):
            continue  # most Openverse photos are modern: for a historical era, need a dated title
        img_r = _get(url, timeout=30)
        if not img_r or img_r.status_code != 200:
            continue
        im = _as_image(img_r.content, min_w)
        if im:
            used.add(url)
            return im, {"source": "Openverse/" + (res.get("source") or ""), "title": res.get("title"),
                        "creator": res.get("creator"), "license": f"{res.get('license','').upper()} {res.get('license_version') or ''}".strip(),
                        "license_url": res.get("license_url") or "", "attribution": res.get("attribution") or "",
                        "url": res.get("foreign_landing_url") or url}
    return None


def wikimedia(query, used, min_w=800, era=None):
    params = {"action": "query", "generator": "search", "gsrsearch": query + " filetype:bitmap",
              "gsrnamespace": 6, "gsrlimit": 40, "prop": "imageinfo",
              "iiprop": "url|extmetadata|size", "iiurlwidth": 1920, "format": "json"}
    r = _get("https://commons.wikimedia.org/w/api.php", params=params)
    if not r or r.status_code != 200:
        return None
    try:
        j = r.json()
        if "error" in j and "busy" in json.dumps(j["error"]) and not params.get("_retried"):
            time.sleep(3)
            params["_retried"] = 1
            r = _get("https://commons.wikimedia.org/w/api.php", params={k: v for k, v in params.items() if k != "_retried"})
            j = r.json() if r and r.status_code == 200 else {}
        pages = (j.get("query") or {}).get("pages") or {}
    except ValueError:
        return None
    for p in sorted(pages.values(), key=lambda p: p.get("index", 99)):
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lic = (meta.get("LicenseShortName") or {}).get("value", "")
        low = lic.lower()
        if not ("public domain" in low or low.startswith("pd") or "cc0" in low or (low.startswith("cc by") and "sa" not in low)):
            continue
        url = ii.get("thumburl") or ii.get("url")
        if not url or url in used or (ii.get("width") or 0) < min_w:
            continue
        desc = p.get("title", "") + " " + re.sub("<[^>]+>", " ", (meta.get("ImageDescription") or {}).get("value", ""))
        if not relevant(query, desc):
            continue
        if era and not in_era(_year((meta.get("DateTimeOriginal") or {}).get("value", "")), era):
            continue
        img_r = _get(url, timeout=30)
        if not img_r or img_r.status_code != 200:
            continue
        im = _as_image(img_r.content, min_w)
        if im:
            used.add(url)
            artist = (meta.get("Artist") or {}).get("value", "")
            artist = re.sub("<[^>]+>", "", artist).strip()[:80]
            return im, {"source": "Wikimedia Commons", "title": p.get("title"), "creator": artist,
                        "license": lic, "url": ii.get("descriptionurl") or url}
    return None


def pollinations(prompt, w, h, seed=None, allow_keyless=True):
    key = os.environ.get("POLLINATIONS_API_KEY", "").strip()
    q = urllib.parse.quote(prompt[:900], safe="")
    params = {"width": w, "height": h, "nologo": "true", "seed": seed or random.randint(1, 10**6), "model": "flux"}
    if key:
        for url in ("https://gen.pollinations.ai/image/" + q, "https://image.pollinations.ai/prompt/" + q):
            r = _get(url, params=params, headers={"Authorization": "Bearer " + key}, timeout=120)
            if r and r.status_code == 200:
                im = _as_image(r.content, 512)
                if im:
                    return im, {"source": "AI generated (Pollinations)", "license": "AI generated", "creator": "", "url": ""}
        return None
    if not allow_keyless:
        return None
    PACE_FILE.parent.mkdir(exist_ok=True)
    for attempt in range(2):
        last = float(PACE_FILE.read_text()) if PACE_FILE.exists() else 0
        wait = 46 - (time.time() - last)
        if wait > 0:
            time.sleep(wait)
        PACE_FILE.write_text(str(time.time()))
        r = _get("https://image.pollinations.ai/prompt/" + q, params=params, timeout=120)
        if r and r.status_code == 200:
            im = _as_image(r.content, 512)
            if im:
                return im, {"source": "AI generated (Pollinations)", "license": "AI generated", "creator": "", "url": ""}
    return None


PALETTES = [((18, 14, 30), (120, 40, 40)), ((8, 20, 34), (30, 90, 120)), ((24, 18, 10), (150, 100, 40)),
            ((10, 10, 10), (70, 70, 90)), ((20, 8, 8), (160, 60, 20))]


def procedural(label, w, h, seed=0):
    """A moody textured background with soft light shapes. Always available."""
    rnd = random.Random(seed)
    a, b = PALETTES[seed % len(PALETTES)]
    base = Image.new("RGB", (w, h), a)
    grad = Image.linear_gradient("L").resize((w, h)).rotate(rnd.choice([0, 30, 60, 120]), expand=False)
    base = Image.composite(Image.new("RGB", (w, h), b), base, grad)
    d = ImageDraw.Draw(base, "RGBA")
    for _ in range(14):
        r = rnd.randint(h // 10, h // 2); x = rnd.randint(-r, w); y = rnd.randint(-r, h)
        d.ellipse([x, y, x + r, y + r], fill=(255, 220, 180, rnd.randint(6, 22)))
    base = base.filter(ImageFilter.GaussianBlur(radius=w // 60))
    noise = Image.effect_noise((w // 2, h // 2), 28).resize((w, h)).convert("RGB")
    base = Image.blend(base, noise, 0.06)
    return base, {"source": "procedural", "license": "own", "creator": "", "url": ""}


def get_visual(spec, w, h, cache_dir, used, priority=("archive", "ai", "procedural"), seed=0,
               keyless_budget=None, style=""):
    """spec: {"search": "archive query", "prompt": "AI image prompt"} (either optional).
    Returns (path, credit)."""
    cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    if spec.get("file"):  # a hand-picked picture (path from the project root) with its credit in <name>.json beside it
        fp = Path(__file__).resolve().parent.parent / spec["file"]
        if fp.exists():
            cj = fp.with_suffix(".json")
            return fp, (json.loads(cj.read_text()) if cj.exists() else {"source": "", "license": "", "creator": "", "url": ""})
    tag = hashlib.md5(json.dumps([spec, w, h, seed], sort_keys=True).encode()).hexdigest()[:12]
    path = cache_dir / f"{tag}.jpg"; meta = cache_dir / f"{tag}.json"
    if path.exists() and meta.exists():
        return path, json.loads(meta.read_text())
    if spec.get("wiki"):  # the real thing first: the lead photo of that person's / event's own Wikipedia article
        wp, wc = portrait(spec["wiki"], cache_dir, spec["wiki"])
        if wp:
            return wp, wc
    got = None
    for src in priority:
        if src == "archive" and spec.get("search"):
            q = spec["search"]
            got = archive(q, used, era=spec.get("era"))
            words = q.split()
            if not got and len(words) > 2:  # broaden: keep the last 2 (usually the key nouns)
                q2 = " ".join(words[-2:])
                got = archive(q2, used, era=spec.get("era"))
        elif src == "ai" and (spec.get("prompt") or spec.get("search")):
            keyless_ok = keyless_budget is None or keyless_budget[0] > 0
            prompt = (spec.get("prompt") or spec["search"]) + (", " + style if style else "")
            got = pollinations(prompt, w if w >= h else 768, h if w >= h else 1344, seed + 7, allow_keyless=keyless_ok)
            if got and not os.environ.get("POLLINATIONS_API_KEY") and keyless_budget is not None:
                keyless_budget[0] -= 1
        elif src == "procedural":
            got = procedural(spec.get("search") or spec.get("prompt") or "", w, h, seed)
        if got:
            break
    if not got:
        print(f"[media] WARNING: no image found for {spec}; using an abstract background", flush=True)
        got = procedural("", w, h, seed)
    im, credit = got
    if credit.get("source") == "procedural":  # not cached, so the next run tries the internet again
        tmp = cache_dir / f"_proc_{tag}.jpg"; im.save(tmp, quality=90)
        return tmp, credit
    im.save(path, quality=92)
    meta.write_text(json.dumps(credit))
    return path, credit


if __name__ == "__main__":
    import sys
    used = set()
    p, c = get_visual({"search": " ".join(sys.argv[1:]) or "medieval manuscript"}, 1920, 1080, "/tmp/media_test", used)
    print(p, c)


def portrait(name, cache_dir, wiki_title=None):
    """A verified face: the lead image of the person's own English Wikipedia article, only if it is freely licensed.
    Returns (path, credit) or (None, None). Never falls back to a search result: a wrong face is worse than no face."""
    cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    tag = "portrait_" + re.sub(r"[^a-z0-9]+", "_", (wiki_title or name).lower()).strip("_")
    path, meta = cache_dir / f"{tag}.jpg", cache_dir / f"{tag}.json"
    if path.exists() and meta.exists():
        return path, json.loads(meta.read_text())
    try:
        api = "https://en.wikipedia.org/w/api.php"
        r = _get(api, params={"action": "query", "format": "json", "redirects": 1, "titles": wiki_title or name,
                              "prop": "pageimages|description", "piprop": "original|name", "pilicense": "free"}, timeout=25).json()
        page = next(iter(r["query"]["pages"].values()))
        if "original" not in page:
            return None, None
        fname = page["pageimage"]
        info = _get("https://commons.wikimedia.org/w/api.php", params={"action": "query", "format": "json", "titles": "File:" + fname,
                    "prop": "imageinfo", "iiprop": "extmetadata|url", "iiurlwidth": 960}, timeout=25).json()
        ii = next(iter(info["query"]["pages"].values())).get("imageinfo", [{}])[0]
        em = ii.get("extmetadata", {})
        lic = em.get("LicenseShortName", {}).get("value", "")
        if not re.search(r"public domain|^pd|cc0|cc[ -]by|free use|no restrictions", lic, re.I):
            return None, None
        resp = _get(ii.get("thumburl") or page["original"]["source"], timeout=40)
        if resp is None or resp.status_code != 200:  # rate limited: no face this run, try again next run (never work around it)
            print(f"[media] portrait of {name}: Wikimedia is rate-limiting; no face this run", flush=True)
            return None, None
        path.write_bytes(resp.content)
        artist = re.sub(r"<[^>]+>", "", em.get("Artist", {}).get("value", "")).strip()[:60]
        cred = {"source": "Wikimedia Commons", "title": "File:" + fname, "creator": artist, "license": lic,
                "url": "https://commons.wikimedia.org/wiki/File:" + fname.replace(" ", "_"), "person": page.get("title"),
                "person_desc": page.get("description", "")}
        meta.write_text(json.dumps(cred))
        return path, cred
    except Exception:
        return None, None
