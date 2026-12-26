"""HTML/CSS designs for every shayari. Five visual themes, picked by mood, each with
seeded variations (palette, font, ornament, layout details) so no two posts look
copy-pasted. The page is rendered by Chromium (perfect Hindi/Urdu shaping) and
captured frame by frame into a Reel, or as still images for feed posts."""
from __future__ import annotations

import hashlib
import html
import json
import random
from pathlib import Path

import hooks

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "assets" / "fonts"
ART_DIR = ROOT / "assets" / "art"

DEVA = "U+0900-097F, U+1CD0-1CF9, U+200C-200D, U+20A8, U+20B9, U+25CC, U+A830-A839, U+A8E0-A8FF"
LATIN = "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+2000-206F, U+2074, U+20AC, U+2122, U+2212, U+FEFF"

_FACES = [
    ("Tiro", 400, "normal", "tiro-devanagari-hindi-devanagari-400-normal.woff2", DEVA),
    ("Amita", 400, "normal", "amita-devanagari-400-normal.woff2", DEVA),
    ("Amita", 700, "normal", "amita-devanagari-700-normal.woff2", DEVA),
    ("Kalam", 400, "normal", "kalam-devanagari-400-normal.woff2", DEVA),
    ("Kalam", 700, "normal", "kalam-devanagari-700-normal.woff2", DEVA),
    ("Rozha", 400, "normal", "rozha-one-devanagari-400-normal.woff2", DEVA),
    ("Martel", 400, "normal", "martel-devanagari-400-normal.woff2", DEVA),
    ("Martel", 700, "normal", "martel-devanagari-700-normal.woff2", DEVA),
    ("Yatra", 400, "normal", "yatra-one-devanagari-400-normal.woff2", DEVA),
    ("Mukta", 400, "normal", "mukta-devanagari-400-normal.woff2", DEVA),
    ("Mukta", 500, "normal", "mukta-devanagari-500-normal.woff2", DEVA),
    ("Mukta", 700, "normal", "mukta-devanagari-700-normal.woff2", DEVA),
    ("Mukta", 400, "normal", "mukta-latin-400-normal.woff2", LATIN),
    ("Mukta", 500, "normal", "mukta-latin-500-normal.woff2", LATIN),
    ("Mukta", 700, "normal", "mukta-latin-700-normal.woff2", LATIN),
    ("Corm", 400, "italic", "cormorant-garamond-latin-400-italic.woff2", LATIN),
    ("Corm", 500, "italic", "cormorant-garamond-latin-500-italic.woff2", LATIN),
    ("Corm", 600, "italic", "cormorant-garamond-latin-600-italic.woff2", LATIN),
    ("Corm", 500, "normal", "cormorant-garamond-latin-500-normal.woff2", LATIN),
    ("Corm", 600, "normal", "cormorant-garamond-latin-600-normal.woff2", LATIN),
]


def font_css() -> str:
    out = []
    for fam, w, style, file, rng in _FACES:
        out.append(
            f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{style};"
            f"src:url('{(FONTS / file).as_uri()}') format('woff2');unicode-range:{rng};font-display:block}}"
        )
    return "\n".join(out)


MOOD_THEME = {
    "ishq": "mehfil", "husn": "mehfil", "shokhi": "mehfil",
    "dard": "dhuan",
    "tanhai": "raat", "intezaar": "raat", "yaad": "raat",
    "zindagi": "kagaz", "naseehat": "kagaz", "adab": "kagaz",
    "umeed": "noor", "ruhaniyat": "noor", "watan": "noor", "dosti": "noor",
}

