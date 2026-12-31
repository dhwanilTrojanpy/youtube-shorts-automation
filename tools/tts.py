#!/usr/bin/env python3
"""Narration: free, offline text-to-speech with Kokoro (Apache-2.0).

Generates audio sentence by sentence so we know exactly when each sentence and
(approximately) each word is spoken. Those timings drive the captions.
Fallback when Kokoro is missing: edge-tts (free Microsoft voices, needs internet),
then macOS `say`.
"""
import asyncio, hashlib, json, os, re, subprocess, tempfile, time, wave
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
SR = 24000
_kokoro = None


def split_sentences(text):
    text = re.sub(r"\s+", " ", text.strip())
    parts = re.split(r"(?<=[.!?…])\s+(?=[\"'A-Z0-9“])", text)
    out = []
    for p in parts:  # keep very long sentences speakable
        if len(p) > 260:
            out += [x.strip() for x in re.split(r"(?<=[,;:—])\s+", p) if x.strip()]
        else:
            out.append(p)
    return [p for p in out if p]


def _kokoro_engine():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(str(ROOT / "models/kokoro-v1.0.onnx"), str(ROOT / "models/voices-v1.0.bin"))
    return _kokoro


def _speak_kokoro(text, voice, speed):
    lang = "en-gb" if voice.startswith("b") else "en-us"
    samples, sr = _kokoro_engine().create(text, voice=voice, speed=speed, lang=lang)
    if sr != SR:
        raise RuntimeError("unexpected sample rate")
    return np.asarray(samples, dtype=np.float32)


def _speak_edge(text, voice="en-US-AndrewNeural"):
    import edge_tts
    with tempfile.TemporaryDirectory() as td:
        mp3 = Path(td) / "a.mp3"; wav = Path(td) / "a.wav"
        asyncio.run(edge_tts.Communicate(text, voice).save(str(mp3)))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(wav)], check=True)
        s, _ = sf.read(str(wav), dtype="float32")
        return s


def _speak_say(text):
    with tempfile.TemporaryDirectory() as td:
        aiff = Path(td) / "a.aiff"; wav = Path(td) / "a.wav"
        subprocess.run(["say", "-o", str(aiff), text], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(aiff), "-ar", str(SR), "-ac", "1", str(wav)], check=True)
        s, _ = sf.read(str(wav), dtype="float32")
        return s


ENGINE = {"name": None}  # chosen once, so one video never mixes voices


def speak(text, voice="bm_george", speed=1.0):
    engines = {"kokoro": lambda: _speak_kokoro(text, voice, speed), "edge-tts": lambda: _speak_edge(text),
               "macos-say": lambda: _speak_say(text)}
    order = [ENGINE["name"]] if ENGINE["name"] else list(engines)
    last = None
    for name in order:
        try:
            s = engines[name]()
            if len(s):
                ENGINE["name"] = name
                return trim_silence(s)
            last = RuntimeError(f"{name} returned no audio")
        except Exception as e:  # try the next engine (only before one is locked in)
            last = e
    raise RuntimeError(f"TTS failed ({order}): {last}")


def trim_silence(s, thr=0.01):
    idx = np.where(np.abs(s) > thr)[0]
    if not len(idx):
        return s
    a = max(0, idx[0] - int(0.03 * SR)); b = min(len(s), idx[-1] + int(0.08 * SR))
    return s[a:b]


def word_timings(sentence, start, dur):
    """Spread a sentence's duration over its words, weighted by word length,
    with extra weight for punctuation pauses."""
    words = sentence.split()
    w = [len(re.sub(r"\W", "", x)) + 2 + (3 if re.search(r"[,;:—]$", x) else 0) for x in words]
    tot = sum(w) or 1
    t, out = start, []
    for word, wt in zip(words, w):
        d = dur * wt / tot
        out.append({"w": word, "s": round(t, 3), "e": round(t + d, 3)})
        t += d
    return out


# ---------------------------------------------------------------- Chatterbox (expressive, MIT)
CB_PY = ROOT / ".venv-tts/bin/python"


def chatterbox_available():
    return CB_PY.exists()


