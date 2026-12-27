#!/usr/bin/env python3
"""Topic check: is a topic worth making? Numbers the owner can look at.
  .venv/bin/python tools/topic_check.py research/topics/<file>.json [--long]
Input: [{"topic": "...", "wiki": "Wikipedia article", "query": "YouTube search words"}]
For each: Wikipedia reads (12 months) = lasting public interest; YouTube videos uploaded in the last month on the query,
their median and best views = current demand (Shorts of 62 s or less; --long counts videos of 4 minutes or more instead); small-channel wins = can a new channel get views.
Writes a .md table and .json next to the input."""
import json, statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import research, angle_finder
LONG = "--long" in sys.argv


def check(t):
    wiki = angle_finder.wiki_views(t["wiki"])
    try:
        hits = research.search(t["query"], 15)
    except Exception as e:
        return dict(t, wiki_12mo=wiki, error=str(e)[:120])
    key = {w for w in t["query"].lower().split() if len(w) > 3}
    rel = [h for h in hits if ((h["duration"] or 0) >= 240 if LONG else 0 < (h["duration"] or 0) <= 62) and len(key & set(h["title"].lower().replace(",", " ").split())) >= 1]
    views = sorted(h["view_count"] for h in rel)
    top = max(rel, key=lambda h: h["view_count"]) if rel else None
    return dict(t, wiki_12mo=wiki, videos_last_month=len(rel), median_views=int(statistics.median(views)) if views else 0,
                best_views=top["view_count"] if top else 0, best_title=(top["title"][:70] if top else ""), best_channel=(top["channel"] if top else ""),
                over_100k=sum(v >= 100_000 for v in views))


def main(path):
    path = Path(path); rows = []
    for t in json.loads(path.read_text()):
        r = check(t); rows.append(r); print(json.dumps(r, ensure_ascii=False)[:300], flush=True); time.sleep(4)
    for r in rows:  # demand (what recent videos get) x lasting interest, divided by how many videos fight for it
        import math
        r["score"] = round(math.log10(1 + r.get("median_views", 0)) * 2 + math.log10(1 + r.get("wiki_12mo", 0)) + math.log10(1 + r.get("best_views", 0)) - 0.08 * r.get("videos_last_month", 0), 1)
    rows.sort(key=lambda r: -r["score"])
    path.with_suffix(".result.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    md = ["| Topic | Wikipedia reads (12 mo) | Videos last month | Median views | Best video | Over 100k | Score |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r['topic']} | {r.get('wiki_12mo', 0):,} | {r.get('videos_last_month', 0)} | {r.get('median_views', 0):,} | {r.get('best_views', 0):,} ({r.get('best_channel', '')}) | {r.get('over_100k', 0)} | {r['score']} |" for r in rows]
    path.with_suffix(".result.md").write_text("\n".join(md)); print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1])
