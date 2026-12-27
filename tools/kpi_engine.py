#!/usr/bin/env python3
"""KPI engine: tracks, models and predicts every KPI at every production step, and writes decisions.

Data (SQLite, data/kpis.db):
  videos      every competitor and own video seen: niche, channel, title, duration, upload time (UTC hour,
              weekday), tags, hashtags, description links, subs, views, likes, comments, format, kind (own/comp)
  snapshots   view/like/comment counts over time (growth curves -> views/day at day 1, 7, 28)
  predictions what we predicted for our own videos at each step (title score, swarm CTR/AVD, views/day)
  actuals     real results from YouTube Analytics (CTR, impressions, average view %, traffic sources,
              geography, subscribers gained) once the owner connects it
  decisions   every decision the team made and why
  policy      YouTube policy changes found by policy_watch.py

Commands:
  collect <niche> [--per 25]   pull fresh competitor videos (long + Shorts) for a niche into the database
  own <channel_url>            snapshot our own channel's public numbers
  analytics                    pull private YouTube Analytics for our videos (needs the owner's sign-in)
  model [niche]                fit what drives views/day now, and what changed vs the older videos (taste drift)
  times [niche]                best upload hours/weekdays (UTC + Eastern) from real performance + swarm
  predict plan.json            score title/thumbnail/hook/length options before production (model + swarm)
  calibrate                    compare our predictions with real results and re-tune the swarm
  decide <niche>               write data/decisions_<niche>.json: topics, formats, titles, tags, hashtags,
                               posting slots, series ideas, policy flags
  report                       markdown dashboard: research/kpi_dashboard.md
"""
import argparse, collections, datetime as dt, json, math, re, sqlite3, statistics, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
DB = ROOT / "data" / "kpis.db"

# Every step of production and the KPIs that judge it (what we predict before, what we measure after).
STEP_KPIS = {
    "topic":       {"predict": ["wikipedia_interest_30d", "interest_momentum", "competitor_views_per_day", "small_channel_win_rate"],
                    "measure": ["views_28d", "impressions", "browse_share"]},
    "series_plan": {"predict": ["part_demand_in_comments", "binge_rate_estimate"], "measure": ["playlist_starts", "end_screen_ctr", "returning_viewers"]},
    "title":       {"predict": ["title_model_score", "swarm_ctr", "length_chars<=60", "power_words"], "measure": ["ctr", "impressions_ctr_first_48h"]},
    "thumbnail":   {"predict": ["words<=4", "face_or_figure", "contrast", "swarm_ctr"], "measure": ["ctr", "ab_test_watch_time_share"]},
    "hook":        {"predict": ["hook_type_fit", "swarm_30s_retention", "first_line_words<=20"], "measure": ["retention_30s", "retention_1min"]},
    "script":      {"predict": ["reading_grade<=8", "words_per_minute", "open_loops", "uniqueness_vs_past"], "measure": ["avg_view_pct", "avg_view_duration"]},
    "voice":       {"predict": ["voice_gender_fit", "naturalness_check"], "measure": ["retention_curve_dips", "comment_complaints_about_voice"]},
    "visuals":     {"predict": ["visual_kinds_used", "seconds_per_shot", "footage_share", "real_vs_ai_share"], "measure": ["retention_dips_by_scene"]},
    "music":       {"predict": ["music_db_under_voice", "loudness_lufs"], "measure": ["comment_complaints_about_music"]},
    "captions":    {"predict": ["caption_accuracy_vs_audio", "words_per_caption"], "measure": ["subtitle_usage", "non_english_views_share"]},
    "description": {"predict": ["first_150_chars_keywords", "chapters>=3", "sources_listed", "links"], "measure": ["search_traffic_share"]},
    "tags":        {"predict": ["tag_overlap_with_top_videos", "chars<=500"], "measure": ["search_traffic_share", "suggested_traffic_share"]},
    "hashtags":    {"predict": ["hashtags_3", "hashtag_page_volume"], "measure": ["hashtag_page_views"]},
    "posting":     {"predict": ["best_hour_utc", "best_weekday", "audience_online_share"], "measure": ["views_first_24h", "ctr_first_24h"]},
    "shorts":      {"predict": ["loop_rate_estimate", "hook_1s", "length_sec"], "measure": ["viewed_vs_swiped", "subs_from_shorts", "long_video_clicks"]},
    "playlists":   {"predict": ["series_completeness"], "measure": ["playlist_watch_time", "session_starts"]},
    "community":   {"predict": ["question_in_pinned_comment"], "measure": ["comment_rate", "reply_rate", "sentiment"]},
    "policy":      {"predict": ["compliance_check_pass", "ad_friendly_words", "ai_disclosure_set"], "measure": ["yellow_icon", "limited_ads", "claims", "strikes"]},
    "revenue":     {"predict": ["niche_rpm_range"], "measure": ["rpm", "cpm", "monetized_playback_share"]},
    "growth":      {"predict": ["subs_per_1k_views"], "measure": ["subscribers_gained", "returning_viewers", "unique_viewers"]},
}

