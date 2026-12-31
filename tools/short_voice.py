#!/usr/bin/env python3
"""Story Shorts: record each narrator line and print what speech-to-text hears, with word times.

  .venv/bin/python tools/short_voice.py projects/<slug> [index ...] [--voice cb:af_heart]

Reads projects/<slug>/lines.json: [{"say": "the words to speak", "text": "the words as written"}, ...].
Writes one take per line into projects/<slug>/voice_parts/ (a line that already has a take is not recorded again).
Give line numbers to re-record only those lines; to get a new take of a line, change a word in it or delete its files.
Read the printed transcript: a wrong name, number or legal word means the line is reworded and recorded again
(docs/rules/05_VOICE.md). The voice id comes from --voice, else "voice" in config/channels/<channel>.json (the channel is CHANNEL_KEY in .env, else the first in config/channel.json).
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))


def channel_voice():
    try:
        env = ROOT / ".env"
        ch = next((l.split("=", 1)[1].strip() for l in (env.read_text().splitlines() if env.exists() else []) if l.startswith("CHANNEL_KEY=") and l.split("=", 1)[1].strip()), None)
        ch = ch or json.loads((ROOT / "config/channel.json").read_text()).get("channels", ["your-channel"])[0]
        return json.loads((ROOT / f"config/channels/{ch}.json").read_text()).get("voice")
    except Exception:
        return None


def owner_lines(here, lines, which, voice, own, parts):
    """The owner's own voice copy: the private reader named in config/owner_voice.local.json reads every line that has no
    take yet (it speaks, converts, transcribes the result and takes a line again when a word is heard wrong), and each
    finished take is placed where the usual voice step expects a spoken line. The plain engine is never used."""
    import hashlib, subprocess, tts
    key = lambda t: tts.part_keys(t, voice, 0.4, 0.5, 1.0, True)
    todo = [lines[i]["say"] for i in which if not (parts / f"p_{key(lines[i]['say'])[1]}.json").exists()]
    if not todo:
        return
    work = here / "voice_owner"; work.mkdir(exist_ok=True)
    (work / "lines.json").write_text(json.dumps(todo, ensure_ascii=False))
    r = subprocess.run([own["reader"], str(work / "lines.json"), str(work)], capture_output=True, text=True)
    print(r.stdout[-6000:], flush=True)
    for t in todo:
        f = work / "done" / f"s_{hashlib.md5(t.encode()).hexdigest()[:12]}.wav"
        if not f.exists():
            sys.exit(f"[owner voice] the reader gave no take for: \"{t[:80]}\". {r.stderr[-400:]} Tell the owner; do not use another voice in its place.")
        tts._save_atomic(parts / f"raw_{key(t)[0]}.wav", tts._read_part(f))


def main():
    a = sys.argv[1:]
    voice = a.pop(a.index("--voice") + 1) if "--voice" in a else channel_voice()
    a = [x for x in a if x != "--voice"]
    if not a or not voice:
        sys.exit(__doc__)
    here = Path(a[0]).resolve()
    lines = json.loads((here / "lines.json").read_text())
    import numpy as np, soundfile as sf, tts
    from faster_whisper import WhisperModel
    parts = here / "voice_parts"; parts.mkdir(exist_ok=True)
    stt = WhisperModel("small.en", compute_type="int8")
    own = tts.owner_voice()
    if str(voice).startswith("cb:owner_"):
        if not (own and own["voice"] == voice and own.get("reader")):
            sys.exit("This voice is the owner's own voice copy, and it is not set up on this machine (config/owner_voice.local.json: voice, permission, reader). Tell the owner; do not use another voice in its place.")
        owner_lines(here, lines, [int(x) for x in a[1:]] or range(len(lines)), voice, own, parts)
    for i in ([int(x) for x in a[1:]] or range(len(lines))):
        t = lines[i]["say"]
        tts.sheet_parts([{"narration": t, "exaggeration": 0.4, "cfg_weight": 0.5, "pace": 1.0}], [(0, t)], voice, parts, align=True, log=lambda *x: None)
        j = next(j for j in parts.glob("p_*.json") if json.loads(j.read_text())["text"].strip() == t)
        wav, sr = sf.read(j.with_suffix(".wav"), dtype="float32"); wav = wav.mean(axis=1) if wav.ndim > 1 else wav
        w16 = np.interp(np.arange(int(len(wav) * 16000 / sr)) * sr / 16000, np.arange(len(wav)), wav).astype(np.float32)
        words = [w for s in stt.transcribe(w16, word_timestamps=True)[0] for w in s.words]
        print(i, j.stem, round(len(wav) / sr, 2), "|", t, "|", " ".join(f"[{w.start:.2f}]{w.word.strip()}" for w in words), flush=True)


if __name__ == "__main__":
    main()
