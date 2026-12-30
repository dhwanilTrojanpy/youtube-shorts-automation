#!/usr/bin/env python3
"""List every video on the channel that has no matching approval record. Reads only; changes nothing on YouTube.

  .venv/bin/python tools/approval_audit.py            exit 1 and a calendar entry if a video has no approval
  .venv/bin/python tools/approval_audit.py baseline   once: note the videos that were there before this check existed

A video is covered when a folder in queue/ or projects/ (of any repo listed in config) holds its id (POSTED.json,
BUILT.json or a *_YOUTUBE_ID.txt) together with an APPROVED.json whose sha256 is the SHA-256 of that folder's video
file. Videos noted by `baseline` are listed as "from before the check" and not counted.
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
BASE = ROOT / "config/approval_audit.local.json"


def roots():
    try:
        extra = json.loads(BASE.read_text()).get("also", [])
    except (OSError, ValueError):
        extra = []
    return [ROOT] + [Path(p) for p in extra]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def covered():
    """{video id: record path} for every id that sits beside an approval of that folder's own video file."""
    out = {}
    for r in roots():
        for rec in list(r.glob("queue/*/APPROVED.json")) + list(r.glob("projects/*/APPROVED.json")):
            try:
                a = json.loads(rec.read_text())
            except (OSError, ValueError):
                continue
            d = rec.parent; want = str(a.get("sha256", "")).lower()
            if not want or not str(a.get("words", "")).strip():
                continue
            if not any(sha(v) == want for v in list(d.glob("*.mp4")) + list(d.glob("output/*.mp4"))):
                continue
            ids = set()
            for f in list(d.glob("*_YOUTUBE_ID.txt")) + list(d.glob("output/*_YOUTUBE_ID.txt")):
                ids.add(f.read_text().strip())
            for name in ("POSTED.json", "BUILT.json"):
                try:
                    j = json.loads((d / name).read_text()); ids.add(str(j.get("id") or j.get("video_id") or ""))
                except (OSError, ValueError):
                    pass
            for i in ids - {""}:
                out[i] = str(rec)
    return out


def channel_videos(yt):
    up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    vids, tok = [], None
    while True:
        r = yt.playlistItems().list(part="snippet,status", playlistId=up, maxResults=50, pageToken=tok).execute()
        vids += [(i["snippet"]["resourceId"]["videoId"], i["snippet"]["title"], i["status"]["privacyStatus"], i["snippet"]["publishedAt"]) for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok:
            return vids


def audit(vids, cov, before):
    return [v for v in vids if v[0] not in cov and v[0] not in before]


def main():
    import upload_youtube as U
    try:
        import short_queue; ch = short_queue.channel()
    except Exception:  # noqa: BLE001
        ch = None
    vids = channel_videos(U.service(ch))
    try:
        cfg = json.loads(BASE.read_text())
    except (OSError, ValueError):
        cfg = {}
    if sys.argv[1:2] == ["baseline"]:
        skip = set(sys.argv[2:]); cfg["before"] = sorted(set(cfg.get("before", [])) | {v[0] for v in vids if v[0] not in skip})
        BASE.write_text(json.dumps(cfg, indent=1)); print(len(cfg["before"]), "videos noted as from before the check"); return
    cov = covered(); bad = audit(vids, cov, set(cfg.get("before", [])))
    print(f"{len(vids)} videos on the channel; {sum(v[0] in cov for v in vids)} with an approval record; {sum(v[0] in set(cfg.get('before', [])) for v in vids)} from before the check")
    for v in bad:
        print("NO APPROVAL:", v[0], "|", v[2], "|", v[3], "|", v[1])
    if bad:
        try:
            import calendar_sync
            calendar_sync.send("waiting", f"{len(bad)} video(s) on the channel have no approval record", desc="\n".join(f"{v[0]} ({v[2]}): {v[1]}" for v in bad))
        except Exception as e:  # noqa: BLE001
            print("calendar entry not written:", e)
        sys.exit(1)
    print("every video has an approval record")


if __name__ == "__main__":
    main()
