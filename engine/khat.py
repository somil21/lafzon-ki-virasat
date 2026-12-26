"""'Khat' design: an old letter on aged paper.

    In English we say:
    <a plain modern line>

    But in Urdu:            (or "But in Hindi:" for Kabir, Rahim, Tulsi)
    <the classic sher, in Roman letters>
    — Poet

The pictures (paper, the flowering branch, the moon, the two figures) are pencil-and-wash
versions of your own painting, made once by tools/make_khat_assets.py."""
from __future__ import annotations

import html
import json

import hooks
from templates import ROOT, _rng, font_css

KHAT = ROOT / "assets" / "khat"

HINDI_POETS = {"kabir", "rahim", "tulsi"}
ROMANTIC = {"ishq", "husn", "shokhi"}
LONGING = {"intezaar", "yaad", "tanhai"}          # one figure, waiting
HURT = {"dard"}
HEART_MOODS = {"ishq", "husn"}

INK = dict(ink="#25180f", soft="#6b5444", accent="#86361f", heart="#b0281d")

# where things sit (px). zone = the band the text is centred in.
LAYOUTS = {
    "reel": {
        "couple": dict(zone=(470, 1215), x=96, tw=880, figs=[("her", 486, 252), ("him", 740, 252)], cta=(1330, 350)),
        "her": dict(zone=(470, 1240), x=96, tw=880, figs=[("her", 706, 310)], moon=(805, 150, 150), cta=(1360, 540)),
        "him": dict(zone=(470, 1240), x=96, tw=880, figs=[("him", 726, 290)], moon=(805, 150, 150), cta=(1360, 560)),
        "none": dict(zone=(440, 1340), x=96, tw=890, figs=[], moon=(805, 150, 150), flowers2=True, cta=(1400, 700)),
    },
    "post": {
        "couple": dict(zone=(320, 880), x=84, tw=910, figs=[("her", 660, 165), ("him", 830, 165)]),
        "her": dict(zone=(320, 900), x=84, tw=910, figs=[("her", 845, 175)], moon=(845, 95, 120)),
        "him": dict(zone=(320, 900), x=84, tw=910, figs=[("him", 855, 165)], moon=(845, 95, 120)),
        "none": dict(zone=(300, 1090), x=84, tw=920, figs=[], moon=(845, 95, 120), flowers2=True),
    },
}

EB = [
    ("EBG", 400, "normal", "eb-garamond-latin-400-normal.woff2"),
    ("EBG", 400, "italic", "eb-garamond-latin-400-italic.woff2"),
    ("EBG", 500, "normal", "eb-garamond-latin-500-normal.woff2"),
    ("EBG", 500, "italic", "eb-garamond-latin-500-italic.woff2"),
    ("EBG", 600, "normal", "eb-garamond-latin-600-normal.woff2"),
]


def _faces() -> str:
    fonts = ROOT / "assets" / "fonts"
    return "\n".join(
        f"@font-face{{font-family:'{f}';font-weight:{w};font-style:{s};src:url('{(fonts / file).as_uri()}') format('woff2');font-display:block}}"
        for f, w, s, file in EB)


def _assets() -> dict:
    return json.loads((KHAT / "assets.json").read_text(encoding="utf-8"))


def layout_for(item: dict) -> str:
    m = item["mood"]
    if m in ROMANTIC:
        return "couple"
    if m in LONGING:
        return "her"
    if m in HURT:
        return "him"
    return "none"


def paper_for(item: dict, rng) -> str:
    m = item["mood"]
    if m in ROMANTIC:
        return rng.choice(["rose", "cream"])
    if m in LONGING or m in HURT:
        return rng.choice(["ash", "cream"])
    return rng.choice(["cream", "cream", "rose"])


