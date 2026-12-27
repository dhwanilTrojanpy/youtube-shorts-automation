#!/usr/bin/env python3
"""Channel intelligence: finds the best and the fastest-growing channels in a category (and across YouTube's
trending searches), tracks them every week, and studies what they do best.

  .venv/bin/python tools/channel_intel.py scan <niche> [--channels 25]   discover + snapshot channels of a niche
  .venv/bin/python tools/channel_intel.py report <niche>                 ranking + what the winners do (markdown)
  .venv/bin/python tools/channel_intel.py thumbs <niche> [--n 40]        download top thumbnails for the thumbnail study

For each channel: subscribers (tracked week to week), median views of its latest 10 videos vs the 20 before
(momentum = growing or fading), hit rate (videos beating its own median by 3x), upload frequency, typical length,
title patterns, best videos. "Best" = most recent views; "growing" = high momentum or fast subscriber growth,
especially for small channels (the ones a new channel can learn the most from).
Public data only (yt-dlp), slow on purpose; stop if YouTube shows a bot check.
"""
import argparse, collections, datetime as dt, json, math, re, sqlite3, statistics as st, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import research  # noqa: E402

DB = ROOT / "data" / "kpis.db"
OUT = ROOT / "research" / "channels"


def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.executescript("""
    create table if not exists channels (channel_id text primary key, name text, url text, niche text, first_seen text);
    create table if not exists channel_snapshots (channel_id text, ts text, subs integer, recent_median integer,
        older_median integer, momentum real, hit_rate real, uploads_per_week real, median_minutes real, n_videos integer,
        top_videos text, recent_titles text, primary key(channel_id, ts));
    """)
    return c


def channel_videos(url, n=30):
    with research.ydl({"extract_flat": True, "playlistend": n}) as y:
        info = y.extract_info(url.rstrip("/") + "/videos", download=False) or {}
    out = []
    for e in info.get("entries") or []:
        if e and e.get("id"):
            thumbs = e.get("thumbnails") or []
            out.append({"id": e["id"], "title": e.get("title") or "", "views": e.get("view_count") or 0,
                        "duration": e.get("duration") or 0, "thumb": thumbs[-1]["url"] if thumbs else None})
    return out


def snapshot(c, niche, cid, name, url, first_vid=None):
    vids = channel_videos(url)
    if len(vids) < 6:
        return None
    long_ = [v for v in vids if (v["duration"] or 0) >= 180] or vids
    recent, older = long_[:10], long_[10:30]
    rm = st.median([v["views"] for v in recent]) if recent else 0
    om = st.median([v["views"] for v in older]) if older else rm
    own_med = st.median([v["views"] for v in long_]) or 1
    hits = [v for v in long_ if v["views"] >= 3 * own_med]
    d_new = research.details(long_[0]["id"]) or {}
    d_old = research.details(long_[min(9, len(long_) - 1)]["id"]) or {}
    subs = d_new.get("channel_follower_count") or 0
    try:
        days = (dt.datetime.strptime(d_new["upload_date"], "%Y%m%d") - dt.datetime.strptime(d_old["upload_date"], "%Y%m%d")).days
        upw = round(min(9, len(long_)) / max(1, days) * 7, 2)
    except Exception:
        upw = None
    snap = dict(channel_id=cid, ts=dt.date.today().isoformat(), subs=subs, recent_median=int(rm), older_median=int(om),
                momentum=round((rm + 1) / (om + 1), 2), hit_rate=round(len(hits) / len(long_), 2), uploads_per_week=upw,
                median_minutes=round(st.median([v["duration"] for v in long_]) / 60, 1),
                n_videos=len(vids), top_videos=json.dumps(sorted(long_, key=lambda v: -v["views"])[:5]),
                recent_titles=json.dumps([v["title"] for v in recent]))
    c.execute("insert or replace into channels values (?,?,?,?,coalesce((select first_seen from channels where channel_id=?),?))",
              (cid, name, url, niche, cid, snap["ts"]))
    c.execute("insert or replace into channel_snapshots values (:channel_id,:ts,:subs,:recent_median,:older_median,:momentum,"
              ":hit_rate,:uploads_per_week,:median_minutes,:n_videos,:top_videos,:recent_titles)", snap)
    c.commit()
    return snap


