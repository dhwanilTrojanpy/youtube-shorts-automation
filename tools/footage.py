#!/usr/bin/env python3
"""Real video footage for faceless documentaries, from sources whose films are free to reuse.

Sources (all checked for licence):
  - Internet Archive, only these public-domain collections:
      prelinger (Prelinger Archives, public domain), universalnewsreels (Universal Newsreels 1929-1967,
      public domain), FedFlix (US government films, public domain)
  - NASA Image and Video Library (public domain, NASA media guidelines: no endorsement implied)
  - Wikimedia Commons videos (public domain / CC0 / CC BY only)
Optional (free key in .env): PEXELS_API_KEY, PIXABAY_API_KEY for modern stock B-roll.

Only a short clip is cut from each film (ffmpeg seeks over HTTP), so nothing large is downloaded.
"""
import hashlib, json, os, random, re, subprocess, sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import media  # noqa: E402  (throttle, relevance, env)

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "FacelessChannelBot/1.0 (personal research; contact via repo)"}
IA_COLLECTIONS = "(prelinger OR universalnewsreels OR FedFlix)"


def _probe_duration(url):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", url],
                       capture_output=True, text=True, timeout=60)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def internet_archive(query, era=None, rows=12):
    q = f"({query}) AND mediatype:movies AND collection:{IA_COLLECTIONS}"
    if era:
        q += f" AND year:[{era[0]} TO {era[1]}]"
    media._throttle("https://archive.org/")
    r = requests.get("https://archive.org/advancedsearch.php", headers=UA, timeout=40,
                     params={"q": q, "fl[]": ["identifier", "title", "year", "collection"], "rows": rows, "output": "json",
                             "sort[]": "downloads desc"})
    out = []
    for d in r.json().get("response", {}).get("docs", []):
        if not media.relevant(query, d.get("title", "")) and len(out) > 2:
            continue
        out.append({"source": "Internet Archive", "id": d["identifier"], "title": d.get("title", ""), "year": d.get("year"),
                    "page": f"https://archive.org/details/{d['identifier']}", "license": "Public domain"})
    return out


def ia_file(ident):
    media._throttle("https://archive.org/")
    files = requests.get(f"https://archive.org/metadata/{ident}/files", headers=UA, timeout=40).json().get("result", [])
    mp4 = [f for f in files if f.get("name", "").lower().endswith(".mp4")]
    mp4.sort(key=lambda f: (("512kb" not in f["name"]) and ("ia.mp4" not in f["name"]), -int(f.get("size", 0) or 0)))
    return f"https://archive.org/download/{ident}/{mp4[0]['name']}" if mp4 else None


def nasa(query):
    media._throttle("https://images-api.nasa.gov/")
    r = requests.get("https://images-api.nasa.gov/search", params={"q": query, "media_type": "video"}, timeout=40)
    out = []
    for it in r.json().get("collection", {}).get("items", [])[:10]:
        d = it["data"][0]
        out.append({"source": "NASA", "id": d["nasa_id"], "title": d.get("title", ""), "year": d.get("date_created", "")[:4],
                    "page": f"https://images.nasa.gov/details/{d['nasa_id']}", "license": "Public domain (NASA)",
                    "href": it.get("href")})
    return out


def nasa_file(item):
    files = requests.get(item["href"], timeout=40).json()
    mp4 = [f for f in files if f.endswith(".mp4")]
    pref = [f for f in mp4 if "~medium" in f] or [f for f in mp4 if "~orig" in f] or mp4
    return pref[0].replace("http://", "https://") if pref else None


def commons_video(query):
    media._throttle("https://commons.wikimedia.org/")
    r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=40, params={
        "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{query} filetype:video",
        "gsrnamespace": 6, "gsrlimit": 15, "prop": "imageinfo", "iiprop": "url|extmetadata"})
    out = []
    for p in (r.json().get("query", {}).get("pages", {}) or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "")
        if not re.search(r"public domain|cc0|^cc by(?!.*sa)", lic, re.I):
            continue
        out.append({"source": "Wikimedia Commons", "id": p["title"], "title": p["title"], "url": ii.get("url"),
                    "page": ii.get("descriptionurl"), "license": lic,
                    "creator": re.sub(r"<[^>]+>", "", md.get("Artist", {}).get("value", ""))[:60]})
    return out


