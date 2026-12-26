"""The lunchtime swipe post: 3-4 sher for one feeling, on letter cards.

    slide 1   the feeling ("Jab kisi ki yaad sone na de")
    slides    one sher each, English line first
    last      asks which one hit hardest, and to send it to one person

    python engine/cards.py --gate      go=true if today's cards are due (used by cards.yml)
    python engine/cards.py --render    draw today's cards into out/cards/, remember the choice
    python engine/cards.py --publish   post them (Instagram fetches the pictures from CARD_BASE_URL)
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path

import gate

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state" / "cards.json"
OUT = ROOT / "out" / "cards"
PLAN = OUT / "plan.json"

# feeling: (moods, cover line, picture on the cover)
THEMES = {
    "yaad": (["yaad"], "Jab kisi ki yaad sone na de", "her"),
    "ishq": (["ishq"], "Jab dil kisi pe aa jaaye", "couple"),
    "dard": (["dard"], "Jab dil toote aur kisi ko bata na sako", "him"),
    "zindagi": (["zindagi", "ruhaniyat"], "Jab zindagi samajh na aaye", "none"),
    "intezaar": (["intezaar"], "Jab kisi ke jawaab ka intezaar ho", "her"),
    "naseehat": (["naseehat", "dosti"], "Jo baatein school mein nahi sikhaayi gayin", "none"),
    "husn": (["husn"], "Jab kisi ki tareef karni ho", "couple"),
    "tanhai": (["tanhai"], "Jab raat ko akele jaag rahe ho", "him"),
    "shokhi": (["shokhi"], "Jab ishq mein shararat bhi ho", "couple"),
    "umeed": (["umeed"], "Jab haar maanne ka mann kare", "none"),
}


def sets(items: list[dict]) -> list[dict]:
    """Every feeling cut into groups of 3-4 sher; the feelings take turns."""
    rows = []
    for order, (key, (moods, title, art)) in enumerate(THEMES.items()):
        mine = [i for i in items if i["mood"] in moods]
        count = max(1, round(len(mine) / 4))
        for g in range(count):
            group = mine[g::count][:4]
            if len(group) >= 3:
                rows.append((g, order, {"key": f"{key}-{g + 1}", "title": title, "art": art, "mood": moods[0],
                                        "ids": [i["id"] for i in group]}))
    return [r[2] for r in sorted(rows, key=lambda r: r[:2])]


def load() -> list[dict]:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else []


def choose(items: list[dict], done: list[dict]) -> dict:
    """The set not shown yet, else the one shown longest ago."""
    last = {d["key"]: n for n, d in enumerate(done)}
    return min(sets(items), key=lambda s: last.get(s["key"], -1))


def due(now: dt.datetime, done: list[dict], cfg: dict) -> tuple[bool, str]:
    c = cfg.get("cards", {})
    if not c.get("enabled"):
        return False, "cards are off"
    now = now.astimezone(gate.IST)
    if any(dt.datetime.fromisoformat(d["at"]).astimezone(gate.IST).date() == now.date() for d in done[-5:]):
        return False, "today's cards are already up"
    h, m = (int(x) for x in c.get("time_ist", "12:30").split(":"))
    start = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if now < start:
        return False, "too early"
    if now > start + dt.timedelta(hours=4):              # keep clear of the 6 PM Reel
        return False, "too late today"
    return True, "posting"


def caption(s: dict, items: dict, poets: dict, cfg: dict, n: int, platform: str) -> str:
    import shop
    from captions import MOOD_TAG
    lines = "\n\n".join(f"{k}. {items[i]['roman'][0]}\n{items[i]['roman'][1]}\n— {poets[items[i]['poet']]['en']}"
                        for k, i in enumerate(s["ids"], 1))
    tags = ["shayari", "urdupoetry", "hindishayari", MOOD_TAG.get(s["mood"], "zindagi"), cfg["brand_hashtag"]]
    choices = ", ".join(str(k) for k in range(1, len(s["ids"]))) + f" ya {len(s['ids'])}"
    return (f"{s['title']}, ye {len(s['ids'])} padhna 🤍\n\n{lines}\n\n"
            f"Kaunsa seedha dil pe laga? {choices} likhiye 👇\n"
            f"Aur us ek insaan ko bhej dijiye jise aaj iski zaroorat hai. 💌\n\n"
            + shop.line(cfg, platform, n) + " ".join("#" + t for t in dict.fromkeys(tags)))


def _slide(kind: str, s: dict, cfg: dict) -> str:
    from khat import CSS, INK, KHAT, _faces
    paper = {"her": "ash", "him": "ash", "couple": "rose"}.get(s["art"], "cream")
    figs = {"couple": [("her", 560, 215), ("him", 780, 215)], "her": [("her", 760, 240)], "him": [("him", 770, 225)]}.get(s["art"], [])
    n = len(s["ids"])
    if kind == "cover":
        body = (f'<div class="big">{html.escape(s["title"])}</div><div class="sub">{n} sher jo sab keh dete hain</div>'
                f'<div class="swipe">Swipe karo →</div>')
    else:
        choices = ", ".join(str(k) for k in range(1, n)) + f" ya {n}?"
        body = (f'<div class="sub">Kaunsa seedha dil pe laga?</div><div class="big">{choices}</div>'
                f'<div class="swipe">Us ek insaan ko bhejo jise aaj iski zaroorat hai</div>'
                f'<div class="handle2">Roz ek naya sher, shaam 6 baje<br><b>{html.escape(cfg["handle"])}</b></div>')
    pics = f'<img class="pic flowers" src="{(KHAT / "flowers.jpg").as_uri()}">'
    pics += "".join(f'<img class="pic fig" style="left:{x}px;width:{w}px;animation:none" src="{(KHAT / (f + ".jpg")).as_uri()}">' for f, x, w in figs)
    if not figs:
        pics += f'<img class="pic flowers2" src="{(KHAT / "flowers.jpg").as_uri()}">'
    v = {**INK, "W": "1080px", "H": "1350px", "T": "1s", "k": "1", "flw": "430px", "paper": f"url('{(KHAT / f'paper_{paper}_post.jpg').as_uri()}')"}
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{_faces()}:root{{{';'.join(f'--{k}:{x}' for k, x in v.items())}}}{CSS}
.t{{position:absolute;left:84px;top:330px;width:880px;font-family:'EBG',serif;color:var(--ink)}}
.big{{font-weight:600;font-size:104px;line-height:1.08;text-wrap:balance;margin:.12em 0}}
.sub{{font-weight:500;font-size:52px;color:var(--soft);line-height:1.25}}
.swipe{{font-style:italic;font-weight:500;font-size:52px;line-height:1.2;color:var(--accent);margin-top:.9em;max-width:{600 if figs else 860}px;text-wrap:balance}}
.handle2{{font-size:40px;line-height:1.35;color:var(--soft);margin-top:1.3em;max-width:560px}}
</style><script>window.__fit=()=>1</script></head><body><div class="stage"><div class="bg"></div>{pics}<div class="t">{body}</div></div></body></html>"""


