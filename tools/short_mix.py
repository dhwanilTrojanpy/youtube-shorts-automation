#!/usr/bin/env python3
"""Story Shorts: the final sound. Voice and music only, and the end runs into the start with no click, pause or fade.

  .venv/bin/python tools/short_mix.py projects/<slug> --props <remotion props.json> --music <file> [--from 49.4]
                                      [--out projects/<slug>/work/mix] [--under 13] [--bass-cut 13]

- The length is the props file's durationInFrames (30 fps), so sound and picture are the same number of samples.
- Voice: 30 ms of quiet before the first word; the last breath wraps round into the start.
- Music: taken from --from seconds of the file. Its last 1.5 s are cross-faded into its first 1.5 s, so the loop has no
  seam. --under is how many LU the music sits below the voice (13 is a start; judge on a phone speaker). --bass-cut
  lowers the lows so a phone speaker carries the tune. The tempo is never changed.
- Loudness: about -14.5 LUFS. The limiter is run over three copies in a row and the middle one is kept, so the limiter
  itself cannot put a bump at the join.
Writes fin.wav (one pass), twice.wav (two passes, to hear the join) and prints the levels around the join.
No sound effect is added here on purpose (docs/RULEBOOK.md step 9). The music must be licensed: tools/music.py keeps the licence line.
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf

SR = 48000


def ff(*a):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *map(str, a)], capture_output=True, text=True, check=True).stderr


def load(p):
    return sf.read(p, dtype="float32", always_2d=True)[0]


def lufs(p):
    e = ff("-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"); e = e[e.rfind("Summary"):]
    g = lambda k: float(e.split(k)[1].split()[0])
    return g("I:"), g("Peak:")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project"); ap.add_argument("--props", required=True); ap.add_argument("--music", required=True)
    ap.add_argument("--from", dest="start", type=float, default=0.0); ap.add_argument("--out")
    ap.add_argument("--under", type=float, default=13.0); ap.add_argument("--bass-cut", type=float, default=13.0)
    a = ap.parse_args()
    here = Path(a.project).resolve(); out = Path(a.out) if a.out else here / "work/mix"; out.mkdir(parents=True, exist_ok=True)
    n = json.loads(Path(a.props).read_text())["durationInFrames"] * SR // 30
    ff("-i", here / "voice.wav", "-ar", SR, "-ac", 2, "-c:a", "pcm_f32le", out / "v.wav")
    v = load(out / "v.wav"); m = np.abs(v).max(1); idx = np.where(m > .04 * m.max())[0]
    s0, e0 = idx[0], idx[-1] + 1
    if e0 - s0 > n:
        sys.exit(f"the speech is {(e0 - s0) / SR:.2f} s but the picture is {n / SR:.2f} s: lengthen durationInFrames or shorten a gap")
    voice = np.zeros((n, 2), "float32"); lead = int(.03 * SR); seg = v.copy(); r = int(.004 * SR); seg[:r] *= np.linspace(0, 1, r)[:, None]
    np.add.at(voice, (np.arange(len(seg)) - s0 + lead) % n, seg)
    ff("-i", a.music, "-af", f"bass=g=-{a.bass_cut}:f=170:width_type=q:w=0.6", "-ar", SR, "-ac", 2, "-c:a", "pcm_f32le", out / "all.wav")
    q = load(out / "all.wav"); x = int(1.5 * SR); t0 = int(a.start * SR); q = q[t0:t0 + n + x]
    if len(q) < n + x:
        sys.exit("the music file is too short from that start point")
    w = np.linspace(0, 1, x)[:, None] * np.pi / 2; mus = q[:n].copy(); mus[:x] = q[n:n + x] * np.cos(w) + q[:x] * np.sin(w)
    sf.write(out / "vv.wav", voice, SR, subtype="FLOAT"); sf.write(out / "mm.wav", mus, SR, subtype="FLOAT")
    lv, lm = lufs(out / "vv.wav")[0], lufs(out / "mm.wav")[0]
    mix = voice + mus * 10 ** ((lv - a.under - lm) / 20); three = np.concatenate([mix] * 3); g = -14.5 - lv
    for _ in range(5):
        sf.write(out / "three.wav", three * 10 ** (g / 20), SR, subtype="FLOAT")
        ff("-i", out / "three.wav", "-af", "alimiter=limit=0.82:attack=5:release=60:level=false:latency=1", "-c:a", "pcm_f32le", out / "lim.wav")
        fin = load(out / "lim.wav")[n:2 * n]; sf.write(out / "fin.wav", fin, SR, subtype="PCM_24"); loud, peak = lufs(out / "fin.wav"); g += -14.5 - loud
    sf.write(out / "twice.wav", np.concatenate([fin, fin]), SR, subtype="PCM_24")
    mono = fin.mean(1); around = np.concatenate([mono[-int(.4 * SR):], mono[:int(.3 * SR)]]).reshape(-1, SR // 20)
    report = {"speech_s": round((e0 - s0) / SR, 2), "length_s": round(n / SR, 2), "voice_lufs": lv, "music_lufs": lm, "final_lufs": loud, "true_peak": peak,
              "join_rms_db_50ms_steps": [round(float(20 * np.log10(np.sqrt((z ** 2).mean()) + 1e-9)), 1) for z in around],
              "join_sample_step": float(abs(mono[0] - mono[-1])), "usual_step_near_join": float(np.abs(np.diff(mono[:2400])).max())}
    (out / "MIX.json").write_text(json.dumps(report, indent=1)); print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