CB_SEED = 1234  # the same seed for every sentence = the same voice character in every video


def _voice_ref(voice):
    ref_name = voice.split(":", 1)[1] if ":" in voice else "af_heart"
    # the channel voice is LOCKED: one permanent reference clip per voice, kept in assets/voices/ (never regenerated)
    ref = ROOT / f"assets/voices/{ref_name}.wav"
    old = ROOT / f".cache/voice_ref_{ref_name}.wav"
    if not ref.exists() and old.exists():
        ref.parent.mkdir(parents=True, exist_ok=True); ref.write_bytes(old.read_bytes())
    if not ref.exists():
        ref.parent.mkdir(parents=True, exist_ok=True)
        txt = ("Some stories sound made up, but they really happened. Today I want to tell you one of them, "
               "step by step, in simple words, so it is easy to follow.")
        sf.write(str(ref), np.concatenate([_speak_kokoro(x, ref_name, 1.0) for x in split_sentences(txt)]), SR)
    return ref


def _chatterbox_batch(sentences, voice, exaggeration=0.5, cfg_weight=0.5):
    """voice is 'cb:<kokoro voice>' - Kokoro makes a short reference clip, Chatterbox speaks every
    sentence in that (synthetic) voice with natural emotion. Returns a list of float32 arrays at SR."""
    ref = _voice_ref(voice)
    with tempfile.TemporaryDirectory() as td:
        cfg = Path(td) / "in.json"
        cfg.write_text(json.dumps({"sentences": sentences, "voice_ref": str(ref), "exaggeration": exaggeration,
                                   "cfg_weight": cfg_weight, "seed": CB_SEED}))
        out = Path(td) / "cb.wav"
        r = subprocess.run([str(CB_PY), str(ROOT / "tools/tts_chatterbox.py"), str(cfg), str(out)],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("chatterbox failed: " + r.stderr[-400:])
        info = json.loads(r.stdout.strip().splitlines()[-1])
        res = []
        for part in info["parts"]:
            a, sr = sf.read(part["path"], dtype="float32")
            if sr != SR:
                from scipy.signal import resample_poly
                from math import gcd
                g = gcd(sr, SR); a = resample_poly(a, SR // g, sr // g).astype(np.float32)
            res.append(trim_silence(a))
        return res


# ---------------------------------------------------------------- exact word timings with Whisper
_WHISPER = {}


def align_words(audio, sentence, start):
    """Real word start/end times from faster-whisper; falls back to the length-weighted guess."""
    words = sentence.split()
    try:
        if "m" not in _WHISPER:
            from faster_whisper import WhisperModel
            _WHISPER["m"] = WhisperModel("small.en", device="cpu", compute_type="int8")
        from scipy.signal import resample_poly
        a16 = resample_poly(audio, 2, 3).astype(np.float32)  # 24k -> 16k
        segs, _ = _WHISPER["m"].transcribe(a16, word_timestamps=True, initial_prompt=sentence, beam_size=1)
        ww = [w for sg in segs for w in (sg.words or [])]
        if len(ww) == len(words):
            return [{"w": x, "s": round(float(start + y.start), 3), "e": round(float(start + y.end), 3)} for x, y in zip(words, ww)]
    except Exception:
        pass
    return word_timings(sentence, start, len(audio) / SR)


def narrate(scenes, out_wav, voice="bm_george", speed=1.0, sentence_gap=0.28, scene_gap=0.55, lead_in=0.3, align=True):
    ENGINE["name"] = None
    pre = {}
    if voice.startswith("cb:"):
        sents = [x for sc in scenes for x in split_sentences(sc["narration"])]
        try:
            pre = dict(enumerate(_chatterbox_batch(sents, voice)))
            ENGINE["name"] = "chatterbox"
        except Exception as e:
            print(f"[tts] Chatterbox unavailable ({e}); using Kokoro")
        voice = voice.split(":", 1)[1]
    k = 0
    """scenes: list of dicts with 'narration'. Returns timeline JSON with per-scene
    start/end and per-word timings. Writes a mono 24 kHz WAV."""
    chunks = [np.zeros(int(lead_in * SR), np.float32)]
    t = lead_in
    timeline = []
    for i, sc in enumerate(scenes):
        sc_start = t
        words = []
        for sent in split_sentences(sc["narration"]):
            a = pre[k] if k in pre else speak(sent, voice, speed)
            k += 1
            d = len(a) / SR
            words += align_words(a, sent, t) if align else word_timings(sent, t, d)
            chunks.append(a)
            t += d
            gap = np.zeros(int(sentence_gap * SR), np.float32)
            chunks.append(gap); t += sentence_gap
        extra = np.zeros(int((scene_gap - sentence_gap) * SR), np.float32)
        chunks.append(extra); t += scene_gap - sentence_gap
        timeline.append({"index": i, "start": round(sc_start, 3), "end": round(t, 3), "words": words})
    audio = np.concatenate(chunks)
    sf.write(str(out_wav), audio, SR)
    return {"duration": round(len(audio) / SR, 3), "scenes": timeline, "engine": ENGINE["name"]}


# ---------------------------------------------------------------- chunked narration with resume (long videos, Shorts)
# Plain spellings handed to the engine for the made-up narrator voices (cb:nc_*), which misread some names as written
# (a name can lose its first letter). Captions, word times and checks keep the real spelling.
ENGINE_SPELLING = {}  # add a name after testing it by speech-to-text


def owner_voice():
    """The channel owner's own voice copy, or None. It exists only where config/owner_voice.local.json (never in git)
    names the voice id (cb:owner_*), holds the owner's written permission and names the reader command that makes it.
    No other real person's voice is ever used."""
    p = ROOT / "config/owner_voice.local.json"
    if not p.exists():
        return None
    c = json.loads(p.read_text())
    ok = str(c.get("voice", "")).startswith("cb:owner_") and str(c.get("permission", "")).strip()
    return c if ok else None


def engine_text(text, voice):
    if not str(voice).startswith("cb:nc_"):
        return text
    for k, v in ENGINE_SPELLING.items():
        text = text.replace(k, v)
    return text


def part_keys(text, voice, exaggeration=None, cfg_weight=None, pace=1.0, align=True, seed=None):
    """(raw key, final key). Raw = the sentence as the engine spoke it; final = at its pace, with word times."""
    text = engine_text(text, voice)
    seed = CB_SEED if seed is None else seed
    raw = hashlib.md5(json.dumps([text, voice, exaggeration, cfg_weight, seed]).encode()).hexdigest()[:16]
    pace = round(float(pace or 1.0), 3)
    fin = hashlib.md5(json.dumps([raw, 1.0 if abs(pace - 1.0) < 0.015 else pace, bool(align)]).encode()).hexdigest()[:16]
    return raw, fin


def check_part(a, text):
    """None when a spoken part is usable, else what is wrong with it."""
    n = max(1, len(text.split()))
    if a is None or not len(a):
        return "empty audio"
    d = len(a) / SR
    if not np.isfinite(a).all():
        return "broken samples"
    peak = float(np.abs(a).max())
    if peak < 0.02 or float(np.sqrt(np.mean(np.asarray(a, np.float64) ** 2))) < 0.004:
        return "silent"
    if float(np.mean(np.abs(a) > 0.985)) > 0.01:
        return "clipped"
    if d < max(0.18, 0.11 * n):
        return f"too short for {n} words ({d:.2f} s)"
    if d > 2.5 + 0.95 * n:
        return f"too long for {n} words ({d:.1f} s)"
    return None


def _read_part(path):
    a, sr = sf.read(str(path), dtype="float32")
    if a.ndim > 1:
        a = a.mean(1)
    if sr != SR:
        from scipy.signal import resample_poly
        from math import gcd
        g = gcd(sr, SR); a = resample_poly(a, SR // g, sr // g).astype(np.float32)
    return a


def _save_atomic(path, a):
    tmp = Path(str(path) + ".tmp.wav")
    sf.write(str(tmp), a, SR, subtype="FLOAT"); os.replace(tmp, path)


def _chatterbox_stream(items, voice, on_part):
    """Speak items [{"text", "exaggeration", "cfg_weight", "seed", "out"}] in one Chatterbox process; on_part(i, path)
    is called as each sentence lands on disk, so a kill loses one sentence at most."""
    ref = _voice_ref(voice)
    with tempfile.TemporaryDirectory() as td:
        cfg = Path(td) / "in.json"
        cfg.write_text(json.dumps({"sentences": items, "voice_ref": str(ref), "seed": CB_SEED, "stream": True}))
        err = open(Path(td) / "err.txt", "w+")
        p = subprocess.Popen([str(CB_PY), str(ROOT / "tools/tts_chatterbox.py"), str(cfg), str(Path(td) / "cb.wav")],
                             stdout=subprocess.PIPE, stderr=err, text=True)
        try:
            for line in p.stdout:
                if line.startswith('{"part"'):
                    j = json.loads(line); on_part(j["part"], j["path"])
            rc = p.wait()
        except BaseException:
            p.kill(); raise
        if rc:
            err.seek(0); raise RuntimeError("chatterbox stopped: " + err.read()[-400:])


def sheet_parts(scenes, flat, voice, parts_dir, align=True, log=print, progress=None):
    """Every sentence of a voice sheet from the parts cache; only missing ones are spoken (resume after a crash,
    or after one line changed). Each new part is checked (not empty, not silent or clipped, a length that fits its word count) and a bad one is
    spoken again up to 2 more times, one seed step on (same locked voice clip); then the run fails naming the scene.
    flat: [(scene index, sentence)]. Returns [(audio at its pace, word times from 0)] in the same order."""
    parts_dir = Path(parts_dir); parts_dir.mkdir(parents=True, exist_ok=True)
    cb = voice.startswith("cb:")
    if cb and not chatterbox_available():
        raise RuntimeError("[voice lock] Chatterbox is not installed (.venv-tts); run ./setup.sh")
    keys = []
    for si, sent in flat:
        sc = scenes[si]
        keys.append(part_keys(sent, voice, sc.get("exaggeration"), sc.get("cfg_weight"), sc.get("pace", 1.0), align))
    fin_ok = [(parts_dir / f"p_{f}.wav").exists() and (parts_dir / f"p_{f}.json").exists() for _, f in keys]
    need = {}  # raw key -> first flat index that needs it
    for k, ((raw, _), ok) in enumerate(zip(keys, fin_ok)):
        if not ok and not (parts_dir / f"raw_{raw}.wav").exists():
            need.setdefault(raw, k)
    total, reused = len(flat), sum(fin_ok)
    if str(voice).startswith("cb:owner_") and need:
        # the owner's voice copy is made by its own checked reader (tools/short_voice.py calls it); the plain engine never stands in for it
        raise RuntimeError(f"[owner voice] {len(need)} line(s) are not read yet in the owner's voice: \"{flat[next(iter(need.values()))][1][:80]}\"")
    t0 = time.time()
    state = {"sentences": total, "reused": reused, "to_speak": len(need), "spoken": 0, "retries": 0, "status": "speaking" if need else "assembling"}

    def note(**kw):
        state.update(kw, updated=time.strftime("%Y-%m-%d %H:%M:%S"))
        if progress:
            Path(progress).write_text(json.dumps(state, indent=1))
    note()
    log(f"voice: {total} sentences, {total - len(need)} already made, {len(need)} to speak"
        + (f" (about {len(need) * 0.45:.0f} to {len(need) * 0.7:.0f} min on this Mac)" if cb and need else ""))
    bad, strikes = {}, {}  # the engine is exact for a given seed, so a part judged bad is spoken again one seed step on
    for attempt in range(3):
        if not need:
            break
        todo = list(need.items())
        if attempt:
            log(f"voice: speaking {len(todo)} part(s) again (try {attempt + 1} of 3)"); note(retries=state["retries"] + len(todo))
        tmp = parts_dir / "tmp"; tmp.mkdir(exist_ok=True)

        def landed(i, path, todo=todo):
            raw, k = todo[i]
            si, sent = flat[k]
            a = trim_silence(_read_part(path))
            why = check_part(a, sent)
            Path(path).unlink(missing_ok=True)
            if why:
                bad[raw] = why; strikes[raw] = strikes.get(raw, 0) + 1; log(f"voice: scene {si + 1} part is bad ({why}): \"{sent[:60]}\"")
                return
            _save_atomic(parts_dir / f"raw_{raw}.wav", a); need.pop(raw, None); bad.pop(raw, None)
            n = state["spoken"] + 1
            el = (time.time() - t0) / 60
            left = el / n * (state["to_speak"] - n)
            note(spoken=n, scene=si + 1, minutes=round(el, 1), minutes_left=round(left, 1))
            log(f"voice: {n}/{state['to_speak']} spoken (scene {si + 1} of {len(scenes)}), {el:.1f} min so far, about {left:.0f} min left")
        try:
            if cb:
                items = [{"text": engine_text(flat[k][1], voice), "exaggeration": scenes[flat[k][0]].get("exaggeration"), "cfg_weight": scenes[flat[k][0]].get("cfg_weight"),
                          "seed": CB_SEED + strikes.get(raw, 0), "out": str(tmp / f"{raw}.wav")} for raw, k in todo]
                _chatterbox_stream(items, voice, landed)
            else:
                for i, (raw, k) in enumerate(todo):
                    pth = tmp / f"{raw}.wav"; sf.write(str(pth), speak(flat[k][1], voice, 1.0), SR, subtype="FLOAT"); landed(i, pth)
        except Exception as e:
            log(f"voice: the engine stopped ({str(e)[:200]}); {len(need)} part(s) still missing, finished parts are kept")
    if need:
        raw, k = next(iter(need.items())); si, sent = flat[k]
        note(status="failed", scene=si + 1)
        raise RuntimeError(f"voice failed at scene {si + 1} after 3 tries ({bad.get(raw, 'engine stopped')}): \"{sent[:80]}\". "
                           f"{len(need)} sentence(s) missing; everything already spoken is kept in {parts_dir} and a new run continues from there.")
    note(status="assembling")
    out = []
    for k, ((raw, fin), (si, sent)) in enumerate(zip(keys, flat)):
        wavp, jp = parts_dir / f"p_{fin}.wav", parts_dir / f"p_{fin}.json"
        if wavp.exists() and jp.exists():
            out.append((_read_part(wavp), json.loads(jp.read_text())["words"])); continue
        a = _stretch(_read_part(parts_dir / f"raw_{raw}.wav"), scenes[si].get("pace", 1.0))
        d = len(a) / SR
        words = align_words(a, sent, 0.0) if align else word_timings(sent, 0.0, d)
        _save_atomic(wavp, a)
        jp.write_text(json.dumps({"text": sent, "voice": voice, "pace": scenes[si].get("pace", 1.0), "exaggeration": scenes[si].get("exaggeration"),
                                  "cfg_weight": scenes[si].get("cfg_weight"), "seconds": round(d, 3), "words": words}))
        out.append((a, words))
    if cb:
        ENGINE["name"] = "chatterbox"
    note(status="done", minutes=round((time.time() - t0) / 60, 1))
    log(f"voice: all {total} sentences ready ({reused} reused whole, {state['spoken']} newly spoken, {state['retries']} retried)")
    return out


# ---------------------------------------------------------------- voice sheet narration (Your Channel)
def _stretch(a, pace):
    """Change speaking speed without changing pitch (ffmpeg atempo). pace 1.1 = 10% faster."""
    if not pace or abs(pace - 1.0) < 0.015:
        return a
    with tempfile.TemporaryDirectory() as td:
        i, o = Path(td) / "i.wav", Path(td) / "o.wav"
        sf.write(str(i), a, SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(i), "-filter:a", f"atempo={max(0.6, min(1.6, pace)):.3f}", "-ar", str(SR), str(o)], check=True)
        s, _ = sf.read(str(o), dtype="float32")
        return s


def _fx(a, preset, semitones=0.0, formant=1.0):
    """The finishing chain of tools/voice_depth.py on one spoken sentence (deeper, clearer, or the closer
    'thriller' tone). The length is kept exactly, so the word times stay right."""
    import voice_depth
    n = len(a)
    with tempfile.TemporaryDirectory() as td:
        i, o = Path(td) / "i.wav", Path(td) / "o.wav"
        sf.write(str(i), a, SR)
        voice_depth.fx(i, o, preset, semitones, formant, norm=False)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(o), "-ar", str(SR), "-ac", "1", str(Path(td) / "r.wav")], check=True)
        b, _ = sf.read(str(Path(td) / "r.wav"), dtype="float32")
    if len(b) < n:
        b = np.concatenate([b, np.zeros(n - len(b), np.float32)])
    b = b[:n]
    r0, r1 = float(np.sqrt(np.mean(a ** 2)) + 1e-9), float(np.sqrt(np.mean(b ** 2)) + 1e-9)
    b = b * (r0 / r1)                      # same loudness as the sentence had (a short sentence cannot be level-normalised on its own)
    pk = float(np.max(np.abs(b)) + 1e-9)
    return (b * min(1.0, 0.89 / pk)).astype(np.float32)


