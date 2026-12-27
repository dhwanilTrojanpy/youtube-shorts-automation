#!/usr/bin/env python3
"""Background music: a royalty-free ambient bed generated locally (we own it,
so there is no copyright claim risk). If you drop your own track into
assets/music/ (e.g. from the free YouTube Audio Library) it is used instead."""
import random
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100
ROOT = Path(__file__).resolve().parent.parent

# minor-key progressions (semitone offsets from root) for a documentary mood
PROGS = [[0, 8, 3, 10], [0, 5, 8, 7], [0, 3, 8, 10], [0, 10, 8, 7]]


def _note(semi, root=110.0):
    return root * 2 ** (semi / 12)


def ambient(seconds, seed=1, pulse=False, out=None):
    rnd = random.Random(seed)
    prog = rnd.choice(PROGS)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    y = np.zeros(n, np.float32)
    chord_len = 8.0
    for ci in range(int(seconds // chord_len) + 2):
        semi = prog[ci % len(prog)]
        a = int(max(0, (ci * chord_len - 1.5)) * SR)
        b = min(n, int((ci + 1) * chord_len * SR + 1.5 * SR))
        if a >= n:
            break
        seg_t = t[a:b] - t[a]
        L = b - a
        env = np.minimum(1, np.minimum(seg_t / 2.0, (L / SR - seg_t) / 2.0)).astype(np.float32)
        for k, (iv, amp) in enumerate([(0, 0.32), (7, 0.18), (12, 0.14), (3 if semi in (0, 5) else 4, 0.12), (-12, 0.22)]):
            f = _note(semi + iv)
            det = 1 + 0.002 * (k - 2)
            tone = np.sin(2 * np.pi * f * det * seg_t) + 0.3 * np.sin(2 * np.pi * f * 2.003 * seg_t)
            y[a:b] += (amp * env * tone).astype(np.float32)
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t)
    y *= lfo.astype(np.float32)
    if pulse:  # soft heartbeat-like pulse for Shorts energy
        beat = np.zeros(n, np.float32)
        step = int(SR * 60 / 90)
        k = np.arange(int(0.18 * SR))
        hit = (np.sin(2 * np.pi * 55 * k / SR) * np.exp(-k / (0.05 * SR))).astype(np.float32)
        for s in range(0, n - len(hit), step):
            beat[s:s + len(hit)] += hit * 0.5
        y += beat
    # (warmth / low-pass is applied later by ffmpeg in the mix step)
    out_y = y
    out_y /=(np.max(np.abs(out_y)) + 1e-6)
    out_y *= 0.6
    fade = int(2 * SR)
    out_y[:fade] *= np.linspace(0, 1, fade); out_y[-fade:] *= np.linspace(1, 0, fade)
    stereo = np.stack([out_y, np.roll(out_y, 300)], axis=1)
    if out:
        sf.write(str(out), stereo, SR)
    return stereo


def pick_music(seconds, out, seed=1, pulse=False):
    own = sorted([p for p in (ROOT / "assets/music").glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a")])
    if own:
        return own[seed % len(own)]
    ambient(seconds, seed, pulse, out)
    return Path(out)


if __name__ == "__main__":
    ambient(20, out="/tmp/music_test.wav"); print("/tmp/music_test.wav")


# ---------------------------------------------------------------- cinematic score (long videos)
def _env(n, attack, decay):
    a = max(1, int(attack * SR)); k = np.arange(n)
    e = np.exp(-k / max(1, decay * SR)).astype(np.float32)
    e[:a] *= np.linspace(0, 1, a, dtype=np.float32)
    return e


def _pluck(freq, dur=0.45, bright=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * freq * t) + bright * 0.5 * np.sin(2 * np.pi * freq * 2 * t) + bright * 0.25 * np.sin(2 * np.pi * freq * 3 * t)
    return (tone * _env(n, 0.004, dur / 4)).astype(np.float32)


def _drum(dur=0.5, f0=110, f1=42):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * _env(n, 0.002, 0.16)).astype(np.float32)


def _noise_hit(dur=0.08, smooth=6):
    n = int(dur * SR)
    x = np.random.default_rng(n).standard_normal(n).astype(np.float32)
    x = np.convolve(x, np.ones(smooth) / smooth, mode="same").astype(np.float32)
    return x * _env(n, 0.001, dur / 3)


def _add(y, clip, at, gain=1.0):
    a = int(at * SR)
    if a >= len(y):
        return
    b = min(len(y), a + len(clip))
    y[a:b] += clip[:b - a] * gain


def cinematic(seconds, seed=1, out=None, bpm=92):
    """Story score: warm pad + 8th-note piano-like arpeggio + soft heartbeat drums + shaker.
    Energy builds in waves so long videos do not feel flat."""
    rnd = random.Random(seed)
    prog = rnd.choice(PROGS)
    pad = ambient(seconds, seed)[:, 0] * 0.55
    n = len(pad); y = pad.astype(np.float32).copy()
    beat = 60 / bpm; bar = beat * 4
    root = 110.0 * 2 ** (rnd.choice([0, 2, -2]) / 12)
    pattern = [0, 7, 12, 15, 12, 7, 3, 7] if rnd.random() < 0.5 else [0, 12, 7, 15, 0, 12, 10, 7]
    bars = int(seconds / bar) + 1
    for b in range(bars):
        t0 = b * bar
        semi = prog[(b // 2) % len(prog)]
        wave = 0.5 + 0.5 * np.sin(2 * np.pi * b / 24)  # slow energy waves (~1 min)
        if b >= 2:  # arpeggio enters after the intro
            for k, iv in enumerate(pattern):
                f = root * 2 ** ((semi + iv) / 12) * 2
                _add(y, _pluck(f, 0.5, 0.4 + 0.3 * wave), t0 + k * beat / 2, 0.10 + 0.06 * wave)
        if b >= 4:  # heartbeat drums + sub
            _add(y, _drum(0.5, 100, 45), t0, 0.55 * (0.6 + 0.4 * wave))
            _add(y, _drum(0.4, 90, 48), t0 + beat * 2.5, 0.35 * wave)
            _add(y, _pluck(root * 2 ** (semi / 12) / 2, 1.6, 0.1), t0, 0.25)
        if b >= 8 and wave > 0.45:  # shaker on 8ths when energy is up
            for k in range(8):
                _add(y, _noise_hit(0.05, 3), t0 + k * beat / 2, 0.035 * (1.3 if k % 2 else 0.8))
    y /= (np.max(np.abs(y)) + 1e-6); y *= 0.7
    fade = int(2 * SR); y[:fade] *= np.linspace(0, 1, fade); y[-fade:] *= np.linspace(1, 0, fade)
    st = np.stack([y, np.roll(y, 240)], axis=1)
    if out:
        sf.write(str(out), st, SR)
    return st


def trailer_cue(duration, hits, title_at, out=None, seed=3):
    """Trailer music: rising drone, ticking pulse, a heavy impact on every cut, a riser and a
    big boom when the title appears."""
    n = int(duration * SR); t = np.arange(n) / SR
    y = np.zeros(n, np.float32)
    grow = np.clip(t / max(1, title_at), 0, 1)
    for f, a in ((41.2, 0.35), (55, 0.25), (82.4, 0.15), (61.7, 0.1)):
        y += (a * (0.3 + 0.7 * grow) * np.sin(2 * np.pi * f * t)).astype(np.float32)
    tick = 60 / 120 / 2
    k = 0.0
    while k < title_at - 0.5:  # ticking clock that speeds up
        _add(y, _noise_hit(0.03, 2), k, 0.12 + 0.12 * (k / title_at))
        k += tick * (1.0 - 0.45 * (k / title_at))
    for h in hits:  # "braam" impact
        m = int(1.6 * SR); tt = np.arange(m) / SR
        br = np.tanh(2.5 * sum(np.sin(2 * np.pi * 41.2 * j * tt) / j for j in range(1, 7))).astype(np.float32)
        _add(y, br * _env(m, 0.01, 0.5), h, 0.55)
        _add(y, _drum(0.8, 140, 35), h, 0.9)
        _add(y, _noise_hit(0.25, 8), h, 0.35)
    r0 = max(0, title_at - 2.8); m = int((title_at - r0) * SR)
    if m > 0:  # riser into the title
        rs = np.random.default_rng(seed).standard_normal(m).astype(np.float32)
        rs = np.convolve(rs, np.ones(4) / 4, mode="same").astype(np.float32) * np.linspace(0, 1, m, dtype=np.float32) ** 2
        _add(y, rs, r0, 0.35)
        sweep = np.sin(2 * np.pi * np.cumsum(np.linspace(200, 1400, m)) / SR).astype(np.float32) * np.linspace(0, 1, m) ** 3
        _add(y, sweep.astype(np.float32), r0, 0.12)
        a = int(r0 * SR); y[a + m - int(0.25 * SR):a + m] *= 0.1  # tiny silence before the hit
    m = int(3.5 * SR); tt = np.arange(m) / SR
    boom = (np.sin(2 * np.pi * (30 + 40 * np.exp(-tt / 0.2)) * tt) * _env(m, 0.003, 1.0)).astype(np.float32)
    _add(y, boom, title_at, 1.0)
    _add(y, _noise_hit(0.6, 12), title_at, 0.4)
    y /= (np.max(np.abs(y)) + 1e-6); y *= 0.85
    fo = int(0.6 * SR); y[-fo:] *= np.linspace(1, 0, fo)
    st = np.stack([y, y], axis=1)
    if out:
        sf.write(str(out), st, SR)
    return st


# ---------------------------------------------------------------- channel scores (v2): real arrangements, one sound per channel
# "pulse"   (Your Channel): modern, driving: plucked synth arp, pulsing bass, kick / clap / hats, a lead hook.
# "caravan" (Second Channel): old-world: drone, frame drum, plucked lute melody in a Hijaz mode, breathy flute, finger cymbals.
# Songs are built in 8-bar sections (intro, verse, lift, break...) so the music keeps changing under a long video.
from scipy import signal as _sig


def _lp(x, hz, order=2):
    b, a = _sig.butter(order, min(0.99, hz / (SR / 2)), "low")
    return _sig.lfilter(b, a, x).astype(np.float32)


def _hp(x, hz, order=2):
    b, a = _sig.butter(order, min(0.99, hz / (SR / 2)), "high")
    return _sig.lfilter(b, a, x).astype(np.float32)


def _ks(freq, dur, bright=0.5, seed=0):
    """Karplus-Strong plucked string (lute / harp / guitar-like)."""
    n = int(dur * SR); N = max(2, int(SR / freq))
    x = np.zeros(n, np.float32)
    burst = np.random.default_rng(seed + N).uniform(-1, 1, N).astype(np.float32)
    x[:N] = _lp(burst, 1500 + 6000 * bright, 1)
    a = np.zeros(N + 2); a[0] = 1; a[N] = -0.498; a[N + 1] = -0.498
    y = _sig.lfilter([1.0], a, x).astype(np.float32)
    return y * _env(n, 0.002, dur / 2.2)


def _saw(freq, n, parts=10):
    t = np.arange(n) / SR
    y = np.zeros(n, np.float32)
    for k in range(1, parts + 1):
        if freq * k > SR / 2.5:
            break
        y += (np.sin(2 * np.pi * freq * k * t) / k).astype(np.float32)
    return y


def _adsr(n, a=0.01, r=0.08):
    e = np.ones(n, np.float32)
    na, nr = min(n // 2, int(a * SR)), min(n // 2, int(r * SR))
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] = np.linspace(1, 0, nr)
    return e


def _synth(freq, dur, cutoff=1800, detune=0.006):
    n = int(dur * SR)
    y = _saw(freq * (1 - detune), n) + _saw(freq * (1 + detune), n)
    return _lp(y, cutoff) * _adsr(n, 0.008, min(0.12, dur / 3)) * 0.5


def _flute(freq, dur, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.4, 0, 1)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    tone = np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)
    breath = _lp(_hp(np.random.default_rng(seed).standard_normal(n).astype(np.float32), freq * 1.5), freq * 5) * 0.12
    return ((tone + breath) * _adsr(n, 0.09, min(0.25, dur / 3))).astype(np.float32)


def _kick():
    n = int(0.32 * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(48 + 110 * np.exp(-t / 0.028)) / SR
    return (np.sin(ph) * np.exp(-t / 0.11)).astype(np.float32)


def _clap(seed=1):
    n = int(0.22 * SR); t = np.arange(n) / SR
    x = _hp(_lp(np.random.default_rng(seed).standard_normal(n).astype(np.float32), 3200), 900)
    e = np.exp(-t / 0.06) + 0.6 * np.exp(-np.abs(t - 0.012) / 0.004) + 0.5 * np.exp(-np.abs(t - 0.024) / 0.004)
    return (x * e).astype(np.float32)


def _hat(open_=False, seed=2):
    n = int((0.16 if open_ else 0.045) * SR); t = np.arange(n) / SR
    x = _hp(np.random.default_rng(seed).standard_normal(n).astype(np.float32), 6500)
    return (x * np.exp(-t / (0.06 if open_ else 0.012))).astype(np.float32)


def _dum():
    n = int(0.5 * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(70 + 60 * np.exp(-t / 0.03)) / SR
    skin = _lp(np.random.default_rng(5).standard_normal(n).astype(np.float32), 500) * np.exp(-t / 0.02) * 0.5
    return (np.sin(ph) * np.exp(-t / 0.16) + skin).astype(np.float32)


def _tek(seed=6):
    n = int(0.14 * SR); t = np.arange(n) / SR
    ring = np.sin(2 * np.pi * 420 * t) * 0.5 + np.sin(2 * np.pi * 730 * t) * 0.3
    x = _hp(np.random.default_rng(seed).standard_normal(n).astype(np.float32), 1800) * 0.6
    return ((ring + x) * np.exp(-t / 0.03)).astype(np.float32)


def _zill():
    n = int(0.9 * SR); t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((2640, 1), (3970, 0.6), (5280, 0.4), (6710, 0.25)))
    return (y * np.exp(-t / 0.22)).astype(np.float32)


def _reverb(x, secs=1.8, mix=0.22, seed=9):
    n = int(secs * SR); t = np.arange(n) / SR
    ir = np.random.default_rng(seed).standard_normal(n).astype(np.float32) * np.exp(-t / (secs / 5))
    ir = _lp(ir, 5000); ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    wet = _sig.fftconvolve(x, ir)[:len(x)].astype(np.float32)
    return x * (1 - mix) + wet * mix


class _Mix:
    def __init__(self, seconds):
        self.n = int(seconds * SR); self.L = np.zeros(self.n, np.float32); self.R = np.zeros(self.n, np.float32)

    def add(self, clip, at, gain=1.0, pan=0.0):
        a = int(at * SR)
        if a >= self.n or a < 0:
            return
        b = min(self.n, a + len(clip)); c = clip[:b - a] * gain
        self.L[a:b] += c * (1 - max(0, pan)); self.R[a:b] += c * (1 + min(0, pan))


def _motif(rnd, scale, bars=2, steps=8, lo=0, hi=9):
    """A short tune: a random walk on the scale with a clear rhythm, as (step index, scale degree, length in steps)."""
    out, deg = [], rnd.choice([0, 2, 4])
    for b in range(bars):
        k = 0
        while k < steps:
            ln = rnd.choice([1, 1, 2, 2, 3]) if k < steps - 1 else 1
            ln = min(ln, steps - k)
            if rnd.random() < 0.16 and k:
                k += ln; continue  # a rest
            deg = max(lo, min(hi, deg + rnd.choice([-2, -1, -1, 1, 1, 2, 3])))
            out.append((b * steps + k, deg, ln)); k += ln
    return out


def _deg(scale, d):
    return scale[d % len(scale)] + 12 * (d // len(scale))


def score(seconds, style="pulse", seed=1, out=None):
    if style == "longform":  # Your Channel collage look: the low steady bed (see longform_bed below)
        return longform_bed(seconds, seed=seed, out=out)
    rnd = random.Random(seed * 31 + (7 if style == "pulse" else 13))
    M = _Mix(seconds)
    if style == "caravan":
        bpm = rnd.choice([80, 84, 88]); root = 146.83 * 2 ** (rnd.choice([0, -2, 2, 5]) / 12)  # around D3
        scale = [0, 1, 4, 5, 7, 8, 10]  # Hijaz / Phrygian dominant
        chords = [0, 0, 5, 0, 0, 10, 1, 0]
    else:
        bpm = rnd.choice([100, 104, 108]); root = 110.0 * 2 ** (rnd.choice([0, 2, 3, 5, -2]) / 12)
        scale = [0, 2, 3, 5, 7, 8, 10]  # natural minor
        chords = rnd.choice([[0, 8, 3, 10], [0, 5, 8, 7], [0, 3, 10, 8], [0, 10, 8, 5]])
    beat = 60 / bpm; bar = beat * 4; st = beat / 2
    bars = int(seconds / bar) + 1
    A, B = _motif(rnd, scale), _motif(rnd, scale, lo=2, hi=11)
    A2 = A[:-2] + [(s, d + 1, l) for s, d, l in A[-2:]]
    arp = rnd.choice([[0, 2, 4, 7, 4, 2, 4, 7], [0, 4, 7, 4, 9, 7, 4, 2], [7, 4, 2, 0, 2, 4, 7, 9]])
    # 8-bar sections; each names what plays, so the track keeps evolving
    if style == "caravan":
        plan = ["intro", "verse", "verse2", "flute", "break", "verse2", "lift", "flute"]
    else:
        plan = ["intro", "verse", "lift", "break", "verse", "lift2", "break2", "lift"]
    kick, clap, hat, ohat, dum, tek, zill = _kick(), _clap(), _hat(), _hat(True), _dum(), _tek(), _zill()
    duck = np.ones(M.n, np.float32)
    pads = _Mix(seconds); mel = _Mix(seconds); drums = _Mix(seconds)
    for b in range(bars):
        t0 = b * bar; sec = plan[(b // 8) % len(plan)]; inb = b % 8; cyc = b // (8 * len(plan))
        ch = chords[(b // (2 if style == "caravan" else 1)) % len(chords)] if style != "caravan" else chords[b % len(chords)]
        f0 = root * 2 ** (ch / 12)
        last = inb == 7
        if style == "caravan":
            # drone: root + fifth, slow swell
            for mult, g in ((0.5, 0.11), (0.75, 0.07), (1.0, 0.06)):
                pads.add(_lp(_saw(root * mult, int(bar * SR) + 2000, 8), 420) * _adsr(int(bar * SR) + 2000, 0.4, 0.04), t0, g)
            if sec != "intro" and sec != "break":  # frame drum, maqsum feel: Dum Tek . Tek Dum . Tek .
                pat = "DT.TD.T." if not last else "DT.TD.TT"
                if sec == "lift": pat = "DTtTD.Tt" if not last else "DTtTDTTT"
                for k, c in enumerate(pat):
                    if c == "D": drums.add(dum, t0 + k * st, 0.85)
                    elif c == "T": drums.add(tek, t0 + k * st, 0.45, pan=0.25)
                    elif c == "t": drums.add(tek, t0 + k * st, 0.2, pan=-0.3)
                if inb % 4 == 3: drums.add(zill, t0 + 6 * st, 0.12, pan=-0.4)
            if sec in ("intro", "break"):  # sparse harp-like broken chords
                for k in (0, 3, 6):
                    mel.add(_ks(f0 * 2 ** (_deg(scale, arp[k] % 5) / 12), 1.6, 0.35, b * 8 + k), t0 + k * st, 0.30, pan=0.3 - 0.3 * (k % 3))
            if sec in ("verse", "verse2", "lift") and b % 2 == 0:  # lute tune, 2-bar phrases: A A' B A
                ph = [A, A2, B, A][(inb // 2) % 4]
                up = 12 if sec == "lift" or (sec == "verse2" and inb >= 4) else 0
                for s, d, l in ph:
                    fr = root * 2 * 2 ** ((_deg(scale, d) + up) / 12)
                    mel.add(_ks(fr, max(0.5, l * st * 1.6), 0.6, b * 16 + s), t0 + s * st, 0.42, pan=-0.2)
                    if l >= 2 and rnd.random() < 0.3:  # grace note
                        mel.add(_ks(root * 2 * 2 ** ((_deg(scale, d + 1) + up) / 12), 0.2, 0.7, s), t0 + s * st - 0.06, 0.18, pan=-0.2)
            if sec == "flute" and b % 2 == 0:  # long flute notes over the drum
                ph = [B, A][(inb // 2) % 2]
                for s, d, l in ph[::2]:
                    mel.add(_flute(root * 4 * 2 ** (_deg(scale, d) / 12), max(0.7, l * st * 2.4), b + s), t0 + s * st, 0.16, pan=0.3)
                for k in (0, 4):
                    mel.add(_ks(f0 * 2 ** (_deg(scale, arp[k] % 5) / 12), 1.4, 0.3, b + k), t0 + k * st, 0.22, pan=-0.3)
        else:
            # pad chord (root, third, fifth), filter opens in lifts
            cut = 900 if sec in ("intro", "break", "break2") else 1500
            for iv, g in ((0, 0.11), (_deg(scale, 2) - 0, 0.08), (7, 0.08)):
                pads.add(_synth(f0 * 2 * 2 ** (iv / 12), bar + 0.05, cut, 0.008), t0, g, pan=0.25 if iv else -0.25)
            # plucked arp on 8ths (16ths in lifts)
            if sec != "break2":
                div = 2 if sec in ("lift", "lift2") else 1
                for k in range(8 * div):
                    d = arp[(k // 1) % 8] if div == 1 else arp[(k * 3) % 8]
                    fr = f0 * 4 * 2 ** (_deg([0, 3, 7, 10, 12, 15, 19, 22, 24, 27], d) / 12) if False else f0 * 4 * 2 ** (_deg(scale, d) / 12)
                    g = (0.20 if sec in ("intro", "break") else 0.15) * (1.0 if k % (2 * div) == 0 else 0.7)
                    mel.add(_ks(fr, 0.45, 0.55, k), t0 + k * st / div, g, pan=0.35 * (1 if k % 2 else -1))
            if sec not in ("intro", "break", "break2"):
                for k in range(4):  # kick on every beat, bass pulsing off the kick
                    drums.add(kick, t0 + k * beat, 0.9)
                    a = int((t0 + k * beat) * SR); e = min(M.n, a + int(0.22 * SR))
                    if a < M.n: duck[a:e] *= np.linspace(0.45, 1, e - a)
                for k in range(8):
                    drums.add(_synth(f0 / 2, st * 0.85, 420, 0.003), t0 + k * st, 0.5 if k % 2 else 0.32)
                    drums.add(hat, t0 + k * st, 0.10 if k % 2 else 0.05, pan=0.3)
                if sec != "verse" or inb >= 4:
                    drums.add(clap, t0 + beat, 0.30); drums.add(clap, t0 + 3 * beat, 0.30)
                if sec in ("lift", "lift2"):
                    for k in range(16):
                        if k % 2: drums.add(hat, t0 + k * st / 2, 0.035, pan=-0.3)
                    drums.add(ohat, t0 + 3.5 * beat, 0.09, pan=0.3)
                if last:  # fill into the next section
                    for k in range(4): drums.add(clap, t0 + 3 * beat + k * st / 2, 0.12 + 0.05 * k)
            if sec in ("break", "break2") and last:  # riser
                m = int(bar * SR); rs = np.random.default_rng(b).standard_normal(m).astype(np.float32)
                drums.add(_hp(rs, 2500) * np.linspace(0, 1, m, dtype=np.float32) ** 2, t0, 0.10)
            if sec in ("lift", "lift2", "verse") and (sec != "verse" or cyc > 0 or inb >= 4) and b % 2 == 0:  # lead hook
                ph = [A, A2, B, A][(inb // 2) % 4]
                up = 12 if sec == "lift2" else 0
                for s, d, l in ph:
                    fr = root * 4 * 2 ** ((_deg(scale, d) + up) / 12)
                    mel.add(_synth(fr, l * st * 0.92, 2600, 0.004) * 0.9 + _ks(fr, l * st, 0.7, s)[:int(l * st * 0.92 * SR)] * 0.5, t0 + s * st, 0.13, pan=-0.1)
    for ch in ("L", "R"):
        p, m, d = getattr(pads, ch), getattr(mel, ch), getattr(drums, ch)
        wet = _reverb(p * 0.9 + m, 2.2 if style == "caravan" else 1.6, 0.30 if style == "caravan" else 0.22, seed=3 if ch == "L" else 4)
        setattr(M, ch, (wet * (duck if style != "caravan" else 1.0) + d).astype(np.float32))
    y = np.stack([M.L, M.R], axis=1)
    y = np.tanh(y / (np.max(np.abs(y)) + 1e-6) * 1.6) * 0.75  # gentle glue
    fade = int(2 * SR); y[:fade] *= np.linspace(0, 1, fade)[:, None]; y[-fade:] *= np.linspace(1, 0, fade)[:, None]
    if out:
        sf.write(str(out), y, SR)
    return y


# ---------------------------------------------------------------- "longform" (Your Channel, collage look)
# Three pieces, all synthesised here (no samples): longform_bed (low steady bed under the voice),
# longform_cue (one cue per chapter mood) and longform_opening (bass-heavy build, hit on the title, clean stop).
# All return a float32 array of shape (samples, 2) at SR and write a wav when `out` is given, like score().
LONGFORM_MOODS = ("tense", "hope", "grave", "drive")


def _third(scale, ch):
    """Semitones from a chord root (a scale tone) up to its third inside the scale."""
    if ch % 12 in scale:
        i = scale.index(ch % 12)
        return (_deg(scale, i + 2) - scale[i])
    return 3


def _piano(freq, dur, bright=0.5):
    """Soft felt-piano tone: decaying partials, slightly stretched."""
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.zeros(n, np.float64)
    for k in range(1, 9):
        f = freq * k * (1 + 0.0004 * k * k)
        if f > SR / 2.5:
            break
        y += np.sin(2 * np.pi * f * t) * (bright ** (k - 1)) / k * np.exp(-t * (1.1 + 0.9 * k) / max(0.6, dur * 0.55))
    e = np.ones(n); a = max(1, int(0.006 * SR)); e[:a] = np.linspace(0, 1, a)
    r = min(n // 2, int(0.08 * SR))
    if r: e[-r:] *= np.linspace(1, 0, r)
    return (y * e).astype(np.float32)


def _strings(freq, dur, cutoff=1400, attack=0.6, release=0.6):
    """Slow bowed-string pad: three detuned saws, low-passed, slow attack."""
    n = int(dur * SR)
    y = _saw(freq * 0.996, n, 12) + _saw(freq, n, 12) + _saw(freq * 1.005, n, 12)
    return _lp(y, cutoff) * _adsr(n, attack, release) * 0.33


def _thump(freq=55.0, dur=0.22):
    n = int(dur * SR); t = np.arange(n) / SR
    e = np.exp(-t / (dur / 4)); a = max(1, int(0.008 * SR)); e[:a] *= np.linspace(0, 1, a)
    return (np.sin(2 * np.pi * freq * t) * e).astype(np.float32)


def _padd(mix, clip, at, gain=1.0, pan=0.0):
    """_Mix.add, but a clip that starts before time 0 is trimmed instead of dropped."""
    if at < 0:
        clip = clip[int(-at * SR):]; at = 0.0
    mix.add(clip, at, gain, pan)


def _finish(y, peak, out, fade_s=2.0, glue=0.0):
    """Common ending: optional gentle saturation, peak level, fade in and out, write."""
    y = np.nan_to_num(y.astype(np.float32))
    m = float(np.max(np.abs(y))) + 1e-9
    if glue:
        y = np.tanh(y / m * glue); m = float(np.max(np.abs(y))) + 1e-9
    y = y / m * peak
    fade = min(int(fade_s * SR), len(y) // 4)
    if fade > 0:
        y[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)[:, None]
        y[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    y = y.astype(np.float32)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out), y, SR)
    return y


def longform_bed(seconds, seed=1, out=None):
    """Collage bed: soft low pulse, warm pad, sparse plucks. Flat dynamics, made to sit far under a voice.
    Peak is -6 dBFS; the mix step sets the real level (about -35 dB under the voice)."""
    rnd = random.Random(seed * 53 + 101)
    bpm = rnd.choice([80, 84, 88, 92])
    root = 110.0 * 2 ** (rnd.choice([-4, -2, 0, 1, 3]) / 12)
    scale = rnd.choice([[0, 2, 3, 5, 7, 8, 10], [0, 2, 3, 5, 7, 9, 10]])  # natural minor or dorian
    chords = rnd.choice([[0, 0, 8, 10], [0, 3, 0, 10], [0, 0, 5, 3], [0, 8, 3, 0], [0, 5, 0, 10]])
    penta = [0, 3, 5, 7, 10]
    beat = 60 / bpm; bar = beat * 4; st = beat / 2
    bars = int(seconds / bar) + 1
    pads, mel, low = _Mix(seconds), _Mix(seconds), _Mix(seconds)
    xf = 1.4  # pad crossfade, so the chord change has no bump
    for b in range(bars):
        t0 = b * bar
        ch = chords[(b // 2) % len(chords)]; f0 = root * 2 ** (ch / 12)
        if b % 2 == 0:
            n2 = int((2 * bar + xf) * SR)
            for iv, g, pan in ((0, 0.16, 0.0), (7, 0.10, 0.3), (12 + _third(scale, ch), 0.07, -0.3), (12, 0.06, 0.15)):
                _padd(pads, _lp(_saw(f0 * 2 ** (iv / 12) * (1.003 if pan > 0 else 0.998), n2, 6), 520) * _adsr(n2, xf, xf),
                         t0 - xf / 2, g, pan)
        for k in range(4):  # soft pulse, same every bar
            low.add(_thump(f0 / 2 if f0 / 2 > 44 else f0, 0.24), t0 + k * beat, 0.34 if k == 0 else 0.20)
        if b >= 1 and rnd.random() < 0.6:  # sparse plucks
            for _ in range(rnd.choice([1, 1, 2])):
                d = rnd.choice(penta) + 12 * rnd.choice([1, 1, 2])
                mel.add(_lp(_ks(root * 2 ** (d / 12), 1.8, 0.3, b * 7 + d), 2600), t0 + rnd.randrange(8) * st, 0.10,
                        pan=rnd.choice([-0.4, -0.2, 0.2, 0.4]))
    for c in ("L", "R"):
        wet = _reverb(getattr(pads, c) + getattr(mel, c), 2.0, 0.28, seed=11 if c == "L" else 12)
        setattr(pads, c, wet + getattr(low, c))
    return _finish(np.stack([pads.L, pads.R], axis=1), 0.5, out, 2.0)


def longform_cue(seconds, mood="tense", seed=1, out=None):
    """Chapter cue. mood: "tense" (112-124 BPM, phrygian, low ostinato and ticking), "drive" (132-144 BPM, minor,
    four-on-the-floor electronic), "hope" (92-104 BPM, major, piano and harp arpeggios), "grave" (54-66 BPM,
    minor, slow strings and piano, no drums). Peak -2.5 dBFS."""
    if mood not in LONGFORM_MOODS:
        raise ValueError(f"mood must be one of {LONGFORM_MOODS}, got {mood!r}")
    rnd = random.Random(seed * 67 + LONGFORM_MOODS.index(mood) * 11 + 5)
    if mood == "tense":
        bpm = rnd.choice([112, 116, 120, 124]); scale = [0, 1, 3, 5, 7, 8, 10]
        chords = rnd.choice([[0, 0, 1, 0], [0, 0, 8, 1], [0, 10, 1, 0]]); root = 110.0 * 2 ** (rnd.choice([-5, -3, -2, 0]) / 12)
    elif mood == "drive":
        bpm = rnd.choice([132, 136, 140, 144]); scale = rnd.choice([[0, 2, 3, 5, 7, 8, 10], [0, 2, 3, 5, 7, 9, 10]])
        chords = rnd.choice([[0, 8, 3, 10], [0, 3, 10, 8], [0, 10, 8, 5], [0, 5, 8, 7]]); root = 110.0 * 2 ** (rnd.choice([-2, 0, 2, 3]) / 12)
    elif mood == "hope":
        bpm = rnd.choice([92, 96, 100, 104]); scale = [0, 2, 4, 5, 7, 9, 11]
        chords = rnd.choice([[0, 5, 9, 7], [0, 7, 9, 5], [5, 0, 7, 9], [0, 4, 5, 7]]); root = 130.81 * 2 ** (rnd.choice([-3, -1, 0, 2, 4]) / 12)
    else:
        bpm = rnd.choice([54, 58, 62, 66]); scale = [0, 2, 3, 5, 7, 8, 10]
        chords = rnd.choice([[0, 8, 3, 10], [0, 5, 0, 7], [0, 3, 8, 7], [0, 8, 5, 7]]); root = 110.0 * 2 ** (rnd.choice([-4, -2, 0, 1]) / 12)
    beat = 60 / bpm; bar = beat * 4; st = beat / 2
    bars = int(seconds / bar) + 1
    A, B = _motif(rnd, scale), _motif(rnd, scale, lo=2, hi=11)
    pads, mel, drums = _Mix(seconds), _Mix(seconds), _Mix(seconds)
    duck = np.ones(pads.n, np.float32)
    kick, clap, hat, ohat = _kick(), _clap(), _hat(), _hat(True)
    ost = rnd.choice(["x.xx.xx.", "xx.x.xx.", "x.x.xx.x"])
    arp = rnd.choice([[0, 2, 4, 7, 4, 2, 4, 7], [0, 4, 7, 4, 9, 7, 4, 2], [7, 4, 2, 0, 2, 4, 7, 9]])
    for b in range(bars):
        t0 = b * bar; inb = b % 8; sec = (b // 8) % 4; last = inb == 7
        hold = 1 if mood in ("grave", "drive") else 2  # bars per chord
        ch = chords[(b // hold) % len(chords)]; f0 = root * 2 ** (ch / 12); th = _third(scale, ch)
        if mood == "tense":
            if b % 2 == 0:  # dark low strings, root and fifth
                for iv, g, pan in ((0, 0.16, -0.2), (7, 0.09, 0.2), (12 + th, 0.05, 0.0)):
                    _padd(pads, _strings(f0 * 2 ** (iv / 12), 2 * bar + 0.8, 650, 0.8, 0.8), t0 - 0.4, g, pan)
            pat = ost if sec != 3 else ost[:4] + "...."
            for k, c in enumerate(pat):  # staccato low ostinato
                if c == "x":
                    semi = scale[1] if (k == 7 and inb % 2) else 0
                    drums.add(_synth(f0 * 2 ** (semi / 12), st * 0.5, 750, 0.004), t0 + k * st, 0.34 if k % 4 == 0 else 0.24)
            for k in range(8):  # clock tick
                drums.add(hat, t0 + k * st, 0.07 if k % 2 == 0 else 0.035, pan=0.3 if k % 2 else -0.3)
            if b % 2 == 0:
                drums.add(_drum(0.7, 120, 38), t0, 0.8)
            if sec in (1, 3):  # heartbeat
                drums.add(_drum(0.4, 90, 42), t0 + 2 * beat, 0.4); drums.add(_drum(0.4, 90, 42), t0 + 2.5 * beat, 0.3)
            if last:
                for k in range(3): drums.add(_drum(0.35, 150 - 20 * k, 50), t0 + 3 * beat + k * st / 1.5, 0.35 + 0.1 * k)
            if inb in (3, 7):  # high uneasy piano note
                mel.add(_piano(root * 8 * 2 ** (rnd.choice([0, 1, 7, 8]) / 12), 2.4, 0.4), t0 + rnd.choice([0, 2, 4]) * st, 0.10, pan=0.35)
        elif mood == "drive":
            quiet = sec == 0 and inb < 4 and b < 8  # 4-bar intro only once
            cut = 1000 if quiet else 1700
            for iv, g in ((0, 0.10), (th, 0.07), (7, 0.07)):
                pads.add(_synth(f0 * 2 * 2 ** (iv / 12), bar + 0.05, cut, 0.008), t0, g, pan=0.25 if iv else -0.25)
            for k in range(16):  # 16th synth arp
                fr = f0 * 4 * 2 ** (_deg(scale, arp[(k * 3) % 8]) / 12)
                mel.add(_synth(fr, st / 2 * 0.8, 2600, 0.004), t0 + k * st / 2, 0.10 if k % 4 == 0 else 0.065, pan=0.35 * (1 if k % 2 else -1))
            if not quiet:
                for k in range(4):
                    drums.add(kick, t0 + k * beat, 0.9)
                    a = int((t0 + k * beat) * SR); e = min(pads.n, a + int(0.18 * SR))
                    if a < pads.n: duck[a:e] *= np.linspace(0.45, 1, e - a)
                for k in range(8):
                    if k % 2: drums.add(_synth(f0 / 2, st * 0.8, 480, 0.003), t0 + k * st, 0.5)
                    drums.add(hat, t0 + k * st, 0.10 if k % 2 else 0.05, pan=0.3)
                for k in range(16):
                    if k % 2: drums.add(hat, t0 + k * st / 2, 0.03, pan=-0.3)
                drums.add(clap, t0 + beat, 0.28); drums.add(clap, t0 + 3 * beat, 0.28)
                if last:
                    for k in range(4): drums.add(clap, t0 + 3 * beat + k * st / 2, 0.12 + 0.05 * k)
                    drums.add(ohat, t0 + 3.5 * beat, 0.09, pan=0.3)
            if sec in (1, 3) and b % 2 == 0:  # lead hook
                for s, d, l in [A, B][(inb // 2) % 2]:
                    mel.add(_synth(root * 4 * 2 ** (_deg(scale, d) / 12), l * st * 0.9, 2800, 0.004), t0 + s * st, 0.12, pan=-0.1)
        elif mood == "hope":
            if b % 2 == 0:  # warm major strings
                for iv, g, pan in ((0, 0.11, -0.25), (th, 0.08, 0.0), (7, 0.08, 0.25), (-12, 0.10, 0.0)):
                    _padd(pads, _strings(f0 * 2 * 2 ** (iv / 12), 2 * bar + 0.8, 1500, 0.7, 0.8), t0 - 0.35, g, pan)
            tones = [0, 7, 12 + th, 7, 12, 7, 12 + th, 19]
            for k in range(8):  # piano broken chord
                mel.add(_piano(f0 * 2 * 2 ** (tones[k] / 12), 1.3, 0.5), t0 + k * st, 0.20 if k % 4 == 0 else 0.13, pan=0.2 * (1 if k % 2 else -1))
            if sec >= 1:
                drums.add(kick, t0, 0.38); drums.add(kick, t0 + 2 * beat, 0.30)
                for k in (1, 3, 5, 7): drums.add(hat, t0 + k * st, 0.04, pan=0.3)
                for k in (0, 4): drums.add(_piano(f0 / 2, 1.6, 0.35), t0 + k * st, 0.22)
            if sec in (1, 2, 3) and b % 2 == 0:  # harp tune
                for s, d, l in [A, B][(inb // 2) % 2]:
                    mel.add(_ks(root * 4 * 2 ** (_deg(scale, d) / 12), max(0.6, l * st * 1.8), 0.6, b * 16 + s), t0 + s * st, 0.26, pan=-0.3)
        else:  # grave
            for iv, g, pan in ((-12, 0.16, 0.0), (0, 0.12, -0.3), (th, 0.09, 0.3), (7, 0.09, -0.1), (12, 0.05, 0.2)):
                _padd(pads, _strings(f0 * 2 ** (iv / 12) * 2, bar + 1.6, 1100, 1.4, 1.6), t0 - 0.8, g, pan)
            drums.add(_piano(f0 / 2, 4.0, 0.45), t0, 0.30); drums.add(_piano(f0, 4.0, 0.4), t0, 0.16)
            if b >= 1:  # slow piano line, on the beats
                ph = [A, B][(b // 2) % 2]
                for s, d, l in ph[b % 2::2][:3]:
                    mel.add(_piano(root * 2 * 2 ** (_deg(scale, d % 8) / 12), 3.2, 0.42), t0 + (s % 4) * beat, 0.24, pan=0.15)
    long_rev = mood in ("grave", "hope")
    Lr = []
    for c in ("L", "R"):
        wet = _reverb(getattr(pads, c) * 0.9 + getattr(mel, c), 2.6 if long_rev else 1.6, 0.34 if long_rev else 0.22, seed=21 if c == "L" else 22)
        d = getattr(drums, c)
        if mood == "grave":
            d = _reverb(d, 2.6, 0.3, seed=23)
        Lr.append(wet * duck + d)
    return _finish(np.stack(Lr, axis=1), 0.75, out, 2.0 if seconds >= 8 else 0.5, glue=1.5)


def longform_thriller(seconds, intensity=0.7, seed=1, out=None):
    """Thriller underscore for a story chapter: sub drone, a pulsing eighth-note bass, a clock tick, a heartbeat,
    low tremolo strings with a minor-second rub, a four-note phrygian motif, a brass-like "braam" every eight bars
    and a riser into each one. `intensity` 0.3 (grave, almost only drone and heartbeat) to 1.0 (full drive).
    Bass-heavy on purpose, so it can sit loud in the gaps without covering speech. Peak -2.5 dBFS. Original; we own it."""
    it = float(min(1.0, max(0.25, intensity)))
    rnd = random.Random(seed * 89 + int(it * 100) * 7 + 3)
    bpm = rnd.choice([96, 100, 104, 108]) if it >= 0.5 else rnd.choice([72, 76, 80])
    beat = 60 / bpm; bar = beat * 4; st = beat / 2
    root = 55.0 * 2 ** (rnd.choice([-5, -4, -3, -2]) / 12)  # E1 to G1
    bars = int(seconds / bar) + 1
    n = int(seconds * SR); t = np.arange(n) / SR
    low, mid, top, drums = _Mix(seconds), _Mix(seconds), _Mix(seconds), _Mix(seconds)
    # 1. sub drone with a slow throb on the beat
    throb = 1 - 0.28 * (0.5 + 0.5 * np.cos(2 * np.pi * t / beat))
    drone = ((0.55 * np.sin(2 * np.pi * root * t) + 0.30 * np.sin(2 * np.pi * root * 2 * t + 0.3)) * throb).astype(np.float32)
    drone += _lp(_saw(root * 2 * 1.004, n, 8) + _saw(root * 2 * 0.996, n, 8), 150) * 0.20
    low.L += drone * 0.5; low.R += drone * 0.5
    motif = rnd.choice([[0, 1, 0, -2], [0, 3, 1, 0], [7, 8, 7, 3], [0, 1, 3, 1]])
    hat, kick = _hat(), _kick()
    for b in range(bars):
        t0 = b * bar; inb = b % 8; sec = (b // 8) % 4; last = inb == 7
        lvl = min(1.0, it * (0.75 + 0.1 * sec) + (0.1 if inb >= 4 else 0))  # each eight bars push a little harder
        cut = 420 + 900 * lvl + (160 if inb >= 6 else 0)
        # 2. pulsing bass, eighth notes; the flat second leans in at the end of every fourth bar
        for k in range(8):
            if lvl < 0.5 and k % 2:
                continue
            semi = 1 if (k == 7 and b % 4 == 3) else 0
            low.add(_synth(root * 2 * 2 ** (semi / 12), st * 0.62, cut, 0.005), t0 + k * st, (0.50 if k % 4 == 0 else 0.34) * (0.6 + 0.4 * lvl))
        # 3. clock
        for k in range(8):
            top.add(hat, t0 + k * st, (0.085 if k % 2 == 0 else 0.045) * (0.5 + 0.5 * lvl), pan=0.35 if k % 2 else -0.35)
        if lvl > 0.8:
            for k in range(16):
                if k % 2: top.add(hat, t0 + k * st / 2, 0.022, pan=0.1)
        # 4. heartbeat
        if lvl >= 0.55 or b % 2 == 0:
            drums.add(_drum(0.5, 95, 40), t0, 0.80); drums.add(_drum(0.4, 85, 40), t0 + st * 0.75, 0.50)
        if lvl >= 0.75:
            drums.add(kick, t0 + 2 * beat, 0.55)
        # 5. low strings (root and fifth), and a high tremolo minor second that swells through the phrase
        if b % 2 == 0:
            for iv, g, pan in ((0, 0.15, -0.2), (7, 0.085, 0.2)):
                _padd(mid, _strings(root * 4 * 2 ** (iv / 12), 2 * bar + 0.9, 560 + 300 * lvl, 0.9, 0.9), t0 - 0.45, g, pan)
            m = int((2 * bar) * SR); tt = np.arange(m) / SR
            trem = (0.55 + 0.45 * np.sin(2 * np.pi * 11.5 * tt)).astype(np.float32)
            sw = (0.25 + 0.75 * ((inb + tt / bar) / 8.0)).astype(np.float32)
            for iv, pan in ((0, 0.4), (1, -0.4)):
                rub = _lp(_saw(root * 16 * 2 ** (iv / 12), m, 8), 2600) * trem * sw * _adsr(m, 0.5, 0.6)
                mid.add(rub, t0, 0.030 + 0.035 * lvl, pan=pan)
        # 6. the motif: four notes, low piano, every four bars
        if b % 4 == 0 and lvl >= 0.45:
            for k, d in enumerate(motif):
                mid.add(_piano(root * 4 * 2 ** (d / 12), 2.6, 0.38), t0 + k * 2 * st + (st if k == 3 else 0), 0.22, pan=0.12)
        # 7. braam at the top of each phrase, riser and toms into it
        if inb == 0 and b > 0 or (b == 0 and it >= 0.6):
            m = int(3.2 * SR); e = np.exp(-np.arange(m) / (1.1 * SR)).astype(np.float32); e[:int(0.03 * SR)] *= np.linspace(0, 1, int(0.03 * SR))
            br = sum(_saw(root * 2 * r * d, m, 14) for r in (1, 1.5, 2) for d in (0.994, 1.0, 1.007))
            br = np.tanh(_lp(br, 420 + 380 * lvl) * 0.5) * e
            low.add(br.astype(np.float32), t0, 0.42 * (0.6 + 0.4 * lvl))
            drums.add(_drum(0.9, 130, 34), t0, 1.0)
        if last:
            m = int(bar * SR); w = np.linspace(0, 1, m, dtype=np.float32)
            nz = np.random.default_rng(seed * 13 + b).standard_normal(m).astype(np.float32)
            top.add((_lp(nz, 500) * (1 - w) + _hp(_lp(nz, 5000), 900) * w * 0.6) * w ** 2.2, t0, 0.16 + 0.12 * lvl)
            if lvl >= 0.55:
                for k in range(4): drums.add(_drum(0.32, 150 - 22 * k, 48), t0 + 3 * beat + k * st / 2, 0.36 + 0.10 * k, pan=-0.3 + 0.2 * k)
    Lr = []
    for c in ("L", "R"):
        wet = _reverb(getattr(mid, c) * 2.6 + getattr(top, c) * 2.4, 2.2, 0.30, seed=41 if c == "L" else 42)
        Lr.append(getattr(low, c) * 0.62 + wet + getattr(drums, c) * 0.8)  # enough above 300 Hz to be heard on a phone
    return _finish(np.stack(Lr, axis=1), 0.75, out, 2.0 if seconds >= 8 else 0.5, glue=1.6)


def longform_opening(seconds, title_at, seed=1, out=None):
    """Opening cue: bass-heavy drone and pulse that build steadily to `title_at`, one deep hit on the title,
    then a clean stop: the hit tail is faded out by title_at + 0.35 s and every sample after that is exactly 0.
    Peak -1 dBFS (the opening is meant to be far louder than the body)."""
    n = int(seconds * SR)
    title_at = float(min(max(0.5, title_at), max(0.5, seconds - 0.4)))
    rnd = random.Random(seed * 71 + 17)
    bpm = rnd.choice([108, 112, 116, 120, 126]); beat = 60 / bpm
    root = 55.0 * 2 ** (rnd.choice([-5, -3, -2, 0]) / 12)  # E1 to A1
    t = np.arange(n) / SR
    ti = int(title_at * SR)
    grow = np.clip(t / title_at, 0, 1) ** 1.5
    ramp = (0.10 + 0.90 * grow).astype(np.float32)
    # sub drone with a slow throb locked to the beat
    throb = 1 - (0.10 + 0.30 * grow) * (0.5 + 0.5 * np.cos(2 * np.pi * t / beat - 2 * np.pi * (title_at % beat) / beat))
    y = ((0.50 * np.sin(2 * np.pi * root * t) + 0.26 * np.sin(2 * np.pi * root * 2 * t + 0.4)
          + 0.12 * np.sin(2 * np.pi * root * 3 * t)) * throb).astype(np.float32)
    y += _lp(_saw(root * 2 * 1.004, n, 8) + _saw(root * 2 * 0.997, n, 8), 170) * 0.22
    # dark colour above the bass: a quiet minor chord, kept low so the cue stays bass-heavy
    third = rnd.choice([3, 3, 1])
    col = _lp(_saw(root * 4, n, 10) + _saw(root * 4 * 2 ** (third / 12), n, 10) + _saw(root * 6, n, 10), 1100) * 0.11
    y = (y + col) * ramp
    # pulse: beats counted back from the title so the last one lands exactly on it; it thickens as it nears
    nb = int(title_at / beat)
    for k in range(1, nb + 1):
        at = title_at - k * beat; g = 0.10 + 0.90 * (at / title_at) ** 1.5
        if k <= 16 or k % 2 == 0:
            _add(y, _drum(0.45, 105, 40), at, 0.95 * g)
        if k <= 16:
            _add(y, _synth(root * 2, beat * 0.45, 260, 0.004), at, 0.55 * g)
        if k <= 8:
            _add(y, _drum(0.3, 90, 44), at + beat / 2, 0.55 * g)
        if k <= 2:
            for q in (0.25, 0.75): _add(y, _drum(0.2, 120, 50), at + beat * q, 0.5 * g)
        if k <= 32:  # a clock tick on the half beats, so the build is also heard on small speakers
            _add(y, _hat(False, 40 + k % 3), at, 0.10 * g); _add(y, _hat(False, 43), at + beat / 2, 0.06 * g)
    # riser: low noise that opens up, and a bass tone sliding up an octave
    r0 = max(0.0, title_at - min(4.0, title_at * 0.5)); m = ti - int(r0 * SR)
    if m > 64:
        nz = np.random.default_rng(seed + 5).standard_normal(m).astype(np.float32)
        w = np.linspace(0, 1, m, dtype=np.float32)
        ris = (_lp(nz, 180) * (1 - w) + _lp(nz, 900) * w * 0.5) * w ** 2
        _add(y, ris, r0, 0.30)
        gl = np.sin(2 * np.pi * np.cumsum(root * 2 * 2 ** np.linspace(0, 1, m)) / SR).astype(np.float32) * w ** 2
        _add(y, gl, r0, 0.30)
    y = _reverb(y, 1.2, 0.10, seed=31)
    y[ti:] = 0  # nothing from the build rings past the title
    dip = min(ti, int(0.07 * SR))
    if dip: y[ti - dip:ti] *= np.linspace(1, 0.15, dip, dtype=np.float32)  # a breath before the hit
    pre = float(np.max(np.abs(y[:ti]))) + 1e-9 if ti else 1.0
    # the hit
    hm = int(0.5 * SR); ht = np.arange(hm) / SR
    boom = np.sin(2 * np.pi * np.cumsum(36 + 95 * np.exp(-ht / 0.035)) / SR) * np.exp(-ht / 0.16)
    boom += 0.5 * np.sin(2 * np.pi * root * ht) * np.exp(-ht / 0.2)
    thud = _lp(np.random.default_rng(seed + 9).standard_normal(hm).astype(np.float32), 350) * np.exp(-ht / 0.05) * 1.2
    snap = _hp(np.random.default_rng(seed + 10).standard_normal(hm).astype(np.float32), 2500) * np.exp(-ht / 0.006) * 0.12
    hit = (boom + thud + snap).astype(np.float32); hit /= float(np.max(np.abs(hit))) + 1e-9
    _add(y, hit, title_at, pre * 1.5)
    hi = _hp(y, 300)
    L, R = y, (y - hi) + np.roll(hi, 180)  # bass stays centred, a little width above it
    st2 = np.stack([L, R], axis=1)
    st2 = np.tanh(st2 / (float(np.max(np.abs(st2))) + 1e-9) * 1.3)
    st2 = st2 / (float(np.max(np.abs(st2))) + 1e-9) * 0.89
    g = np.ones(n, np.float32)  # the clean stop
    a, b = min(n, ti + int(0.12 * SR)), min(n, ti + int(0.35 * SR))
    if b > a: g[a:b] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, b - a))
    g[b:] = 0.0
    st2 = (st2 * g[:, None]).astype(np.float32)
    st2[b:] = 0.0
    fi = min(int(0.4 * SR), ti)
    if fi: st2[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    st2 = np.nan_to_num(st2)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out), st2, SR)
    return st2


# ---------------------------------------------------------------------------------------------------------------
# Tense cue library (2026-12-23): seven different thriller arrangements, a three-act trailer cue and one-shots.
# Designed and tuned by measurement only (levels, spectrum, tempo, onsets): nobody on the project can listen.
# See tools/music_audition.py and assets/music/audition/REPORT.md. Original; we own it.
# ---------------------------------------------------------------------------------------------------------------
LONGFORM_TENSE_STYLES = ("dread", "chase", "heartbeat", "strings", "politik", "grief", "reveal")
# bpm range (rises with intensity), metre, share of energy wanted below 300 Hz at intensity 0.7
_TENSE = {
    "dread": dict(bpm=(60, 70), meter="4/4", low=0.79),
    "chase": dict(bpm=(120, 132), meter="4/4", low=0.70),
    "heartbeat": dict(bpm=(70, 80), meter="4/4", low=0.76),
    "strings": dict(bpm=(100, 116), meter="4/4", low=0.66),
    "politik": dict(bpm=(112, 124), meter="7/8", low=0.70),
    "grief": dict(bpm=(54, 63), meter="4/4", low=0.50),
    "reveal": dict(bpm=(84, 100), meter="4/4", low=0.76),
}
_TC = {}


def _cz(key, fn):
    """Small note cache: the same note is built once per render."""
    v = _TC.get(key)
    if v is None:
        v = _TC[key] = fn()
    return v


def longform_tense_plan(style, intensity=0.7, seed=1):
    """The tempo, metre and key root longform_tense() will use for these arguments (for reports and for the editor)."""
    if style not in _TENSE:
        raise ValueError(f"style must be one of {LONGFORM_TENSE_STYLES}")
    it = float(min(1.0, max(0.25, intensity)))
    rnd = random.Random(seed * 131 + LONGFORM_TENSE_STYLES.index(style) * 17 + 5)
    lo, hi = _TENSE[style]["bpm"]
    bpm = int(round(lo + (hi - lo) * min(1.0, 0.25 * rnd.random() + 0.75 * (it - 0.25) / 0.75)))
    root = 55.0 * 2 ** (rnd.choice([-5, -4, -3, -2]) / 12)  # E1 to G1
    meter = _TENSE[style]["meter"]
    beat = 60 / bpm
    return dict(style=style, bpm=bpm, meter=meter, root_hz=round(root, 2), intensity=it,
                bar_s=round(beat * (3.5 if meter == "7/8" else 4), 4), low_share_target=_TENSE[style]["low"])


def _tilt(y, share, lo=0.2, hi=8.0, causal=False):
    """Scale everything above 300 Hz so that `share` of the energy sits below 300 Hz. The split is zero-phase,
    or causal (nothing moves ahead of a hit) when asked."""
    sos = _sig.butter(4, 300 / (SR / 2), "low", output="sos")
    if causal:  # a causal split cannot be subtracted (phase), so measure both bands and add a scaled high band
        low = _sig.sosfilt(sos, y, axis=0)
        rest = _sig.sosfilt(_sig.butter(4, 300 / (SR / 2), "high", output="sos"), y, axis=0).astype(np.float32)
        el = float(np.sum(low.astype(np.float64) ** 2)); eh = float(np.sum(rest.astype(np.float64) ** 2)) + 1e-12
        g = float(np.sqrt(max(el, 1e-12) * (1 - share) / share / eh))
        return (y + rest * (min(hi, max(lo, g)) - 1)).astype(np.float32)
    low = _sig.sosfiltfilt(sos, y, axis=0).astype(np.float32); rest = y - low
    el = float(np.sum(low.astype(np.float64) ** 2)); eh = float(np.sum(rest.astype(np.float64) ** 2)) + 1e-12
    g = float(np.sqrt(max(el, 1e-12) * (1 - share) / share / eh))
    return low + rest * min(hi, max(lo, g))


def _noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def _metal(freq, dur, seed=0):
    """Bowed metal: inharmonic bar partials, each a beating pair, with bow noise; swells in and out."""
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.zeros(n)
    for r, a in ((1, 1.0), (2.76, 0.55), (5.40, 0.30), (8.93, 0.16)):
        f = freq * r
        if f > 9000:
            break
        y += a * (np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * 1.0031 * t + r))
    sw = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    scrape = _lp(_hp(_noise(n, seed + 77), freq * 2), freq * 6) * 0.25
    return ((y * 0.25 + scrape) * sw).astype(np.float32)


def _marimba(freq, dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.16) + 0.55 * np.sin(2 * np.pi * freq * 4 * t) * np.exp(-t / 0.05)
    if freq * 10 < 9000:
        y += 0.14 * np.sin(2 * np.pi * freq * 10 * t) * np.exp(-t / 0.018)
    a = max(1, int(0.002 * SR)); y[:a] *= np.linspace(0, 1, a)
    r = int(0.02 * SR); y[-r:] *= np.linspace(1, 0, r)
    return y.astype(np.float32)


def _rim(seed=3):
    n = int(0.07 * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 1750 * t) + 0.5 * np.sin(2 * np.pi * 2900 * t) + _hp(_noise(n, seed), 2500) * 0.5
    return (y * np.exp(-t / 0.011)).astype(np.float32)


def _spicc(freq, dur, cutoff=2400):
    """Short bounced-bow string note."""
    n = int(dur * SR); t = np.arange(n) / SR
    y = _lp(_saw(freq * 0.997, n, 14) + _saw(freq * 1.004, n, 14), cutoff)
    e = np.exp(-t / (dur * 0.38)); a = max(1, int(0.005 * SR)); e[:a] *= np.linspace(0, 1, a)
    r = min(n // 2, int(0.01 * SR)); e[-r:] *= np.linspace(1, 0, r)
    bite = _hp(_noise(n, int(freq)), 1800) * np.exp(-t / 0.012) * 0.10
    return ((y * 0.5 + bite) * e).astype(np.float32)


def _ping(freq, dur=1.8):
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * freq * t) + 0.30 * np.sin(2 * np.pi * freq * 2.01 * t) + 0.12 * np.sin(2 * np.pi * freq * 3.02 * t)
    e = np.exp(-t / (dur / 4.5)); a = max(1, int(0.003 * SR)); e[:a] *= np.linspace(0, 1, a)
    r = int(0.05 * SR); e[-r:] *= np.linspace(1, 0, r)
    return (y * e).astype(np.float32)


def _brass(freq, dur, cutoff=700, decay=None):
    """Low brass-like stab or braam: stacked detuned saws (root, fifth, octave), low-passed and saturated."""
    n = int(dur * SR); t = np.arange(n) / SR
    y = sum(_saw(freq * r * d, n, 14) for r in (1, 1.5, 2) for d in (0.994, 1.0, 1.007))
    y = np.tanh(_lp(y, cutoff) * 0.5)
    e = np.exp(-t / (decay or dur / 2.6)); a = max(1, int(0.03 * SR)); e[:a] *= np.linspace(0, 1, a)
    r = min(n // 2, int(0.06 * SR)); e[-r:] *= np.linspace(1, 0, r)
    return (y * e).astype(np.float32)


def _shepard(n, centre=220.0, octs_per_s=0.06):
    """Endlessly rising tone: eight octave-spaced sines under a bell-shaped loudness curve."""
    t = np.arange(n) / SR; pos = octs_per_s * t; K = 8
    y = np.zeros(n)
    for k in range(K):
        o = (k + pos) % K - K / 2
        y += np.exp(-0.5 * (o / 1.25) ** 2) * np.sin(2 * np.pi * np.cumsum(centre * 2.0 ** o) / SR + k)
    return (y * 0.3).astype(np.float32)


def _swell_noise(m, seed, lo=500, hi=5000, hp=900):
    """Noise riser of m samples: dark to bright, quiet to loud."""
    w = np.linspace(0, 1, m, dtype=np.float32); nz = _noise(m, seed)
    return (_lp(nz, lo) * (1 - w) + _hp(_lp(nz, hi), hp) * w * 0.6) * w ** 2.2


def sting(kind, seed=1):
    """Short one-shots for the editor (mono float32 at 44.1 kHz, peak 0.9, sound starts at sample 0 except the riser,
    which ENDS at its loudest on its last sample): "impact" 1.5 s deep boom with tail, "braam" 2.5 s brass-like,
    "riser" 1.5 s, "whoosh" 0.5 s, "tick" 0.05 s, "sub_drop" 1.2 s falling sub."""
    rnd = random.Random(seed * 53 + 11); k = 2 ** (rnd.uniform(-1.0, 1.0) / 12)  # up to a semitone either way
    if kind == "impact":
        n = int(1.5 * SR); t = np.arange(n) / SR
        y = np.sin(2 * np.pi * np.cumsum(36 * k + 110 * np.exp(-t / 0.04)) / SR) * np.exp(-t / 0.28)
        y += 0.5 * np.sin(2 * np.pi * 41 * k * t) * np.exp(-t / 0.45)
        y += _lp(_noise(n, seed + 9), 350) * np.exp(-t / 0.06) * 1.2
        y += _hp(_noise(n, seed + 10), 2500) * np.exp(-t / 0.008) * 0.15
        y += _hp(_lp(_noise(n, seed + 11), 3000), 300) * (np.exp(-t / 0.045) * 1.5 + np.exp(-t / 0.30) * 0.30)  # the crack and room tail a phone can play
    elif kind == "braam":
        n = int(2.5 * SR); t = np.arange(n) / SR
        y = _brass(55.0 * k, 2.5, 1100, decay=0.95).astype(np.float64) * (1 + 0.18 * np.sin(2 * np.pi * 27 * t))
        y += 0.5 * np.sin(2 * np.pi * 55.0 * k * t) * np.exp(-t / 0.9)
    elif kind == "riser":
        n = int(1.5 * SR); w = np.linspace(0, 1, n)
        y = _swell_noise(n, seed + 12).astype(np.float64) * 1.6
        y += 0.5 * np.sin(2 * np.pi * np.cumsum(200 * k * 2 ** (2 * w)) / SR) * w ** 2
        y += 0.5 * np.sin(2 * np.pi * np.cumsum(55 * k * 2 ** w) / SR) * w ** 2
    elif kind == "whoosh":
        n = int(0.5 * SR); w = np.linspace(0, 1, n); nz = _noise(n, seed + 13)
        y = (_lp(nz, 700) * (1 - w) + _hp(_lp(nz, 6000), 1200) * w) * np.sin(np.pi * w) ** 2
    elif kind == "tick":
        n = int(0.05 * SR); t = np.arange(n) / SR
        y = (np.sin(2 * np.pi * 2200 * k * t) + 0.5 * _hp(_noise(n, seed + 14), 4000)) * np.exp(-t / 0.004)
    elif kind == "sub_drop":
        n = int(1.2 * SR); t = np.arange(n) / SR
        ph = 2 * np.pi * np.cumsum(28 + 62 * k * np.exp(-t / 0.35)) / SR
        y = (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.10 * np.sin(4 * ph) + 0.10 * np.sin(8 * ph)) * np.exp(-t / 0.5)
        a = int(0.005 * SR); y[:a] *= np.linspace(0, 1, a)
    else:
        raise ValueError('kind must be "impact", "braam", "riser", "whoosh", "tick" or "sub_drop"')
    y = np.asarray(y, np.float64)
    if kind != "riser":
        r = min(len(y) // 2, int(0.05 * SR)); y[-r:] *= np.linspace(1, 0, r)
    return (y / (np.max(np.abs(y)) + 1e-9) * 0.9).astype(np.float32)


STING_KINDS = ("impact", "braam", "riser", "whoosh", "tick", "sub_drop")


class _Ctx:
    pass


def _buses(seconds):
    return _Mix(seconds), _Mix(seconds), _Mix(seconds), _Mix(seconds)


def _tense_out(low, mid, top, drums, rev=(2.2, 0.30), gains=(0.62, 2.6, 2.4, 0.8)):
    ch = []
    for c in ("L", "R"):
        wet = _reverb(getattr(mid, c) * gains[1] + getattr(top, c) * gains[2], rev[0], rev[1], seed=41 if c == "L" else 42)
        ch.append(getattr(low, c) * gains[0] + wet + getattr(drums, c) * gains[3])
    return np.stack(ch, axis=1)


def _t_dread(c):
    """Slow sub drone that moves every eight bars, distant low piano, bowed-metal swells, air; almost no drums."""
    it, root, beat = c.it, c.root, c.beat; bar = 4 * beat; S = c.seconds
    bars = int(S / bar) + 1; n = int(S * SR)
    low, mid, top, drums = _buses(S)
    shifts = [0, -4, 0, 1, 0, -2, 0, 3]
    scale = [0, 1, 3, 5, 6, 7, 8, 10]
    for s in range(bars // 8 + 1):
        f = root * 2 ** (shifts[(s + c.seed) % 8] / 12); m = int((8 * bar + 3.0) * SR); tt = np.arange(m) / SR
        d = 0.60 * np.sin(2 * np.pi * f * tt) + 0.45 * np.sin(2 * np.pi * f * 1.004 * tt) + 0.25 * np.sin(2 * np.pi * 2 * f * tt + 0.5)
        d = d * (1 - 0.30 * (0.5 + 0.5 * np.cos(2 * np.pi * tt / (2 * bar))))
        d = d.astype(np.float32) + _lp(_saw(2 * f * 1.003, m, 8) + _saw(3 * f * 0.998, m, 8), 140 + 80 * it) * 0.25
        _padd(low, d * _adsr(m, 1.5, 1.5), s * 8 * bar - 1.5, 0.5)
    for b in range(bars):
        t0 = b * bar; sec = b // 8; inb = b % 8
        rs = random.Random(c.seed * 977 + b * 31 + 1)
        pool = [scale[(i + 2 * sec) % len(scale)] for i in (0, 1, 2, 4)]  # the notes on offer change each section
        if b % 2 == 0 or it >= 0.85:
            for j in range(1 if it < 0.6 else 2):
                d = rs.choice(pool); o = rs.choice([4, 4, 8])
                at = t0 + rs.choice([0.0, 1.5, 2.5, 3.0]) * beat + j * beat * 1.5
                mid.add(_cz(("pn", d, o), lambda: _piano(root * o * 2 ** (d / 12), 4.5, 0.30)), at, 0.20 * (0.6 + 0.4 * it), pan=rs.uniform(-0.3, 0.3))
                if sec % 2 == 1 and j == 0:  # a minor second answering a beat later
                    mid.add(_cz(("pn", d + 1, o), lambda: _piano(root * o * 2 ** ((d + 1) / 12), 4.5, 0.30)), at + beat, 0.12 * (0.6 + 0.4 * it), pan=rs.uniform(-0.3, 0.3))
        if b % 4 == 2 or (it >= 0.7 and b % 4 == 0 and sec % 2 == 1):
            d = rs.choice([0, 1, 6, 7]); dur = 2 * bar + 1.0
            mid.add(_cz(("mt", d, sec % 2), lambda: _metal(root * (8 if sec % 2 == 0 else 12) * 2 ** (d / 12), dur, seed=b)), t0, 0.10 + 0.10 * it, pan=rs.choice([-0.5, 0.5]))
        if (inb == 0 and b > 0) or (it >= 0.6 and inb == 4):
            drums.add(_drum(1.0, 70, 30), t0, 0.30 + 0.35 * it)  # one far thud; the only drum
        if it >= 0.8 and inb == 7:
            m = int(bar * SR); top.add(_swell_noise(m, c.seed * 13 + b, 400, 3500, 700), t0, 0.10)
    air = _hp(_lp(_noise(n, c.seed + 3), 3000), 900) * (0.55 + 0.45 * np.sin(2 * np.pi * np.arange(n) / SR / (4 * bar))).astype(np.float32)
    top.L += air * 0.020 * (0.6 + 0.6 * it); top.R += np.roll(air, 331) * 0.020 * (0.6 + 0.6 * it)
    return _tense_out(low, mid, top, drums, rev=(4.0, 0.55)), 1.3


def _t_chase(c):
    """Sixteenth hats, a sixteenth ostinato bass with octave jumps, toms and no snare, a filter that opens over
    each eight bars, kick on the floor."""
    it, root, beat = c.it, c.root, c.beat; bar = 4 * beat; st = beat / 4; S = c.seconds
    bars = int(S / bar) + 1; n = int(S * SR); t = np.arange(n) / SR
    low, mid, top, drums = _buses(S)
    pats = [[0, 0, 12, 0, 0, 12, 0, 0, 0, 0, 12, 0, 3, 12, 1, 0], [0, 12, 0, 0, 12, 0, 0, 12, 0, 12, 0, 0, 12, 0, 10, 12],
            [0, 0, 12, 0, 3, 0, 12, 0, 5, 0, 12, 0, 3, 12, 1, 0], [0, 12, 12, 0, 0, 12, 0, 12, 0, 0, 12, 0, 1, 13, 1, 0]]
    chords = [[0] * 8, [0, 0, 0, 0, -4, -4, -2, -2], [0, 0, 3, 3, 0, 0, 1, 1], [0, 0, -2, -2, -4, -4, 1, 1]]
    tomsets = [[(3, 190), (6, 150), (11, 190), (14, 110)], [(2, 150), (7, 110), (10, 190), (15, 150)],
               [(3, 110), (6, 110), (9, 150), (12, 190)], [(1, 190), (6, 150), (10, 110), (13, 150), (15, 190)]]
    sub = (np.sin(2 * np.pi * root * t) * (1 - 0.5 * np.exp(-((t % beat) / 0.09)))).astype(np.float32)
    low.L += sub * 0.16; low.R += sub * 0.16
    hat, ohat, kick = _hat(), _hat(True), _kick()
    for b in range(bars):
        t0 = b * bar; sec = b // 8; inb = b % 8; v = (sec + c.seed) % 4
        pat = pats[v]; ch = chords[v][inb]
        half = (v == 3 and inb < 2)  # a two-bar breakdown at the top of every fourth variation
        for k in range(16):
            if (it < 0.45 or half) and k % 2:
                continue
            semi = pat[k] + ch
            cut = 350 + (1300 + 700 * it) * ((inb + k / 16) / 8) ** 1.3 + (250 if k % 4 == 0 else 0)
            cq = int(cut / 60) * 60
            low.add(_cz(("cb", semi, cq), lambda: _synth(root * 2 * 2 ** (semi / 12), st * 0.82, cq, 0.005)), t0 + k * st,
                    (0.46 if k % 4 == 0 else 0.33) * (0.6 + 0.4 * it))
        for k in range(16):
            if it < 0.45 and k % 2:
                continue
            g = 0.090 if k % 4 == 0 else (0.060 if k % 2 == 0 else 0.042)
            top.add(hat, t0 + k * st, g * (0.5 + 0.5 * it), pan=(-0.35, 0.15, 0.35, -0.15)[k % 4])
        if sec >= 1 and not half:
            top.add(ohat, t0 + 14 * st, 0.05, pan=0.3); top.add(ohat, t0 + 6 * st, 0.035, pan=-0.3)
        for k in range(4):
            if half and k:
                continue
            if it >= 0.6 or k % 2 == 0:
                if not (inb == 7 and k >= 2):
                    drums.add(kick, t0 + k * beat, 0.70)
        if not half:
            for pos, f0 in tomsets[v]:
                drums.add(_cz(("tm", f0), lambda: _drum(0.30, f0, f0 * 0.45)), t0 + pos * st, 0.34 + 0.2 * it, pan=(f0 - 150) / 130)
        if v in (1, 3) and not half:
            for pos in (6, 13):
                for iv, pan in ((0, -0.4), (3, 0.0), (7, 0.4)):
                    mid.add(_cz(("sb", iv + ch), lambda: _synth(root * 8 * 2 ** ((iv + ch) / 12), st * 1.6, 2200, 0.008)), t0 + pos * st, 0.075, pan=pan)
        if v in (2, 3) and it >= 0.5:
            arp = [0, 7, 12, 7, 3, 7, 10, 7] if v == 2 else [12, 7, 3, 7, 12, 15, 12, 7]
            for k, d in enumerate(arp):
                mid.add(_cz(("ar", d + ch), lambda: _synth(root * 16 * 2 ** ((d + ch) / 12), st * 1.2, 3200, 0.004)), t0 + k * 2 * st, 0.05, pan=0.45 if k % 2 else -0.45)
        if inb == 7:
            m = int(bar * SR); top.add(_swell_noise(m, c.seed * 13 + b), t0, 0.14 + 0.10 * it)
            for k in range(8):
                f0 = 200 - 14 * k
                drums.add(_drum(0.28, f0, f0 * 0.45), t0 + 2 * beat + k * st, 0.30 + 0.05 * k, pan=-0.4 + 0.1 * k)
    return _tense_out(low, mid, top, drums, rev=(1.4, 0.18)), 1.7


def _t_heartbeat(c):
    """The lub-dub is the lead. A pad breathes in and out once every two bars; a few high pings with echoes."""
    it, root, beat = c.it, c.root, c.beat; bar = 4 * beat; S = c.seconds
    bars = int(S / bar) + 1; n = int(S * SR); t = np.arange(n) / SR
    low, mid, top, drums = _buses(S)

    def thud(dur, f0, f1, click):
        d = _drum(dur, f0, f1); m = len(d); tt = np.arange(m) / SR
        return d + _hp(_lp(_noise(m, int(f0)), 1500), 250) * np.exp(-tt / 0.014).astype(np.float32) * click
    lub, dub = thud(0.55, 95, 36, 0.40), thud(0.40, 80, 40, 0.28)
    dr = (0.5 * np.sin(2 * np.pi * root * t) + 0.2 * np.sin(2 * np.pi * root * 2 * t + 0.7)).astype(np.float32)
    low.L += dr * 0.22; low.R += dr * 0.22
    chords = [(0, 7, 15), (-4, 3, 12), (5, 12, 20), (0, 7, 14)]
    pent = [0, 3, 7, 10, 12, 15]
    for b in range(bars):
        t0 = b * bar; sec = b // 8; inb = b % 8; v = (sec + c.seed) % 4
        rs = random.Random(c.seed * 613 + b * 29 + 2)
        for k in range(4):
            if it < 0.5 and k % 2:
                continue
            if v == 3 and inb == 7 and k < 2:
                continue  # the heart misses two beats, then flutters
            g = 1.0 if k == 0 else 0.82
            drums.add(lub, t0 + k * beat, g); drums.add(dub, t0 + (k + 0.30) * beat, g * 0.58)
        if v == 3 and inb == 7 and it >= 0.6:
            for k in range(4):
                drums.add(dub, t0 + (2 + k * 0.5) * beat + 0.15 * beat, 0.5)
        if v == 2 and it >= 0.75:  # third section: a second, faster heart low in the mix
            for k in range(8):
                drums.add(dub, t0 + (k * 0.5 + 0.65) * beat, 0.22, pan=0.4)
        if b % 2 == 0:
            ch = chords[(v + (inb // 4)) % 4] if it >= 0.5 else chords[v]
            dur = 2 * bar + 1.0; m = int(dur * SR); tt = np.arange(m) / SR
            br = np.sin(np.pi * np.clip(tt / (2 * bar), 0, 1)).astype(np.float32) ** 2
            for iv, g, pan in zip(ch, (0.16, 0.10, 0.08), (-0.3, 0.3, 0.0)):
                f = root * 4 * 2 ** (iv / 12)
                dark = _cz(("hd", iv, round(dur, 3)), lambda: _strings(f, dur, 700, 0.3, 0.9))
                brt = _cz(("hb", iv, round(dur, 3)), lambda: _strings(f, dur, 2600, 0.3, 0.9))
                mid.add(dark * (0.30 + 0.70 * br) + brt * br ** 2 * (0.35 + 0.4 * it), t0, g, pan=pan)
        if b % 2 == 0 or it >= 0.7:
            for j in range(rs.choice([1, 1, 2]) + (1 if it >= 0.9 else 0)):
                d = rs.choice(pent) + (12 if v == 1 else 0); at = t0 + rs.choice([0.5, 1.5, 2.5, 3.5, 2.0]) * beat + j * beat
                pg = _cz(("pg", d), lambda: _ping(root * 32 * 2 ** (d / 12), 1.8)); pan = rs.choice([-0.6, 0.6])
                for e, g in ((0, 1.0), (0.75, 0.5), (1.5, 0.25)):
                    top.add(pg, at + e * beat, 0.085 * g, pan=pan if e != 0.75 else -pan)
    return _tense_out(low, mid, top, drums, rev=(3.0, 0.40), gains=(0.62, 2.6, 2.4, 1.0)), 1.4


def _t_strings(c):
    """Spiccato eighths in phrygian over a low pedal, cello swells that crescendo over two bars, timpani."""
    it, root, beat = c.it, c.root, c.beat; bar = 4 * beat; st = beat / 2; S = c.seconds
    bars = int(S / bar) + 1; n = int(S * SR); t = np.arange(n) / SR
    low, mid, top, drums = _buses(S)
    progs = [[0, 0, 1, 0, -2, -2, 1, 0], [0, 0, -4, -4, 1, 1, 0, 0], [0, 1, 0, -2, 0, 1, 3, 1], [0, 0, 5, 5, 1, 1, -2, 0]]
    pats = [[0, 0, 7, 0, 8, 0, 7, 0], [0, 7, 0, 7, 0, 8, 7, 5], [0, 0, 3, 0, 7, 0, 3, 1], [0, 12, 7, 0, 12, 7, 8, 7]]
    lines = [[7, 8, 7, 5], [0, 3, 1, 0], [12, 13, 12, 10], [3, 5, 7, 8]]
    ped = (0.5 * np.sin(2 * np.pi * root * t) + 0.3 * np.sin(2 * np.pi * root * 2 * t + 0.4)).astype(np.float32)
    ped += _lp(_saw(root * 2 * 1.003, n, 8) + _saw(root * 2 * 0.997, n, 8), 180) * 0.25
    low.L += ped * 0.34; low.R += ped * 0.34
    for b in range(bars):
        t0 = b * bar; sec = b // 8; inb = b % 8; v = (sec + c.seed) % 4
        lvl = min(1.0, it * (0.8 + 0.07 * v) + (0.08 if inb >= 4 else 0))
        ch = progs[v][inb]; pat = pats[(v + (1 if inb >= 6 else 0)) % 4]
        cq = int((1700 + 1500 * lvl) / 100) * 100
        for k in range(8):
            semi = ch + pat[k]; acc = k in (0, 3, 6)
            g = (0.32 if acc else 0.20) * (0.55 + 0.45 * lvl)
            mid.add(_cz(("sp", semi, cq), lambda: _spicc(root * 4 * 2 ** (semi / 12), st * 0.85, cq)), t0 + k * st, g, pan=-0.25)
            if lvl >= 0.6 and (acc or v >= 2):
                mid.add(_cz(("sp8", semi, cq), lambda: _spicc(root * 8 * 2 ** (semi / 12), st * 0.7, cq + 600)), t0 + k * st, g * 0.5, pan=0.3)
            if acc and lvl >= 0.45:  # basses double the accents
                low.add(_cz(("spb", ch), lambda: _spicc(root * 2 * 2 ** (ch / 12), st * 1.1, 500)), t0 + k * st, 0.30)
        if b % 2 == 0:
            d = lines[v][(inb // 2) % 4]; dur = 2 * bar; m = int(dur * SR)
            cres = (0.15 + 0.85 * np.linspace(0, 1, m) ** 1.6).astype(np.float32)
            cel = _cz(("ce", d, round(dur, 3), cq), lambda: _strings(root * 4 * 2 ** (d / 12), dur, cq * 0.6, 0.5, 0.35))
            mid.add(cel * cres, t0, 0.22 + 0.12 * lvl, pan=0.15)
        if inb == 0:
            drums.add(_drum(0.9, 110, 45), t0, 0.85)
        elif inb == 4 or (lvl >= 0.7 and inb % 2 == 0):
            drums.add(_drum(0.7, 100, 48), t0, 0.45)
        if inb == 7 and lvl >= 0.5:
            for k in range(6):
                drums.add(_drum(0.5, 105, 50), t0 + 2 * beat + k * beat / 3, 0.25 + 0.09 * k)  # timpani roll in triplets
        if (v >= 2 or it >= 0.85) and inb % 4 == 0:
            m = int(4 * bar * SR); tt = np.arange(m) / SR
            trem = (0.55 + 0.45 * np.sin(2 * np.pi * 12 * tt)).astype(np.float32)
            for iv, pan in ((0, 0.45), (1, -0.45)):
                hi = _cz(("vt", iv, m), lambda: _lp(_saw(root * 16 * 2 ** (iv / 12), m, 8), 3000) * _adsr(m, 1.0, 1.0))
                top.add(hi * trem, t0, 0.022 + 0.02 * lvl, pan=pan)
    return _tense_out(low, mid, top, drums, rev=(2.4, 0.30)), 1.5


def _t_politik(c):
    """7/8 (2+2+3): muted pulse bass, marimba ostinato, rim ticks, low brass stabs every four bars."""
    it, root, beat = c.it, c.root, c.beat; e = beat / 2; bar = 7 * e; S = c.seconds
    bars = int(S / bar) + 1; n = int(S * SR); t = np.arange(n) / SR
    low, mid, top, drums = _buses(S)
    mpats = [[0, 7, 3, 7, 0, 10, 7], [0, 3, 7, 12, 10, 7, 3], [12, 7, 3, 7, 0, 3, 7], [0, 7, 10, 7, 3, 7, 5]]
    chords = [[0, 0, 0, 0, -4, -4, -2, -2], [0, 0, -2, -2, 3, 3, 1, 0], [0, 0, 5, 5, 3, 3, -2, -2], [0, 0, 0, 0, 1, 1, 0, 0]]
    rims = [(2, 5), (1, 4, 6), (2, 5, 6.5), (3, 5.5)]
    sub = (np.sin(2 * np.pi * root * t)).astype(np.float32)
    low.L += sub * 0.12; low.R += sub * 0.12
    hat, kick, rim = _hat(), _kick(), _rim()
    for b in range(bars):
        t0 = b * bar; sec = b // 8; inb = b % 8; v = (sec + c.seed) % 4
        lvl = min(1.0, it * (0.8 + 0.07 * v) + (0.08 if inb >= 4 else 0))
        ch = chords[v][inb]; cq = int((300 + 240 * lvl) / 40) * 40
        for pos, g in ((0, 0.52), (2, 0.40), (4, 0.44), (6, 0.24)) + (((5, 0.2),) if v % 2 else ()):
            semi = ch + (12 if (pos == 6 and v >= 2) else 0)
            low.add(_cz(("pb", semi, cq), lambda: _synth(root * 2 * 2 ** (semi / 12), e * 0.5, cq, 0.004)), t0 + pos * e, g * (0.6 + 0.4 * lvl))
        pat = mpats[v]
        for k in range(7):
            d = pat[k] + ch; acc = k in (0, 2, 4)
            if lvl < 0.42 and not acc and k != 6:
                continue
            mid.add(_cz(("ma", d), lambda: _marimba(root * 16 * 2 ** (d / 12), 0.5)), t0 + k * e, (0.26 if acc else 0.17), pan=-0.3 if k % 2 else 0.3)
            if v == 2 and acc:
                mid.add(_cz(("ma8", d), lambda: _marimba(root * 8 * 2 ** (d / 12), 0.5)), t0 + k * e, 0.14, pan=0.0)
            if v == 3 and k >= 4 and lvl >= 0.5:  # sixteenths through the group of three
                mid.add(_cz(("ma", d + 7), lambda: _marimba(root * 16 * 2 ** ((d + 7) / 12), 0.5)), t0 + (k + 0.5) * e, 0.11, pan=0.0)
        for pos in rims[v]:
            top.add(rim, t0 + pos * e, 0.20 if pos == int(pos) else 0.11, pan=0.3)
        if lvl >= 0.55:
            for k in range(7):
                top.add(hat, t0 + k * e, 0.030 if k in (0, 2, 4) else 0.018, pan=-0.4)
        drums.add(kick, t0, 0.60)
        if it >= 0.6:
            drums.add(kick, t0 + 4 * e, 0.45)
        if b % 4 == 0 and (b > 0 or it >= 0.6):
            f = root * 2 * 2 ** (ch / 12)
            low.add(_cz(("bs", ch, 0, cq), lambda: _brass(f, 0.45, 520 + 420 * lvl)), t0, 0.40)
            low.add(_cz(("bs", ch, 1, cq), lambda: _brass(f, 0.80, 520 + 420 * lvl)), t0 + 3 * e, 0.46)
        if v in (1, 3) and b % 2 == 0:
            for iv, pan in ((0, -0.3), (7, 0.3)):
                dur = 2 * bar + 0.6
                _padd(mid, _cz(("pd", ch + iv, round(dur, 3)), lambda: _strings(root * 8 * 2 ** ((ch + iv) / 12), dur, 1000, 0.5, 0.6)), t0 - 0.2, 0.05, pan)
        if v in (2, 3) and lvl >= 0.5:
            for pos, d in ((4, 15), (6, 12)) if inb % 2 == 0 else ((3, 10), (5.5, 12)):
                mid.add(_cz(("ks", d + ch), lambda: _ks(root * 16 * 2 ** ((d + ch) / 12), 0.9, 0.55, seed=3)), t0 + pos * e, 0.10, pan=0.5)
    return _tense_out(low, mid, top, drums, rev=(1.6, 0.20)), 1.5


def _t_grief(c):
    """Slow piano phrases with rests, warm low strings under them, no percussion."""
    it, root, beat = c.it, c.root, c.beat; bar = 4 * beat; S = c.seconds
    bars = int(S / bar) + 1
    low, mid, top, drums = _buses(S)
    aeol = [0, 2, 3, 5, 7, 8, 10]

    def tone(ch, step):  # the scale tone `step` thirds-and-seconds above a chord root
        i = aeol.index(ch % 12) if ch % 12 in aeol else 0
        return ch - ch % 12 + _deg(aeol, i + step) if ch % 12 in aeol else ch + step * 2
    for u in range(bars // 2 + 1):
        t0 = u * 2 * bar; sec = u // 4; inu = u % 4; v = (sec + c.seed) % 4
        rs = random.Random(c.seed * 409 + u * 23 + 3)
        ch = PROGS[v][inu]
        if ch > 6:
            ch -= 12
        low.add(_cz(("gl", ch), lambda: _piano(root * 2 * 2 ** (ch / 12), 6.0, 0.36)), t0, 0.34)
        if it >= 0.5:
            mid.add(_cz(("gl5", ch), lambda: _piano(root * 4 * 2 ** ((ch + 7) / 12), 5.0, 0.34)), t0 + beat, 0.16, pan=-0.15)
        octv = 16 if v % 2 else 8
        if inu == 3 and v != 2:  # the last chord of a section: one held note and silence
            steps, times = [2], [1.0]
        else:
            shape = rs.choice([[2, 4, 7, 4], [7, 4, 2, 1], [4, 2, 4, 7, 8], [2, 4, 3, 2], [7, 8, 7, 4]])
            steps = shape[: (3 if it < 0.5 else len(shape))]
            times = [1.0, 2.0, 3.0, 4.5, 6.0][: len(steps)]
        for j, (sp, bt) in enumerate(zip(steps, times)):
            d = tone(ch, sp)
            at = t0 + bt * beat + rs.uniform(-0.035, 0.035)
            mid.add(_cz(("gp", d, octv), lambda: _piano(root * octv * 2 ** (d / 12), 3.6, 0.34)), at, (0.26 - 0.03 * j) * (0.75 + 0.25 * it), pan=0.12 + 0.05 * j)
        if it >= 0.6 or sec >= 1:
            dur = 2 * bar + 1.4
            for iv, g, pan in ((0, 0.13, -0.25), (tone(ch, 2) - ch + 12, 0.07, 0.25)) + (((7, 0.06, 0.0),) if v >= 2 else ()):
                _padd(mid, _cz(("gs", ch + iv, round(dur, 3)), lambda: _strings(root * 4 * 2 ** ((ch + iv) / 12), dur, 650 + 300 * it, 1.4, 1.4)),
                      t0 - 0.7, g * (0.5 + 0.7 * it), pan)
    return _tense_out(low, mid, top, drums, rev=(3.0, 0.38), gains=(1.0, 2.6, 2.4, 0.0)), 1.0


def _t_reveal(c):
    """One long build (rising shepard tone, a pulse that doubles, layers arriving every eight bars), a silence, one
    big hit with an open-fifth or major chord, and a tail."""
    it, root, beat = c.it, c.root, c.beat; bar = 4 * beat; st = beat / 2; S = c.seconds
    hb = max(1, int(round(S * 0.8 / bar)))
    while hb > 1 and hb * bar > S - 3.0:
        hb -= 1
    T = hb * bar if hb * bar <= S - 1.0 else S * 0.75
    n = int(S * SR); nT = int(T * SR); t = np.arange(nT) / SR; p_t = (t / T).astype(np.float32)
    low, mid, top, drums = _buses(S)
    sh = _shepard(nT, 220.0, 1.0 / (4 * bar)) * (0.15 + 0.85 * p_t ** 1.5)
    mid.L[:nT] += sh * 0.10; mid.R[:nT] += np.roll(sh, 211) * 0.10
    dr = (0.55 * np.sin(2 * np.pi * root * t) + 0.3 * np.sin(2 * np.pi * root * 2 * t + 0.3)).astype(np.float32)
    dr += _lp(_saw(root * 2 * 1.004, nT, 8) + _saw(root * 2 * 0.996, nT, 8), 160) * 0.2
    dr *= (0.25 + 0.75 * p_t)
    low.L[:nT] += dr * 0.45; low.R[:nT] += dr * 0.45
    hat, kick = _hat(), _kick()
    pats = [[0, 0, 7, 0, 8, 0, 7, 0], [0, 7, 12, 7, 8, 7, 3, 7], [0, 3, 7, 3, 8, 7, 3, 1]]
    for b in range(hb):
        t0 = T - (hb - b) * bar; p = b / hb; sec = b // 8; left = hb - b
        if t0 < -bar:
            continue
        g = 0.30 + 0.70 * p; cq = int((250 + (1500 + 600 * it) * p ** 2) / 50) * 50
        for k in range(8):
            if p < 0.25 and k % 2:
                continue
            semi = 12 if (p > 0.7 and k % 2) else 0
            _padd(low, _cz(("rb", semi, cq), lambda: _synth(root * 2 * 2 ** (semi / 12), st * 0.62, cq, 0.005)), t0 + k * st, (0.48 if k % 2 == 0 else 0.34) * g)
        kicks = [0] if p < 0.3 else ([0, 2] if p < 0.6 else [0, 1, 2, 3])
        if left <= 2 and it >= 0.5:
            kicks = [k / 2 for k in range(8)]
        if left == 1 and it >= 0.5:
            kicks = [k / 2 for k in range(4)] + [2 + k / 4 for k in range(8)]
        for j, k in enumerate(kicks):
            _padd(drums, kick, t0 + k * beat, (0.45 + 0.4 * p) * (0.7 + 0.3 * j / max(1, len(kicks) - 1) if left <= 2 else 1.0))
        if p > 0.2:
            for k in range(16 if (p > 0.6 and it >= 0.5) else 8):
                step = st / 2 if (p > 0.6 and it >= 0.5) else st
                _padd(top, hat, t0 + k * step, (0.03 + 0.07 * p) * (1.0 if k % 2 == 0 else 0.6), pan=0.35 if k % 2 else -0.35)
        if b % 2 == 0:
            ivs = [(0, 0.5), (7, 0.35)] + ([(12, 0.3), (15, 0.22)] if p > 0.4 else [])
            for iv, gg in ivs:
                dur = 2 * bar + 0.8
                _padd(mid, _cz(("rs", iv, cq, round(dur, 3)), lambda: _strings(root * 4 * 2 ** (iv / 12), dur, 600 + cq, 0.8, 0.8)), t0 - 0.4, gg * (0.12 + 0.22 * p), pan=-0.2 if iv in (0, 12) else 0.2)
            if p > 0.7:
                m = int(2 * bar * SR); tt = np.arange(m) / SR
                trem = (0.55 + 0.45 * np.sin(2 * np.pi * 12 * tt)).astype(np.float32)
                for iv, pan in ((0, 0.4), (1, -0.4)):
                    _padd(top, _lp(_saw(root * 16 * 2 ** (iv / 12), m, 8), 3000) * trem * _adsr(m, 0.5, 0.5), t0, 0.03 + 0.05 * p, pan=pan)
        if p >= 0.45 and sec >= 1:
            pat = pats[sec % 3]
            for k in range(8):
                _padd(mid, _cz(("rp", pat[k], cq), lambda: _synth(root * 8 * 2 ** (pat[k] / 12), st * 0.5, 900 + cq, 0.007)), t0 + k * st, (0.07 + 0.14 * p) * (1.0 if k in (0, 3, 6) else 0.65), pan=-0.25)
        if b % 8 == 0 and b > 0:
            _padd(drums, _drum(0.9, 130, 34), t0, 0.5 + 0.4 * p)
            _padd(low, _cz(("rbr", cq), lambda: _brass(root * 2, 2.4, 420 + cq * 0.3)), t0, 0.22 + 0.2 * p)
        if b % 8 == 7 and left > 2 and it >= 0.5:
            for k in range(4):
                _padd(drums, _drum(0.32, 150 - 22 * k, 48), t0 + 3 * beat + k * st / 2, 0.30 + 0.08 * k, pan=-0.3 + 0.2 * k)
    rl = min(nT, int(min(2 * bar, T) * SR))
    _padd(top, _swell_noise(rl, c.seed * 13 + 1), T - rl / SR, 0.30)
    pre = _tense_out(low, mid, top, drums, rev=(2.0, 0.26))
    g = np.ones(n, np.float32); d0 = max(0, nT - int(0.09 * SR))
    g[d0:nT] = np.linspace(1, 0.12, nT - d0); f1 = min(n, nT + int(0.4 * SR))
    g[nT:f1] = np.linspace(0.12, 0, f1 - nT); g[f1:] = 0
    pre *= g[:, None]
    # the opening-out
    low, mid, top, drums = _buses(S); R = max(0.5, S - T)
    rnd = random.Random(c.seed * 37 + 9); major = rnd.random() < 0.6
    drums.add(sting("impact", c.seed), T, 0.8)
    low.add(_brass(root * 2, min(R, 4.0), 900, decay=1.3), T, 0.5)
    chord = [(0, 0.22), (7, 0.18), (12, 0.16), (19, 0.12)] + ([(28, 0.10), (16, 0.06)] if major else [(24, 0.10), (31, 0.05)])
    m = int((R + 0.3) * SR); dec = np.exp(-np.arange(m) / SR / max(1.5, R * 0.55)).astype(np.float32)
    for iv, gg in chord:
        mid.add(_strings(root * 4 * 2 ** (iv / 12), R + 0.3, 2200, 0.03, min(1.5, R / 3)) * dec, T, gg, pan=-0.3 if iv % 12 == 0 else 0.3)
        mid.add(_piano(root * 4 * 2 ** (iv / 12), min(R, 6.0), 0.5), T, gg * 0.9)
    arp = [12, 19, 24, 28, 31] if major else [12, 19, 24, 31, 36]
    k = 0; at = T + beat
    while at < S - 1.0:
        top.add(_cz(("rpg", arp[k % 5]), lambda: _ping(root * 8 * 2 ** (arp[k % 5] / 12), 1.8)), at, 0.09 * 0.93 ** k, pan=0.5 if k % 2 else -0.5)
        k += 1; at += st * (1 if k % 5 else 4)
    for j in range(1, int(R / bar) + 1):
        drums.add(_drum(0.6, 90, 38), T + j * bar, 0.5 * 0.8 ** j)
    post = _tense_out(low, mid, top, drums, rev=(3.2, 0.40), gains=(0.62, 2.6, 2.4, 1.0))
    c.hit_at = T
    return pre * 1.15 + post, 1.5


_TENSE_FN = {"dread": _t_dread, "chase": _t_chase, "heartbeat": _t_heartbeat, "strings": _t_strings,
             "politik": _t_politik, "grief": _t_grief, "reveal": _t_reveal}


def longform_tense(seconds, style, intensity=0.7, seed=1, out=None):
    """Seven different tense underscores for Your Channel; `style` is one of LONGFORM_TENSE_STYLES:
    "dread" (60-70 BPM, sub drone, far piano, bowed metal), "chase" (120-132, sixteenth hats, octave-jump bass, toms),
    "heartbeat" (70-80, lub-dub lead, breathing pad, pings), "strings" (100-116, phrygian spiccato eighths, cello swells),
    "politik" (7/8 at 112-124, muted bass, marimba, rim ticks, brass stabs), "grief" (54-63, piano and low strings, no
    drums), "reveal" (84-100, one build for 80% of the length, then a hit and an open chord).
    `intensity` 0.25 to 1.0 thins or thickens the arrangement and moves the tempo inside the style's range.
    Stereo float32 at 44.1 kHz, peak -2.5 dBFS, 2 s fades (loopable with a crossfade; "reveal" is one-way by design).
    The arrangement changes every eight bars. longform_tense_plan() gives the tempo used. Original; we own it."""
    p = longform_tense_plan(style, intensity, seed)
    c = _Ctx(); c.seconds = float(seconds); c.it = p["intensity"]; c.seed = int(seed)
    c.bpm = p["bpm"]; c.beat = 60 / p["bpm"]; c.root = p["root_hz"]
    _TC.clear()
    y, glue = _TENSE_FN[style](c)
    _TC.clear()
    share = min(0.92, max(0.40, p["low_share_target"] + 0.10 * (0.7 - c.it)))  # louder intensity = a little brighter
    y = _tilt(y, share)
    return _finish(y, 0.75, out, 2.0 if seconds >= 8 else 0.5, glue=glue)


def longform_trailer_cue(seconds, title_at, flashes, seed=1, out=None):
    """Trailer cue in three acts. 1: a sparse pulse and a ticking clock under the first lines. 2: a rising middle in
    which an impact starts exactly at each time in `flashes` (seconds), each with a short riser into it. 3: a final
    6 to 8 s build with hits that come faster and faster, one big hit exactly at `title_at`, then a clean stop: the
    tail is gone by title_at + 0.35 s and every sample after that is exactly 0. Stereo, peak -1 dBFS."""
    n = int(seconds * SR)
    title_at = float(min(max(0.5, title_at), max(0.5, seconds - 0.4)))
    ti = int(round(title_at * SR))
    B = min(8.0, max(6.0, title_at * 0.25)) if title_at >= 14 else title_at * 0.42
    b0 = title_at - B
    fl = sorted(float(f) for f in (flashes or []) if 0.2 <= float(f) <= title_at - 0.3)
    a1 = fl[0] if fl and fl[0] < b0 else min(b0, title_at * 0.35)
    rnd = random.Random(seed * 67 + 23)
    bpm = rnd.choice([100, 104, 108, 112]); beat = 60 / bpm
    root = 55.0 * 2 ** (rnd.choice([-5, -3, -2, 0]) / 12)
    t = np.arange(n) / SR
    ramp = np.interp(t, [0, a1, b0, title_at], [0.16, 0.28, 0.70, 1.0]).astype(np.float32)
    y = ((0.50 * np.sin(2 * np.pi * root * t) + 0.26 * np.sin(2 * np.pi * root * 2 * t + 0.4)) *
         (1 - 0.3 * (0.5 + 0.5 * np.cos(2 * np.pi * (t - title_at) / beat)))).astype(np.float32)
    y += _lp(_saw(root * 2 * 1.004, n, 8) + _saw(root * 2 * 0.997, n, 8), 170) * 0.22
    third = rnd.choice([3, 3, 1])
    col = _lp(_saw(root * 4, n, 10) + _saw(root * 4 * 2 ** (third / 12), n, 10) + _saw(root * 6, n, 10), 1200) * 0.13
    y = y * ramp + col * ramp ** 2
    y += _shepard(n, 220.0, 1.0 / 12) * np.clip((t - a1) / max(0.5, title_at - a1), 0, 1).astype(np.float32) ** 1.5 * 0.10
    tick, tock = sting("tick", seed), sting("tick", seed + 1)
    nb = int(title_at / beat)
    for k in range(1, nb + 1):  # the grid is counted back from the title
        at = title_at - k * beat
        if at < a1:  # act 1: sparse pulse, clock
            if k % 2 == 0:
                _add(y, _drum(0.5, 95, 40), at, 0.50)
            _add(y, tick, at, 0.11); _add(y, tock, at + beat / 2, 0.06)
        elif at < b0:  # act 2: rising
            g = 0.45 + 0.4 * (at - a1) / max(0.5, b0 - a1)
            _add(y, _drum(0.45, 105, 40), at, g)
            for q in (0, 0.5):
                _add(y, _synth(root * 2, beat * 0.3, 300 + 500 * g, 0.004), at + q * beat, 0.45 * g)
                _add(y, tick, at + q * beat, 0.10 if q == 0 else 0.07)
        else:  # act 3: the pulse is carried by the accelerating hits; keep bass and sixteenth ticks
            g = 0.8 + 0.2 * (at - b0) / B
            for q in (0, 0.25, 0.5, 0.75):
                _add(y, _synth(root * 2 * (2 if q in (0.25, 0.75) else 1), beat * 0.2, 900, 0.004), at + q * beat, 0.42 * g)
                _add(y, tick, at + q * beat, 0.10 * g)
    for i, f in enumerate(fl):  # risers into the flashes
        prev = fl[i - 1] if i else 0.0
        m = int(min(0.9, max(0.0, f - prev - 0.08)) * SR)
        if m > 2000:
            w = np.linspace(0, 1, m, dtype=np.float32)
            ris = _swell_noise(m, seed * 7 + i, 400, 5000, 800) * 1.2 + np.sin(2 * np.pi * np.cumsum(root * 4 * 2 ** (1.5 * w)) / SR).astype(np.float32) * w ** 2 * 0.4
            _add(y, ris, f - m / SR, 0.30 + 0.25 * ramp[min(n - 1, int(f * SR))])
    m = ti - int(b0 * SR)  # the long riser of act 3
    if m > 64:
        w = np.linspace(0, 1, m, dtype=np.float32)
        _add(y, _swell_noise(m, seed + 5, 200, 4500, 700), b0, 0.45)
        _add(y, np.sin(2 * np.pi * np.cumsum(root * 2 * 2 ** w) / SR).astype(np.float32) * w ** 2, b0, 0.30)
    y = _reverb(y, 1.2, 0.10, seed=31)
    for f in fl:  # a breath before each impact, then the impact itself, dry, starting on the exact sample
        fi = int(round(f * SR)); d = min(fi, int(0.05 * SR))
        if d:
            y[fi - d:fi] *= np.linspace(1, 0.25, d, dtype=np.float32)
            rec = min(n - fi, int(0.25 * SR)); y[fi:fi + rec] *= np.linspace(0.25, 1, rec, dtype=np.float32)
    bed_pk = float(np.max(np.abs(y[:ti]))) + 1e-9 if ti else 1.0
    imp = sting("impact", seed)
    for i, f in enumerate(fl):
        fi = int(round(f * SR)); b = min(n, fi + len(imp))
        y[fi:b] += imp[:b - fi] * bed_pk * (0.95 + 0.25 * ramp[min(n - 1, fi)])
    gap, at, acc = 0.085, title_at, []  # accelerating hits, counted back from the title
    while True:
        at -= gap
        if at < b0 - 1e-6:
            break
        acc.append(at); gap *= 1.17
    for j, at in enumerate(acc):
        g = 0.35 + 0.65 * (1 - j / max(1, len(acc)))
        hit = _drum(0.3, 125, 46) + _hp(_lp(_noise(int(0.3 * SR), 70 + j % 3), 2500), 500)[: int(0.3 * SR)] * np.exp(-np.arange(int(0.3 * SR)) / SR / 0.02).astype(np.float32) * 0.35
        _add(y, hit, at, bed_pk * 0.85 * g)
    y[ti:] = 0
    dip = min(ti, int(0.07 * SR))
    if dip:
        y[ti - dip:ti] *= np.linspace(1, 0.15, dip, dtype=np.float32)
    pre = float(np.max(np.abs(y[:ti]))) + 1e-9 if ti else 1.0
    hm = int(0.5 * SR); ht = np.arange(hm) / SR
    boom = np.sin(2 * np.pi * np.cumsum(36 + 95 * np.exp(-ht / 0.035)) / SR) * np.exp(-ht / 0.16)
    boom += 0.5 * np.sin(2 * np.pi * root * ht) * np.exp(-ht / 0.2)
    thud = _lp(_noise(hm, seed + 9), 350) * np.exp(-ht / 0.05) * 1.2
    snap = _hp(_noise(hm, seed + 10), 2500) * np.exp(-ht / 0.006) * 0.14 + _hp(_lp(_noise(hm, seed + 11), 3000), 300) * np.exp(-ht / 0.05) * 1.4
    hit = (boom + thud + snap).astype(np.float32); hit /= float(np.max(np.abs(hit))) + 1e-9
    _add(y, hit, ti / SR, pre * 1.5)
    y = _tilt(y, 0.80, causal=True)  # bass-led, but a fifth of the energy where a phone can play it
    hi = _hp(y, 300)
    st2 = np.stack([y, (y - hi) + np.roll(hi, 180)], axis=1)  # bass centred, a little width above it
    st2[ti + int(0.3 * SR):] = 0  # the roll must not carry anything past the stop
    st2 = np.tanh(st2 / (float(np.max(np.abs(st2))) + 1e-9) * 1.3)
    st2 = st2 / (float(np.max(np.abs(st2))) + 1e-9) * 0.89
    g = np.ones(n, np.float32)
    a, b = min(n, ti + int(0.12 * SR)), min(n, ti + int(0.35 * SR))
    if b > a:
        g[a:b] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, b - a))
    g[b:] = 0.0
    st2 = (st2 * g[:, None]).astype(np.float32)
    st2[b:] = 0.0
    fi = min(int(0.4 * SR), ti)
    if fi:
        st2[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    st2 = np.nan_to_num(st2)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out), st2, SR)
    return st2