def scan(niche, max_channels=25):
    c = db()
    rows = c.execute("select channel, id, subs, views from videos where niche=? and kind='comp' and format='long' order by views desc", (niche,)).fetchall()
    seen, picked = set(), []
    for ch, vid, subs, views in rows:
        if ch and ch not in seen:
            seen.add(ch); picked.append((ch, vid))
    # mix: big winners + small channels with strong videos (growing ones are often small)
    small = [p for p in picked if (c.execute("select subs from videos where id=?", (p[1],)).fetchone()[0] or 0) < 300_000]
    order = picked[: max_channels // 2] + [p for p in small if p not in picked[: max_channels // 2]][: max_channels - max_channels // 2]
    for ch, vid in order:
        d = research.details(vid)
        if not d or not d.get("channel_url"):
            continue
        cid = d.get("channel_id") or d["channel_url"]
        try:
            s = snapshot(c, niche, cid, ch, d["channel_url"])
            print(f"[intel] {ch[:40]:40s} subs {s['subs'] if s else '?':>10} momentum {s['momentum'] if s else '?'}", flush=True)
        except Exception as e:
            print("[intel] skip", ch, e, file=sys.stderr)
        time.sleep(2)


def title_traits(titles):
    t = [x for x in titles if x]
    if not t:
        return {}
    f = lambda pat: round(sum(bool(re.search(pat, x)) for x in t) / len(t), 2)
    return {"question": f(r"\?"), "number": f(r"\d"), "caps_word": f(r"\b[A-Z]{3,}\b"), "how_why": f(r"(?i)^(how|why|what)\b"),
            "you_your": f(r"(?i)\byou(r)?\b"), "colon_or_dash": f(r"[:|\-–]"), "median_words": st.median([len(x.split()) for x in t])}


def report(niche):
    c = db()
    rows = c.execute("""select ch.name, ch.url, s.* from channel_snapshots s join channels ch using(channel_id)
                        where ch.niche=? and s.ts=(select max(ts) from channel_snapshots where channel_id=s.channel_id)""", (niche,)).fetchall()
    cols = ["name", "url"] + [d[0] for d in c.execute("select * from channel_snapshots limit 0").description]
    R = [dict(zip(cols, r)) for r in rows]
    for r in R:
        prev = c.execute("select subs, ts from channel_snapshots where channel_id=? and ts<? order by ts desc limit 1", (r["channel_id"], r["ts"])).fetchone()
        r["subs_growth_pct"] = round(100 * (r["subs"] - prev[0]) / max(1, prev[0]), 1) if prev and prev[0] else None
        # a channel whose older videos had ~0 views gives a meaningless 1000x+ ratio: no baseline = neutral 1x; cap at 10x
        mom = 1.0 if (r["older_median"] or 0) < 100 else min(r["momentum"], 10.0)
        r["growth_score"] = round(math.log1p(r["recent_median"]) * (mom ** 0.7) / math.log10(max(10, r["subs"] or 10)) * 3, 2)
    # keep only channels that really make this kind of content (search results bring noise)
    cfg = json.loads((ROOT / "config/niches.json").read_text()).get(niche, {})
    kw = {w for t in cfg.get("seed_topics", []) + cfg.get("queries", {}).get("long", []) + [cfg.get("label", "")]
          for w in re.findall(r"[a-z]{4,}", t.lower())} - {"explained", "story", "stories", "documentary", "video", "this", "week", "what", "with", "that"}
    kw |= set(cfg.get("keywords", []))
    def relevant(r):
        ts = json.loads(r["recent_titles"])
        ex = cfg.get("exclude", [])
        if ex and sum(any(e in t.lower() for e in ex) for t in ts) >= 2:
            return False
        return not kw or sum(any(k in t.lower() for k in kw) for t in ts) >= max(2, len(ts) * 0.3)
    R = [r for r in R if relevant(r)]
    best = sorted(R, key=lambda r: -r["recent_median"])[:10]
    # "growing" needs real viewers: under 1,000 median views a channel teaches us nothing yet
    growing = sorted([r for r in R if (r["subs"] or 0) < 1_000_000 and r["recent_median"] >= 1000], key=lambda r: -(r["subs_growth_pct"] or 0) * 2 - r["growth_score"])[:10]
    winners = best[:5] + [g for g in growing[:5] if g not in best[:5]]
    tops = [v for r in winners for v in json.loads(r["top_videos"])]
    md = [f"# Channel intelligence: {niche}", f"_{dt.date.today()}_ · {len(R)} channels tracked", "",
          "## Best channels now (median views of latest 10 long videos)", "| Channel | Subs | Recent median | Momentum | Hits | Uploads/wk | Length |", "|---|---|---|---|---|---|---|"]
    for r in best:
        md.append(f"| [{r['name']}]({r['url']}) | {r['subs']:,} | {r['recent_median']:,} | {r['momentum']}x | {r['hit_rate']:.0%} | {r['uploads_per_week']} | {r['median_minutes']} min |")
    md += ["", "## Fastest-growing (momentum, subscriber growth since last scan, small-channel bonus)", "| Channel | Subs | Sub growth | Momentum | Recent median |", "|---|---|---|---|---|"]
    for r in growing:
        md.append(f"| [{r['name']}]({r['url']}) | {r['subs']:,} | {str(r['subs_growth_pct']) + '%' if r['subs_growth_pct'] is not None else 'first scan'} | {r['momentum']}x | {r['recent_median']:,} |")
    md += ["", "## What the winners do", f"- Typical length: {st.median([r['median_minutes'] for r in winners]):.0f} min; uploads per week: {st.median([r['uploads_per_week'] or 0 for r in winners]):.1f}",
           f"- Title traits of their best videos: {title_traits([v['title'] for v in tops])}",
           f"- Title traits of everyone's latest videos: {title_traits([t for r in R for t in json.loads(r['recent_titles'])])}",
           "", "## Their biggest videos (study these: hook, thumbnail, structure)"]
    for v in sorted(tops, key=lambda v: -v["views"])[:15]:
        md.append(f"- {v['title']} - {v['views']:,} views - https://youtu.be/{v['id']}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"intel_{niche}.md").write_text("\n".join(md))
    (OUT / f"intel_{niche}.json").write_text(json.dumps({"best": best, "growing": growing, "top_videos": tops}, indent=1, default=str))
    print("\n".join(md))


def thumbs(niche, n=40):
    import requests
    c = db(); out = OUT / "thumbs" / niche; out.mkdir(parents=True, exist_ok=True)
    vids = []
    for (tv,) in c.execute("select top_videos from channel_snapshots s join channels ch using(channel_id) where ch.niche=?", (niche,)):
        vids += json.loads(tv)
    vids = sorted({v["id"]: v for v in vids}.values(), key=lambda v: -v["views"])[:n]
    for v in vids:
        p = out / f"{v['id']}.jpg"
        if not p.exists():
            r = requests.get(f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg", timeout=20)
            if r.ok:
                p.write_bytes(r.content)
        time.sleep(0.3)
    (out / "index.json").write_text(json.dumps(vids, indent=1))
    print(f"{len(vids)} thumbnails in {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["scan", "report", "thumbs"]); ap.add_argument("niche")
    ap.add_argument("--channels", type=int, default=25); ap.add_argument("--n", type=int, default=40)
    a = ap.parse_args()
    if a.cmd != "report":
        research.keep_awake()  # a scan stalls for minutes when the idle Mac goes to sleep
    {"scan": lambda: scan(a.niche, a.channels), "report": lambda: report(a.niche), "thumbs": lambda: thumbs(a.niche, a.n)}[a.cmd]()