POWER = ["secret", "untold", "real", "truth", "why", "how", "never", "biggest", "worst", "collapse", "lost", "hidden",
         "dark", "strange", "insane", "nobody", "actually", "only", "first", "last", "most", "mystery", "forgotten"]


def db():
    DB.parent.mkdir(exist_ok=True)
    c = sqlite3.connect(DB)
    c.executescript("""
    create table if not exists videos(id text primary key, niche text, kind text, format text, channel text, title text,
      duration real, upload_ts integer, upload_hour integer, weekday integer, subs integer, views integer, likes integer,
      comments integer, tags text, hashtags text, desc_links integer, desc_len integer, chapters integer, first_seen text);
    create table if not exists snapshots(id text, ts text, views integer, likes integer, comments integer);
    create table if not exists predictions(id text, step text, metric text, value real, ts text, note text);
    create table if not exists actuals(id text, metric text, value real, ts text);
    create table if not exists decisions(ts text, niche text, decision text, why text);
    create table if not exists policy(ts text, source text, change text, url text);
    """)
    return c


# ---------------------------------------------------------------- collect
def _row(d, niche, kind, fmt):
    ts = d.get("timestamp") or d.get("release_timestamp")
    if not ts and d.get("upload_date"):
        ts = int(dt.datetime.strptime(d["upload_date"], "%Y%m%d").replace(tzinfo=dt.timezone.utc).timestamp())
    t = dt.datetime.fromtimestamp(ts, dt.timezone.utc) if ts else None
    desc = d.get("description") or ""
    return (d["id"], niche, kind, fmt, d.get("channel") or "", d.get("title") or "", d.get("duration") or 0,
            ts, t.hour if (t and d.get("timestamp")) else None, t.weekday() if t else None,
            d.get("channel_follower_count") or 0, d.get("view_count") or 0, d.get("like_count") or 0,
            d.get("comment_count") or 0, json.dumps(d.get("tags") or []),
            json.dumps(re.findall(r"#\w+", desc)[:15]), len(re.findall(r"https?://", desc)), len(desc),
            len(d.get("chapters") or []), dt.datetime.now(dt.timezone.utc).isoformat())


