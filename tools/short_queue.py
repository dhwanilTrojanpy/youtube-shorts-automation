#!/usr/bin/env python3
"""The posting queue: one finished Short per day, uploaded at the posting hour.

  .venv/bin/python tools/short_queue.py add <folder with the finished Short> [--date 2027-01-05]
  .venv/bin/python tools/short_queue.py list
  .venv/bin/python tools/short_queue.py publish [--date today] [--late]

A queue entry is a folder queue/<date>/ holding upload.json and the files it names:
  {"title": "...", "description": "...", "tags": ["..."], "video_file": "SHORT.mp4", "captions": "SHORT.srt",
   "thumbnail": "cover.jpg", "altered_or_synthetic_content": true, "after_upload": "notes for the owner"}
add      copies the folder's upload.json and the files it names into queue/<date>/ (default: today), refuses a
         second entry for the same day, and checks the video with ffprobe (upright, under 3 minutes).
publish  uploads that day's entry with tools/upload_youtube.py and writes POSTED.json, so it can never go up twice.
         The posting hour is the time cron runs this. --late is for a Short finished after the posting hour.
         An empty file queue/SKIP_<date> marks a day that is meant to have no Short.
         No YouTube sign-in on this machine, or an upload that fails: a WAITING FOR YOU calendar entry and exit 1.
YouTube locks uploads from an API project that has not passed its audit to private. Until then every upload ends
as "WAITING FOR YOU: set to Public in Studio" with the link; after the audit set "public_after_audit": true in
config/shorts.json and the upload is made public by the API.
"""
import datetime as dt, json, shutil, subprocess, sys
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


def day(a):
    d = a[a.index("--date") + 1] if "--date" in a else "today"
    return dt.date.today().isoformat() if d == "today" else dt.date.fromisoformat(d).isoformat()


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
    dst.mkdir(parents=True, exist_ok=True)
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
    (dst / "POSTED.json").write_text(json.dumps({"id": vid, "url": url, "at": dt.datetime.now().isoformat(timespec="seconds"), "public": public, "late": late}))
    notes = meta.get("after_upload", "")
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
            print(e.name, "POSTED " if (e / "POSTED.json").exists() else "waiting", json.loads((e / "upload.json").read_text())["title"])
    elif a[:1] == ["publish"]:
        with api_queue.turn(f"posting the Short for {day(a)}"):     # the upload and its calendar entry go in one turn
            publish(day(a), "--late" in a)
    else:
        sys.exit(__doc__)
