#!/usr/bin/env python3
"""Story Shorts: join the recorded lines into voice.wav and write voice_times.json (the clock every picture is cut to).

  .venv/bin/python tools/short_assemble.py projects/<slug>

Pauses inside a line that run over half a second are shortened to about 0.4 s. The gap after each line is 0.32 s, or the
list in projects/<slug>/gaps.json (one number per line; the last is the gap before the loop joins, usually 0).
voice_times.json holds, for every line, its start, its end and the start and end of every word, so a build script can
say "this picture arrives on the word 'gone'" and never use a typed number.
"""
import glob, json, sys
from pathlib import Path
import numpy as np, soundfile as sf


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    here = Path(sys.argv[1]).resolve()
    lines = json.loads((here / "lines.json").read_text())
    parts = {json.loads(Path(j).read_text())["text"].strip(): Path(j) for j in glob.glob(str(here / "voice_parts/p_*.json"))}
    gaps = json.loads((here / "gaps.json").read_text()) if (here / "gaps.json").exists() else [0.32] * (len(lines) - 1) + [0.0]
    out, times, t, rate = [], [], 0.0, None
    for i, line in enumerate(lines):
        if line["say"] not in parts:
            sys.exit(f"line {i} has no recording yet: run tools/short_voice.py {here} {i}")
        j = parts[line["say"]]; meta = json.loads(j.read_text())
        a, sr = sf.read(j.with_suffix(".wav"), dtype="float32"); a = a.mean(axis=1) if a.ndim > 1 else a; rate = rate or sr
        hop = int(0.01 * sr); n = len(a) // hop
        rms = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(axis=1)); quiet = rms < max(0.012, 0.09 * rms.max())
        cuts, k = [], 0                                   # (from s, to s) taken out of a long inner silence
        while k < n:
            if quiet[k]:
                m = k
                while m < n and quiet[m]: m += 1
                if k > 5 and m < n - 5 and (m - k) * 0.01 > 0.50: cuts.append((k * 0.01 + 0.19, m * 0.01 - 0.19))
                k = m
            else:
                k += 1
        segs, pos = [], 0.0
        for c0, c1 in cuts:
            segs.append(a[int(pos * sr):int(c0 * sr)]); pos = c1
        segs.append(a[int(pos * sr):])
        shift = lambda x: x - sum(min(max(x - c0, 0), c1 - c0) for c0, c1 in cuts)
        words = [{"w": w["w"], "s": round(t + shift(w["s"]), 3), "e": round(t + shift(w["e"]), 3)} for w in meta["words"]]
        seg = np.concatenate(segs); f = int(0.01 * sr); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        times.append({"i": i, "text": line.get("text", line["say"]), "start": round(t, 3), "end": round(t + len(seg) / sr, 3), "words": words})
        out += [seg, np.zeros(int(gaps[i] * sr), dtype="float32")]; t += len(seg) / sr + gaps[i]
    v = np.concatenate(out); sf.write(here / "voice.wav", v, rate)
    (here / "voice_times.json").write_text(json.dumps(times, indent=1, ensure_ascii=False))
    for x in times:
        print(x["i"], x["start"], x["end"], x["text"])
    print("total", round(len(v) / rate, 2), "s at", rate, "Hz")


if __name__ == "__main__":
    main()
