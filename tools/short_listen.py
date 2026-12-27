#!/usr/bin/env python3
"""Story Shorts: listen to the FINISHED file and compare what is heard with the written lines.

  .venv/bin/python tools/short_listen.py projects/<slug> [--file output/SHORT.mp4] [--guard word ...]

A line counts as checked only when it is heard right in the final mix (voice under music), not on the clean voice.
Speech-to-text transcribes the finished file; the heard words are lined up against lines.json ("text"). Every written
word that was heard as something else is listed. GUARD WORDS fail the check when they are not heard: --guard words,
"guard_words" in script.json, and every word of the lines that starts with a capital letter or holds a digit (names
and numbers). Everything else is a "doubtful" list for a person's ears.
Writes output/SHORT_LISTEN.json. Exit 1 on a guard miss. This is a machine's ears: say so when reporting it.
"""
import difflib, json, re, subprocess, sys, tempfile
from pathlib import Path

NUM = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10"}
norm = lambda w: NUM.get(re.sub(r"[^a-z0-9]", "", w.lower()), re.sub(r"[^a-z0-9]", "", w.lower()))


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    here = Path(a[0]).resolve()
    f = here / a[a.index("--file") + 1] if "--file" in a else here / "output/SHORT.mp4"
    guard = set(map(norm, a[a.index("--guard") + 1:] if "--guard" in a else []))
    lines = json.loads((here / "lines.json").read_text())
    sj = here / "script.json"
    if sj.exists():
        guard |= set(map(norm, json.loads(sj.read_text()).get("guard_words", [])))
    text = " ".join(l.get("text", l["say"]) for l in lines)
    words = text.split()
    for i, w in enumerate(words):                      # names and numbers guard themselves; a sentence's first word does not
        first = i == 0 or words[i - 1][-1:] in ".?!"
        if re.search(r"\d", w) or (w[:1].isupper() and not first):
            guard.add(norm(w))
    guard.discard("")
    from faster_whisper import WhisperModel
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-ac", "1", "-ar", "16000", str(wav)], check=True)
        import soundfile as sf
        audio = sf.read(str(wav), dtype="float32")[0]      # handed over as samples: a file path needs a matching PyAV version
        heard = [(norm(w.word), round(w.start, 2)) for s in WhisperModel("small.en", compute_type="int8").transcribe(audio, word_timestamps=True)[0] for w in s.words]
    heard = [h for h in heard if h[0]]
    want = [norm(w) for w in words if norm(w)]
    sm = difflib.SequenceMatcher(a=want, b=[h[0] for h in heard], autojunk=False)
    wrong = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            wrong.append({"written": " ".join(want[i1:i2]), "heard": " ".join(h[0] for h in heard[j1:j2]), "at_s": heard[min(j1, len(heard) - 1)][1] if heard else None})
    heard_set = {h[0] for h in heard}
    missed = sorted(g for g in guard if g not in heard_set and g not in "".join(h[0] for h in heard))
    rep = {"file": f.name, "match": round(sm.ratio(), 3), "guard_words": sorted(guard), "guard_missed": missed, "doubtful": wrong, "pass": not missed}
    (here / "output/SHORT_LISTEN.json").write_text(json.dumps(rep, indent=1))
    print(f"match {rep['match']}, {len(wrong)} doubtful stretch(es), guard words missed: {missed or 'none'}")
    for w in wrong:
        print(f"  at {w['at_s']} s  written: {w['written']!r}  heard: {w['heard']!r}")
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
