#!/usr/bin/env python3
"""News radar: finds the most interesting news of the last 1-3 days across world, tech, science and business,
groups headlines into stories, checks how many independent outlets confirm each one, measures public interest
(Wikipedia spikes, Hacker News, YouTube demand) and flags ad-safety / policy risks.

Usage:
  .venv/bin/python tools/news_radar.py                 # all sections, writes research/news/radar_<date>.md/.json
  .venv/bin/python tools/news_radar.py --youtube        # also measure YouTube demand for the top stories (slower)

Sources (public, no keys): Google News RSS sections, GDELT 2.0 (65k outlets worldwide), Hacker News (Algolia),
Wikipedia most-read + pageview spikes. Reddit and X are read by the agents through web search (they block scripts).
Treat everything as leads: a story needs 3+ independent outlets, and facts are checked against primary sources.
"""
import collections, datetime as dt, html, json, math, re, sys, time, urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import deep_research as dr  # noqa: E402

OUT = ROOT / "research" / "news"
SECTIONS = {"world": "WORLD", "tech": "TECHNOLOGY", "science": "SCIENCE", "business": "BUSINESS", "top": None}
STOP = set("""a an the of to in on for and or but with from by at as is are was were be been it its this that these those
new says say said after over into about amid more than will can could may might up out his her their our your how why what
who when where vs us u.s report reports news update live first year years day week just not no now""".split())
# ad-safety: YouTube limits ads on tragedy, violence and some sensitive events; misinformation rules apply to breaking news
RED = re.compile(r"\b(killed|kills|dead|death toll|shooting|shooter|massacre|bomb(ing)?|terror\w*|suicide|rape|abuse[d]?|"
                 r"murder\w*|killing\w*|stabb\w*|hostage|beheaded|genocide|child sex|overdose)\b", re.I)
AMBER = re.compile(r"\b(war|strike[s]?|missile|attack\w*|election|vote|ballot|vaccine|covid|pandemic|protest\w*|riot\w*|"
                   r"cancer|drug|abortion|gun\w*|crash\w*|disaster|earthquake|flood\w*)\b", re.I)


def toks(t):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9\-']{2,}", t.lower()) if w not in STOP}


def google_news(section):
    base = "https://news.google.com/rss"
    url = (f"{base}/headlines/section/topic/{SECTIONS[section]}" if SECTIONS[section] else base) + "?hl=en-US&gl=US&ceid=US:en"
    try:
        root = ET.fromstring(dr._get(url, gap=1.0).content)
    except Exception as e:
        print("[news] google", section, e, file=sys.stderr); return []
    items = []
    for it in root.iter("item"):
        title = html.unescape(it.findtext("title") or "")
        src = it.find("source")
        outlet = (src.text if src is not None else title.rsplit(" - ", 1)[-1]).strip()
        title = title.rsplit(" - ", 1)[0]
        # related coverage of the same story is listed inside the description
        desc = html.unescape(it.findtext("description") or "")
        related = re.findall(r"<font[^>]*>([^<]+)</font>", desc)
        items.append(dict(title=title, outlet=outlet, url=it.findtext("link"), section=section,
                          ts=it.findtext("pubDate"), related_outlets=related))
    return items


def gdelt(query="", hours=48, n=75):
    q = query or "sourcelang:english"
    params = {"query": q if query else "sourcelang:english", "mode": "artlist", "maxrecords": n, "format": "json",
              "timespan": f"{hours}h", "sort": "hybridrel"}
    try:
        return dr._get("https://api.gdeltproject.org/api/v2/doc/doc", params=params, gap=5.0).json().get("articles", [])
    except Exception as e:
        print("[news] gdelt", e, file=sys.stderr); return []


def hn_front():
    try:
        hits = dr._get("https://hn.algolia.com/api/v1/search", params={"tags": "front_page", "hitsPerPage": 40}, gap=0.5).json()["hits"]
        return [dict(title=h["title"], points=h.get("points", 0), comments=h.get("num_comments", 0), url=h.get("url")) for h in hits]
    except Exception as e:
        print("[news] hn", e, file=sys.stderr); return []


def cluster(items):
    groups = []
    for it in items:
        t = toks(it["title"])
        if len(t) < 2:
            continue
        best, bs = None, 0
        for g in groups:
            j = len(t & g["toks"]) / max(1, len(t | g["toks"]))
            if j > bs:
                best, bs = g, j
        if best and (bs >= 0.28 or len(t & best["toks"]) >= 3):
            best["items"].append(it); best["toks"] |= t
        else:
            groups.append({"toks": set(t), "items": [it]})
    return groups