def pexels(query):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return []
    r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": key},
                     params={"query": query, "per_page": 8, "orientation": "landscape"}, timeout=40)
    out = []
    for v in r.json().get("videos", []):
        f = sorted([f for f in v["video_files"] if (f.get("width") or 0) >= 1280], key=lambda f: f["width"])
        if f:
            out.append({"source": "Pexels", "id": str(v["id"]), "title": query, "url": f[0]["link"], "page": v["url"],
                        "license": "Pexels License", "creator": v.get("user", {}).get("name", "")})
    return out


def cut_clip(url, out, start, seconds, w=1920, h=1080):
    vf = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,"
          f"eq=contrast=1.05:saturation=0.9")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}", "-i", url, "-t", f"{seconds:.2f}",
                        "-an", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                        str(out)], capture_output=True, text=True, timeout=300)
    return r.returncode == 0 and Path(out).exists() and Path(out).stat().st_size > 50_000


def get_footage(spec, cache_dir, seconds=6.0, used=None, seed=0, w=1920, h=1080):
    """spec: {"footage": "query", "era": [1920, 1940], "source": "nasa"|"archive"|"commons"|"pexels" (optional)}
    Returns (clip_path, credit) or (None, None)."""
    used = used if used is not None else set()
    query = spec["footage"]; era = spec.get("era")
    cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    tag = hashlib.md5(json.dumps([query, era, seconds, seed, w, h]).encode()).hexdigest()[:12]
    out = cache_dir / f"clip_{tag}.mp4"; meta = out.with_suffix(".json")
    if out.exists() and meta.exists():
        return out, json.loads(meta.read_text())
    order = {"nasa": [nasa], "archive": [internet_archive], "commons": [commons_video], "pexels": [pexels]}.get(
        spec.get("source"), [internet_archive, commons_video, nasa, pexels])
    rnd = random.Random(seed)
    for fn in order:
        try:
            cands = fn(query, era) if fn is internet_archive else fn(query)
        except Exception as e:
            print(f"[footage] {fn.__name__}: {e}")
            continue
        for c in cands:
            if c["id"] in used:
                continue
            try:
                url = c.get("url") or (ia_file(c["id"]) if c["source"] == "Internet Archive" else nasa_file(c))
                if not url:
                    continue
                dur = _probe_duration(url)
                if dur < seconds + 2:
                    continue
                start = rnd.uniform(min(8, dur * 0.1), max(min(8, dur * 0.1) + 0.1, dur - seconds - 5))
                if cut_clip(url, out, start, seconds, w, h):
                    used.add(c["id"])
                    cred = {k: c.get(k) for k in ("source", "title", "page", "license", "creator", "year")}
                    cred["clip_start"] = round(start, 1)
                    meta.write_text(json.dumps(cred))
                    return out, cred
            except Exception as e:
                print(f"[footage] {c['id']}: {e}")
    return None, None


# ---------------------------------------------------------------------------------------------
# Your Channel additions (2026-12-23): fetch_clip (named clip, licence gate, own audio kept)
# and log_source (a row in the project's sources.md). Nothing above this line was changed.
# ---------------------------------------------------------------------------------------------
import datetime, time, urllib.parse  # noqa: E402

IA_PD_COLLECTIONS = {"prelinger", "universalnewsreels", "fedflix"}  # same three as IA_COLLECTIONS above
NASA_MEDIA_RULES = "https://www.nasa.gov/nasa-brand-center/images-and-media/"
BUSY_WAIT = 30          # seconds; one wait per source, then that source is given up for this run
_GAVE_UP = set()        # sources that answered 429 / "too busy" twice
_WAITED = set()
# NOT used, on purpose: C-SPAN (not public domain), DVIDS (needs an API key: owner step in MANUAL_STEPS.md)
BANNED_HOSTS = ("c-span.org", "cspan.org", "dvidshub.net")