def timeline(item: dict, fmt: str = "reel", extra_hold: float = 0.0) -> dict:
    step = 0.13
    en_n = len(item["en"].split())
    en = 0.0                                               # the hook is readable from the very first frame
    lab2 = max(1.4, 0.19 * en_n + 0.35)                    # time to read it, then the reveal
    m1 = lab2 + 0.45
    m1_end = m1 + len(item["roman"][0].split()) * step + 0.35
    m2 = m1_end + 0.3
    m2_end = m2 + len(item["roman"][1].split()) * step + 0.35
    sig = m2_end + 0.15
    full = sig + 0.7                                       # whole card on screen
    read = max(3.4, (len(" ".join(item["roman"])) + len(item["en"])) / 24) + extra_hold
    if fmt == "post":                                      # slide 1 = card, slide 2 = meaning
        return dict(step=step, en=0.0, lab2=0.0, m1=0.0, m2=0.0, sig=0.0, sher_out=1.0, out=1.1,
                    matlab=1.3, end=2.6)
    return dict(step=step, en=en, lab2=lab2, l1=m1, m1=m1, m2=m2, sig=sig, cta=round(full + 0.9, 2), sher_out=round(full + 0.2, 2),
                end=round(full + read, 2))


def _words(text: str, start: float, step: float, instant: bool) -> str:
    """Word-by-word reveal. A long line with a comma (most dohe) breaks at the comma, where it is read."""
    out, t = [], start
    words = text.split(" ")
    brk = -1
    if len(text) > 30:
        commas = [i for i, w in enumerate(words[:-1]) if w.endswith(",")]
        if commas:
            brk = min(commas, key=lambda i: abs(len(" ".join(words[:i + 1])) - len(text) / 2))
    for i, w in enumerate(words):
        d = 0.0 if instant else t
        out.append(f'<span class="w" style="animation-delay:{d:.2f}s">{html.escape(w)}</span>' + ("<br>" if i == brk else ""))
        t += step
    return " ".join(out).replace("<br> ", "<br>")


HEART = ('<svg class="heart" viewBox="0 0 32 29"><path d="M16 28C9 22 1.5 16.6 1.5 9.3 1.5 4.8 5 1.5 9.2 1.5c2.9 0 5.3 1.5 '
         '6.8 3.9 1.5-2.4 3.9-3.9 6.8-3.9 4.2 0 7.7 3.3 7.7 7.8C30.5 16.6 23 22 16 28z"/></svg>')

CSS = """
html,body{margin:0;width:var(--W);height:var(--H);overflow:hidden;background:#2a1c13}
.stage{position:relative;width:var(--W);height:var(--H);overflow:hidden}
.bg{position:absolute;inset:0;background:var(--paper) center/cover no-repeat;will-change:transform;
    animation:breathe var(--T) linear both}
@keyframes breathe{from{transform:scale(1)}to{transform:scale(1.03)}}
.pic{position:absolute;mix-blend-mode:multiply;display:block;will-change:transform}
.flowers{left:40px;top:40px;width:var(--flw);transform-origin:0 0;animation:sway 7s ease-in-out both}
.flowers2{right:40px;bottom:40px;width:calc(var(--flw)*.78);transform:scale(-1,-1);opacity:.85}
@keyframes sway{0%{transform:rotate(-.6deg)}50%{transform:rotate(.7deg)}100%{transform:rotate(-.2deg)}}
.moon{animation:moonin 2.4s ease-out both}
@keyframes moonin{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.fig{bottom:34px;animation:figin 1.6s ease-out both}
@keyframes figin{from{opacity:.0;transform:translateY(18px)}to{opacity:1;transform:none}}
.text{position:absolute;left:var(--x);width:var(--tw);top:var(--top);color:var(--ink);font-family:'EBG',serif}
.lab{font-weight:400;font-size:calc(var(--labS)*var(--k));color:var(--soft);margin:0 0 .28em;letter-spacing:.2px}
.en{font-weight:500;font-size:calc(var(--bodyS)*var(--k));line-height:1.26;text-wrap:balance}
.gap{height:calc(var(--gapS)*var(--k))}
.m{font-weight:500;font-size:calc(var(--bodyS)*var(--k));line-height:1.3;text-wrap:balance}
.m + .m{margin-top:.16em}
.sig{font-style:italic;font-weight:500;font-size:calc(var(--sigS)*var(--k));color:var(--accent);margin-top:.85em}
.handle{font-weight:400;font-size:calc(var(--hS)*var(--k));color:var(--soft);margin-top:.55em;opacity:.9}
.w{display:inline-block;animation:wordin .5s cubic-bezier(.2,.7,.2,1) both}
@keyframes wordin{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
.fade{animation:fadein .7s ease-out both}
@keyframes fadein{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.heart{display:inline-block;width:.62em;height:.56em;margin-left:.22em;vertical-align:-.02em;fill:var(--heart);
       animation:pop .6s cubic-bezier(.3,1.6,.5,1) both}
@keyframes pop{from{transform:scale(0)}to{transform:scale(1)}}
@keyframes cardout{from{opacity:1}to{opacity:0}}
.send{position:absolute;left:var(--x);font-family:'EBG',serif;font-style:italic;font-weight:500;font-size:46px;line-height:1.2;
      color:var(--accent);text-wrap:balance}
.mean{position:absolute;left:var(--x);width:var(--tw);top:var(--mtop);font-family:'EBG',serif;color:var(--ink);
      animation:fadein .6s ease-out both}
.mean .lab{font-size:46px}
.mean p{font-size:50px;line-height:1.32;margin:.1em 0 .7em;text-wrap:pretty}
.mean .gl{font-size:38px;line-height:1.45;color:var(--soft)}
.mean .gl b{color:var(--ink);font-weight:600}
.mean .cta{font-size:38px;font-style:italic;color:var(--accent);margin-top:1em}
"""

