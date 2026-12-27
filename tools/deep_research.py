#!/usr/bin/env python3
"""Deep research beyond the first page of search results. Free sources, no keys, polite rate limits.

  interest   Wikipedia pageviews (daily, 18 months): how much the world is looking a subject up, and whether
             that interest is rising or falling (trend slope, last 30 days vs the year before)
  trending   Wikipedia's most-read articles of the last days (what people are curious about right now)
  demand     YouTube search autocomplete (what people actually type)
  audience   YouTube comments on top videos (yt-dlp): requests ("do a video on..."), questions, complaints,
             "part 2" demand, sentiment words
  papers     OpenAlex (250M research papers): studies on retention, hooks, thumbnails, the topic itself
  forums     Hacker News discussions (Algolia API)
Reddit, X/Twitter and Bluesky block scripted access, so the research skill reads them through Claude's web
search (site:reddit.com ...) instead. Nothing here logs in, scrapes behind a login, or bypasses a bot check.

Usage:
  .venv/bin/python tools/deep_research.py topic "Mississippi Bubble" "John Law"
  .venv/bin/python tools/deep_research.py trending
  .venv/bin/python tools/deep_research.py niche money_history      (scores every seed topic of a niche)
"""
import collections, datetime as dt, json, re, subprocess, sys, time, urllib.parse
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "deep"
UA = {"User-Agent": "FacelessChannelResearch/1.0 (personal research project)"}
_last = collections.defaultdict(float)


def _get(url, params=None, gap=1.0, **kw):
    host = urllib.parse.urlparse(url).netloc
    wait = gap - (time.time() - _last[host])
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.time()
    for i in range(3):
        r = requests.get(url, params=params, headers=UA, timeout=40, **kw)
        if r.status_code == 429:
            time.sleep(10 * (i + 1)); continue
        return r
    return r


# ---------------------------------------------------------------- Wikipedia
def wiki_title(q):
    r = _get("https://en.wikipedia.org/w/api.php", {"action": "query", "list": "search", "srsearch": q, "format": "json",
                                                     "srlimit": 1}, gap=0.5)
    hits = r.json().get("query", {}).get("search", [])
    return hits[0]["title"] if hits else None


def interest(q):
    """Pageviews for the best-matching Wikipedia article. Returns level and momentum."""
    t = wiki_title(q)
    if not t:
        return {"query": q, "article": None}
    end = dt.date.today() - dt.timedelta(days=1); start = end - dt.timedelta(days=540)
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
           f"{urllib.parse.quote(t.replace(' ', '_'), safe='')}/daily/{start:%Y%m%d}/{end:%Y%m%d}")
    items = []
    for k in range(3):
        try:
            items = _get(url, gap=0.6).json().get("items", []); break
        except ValueError:
            time.sleep(5 * (k + 1))
    v = [i["views"] for i in items]
    if len(v) < 60:
        return {"query": q, "article": t, "daily_avg_30d": sum(v[-30:]) / max(1, len(v[-30:]))}
    last30 = sum(v[-30:]) / 30; prev = sum(v[-395:-30]) / max(1, len(v[-395:-30]))
    last90 = sum(v[-90:]) / 90
    spikes = sorted(((x, items[i]["timestamp"][:8]) for i, x in enumerate(v)), reverse=True)[:3]
    return {"query": q, "article": t, "daily_avg_30d": round(last30), "daily_avg_90d": round(last90),
            "daily_avg_prev_year": round(prev), "momentum": round(last30 / max(1, prev), 2),
            "top_spike_days": [{"date": d, "views": x} for x, d in spikes]}


def trending(days=3, n=40):
    out = collections.Counter()
    skip = re.compile(r"^(Main_Page|Special:|Wikipedia:|Portal:|File:|Help:|Deaths_in|.xxx|Cleopatra|XXX)", re.I)
    for k in range(1, days + 1):
        d = dt.date.today() - dt.timedelta(days=k)
        r = _get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{d:%Y/%m/%d}", gap=0.3)
        if not r.ok:
            continue
        for a in r.json()["items"][0]["articles"]:
            if not skip.match(a["article"]):
                out[a["article"].replace("_", " ")] += a["views"]
    return [{"article": a, "views": v} for a, v in out.most_common(n)]


# ---------------------------------------------------------------- YouTube autocomplete + comments
def autocomplete(q):
    r = _get("https://suggestqueries.google.com/complete/search", {"client": "firefox", "ds": "yt", "q": q}, gap=0.7)
    try:
        return r.json()[1]
    except Exception:
        return []


