#!/usr/bin/env python3
"""When a Short fails the review, the day is not over: drop that topic and try a fresh one.

  .venv/bin/python tools/short_attempts.py status              may another attempt start today? (exit 0 = yes, 1 = no)
  .venv/bin/python tools/short_attempts.py start "<topic>" [--slug <project folder name>]
  .venv/bin/python tools/short_attempts.py drop "<topic>" --why "<gate and score>" --score 7.65 [--slug ...] [--links "<look-alike links>"]
        --score    the review's weighted score of the finished Short (needed for a Short that was built and reviewed)
        --blocked  instead of --score: a wrong or unsupported fact, a policy or copyright block, or a broken file.
                   Such a Short can never be posted; it does not use up one of the day's attempts (own limit, `max_blocked`)
        --quick    instead of --score: the topic was dropped at the topic check, before any voice or build
  .venv/bin/python tools/short_attempts.py mark                the review pass mark, and: mark 7.79 -> exit 1, mark 7.80 -> exit 0
  .venv/bin/python tools/short_attempts.py best                no attempt may start and nothing passed: the best Short of the day
        that is allowed to go up (highest score, never a blocked one). Exit 1 if there is none.
  .venv/bin/python tools/short_attempts.py queued [--best <slug>]   record that today's Short is in the queue
  .venv/bin/python tools/short_attempts.py dropped             topics dropped in the last 7 days (never pick these again this week)
  .venv/bin/python tools/short_attempts.py check "<topic>"     exit 1 if this topic is too close to a dropped one
  .venv/bin/python tools/short_attempts.py giveup              all attempts used: write queue/SKIP_<today> and one WAITING entry
  .venv/bin/python tools/short_attempts.py lookalikes "<search words>" ["<other words>" ...] [--out TOPIC_LOOKALIKES.md]
        what YouTube's own search shows for this story, before a word is written. Read every title: three or more
        videos that tell the same story from the same side means another topic, or another side of this one.

Rules (config/shorts.json, "attempts"): the pass mark is `review_swarm.pass.weighted` in config/swarm.json and is not
moved by a run; at most `max_per_day` built and reviewed Shorts a day (3), stopping at the first that passes;
no new attempt starts at or after `last_start` local time, so that a run cannot go on for ever;
a dropped topic is not tried again for `no_retry_days` (7). Each start and each drop is written to the calendar.
Best of the day (`best_of_day`, on): when no attempt may start and none passed, the highest-scoring Short of the day
goes into the queue with its real score recorded. That is about the score only: a blocked Short is never chosen.
The record is research/attempts/<date>.json, and research/attempts/dropped.json for the dropped topics.
"""
import datetime as dt, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "research/attempts"
DEFAULTS = {"max_per_day": 3, "last_start": "14:00", "no_retry_days": 7, "max_topic_rejects": 30, "max_blocked": 3, "best_of_day": True}
DEFAULT_MARK = 7.8
STOP = set("the a an of in on at to for and or with from by his her its their this that how why what who when is was were are be".split())


def cfg():
    try:
        return {**DEFAULTS, **json.loads((ROOT / "config/shorts.json").read_text()).get("attempts", {})}
    except Exception:  # noqa: BLE001
        return dict(DEFAULTS)


def pass_mark():
    try:
        return float(json.loads((ROOT / "config/swarm.json").read_text())["review_swarm"]["pass"]["weighted"])
    except Exception:  # noqa: BLE001
        return DEFAULT_MARK


def passes(score):
    """7.80 passes a mark of 7.8 and 7.79 does not. Scores are compared at two decimals."""
    return score is not None and round(float(score), 2) >= round(pass_mark(), 2)


def now():
    return dt.datetime.now()


def load(p, default):
    return json.loads(p.read_text()) if p.exists() else default


def save(p, data):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(data, indent=1, ensure_ascii=False))


def today_file(t=None):
    return DIR / f"{(t or now()).date().isoformat()}.json"


def words(topic):
    return {w for w in re.findall(r"[a-z0-9]+", topic.lower()) if w not in STOP and len(w) > 2}


def alike(a, b):
    """Two topics are the same story when most of the shorter one's words are in the other."""
    wa, wb = words(a), words(b)
    return bool(wa and wb) and len(wa & wb) / min(len(wa), len(wb)) >= 0.6


def recent_dropped(t=None):
    t = t or now(); days = cfg()["no_retry_days"]
    return [d for d in load(DIR / "dropped.json", []) if (t.date() - dt.date.fromisoformat(d["date"])).days < days]


def was_built(x):
    """A topic dropped at the topic check, before any voice or build, is a quick rejection and not a built attempt.
    Known from the record, or from the project folder: it exists and holds no finished file."""
    if "built" in x:
        return bool(x["built"])
    if x.get("result") != "dropped" or not x.get("slug"):
        return True
    d = ROOT / "projects" / x["slug"]
    return not d.is_dir() or (d / "output" / "SHORT.mp4").exists()


