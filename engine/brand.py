"""Channel graphics from your painting: profile picture, YouTube banner, Facebook cover.

  python engine/brand.py              # writes them into out/brand/
  python engine/brand.py my-art.jpg   # use another painting from assets/art/

Crops are in pixels of the original 1024x1536 painting; change CROPS if you use a
different painting."""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from templates import ART_DIR, ROOT, blurred, font_css

CROPS = {                      # x, y, width, height in the painting
    "moon": (560, 0, 464, 464),
    "her": (120, 590, 310, 412),
    "him": (628, 540, 310, 412),
}


def _crop_css(art: Path, crop, w: int, h: int) -> str:
    x, y, cw, ch = crop
    s = w / cw
    return (f"background:url('{art.as_uri()}') no-repeat;background-size:{1024 * s:.1f}px {1536 * s:.1f}px;"
            f"background-position:-{x * s:.1f}px -{y * s:.1f}px;width:{w}px;height:{h}px")


BASE = """*{margin:0;padding:0;box-sizing:border-box}
body{background:#08060d;overflow:hidden}
.full{position:relative;overflow:hidden}
.soft{position:absolute;inset:-2%;background-size:cover;background-position:center 40%;filter:brightness(.55) saturate(1.1)}
.veil{position:absolute;inset:0;background:radial-gradient(ellipse 70% 80% at 50% 50%,rgba(8,6,13,.25),rgba(8,6,13,.75))}
.row{position:absolute;display:flex;align-items:center;justify-content:space-between}
.win{flex:none;border:3px solid #eec46e;border-radius:50% 50% 10px 10px / 34% 34% 10px 10px;box-shadow:0 0 0 8px rgba(238,196,110,.15),0 18px 50px rgba(0,0,0,.55)}
.txt{flex:1;text-align:center;color:#fff3dc;text-shadow:0 3px 20px rgba(0,0,0,.7)}
.hi{font-family:'Amita','Tiro',serif;font-weight:700;color:#eec46e;line-height:1.25}
.en{font-family:'Corm',serif;font-style:italic;font-weight:500;color:#f0dfc2}
.tag{font-family:'Mukta',sans-serif;font-weight:500;color:#fff3dc;opacity:.95}
.pill{display:inline-block;font-family:'Mukta',sans-serif;font-weight:500;color:#fff3dc;border:2px solid #eec46e;border-radius:999px}
.rule{display:block;margin:0 auto;background:linear-gradient(90deg,transparent,#eec46e,transparent)}
"""


def banner_html(art: Path, cfg: dict, W: int, H: int, row_x: int, row_y: int, row_w: int, win_w: int, k: float,
                one_line: bool = False) -> str:
    win_h = int(win_w * 412 / 310)
    title_style = f"font-size:{int(118 * k)}px" + (";white-space:nowrap" if one_line else "")
    return f"""<!doctype html><html><head><meta charset='utf-8'><style>{font_css()}{BASE}</style></head><body>
<div class='full' style='width:{W}px;height:{H}px'>
 <div class='soft' style="background-image:url('{blurred(art).as_uri()}')"></div><div class='veil'></div>
 <div class='row' style='left:{row_x}px;top:{row_y}px;width:{row_w}px;height:{win_h}px'>
  <div class='win' style="{_crop_css(art, CROPS['her'], win_w, win_h)}"></div>
  <div class='txt'>
   <div class='hi' style='{title_style}'>{html.escape(cfg.get('page_name_hi', cfg['page_name']))}</div>
   <div class='en' style='font-size:{int(58 * k)}px;margin-top:{int(-6 * k)}px'>{html.escape(cfg['page_name'])}</div>
   <i class='rule' style='width:{int(420 * k)}px;height:{max(1, int(2 * k))}px;margin-top:{int(18 * k)}px'></i>
   <div class='tag' style='font-size:{int(36 * k)}px;margin-top:{int(16 * k)}px'>{html.escape(cfg.get('tagline', ''))}</div>
   <div class='pill' style='font-size:{int(32 * k)}px;padding:{int(8 * k)}px {int(30 * k)}px;margin-top:{int(20 * k)}px'>{html.escape(cfg.get('schedule_line', ''))}</div>
  </div>
  <div class='win' style="{_crop_css(art, CROPS['him'], win_w, win_h)}"></div>
 </div>
</div></body></html>"""


def profile_html(art: Path) -> str:
    return f"""<!doctype html><html><head><meta charset='utf-8'><style>{font_css()}{BASE}
.ring{{position:absolute;inset:34px;border-radius:50%;border:7px solid #eec46e;box-shadow:inset 0 0 60px rgba(0,0,0,.55)}}
.mono{{position:absolute;left:120px;bottom:150px;font:700 260px/1 'Amita',serif;color:#eec46e;text-shadow:0 6px 30px rgba(0,0,0,.8)}}
</style></head><body><div class='full' style="width:1080px;height:1080px">
<div style="position:absolute;inset:0;{_crop_css(art, CROPS['moon'], 1080, 1080)}"></div>
<div style='position:absolute;inset:0;background:radial-gradient(circle at 50% 50%,transparent 52%,rgba(8,6,13,.6) 72%)'></div>
<div class='ring'></div></div></body></html>"""


def make_all(art: Path, outdir: Path) -> list[Path]:
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    outdir.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("profile-picture.png", 1080, 1080, profile_html(art)),
        # YouTube: 2560x1440, everything important inside the centre 1546x423 strip
        ("youtube-banner.png", 2560, 1440, banner_html(art, cfg, 2560, 1440, 530, 520, 1500, 298, 0.86, one_line=True)),
        # Facebook: 1640x624; phones show only the middle ~1110 px, so it is kept there
        ("facebook-cover.png", 1640, 624, banner_html(art, cfg, 1640, 624, 280, 84, 1080, 342, 0.78)),
    ]
    paths = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--font-render-hinting=none"])
        for name, w, h, page_html in jobs:
            src = outdir / (name + ".html")
            src.write_text(page_html, encoding="utf-8")
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.goto(src.as_uri())
            pg.evaluate("document.fonts.ready.then(() => true)")
            pg.wait_for_timeout(250)
            pg.screenshot(path=str(outdir / name))
            pg.close()
            paths.append(outdir / name)
        b.close()
    return paths


if __name__ == "__main__":
    art_file = sys.argv[1] if len(sys.argv) > 1 else json.loads((ART_DIR / "art.json").read_text())["art"][0]["file"]
    for p in make_all(ART_DIR / art_file, ROOT / "out" / "brand"):
        print("wrote", p)