REQ = re.compile(r"\b(make|do|cover|need|want|please)\b.{0,40}\b(video|part|episode|series)\b|\bpart ?2\b|\bnext (video|part)\b", re.I)
Q = re.compile(r"\?\s*$")
POS = re.compile(r"\b(love|amazing|great|best|fascinating|underrated|well done|subscribed|masterpiece)\b", re.I)
NEG = re.compile(r"\b(boring|wrong|inaccurate|ai voice|robot|clickbait|too long|dragged|misleading|fake)\b", re.I)


def comments(video_url, n=150):
    """Top comments of one video via yt-dlp (public, no login)."""
    r = subprocess.run([str(ROOT / ".venv/bin/yt-dlp"), "--skip-download", "--write-comments", "--no-warnings",
                        "--extractor-args", f"youtube:comment_sort=top;max_comments={n},all,0,0",
                        "--sleep-requests", "1", "-J", video_url], capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return {"url": video_url, "error": (r.stderr or "")[-200:]}
    cs = [c.get("text", "") for c in (d.get("comments") or [])]
    return {"url": video_url, "title": d.get("title"), "n": len(cs),
            "requests": [c[:200] for c in cs if REQ.search(c)][:15],
            "questions": [c[:200] for c in cs if Q.search(c)][:10],
            "positive_share": round(sum(bool(POS.search(c)) for c in cs) / max(1, len(cs)), 3),
            "negative_share": round(sum(bool(NEG.search(c)) for c in cs) / max(1, len(cs)), 3),
            "complaints": [c[:200] for c in cs if NEG.search(c)][:8],
            "top_liked": [c.get("text", "")[:200] for c in sorted(d.get("comments") or [], key=lambda c: -(c.get("like_count") or 0))[:8]]}


# ---------------------------------------------------------------- papers + forums
def papers(q, n=8):
    r = _get("https://api.openalex.org/works", {"search": q, "per-page": n, "sort": "relevance_score:desc",
                                                "select": "title,publication_year,cited_by_count,doi,abstract_inverted_index"}, gap=0.3)
    out = []
    for w in r.json().get("results", []):
        inv = w.get("abstract_inverted_index") or {}
        words = sorted(((p, k) for k, ps in inv.items() for p in ps))
        out.append({"title": w["title"], "year": w.get("publication_year"), "cited_by": w.get("cited_by_count"),
                    "doi": w.get("doi"), "abstract": " ".join(k for _, k in words)[:600]})
    return out


def forums(q, n=10):
    r = _get("https://hn.algolia.com/api/v1/search", {"query": q, "hitsPerPage": n, "tags": "story"}, gap=0.3)
    return [{"title": h["title"], "points": h.get("points"), "comments": h.get("num_comments"),
             "url": f"https://news.ycombinator.com/item?id={h['objectID']}"} for h in r.json().get("hits", [])]


# ---------------------------------------------------------------- reports
def topic_report(queries, top_videos=None):
    rep = {"queries": queries, "date": str(dt.date.today()), "interest": [], "autocomplete": {}, "papers": [], "forums": [],
           "comments": []}
    for q in queries:
        rep["interest"].append(interest(q))
        rep["autocomplete"][q] = autocomplete(q)
    rep["papers"] = papers(" ".join(queries[:2]))
    rep["forums"] = forums(queries[0])
    for u in (top_videos or [])[:4]:
        rep["comments"].append(comments(u))
    return rep


def niche_report(niche_key):
    niches = json.loads((ROOT / "config/niches.json").read_text())
    nd = niches[niche_key] if isinstance(niches, dict) else next(n for n in niches if n.get("key") == niche_key)
    seeds = nd.get("seed_topics") or nd.get("queries", {}).get("long", [])[:8]
    rows = []
    for s_ in seeds:
        try:
            rows.append(interest(s_))
        except Exception as e:
            rows.append({"query": s_, "error": str(e)[:100]})
    return {"niche": niche_key, "date": str(dt.date.today()), "topics": sorted(rows, key=lambda r: -(r.get("daily_avg_30d") or 0)),
            "papers": papers(nd.get("paper_query", niche_key.replace("_", " ") + " audience")),
            "autocomplete": {s: autocomplete(s) for s in seeds[:5]}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "trending"
    if cmd == "trending":
        res = trending(); name = f"trending_{dt.date.today()}"
    elif cmd == "niche":
        res = niche_report(sys.argv[2]); name = f"niche_{sys.argv[2]}"
    else:
        qs = sys.argv[2:]; vids = [q for q in qs if q.startswith("http")]; qs = [q for q in qs if not q.startswith("http")]
        res = topic_report(qs, vids); name = "topic_" + re.sub(r"\W+", "-", qs[0].lower())[:40]
    p = OUT / f"{name}.json"; p.write_text(json.dumps(res, indent=1)); print(p)
    print(json.dumps(res, indent=1)[:2500])


if __name__ == "__main__":
    main()