def score(groups, wiki_top, hn):
    wiki_arts = [(toks(w["article"]) - {x for x in toks(w["article"]) if x.isdigit()}, w.get("views", 0)) for w in wiki_top]
    out = []
    for g in groups:
        outlets = {i["outlet"] for i in g["items"]} | {o for i in g["items"] for o in i.get("related_outlets", [])}
        sections = {i["section"] for i in g["items"]}
        words = collections.Counter(w for i in g["items"] for w in toks(i["title"]))
        key = [w for w, _ in words.most_common(6)]
        allw = set(words)
        wiki = max([v for t, v in wiki_arts if t and t <= allw] + [0])
        hnm = [h for h in hn if len(toks(h["title"]) & set(key)) >= 2]
        hn_pts = sum(h["points"] for h in hnm)
        text = " ".join(i["title"] for i in g["items"])
        safety = "red" if RED.search(text) else "amber" if AMBER.search(text) else "green"
        s = (math.log1p(len(outlets)) * 2.0 + math.log1p(len(g["items"])) + 0.5 * len(sections)
             + 0.6 * math.log1p(wiki / 1000) + 0.5 * math.log1p(hn_pts / 50))
        s *= {"green": 1.0, "amber": 0.8, "red": 0.6}[safety]
        out.append(dict(headline=g["items"][0]["title"], keywords=key, outlets=sorted(outlets)[:12], n_outlets=len(outlets),
                        n_articles=len(g["items"]), sections=sorted(sections), wiki_signal=wiki, hn_points=hn_pts,
                        safety=safety, confirmed=len(outlets) >= 3, score=round(s, 2),
                        links=[i["url"] for i in g["items"][:4]], hn=[h["title"] for h in hnm[:2]]))
    return sorted(out, key=lambda r: -r["score"])


def youtube_demand(story):
    """How much YouTube is already covering it this week, and how well those videos do (views/day)."""
    import research
    q = " ".join(story["keywords"][:4])
    try:
        hits = research.search(q, 8, sp="EgIIAw%253D%253D")  # uploaded this week
    except Exception:
        hits = []
    ids = [h["id"] for h in hits]
    vpd = []
    for vid in ids[:5]:
        d = research.details(vid)
        if d and d.get("view_count") and d.get("timestamp"):
            days = max(0.3, (time.time() - d["timestamp"]) / 86400)
            vpd.append(d["view_count"] / days)
    vpd.sort()
    med = round(vpd[len(vpd) // 2]) if vpd else 0
    # coverage gap: lots of interest (outlets, Wikipedia, views per video) but few videos made about it
    interest = math.log1p(story.get("n_outlets", 0)) + math.log1p(story.get("wiki_signal", 0) / 1000) + math.log1p(med / 1000)
    return {"query": q, "videos_this_week": len(ids), "median_views_per_day": med, "gap": round(interest / (1 + len(ids)) * 3, 2)}


def gap(query):
    """Coverage gap for any topic, e.g. an ongoing famous story: python tools/news_radar.py --gap "topic words"."""
    import research
    out = {}
    for label, sp in (("this_week", "EgIIAw%253D%253D"), ("this_month", "EgIIBA%253D%253D")):
        try:
            hits = research.search(query, 12, sp=sp)
        except Exception:
            hits = []
        vpd = []
        for h in hits[:6]:
            d = research.details(h["id"])
            if d and d.get("view_count") and d.get("timestamp"):
                vpd.append(d["view_count"] / max(0.3, (time.time() - d["timestamp"]) / 86400))
        vpd.sort()
        out[label] = {"videos": len(hits), "median_views_per_day": round(vpd[len(vpd) // 2]) if vpd else 0}
    text = query
    out["safety"] = "red" if RED.search(text) else "amber" if AMBER.search(text) else "green"
    w, m = out["this_week"], out["this_month"]
    out["verdict"] = ("open: strong views, few videos" if m["median_views_per_day"] > 3000 and w["videos"] <= 5 else
                      "crowded" if w["videos"] >= 10 else "low demand" if m["median_views_per_day"] < 500 else "fair")
    return out


def run(with_youtube=False):
    items = []
    for sec in SECTIONS:
        items += google_news(sec)
    for a in gdelt():
        items.append(dict(title=a.get("title", ""), outlet=a.get("domain", ""), url=a.get("url"), section="gdelt", ts=a.get("seendate")))
    hn = hn_front()
    for h in hn[:25]:
        items.append(dict(title=h["title"], outlet="news.ycombinator.com", url=h["url"], section="tech-hn"))
    try:
        wiki_top = dr.trending(2, 40)
    except Exception:
        wiki_top = []
    stories = score(cluster(items), wiki_top, hn)
    if with_youtube:
        for s in stories[:8]:
            s["youtube"] = youtube_demand(s)
    OUT.mkdir(parents=True, exist_ok=True)
    day = dt.date.today().isoformat()
    (OUT / f"radar_{day}.json").write_text(json.dumps(stories[:60], indent=1))
    md = [f"# News radar {day}", "", f"{len(items)} headlines from Google News sections, GDELT and Hacker News, grouped into {len(stories)} stories.",
          "Safety: green = fine for ads; amber = sensitive, explain calmly, no graphic images; red = tragedy/violence/abuse: only with the owner's OK, in sensitive mode (config news_rules), expect limited ads.",
          "Gap = big public interest but few YouTube videos this week (needs --youtube). High gap = make it.",
          "Confirmed = 3+ independent outlets. Always verify facts against primary sources before scripting.", "",
          "| # | Story | Outlets | Sections | Wiki | HN | Safety | Score |", "|---|---|---|---|---|---|---|---|"]
    for i, s in enumerate(stories[:30], 1):
        md.append(f"| {i} | {s['headline'][:90]} | {s['n_outlets']} | {', '.join(s['sections'])} | {s['wiki_signal']:,} | {s['hn_points']} | {s['safety']} | {s['score']} |")
    (OUT / f"radar_{day}.md").write_text("\n".join(md))
    print("\n".join(md[:22]))
    return stories


if __name__ == "__main__":
    if "--gap" in sys.argv:
        print(json.dumps(gap(sys.argv[sys.argv.index("--gap") + 1]), indent=1))
    else:
        run("--youtube" in sys.argv)
