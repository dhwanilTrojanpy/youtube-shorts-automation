#!/usr/bin/env python3
"""Niche + competitor research (measures demand and engagement, not earnings) with real YouTube data (no API key needed).

Uses yt-dlp to read public YouTube search results and video metadata, then
computes KPIs per niche and per format (long vs Shorts):
  - views per day since upload (momentum)
  - outlier score = views / channel subscribers (are small channels winning?)
  - like rate and comment rate (engagement)
  - share of winning videos from small channels (<100k subs) = opportunity
  - estimated RPM range (from published 2026 niche RPM surveys, see config/niches.json)
It also downloads the first ~45 seconds of auto-captions of the top long videos
so we can study real hooks.

Usage:
  python tools/research.py                 # all niches in config/niches.json
  python tools/research.py --per 10        # videos per niche+format
  python tools/research.py --niche dark_history
Outputs: research/niche_report.md, research/niche_scores.json, research/videos.csv,
         research/hooks.md
"""
import argparse, csv, datetime as dt, json, math, os, re, statistics, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yt_dlp

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "research"
# sp filter: sort by view count, uploaded this month, videos only
SP_MONTH_TOP = "CAMSBAgEEAE%3D"
SP_YEAR_TOP = "CAMSBAgFEAE%3D"


def log(*a):
    print("[research]", *a, file=sys.stderr, flush=True)


