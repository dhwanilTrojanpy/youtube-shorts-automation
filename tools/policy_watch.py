#!/usr/bin/env python3
"""Watches YouTube's own rule pages and announcement feeds and reports anything that changed.

Official pages are fingerprinted (main text only); when one changes, the changed sentences are saved to
research/policy/ and to the KPI database, and the decision team must read them before the next video.
Third-party news (creator blogs, Reddit threads, tweets) is gathered by the /channel-autopilot skill with web
search, because those sites block scripts; it is treated as rumour until an official page confirms it.
"""
import datetime as dt, difflib, hashlib, json, re, sys
from html import unescape
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "policy"
UA = {"User-Agent": "FacelessChannelPolicyWatch/1.0 (personal project)", "Accept-Language": "en-US,en"}
PAGES = {
    "YPP channel monetization policies": "https://support.google.com/youtube/answer/1311392?hl=en",
    "YPP overview and eligibility": "https://support.google.com/youtube/answer/72851?hl=en",
    "Advertiser-friendly content guidelines": "https://support.google.com/youtube/answer/6162278?hl=en",
    "Altered or synthetic content disclosure": "https://support.google.com/youtube/answer/14328491?hl=en",
    "Community Guidelines": "https://www.youtube.com/howyoutubeworks/policies/community-guidelines/",
    "Spam, deceptive practices and scams": "https://support.google.com/youtube/answer/2801973?hl=en",
    "Misinformation policies": "https://support.google.com/youtube/answer/10834785?hl=en",
    "Copyright and fair use": "https://support.google.com/youtube/answer/9783148?hl=en",
    "Shorts monetization": "https://support.google.com/youtube/answer/12504220?hl=en",
    "Thumbnails policy": "https://support.google.com/youtube/answer/9229980?hl=en",
    "Made for kids": "https://support.google.com/youtube/answer/9528076?hl=en",
}
FEEDS = {
    "YouTube Official Blog": "https://blog.youtube/rss/",
    "Creator Insider (YouTube staff channel)": "https://www.youtube.com/feeds/videos.xml?channel_id=UCGg-UqjRgzhYDPJMr-9HXCg",
    "YouTube Creators channel": "https://www.youtube.com/feeds/videos.xml?channel_id=UCkRfArvrzheW2E7b6SVT7vQ",
}
KEYWORDS = re.compile(r"monetiz|partner program|ypp|inauthentic|repetitive|reused|\bai\b|synthetic|disclos|shorts|"
                      r"advertis|policy|guideline|demonetiz|strike|copyright|rpm|revenue|thumbnail|label", re.I)


def text_of(html):
    html = re.sub(r"(?is)<(script|style|nav|footer|header|noscript).*?</\1>", " ", html)
    main = re.search(r"(?is)<article.*?</article>", html) or re.search(r"(?is)<main.*?</main>", html)
    t = re.sub(r"(?s)<[^>]+>", "\n", main.group(0) if main else html)
    lines = [unescape(x).strip() for x in t.splitlines()]
    return "\n".join(x for x in lines if len(x) > 30)


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    state_p = OUT / "state.json"
    state = json.loads(state_p.read_text()) if state_p.exists() else {"pages": {}, "feeds": {}}
    today = str(dt.date.today()); report = [f"# Policy watch {today}", ""]
    changes = []
    for name, url in PAGES.items():
        try:
            t = text_of(requests.get(url, headers=UA, timeout=40).text)
        except Exception as e:
            report.append(f"- {name}: could not fetch ({e})"); continue
        h = hashlib.sha256(t.encode()).hexdigest()
        old = state["pages"].get(name)
        if old and old["hash"] != h:
            diff = [l[1:].strip() for l in difflib.unified_diff(old["text"].splitlines(), t.splitlines(), lineterm="", n=0)
                    if l.startswith("+") and not l.startswith("+++")]
            changes.append({"source": name, "url": url, "added": diff[:40]})
            report += [f"## CHANGED: {name}", url, ""] + [f"> {d}" for d in diff[:40]] + [""]
        elif not old:
            report.append(f"- {name}: baseline saved")
        else:
            report.append(f"- {name}: no change")
        state["pages"][name] = {"hash": h, "text": t, "checked": today}
    report += ["", "## Latest official announcements"]
    for name, url in FEEDS.items():
        try:
            x = requests.get(url, headers=UA, timeout=40).text
            items = []
            for blk in re.findall(r"(?s)<(?:item|entry)>(.*?)</(?:item|entry)>", x)[:12]:
                t = re.search(r"(?s)<title>(.*?)</title>", blk)
                l = re.search(r'<link[^>]*href="([^"]+)"', blk) or re.search(r"(?s)<link>(.*?)</link>", blk)
                if t:
                    items.append((t.group(1), l.group(1) if l else ""))
        except Exception as e:
            report.append(f"- {name}: could not fetch ({e})"); continue
        seen = set(state["feeds"].get(name, []))
        for title, link in items:
            title = unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", title)).strip()
            new = title not in seen
            flag = " **(relevant)**" if KEYWORDS.search(title) else ""
            if new and flag:
                changes.append({"source": name, "url": link.strip(), "added": [title]})
            report.append(f"- {'NEW ' if new and seen else ''}{name}: {title}{flag} {link.strip()}")
        state["feeds"][name] = [unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", t)).strip() for t, _ in items]
    state_p.write_text(json.dumps(state))
    (OUT / f"policy_{today}.md").write_text("\n".join(report))
    if changes:
        import sqlite3
        sys.path.insert(0, str(ROOT / "tools")); import kpi_engine
        c = kpi_engine.db()
        for ch in changes:
            c.execute("insert into policy values (?,?,?,?)", (today, ch["source"], " | ".join(ch["added"])[:2000], ch["url"]))
        c.commit()
    print(OUT / f"policy_{today}.md", f"{len(changes)} change(s)")
    return changes


if __name__ == "__main__":
    run()