THEMES = {
    "raat": {
        "fonts": [("Tiro", 400), ("Martel", 400)],
        "palettes": [
            dict(bg1="#33427a", bg2="#141c3f", bg3="#05070f", ink="#f5ecd8", soft="#c9c3d9", accent="#e0bd74"),
            dict(bg1="#3c2f6b", bg2="#171236", bg3="#06040d", ink="#f3eadf", soft="#cfc4e0", accent="#e6c88a"),
        ],
    },
    "kagaz": {
        "fonts": [("Amita", 700), ("Tiro", 400), ("Martel", 700)],
        "palettes": [
            dict(bg1="#f4e8cc", bg2="#e7d3a8", bg3="#c9a874", ink="#3a2414", soft="#6b4a30", accent="#8c2f1f"),
            dict(bg1="#f1e6d0", bg2="#dfcca6", bg3="#bd9a68", ink="#2f2219", soft="#5e4632", accent="#1f4f5a"),
        ],
    },
    "mehfil": {
        "fonts": [("Amita", 700), ("Rozha", 400), ("Tiro", 400)],
        "palettes": [
            dict(bg1="#7a1428", bg2="#3d0815", bg3="#150207", ink="#fdebc8", soft="#eccfb0", accent="#e8bb5f"),
            dict(bg1="#0f4a46", bg2="#062523", bg3="#010a09", ink="#f8ecd2", soft="#d8e3d6", accent="#e2b862"),
        ],
    },
    "noor": {
        "fonts": [("Tiro", 400), ("Martel", 700), ("Yatra", 400)],
        "palettes": [
            dict(bg1="#fff1d6", bg2="#fbcf98", bg3="#ee9467", ink="#3b1c10", soft="#6a3a24", accent="#a8401f"),
            dict(bg1="#fdf4e3", bg2="#f6d9a9", bg3="#e5a96e", ink="#2c1b12", soft="#5e3d28", accent="#8a5a14"),
        ],
    },
    "tasveer": {   # your paintings (assets/art)
        "fonts": [("Amita", 700), ("Tiro", 400), ("Rozha", 400)],
        "palettes": [
            dict(bg1="#2b1d2c", bg2="#160f1d", bg3="#08060d", ink="#fff3dc", soft="#f0dfc2", accent="#eec46e"),
            dict(bg1="#2a1a22", bg2="#150c12", bg3="#070407", ink="#fff1e6", soft="#f3d9cf", accent="#f2b39a"),
        ],
    },
    "dhuan": {
        "fonts": [("Tiro", 400), ("Kalam", 400), ("Martel", 400)],
        "palettes": [
            dict(bg1="#2a2a2f", bg2="#141417", bg3="#060607", ink="#efe8dd", soft="#bdb5aa", accent="#d4a373"),
            dict(bg1="#2b2626", bg2="#151212", bg3="#070505", ink="#f1e7dd", soft="#c2b4a7", accent="#c98f6b"),
        ],
    },
}

ORNAMENTS = [
    # small calligraphic flourishes, drawn with an animated stroke
    "M10 20 C 60 20, 80 4, 120 12 C 150 18, 160 30, 190 20 M 200 20 L 220 20 M 230 20 C 260 30, 270 18, 300 12 C 340 4, 360 20, 410 20",
    "M10 20 L 170 20 M 190 20 L 205 8 L 220 20 L 205 32 Z M 240 20 L 410 20",
    "M10 22 Q 60 4 110 22 T 210 22 T 310 22 T 410 22",
]


def _rng(key: str) -> random.Random:
    return random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:12], 16))


# ----------------------------------------------------------------------------- paintings
def load_art() -> list[dict]:
    p = ART_DIR / "art.json"
    if not p.exists():
        return []
    return [a for a in json.loads(p.read_text(encoding="utf-8")).get("art", []) if (ART_DIR / a["file"]).exists()]


def pick_art(item: dict):
    """A painting for this mood (if any), and which part of it to zoom on."""
    pieces = [a for a in load_art() if item["mood"] in a.get("moods", [])]
    if not pieces:
        return None
    rng = _rng(item.get("seed", item["id"]) + "art")
    art = rng.choice(pieces)
    fx, fy, _label = rng.choice(art["focus"])
    return {"path": ART_DIR / art["file"], "fx": fx, "fy": fy}


