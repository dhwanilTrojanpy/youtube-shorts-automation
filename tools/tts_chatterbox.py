#!/usr/bin/env python3
"""Chatterbox TTS (Resemble AI, MIT licence) runner. Lives in its own venv (.venv-tts) because it needs PyTorch.
Usage: .venv-tts/bin/python tools/tts_chatterbox.py in.json out.wav
in.json: {"sentences": [...], "exaggeration": 0.5, "cfg_weight": 0.5, "voice_ref": null}
Writes one wav per sentence next to out.wav plus out.wav (all joined) and prints JSON durations."""
import json, os, sys
import torch, torchaudio as ta
from chatterbox.tts import ChatterboxTTS

cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
dev = "mps" if torch.backends.mps.is_available() else "cpu"
try:
    model = ChatterboxTTS.from_pretrained(device=dev)
except Exception:
    dev = "cpu"; model = ChatterboxTTS.from_pretrained(device=dev)
durs = []
for i, s in enumerate(cfg["sentences"]):
    kw = dict(exaggeration=cfg.get("exaggeration", 0.5), cfg_weight=cfg.get("cfg_weight", 0.5))
    p, seed = out.replace(".wav", f"_{i:03d}.wav"), int(cfg.get("seed", 1234))
    if isinstance(s, dict):  # voice sheet: per-sentence energy, {"text": ..., "exaggeration": ..., "cfg_weight": ...}
        kw.update({k: float(s[k]) for k in ("exaggeration", "cfg_weight") if s.get(k) is not None})
        p = s.get("out") or p  # chunked narration (tts.sheet_parts): each sentence goes to its own file as soon as it is made
        seed = int(s.get("seed", seed)); s = s["text"]
    if cfg.get("voice_ref"):
        kw["audio_prompt_path"] = cfg["voice_ref"]
    torch.manual_seed(seed)  # same seed every sentence = same voice character in every video
    wav = model.generate(s, **kw)
    ta.save(p + ".tmp.wav", wav.cpu(), model.sr); os.replace(p + ".tmp.wav", p)  # never leave a half-written part
    durs.append({"path": p, "sec": wav.shape[-1] / model.sr})
    if cfg.get("stream"):  # one line per finished sentence, so the caller can show progress and resume after a kill
        print(json.dumps({"part": i, "path": p, "sec": durs[-1]["sec"]}), flush=True)
print(json.dumps({"sr": model.sr, "device": dev, "parts": durs}))
