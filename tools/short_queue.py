#!/usr/bin/env python3
"""The posting queue: a finished Short per posting day, uploaded at the posting hour once the owner said yes.

  .venv/bin/python tools/short_queue.py add <folder with the finished Short> [--date 2027-01-05 | --date next]
  .venv/bin/python tools/short_queue.py list
  .venv/bin/python tools/short_queue.py next                      the next posting day that has no Short yet
  .venv/bin/python tools/short_queue.py approve --date <day> --words "<the owner's own words>"
  .venv/bin/python tools/short_queue.py move <from day> <to day>   a held Short goes to another day
  .venv/bin/python tools/short_queue.py publish [--date today] [--late]

Posting days are config/shorts.json "posting" (days 0 = Monday, the hour, and "needs_approval").
approve  records the owner's yes for THAT video file (its SHA-256). publish uploads only when the record matches the
         file in the queue: a rebuilt or swapped file needs a new yes, and an older yes is never reused. Only run
         approve after the owner has said yes to this Short, and put his words in --words.
         Without a matching record publish uploads nothing: it writes one WAITING FOR YOU entry and leaves the
         Short in the queue. Run again later the same day (cron does), it uploads as soon as the yes is there.

A queue entry is a folder queue/<date>/ holding upload.json and the files it names:
  {"title": "...", "description": "...", "tags": ["..."], "video_file": "SHORT.mp4", "captions": "SHORT.srt",
   "thumbnail": "cover.jpg", "altered_or_synthetic_content": true, "after_upload": "notes for the owner"}
add      copies the folder's upload.json and the files it names into queue/<date>/ (default: today), refuses a
         second entry for the same day, and checks the video with ffprobe (upright, under 3 minutes).
add      also needs the cover's check to have passed for that very cover file (tools/short_cover.py; "cover" in the settings).
publish  uploads that day's entry with tools/upload_youtube.py and writes POSTED.json, so it can never go up twice.
         The cover is set after YouTube has processed the video. If that fails, the owner's entry says "Set this cover
         in Studio" with the file; the video upload is never repeated or held back for a cover.
         The posting hour is the time cron runs this. --late is for a Short finished after the posting hour.
         An empty file queue/SKIP_<date> marks a day that is meant to have no Short.
         No YouTube sign-in on this machine, or an upload that fails: a WAITING FOR YOU calendar entry and exit 1.
YouTube locks uploads from an API project that has not passed its audit to private. Until then every upload ends
as "WAITING FOR YOU: set to Public in Studio" with the link; after the audit set "public_after_audit": true in
config/shorts.json and the upload is made public by the API.
"""
import datetime as dt, hashlib, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
Q = ROOT / "queue"
sys.path.insert(0, str(ROOT / "tools"))
import calendar_sync  # noqa: E402
import api_queue  # noqa: E402


def channel():
    env = ROOT / ".env"
    for line in (env.read_text().splitlines() if env.exists() else []):
        if line.startswith("CHANNEL_KEY=") and line.split("=", 1)[1].strip():
            return line.split("=", 1)[1].strip()
    return None


def posting():
    c = json.loads((ROOT / "config/shorts.json").read_text()).get("posting") or {}
    return {"days": c.get("days", [0, 1, 2, 3, 4, 5, 6]), "hour": c.get("hour", 18), "needs_approval": c.get("needs_approval", True)}


def cover_rules():
    return json.loads((ROOT / "config/shorts.json").read_text()).get("cover") or {}


def cover_note(dst, meta):
    """The line for the owner's calendar entry when the cover could not be set by the upload; empty when it was set."""
    name = meta.get("thumbnail")
    if not name or not (dst / name).exists():
        return ""
    try:
        rec = json.loads((dst / "upload_COVER.json").read_text())
    except (OSError, ValueError):
        rec = {"set": False, "why": "the upload left no record for the cover"}
    if rec.get("set"):
        return ""
    return f"Set this cover in Studio (Details, Thumbnail; on the phone: Edit, the pencil on the picture): {dst / name}\nWhy the upload did not set it: {rec.get('why')}"


def is_post_day(d):
    return dt.date.fromisoformat(d).weekday() in posting()["days"]