class SourceBusy(Exception):
    pass


def license_ok(text, url=""):
    """Licence gate. Returns (ok, reason). Accepts only public domain, CC0, CC BY, CC BY-SA and
    US government works. NC, ND, anything else, unknown or missing is rejected."""
    t = re.sub(r"<[^>]+>", " ", f"{text or ''} {url or ''}").lower().strip()
    if not t:
        return False, "no licence given"
    if re.search(r"\bnc\b|\bnd\b|non-?commercial|no ?deriv|all rights reserved|fair use|not (in the )?public domain"
                 r"|copyrighted|\bgfdl\b|\bgnu\b", t):
        return False, f"licence not allowed: {text or url}"
    if re.search(r"public domain|publicdomain|\bcc0\b|\bpdm\b|^pd\b|\bpd-", t):
        return True, "public domain / CC0"
    if re.search(r"u\.?s\.? ?gov(ernment)?( work)?|usgov|work of the (united states|u\.s\.|us) (federal )?government", t):
        return True, "US government work"
    if re.search(r"\bcc[ -]by([ -]sa)?\b|creativecommons\.org/licenses/by(-sa)?/", t):
        return True, "CC BY / CC BY-SA"
    return False, f"licence not recognised: {text or url}"


def _busy_get(source, url, **kw):
    """One polite request. On 429 / 503 / 'too busy': wait 30 s once for that source, try again,
    then give the source up (SourceBusy). Never anything cleverer than waiting."""
    if source in _GAVE_UP:
        raise SourceBusy(f"{source} was busy earlier in this run; not asked again")
    kw.setdefault("timeout", 40)
    kw.setdefault("headers", UA)
    for attempt in (0, 1):
        media._throttle(url)
        r = requests.get(url, **kw)
        busy = r.status_code in (429, 503)
        if not busy and r.status_code == 200 and "json" in r.headers.get("content-type", ""):
            try:
                err = r.json().get("error") if isinstance(r.json(), dict) else None
            except ValueError:
                err = None
            busy = bool(err) and bool(re.search(r"busy|ratelimit|maxlag", json.dumps(err), re.I))
        if not busy:
            return r
        if attempt == 0 and source not in _WAITED:
            _WAITED.add(source)
            print(f"[footage] {source} is busy (HTTP {r.status_code}); waiting {BUSY_WAIT} s once", flush=True)
            time.sleep(BUSY_WAIT)
            continue
        break
    _GAVE_UP.add(source)
    raise SourceBusy(f"{source} is busy or rate-limiting; given up for this run")


def _clean(s, n=200):
    if isinstance(s, list):
        s = ", ".join(str(x) for x in s)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(s or ""))).strip()[:n]


def _today():
    return datetime.date.today().isoformat()