FIT = """
window.__fit = () => {
  const root = document.documentElement, t = document.querySelector('.text');
  const z0 = +root.dataset.z0, z1 = +root.dataset.z1, avail = z1 - z0;
  let k = 1;
  for (; k > 0.7; k -= 0.02) { root.style.setProperty('--k', k); if (t.scrollHeight <= avail) break; }
  t.style.top = Math.round(z0 + Math.max(0, (avail - t.scrollHeight) / 2)) + 'px';
  const m = document.querySelector('.mean');
  if (m) {
    let s = 1, p = m.querySelector('p');
    for (; s > 0.66; s -= 0.03) { m.style.fontSize = ''; p.style.fontSize = (50 * s) + 'px';
      if (m.scrollHeight <= (+root.dataset.m1 - +root.dataset.m0)) break; }
    m.style.top = Math.round(+root.dataset.m0 + Math.max(0, ((+root.dataset.m1 - +root.dataset.m0) - m.scrollHeight) / 2)) + 'px';
  }
  return k;
};
"""


def build_html(item: dict, poet: dict, cfg: dict, fmt: str = "reel", extra_hold: float = 0.0) -> tuple[str, dict]:
    seed = item.get("seed", item["id"])
    var = _rng(seed + "khat")
    W, H = (1080, 1920) if fmt == "reel" else (1080, 1350)
    kind = layout_for(item)
    L = LAYOUTS[fmt][kind]
    meta = _assets()["vignettes"]
    paper = paper_for(item, var)
    tl = timeline(item, fmt, extra_hold)
    instant = fmt == "post"
    lang = "Hindi" if item["poet"] in HINDI_POETS else "Urdu"
    sizes = dict(reel=dict(labS="54px", bodyS="64px", gapS="62px", sigS="50px", hS="34px"),
                 post=dict(labS="46px", bodyS="56px", gapS="46px", sigS="44px", hS="30px"))[fmt]

    def d(key):  # animation delay, or 0 for still images
        return 0.0 if instant else tl[key]

    pics, figs = [f'<img class="pic flowers" src="{(KHAT / "flowers.jpg").as_uri()}">'], []
    if L.get("flowers2"):
        pics.append(f'<img class="pic flowers2" src="{(KHAT / "flowers.jpg").as_uri()}">')
    if L.get("moon"):
        x, y, w = L["moon"]
        pics.append(f'<img class="pic moon" style="left:{x}px;top:{y}px;width:{w}px;animation-delay:{-3 if instant else -1.2}s" '
                    f'src="{(KHAT / "moon.jpg").as_uri()}">')
    for i, (name, x, w) in enumerate(L["figs"]):
        figs.append(f'<img class="pic fig{' post-out' if instant else ''}" style="left:{x}px;width:{w}px;animation-delay:{-2 if instant else -1.0 + i * 0.25}s" '
                    f'src="{(KHAT / (name + ".jpg")).as_uri()}">')

    heart = HEART if item["mood"] in HEART_MOODS and "you" in item["en"].lower() else ""
    en_html = html.escape(item["en"])
    if heart:
        heart = heart.replace('class="heart"', f'class="heart" style="animation-delay:{0 if instant else 0.35}s"')
    m1 = _words(item["roman"][0], d("m1"), tl["step"], instant)
    m2 = _words(item["roman"][1], d("m2"), tl["step"], instant)
    gloss = " · ".join(f"<b>{html.escape(g[1])}</b> = {html.escape(g[2])}" for g in item.get("glossary", [])[:4])

    z0, z1 = L["zone"]
    T = tl["end"]
    css_vars = {**INK, **sizes, "W": f"{W}px", "H": f"{H}px", "x": f"{L['x']}px", "tw": f"{L['tw']}px",
                "top": f"{z0}px", "mtop": f"{z0}px", "k": "1", "T": f"{T}s",
                "flw": "560px" if fmt == "reel" else "430px",
                "paper": f"url('{(KHAT / f'paper_{paper}_{fmt}.jpg').as_uri()}')"}
    root_vars = ";".join(f"--{k}:{v}" for k, v in css_vars.items())
    mean_zone = (300, 1080) if fmt == "post" else (0, 0)

    closing = cfg.get("cta_on_video", "auto")            # "send this to…" by mood, or the book on every third Reel
    closing = html.escape(hooks.closing(item) if closing == "auto" else closing)
    send = ""
    if fmt == "reel":
        y, w = L["cta"]
        send = f'<div class="send fade" style="top:{y}px;width:{w}px;animation-delay:{tl["cta"]}s">{closing}</div>'
    meaning = ""
    card_anim = ""
    if fmt == "post":
        meaning = f"""<section class="mean" style="animation-delay:{tl['matlab']}s">
  <div class="lab">Matlab</div>
  <p>{html.escape(item['meaning'])}</p>
  {f'<div class="gl">{gloss}</div>' if gloss else ''}
  <div class="cta">{closing}</div>
  <div class="handle" style="font-size:30px">{html.escape(cfg['handle'])}</div>
</section>"""
        card_anim = f".post-out{{animation:cardout .5s ease-in {tl['out']}s both !important}}"

    page = f"""<!doctype html><html data-z0="{z0}" data-z1="{z1}" data-m0="{mean_zone[0]}" data-m1="{mean_zone[1]}"><head><meta charset="utf-8"><style>
{_faces()}
:root{{{root_vars}}}
{CSS}
{card_anim}
</style><script>{FIT}</script></head><body>
<div class="stage">
  <div class="bg"></div>
  {''.join(pics)}
  <div class="card">
    {''.join(figs)}
    <div class="text{' post-out' if instant else ''}">
      <div class="lab fade" style="animation-delay:-1s">In English we say:</div>
      <div class="en fade" style="animation-delay:-1s">{en_html}{heart}</div>
      <div class="gap"></div>
      <div class="lab fade" style="animation-delay:{d('lab2')}s">But in {lang}:</div>
      <div class="m">{m1}</div>
      <div class="m">{m2}</div>
      <div class="sig fade" style="animation-delay:{d('sig')}s">— {html.escape(poet['en'])}</div>
      <div class="handle fade" style="animation-delay:{d('sig') + (0 if instant else 0.25):.2f}s">{html.escape(cfg['handle'])}</div>
    </div>
  </div>
  {send}{meaning}
</div></body></html>"""
    tl["theme"] = "khat"
    tl["font"] = "EB Garamond"
    tl["layout"] = kind
    tl["paper"] = paper
    return page, tl
