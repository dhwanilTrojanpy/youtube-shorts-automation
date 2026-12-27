#!/usr/bin/env python3
"""Story Shorts: put the mixed sound on the rendered picture and write the delivery files.

  .venv/bin/python tools/short_finish.py projects/<slug> <rendered.mp4> [--mix projects/<slug>/work/mix] [--name SHORT]

Writes into projects/<slug>/output/:
  <name>.mp4                    the upload file (picture as rendered, AAC 192k)
  <name>_phone.mp4              720 x 1280, to send to a phone for the watch-first check
  <name>_plays_twice_phone.mp4  the Short twice in a row: the only honest way to judge the loop
  <name>_first.jpg              frame 0, the picture the feed shows before it plays
  contact_sheet.jpg             one frame every 1.5 s, for the reviewer
"""
import argparse, json, subprocess, sys
from pathlib import Path


def ff(*a):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)])
    if r.returncode:
        sys.exit("ffmpeg failed")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project"); ap.add_argument("render"); ap.add_argument("--mix"); ap.add_argument("--name", default="SHORT")
    a = ap.parse_args()
    here = Path(a.project).resolve(); mix = Path(a.mix) if a.mix else here / "work/mix"; out = here / "output"; out.mkdir(parents=True, exist_ok=True)
    n = out / a.name
    frames = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", a.render],
                                capture_output=True, text=True).stdout.strip() or 0)
    if not frames:
        sys.exit("could not read the rendered file")
    au = ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]; vid = ["-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-r", "30"]
    ff("-i", a.render, "-i", mix / "fin.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-frames:v", frames, *au, f"{n}.mp4")
    ff("-i", a.render, "-i", mix / "fin.wav", "-map", "0:v", "-map", "1:a", "-vf", "scale=720:1280:flags=lanczos", *vid, "-crf", "20", "-frames:v", frames, *au, f"{n}_phone.mp4")
    twice = (f"[0:v]trim=end_frame={frames},setpts=N/30/TB,scale=720:1280:flags=lanczos[a];[1:v]trim=end_frame={frames},setpts=N/30/TB,scale=720:1280:flags=lanczos[b];[a][b]concat=n=2:v=1[v]")
    ff("-i", a.render, "-i", a.render, "-i", mix / "twice.wav", "-filter_complex", twice, "-map", "[v]", "-map", "2:a", *vid, "-crf", "21", "-maxrate", "4500k", "-bufsize", "9000k", *au, f"{n}_plays_twice_phone.mp4")
    ff("-i", a.render, "-frames:v", "1", "-q:v", "2", f"{n}_first.jpg")
    ff("-i", a.render, "-vf", "select=not(mod(n\\,45)),scale=360:-2,tile=7x4:padding=6", "-fps_mode", "passthrough", "-frames:v", "1", "-q:v", "3", out / "contact_sheet.jpg")
    (out / "FINISH.json").write_text(json.dumps({"frames": frames, "seconds": round(frames / 30, 2), "file": f"{n}.mp4"}, indent=1))
    print(f"wrote {n}.mp4 ({frames / 30:.1f} s) and the phone, plays-twice, first-frame and contact-sheet files in {out}")


if __name__ == "__main__":
    main()
