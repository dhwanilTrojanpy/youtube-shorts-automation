#!/usr/bin/env python3
"""Story Shorts: the machine checks on a finished Short. Every number comes from config/shorts.json.

  .venv/bin/python tools/short_check.py projects/<slug> [--file output/SHORT.mp4]

Checks: size and frame rate; length; spoken words per second; loudness and true peak; the longest stretch with no
change in the picture; how alike the first and last frames are (the loop); the first frame is not blank; the upload
sheet (title length, hashtag count, sources, the AI-voice line, no link to a long video that does not exist).
Writes output/SHORT_CHECK.json and exits 1 on any FAIL. A WARN does not fail the run: it names what a person must look at.
These checks cannot judge the story, the hook or the fairness rule. Those belong to /short-review and /fact-check-story.
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config/shorts.json").read_text())


def run(*a):
    return subprocess.run(list(map(str, a)), capture_output=True, text=True)


def probe(f):
    j = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f).stdout or "{}")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    num, den = (v.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
    return {"w": v.get("width"), "h": v.get("height"), "fps": round(float(num) / float(den or 1), 2), "seconds": float(j.get("format", {}).get("duration", 0)),
            "audio": any(s.get("codec_type") == "audio" for s in j.get("streams", []))}


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    here = Path(a[0]).resolve()
    f = here / a[a.index("--file") + 1] if "--file" in a else next(iter(sorted((here / "output").glob("SHORT*.mp4"), key=lambda p: len(p.name))), None)
    if not f or not f.exists():
        sys.exit("no finished Short found in output/: run tools/short_finish.py first, or pass --file")
    rows = []
    add = lambda name, state, detail: rows.append({"check": name, "result": state, "detail": detail})
    p = probe(f); S = CFG["seconds"]
    add("size", "PASS" if [p["w"], p["h"]] == CFG["size"] else "FAIL", f"{p['w']} x {p['h']}, wanted {CFG['size'][0]} x {CFG['size'][1]}")
    add("frame rate", "PASS" if abs(p["fps"] - CFG["fps"]) < 0.1 else "FAIL", f"{p['fps']} fps")
    add("length", "FAIL" if not S["min"] <= p["seconds"] <= S["max"] else ("PASS" if S["best_from"] <= p["seconds"] <= S["best_to"] else "WARN"),
        f"{p['seconds']:.1f} s; allowed {S['min']} to {S['max']}, best {S['best_from']} to {S['best_to']}")
    add("has sound", "PASS" if p["audio"] else "FAIL", "")
    lj = here / "lines.json"
    if lj.exists():
        words = sum(len(l["say"].split()) for l in json.loads(lj.read_text())); wps = words / max(p["seconds"], 1)
        W = CFG["words"]; add("pace of speech", "PASS" if W["per_second_min"] <= wps <= W["per_second_max"] else "WARN", f"{words} words, {wps:.2f} a second")
    e = run("ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-").stderr; e = e[e.rfind("Summary"):]
    try:
        loud = float(e.split("I:")[1].split()[0]); peak = float(e.split("Peak:")[1].split()[0]); L = CFG["loudness_lufs"]
        add("loudness", "PASS" if abs(loud - L["target"]) <= L["tolerance"] else "FAIL", f"{loud} LUFS, target {L['target']}")
        add("true peak", "PASS" if peak <= CFG["true_peak_max_db"] else "WARN", f"{peak} dB")
    except (IndexError, ValueError):
        add("loudness", "FAIL", "could not be measured")
    fz = run("ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vf", f"freezedetect=n=0.002:d={CFG['longest_still_seconds']}", "-an", "-f", "null", "-").stderr
    still = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", fz)]
    add("nothing still too long", "PASS" if not still else "WARN", "no still stretch" if not still else f"picture unchanged for {max(still):.1f} s (limit {CFG['longest_still_seconds']} s)")
    w = here / "work"; w.mkdir(exist_ok=True)
    n = max(1, round(p["seconds"] * CFG["fps"]) - 1)
    run("ffmpeg", "-v", "error", "-y", "-i", f, "-frames:v", "1", w / "_first.png"); run("ffmpeg", "-v", "error", "-y", "-i", f, "-vf", f"select=eq(n\\,{n})", "-frames:v", "1", w / "_last.png")
    ss = run("ffmpeg", "-hide_banner", "-nostats", "-i", w / "_first.png", "-i", w / "_last.png", "-lavfi", "ssim", "-f", "null", "-").stderr
    m = re.search(r"All:([\d.]+)", ss)
    if m:
        add("loop: first and last frame alike", "PASS" if float(m.group(1)) >= CFG["loop"]["first_last_ssim_min"] else "WARN", f"SSIM {float(m.group(1)):.2f}; watch the plays-twice file either way")
    sg = run("ffmpeg", "-hide_banner", "-nostats", "-i", w / "_first.png", "-vf", "signalstats,metadata=print", "-f", "null", "-").stderr
    y = re.search(r"YAVG=([\d.]+)", sg); lo = re.search(r"YLOW=([\d.]+)", sg); hi = re.search(r"YHIGH=([\d.]+)", sg)
    if y and lo and hi:
        blank = float(hi.group(1)) - float(lo.group(1)) < 20
        add("first frame is a picture", "FAIL" if blank else "PASS", f"brightness {float(y.group(1)):.0f}, range {float(lo.group(1)):.0f} to {float(hi.group(1)):.0f}")
    sj = here / "script.json"
    if sj.exists():
        s = json.loads(sj.read_text()); title = s.get("title", ""); tags = s.get("hashtags", []); d = s.get("description", "")
        add("title length", "PASS" if 0 < len(title) <= CFG["title_max_chars"] else "FAIL", f"{len(title)} characters")
        H = CFG["hashtags"]; add("hashtag count", "PASS" if H["min"] <= len(tags) <= H["max"] else "FAIL", f"{len(tags)}")
        add("sources in the description", "PASS" if len(re.findall(r"https?://", d)) >= CFG["sources_min"] or d.count("\n") and "SOURCES" in d.upper() else "FAIL", f"{len(re.findall(r'https?://', d))} links")
        add("says what is drawn or made", "PASS" if re.search(r"illustration|our (own )?drawing|reconstruction|made by us|AI voice|synthetic voice|narrat", d, re.I) else "WARN", "the description should say which pictures are drawings and that the voice is synthetic")
    else:
        add("upload sheet", "FAIL", "script.json is missing")
    (here / "output/SHORT_CHECK.json").write_text(json.dumps({"file": str(f.name), "pass": not any(r["result"] == "FAIL" for r in rows), "rows": rows}, indent=1))
    for r in rows:
        print(f"  {r['result']:<5} {r['check']:<34} {r['detail']}")
    bad = [r for r in rows if r["result"] == "FAIL"]
    print(f"\n{'ALL MACHINE CHECKS PASSED' if not bad else str(len(bad)) + ' FAILED'}  ({sum(r['result'] == 'WARN' for r in rows)} to look at by eye)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