def may_start(t=None):
    """(yes or no, why). max_per_day counts Shorts that were built; quick topic rejections have their own ceiling."""
    t = t or now(); c = cfg(); a = load(today_file(t), [])
    if any(x.get("result") == "queued" for x in a):
        return False, "today's Short is already queued"
    blocked = sum(1 for x in a if x.get("blocked"))
    built = sum(1 for x in a if was_built(x) and not x.get("blocked")); quick = len(a) - built - blocked
    if built >= c["max_per_day"]:
        return False, f"{built} attempts made today, the limit is {c['max_per_day']}"
    if blocked >= c["max_blocked"]:
        return False, f"{blocked} Shorts blocked today (facts, policy or a broken file), the limit is {c['max_blocked']}"
    if quick >= c["max_topic_rejects"]:
        return False, f"{quick} topics rejected at the topic check today, the limit is {c['max_topic_rejects']}"
    h, m = map(int, c["last_start"].split(":"))
    if a and (t.hour, t.minute) >= (h, m):       # the first attempt of the day may start at any hour
        return False, f"it is past {c['last_start']}: a new attempt could not finish before the posting hour"
    return True, f"attempt {built + 1} of {c['max_per_day']} may start" + (f" ({quick} quick topic rejections today do not count)" if quick else "")


def calendar(kind, title, desc=""):
    try:
        sys.path.insert(0, str(ROOT / "tools")); import calendar_sync
        calendar_sync.send(kind, title, desc=desc, minutes=10)
    except Exception as e:  # noqa: BLE001
        print("calendar: not written:", str(e)[:120])


def start(topic, slug="", t=None, note=True):
    t = t or now(); ok, why = may_start(t)
    if not ok:
        sys.exit("no new attempt: " + why)
    hit = next((d for d in recent_dropped(t) if alike(topic, d["topic"])), None)
    if hit:
        sys.exit(f"this topic was dropped on {hit['date']} ({hit['why']}): pick another")
    a = load(today_file(t), []); a.append({"n": len(a) + 1, "topic": topic, "slug": slug, "started": t.isoformat(timespec="seconds"), "result": "running"})
    save(today_file(t), a)
    if note:
        calendar("info", f"Short attempt {len(a)}: {topic}"[:180], "Started " + t.strftime("%H:%M"))
    print(f"attempt {len(a)} started: {topic}")


def drop(topic, why, slug="", links="", t=None, note=True, quick=False, score=None, blocked=False):
    t = t or now(); a = load(today_file(t), [])
    if score is not None and not blocked and not quick and passes(score):
        sys.exit(f"{float(score):.2f} is at or above the pass mark of {pass_mark()}: queue this Short, do not drop it")
    cur = next((x for x in reversed(a) if x.get("result") == "running" and (not slug or x.get("slug") in ("", slug))), None)
    if cur is None:
        cur = {"n": len(a) + 1, "topic": topic, "slug": slug, "started": t.isoformat(timespec="seconds")}; a.append(cur)
    cur.update(result="dropped", why=why, ended=t.isoformat(timespec="seconds"), slug=slug or cur.get("slug", ""))
    cur["built"] = False if quick else was_built(cur)
    cur["score"] = None if (quick or score is None) else round(float(score), 2); cur["blocked"] = bool(blocked); save(today_file(t), a)
    d = load(DIR / "dropped.json", []); d.append({"date": t.date().isoformat(), "topic": topic, "slug": slug, "why": why, "links": links}); save(DIR / "dropped.json", d)
    if note:
        calendar("info", f"Short attempt {cur['n']} dropped: {topic}"[:180], why + ("\n" + links if links else ""))
    ok, nxt = may_start(t); print(f"dropped: {topic} ({why}). Next: {nxt}")
    if not ok and cfg()["best_of_day"]:
        print("No further attempt today. Run `short_attempts.py best`: it names the Short to queue, or says there is none.")
    return ok


def best(t=None):
    """The Short to post when nothing passed: the highest score of today's built Shorts, the later one on a tie.
    Never a blocked one (facts, policy, copyright, broken file), never one without a score or without its file."""
    t = t or now()
    ok = [x for x in load(today_file(t), []) if x.get("result") == "dropped" and not x.get("blocked") and x.get("built")
          and x.get("score") is not None and x.get("slug") and (ROOT / "projects" / x["slug"] / "output" / "SHORT.mp4").exists()]
    return max(ok, key=lambda x: (x["score"], x["n"])) if ok else None


def queued(slug="", t=None, best_slug="", note=True):
    t = t or now(); a = load(today_file(t), [])
    if best_slug:                                # the best of the day goes up although it missed the mark
        pick = best(t)
        if pick is None or pick["slug"] != best_slug:
            sys.exit(f"{best_slug} is not the day's best Short that may go up" + (f": that is {pick['slug']}" if pick else ": there is none"))
        n = sum(1 for x in a if x.get("built") and not x.get("blocked"))
        for x in a:
            if x["n"] == pick["n"]:
                x.update(result="queued", best_of=n, mark=pass_mark(), queued_at=t.isoformat(timespec="seconds"))
        save(today_file(t), a)
        if note:
            calendar("info", f"Short queued as the best of {n}: {pick['topic']}"[:180], f"Score {pick['score']:.2f}, under the pass mark of {pass_mark()}. No Short passed today, so the best one goes up.")
        print(f"recorded: queued as the best of {n}, score {pick['score']:.2f} (pass mark {pass_mark()})"); return
    for x in reversed(a):
        if x.get("result") == "running":
            x.update(result="queued", ended=t.isoformat(timespec="seconds")); break
    save(today_file(t), a); print("recorded: queued")


