"""Builds the still pictures for the 'khat' (old letter) design, once, on a laptop:
aged paper backgrounds and pencil-sketch vignettes cut from your own painting.
The daily bot only reads the finished files in assets/khat/, so it does not need OpenCV.

    pip install opencv-python-headless numpy
    python tools/make_khat_assets.py
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "art" / "mehfil-e-ishq.jpg"
OUT = ROOT / "assets" / "khat"

PAPERS = {           # base paper colour (RGB) and the dark rim around the torn edge
    "cream": ((239, 229, 211), (58, 40, 28)),
    "rose": ((241, 226, 216), (66, 38, 34)),
    "ash": ((232, 228, 219), (44, 40, 36)),
}

def _noise(h: int, w: int, cell: int, rng: np.random.Generator) -> np.ndarray:
    small = rng.random((max(2, h // cell), max(2, w // cell))).astype(np.float32)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)


def paper(w: int, h: int, base, rim, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = np.empty((h, w, 3), np.float32)
    img[:] = base
    blot = _noise(h, w, 90, rng) * 0.6 + _noise(h, w, 30, rng) * 0.4          # mottling
    img += ((blot - 0.5) * 12)[..., None] * np.array([1.0, 0.95, 0.85], np.float32)
    fib = rng.random((h, w)).astype(np.float32)                                  # paper fibres
    fib = cv2.blur(fib, (31, 1)) * 0.6 + cv2.blur(fib, (1, 13)) * 0.4
    img += ((fib - 0.5) * 12)[..., None]
    img += rng.normal(0, 2.2, (h, w, 1)).astype(np.float32)                      # grain
    # torn edge: each side gets its own wobbly line, then the paper browns toward it
    def wobble(n):
        t = np.arange(n, dtype=np.float32)
        out = np.full(n, 40.0, np.float32)
        for period, amp in ((380, 10), (90, 5), (24, 2.2), (7, 1.0)):
            k = rng.random(n // period + 3).astype(np.float32)
            out += (np.interp(t / period, np.arange(len(k)), k) - 0.5) * 2 * amp
        return out
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    left, right = wobble(h)[:, None], wobble(h)[:, None]
    top, bottom = wobble(w)[None, :], wobble(w)[None, :]
    dist = np.minimum.reduce([xx - left, (w - 1 - xx) - right, yy - top, (h - 1 - yy) - bottom])
    burn = np.clip(1 - dist / 170, 0, 1) ** 2.2                                   # brown burn near edge
    img = img * (1 - burn[..., None] * 0.30) + np.array([120, 84, 52], np.float32) * burn[..., None] * 0.2
    outside = (dist < 0)[..., None]
    table = np.empty_like(img)
    table[:] = rim
    table += ((_noise(h, w, 20, rng) - 0.5) * 16)[..., None]
    table += rng.normal(0, 3, (h, w, 1)).astype(np.float32)
    img = np.where(outside, table, img)
    soft = cv2.GaussianBlur(outside.astype(np.float32), (0, 0), 1.2)[..., None]   # anti-alias the tear
    img = img * (1 - soft) + table * soft
    # gentle vignette
    v = ((xx / w - 0.5) ** 2 + (yy / h - 0.45) ** 2)
    img *= (1 - v * 0.22)[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


# pieces of the painting (x, y, w, h in the 1024x1536 original)
#   cut="outline": a hand-traced outline of the person (crop coordinates)
#   cut="bright":  keep only the lit parts (the moon); the dark night sky turns to paper
#   cut="lines":   pencil lines everywhere, colour only on flowers and leaves
VIGNETTES = {
    "her": dict(box=(130, 600, 340, 720), cut="outline",
                shape=[(140, 24), (115, 35), (101, 58), (90, 85), (78, 112), (66, 145), (58, 175), (52, 205), (46, 235),
                       (38, 265), (30, 300), (22, 340), (15, 385), (58, 396), (61, 420), (52, 480), (47, 540), (45, 590),
                       (32, 605), (38, 716), (133, 716), (133, 700), (255, 702), (318, 683), (300, 635), (290, 590),
                       (284, 520), (278, 480), (264, 440), (259, 380), (257, 340), (245, 295), (232, 255), (220, 215),
                       (210, 170), (200, 125), (190, 85), (187, 55), (172, 32), (155, 24)]),
    "him": dict(box=(640, 545, 300, 770), cut="outline",
                shape=[(125, 14), (100, 20), (82, 24), (72, 40), (71, 55), (78, 68), (86, 78), (84, 98), (92, 106), (99, 118),
                       (106, 127), (120, 128), (121, 135), (98, 148), (80, 158), (70, 185), (60, 215), (48, 255), (40, 278),
                       (46, 300), (66, 316), (82, 326), (62, 365), (48, 400), (31, 462), (40, 480), (55, 505), (46, 570),
                       (36, 630), (26, 688), (60, 700), (150, 712), (205, 702), (222, 660), (232, 610), (241, 590),
                       (250, 550), (254, 530), (262, 480), (268, 440), (272, 380), (278, 320), (282, 285), (275, 240),
                       (270, 190), (250, 168), (240, 145), (220, 135), (200, 125), (183, 118), (165, 108), (168, 95),
                       (170, 84), (165, 75), (174, 60), (174, 48), (160, 34), (145, 18)]),
    "moon": dict(box=(735, 50, 140, 140), cut="bright"),
    "flowers": dict(box=(0, 0, 640, 470), cut="lines"),
}


def _outline(crop, shape):
    big = np.zeros((crop.shape[0] * 4, crop.shape[1] * 4), np.uint8)
    cv2.fillPoly(big, [np.array(shape, np.int32) * 4], 255)
    big = cv2.GaussianBlur(big, (0, 0), 9)                      # round the corners of the traced line
    big = np.where(big > 127, 255, 0).astype(np.uint8)
    return cv2.resize(big, crop.shape[1::-1], interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def _keep_mask(crop, cut, v):
    if cut == "outline":
        return _outline(crop, v["shape"])
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV).astype(np.float32)
    if cut == "bright":
        m = np.clip((hsv[..., 2] - 85) / 60, 0, 1)
    else:                                     # "lines": colour only on flowers and leaves, not the night sky
        sky = (hsv[..., 0] > 85) & (hsv[..., 0] < 130)
        m = np.clip((hsv[..., 1] - 60) / 60, 0, 1) * np.clip((hsv[..., 2] - 60) / 50, 0, 1) * (~sky)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return m.astype(np.float32)


def sketch(crop: np.ndarray, keep: np.ndarray, lines_everywhere: bool = False) -> np.ndarray:
    """Ink-and-wash look: pencil lines plus a faded sepia watercolour, only where `keep` is set."""
    h, w = crop.shape[:2]
    scale = 2.0 if max(h, w) < 500 else 1.4
    size = (int(w * scale), int(h * scale))
    crop = cv2.resize(crop, size, interpolation=cv2.INTER_CUBIC)
    keep = cv2.resize(keep, size, interpolation=cv2.INTER_LINEAR)
    keep = cv2.GaussianBlur(keep, (0, 0), 1.2)[..., None]
    white = np.full_like(crop, 255)
    src = crop if lines_everywhere else (crop * keep + white * (1 - keep)).astype(np.uint8)
    gray = cv2.bilateralFilter(cv2.cvtColor(src, cv2.COLOR_RGB2GRAY), 7, 40, 7)
    blur = cv2.GaussianBlur(255 - gray, (0, 0), 8)
    dodge = cv2.divide(gray, 255 - blur, scale=256)
    lines = cv2.LUT(dodge, np.clip((np.arange(256) / 255.0) ** 2.8 * 255, 0, 255).astype(np.uint8))
    wash = cv2.edgePreservingFilter(src, flags=1, sigma_s=40, sigma_r=0.35)
    hsv = cv2.cvtColor(wash, cv2.COLOR_RGB2HSV)
    hsv[..., 1] = (hsv[..., 1].astype(np.float32) * 0.5).astype(np.uint8)
    hsv[..., 2] = np.clip(hsv[..., 2].astype(np.float32) * 0.5 + 132, 0, 255).astype(np.uint8)
    wash = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB).astype(np.float32)
    wash = wash * 0.66 + np.array([250, 238, 218], np.float32) * 0.34
    wash = wash * keep + 255 * (1 - keep)
    ink = np.array([58, 40, 28], np.float32)
    l = (lines.astype(np.float32) / 255.0)[..., None]
    out = wash * l + ink * (1 - l)
    return np.clip(out, 0, 255).astype(np.uint8)


def fade_edges(img: np.ndarray, kind: str) -> np.ndarray:
    """Soften the rectangle so the picture melts into the paper (white vanishes under multiply)."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if kind == "corner":                      # sits in the top-left corner: fade toward bottom-right
        d = np.sqrt((xx / w) ** 2 + (yy / h) ** 2)
        a = np.clip((1.0 - d) / 0.5, 0, 1)
    else:
        d = ((xx / w - 0.5) / 0.5) ** 2 + ((yy / h - 0.5) / 0.5) ** 2
        a = np.clip((1.0 - d) / 0.45, 0, 1)
    a = (a ** 1.3)[..., None]
    return np.clip(img * a + 255 * (1 - a), 0, 255).astype(np.uint8)