def _probe(url_or_path):
    """{"duration": float, "has_audio": bool, "w": int, "h": int} via ffprobe (reads only the header)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-user_agent", UA["User-Agent"], "-show_entries",
                        "format=duration:stream=codec_type,width,height", "-of", "json", str(url_or_path)]
                       if str(url_or_path).startswith("http") else
                       ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                        "-of", "json", str(url_or_path)], capture_output=True, text=True, timeout=90)
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        j = {}
    st = j.get("streams", [])
    v = next((s for s in st if s.get("codec_type") == "video"), {})
    try:
        dur = float(j.get("format", {}).get("duration") or 0)
    except ValueError:
        dur = 0.0
    return {"duration": dur, "has_audio": any(s.get("codec_type") == "audio" for s in st),
            "w": v.get("width"), "h": v.get("height"), "stderr": r.stderr[-300:]}


def cut_fit(url, out, start, seconds, w=1920, h=1080, keep_audio=True):
    """Cut `seconds` from `start` to H.264 (+ AAC when keep_audio) at w x h. The whole picture is
    kept: bars are added (letterbox / pillarbox), nothing is stretched, cropped or graded.
    Returns (ok, stderr)."""
    vf = f"scale='if(gt(sar,0),iw*sar,iw)':ih,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=30"
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    if str(url).startswith("http"):
        cmd += ["-user_agent", UA["User-Agent"]]
    cmd += ["-ss", f"{start:.2f}", "-i", str(url), "-t", f"{seconds:.2f}", "-map", "0:v:0"]
    cmd += ["-map", "0:a:0?", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"] if keep_audio else ["-an"]
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(out)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        Path(out).unlink(missing_ok=True)
        return False, "the film file streams too slowly (stopped after 180 s)"
    ok = r.returncode == 0 and Path(out).exists() and Path(out).stat().st_size > 20_000
    if not ok:
        Path(out).unlink(missing_ok=True)
    return ok, r.stderr[-400:]


# ---- resolvers: each returns a candidate dict or raises ValueError("why it was rejected") ----

def _commons_item(title):
    title = title if title.lower().startswith("file:") else "File:" + title
    r = _busy_get("Wikimedia Commons", "https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "format": "json", "titles": title, "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime|size"})
    page = next(iter((r.json().get("query", {}).get("pages") or {"-1": {}}).values()))
    ii = (page.get("imageinfo") or [None])[0]
    if not ii:
        raise ValueError(f"Wikimedia Commons has no file called {title}")
    md = ii.get("extmetadata", {})
    g = lambda k: _clean(md.get(k, {}).get("value", ""))
    if not (ii.get("mime", "").startswith("video/") or ii.get("mime") in ("application/ogg",)):
        raise ValueError(f"{title} is not a video ({ii.get('mime')})")
    lic, lic_url = g("LicenseShortName"), g("LicenseUrl")
    ok, why = license_ok(lic, lic_url)
    if not ok:
        raise ValueError(why)
    return {"title": g("ObjectName") or page.get("title", title), "source": "Wikimedia Commons",
            "creator": g("Artist")[:120], "license": lic, "license_url": lic_url,
            "url": ii.get("descriptionurl"), "media_url": ii.get("url"),
            "date": g("DateTimeOriginal") or g("DateTime"), "id": page.get("title", title)}


def _commons_search(query, n=6):
    r = _busy_get("Wikimedia Commons search", "https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "format": "json", "list": "search", "srsearch": f"{query} filetype:video",
        "srnamespace": 6, "srlimit": 15})
    hits = [s["title"] for s in r.json().get("query", {}).get("search", [])]
    return [t for t in hits if media.relevant(query, t)][:n] or hits[:2]


def _ia_item(ident, file=None):
    r = _busy_get("Internet Archive", f"https://archive.org/metadata/{ident}")
    j = r.json()
    md = j.get("metadata") or {}
    if not md:
        raise ValueError(f"the Internet Archive has no item called {ident}")
    if md.get("mediatype") != "movies":
        raise ValueError(f"{ident} is not a film (mediatype {md.get('mediatype')})")
    if j.get("is_dark") or md.get("access-restricted-item") == "true":
        raise ValueError(f"{ident} is access-restricted")
    cols = md.get("collection") or []
    cols = [cols] if isinstance(cols, str) else cols
    lic_url = _clean(md.get("licenseurl"))
    rights = _clean(md.get("rights")) or _clean(md.get("possible-copyright-status"))
    pd_col = [c for c in cols if c.lower() in IA_PD_COLLECTIONS]
    if lic_url or rights:
        ok, why = license_ok(rights, lic_url)
        # a stated licence that fails the gate wins over the collection: when unsure, reject
        if not ok and not (pd_col and not lic_url and not re.search(r"not allowed", why)):
            raise ValueError(f"{ident}: {why}")
        lic = (rights[:80] or "Creative Commons") if ok else f"Public domain ({pd_col[0]} collection)"
        if ok and lic_url and "creativecommons.org" in lic_url:
            m = re.search(r"creativecommons\.org/(licenses|publicdomain)/([a-z-]+)/?([\d.]+)?", lic_url)
            if m:
                lic = ("CC0" if m.group(2) == "zero" else "Public domain") if "publicdomain" in m.group(0) \
                    else f"CC {m.group(2).upper()} {m.group(3) or ''}".strip()
    elif pd_col:
        lic = f"Public domain ({pd_col[0]} collection)"
    else:
        raise ValueError(f"{ident}: no licence stated and not in a known public-domain collection (collections: {', '.join(cols[:4])})")
    files = j.get("files", [])
    if file:
        pick = next((f for f in files if f.get("name") == file), None)
        if not pick:
            raise ValueError(f"{ident} has no file called {file}")
    else:
        vids = [f for f in files if f.get("name", "").lower().endswith((".mp4", ".webm", ".ogv", ".mpeg", ".mpg", ".mov", ".avi", ".mkv"))
                and f.get("private") != "true"]
        mp4 = [f for f in vids if f["name"].lower().endswith(".mp4")] or vids
        # the archive's own h.264 files first (they stream well: ffmpeg reads only the part it needs),
        # then the plain <identifier>.mp4, then the rest by size; the small 512kb file last
        def rank(f):
            n = f["name"].lower(); fmt = (f.get("format") or "").lower()
            return (0 if fmt.startswith("h.264") else 1 if n == f"{ident.lower()}.mp4" else 3 if "512kb" in n else 2,
                    -int(f.get("size", 0) or 0))
        mp4.sort(key=rank)
        pick = mp4[0] if mp4 else None
        if not pick:
            raise ValueError(f"{ident} has no video file")
    dl = lambda f: f"https://archive.org/download/{ident}/{urllib.parse.quote(f['name'])}"
    alts = [] if file else [dl(f) for f in mp4[1:3]]
    return {"title": _clean(md.get("title")) or ident, "source": "Internet Archive", "media_alts": alts,
            "creator": _clean(md.get("creator") or md.get("publisher") or md.get("sponsor"))[:120],
            "license": lic, "license_url": lic_url or "https://creativecommons.org/publicdomain/mark/1.0/",
            "url": f"https://archive.org/details/{ident}",
            "media_url": dl(pick),
            "date": _clean(md.get("date") or md.get("year")), "id": ident}


def _nasa_items(q, n=5):
    def search(params):
        r = _busy_get("NASA", "https://images-api.nasa.gov/search", params=dict(params, media_type="video"))
        return r.json().get("collection", {}).get("items", []) if r.status_code == 200 else []
    items = (search({"nasa_id": q}) if " " not in q.strip() else []) or search({"q": q})
    out = []
    for it in items[:n]:
        d = it["data"][0]
        out.append((d, it.get("href")))
    return out


def _nasa_item(d, href):
    text = f"{d.get('description', '')} {d.get('title', '')}"
    if re.search(r"©|\(c\)|copyright|all rights reserved|courtesy of|credit:(?!\s*nasa)", text, re.I):
        raise ValueError(f"NASA item {d.get('nasa_id')} mentions a third-party credit or copyright; not used")
    r = _busy_get("NASA", href or f"https://images-api.nasa.gov/asset/{d['nasa_id']}")
    j = r.json()
    files = j if isinstance(j, list) else [i.get("href", "") for i in j.get("collection", {}).get("items", [])]
    mp4 = [f for f in files if f.lower().endswith(".mp4")]
    pick = ([f for f in mp4 if "~orig" in f] or [f for f in mp4 if "~large" in f] or
            [f for f in mp4 if "~medium" in f] or mp4)
    if not pick:
        raise ValueError(f"NASA item {d.get('nasa_id')} has no mp4")
    return {"title": _clean(d.get("title")), "source": "NASA",
            "creator": _clean(d.get("photographer") or d.get("secondary_creator") or
                              ("NASA " + d["center"] if d.get("center") else "NASA"))[:120],
            "license": "Public domain (NASA, US government work)", "license_url": NASA_MEDIA_RULES,
            "url": f"https://images.nasa.gov/details/{d['nasa_id']}",
            "media_url": urllib.parse.quote(pick[0].replace("http://", "https://"), safe=":/~%"),
            "date": (d.get("date_created") or "")[:10], "id": d["nasa_id"]}


def _direct_item(spec):
    """A direct media address on some other site. Allowed only when the spec itself states a
    licence that passes the gate (for example a US government video) and names the item page,
    and the site's robots.txt allows automated access."""
    url = spec["url"]
    host = urllib.parse.urlparse(url).netloc.lower()
    ok, why = license_ok(spec.get("license"), spec.get("license_url"))
    if not ok:
        raise ValueError(f"{host}: {why}. For a direct address the spec must give 'license' (and 'source', 'page').")
    from capture_page import robots_allowed
    allowed, note = robots_allowed(url)
    if not allowed:
        raise ValueError(f"{host}: {note}; not fetched")
    return {"title": spec.get("title") or Path(urllib.parse.urlparse(url).path).name, "source": spec.get("source") or host,
            "creator": spec.get("creator", ""), "license": spec["license"], "license_url": spec.get("license_url", ""),
            "url": spec.get("page") or url, "media_url": url, "date": spec.get("date", ""), "id": url,
            "license_basis": "stated in the script, not read from the site"}