def narrate_sheet(scenes, out_wav, voice="cb:am_michael", align=True, parts_dir=None, log=None, progress=None):
    """Narration that follows the voice sheet (docs/rules/04_STYLE.md part B). Per scene, all optional:
      pace (1.0), exaggeration, cfg_weight       - how the line is spoken (locked voice and seed stay)
      gap_before, gap_after (0.35)                - true silence around the scene, for clips, pictures and music
      sentence_gap (0.28)                         - silence after each sentence (2 to 5 s in a call-and-answer opening)
      min_seconds                                 - the scene lasts at least this long (silent holds, clips that speak)
    A line break inside the narration is a 1.5 s gap. A scene with empty narration is silent.
    Returns the usual timeline plus per scene "voice_end" and a list of spoken "spans" [[start, end], ...]."""
    ENGINE["name"] = None
    plan = []  # per scene: list of paragraphs, each a list of sentences
    for sc in scenes:
        paras = [p for p in (sc.get("narration") or "").split("\n") if p.strip()]
        plan.append([split_sentences(p) for p in paras])
    flat = [(si, s) for si, paras in enumerate(plan) for para in paras for s in para]
    pre = {}
    base = voice
    ready = None  # chunked road: every sentence comes from the parts cache, already at its pace and with its word times
    if parts_dir is not None:
        ready = sheet_parts(scenes, flat, voice, parts_dir, align=align, log=log or print, progress=progress)
    elif voice.startswith("cb:") and flat:
        items = [{"text": s, "exaggeration": scenes[si].get("exaggeration"), "cfg_weight": scenes[si].get("cfg_weight")} for si, s in flat]
        try:
            pre = dict(enumerate(_chatterbox_batch(items, voice)))
            ENGINE["name"] = "chatterbox"
        except Exception as e:
            print(f"[tts] Chatterbox unavailable ({e}); using Kokoro")
    if voice.startswith("cb:"):
        base = voice.split(":", 1)[1]
    chunks, t, k, timeline, spans = [], 0.0, 0, [], []

    def silence(sec):
        nonlocal t
        n = int(max(0.0, sec) * SR)
        if n:
            chunks.append(np.zeros(n, np.float32)); t += n / SR

    for i, (sc, paras) in enumerate(zip(scenes, plan)):
        silence(sc.get("gap_before", 0.3 if i == 0 and paras else 0.0))
        sc_start, words, voice_end = t, [], t
        sgap = float(sc.get("sentence_gap", 0.28))
        for pi, para in enumerate(paras):
            if pi:
                silence(1.5 - sgap)  # a line break in the script is a 1.5 s gap
            for sent in para:
                if ready is not None:
                    a, rel = ready[k]; k += 1
                    d = len(a) / SR
                    words += [{"w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3)} for w in rel]
                else:
                    a = pre[k] if k in pre else speak(sent, base, 1.0)
                    k += 1
                    a = _stretch(a, sc.get("pace", 1.0))
                    d = len(a) / SR
                    words += align_words(a, sent, t) if align else word_timings(sent, t, d)
                if sc.get("fx"):
                    a = _fx(a, sc["fx"], float(sc.get("fx_semitones", 0.0)), float(sc.get("fx_formant", 1.0)))
                chunks.append(a); spans.append([round(t, 3), round(t + d, 3)]); t += d; voice_end = t
                silence(sgap)
        if paras:
            silence(float(sc.get("gap_after", 0.35)) - sgap)
        else:
            silence(float(sc.get("gap_after", 0.0)))
        if sc.get("min_seconds"):
            silence(float(sc["min_seconds"]) - (t - sc_start))
        silence(float(sc.get("tail", 0.0)))
        timeline.append({"index": i, "start": round(sc_start, 3), "end": round(t, 3), "voice_end": round(voice_end, 3), "words": words})
    audio = np.concatenate(chunks) if chunks else np.zeros(SR, np.float32)
    sf.write(str(out_wav), audio, SR)
    return {"duration": round(len(audio) / SR, 3), "scenes": timeline, "spans": spans, "engine": ENGINE["name"]}


def voice_report(timeline, opening_end=0.0):
    """Numbers the Your Channel voice must hit (docs/rules/04_STYLE.md part A): speed while talking, voice-free seconds
    a minute, longest run without a 1.5 s gap, share of the opening with no voice."""
    spans, dur = timeline.get("spans") or [], timeline["duration"]
    nwords = sum(len(sc["words"]) for sc in timeline["scenes"])
    talk = sum(e - s for s, e in spans)
    gaps = [(a[1], b[0]) for a, b in zip(spans, spans[1:])] + ([(spans[-1][1], dur)] if spans else [(0, dur)])
    if spans and spans[0][0] > 0:
        gaps.insert(0, (0.0, spans[0][0]))
    free = sum(e - s for s, e in gaps if e - s >= 1.0)
    run, longest = (spans[0][0] if spans else 0.0), 0.0
    for s, e in gaps:
        if e - s >= 1.5:
            longest = max(longest, s - run); run = e
    longest = max(longest, (spans[-1][1] if spans else 0.0) - run)
    body = max(1e-6, dur - opening_end)
    free_body = sum(min(e, dur) - max(s, opening_end) for s, e in gaps if e - s >= 1.0 and e > opening_end)
    op_free = sum(min(e, opening_end) - s for s, e in gaps if s < opening_end) if opening_end else 0.0
    rep = {"words": nwords, "minutes": round(dur / 60, 2), "wpm_talking": round(nwords / max(1e-6, talk) * 60, 1),
           "wpm_overall": round(nwords / max(1e-6, dur) * 60, 1), "voice_free_s_per_min": round(free / (dur / 60), 2),
           "voice_free_s_per_min_body": round(free_body / (body / 60), 2), "longest_run_without_1_5s_gap": round(longest, 1),
           "gaps_over_1_2s": sum(1 for s, e in gaps if e - s >= 1.2),
           "opening_silent_share": round(op_free / opening_end, 2) if opening_end else None}
    fails, warns = [], []
    if spans:
        if rep["voice_free_s_per_min_body"] < 2.5:
            fails.append(f"voice-free time {rep['voice_free_s_per_min_body']} s a minute in the body, need 2.5 or more")
        if rep["longest_run_without_1_5s_gap"] > 60:
            fails.append(f"{rep['longest_run_without_1_5s_gap']} s of narration without a 1.5 s gap, limit 60")
        if not 140 <= rep["wpm_talking"] <= 200:
            fails.append(f"{rep['wpm_talking']} words a minute while talking, outside 140 to 200")
        elif not 170 <= rep["wpm_talking"] <= 190:
            warns.append(f"{rep['wpm_talking']} words a minute while talking; the target is 170 to 190 (set pace in the voice sheet)")
        if opening_end and rep["opening_silent_share"] < 0.4:
            fails.append(f"narrator silent {rep['opening_silent_share']:.0%} of the opening, need 40% or more")
    rep.update(fails=fails, warnings=warns, **{"pass": not fails})
    return rep


if __name__ == "__main__":
    import sys
    tl = narrate([{"narration": " ".join(sys.argv[1:]) or "Testing one two three. This is the narrator."}], "/tmp/tts_test.wav")
    print(json.dumps(tl, indent=1)[:800])