def keep_awake():
    """Keep the Mac from going to sleep while this process runs (it ends by itself with the process).

    Why: on 2026-12-22 a KPI run of 8 videos took 17 minutes and a scan stood still for 15,
    because the idle Mac went into 'Maintenance Sleep' in the middle of the requests.
    Set KEEP_AWAKE=0 to switch it off. Does nothing on other systems.
    """
    if sys.platform != "darwin" or os.environ.get("KEEP_AWAKE") == "0":
        return None
    import subprocess
    try:
        return subprocess.Popen(["caffeinate", "-i", "-s", "-w", str(os.getpid())],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None


def ydl(opts=None):
    base = {"quiet": True, "no_warnings": True, "skip_download": True,
            "ignoreerrors": True, "socket_timeout": 20, "sleep_interval_requests": 1}
    base.update(opts or {})
    return yt_dlp.YoutubeDL(base)


def search(query, n, sp=SP_MONTH_TOP):
    url = "https://www.youtube.com/results?search_query=%s&sp=%s&hl=en&gl=US" % (
        query.replace(" ", "+").replace("#", "%23"), sp)
    with ydl({"extract_flat": True, "playlistend": n * 3}) as y:
        info = y.extract_info(url, download=False) or {}
    out = []
    for e in info.get("entries") or []:
        if not e or not e.get("id"):
            continue
        out.append({"id": e["id"], "title": e.get("title") or "",
                    "duration": e.get("duration") or 0,
                    "view_count": e.get("view_count") or 0,
                    "channel": e.get("channel") or ""})
    return out


def hashtag_shorts(tag, n):
    """Shorts listed on a hashtag's Shorts page (search filters hide Shorts)."""
    url = "https://www.youtube.com/hashtag/%s/shorts" % tag.strip("#").replace(" ", "")
    with ydl({"extract_flat": True, "playlistend": n}) as y:
        info = y.extract_info(url, download=False) or {}
    return [{"id": e["id"], "title": e.get("title") or "", "duration": 60, "view_count": 0,
             "channel": ""} for e in (info.get("entries") or []) if e and e.get("id")]


NON_EN = re.compile(r"(?i)\b(hindi|telugu|tamil|urdu|bangla|marathi|kannada|ka|ki|ke|hai|kaise|kya|kyun|aur|sach|asli|kissa|das|und|der|die|ist|el|los|las|por|que)\b")


def is_english(text):
    letters = [c for c in text if c.isalpha()]
    if not letters or sum(c.isascii() for c in letters) / len(letters) < 0.95:
        return False
    return len(NON_EN.findall(text)) < 2  # romanised Hindi / German / Spanish titles


def details(vid):
    for attempt in range(3):
        try:
            with ydl() as y:
                d = y.extract_info("https://www.youtube.com/watch?v=" + vid, download=False)
            if d:
                return d
        except Exception as e:  # network hiccup / 429
            log("retry", vid, e)
        time.sleep(3 * (attempt + 1))
    return None


def first_words_of_captions(d, seconds=45):
    """Return the spoken text of the first `seconds` from auto captions (json3)."""
    import requests
    caps = (d.get("subtitles") or {}).get("en") or (d.get("automatic_captions") or {}).get("en") or []
    url = next((c["url"] for c in caps if c.get("ext") == "json3"), None)
    if not url:
        return ""
    try:
        j = requests.get(url, timeout=20).json()
    except Exception:
        return ""
    words = []
    for ev in j.get("events", []):
        if ev.get("tStartMs", 0) > seconds * 1000:
            break
        for s in ev.get("segs") or []:
            t = s.get("utf8", "").replace("\n", " ")
            if t.strip():
                words.append(t)
    return re.sub(r"\s+", " ", "".join(words)).strip()


def kpis(d, today):
    views = d.get("view_count") or 0
    subs = d.get("channel_follower_count") or 0
    up = d.get("upload_date")
    age = 30
    if up:
        age = max(1, (today - dt.datetime.strptime(up, "%Y%m%d").date()).days)
    likes = d.get("like_count") or 0
    comments = d.get("comment_count") or 0
    return {
        "id": d.get("id"), "title": d.get("title"), "channel": d.get("channel"),
        "subs": subs, "views": views, "likes": likes, "comments": comments,
        "duration": d.get("duration") or 0, "age_days": age,
        "views_per_day": round(views / age, 1),
        "outlier": min(round(views / subs, 2), 1000) if subs else None,
        "like_rate": round(100 * likes / views, 2) if views else 0,
        "comment_rate": round(100 * comments / views, 3) if views else 0,
        "url": "https://youtu.be/" + (d.get("id") or ""),
    }


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else 0


def title_patterns(titles):
    n = max(1, len(titles))
    pat = {
        "has_number": sum(bool(re.search(r"\d", t)) for t in titles) / n,
        "question": sum("?" in t for t in titles) / n,
        "caps_word": sum(bool(re.search(r"\b[A-Z]{3,}\b", t)) for t in titles) / n,
        "why_how": sum(bool(re.match(r"(?i)(why|how|what)\b", t)) for t in titles) / n,
        "superlative": sum(bool(re.search(r"(?i)\b(most|worst|biggest|darkest|strangest|deadliest|craziest)\b", t)) for t in titles) / n,
        "avg_len_chars": sum(len(t) for t in titles) / n,
    }
    return {k: round(v, 2) for k, v in pat.items()}


def analyse_niche(key, cfg, per, today, hooks_out):
    rows = []
    for fmt in ("long", "short"):
        cands = []
        if fmt == "long":
            for q in cfg["queries"]["long"]:
                try:
                    found = search(q, per)
                    if len(found) < per:  # thin month: widen to this year
                        found += search(q, per, SP_YEAR_TOP)
                    cands += found
                except Exception as e:
                    log("search failed", q, e)
        else:
            for tag in cfg.get("short_hashtags", []):
                try:
                    cands += hashtag_shorts(tag, per * 2)
                except Exception as e:
                    log("hashtag failed", tag, e)
        seen, pick = set(), []
        for c in sorted(cands, key=lambda c: -(c["view_count"] or 0)):
            if c["id"] in seen or not is_english(c["title"]):
                continue
            if fmt == "long" and (c["duration"] or 0) < 240:
                continue
            seen.add(c["id"]); pick.append(c)
            if len(pick) >= per * (3 if fmt == "short" else 1):
                break
        with ThreadPoolExecutor(2) as ex:  # gentle pace: YouTube blocks fast scrapers for a few hours
            ds = [d for d in ex.map(details, [p["id"] for p in pick]) if d]
        ds = [d for d in ds if is_english(d.get("title") or "") and
              (d.get("language") or "").lower().startswith("en") and
              (d.get("channel_follower_count") or 0) < 5_000_000 and
              (fmt == "long") == ((d.get("duration") or 0) > 180)]
        if fmt == "short":  # keep the strongest Shorts by momentum
            ds.sort(key=lambda d: -(d.get("view_count") or 0))
            ds = ds[:per]
        for d in ds:
            r = kpis(d, today); r.update(niche=key, format=fmt)
            rows.append(r)
            if fmt == "long" and len([h for h in hooks_out if h["niche"] == key]) < 3:
                text = first_words_of_captions(d)
                if text:
                    hooks_out.append({"niche": key, "title": r["title"], "url": r["url"],
                                      "views": r["views"], "hook": text})
        log(f"{key}/{fmt}: {len([r for r in rows if r['format']==fmt])} videos")
    return rows


def score_niche(key, cfg, rows):
    longv = [r for r in rows if r["format"] == "long"]
    shortv = [r for r in rows if r["format"] == "short"]
    allv = longv + shortv
    small_win = (sum(1 for r in allv if r["subs"] and r["subs"] < 100_000) / len(allv)) if allv else 0
    rpm_lo, rpm_hi = cfg["rpm_usd"]
    m = {
        "niche": key, "label": cfg["label"],
        "long_median_views_per_day": med([r["views_per_day"] for r in longv]),
        "short_median_views_per_day": med([r["views_per_day"] for r in shortv]),
        "long_median_outlier": med([r["outlier"] for r in longv]),
        "short_median_outlier": med([r["outlier"] for r in shortv]),
        "median_like_rate_pct": med([r["like_rate"] for r in allv]),
        "median_comment_rate_pct": med([r["comment_rate"] for r in allv]),
        "small_channel_win_share": round(small_win, 2),
        "median_long_minutes": round(med([r["duration"] for r in longv]) / 60, 1),
        "rpm_estimate_usd": f"{rpm_lo}-{rpm_hi}",
        "production_ease": cfg["production_ease"],
        "ad_safety": cfg["ad_safety"],
        "title_patterns": title_patterns([r["title"] or "" for r in longv]),
        "sample_size": len(allv),
    }
    # Composite 0-100. Weights favour: money (RPM), demand (views/day),
    # opportunity (small channels winning / outliers), engagement, and how
    # easy + ad-safe it is to make with free tools.
    demand = min(1, math.log10(1 + m["long_median_views_per_day"]) / 5) * 0.6 + \
             min(1, math.log10(1 + m["short_median_views_per_day"]) / 6) * 0.4
    opportunity = min(1, small_win * 1.5) * 0.6 + min(1, (m["long_median_outlier"] or 0) / 5) * 0.4
    money = min(1, ((rpm_lo + rpm_hi) / 2) / 15)
    engage = min(1, m["median_like_rate_pct"] / 4) * 0.6 + min(1, m["median_comment_rate_pct"] / 0.3) * 0.4
    ease = (cfg["production_ease"] / 5) * 0.5 + (cfg["ad_safety"] / 5) * 0.5
    # RPM is an assumed figure from published surveys (not measured), so it gets a modest weight
    m["score"] = round(100 * (0.15 * money + 0.3 * demand + 0.25 * opportunity + 0.1 * engage + 0.2 * ease), 1)
    return m


def write_report(scores, rows, hooks):
    RES.mkdir(exist_ok=True)
    scores.sort(key=lambda s: -s["score"])
    (RES / "niche_scores.json").write_text(json.dumps(scores, indent=2))
    with open(RES / "videos.csv", "w", newline="") as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
    L = [f"# Niche research report ({dt.date.today()})", "",
         "Real YouTube data pulled with yt-dlp (top videos this month per search).",
         "Score = 15% money (assumed RPM from 2026 surveys) + 30% demand (views/day) + 25% opportunity (small channels winning)"
         " + 10% engagement + 20% ease/ad-safety with free tools.",
         "Filters: English titles and English audio only, channels under 5M subscribers, outlier capped at x1000.",
         "Note: this measures views and engagement, not earnings. Big channels with on-camera hosts can still appear; judge faceless fit by eye.", "",
         "| Rank | Niche | Score | RPM $ | Long views/day | Short views/day | Small-channel wins | Like % | Comment % | Typical long length |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for i, s in enumerate(scores, 1):
        L.append(f"| {i} | {s['label']} | {s['score']} | {s['rpm_estimate_usd']} | {s['long_median_views_per_day']:,} | "
                 f"{s['short_median_views_per_day']:,} | {int(s['small_channel_win_share']*100)}% | {s['median_like_rate_pct']} | "
                 f"{s['median_comment_rate_pct']} | {s['median_long_minutes']} min |")
    L += ["", "## Top performing videos per niche (study these)", ""]
    for s in scores:
        L.append(f"### {s['label']}")
        L.append(f"Title patterns (share of top titles): {s['title_patterns']}")
        top = sorted([r for r in rows if r["niche"] == s["niche"]], key=lambda r: -r["views_per_day"])[:6]
        for r in top:
            L.append(f"- [{r['format']}] **{r['title']}** ({r['channel']}, {r['subs']:,} subs) "
                     f"{r['views']:,} views, {r['views_per_day']:,}/day, outlier x{r['outlier']} {r['url']}")
        L.append("")
    (RES / "niche_report.md").write_text("\n".join(L))
    H = ["# Real hooks: first ~45 seconds of top videos", ""]
    for h in hooks:
        H += [f"## {h['title']} ({h['views']:,} views) [{h['niche']}]", h["url"], "", "> " + h["hook"][:900], ""]
    (RES / "hooks.md").write_text("\n".join(H))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per", type=int, default=20)
    ap.add_argument("--niche", action="append")
    a = ap.parse_args()
    cfg = json.loads((ROOT / "config" / "niches.json").read_text())
    today = dt.date.today()
    rows, scores, hooks = [], [], []
    for key, c in cfg.items():
        if a.niche and key not in a.niche:
            continue
        log("analysing", key)
        r = analyse_niche(key, c, a.per, today, hooks)
        rows += r
        if r:
            scores.append(score_niche(key, c, r))
    if not rows:
        log("No data collected. Check your internet connection, run: .venv/bin/yt-dlp -U, "
            "or if YouTube says 'confirm you're not a bot', wait a few hours and try again.")
        sys.exit(1)
    write_report(scores, rows, hooks)
    print(json.dumps([{k: s[k] for k in ("niche", "label", "score")} for s in scores], indent=1))
    log("wrote research/niche_report.md, niche_scores.json, videos.csv, hooks.md")


if __name__ == "__main__":
    main()