def render(s: dict, data: dict, cfg: dict) -> list[str]:
    from playwright.sync_api import sync_playwright

    from khat import build_html
    from render import SEEK_JS, _open
    items = {i["id"]: i for i in data["items"]}
    OUT.mkdir(parents=True, exist_ok=True)
    pages = [(_slide("cover", s, cfg), 0)]
    for i in s["ids"]:
        page, tl = build_html(items[i], data["poets"][items[i]["poet"]], cfg, "post")
        pages.append((page, tl["sher_out"] - 0.05))
    pages.append((_slide("end", s, cfg), 0))
    names = []
    with sync_playwright() as pw:
        for k, (page, t) in enumerate(pages, 1):
            browser, pg = _open(pw, page, OUT / "page.html", 1080, 1350)
            pg.evaluate(SEEK_JS, t * 1000)
            names.append(f"{k}.jpg")
            (OUT / names[-1]).write_bytes(pg.screenshot(type="jpeg", quality=92))
            browser.close()
    (OUT / "page.html").unlink()
    return names


def publish(cfg: dict, data: dict):
    import publishers
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    s, names = plan["set"], plan["files"]
    items, done, now = {i["id"]: i for i in data["items"]}, load(), dt.datetime.now(dt.timezone.utc)
    row, failed = {"key": s["key"], "at": now.isoformat(timespec="seconds")}, []
    base = os.environ["CARD_BASE_URL"].rstrip("/")
    ai = bool(cfg.get("label_ai_art", True))
    if cfg["platforms"].get("instagram"):
        try:
            box = publishers.instagram_carousel_prepare([f"{base}/{n}" for n in names], caption(s, items, data["poets"], cfg, len(done), "instagram"),
                                                        ai_label=ai, collaborators=cfg.get("collaborators"))
            row["instagram"] = publishers.instagram_publish(box)
        except Exception as e:
            failed.append(f"instagram: {e}")
    if cfg["platforms"].get("facebook"):
        try:
            row["facebook"] = publishers.facebook_photos([OUT / n for n in names], caption(s, items, data["poets"], cfg, len(done), "facebook"))
        except Exception as e:
            failed.append(f"facebook: {e}")
    if "instagram" in row or "facebook" in row:          # nothing went up -> not saved, the next hour tries again
        STATE.write_text(json.dumps(done + [row], indent=1), encoding="utf-8")
    print(row)
    if failed:
        raise SystemExit("\n".join(failed))


def main():
    ap = argparse.ArgumentParser()
    for flag in ("gate", "render", "publish"):
        ap.add_argument(f"--{flag}", action="store_true")
    a = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "data/shayari.json").read_text(encoding="utf-8"))
    if a.gate:
        go, why = (True, "started by hand") if os.getenv("BY_HAND", "").lower() == "true" else due(dt.datetime.now(gate.IST), load(), cfg)
        print(f"go={go}: {why}")
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"go={'true' if go else 'false'}\n")
    if a.render:
        s = choose(data["items"], load())
        files = render(s, data, cfg)
        PLAN.write_text(json.dumps({"set": s, "files": files}), encoding="utf-8")
        print(s, files)
        print(caption(s, {i["id"]: i for i in data["items"]}, data["poets"], cfg, len(load()), "instagram"))
    if a.publish:
        publish(cfg, data)


if __name__ == "__main__":
    main()