def fade_bottom(img: np.ndarray, frac: float = 0.14) -> np.ndarray:
    """Let the feet dissolve into the paper, like a sketch that was never finished."""
    h = img.shape[0]
    yy = np.arange(h, dtype=np.float32)[:, None, None]
    a = np.clip((h - yy) / (frac * h), 0, 1)
    return np.clip(img * a + 255 * (1 - a), 0, 255).astype(np.uint8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (name, (base, rim)) in enumerate(PAPERS.items()):
        for fmt, (w, h) in {"reel": (1080, 1920), "post": (1080, 1350)}.items():
            p = paper(w, h, base, rim, seed=11 + i * 7 + h)
            cv2.imwrite(str(OUT / f"paper_{name}_{fmt}.jpg"), cv2.cvtColor(p, cv2.COLOR_RGB2BGR),
                        [cv2.IMWRITE_JPEG_QUALITY, 90])
    art = cv2.cvtColor(cv2.imread(str(ART)), cv2.COLOR_BGR2RGB)
    meta = {}
    for i, (name, v) in enumerate(VIGNETTES.items()):
        x, y, w, h = v["box"]
        crop = art[y:y + h, x:x + w].copy()
        s = sketch(crop, _keep_mask(crop, v["cut"], v), lines_everywhere=v["cut"] == "lines")
        if v["cut"] == "outline":
            s = fade_bottom(s)
        else:
            s = fade_edges(s, "corner" if v["cut"] == "lines" else "soft")
        cv2.imwrite(str(OUT / f"{name}.jpg"), cv2.cvtColor(s, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
        meta[name] = {"w": s.shape[1], "h": s.shape[0]}
    (OUT / "assets.json").write_text(json.dumps({"papers": list(PAPERS), "vignettes": meta}, indent=1))
    print("wrote", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
