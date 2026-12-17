"""Original, copyright-free background music for each shayari.

Everything is synthesised from scratch with numpy, so there is nothing to license
and no Content ID / copyright claim risk:
  * a tanpura drone (Pa-Sa-Sa-Sa cycle) with the shimmering "jawari" overtones,
  * sparse plucked notes (Karplus-Strong, santoor/swarmandal-like) from a raga
    chosen by the mood of the sher,
  * a soft low pad, then a hall reverb.
The same id always gives the same music (seeded), different ids give different music.
"""
from __future__ import annotations

import hashlib
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 44100

RAGAS = {
    "yaman":    [0, 2, 4, 6, 7, 9, 11],   # romantic evening raga
    "bhairavi": [0, 1, 3, 5, 7, 8, 10],   # pathos, longing
    "kafi":     [0, 2, 3, 5, 7, 9, 10],   # folk, earthy
    "bhupali":  [0, 2, 4, 7, 9],          # serene, hopeful
    "khamaj":   [0, 2, 4, 5, 7, 9, 10],   # light, playful
}

MOOD_MUSIC = {
    # mood: (raga, tonic Hz, notes-per-phrase range, phrase gap seconds)
    "ishq":      ("yaman",    138.59, (2, 4), 3.4),
    "husn":      ("yaman",    146.83, (2, 4), 3.2),
    "shokhi":    ("khamaj",   146.83, (3, 5), 2.6),
    "dard":      ("bhairavi", 130.81, (2, 3), 4.2),
    "tanhai":    ("bhairavi", 138.59, (1, 3), 4.6),
    "intezaar":  ("bhairavi", 138.59, (2, 3), 4.0),
    "yaad":      ("kafi",     130.81, (2, 3), 4.0),
    "zindagi":   ("kafi",     138.59, (2, 4), 3.6),
    "naseehat":  ("kafi",     146.83, (2, 4), 3.4),
    "adab":      ("kafi",     138.59, (2, 4), 3.4),
    "umeed":     ("bhupali",  146.83, (2, 4), 3.0),
    "ruhaniyat": ("bhupali",  130.81, (2, 3), 3.8),
    "watan":     ("bhupali",  146.83, (3, 4), 3.0),
    "dosti":     ("khamaj",   138.59, (2, 4), 3.2),
}


def _rng(key: str) -> np.random.Generator:
    seed = int(hashlib.sha256(key.encode()).hexdigest()[:12], 16)
    return np.random.default_rng(seed)


def _tanpura_pluck(f0: float, dur: float, rng: np.random.Generator) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(1, 30):
        fk = f0 * k * (1 + 0.00025 * k)            # tiny stiffness / inharmonicity
        if fk > 8000:
            break
        base = 1.0 / (k ** 0.85)
        peak = 0.10 + 0.045 * k                      # higher overtones bloom later (jawari)
        bloom = (t / peak) * np.exp(1 - t / peak)
        shimmer = 0.55 + 0.45 * np.sin(2 * np.pi * (0.35 + 0.07 * k) * t + rng.uniform(0, 6.28)) ** 2
        amp = base * (0.45 * np.exp(-t / 2.6) + 0.55 * bloom * np.exp(-t / 3.4) * shimmer)
        out += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28))
    out *= 1 - np.exp(-t / 0.006)                    # soft attack
    out *= np.minimum(1.0, (dur - t) / 0.4)          # release
    return out


def _karplus(f: float, dur: float, rng: np.random.Generator, bright: float = 0.6) -> np.ndarray:
    n = int(dur * SR)
    N = max(2, int(round(SR / f - 0.5)))             # averaging filter adds half a sample of delay
    burst = rng.uniform(-1, 1, N)
    burst = lfilter([bright, 1 - bright], [1], burst)        # soften the pick
    x = np.zeros(n)
    x[:N] = burst
    decay = 0.9965
    a = np.zeros(N + 2)
    a[0] = 1.0
    a[N] = -decay * 0.5
    a[N + 1] = -decay * 0.5
    # y[n] = x[n] + decay * (y[n-N] + y[n-N-1]) / 2  -> warm decaying string
    y = lfilter([1.0], a, x)
    env = np.exp(-np.arange(n) / SR / 1.8)
    return y * env