def collect(niche, per=25):
    import research
    cfg = json.loads((ROOT / "config/niches.json").read_text())[niche]
    c = db(); n = 0
    ids = []
    for q in cfg["queries"]["long"][:3]:
        for sp in (research.SP_MONTH_TOP, research.SP_YEAR_TOP):
            ids += [("long", v["id"]) for v in research.search(q, per // 2, sp) if (v.get("duration") or 0) >= 240]
    for tag in cfg.get("short_hashtags", [])[:3]:
        ids += [("short", v["id"]) for v in research.hashtag_shorts(tag, per // 2)]
    seen, todo = set(), []
    for fmt, vid in ids:
        if vid not in seen and not c.execute("select 1 from videos where id=? and first_seen > ?", (vid, (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).isoformat())).fetchone():
            seen.add(vid); todo.append((fmt, vid))
    print(f"[kpi] {niche}: {len(todo)} videos to read", flush=True)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as ex:
        got = list(ex.map(lambda fv: (fv[0], research.details(fv[1])), todo))
    for fmt, d in got:
        if not d or not research.is_english(d.get("title", "")):
            continue
        vid = d["id"]
        c.execute("insert or replace into videos values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", _row(d, niche, "comp", fmt))
        c.execute("insert into snapshots values (?,?,?,?,?)", (vid, dt.datetime.now(dt.timezone.utc).isoformat(),
                                                             d.get("view_count") or 0, d.get("like_count") or 0, d.get("comment_count") or 0))
        n += 1
    c.commit(); print(f"[kpi] {niche}: stored {n} videos")
    return n


def own(channel_url, niche="own"):
    import research
    with research.ydl({"extract_flat": True, "playlistend": 60}) as y:
        info = y.extract_info(channel_url.rstrip("/") + "/videos", download=False) or {}
    c = db()
    for e in info.get("entries") or []:
        d = research.details(e["id"])
        if d:
            c.execute("insert or replace into videos values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", _row(d, niche, "own", "long" if (d.get("duration") or 0) > 180 else "short"))
            c.execute("insert into snapshots values (?,?,?,?,?)", (d["id"], dt.datetime.now(dt.timezone.utc).isoformat(),
                                                                 d.get("view_count") or 0, d.get("like_count") or 0, d.get("comment_count") or 0))
    c.commit()


def analytics(days=90, channel=None):
    """Private metrics through the YouTube Analytics API (read-only). Needs secrets/<channel>/token.json, made the first
    time upload_youtube.py signs in (it asks for read-only analytics too). Skips quietly if not connected."""
    tok = ROOT / "secrets" / (channel or "") / "token.json"
    if not tok.exists():
        print("[kpi] YouTube Analytics not connected yet (see MANUAL_STEPS.md). Using public numbers only.")
        return
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    creds = Credentials.from_authorized_user_file(str(tok))
    ya = build("youtubeAnalytics", "v2", credentials=creds)
    end = dt.date.today(); start = end - dt.timedelta(days=days)
    q = dict(ids="channel==MINE", startDate=str(start), endDate=str(end))
    c = db(); now = dt.datetime.now(dt.timezone.utc).isoformat()
    r = ya.reports().query(**q, dimensions="video", sort="-views", maxResults=50,
                           metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained").execute()
    heads = [h["name"] for h in r.get("columnHeaders", [])]
    for row in r.get("rows", []):
        vid = row[0]
        for k, v in zip(heads[1:], row[1:]):
            c.execute("insert into actuals values (?,?,?,?)", (vid, k, v, now))
    try:  # impressions + CTR (reach metrics)
        r = ya.reports().query(**q, dimensions="video", maxResults=50, sort="-videoThumbnailImpressions",
                               metrics="videoThumbnailImpressions,videoThumbnailImpressionsClickRate").execute()
        for row in r.get("rows", []):
            c.execute("insert into actuals values (?,?,?,?)", (row[0], "impressions", row[1], now))
            c.execute("insert into actuals values (?,?,?,?)", (row[0], "ctr", row[2], now))
    except Exception as e:
        print("[kpi] reach metrics unavailable:", str(e)[:120])
    for dim in ("country", "insightTrafficSourceType", "ageGroup", "deviceType"):
        try:
            metric = "viewerPercentage" if dim == "ageGroup" else "views"
            r = ya.reports().query(**q, dimensions=dim, metrics=metric).execute()
            for row in r.get("rows", []):
                c.execute("insert into actuals values (?,?,?,?)", ("CHANNEL", f"{dim}:{row[0]}", row[-1], now))
        except Exception as e:
            print(f"[kpi] {dim} unavailable:", str(e)[:120])
    c.commit(); print("[kpi] analytics stored")


# ---------------------------------------------------------------- features + model
def features(title, duration, hour, weekday, ntags, nhash, subs):
    t = title.lower()
    return [1.0, math.log1p(len(title)), float(any(ch.isdigit() for ch in title)), float("?" in title),
            float(t.startswith(("why", "how", "what", "the"))), sum(w in t for w in POWER) / 3,
            float(":" in title or "|" in title), float(title.isupper()), sum(w.isupper() and len(w) > 2 for w in title.split()) / 3,
            math.log1p(duration / 60), float(duration < 181), math.log1p(ntags), math.log1p(nhash), math.log1p(subs) / 10,
            *(np.eye(6)[min(5, (hour or 0) // 4)] if hour is not None else np.zeros(6)),
            float(weekday is not None and weekday >= 5)]


FNAMES = ["bias", "log_title_len", "has_number", "question", "why_how_what", "power_words", "colon_or_pipe", "all_caps",
          "caps_words", "log_minutes", "is_short", "log_tags", "log_hashtags", "log_subs",
          "h00-03", "h04-07", "h08-11", "h12-15", "h16-19", "h20-23", "weekend"]


def _load(c, niche=None):
    q = "select title,duration,upload_ts,upload_hour,weekday,tags,hashtags,subs,views,likes,comments,format from videos where kind='comp'"
    rows = c.execute(q + (" and niche=?" if niche else ""), (niche,) if niche else ()).fetchall()
    now = dt.datetime.now(dt.timezone.utc).timestamp()
    X, y, age, meta = [], [], [], []
    for r in rows:
        if not r[2] or not r[8]:
            continue
        days = max(1.0, (now - r[2]) / 86400)
        X.append(features(r[0], r[1] or 0, r[3], r[4], len(json.loads(r[5])), len(json.loads(r[6])), r[7] or 0))
        y.append(math.log(r[8] / days + 1)); age.append(days); meta.append(r)
    return np.array(X), np.array(y), np.array(age), meta


def ridge(X, y, lam=3.0):
    A = X.T @ X + lam * np.eye(X.shape[1]); A[0, 0] -= lam
    return np.linalg.solve(A, X.T @ y)


def model(niche=None):
    c = db(); X, y, age, meta = _load(c, niche)
    if len(y) < 25:
        print(f"[kpi] only {len(y)} videos; run collect first"); return None
    w = ridge(X, y)
    pred = X @ w; r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    res = {"niche": niche, "n": len(y), "r2": round(float(r2), 3),
           "drivers": sorted(({"feature": f, "effect_pct": round((math.exp(v) - 1) * 100, 1)} for f, v in zip(FNAMES[1:], w[1:])),
                             key=lambda d: -abs(d["effect_pct"]))[:12]}
    recent, older = age <= 60, age > 60
    if recent.sum() >= 12 and older.sum() >= 12:  # taste drift: what works now vs before
        wr, wo = ridge(X[recent], y[recent]), ridge(X[older], y[older])
        res["drift"] = sorted(({"feature": f, "now_vs_before_pct": round((math.exp(a - b) - 1) * 100, 1)}
                               for f, a, b in zip(FNAMES[1:], wr[1:], wo[1:])), key=lambda d: -abs(d["now_vs_before_pct"]))[:8]
        res["note"] = "Positive drift = this feature is worth more in the last 60 days than before (audience taste moving)."
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / f"model_{niche or 'all'}.json").write_text(json.dumps({"weights": w.tolist(), **res}, indent=1))
    print(json.dumps(res, indent=1)); return res


def times(niche=None):
    c = db(); X, y, age, meta = _load(c, niche)
    by_h, by_d = collections.defaultdict(list), collections.defaultdict(list)
    for (r, v) in zip(meta, y):
        if r[3] is not None:
            by_h[r[3]].append(v)
        if r[4] is not None:
            by_d[r[4]].append(v)
    base = float(np.median(y)) if len(y) else 0
    hours = {h: round((math.exp(statistics.median(v) - base) - 1) * 100) for h, v in sorted(by_h.items()) if len(v) >= 3}
    days = {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][d]: round((math.exp(statistics.median(v) - base) - 1) * 100)
            for d, v in sorted(by_d.items()) if len(v) >= 3}
    import swarm
    sim = swarm.simulate({"topic_tags": ["history"], "titles": ["x"], "post_hours_utc": list(range(24))})["by_hour"]["x"]
    top_sim = sorted(sim, key=lambda h: -sim[h])[:4]
    res = {"real_upload_hour_effect_pct_utc": hours, "real_weekday_effect_pct": days,
           "swarm_best_hours_utc": top_sim, "swarm_best_hours_eastern": [(h - 5) % 24 for h in top_sim],
           "note": "Real effects need 3+ videos per hour; YouTube gives exact upload times only for some videos."}
    print(json.dumps(res, indent=1)); return res


def predict(plan_path):
    import swarm
    plan = json.loads(Path(plan_path).read_text())
    m = ROOT / "data" / f"model_{plan.get('niche', 'all')}.json"
    out = swarm.simulate(plan)
    if m.exists():
        w = np.array(json.loads(m.read_text())["weights"])
        for t in out["titles"]:
            f = features(t["title"], plan.get("minutes", 10) * 60, t["post_hour_utc"], plan.get("weekday", 3),
                         plan.get("ntags", 12), plan.get("nhashtags", 3), plan.get("subs", 1000))
            t["model_views_per_day"] = round(math.exp(float(np.array(f) @ w)) - 1, 1)
    print(json.dumps(out, indent=1)[:4000]); return out


def calibrate():
    c = db()
    pairs = collections.defaultdict(list)
    for metric, key in (("ctr", "ctr"), ("averageViewPercentage", "avd"), ("likes", "like"), ("comments", "comment")):
        for vid, val in c.execute("select id, value from actuals where metric=?", (metric,)):
            p = c.execute("select value from predictions where id=? and metric=?", (vid, key)).fetchone()
            if p and p[0]:
                pairs[key].append(val / p[0])
    if not pairs:
        print("[kpi] nothing to calibrate yet (needs published videos + analytics)"); return
    cal_path = ROOT / "data" / "swarm_calibration.json"
    cal = json.loads(cal_path.read_text()) if cal_path.exists() else {}
    for k, v in pairs.items():
        cal[k] = round(float(np.clip(statistics.median(v), 0.2, 5)) * cal.get(k, 1.0), 3)
    cal_path.write_text(json.dumps(cal, indent=1)); print("[kpi] calibration", cal)


def decide(niche):
    """Combine everything into concrete decisions for the next videos."""
    import deep_research as dr
    c = db(); now = dt.datetime.now(dt.timezone.utc).isoformat()
    md = model(niche) or {}
    tm = times(niche)
    cfg = json.loads((ROOT / "config/niches.json").read_text()).get(niche, {})
    seeds = cfg.get("seed_topics", [])[:12]
    def _int(s_):
        try:
            return dr.interest(s_)
        except Exception:
            time.sleep(3)
            try:
                return dr.interest(s_)
            except Exception:
                return {"query": s_}
    topics = sorted((_int(s) for s in seeds), key=lambda r: -((r.get("daily_avg_30d") or 0) * (r.get("momentum") or 1)))
    rows = c.execute("select tags, hashtags, views, upload_ts from videos where niche=? and kind='comp'", (niche,)).fetchall()
    tagc, hashc = collections.Counter(), collections.Counter()
    # never borrow other creators' names as tags or hashtags (YouTube spam/misleading-metadata rule)
    chans = {r[0].lower() for r in c.execute("select distinct channel from videos where channel != ''")}
    words = {w for ch in chans for w in re.findall(r"[a-z]{4,}", ch)} - {"history", "explained", "documentary", "science", "space", "money", "world"}
    banned = lambda t: any(ch and ch in t for ch in chans) or any(w in t.split() or w in t for w in words) or t.lower().lstrip("#") in ("podcast", "news", "shorts", "viral", "trending", "fyp")
    for tg, hs, v, ts in rows:
        for t in json.loads(tg):
            if not banned(t.lower()):
                tagc[t.lower()] += math.log1p(v or 0)
        for h in json.loads(hs):
            if not banned(h.lower()):
                hashc[h.lower()] += math.log1p(v or 0)
    policy = [dict(zip(("ts", "source", "change", "url"), r)) for r in c.execute("select * from policy order by ts desc limit 10")]
    dec = {"niche": niche, "made": now,
           "next_topics": [{"topic": t["query"], "interest_30d": t.get("daily_avg_30d"), "momentum": t.get("momentum")} for t in topics[:8]],
           "title_drivers_now": md.get("drivers", [])[:6], "taste_drift": md.get("drift", [])[:6],
           "posting": tm, "tags_that_win": [t for t, _ in tagc.most_common(25)], "hashtags_that_win": [h for h, _ in hashc.most_common(10)],
           "policy_alerts": policy,
           "rules": ["Fade topics whose momentum < 0.8 unless they are evergreen top-10 interest.",
                     "Split a topic into parts when the script passes 14 minutes or comments ask for 'part 2'.",
                     "Every 5th video tests a new format; keep the winner (higher views/day at day 7)."]}
    p = ROOT / "data" / f"decisions_{niche}.json"; p.write_text(json.dumps(dec, indent=1))
    c.execute("insert into decisions values (?,?,?,?)", (now, niche, json.dumps(dec["next_topics"][:3]), "interest x momentum + model"))
    c.commit(); print(p); return dec


def report():
    c = db()
    lines = ["# KPI dashboard", f"_Updated {dt.datetime.now():%Y-%m-%d %H:%M}_", "", "## Database"]
    for (k, n) in c.execute("select niche||' / '||kind, count(*) from videos group by niche, kind"):
        lines.append(f"- {k}: {n} videos")
    lines += ["", "## KPIs tracked at every step", "| Step | Predicted before publishing | Measured after |", "|---|---|---|"]
    for s, d in STEP_KPIS.items():
        lines.append(f"| {s} | {', '.join(d['predict'])} | {', '.join(d['measure'])} |")
    acts = c.execute("select metric, avg(value), count(*) from actuals group by metric order by metric").fetchall()
    if acts:
        lines += ["", "## Own channel (YouTube Analytics)"] + [f"- {m}: {v:.3g} (n={n})" for m, v, n in acts[:40]]
    p = ROOT / "research" / "kpi_dashboard.md"; p.write_text("\n".join(lines)); print(p)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("arg", nargs="?"); ap.add_argument("--per", type=int, default=25)
    a = ap.parse_args()
    {"collect": lambda: collect(a.arg, a.per), "own": lambda: own(a.arg), "analytics": lambda: analytics(channel=a.arg), "model": lambda: model(a.arg),
     "times": lambda: times(a.arg), "predict": lambda: predict(a.arg), "calibrate": calibrate, "decide": lambda: decide(a.arg),
     "report": report}[a.cmd]()


if __name__ == "__main__":
    main()