def _candidates(spec, notes=None):
    """Yields zero-argument functions, each resolving one candidate (so nothing is asked of a
    site until it is needed)."""
    if any(b in json.dumps(spec).lower() for b in BANNED_HOSTS):
        raise ValueError("C-SPAN is not public domain and DVIDS needs an API key (owner step): neither is used")
    if spec.get("commons"):
        yield lambda: _commons_item(spec["commons"]); return
    if spec.get("ia"):
        yield lambda: _ia_item(spec["ia"], spec.get("file")); return
    if spec.get("nasa"):
        found = _nasa_items(spec["nasa"])
        if not found:
            raise ValueError(f"NASA has no video for '{spec['nasa']}'")
        for d, href in found:
            yield lambda d=d, href=href: _nasa_item(d, href)
        return
    if spec.get("url"):
        u = spec["url"]; p = urllib.parse.urlparse(u); host = p.netloc.lower(); path = urllib.parse.unquote(p.path)
        if host.endswith("wikimedia.org") or host.endswith("wikipedia.org"):
            m = re.search(r"/wiki/(File:[^?#]+)", path)
            if not m and host == "upload.wikimedia.org":
                parts = [x for x in path.split("/") if x]
                name = parts[-2] if "transcoded" in parts else parts[-1]
                m = re.match(r"(.+)", "File:" + name)
            if not m:
                raise ValueError("not a Wikimedia Commons file address")
            yield lambda: _commons_item(m.group(1).replace("_", " ")); return
        if host.endswith("archive.org"):
            m = re.search(r"/(details|download|embed)/([^/]+)(?:/(.+))?", path)
            if not m:
                raise ValueError("not an Internet Archive item address")
            f = m.group(3) if m.group(1) == "download" else spec.get("file")
            yield lambda: _ia_item(m.group(2), f); return
        if host in ("images.nasa.gov", "images-assets.nasa.gov"):
            m = re.search(r"/(?:details|video)/([^/]+)", path)
            if not m:
                raise ValueError("not a NASA library address")
            for d, href in _nasa_items(m.group(1))[:1]:
                yield lambda d=d, href=href: _nasa_item(d, href)
            return
        yield lambda: _direct_item(spec); return
    if spec.get("query"):
        q = spec["query"]
        for src in spec.get("sources") or ["commons", "ia", "nasa"]:
            try:
                if src == "commons":
                    for t in _commons_search(q):
                        yield lambda t=t: _commons_item(t)
                elif src in ("ia", "archive"):
                    for c in internet_archive(q, spec.get("era"), rows=8)[:5]:
                        yield lambda c=c: _ia_item(c["id"])
                elif src == "nasa":
                    for d, href in _nasa_items(q):
                        if media.relevant(q, d.get("title", "") + " " + d.get("description", "")):
                            yield lambda d=d, href=href: _nasa_item(d, href)
                else:
                    print(f"[footage] unknown or unusable source '{src}' skipped", flush=True)
            except SourceBusy as e:
                print(f"[footage] {e}", flush=True)
                if notes is not None:
                    notes.append(str(e))
            except Exception as e:
                print(f"[footage] {src} search: {e}", flush=True)
                if notes is not None:
                    notes.append(f"{src} search: {e}")
        return
    raise ValueError("spec needs one of: url, commons, ia, nasa, query")


