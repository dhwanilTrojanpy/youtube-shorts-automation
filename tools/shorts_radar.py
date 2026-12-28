#!/usr/bin/env python3
"""Shorts radar: which Shorts in a channel's genre are getting unusual views right now, and what they have in common.

  .venv/bin/python tools/shorts_radar.py <channel-key> [--channels 14] [--per 30]

Reads public pages only (yt-dlp), slowly on purpose. For every tracked channel of the niche (data/kpis.db, filled by
channel_intel.py) it reads the Shorts tab, newest first, and marks the outliers: Shorts with at least 3 times the views
of that channel's typical Short. It also reads the Shorts pages of the niche's hashtags and the channels found there.
Then a wide pass reads broad hashtag pages (any genre) for what all of YouTube is watching now; --no-wide skips it,
and a channel may name its own list as radar.wide_hashtags.

Writes research/reach/<date>_<channel-key>_radar.json and .md. The report is for learning topics, hooks and formats.
Nothing is downloaded and nothing may be copied: every Short we make is our own script, pictures and voice.
Stops early when YouTube shows a bot check or answers 429 (never bypass; the next run carries on).
"""
import datetime as dt
import json
import re
import sqlite3
import statistics as st
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import research  # noqa: E402

TAGS = {
    "news_explained": ["newsexplained", "technews", "ainews", "moneyexplained", "economyexplained", "sciencenews", "businessnews"],
    "ancient_civilizations": ["ancienthistory", "archaeology", "ancientegypt", "ancientrome", "historyfacts", "lostcivilizations",
                              "ancientmysteries"],
}


# the wide pass: broad pages that show what all of YouTube is watching, whatever the genre
WIDE = ["shorts", "trending", "viral", "news", "worldnews", "explained", "facts", "didyouknow", "history", "science",
        "space", "money", "business", "technology", "ai", "sports", "mystery", "storytime"]


STOP = set("the a an of in on to and for is are was were with this that it its from at by as how why what who when you your "
           "shorts short new vs be not no so than then they them their our we i my me do does did has have had will just "
           "about into over after before more most can".split())


# a hashtag page mixes in unrelated viral Shorts that only borrowed the tag: keep the ones that are really about the genre
ON_TOPIC = {
    "news_explained": r"(?i)\b(ai|chatgpt|openai|nvidia|apple|iphone|samsung|google|tesla|robot|chip|tech|price|prices|cost|money|"
                      r"dollar|economy|inflation|tax|tariff|bank|market|stock|billion|million|company|ceo|startup|science|nasa|"
                      r"space|study|scientists|energy|battery|explained|why|how)\b",
    "ancient_civilizations": r"(?i)\b(ancient|year[- ]old|years? old|bc|bce|roman|rome|egypt|egyptian|pyramid|pharaoh|mummy|tomb|"
                             r"maya|aztec|inca|greek|greece|viking|babylon|mesopotamia|sumer|persia|temple|ruins?|archaeolog\w*|"
                             r"discover\w*|excavat\w*|empire|civili[sz]ation|medieval|stone age|bronze age|artifact|artefact)\b",
}


class _Quiet:
    def debug(self, m): pass
    def warning(self, m): pass
    def error(self, m): pass  # "This channel does not have a shorts tab" is normal


def shorts_of(url, n):
    with research.ydl({"extract_flat": True, "playlistend": n, "logger": _Quiet()}) as y:
        info = y.extract_info(url.rstrip("/") + "/shorts", download=False) or {}
    out = []
    for pos, e in enumerate(info.get("entries") or []):
        if e and e.get("id") and e.get("view_count"):
            out.append({"id": e["id"], "title": e.get("title") or "", "views": int(e["view_count"]), "pos": pos})
    return out


def traits(title):
    t = title or ""
    return {"question": "?" in t, "number": bool(re.search(r"\d", t)), "how_why": bool(re.match(r"(?i)\s*(how|why|what|who)\b", t)),
            "you": bool(re.search(r"(?i)\byou(r)?\b", t)), "caps": bool(re.search(r"\b[A-Z]{4,}\b", t)),
            "words": len(re.findall(r"\w+", re.sub(r"#\w+", "", t)))}