def _reverb(stereo: np.ndarray, rng: np.random.Generator, seconds: float = 2.8, wet: float = 0.32) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n) / SR
    sos = butter(2, 4500, "low", fs=SR, output="sos")
    out = np.empty_like(stereo)
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-t / (seconds / 6.5))
        ir = sosfilt(sos, ir)
        ir /= np.sqrt(np.sum(ir ** 2))
        w = fftconvolve(stereo[:, ch], ir)[: len(stereo)]
        out[:, ch] = (1 - wet) * stereo[:, ch] + wet * w
    return out


def make_music(item_id: str, mood: str, duration: float, path: str) -> str:
    raga_name, tonic, phrase_len, gap = MOOD_MUSIC.get(mood, MOOD_MUSIC["zindagi"])
    scale = RAGAS[raga_name]
    rng = _rng(item_id + mood)
    total = duration + 2.5
    n = int(total * SR)
    mix = np.zeros((n, 2))

    # --- tanpura drone: mandra Pa, Sa, Sa, mandra Sa ---------------------------------
    first = 0.75 if 7 in scale else (2 ** (5 / 12)) * 0.5   # Ma tuning if no Pa
    cycle = [tonic * first, tonic, tonic, tonic * 0.5]
    gaps = [1.15, 1.15, 1.15, 1.7]
    pos, i = 0.05, 0
    while pos < total - 0.5:
        f = cycle[i % 4] * (1 + rng.normal(0, 0.0007))
        seg = _tanpura_pluck(f, min(4.5, total - pos), rng) * 0.55
        s = int(pos * SR)
        pan = 0.5 + 0.18 * (1 if i % 2 else -1)
        mix[s:s + len(seg), 0] += seg * (1 - pan)
        mix[s:s + len(seg), 1] += seg * pan
        pos += gaps[i % 4] * (1 + rng.normal(0, 0.02))
        i += 1

    # --- soft pad (Sa + Pa, very low) ----------------------------------------------------
    t = np.arange(n) / SR
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t)
    pad = (np.sin(2 * np.pi * tonic * 0.5 * t) + 0.4 * np.sin(2 * np.pi * tonic * 0.75 * t)) * lfo * 0.06
    mix += pad[:, None]

    # --- sparse plucked melody from the raga --------------------------------------------
    degrees = scale + [s + 12 for s in scale]           # two octaves
    idx = 0
    pos = 2.2 + rng.uniform(0, 0.8)
    while pos < total - 3.0:
        count = int(rng.integers(phrase_len[0], phrase_len[1] + 1))
        for _ in range(count):
            idx = int(np.clip(idx + rng.choice([-2, -1, -1, 1, 1, 2]), 0, len(degrees) - 1))
            f = tonic * 2 * 2 ** (degrees[idx] / 12)
            note = _karplus(f, 3.2, rng, bright=rng.uniform(0.45, 0.7)) * rng.uniform(0.16, 0.24)
            s = int(pos * SR)
            e = min(n, s + len(note))
            pan = rng.uniform(0.3, 0.7)
            mix[s:e, 0] += note[: e - s] * (1 - pan)
            mix[s:e, 1] += note[: e - s] * pan
            pos += rng.choice([0.32, 0.45, 0.6])
        # resolve towards Sa now and then
        if rng.random() < 0.4:
            idx = 0 if idx < len(scale) else len(scale)
        pos += gap * rng.uniform(0.8, 1.25)

    # --- space, gentle filtering and master -------------------------------------------
    mix = _reverb(mix, rng)
    mix = sosfilt(butter(1, 60, "high", fs=SR, output="sos"), mix, axis=0)
    fade_in = np.minimum(1, t / 1.5)
    fade_out = np.clip((duration + 0.5 - t) / 2.2, 0, 1)
    mix *= (fade_in * fade_out)[:, None]
    rms = np.sqrt(np.mean(mix ** 2)) + 1e-9
    mix *= 10 ** (-19 / 20) / rms                  # about -19 dBFS RMS: calm bed under voice/text
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)         # soft limiter
    mix = mix[: int((duration + 0.5) * SR)]
    wavfile.write(path, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    return path


if __name__ == "__main__":
    import sys
    make_music(sys.argv[1] if len(sys.argv) > 1 else "demo", sys.argv[2] if len(sys.argv) > 2 else "ishq", 18, "/tmp/demo.wav")
    print("wrote /tmp/demo.wav")