def fetch_clip(spec, cache_dir, seconds=8.0, keep_audio=True, w=1920, h=1080, used=None):
    """A named real clip, licence-checked, cut to H.264/AAC at w x h with bars (never stretched).

    spec, one of:
      {"url": "<item page or direct media address>"}       Commons / archive.org / images.nasa.gov pages are
                                                           understood; any other site also needs "license",
                                                           "source" and "page" in the spec
      {"commons": "File:Name.webm"}
      {"ia": "<archive.org identifier>", "file": "<optional file name>"}
      {"nasa": "<nasa_id or search words>"}
      {"query": "...", "sources": ["commons", "ia", "nasa"], "era": [1960, 1970]}
    optional: "start": seconds into the film (default 0).

    Returns (Path, credit) or (None, {"error": why, "rejected": [..]}).
    credit: title, source, creator, license, license_url, url (item page), media_url, date,
            fetched (today), has_audio, seconds, plus start, width, height, source_size, file.
    """
    used = used if used is not None else set()
    cache_dir = Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    key = {k: spec.get(k) for k in ("url", "commons", "ia", "file", "nasa", "query", "sources", "era", "start")}
    tag = hashlib.md5(json.dumps([key, seconds, keep_audio, w, h], sort_keys=True).encode()).hexdigest()[:12]
    out = cache_dir / f"real_{tag}.mp4"; meta = out.with_suffix(".json")
    if out.exists() and meta.exists():
        cred = json.loads(meta.read_text())
        if cred.get("media_url") not in used or not spec.get("query"):
            used.add(cred.get("media_url"))
            return out, cred
    rejected = []
    try:
        for resolve in _candidates(spec, rejected):
            try:
                c = resolve()
            except SourceBusy as e:
                rejected.append(str(e)); continue
            except ValueError as e:
                rejected.append(str(e)); continue
            except Exception as e:
                rejected.append(f"{type(e).__name__}: {e}"); continue
            ok, why = license_ok(c["license"], c["license_url"])  # every path passes the same gate
            if not ok:
                rejected.append(f"{c['id']}: {why}"); continue
            if spec.get("query") and (c["media_url"] in used or c["id"] in used):
                continue
            src = c["source"]
            if src in _GAVE_UP:
                rejected.append(f"{src} is busy; skipped"); continue
            for murl in [c["media_url"]] + list(c.get("media_alts") or []):
                media._throttle(murl)
                info = _probe(murl)
                if re.search(r"\b429\b|too many requests", info.get("stderr", ""), re.I):
                    if src in _WAITED:
                        _GAVE_UP.add(src); rejected.append(f"{src} is rate-limiting; given up"); continue
                    _WAITED.add(src)
                    print(f"[footage] {src} is rate-limiting the film file; waiting {BUSY_WAIT} s once", flush=True)
                    time.sleep(BUSY_WAIT)
                    info = _probe(murl)
                    if not info["duration"]:
                        _GAVE_UP.add(src); rejected.append(f"{src} is rate-limiting; given up"); continue
                dur = info["duration"]
                if dur <= 0.5:
                    rejected.append(f"{c['id']}: the film file could not be read ({info.get('stderr', '').strip()[:120]})"); continue
                if not info["w"]:
                    rejected.append(f"{c['id']}: the file has no picture (sound only)"); break
                if spec.get("query") and dur < seconds:
                    rejected.append(f"{c['id']}: only {dur:.1f} s long"); continue
                take = min(seconds, dur)
                start = max(0.0, min(float(spec.get("start") or 0), dur - take))
                want_audio = bool(keep_audio and info["has_audio"])
                done, err = cut_fit(murl, out, start, take, w, h, want_audio)
                if done and _probe(out)["duration"] < take - 0.6:
                    done, err = False, "the cut came out short (the film file did not stream fully)"
                    out.unlink(missing_ok=True)
                if not done:
                    rejected.append(f"{c['id']}: ffmpeg could not cut it ({err.strip()[:160]})"); continue
                res = _probe(out)
                cred = {k: c.get(k, "") for k in ("title", "source", "creator", "license", "license_url", "url", "date")}
                cred["media_url"] = murl
                if c.get("license_basis"):
                    cred["license_basis"] = c["license_basis"]
                cred.update({"fetched": _today(), "has_audio": res["has_audio"], "seconds": round(res["duration"], 2),
                             "start": round(start, 2), "width": w, "height": h,
                             "source_size": f"{info['w']}x{info['h']}", "file": str(out)})
                meta.write_text(json.dumps(cred, indent=2, ensure_ascii=False))
                used.add(murl); used.add(c["media_url"]); used.add(c["id"])
                return out, cred
    except SourceBusy as e:
        rejected.append(str(e))
    except ValueError as e:
        rejected.append(str(e))
    return None, {"error": rejected[-1] if rejected else "nothing found", "rejected": rejected,
                  "fetched": _today(), "spec": spec}