def giveup(t=None, note=True):
    t = t or now(); a = load(today_file(t), []); d = t.date().isoformat()
    (ROOT / "queue").mkdir(exist_ok=True); (ROOT / "queue" / f"SKIP_{d}").touch()
    lines = "\n".join(f"{x['n']}. {x['topic']}: {x.get('why', x.get('result', ''))}" for x in a) or "no attempt was recorded"
    if note:
        calendar("waiting", f"no Short today: {len(a)} attempt(s), none that may go up", "Nothing was queued, and the day is marked as skipped.\n" + lines)
    print(f"gave up for {d}: queue/SKIP_{d} written\n{lines}")


def lookalikes(queries, out=None):
    """YouTube's own search results for each query (public pages, read slowly; stops at a bot check)."""
    sys.path.insert(0, str(ROOT / "tools")); import research, time
    rows = ["# What YouTube already shows for this story", "", f"Searched {now().strftime('%Y-%m-%d %H:%M')}. Read every title before choosing the angle.", ""]
    seen = set(); shorts = 0
    for q in queries:
        rows += [f"## {q}", "", "| Kind | Views | Title | Channel | Link |", "|---|---|---|---|---|"]
        try:
            hits = research.search(q, 20)
        except Exception as e:  # noqa: BLE001
            rows += [f"| could not search | | {str(e)[:120]} | | |", ""]; continue
        for h in hits:
            if h["id"] in seen:
                continue
            seen.add(h["id"]); short = 0 < (h["duration"] or 0) <= 180; shorts += short
            rows.append(f"| {'Short' if short else 'long'} | {h['view_count']:,} | {h['title'][:90].replace('|', '/')} | {h['channel'][:30]} | https://youtu.be/{h['id']} |")
        rows.append(""); time.sleep(4)
    text = "\n".join(rows); print(text); print(f"\n{len(seen)} videos listed, {shorts} of them Shorts.")
    if out:
        Path(out).write_text(text + "\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda name, d="": a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else d
    if a[:1] == ["status"]:
        ok, why = may_start(); print(("yes: " if ok else "no: ") + why)
        for x in load(today_file(), []):
            print(f"  {x['n']}. {x.get('result')}: {x['topic']}" + (f" ({x['why']})" if x.get("why") else ""))
        sys.exit(0 if ok else 1)
    elif a[:1] == ["start"] and len(a) > 1:
        start(a[1], opt("--slug"))
    elif a[:1] == ["drop"] and len(a) > 1:
        sc = opt("--score", None)
        if sc is None and "--quick" not in a and "--blocked" not in a:
            sys.exit("say which: --score <the review's weighted score>, or --blocked (facts, policy, broken file), or --quick (topic check only)")
        drop(a[1], opt("--why", "failed the review"), opt("--slug"), opt("--links"), quick="--quick" in a, score=float(sc) if sc is not None else None, blocked="--blocked" in a)
    elif a[:1] == ["queued"]:
        queued(opt("--slug"), best_slug=opt("--best"))
    elif a[:1] == ["mark"]:
        if len(a) > 1:
            ok = passes(float(a[1])); print(f"{float(a[1]):.2f} {'passes' if ok else 'is under'} the pass mark of {pass_mark()}"); sys.exit(0 if ok else 1)
        print(pass_mark())
    elif a[:1] == ["best"]:
        ok, why = may_start()
        if ok:
            sys.exit("another attempt may still start (" + why + "): build it first")
        if any(x.get("result") == "queued" for x in load(today_file(), [])):
            sys.exit("today's Short is already queued")
        pick = best() if cfg()["best_of_day"] else None
        if pick is None:
            sys.exit("no Short of today may go up (none built with a score, or all blocked): run giveup")
        print(f"best of the day: {pick['slug']}  score {pick['score']:.2f} (pass mark {pass_mark()})  {pick['topic']}\nfolder: projects/{pick['slug']}")
    elif a[:1] == ["dropped"]:
        for d in recent_dropped():
            print(f"{d['date']}  {d['topic']}  ({d['why']})")
    elif a[:1] == ["check"] and len(a) > 1:
        hit = next((d for d in recent_dropped() if alike(a[1], d["topic"])), None)
        print(f"dropped on {hit['date']}: {hit['topic']} ({hit['why']})" if hit else "not dropped this week"); sys.exit(1 if hit else 0)
    elif a[:1] == ["giveup"]:
        giveup()
    elif a[:1] == ["lookalikes"] and len(a) > 1:
        out = opt("--out", None); lookalikes([x for x in a[1:] if x not in ("--out", out)], out)
    else:
        sys.exit(__doc__)