def next_free(start=None):
    """The next posting day, from tomorrow on, that holds no Short and is not marked SKIP."""
    d = start or dt.date.today()
    for _ in range(60):
        d += dt.timedelta(days=1); k = d.isoformat()
        if is_post_day(k) and not (Q / k / "upload.json").exists() and not (Q / f"SKIP_{k}").exists():
            return k
    sys.exit("no free posting day in the next 60 days")


def day(a):
    d = a[a.index("--date") + 1] if "--date" in a else "today"
    if d == "next":
        return next_free()
    return dt.date.today().isoformat() if d == "today" else dt.date.fromisoformat(d).isoformat()


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def approved(dst):
    """True only if APPROVED.json was written for exactly the video file that is in the queue now."""
    try:
        meta = json.loads((dst / "upload.json").read_text()); rec = json.loads((dst / "APPROVED.json").read_text())
        return bool(rec.get("words")) and rec.get("sha256") == sha(dst / meta["video_file"])
    except (OSError, ValueError, KeyError):
        return False


def approve(d, words, by="owner"):
    dst = Q / d; mf = dst / "upload.json"
    if not mf.exists():
        sys.exit(f"nothing queued for {d}")
    if not words.strip():
        sys.exit("--words is needed: the owner's own yes for this Short")
    meta = json.loads(mf.read_text())
    rec = {"sha256": sha(dst / meta["video_file"]), "title": meta["title"], "by": by, "words": words.strip(), "at": dt.datetime.now().isoformat(timespec="seconds")}
    if meta.get("thumbnail") and (dst / meta["thumbnail"]).exists():
        rec["cover_sha256"] = sha(dst / meta["thumbnail"])       # which cover he was shown; the yes itself is tied to the video file
    (dst / "APPROVED.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
    print(f"approved for {d}: {meta['title']}")


def move(a, b):
    src, dst = Q / a, Q / b
    if not (src / "upload.json").exists():
        sys.exit(f"nothing queued for {a}")
    if (src / "POSTED.json").exists():
        sys.exit(f"{a} is already uploaded")
    if dst.exists():
        sys.exit(f"queue/{b} already exists")
    src.rename(dst)
    (dst / "ASKED.json").unlink(missing_ok=True)     # the new day asks again; an approval for this same file still counts
    print(f"moved {a} -> {b}: {json.loads((dst / 'upload.json').read_text())['title']}")


def add(src, d):
    src = Path(src).resolve(); meta = json.loads((src / "upload.json").read_text()); dst = Q / d
    if (dst / "upload.json").exists():
        sys.exit(f"queue/{d} already holds a Short: {json.loads((dst / 'upload.json').read_text())['title']}")
    for k in ("title", "description", "video_file"):
        if not meta.get(k):
            sys.exit(f"upload.json has no {k}")
    v = src / meta["video_file"]
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "json", str(v)], capture_output=True, text=True).stdout)
    w, h, dur = p["streams"][0]["width"], p["streams"][0]["height"], float(p["format"]["duration"])
    if h <= w or dur > 180:
        sys.exit(f"not a Short: {w} x {h}, {dur:.0f} s")
    if cover_rules().get("needs_check"):
        import short_cover
        cover = src / (meta.get("thumbnail") or "cover.jpg")
        if not meta.get("thumbnail") or not short_cover.passed(src, cover):
            sys.exit(f"the cover has not passed its check: run tools/short_cover.py make, pick and check on the project first ({src / 'COVER.json'})")
    dst.mkdir(parents=True, exist_ok=True)
    if (src / "COVER.json").exists():
        shutil.copy2(src / "COVER.json", dst / "COVER.json")
    for k in ("video_file", "captions", "thumbnail"):
        if meta.get(k) and (src / meta[k]).exists():
            shutil.copy2(src / meta[k], dst / Path(meta[k]).name); meta[k] = Path(meta[k]).name
    (dst / "upload.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print(f"queued for {d}: {meta['title']} ({dur:.0f} s)")


def entries():
    return sorted(p.parent for p in Q.glob("*/upload.json")) if Q.exists() else []


def publish(d, late=False):
    dst = Q / d; mf = dst / "upload.json"
    if (Q / f"SKIP_{d}").exists():          # a day the owner chose to leave empty
        print(f"{d} is marked as a day without a Short"); return
    if not mf.exists():
        calendar_sync.send("waiting", f"no Short is ready for {d}", desc="The posting hour came and queue/ holds nothing for this day. See the short-make run's entry and log.")
        sys.exit(f"nothing queued for {d}")
    meta = json.loads(mf.read_text())
    if (dst / "POSTED.json").exists():
        print("already uploaded:", json.loads((dst / "POSTED.json").read_text()).get("url")); return
    if posting()["needs_approval"] and not approved(dst):
        note = meta.get("review_note") or ""
        if not (dst / "ASKED.json").exists():
            calendar_sync.send("waiting", f"watch and approve the Short: {meta['title']}", desc=f"Nothing was uploaded. It goes up only after your yes for this exact file.\n{note}\nFile: {dst / meta['video_file']}" + (f"\nCover: {dst / meta['thumbnail']}" if meta.get("thumbnail") else ""))
            (dst / "ASKED.json").write_text(json.dumps({"at": dt.datetime.now().isoformat(timespec="seconds")}))
        print(f"held: no approval on record for this file ({meta['title']})"); return
    ch = channel(); tok = ROOT / "secrets" / (ch or "") / "token.json"
    if not tok.exists():
        calendar_sync.send("waiting", f"Short ready, not uploaded: {meta['title']}", desc=f"This server has no YouTube sign-in yet (deploy/README.md, 'YouTube sign-in').\nFiles: {dst}")
        sys.exit("no YouTube sign-in on this machine: the Short stays in the queue")
    r = subprocess.run([sys.executable, str(ROOT / "tools/upload_youtube.py"), str(mf)] + (["--channel", ch] if ch else []), capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    idf = dst / "upload_YOUTUBE_ID.txt"
    if r.returncode or not idf.exists():
        calendar_sync.send("waiting", f"upload failed: {meta['title']}", desc=(r.stderr or r.stdout)[-1500:] + f"\nFiles: {dst}")
        sys.exit("the upload failed")
    vid = idf.read_text().strip(); url = f"https://studio.youtube.com/video/{vid}/edit"; public = False
    if json.loads((ROOT / "config/shorts.json").read_text()).get("public_after_audit"):
        try:
            sys.path.insert(0, str(ROOT / "tools")); import upload_youtube
            api_queue.run(upload_youtube.service(ch).videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": bool(meta.get("altered_or_synthetic_content"))}})); public = True
        except Exception as e:  # noqa: BLE001
            print("could not set it public:", str(e)[:300])
    cover = cover_note(dst, meta)
    (dst / "POSTED.json").write_text(json.dumps({"id": vid, "url": url, "at": dt.datetime.now().isoformat(timespec="seconds"), "public": public, "late": late, "cover_set": bool(meta.get("thumbnail")) and not cover}))
    notes = (cover + "\n" if cover else "") + meta.get("after_upload", "")
    if public:
        calendar_sync.send("posted", meta["title"], link=f"https://youtube.com/shorts/{vid}", desc=notes)
    else:
        calendar_sync.send("waiting", f"set to Public in Studio: {meta['title']}", link=url, desc="Uploaded as private (YouTube keeps API uploads private until the project's audit).\n" + notes)
    print("uploaded:", url, "public" if public else "private, waiting for the owner")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["add"] and len(a) > 1:
        add(a[1], day(a))
    elif a[:1] == ["list"]:
        for e in entries():
            st = "POSTED  " if (e / "POSTED.json").exists() else ("approved" if approved(e) else "needs yes")
            print(e.name, st, json.loads((e / "upload.json").read_text())["title"])
    elif a[:1] == ["next"]:
        print(next_free())
    elif a[:1] == ["approve"] and "--words" in a:
        approve(day(a), a[a.index("--words") + 1], a[a.index("--by") + 1] if "--by" in a else "owner")
    elif a[:1] == ["move"] and len(a) == 3:
        move(dt.date.fromisoformat(a[1]).isoformat(), dt.date.fromisoformat(a[2]).isoformat())
    elif a[:1] == ["publish"]:
        with api_queue.turn(f"posting the Short for {day(a)}"):     # the upload and its calendar entry go in one turn
            publish(day(a), "--late" in a)
    else:
        sys.exit(__doc__)