SOURCES_HEADING = "## Real material used (clips, photos, pages)"
SOURCES_HEAD = ("| What | Title | Source | Creator | Licence | URL | Media file | Date | Fetched |\n"
                "|---|---|---|---|---|---|---|---|---|")


def log_source(project_dir, credit, what="clip"):
    """Appends one row to <project>/sources.md (made with a header table if missing; an existing
    fact pack in that file is kept and the table goes in its own section). The same media_url is
    never written twice. Returns True when a row was added."""
    if not credit or not (credit.get("media_url") or credit.get("url")):
        return False
    path = Path(project_dir) / "sources.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text() if path.exists() else "# Sources\n"
    media_url = credit.get("media_url") or credit.get("url")
    if media_url in text:
        return False
    cell = lambda v: _clean(v, 160).replace("|", "/") or "-"
    lic = cell(credit.get("license"))
    if credit.get("license_url"):
        lic = f"[{lic}]({credit['license_url']})"
    row = "| " + " | ".join([cell(what), cell(credit.get("title")), cell(credit.get("source")), cell(credit.get("creator")),
                             lic, credit.get("url") or "-", media_url, cell(credit.get("date")),
                             cell(credit.get("fetched") or _today())]) + " |"
    lines = text.rstrip("\n").split("\n")
    if SOURCES_HEADING not in lines:
        lines += ["", SOURCES_HEADING, "", *SOURCES_HEAD.split("\n"), row]
    else:
        i = lines.index(SOURCES_HEADING) + 1
        last = i
        while i < len(lines) and not lines[i].startswith("#"):
            if lines[i].startswith("|"):
                last = i
            i += 1
        lines.insert(last + 1, row)
    path.write_text("\n".join(lines) + "\n")
    return True


if __name__ == "__main__":
    media.load_env()
    p, c = get_footage({"footage": " ".join(sys.argv[1:]) or "stock exchange"}, ROOT / ".cache/footage_test", 5)
    print(p, c)