def blurred(path: Path) -> Path:
    """Soft copy of a painting (cached) that sits behind the text so the words stay readable."""
    from PIL import Image, ImageFilter
    out = ART_DIR / ".cache" / (path.stem + "_soft.jpg")
    if not out.exists() or out.stat().st_mtime < path.stat().st_mtime:
        out.parent.mkdir(exist_ok=True)
        im = Image.open(path).convert("RGB")
        small = im.resize((max(1, im.width // 4), max(1, im.height // 4)), Image.LANCZOS)
        small.filter(ImageFilter.GaussianBlur(5)).resize(im.size, Image.LANCZOS).save(out, quality=88)
    return out


def _words(line: str, start: float, step: float) -> tuple[str, float]:
    spans, t = [], start
    for w in line.split(" "):
        spans.append(f'<span class="w" style="animation-delay:{t:.2f}s">{html.escape(w)}</span>')
        t += step
    return " ".join(spans), t


HOOK_LEAD = 1.5                         # seconds the opening line has the screen to itself
SHER_LEAD = HOOK_LEAD - 0.6             # the first word starts just as the opening line clears


def timeline(item: dict, extra_hold: float = 0.0, lead: float = 0.0) -> dict:
    step = 0.16
    n1, n2 = len(item["hi"][0].split()), len(item["hi"][1].split())
    l1 = 1.0 + lead
    l1_end = l1 + n1 * step + 0.6
    l2 = l1_end + 1.1
    l2_end = l2 + n2 * step + 0.6
    roman = l2_end + 0.4
    sig = l2_end + 0.8
    gloss = l2_end + 1.3
    read = max(2.6, len(" ".join(item["roman"])) / 34) + extra_hold
    sher_out = gloss + read
    matlab = sher_out + 0.5
    cta = matlab + 1.4
    end = matlab + max(4.2, len(item["meaning"]) / 19 + 0.8)
    return dict(step=step, l1=l1, l2=l2, roman=roman, sig=sig, gloss=gloss, sher_out=sher_out,
                matlab=matlab, cta=cta, end=round(end, 2))


def _background(theme: str, rng: random.Random, fmt: str, art: dict | None = None) -> tuple[str, str]:
    """returns (background html, overlay html)"""
    H = 1920 if fmt == "reel" else 1350
    if theme == "tasveer" and art:
        return (f'<img class="art" src="{art["path"].as_uri()}"><img class="art soft" src="{blurred(art["path"]).as_uri()}">'
                '<div class="shade"></div><div class="glow"></div>', "")
    if theme == "raat":
        stars = "".join(
            f'<i class="star" style="left:{rng.uniform(0,100):.1f}%;top:{rng.uniform(0,70):.1f}%;'
            f'transform:scale({rng.uniform(.5,1.6):.2f});animation-duration:{rng.uniform(1.8,4.5):.2f}s;'
            f'animation-delay:-{rng.uniform(0,4):.2f}s"></i>'
            for _ in range(140))
        mx = rng.choice([15, 18, 82, 85])
        moon_top = 170 if fmt == "reel" else 130
        return (f'<div class="sky" style="--mx:{mx}%"></div><div class="stars">{stars}</div>'
                f'<div class="moonglow" style="left:calc({mx}% - 230px);top:{moon_top-160}px"></div>'
                f'<div class="moon" style="left:calc({mx}% - 70px);top:{moon_top}px"></div><div class="haze"></div>', "")
    if theme == "kagaz":
        dust = "".join(
            f'<i class="dust" style="left:{rng.uniform(5,95):.1f}%;top:{rng.uniform(5,95):.1f}%;'
            f'animation-duration:{rng.uniform(9,16):.1f}s;animation-delay:-{rng.uniform(0,10):.1f}s"></i>'
            for _ in range(26))
        return (f'<div class="paper"></div><div class="grain"></div>{dust}<div class="vig"></div>',
                '<div class="frame"><b class="c tl"></b><b class="c tr"></b><b class="c bl"></b><b class="c br"></b></div>')
    if theme == "mehfil":
        dust = "".join(
            f'<i class="gold" style="left:{rng.uniform(3,97):.1f}%;width:{rng.uniform(3,7):.1f}px;height:{rng.uniform(3,7):.1f}px;'
            f'animation-duration:{rng.uniform(9,18):.1f}s;animation-delay:-{rng.uniform(0,18):.1f}s"></i>'
            for _ in range(46))
        top = 210 if fmt == "reel" else 70
        bot = H - (150 if fmt == "reel" else 60)
        arch = (f"M66 {bot} L66 {top+430} Q66 {top+250} 250 {top+170} Q450 {top+90} 540 {top} "
                f"Q630 {top+90} 830 {top+170} Q1014 {top+250} 1014 {top+430} L1014 {bot}")
        inner = (f"M92 {bot} L92 {top+440} Q92 {top+268} 266 {top+192} Q458 {top+116} 540 {top+34} "
                 f"Q622 {top+116} 814 {top+192} Q988 {top+268} 988 {top+440} L988 {bot}")
        return (f'<div class="velvet"></div>{dust}<div class="vig"></div>',
                f'<svg class="arch" viewBox="0 0 1080 {H}"><path pathLength="1" d="{arch}"/>'
                f'<path class="in" pathLength="1" d="{inner}"/></svg>')
    if theme == "noor":
        motes = "".join(
            f'<i class="mote" style="left:{rng.uniform(3,97):.1f}%;top:{rng.uniform(10,95):.1f}%;'
            f'animation-duration:{rng.uniform(6,12):.1f}s;animation-delay:-{rng.uniform(0,10):.1f}s"></i>'
            for _ in range(30))
        return (f'<div class="dawn"></div><div class="rays"></div><div class="sun"></div>{motes}', "")
    # dhuan
    smoke = "".join(
        f'<i class="smoke" style="left:{rng.uniform(-20,70):.0f}%;top:{rng.uniform(-10,80):.0f}%;'
        f'animation-duration:{rng.uniform(16,26):.0f}s;animation-delay:-{rng.uniform(0,20):.1f}s"></i>'
        for _ in range(9))
    return (f'<div class="dark"></div>{smoke}<div class="candle"></div><div class="vig"></div>', "")


THEME_CSS = """
.bg{position:absolute;inset:-4%;animation:kb 26s linear both;will-change:transform}
.star,.gold,.dust,.mote,.smoke,.candle,.rays{will-change:transform,opacity}
@keyframes kb{from{transform:scale(1)}to{transform:scale(1.09)}}
.bg>*{position:absolute}
/* raat */
.sky{inset:0;background:radial-gradient(ellipse 95% 62% at var(--mx) 10%,var(--bg1) 0%,var(--bg2) 48%,var(--bg3) 100%)}
.stars{inset:0}.star{position:absolute;width:3px;height:3px;border-radius:50%;background:#fff;animation:tw 3s ease-in-out infinite alternate}
@keyframes tw{from{opacity:.12}to{opacity:.95}}
.moon{width:140px;height:140px;border-radius:50%;box-shadow:inset -30px 12px 0 0 #f7eed3}
.moonglow{width:460px;height:460px;border-radius:50%;background:radial-gradient(circle,rgba(247,238,211,.16),transparent 62%)}
.haze{inset:auto 0 0 0;height:45%;background:linear-gradient(transparent,rgba(0,0,0,.45))}
/* kagaz */
.paper{inset:0;background:radial-gradient(ellipse 80% 70% at 50% 45%,var(--bg1) 0%,var(--bg2) 70%,var(--bg3) 100%)}
.grain{inset:0;opacity:.55;mix-blend-mode:multiply;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='400' height='400'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.75' numOctaves='3' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 .35  0 0 0 0 .24  0 0 0 0 .12  0 0 0 .38 0'/></filter><rect width='400' height='400' filter='url(%23n)'/></svg>")}
.vig{inset:0;background:radial-gradient(ellipse at center,transparent 52%,rgba(60,30,10,.5) 100%)}
.dust{width:4px;height:4px;border-radius:50%;background:rgba(90,60,30,.35);animation:drift 12s ease-in-out infinite alternate}
@keyframes drift{from{transform:translate(0,0)}to{transform:translate(40px,-60px)}}
.frame{position:absolute;inset:var(--fi);border:2px solid var(--accent);outline:1px solid var(--accent);outline-offset:-14px;opacity:0;animation:fadeIn 1.4s .3s both}
.frame .c{position:absolute;width:22px;height:22px;border:2px solid var(--accent);background:var(--bg2);transform:rotate(45deg)}
.c.tl{top:-12px;left:-12px}.c.tr{top:-12px;right:-12px}.c.bl{bottom:-12px;left:-12px}.c.br{bottom:-12px;right:-12px}
/* mehfil */
.velvet{inset:0;background:radial-gradient(ellipse 90% 70% at 50% 40%,var(--bg1) 0%,var(--bg2) 55%,var(--bg3) 100%)}
.gold{bottom:-20px;border-radius:50%;background:var(--accent);box-shadow:0 0 12px var(--accent);opacity:.0;animation:rise 14s linear infinite}
@keyframes rise{0%{transform:translateY(0);opacity:0}10%{opacity:.7}90%{opacity:.5}100%{transform:translateY(-2100px);opacity:0}}
.arch{position:absolute;inset:0;width:100%;height:100%;fill:none}
.arch path{stroke:var(--accent);stroke-width:3;stroke-dasharray:1;stroke-dashoffset:1;opacity:.75;animation:draw 2.6s .2s cubic-bezier(.6,0,.3,1) both}
.arch path.in{stroke-width:1.5;opacity:.45;animation-delay:.6s}
@keyframes draw{to{stroke-dashoffset:0}}
/* noor */
.dawn{inset:0;background:linear-gradient(180deg,var(--bg1) 0%,var(--bg2) 58%,var(--bg3) 100%)}
.rays{left:50%;top:96%;width:3400px;height:3400px;margin:-1700px 0 0 -1700px;border-radius:50%;
 background:repeating-conic-gradient(from 0deg,rgba(255,255,255,.16) 0deg 5deg,transparent 5deg 15deg);
 -webkit-mask:radial-gradient(circle,#000 0%,transparent 60%);animation:spin 90s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.sun{left:50%;bottom:-260px;width:620px;height:620px;margin-left:-310px;border-radius:50%;background:radial-gradient(circle,rgba(255,250,230,.95) 0%,rgba(255,214,150,.55) 35%,transparent 70%)}
.mote{width:6px;height:6px;border-radius:50%;background:rgba(255,255,255,.7);animation:drift 9s ease-in-out infinite alternate}
/* tasveer: a painting, bright for the opening beat, then softened and dimmed under the words */
.bg.tasveer{animation:kbArt 26s cubic-bezier(.25,.6,.3,1) both;transform-origin:var(--fx) var(--fy)}
@keyframes kbArt{from{transform:scale(1.24)}to{transform:scale(1.04)}}
.art{inset:0;width:100%;height:100%;object-fit:cover;object-position:var(--fx) var(--fy)}
.art.soft{opacity:0;animation:fadeSoft 1.1s var(--dim) both;will-change:opacity}
@keyframes fadeSoft{to{opacity:.55}}
.shade{inset:0;opacity:0;will-change:opacity;animation:fadeIn 1.1s var(--dim) both;
 background:radial-gradient(ellipse 80% 34% at 50% var(--ty),rgba(9,6,16,.72) 0%,rgba(9,6,16,.58) 55%,rgba(9,6,16,0) 100%),
 linear-gradient(180deg,rgba(9,6,16,.38) 0%,rgba(9,6,16,.22) 30%,rgba(9,6,16,.22) 70%,rgba(9,6,16,.5) 100%)}
.glow{inset:0;background:radial-gradient(ellipse 90% 70% at 50% 45%,transparent 55%,rgba(0,0,0,.5) 100%)}
.tasveer .misra,.tasveer .roman,.tasveer .mt,.tasveer .mh,.tasveer .sig,.tasveer .brand,.tasveer .handle,.tasveer .msig{text-shadow:0 2px 14px rgba(0,0,0,.6)}
/* dhuan */
.dark{inset:0;background:radial-gradient(ellipse 80% 60% at 50% 55%,var(--bg1) 0%,var(--bg2) 55%,var(--bg3) 100%)}
.smoke{width:760px;height:760px;border-radius:50%;background:radial-gradient(circle,rgba(210,205,215,.10) 0%,rgba(210,205,215,.04) 40%,transparent 68%);animation:smoke 20s ease-in-out infinite alternate}
@keyframes smoke{from{transform:translate(0,0) scale(1)}to{transform:translate(180px,-240px) scale(1.5)}}
.candle{left:50%;bottom:-180px;width:900px;height:600px;margin-left:-450px;border-radius:50%;background:radial-gradient(ellipse,rgba(255,170,90,.28),transparent 65%);animation:flick .23s steps(2) infinite alternate}
@keyframes flick{from{opacity:.75}to{opacity:1}}
"""

BASE_CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:var(--W);height:var(--H);overflow:hidden;background:#000}
.stage{position:relative;width:var(--W);height:var(--H);overflow:hidden;color:var(--ink)}
.brand{position:absolute;left:0;right:0;top:var(--brandTop);text-align:center;font:500 26px 'Mukta',sans-serif;letter-spacing:.32em;text-transform:uppercase;color:var(--soft);opacity:0;animation:fadeIn 1.2s .2s both}
.handle{position:absolute;left:0;right:0;bottom:var(--handleBottom);text-align:center;font:500 26px 'Mukta',sans-serif;letter-spacing:.12em;color:var(--soft);opacity:.0;animation:fadeIn 1.2s .6s both}
section{position:absolute;left:var(--padX);right:var(--padX);top:var(--top);bottom:var(--bottom);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.misra{font-family:var(--deva),'Mukta','Corm',serif;font-weight:var(--devaW);line-height:1.55;white-space:nowrap;width:100%}
.misra.wrap{white-space:normal;text-wrap:balance}
.m2{margin-top:8px}
.w{display:inline-block;opacity:0;filter:blur(10px);transform:translateY(22px);animation:wIn .95s cubic-bezier(.2,.7,.2,1) both}
@keyframes wIn{to{opacity:1;filter:blur(0);transform:none}}
.orn{width:420px;height:40px;fill:none;stroke:var(--accent);stroke-width:2;opacity:.8;margin:26px 0}
.orn path{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.6s cubic-bezier(.6,0,.3,1) both}
@keyframes draw{to{stroke-dashoffset:0}}
.roman{font:italic 500 37px/1.45 'Corm',serif;color:var(--soft);opacity:0;animation:fadeUp 1s both;max-width:900px}
.sig{margin-top:30px;font:500 31px 'Mukta',sans-serif;color:var(--accent);letter-spacing:.04em;opacity:0;animation:fadeUp 1s both}
.sig span{font:italic 500 28px 'Corm',serif;color:var(--soft);letter-spacing:0}
.gloss{margin-top:44px;display:flex;flex-wrap:wrap;gap:16px;justify-content:center;opacity:0;animation:fadeUp 1s both}
.chip{border:1.5px solid color-mix(in srgb,var(--accent) 55%,transparent);border-radius:999px;padding:9px 24px 7px;font:400 27px 'Mukta',sans-serif;color:var(--soft);background:color-mix(in srgb,var(--bg3) 18%,transparent)}
.chip b{font-weight:700;color:var(--ink);margin-right:8px}
.sher{animation:fadeOut .8s both}
.matlab{opacity:0;animation:fadeIn 1s both}
.mh{font-family:var(--deva),'Mukta',serif;font-weight:var(--devaW);font-size:70px;color:var(--accent);line-height:1.3}
.mh small{display:block;font:italic 500 32px 'Corm',serif;color:var(--soft);letter-spacing:.1em}
.mt{margin-top:34px;font:400 47px/1.48 'Mukta',sans-serif;color:var(--ink);max-width:100%;text-wrap:balance}
.msig{margin-top:34px;font:italic 500 33px 'Corm',serif;color:var(--soft)}
.hook{animation:hookOut .45s both}
.hook p{font:700 78px/1.28 'Mukta',sans-serif;color:var(--ink);text-wrap:balance;max-width:880px}
.tasveer .hook p{text-shadow:0 2px 6px rgba(0,0,0,.75),0 0 38px rgba(0,0,0,.85),0 0 90px rgba(0,0,0,.7)}
@keyframes hookOut{from{opacity:1;transform:none}to{opacity:0;transform:translateY(-26px)}}
.cta{margin-top:56px;padding:16px 38px 13px;border-radius:999px;border:2px solid var(--accent);font:500 38px 'Mukta',sans-serif;color:var(--ink);opacity:0;animation:fadeUp 1s both}
@keyframes fadeIn{from{opacity:0}to{opacity:1}}
@keyframes fadeUp{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
@keyframes fadeOut{from{opacity:1}to{opacity:0}}
"""

FIT_JS = """
window.__fit = () => {
  const ms = [...document.querySelectorAll('.misra')];
  if (!ms.length) return;
  const max = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--fsMax'));
  const min = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--fsMin'));
  let size = max;
  const fits = () => ms.every(m => m.scrollWidth <= m.clientWidth + 1);
  ms.forEach(m => m.style.fontSize = size + 'px');
  while (!fits() && size > min) { size -= 2; ms.forEach(m => m.style.fontSize = size + 'px'); }
  if (!fits()) { ms.forEach(m => { m.classList.add('wrap'); m.style.fontSize = (min + 4) + 'px'; }); }
  return size;
};
"""


def build_html(item: dict, poet: dict, cfg: dict, fmt: str = "reel", extra_hold: float = 0.0) -> tuple[str, dict]:
    if cfg.get("style", "khat") == "khat" and item.get("en"):     # the old-letter design (engine/khat.py)
        from khat import build_html as khat_html
        return khat_html(item, poet, cfg, fmt, extra_hold)
    art = pick_art(item)
    theme = "tasveer" if art else MOOD_THEME.get(item["mood"], "kagaz")
    seed = item.get("seed", item["id"])        # a recycled post gets a new seed, so a new look
    rng = _rng(seed + fmt)
    var = _rng(seed)                           # same look across formats of one item
    t = THEMES[theme]
    pal = var.choice(t["palettes"])
    font, weight = var.choice(t["fonts"])
    if item.get("form") == "doha" and theme in ("kagaz", "noor"):
        font, weight = var.choice([("Kalam", 700), ("Yatra", 400), (font, weight)])
    orn = var.choice(ORNAMENTS)
    tl = timeline(item, extra_hold, SHER_LEAD)
    show_hook = fmt == "reel"
    cta = cfg.get("cta_on_video", "auto")
    cta = hooks.closing(item) if cta == "auto" else cta

    if fmt == "reel":
        W, H = 1080, 1920
        dims = dict(top="300px", bottom="470px", padX="80px", brandTop="250px", handleBottom="400px", fi="150px 70px 230px")
        fs_max, fs_min = 84, 54
    else:  # 4:5 feed post
        W, H = 1080, 1350
        dims = dict(top="110px", bottom="120px", padX="80px", brandTop="70px", handleBottom="58px", fi="40px")
        fs_max, fs_min = 78, 50

    hide_brand = ""
    if theme == "kagaz":
        dims["padX"] = "118px" if fmt == "reel" else "96px"
    if theme == "mehfil":
        dims["padX"] = "122px"
        if fmt == "reel":
            dims["brandTop"] = "400px"
            dims["top"] = "470px"
        else:
            hide_brand = ".brand{display:none}"
    w1, _ = _words(item["hi"][0], tl["l1"], tl["step"])
    w2, _ = _words(item["hi"][1], tl["l2"], tl["step"])
    chips = "".join(
        f'<span class="chip"><b>{html.escape(g[0])}</b>{html.escape(g[2])}</span>' for g in item.get("glossary", [])[:3])
    bg, overlay = _background(theme, rng, fmt, art)
    years = poet["years"]
    css_vars = ";".join(f"--{k}:{v}" for k, v in pal.items())
    css_vars += f";--W:{W}px;--H:{H}px;--deva:'{font}';--devaW:{weight};--fsMax:{fs_max};--fsMin:{fs_min}"
    css_vars += ";" + ";".join(f"--{k}:{v}" for k, v in dims.items())
    if art:
        css_vars += f";--fx:{art['fx']}%;--fy:{art['fy']}%;--dim:{max(0.2, tl['l1'] - 0.7):.2f}s;--ty:{'46%' if fmt == 'reel' else '50%'}"
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>
{font_css()}
:root{{{css_vars}}}
{BASE_CSS}
{THEME_CSS}
.sher{{animation-delay:{tl['sher_out']}s}}
.matlab{{animation-delay:{tl['matlab']}s}}
.orn.a path{{animation-delay:{HOOK_LEAD + .4:.2f}s}} .orn.b path{{animation-delay:{tl['l2'] + 0.6:.2f}s}}
.roman{{animation-delay:{tl['roman']}s}} .sig{{animation-delay:{tl['sig']}s}} .gloss{{animation-delay:{tl['gloss']}s}}
.cta{{animation-delay:{tl['cta']}s}}
.hook{{animation-delay:{HOOK_LEAD:.2f}s}}
{hide_brand}
</style><script>{FIT_JS}</script></head><body>
<div class="stage {theme}">
  <div class="bg {theme}">{bg}</div>
  {overlay}
  <div class="brand">{html.escape(cfg['page_name'])}</div>
  {f'<section class="hook"><p>{html.escape(hooks.opening(item))}</p></section>' if show_hook else ''}
  <section class="sher">
    <svg class="orn a" viewBox="0 0 420 40"><path pathLength="1" d="{orn}"/></svg>
    <div class="misra m1">{w1}</div>
    <div class="misra m2">{w2}</div>
    <svg class="orn b" viewBox="0 0 420 40"><path pathLength="1" d="{orn}"/></svg>
    <div class="roman">{html.escape(item['roman'][0])}<br>{html.escape(item['roman'][1])}</div>
    <div class="sig">— {html.escape(poet['hi'])} <span>({html.escape(years)})</span></div>
    <div class="gloss">{chips}</div>
  </section>
  <section class="matlab">
    <div class="mh">मतलब<small>the meaning</small></div>
    <p class="mt">{html.escape(item['meaning'])}</p>
    <div class="msig">— {html.escape(poet['en'])}</div>
    <div class="cta">{html.escape(cta)}</div>
  </section>
  <div class="handle">{html.escape(cfg['handle'])}</div>
</div></body></html>"""
    tl["theme"] = theme
    tl["font"] = font
    return page, tl
