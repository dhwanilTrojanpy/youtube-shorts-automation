#!/usr/bin/env python3
"""Angle finder: makes sure a topic is UNIQUE before we spend any time on it.

  .venv/bin/python tools/angle_finder.py "<broad topic>" [angles.json]
  .venv/bin/python tools/angle_finder.py --gaps subjects.json     demand (Wikipedia reads) vs supply (YouTube videos)

1. Crowding: searches YouTube (all time, by relevance) for the broad topic and counts how many videos already
   tell it, and how many views they hold. A crowded topic is never made "as is".
2. Fresh evidence: pulls the last 12 months of news about the topic (new studies, discoveries, data) from Google
   News, because a fresh fact is the easiest way to an angle nobody has covered yet.
3. Candidate angles (angles.json: ["title 1", "title 2", ...], written by the research agent from step 2 and from
   unanswered viewer questions): each is searched on YouTube; we count existing videos with the same angle
   (shared distinctive words >= 50%). PASS = at most 2 look-alikes in the top 20, otherwise FAIL.
Writes research/angles/<slug>.md/.json. Only PASS angles may become videos.
"""
import json, re, sys, time, urllib.parse
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import research  # noqa: E402

STOP = set("the a an of to in on and or for is was were be it this that with as at by from how why what who when did does do they their them we you your our its into about over than then just really ever most new".split())
OUT = ROOT / "research" / "angles"


def tok(t):
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in STOP and len(w) > 2}


def overlap(a, b):
    return len(a & b) / max(1, min(len(a), len(b)))


def yt(query, n):
    for attempt in range(3):
        try:
            return research.search(query, n, sp="")
        except Exception:
            time.sleep(10 * (attempt + 1))
    return []


def news(topic):
    q = urllib.parse.quote(f"{topic} (study OR discovery OR researchers OR archaeologists OR new data) when:365d")
    try:
        x = requests.get(f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en", timeout=20).text
    except Exception:
        return []
    items = re.findall(r"<item><title>(.*?)</title>.*?<pubDate>(.*?)</pubDate>.*?<source[^>]*>(.*?)</source>", x, re.S)
    return [{"title": re.sub(r"\s+-\s+[^-]+$", "", t), "date": d[5:16], "outlet": s} for t, d, s in items[:25]]


def wiki_views(title):
    import datetime as dt
    end = dt.date.today().replace(day=1) - dt.timedelta(days=1); start = (end - dt.timedelta(days=365)).replace(day=1)
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
           f"{urllib.parse.quote(title.replace(' ', '_'), safe='')}/monthly/{start:%Y%m%d}00/{end:%Y%m%d}00")
    for _ in range(3):
        try:
            j = requests.get(url, headers={"User-Agent": "faceless-research/1.0"}, timeout=20).json()
            return sum(i["views"] for i in j.get("items", []))
        except Exception:
            time.sleep(3)
    return 0


def gaps(subjects_file):
    """Demand vs supply: people read about it on Wikipedia (demand) but few YouTube videos tell it (supply)."""
    subs = json.loads(Path(subjects_file).read_text())
    rows = []
    for s in subs:
        demand = wiki_views(s)
        hits = yt(s, 20)[:20]
        S = tok(s)
        about = [h for h in hits if S <= tok(h["title"]) or overlap(S, tok(h["title"])) >= 0.99]
        big = [h for h in about if (h["view_count"] or 0) >= 100_000]
        rows.append({"subject": s, "wiki_views_year": demand, "videos_about_it": len(about), "big_videos": len(big),
                     "gap": round(demand / (1 + len(about) * 3 + len(big) * 10) / 1000, 1)})
        print(f"[gap] {s}: {demand:,} reads, {len(about)} videos ({len(big)} big)", flush=True)
        time.sleep(2)
    rows.sort(key=lambda r: -r["gap"])
    OUT.mkdir(parents=True, exist_ok=True)
    name = Path(subjects_file).stem
    (OUT / f"gaps_{name}.json").write_text(json.dumps(rows, indent=1))
    md = ["# Gap scan: subjects people read about but YouTube barely covers", "", "| Subject | Wikipedia reads (12 mo) | Videos about it (top 20) | Of them 100k+ | Gap score |", "|---|---|---|---|---|"]
    md += [f"| {r['subject']} | {r['wiki_views_year']:,} | {r['videos_about_it']} | {r['big_videos']} | {r['gap']} |" for r in rows]
    (OUT / f"gaps_{name}.md").write_text("\n".join(md)); print("\n".join(md))


def main():
    if sys.argv[1] == "--gaps":
        return gaps(sys.argv[2])
    topic = sys.argv[1]
    angles = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else []
    T = tok(topic)
    base = yt(topic, 40)
    same = [v for v in base if overlap(T, tok(v["title"])) >= 0.5]
    crowd = {"videos_checked": len(base), "same_topic": len(same), "views_on_topic": sum(v["view_count"] or 0 for v in same),
             "examples": [f"{v['title']} ({(v['view_count'] or 0):,} views, {v['channel']})" for v in sorted(same, key=lambda v: -(v['view_count'] or 0))[:8]]}
    fresh = news(topic)
    res = []
    for a in angles:
        A = tok(a)
        hits = yt(a, 20)[:20]
        alike = [h for h in hits if overlap(A, tok(h["title"])) >= 0.5]
        fresh_hook = any(len(A & tok(n["title"])) >= 2 for n in fresh)
        res.append({"angle": a, "lookalikes": len(alike), "pass": len(alike) <= 2, "fresh_evidence": fresh_hook,
                    "closest": [f"{h['title']} ({(h['view_count'] or 0):,})" for h in alike[:3]]})
        time.sleep(2)
    res.sort(key=lambda r: (not r["pass"], r["lookalikes"], not r["fresh_evidence"]))
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")[:60]
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"topic": topic, "crowding": crowd, "fresh_news": fresh, "angles": res}
    (OUT / f"{slug}.json").write_text(json.dumps(out, indent=1))
    md = [f"# Angle check: {topic}", "",
          f"**Crowding:** {crowd['same_topic']} of the top {crowd['videos_checked']} YouTube results already tell this topic "
          f"({crowd['views_on_topic']:,} views between them). " + ("Too crowded to make as is: needs a new angle." if crowd['same_topic'] >= 5 else "Room left."),
          "", "Already on YouTube:"] + [f"- {e}" for e in crowd["examples"]] + ["", "## Fresh evidence (last 12 months)"] + \
         [f"- {n['date']} · {n['outlet']}: {n['title']}" for n in fresh[:12]] + ["", "## Angles", "| Angle | Look-alikes in top 20 | Fresh evidence | Verdict |", "|---|---|---|---|"] + \
         [f"| {r['angle']} | {r['lookalikes']} | {'yes' if r['fresh_evidence'] else 'no'} | {'PASS' if r['pass'] else 'FAIL: ' + '; '.join(r['closest'][:2])} |" for r in res]
    (OUT / f"{slug}.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