def main():
    key = sys.argv[1]
    arg = lambda name, d: int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else d
    max_ch, per, per_tag = arg("--channels", 14), arg("--per", 30), arg("--per-tag", 14)
    cfg = json.loads((ROOT / f"config/channels/{key}.json").read_text())
    niche = cfg["niche_key"]
    radar = cfg.get("radar", {})                      # a channel may name its own hashtags and on-topic words
    if radar.get("hashtags"):
        TAGS[niche] = radar["hashtags"]
    if radar.get("on_topic"):
        ON_TOPIC[niche] = radar["on_topic"]
    research.keep_awake()
    import channel_intel
    db = channel_intel.db()                           # makes data/kpis.db and its tables on a first run
    rows = db.execute("""select c.name, c.url, coalesce(max(s.subs), 0) from channels c left join channel_snapshots s
                         on s.channel_id = c.channel_id where c.niche = ? group by c.channel_id order by 3 desc""", (niche,)).fetchall()
    # half big channels, half small ones: small channels with a runaway Short show what works without a brand name
    big, small = [r for r in rows if r[2] >= 300_000], [r for r in rows if r[2] < 300_000]
    picked = big[: max_ch // 2] + small[: max_ch - min(len(big), max_ch // 2)]
    own = (cfg.get("channel_url") or "").rstrip("/")
    found, chans, stopped, seen, extra = [], [], "", set(), {}
    for tag in TAGS.get(niche, []):
        try:
            ids = [r for r in research.hashtag_shorts(tag, per_tag) if r["id"] not in seen and (not r["title"] or research.is_english(r["title"]))]
        except Exception as e:  # noqa: BLE001
            if "429" in str(e):
                stopped = "stopped at a hashtag page: YouTube sent 429"; break
            continue
        kept = 0
        for r in ids:
            seen.add(r["id"])
            d = research.details(r["id"])
            if d is None:
                continue
            views, title = d.get("view_count") or 0, d.get("title") or ""
            if not (0 < (d.get("duration") or 0) <= 75) or not research.is_english(title) or not re.search(ON_TOPIC.get(niche, "."), title):
                continue
            age = None
            try:
                age = (dt.date.today() - dt.datetime.strptime(d["upload_date"], "%Y%m%d").date()).days
            except Exception:  # noqa: BLE001
                pass
            if d.get("channel_url"):
                extra[d["channel_url"]] = (d.get("channel") or "", max(views, extra.get(d["channel_url"], ("", 0))[1]))
            if views >= 50_000:
                kept += 1
                found.append({"id": r["id"], "title": title, "views": views, "channel": d.get("channel") or "",
                              "subs": d.get("channel_follower_count"), "x_channel_median": None, "age_days": age,
                              "views_per_day": round(views / max(1, age)) if age is not None else None,
                              "recent": age is not None and age <= 45, "pos": 0, "url": f"https://youtube.com/shorts/{r['id']}",
                              "source": f"#{tag}"})
            time.sleep(1)
        print(f"[radar] #{tag:28s} read {len(ids):2d} kept {kept}", flush=True)
    # the wide pass: no on-topic filter, a higher bar, and only Shorts young enough to still be a trend
    wide, wide_tags = [], ([] if "--no-wide" in sys.argv else radar.get("wide_hashtags") or WIDE)
    for tag in wide_tags:
        if stopped:
            break
        try:
            ids = [r for r in research.hashtag_shorts(tag, per_tag) if r["id"] not in seen and (not r["title"] or research.is_english(r["title"]))]
        except Exception as e:  # noqa: BLE001
            if "429" in str(e):
                stopped = "stopped at a wide hashtag page: YouTube sent 429"; break
            continue
        kept = 0
        for r in ids:
            seen.add(r["id"])
            d = research.details(r["id"])
            if d is None:
                continue
            views, title = d.get("view_count") or 0, d.get("title") or ""
            try:
                age = (dt.date.today() - dt.datetime.strptime(d["upload_date"], "%Y%m%d").date()).days
            except Exception:  # noqa: BLE001
                continue
            if not (0 < (d.get("duration") or 0) <= 180) or not research.is_english(title) or age > 30 or views < 200_000:
                continue
            kept += 1
            wide.append({"id": r["id"], "title": title, "views": views, "channel": d.get("channel") or "", "age_days": age,
                         "views_per_day": round(views / max(1, age)), "on_niche": bool(re.search(ON_TOPIC.get(niche, "."), title)),
                         "url": f"https://youtube.com/shorts/{r['id']}", "source": f"#{tag}"})
            time.sleep(1)
        print(f"[radar] wide #{tag:23s} read {len(ids):2d} kept {kept}", flush=True)
    wide.sort(key=lambda f: -f["views_per_day"])
    wide_words = {}
    for f in wide[:40]:
        for w in set(re.findall(r"[a-z][a-z'-]{2,}", re.sub(r"#\w+", "", f["title"].lower()))):
            if w not in STOP:
                wide_words[w] = wide_words.get(w, 0) + 1
    wide_common = [w for n, w in sorted([(n, w) for w, n in wide_words.items() if n >= 2], reverse=True)[:25]]

    # channels to read: the tracked ones of this niche, plus the channels whose Shorts topped this month's search
    todo = [(n, u, sb) for n, u, sb in picked] + [(n, u, None) for u, (n, _) in sorted(extra.items(), key=lambda kv: -kv[1][1])[:10]]
    done = set()
    for name, url, subs in todo:
        if stopped:
            break
        if not url or url.rstrip("/") == own or url in done:
            continue
        done.add(url)
        try:
            vids = shorts_of(url, per)
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "429" in msg or "confirm you" in msg.lower():
                stopped = f"stopped at {name}: YouTube asked for a check or sent 429"
            continue
        if len(vids) < 5:
            time.sleep(1); continue
        med = st.median(v["views"] for v in vids) or 1
        chans.append({"channel": name, "subs": subs, "shorts": len(vids), "median": int(med)})
        for v in vids:
            mult = v["views"] / med
            if mult >= 3 and v["views"] >= 20_000:
                row = {**v, "channel": name, "subs": subs, "x_channel_median": round(mult, 1), "recent": v["pos"] < 12,
                       "url": f"https://youtube.com/shorts/{v['id']}", "source": "channel"}
                if v["id"] in seen:
                    found[:] = [f for f in found if f["id"] != v["id"]]
                seen.add(v["id"]); found.append(row)
        print(f"[radar] {name[:36]:36s} shorts {len(vids):3d} median {int(med):>9,}", flush=True)
        time.sleep(2)
    # score: unusual for its channel beats big-channel size; recent beats old
    for f in found:
        f["score"] = round((f["x_channel_median"] or 3) * (1.5 if f["recent"] else 1) * (1 + min(f["views"], 5_000_000) / 5_000_000), 1)
        f.setdefault("age_days", None); f.setdefault("views_per_day", None)
        f["traits"] = traits(f["title"])
    found.sort(key=lambda f: -f["score"])
    top = found[:40]
    words = {}
    for f in top:
        for w in set(re.findall(r"[a-z][a-z'-]{2,}", re.sub(r"#\w+", "", f["title"].lower()))):
            if w not in STOP:
                words[w] = words.get(w, 0) + 1
    common = sorted([(n, w) for w, n in words.items() if n >= 2], reverse=True)[:25]
    share = lambda k: round(sum(1 for f in top if f["traits"][k]) / max(1, len(top)), 2)
    summary = {"shorts_found": len(found), "channels_read": len(chans), "stopped": stopped,
               "title_traits_of_top": {k: share(k) for k in ("question", "number", "how_why", "you", "caps")},
               "median_title_words": st.median([f["traits"]["words"] for f in top]) if top else None,
               "repeated_words": [w for _, w in common]}
    day = dt.date.today().isoformat()
    out = ROOT / "research/reach"; out.mkdir(parents=True, exist_ok=True)
    (out / f"{day}_{key}_radar.json").write_text(json.dumps({"date": day, "channel": key, "niche": niche, "summary": summary,
                                                             "channels": chans, "outliers": top, "wide": wide[:40],
                                                             "wide_repeated_words": wide_common}, indent=1, ensure_ascii=False))
    md = [f"# Shorts radar: {cfg.get('channel_name', key)} ({niche})", f"_{day}_ · {len(TAGS.get(niche, []))} hashtag pages and {len(chans)} channel pages read · {len(found)} outlier Shorts"
          + (f" · {stopped}" if stopped else ""), "",
          "An outlier is a Short with at least 3 times the views of its own channel's typical Short, or a Short from the genre's hashtag pages with 50,000 views or more.",
          "Use it to learn topics, hooks and formats. Never copy a script, a picture or a clip.", "",
          "| Score | Views | x channel | Recent | Channel | Title |", "|---|---|---|---|---|---|"]
    for f in top[:25]:
        md.append(f"| {f['score']} | {f['views']:,} | {f['x_channel_median'] or '-'} | {'yes' if f['recent'] else ''} | {f['channel'][:28]} | "
                  f"[{f['title'][:80].replace('|', '/')}]({f['url']}) |")
    md += ["", "## What the top ones share", f"- Title traits: {summary['title_traits_of_top']}",
           f"- Typical title length: {summary['median_title_words']} words", f"- Words that repeat: {', '.join(summary['repeated_words'])}"]
    if wide_tags:
        md += ["", "## Trending across all of YouTube (any genre, last 30 days, fastest first)",
               f"_{len(wide_tags)} broad hashtag pages read · {len(wide)} Shorts with 200,000 views or more_", "",
               "Read this first when choosing a topic: the trend chooses the subject, the channel chooses the angle (`docs/TREND_FIRST.md`).", "",
               "| Views a day | Views | Age (days) | Near our genre | Found on | Channel | Title |", "|---|---|---|---|---|---|---|"]
        for f in wide[:30]:
            md.append(f"| {f['views_per_day']:,} | {f['views']:,} | {f['age_days']} | {'yes' if f['on_niche'] else ''} | {f['source']} | "
                      f"{f['channel'][:24]} | [{f['title'][:80].replace('|', '/')}]({f['url']}) |")
        md += ["", f"- Words that repeat across them: {', '.join(wide_common) or 'none'}"]
    (out / f"{day}_{key}_radar.md").write_text("\n".join(md) + "\n")
    print(json.dumps(summary, indent=1))
    print("[radar] wrote", out / f"{day}_{key}_radar.md")


if __name__ == "__main__":
    main()
