"""Builds the free website into site/. Standard library only, no build tools.

  python3 engine/website.py

site.yml runs this after every post and puts it on GitHub Pages (free), so
each evening's sher becomes a new page on Google by itself. Only shayari that have been
posted are on the site; the complete set is the book."""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlparse

import shop

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site"
e = html.escape
FONTS = {("Tiro", 400, "normal"): "tiro-devanagari-hindi-devanagari-400-normal", ("Mukta", 400, "normal"): "mukta-latin-400-normal",
         ("Mukta", 700, "normal"): "mukta-latin-700-normal", ("MuktaD", 400, "normal"): "mukta-devanagari-400-normal",
         ("Corm", 500, "italic"): "cormorant-garamond-latin-500-italic"}
MOODS = {"ishq": "Ishq", "husn": "Husn", "shokhi": "Shokhi", "intezaar": "Intezaar", "yaad": "Yaad", "tanhai": "Tanhai",
         "dard": "Dard", "zindagi": "Zindagi", "umeed": "Umeed", "naseehat": "Naseehat", "dosti": "Dosti",
         "ruhaniyat": "Ruhaniyat", "watan": "Watan", "adab": "Adab"}
CSS = "".join(f"@font-face{{font-family:{f};font-weight:{w};font-style:{s};src:url(/f/{n}.woff2);font-display:swap}}"
              for (f, w, s), n in FONTS.items()) + """
*{margin:0;padding:0;box-sizing:border-box}
:root{--night:#0f2a38;--ink:#16293a;--mute:#4f606e;--rose:#a3204c;--lamp:#ffd98d;--page:#f1f4f3;--rule:#c5d0d0}
body{font:400 1.0625rem/1.6 Mukta,MuktaD,system-ui,sans-serif;color:var(--ink);background:var(--page)}
a{color:var(--rose)}a:focus-visible{outline:3px solid var(--rose);outline-offset:3px}
.w{max-width:42rem;margin:0 auto;padding:0 1.25rem}
header{padding:1rem 0}header a{color:var(--ink);text-decoration:none;font:400 1.25rem Tiro,serif}
.hero{background:linear-gradient(180deg,rgba(9,28,39,.1) 25%,rgba(9,28,39,.94) 82%),url(/hero.jpg) 50% 12%/cover;color:#fdf3df;padding:17rem 0 2.5rem}
.hero h1{font:400 clamp(2.2rem,9vw,3.4rem)/1.25 Tiro,serif;color:var(--lamp)}.hero p{max-width:32rem;margin-top:.5rem}
.sher{padding:2.25rem 0}.sher .m{font:400 clamp(1.4rem,5.6vw,2rem)/1.5 Tiro,serif;text-wrap:balance}
.sher .m+.m{margin-top:.6rem;padding-left:1.25rem}
.ro{font:italic 500 1.3rem/1.4 Corm,serif;color:var(--mute);margin-top:1.25rem}
.by{margin-top:.6rem;font-weight:700}.by a{text-decoration:none}
h2{font:400 1.45rem/1.35 Tiro,serif;color:var(--rose);margin:2rem 0 .5rem}
dl{display:grid;grid-template-columns:auto 1fr;gap:.35rem 1rem}dt{font-weight:700}
.list a{display:block;padding:.8rem 0;border-bottom:1px solid var(--rule);color:inherit;text-decoration:none}
.list a:hover b{color:var(--rose)}.list b{font:400 1.15rem Tiro,serif;display:block}.list span{color:var(--mute);font-size:.95rem}
.book{background:var(--night);color:#fdf3df;padding:1.6rem 1.4rem;margin:2.5rem 0;border-radius:6px}
.book h2{color:var(--lamp);margin-top:0}
.btn{display:inline-block;background:var(--lamp);color:#2a1a05;font-weight:700;padding:.75rem 1.4rem;border-radius:4px;text-decoration:none;margin-top:1rem}
.btn:hover{background:#fff0c9}
footer{padding:2.5rem 0;color:var(--mute);font-size:.95rem}
"""


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("'", "")).strip("-")


def build(root: Path = ROOT, out: Path = OUT) -> int:
    data = json.loads((root / "data/shayari.json").read_text(encoding="utf-8"))
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8"))
    state = json.loads((root / "state/posted.json").read_text(encoding="utf-8"))
    base = cfg.get("site_url", "").rstrip("/")
    by_id = {i["id"]: i for i in data["items"]}
    ids = list(dict.fromkeys(p["id"] for p in reversed(state["posted"]) if p["id"] in by_id))
    items, poets = [by_id[i] for i in ids], data["poets"]
    url = {i["id"]: f"/sher/{slug(i['roman'][0])}/" for i in items}
    if out.exists():
        shutil.rmtree(out)
    (out / "f").mkdir(parents=True)
    for n in FONTS.values():
        shutil.copy(root / "assets/fonts" / f"{n}.woff2", out / "f")
    shutil.copy(root / "assets/art/mehfil-e-ishq.jpg", out / "hero.jpg")
    (out / "s.css").write_text(CSS, encoding="utf-8")
    paths = []

    s = cfg.get("shop", {})
    book = "" if not shop.active(cfg) else (
        f"<aside class='book'><h2>ग़ालिब से कबीर तक</h2><p>{s.get('count', 103)} sher aur dohe, aasaan matlab ke saath, mood ke hisaab se. "
        f"Saath mein {s.get('count', 103)} status cards. PDF turant phone par.</p>"
        f"<a class='btn' href='{e(shop._tagged(s['url'], 'website'))}'>Kitaab lijiye, {e(s.get('price', '₹99'))}</a></aside>")

    def page(path: str, title: str, desc: str, body: str, ld: dict | None = None):
        canon = f"<link rel='canonical' href='{base}{path}'><meta property='og:url' content='{base}{path}'><meta property='og:image' content='{base}/hero.jpg'>" if base else ""
        js = "<script type='application/ld+json'>" + json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c") + "</script>" if ld else ""
        f = out / path.strip("/") / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        head = "" if path == "/" else f"<header><div class='w'><a href='/'>{e(cfg['page_name_hi'])}</a></div></header>"
        f.write_text(f"<!doctype html><html lang='hi'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
                     f"<title>{e(title)}</title><meta name='description' content='{e(desc)}'><meta property='og:title' content='{e(title)}'>"
                     f"<meta property='og:description' content='{e(desc)}'>{canon}<link rel='stylesheet' href='/s.css'>{js}</head><body>{head}{body}"
                     f"<footer><div class='w'>{e(cfg['page_name'])}. Har shaam ek naya sher, Instagram par "
                     f"<a href='https://www.instagram.com/{e(cfg['handle'].lstrip('@'))}/'>{e(cfg['handle'])}</a>.</div></footer></body></html>", encoding="utf-8")
        paths.append(path)

    def row(i):
        return (f"<a href='{url[i['id']]}'><b>{e(i['hi'][0])}</b><span>{e(poets[i['poet']]['en'])}, {MOODS.get(i['mood'], i['mood'].title())}</span></a>")

    def verse(i, tag="p"):
        return (f"<{tag} class='m'>{e(i['hi'][0])}</{tag}><p class='m'>{e(i['hi'][1])}</p>"
                f"<p class='ro'>{e(i['roman'][0])}<br>{e(i['roman'][1])}</p>"
                f"<p class='by'><a href='/shayar/{i['poet']}/'>{e(poets[i['poet']]['en'])}</a></p><h2>मतलब</h2><p>{e(i['meaning'])}</p>")

    for i in items:
        po, kind = poets[i["poet"]], "Doha" if i.get("form") == "doha" else "Sher"
        gl = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}: {e(c)}</dd>" for a, b, c in i.get("glossary", []))
        same = [x for x in items if x is not i and (x["poet"] == i["poet"] or x["mood"] == i["mood"])][:5]
        page(url[i["id"]], f"{i['roman'][0]} | {po['en']} {kind}, meaning", f"{i['meaning']}"[:155],
             f"<main class='w'><article class='sher'>{verse(i, 'h1')}{'<h2>मुश्किल लफ़्ज़</h2><dl>' + gl + '</dl>' if gl else ''}</article>{book}"
             + (f"<h2>और पढ़िए</h2><div class='list'>{''.join(map(row, same))}</div>" if same else "") + "</main>",
             {"@context": "https://schema.org", "@type": "CreativeWork", "name": i["roman"][0], "inLanguage": "ur-Deva",
              "text": " / ".join(i["hi"]), "author": {"@type": "Person", "name": po["en"]}, "isAccessibleForFree": True})
    for key in dict.fromkeys(i["poet"] for i in items):
        po = poets[key]
        mine = [i for i in items if i["poet"] == key]
        page(f"/shayar/{key}/", f"{po['en']} shayari with meaning in Hinglish", f"{po['en']} ({po['years']}) ke mashhoor sher, aasaan matlab ke saath.",
             f"<main class='w'><h2 style='font-size:2rem'>{e(po['hi'])}</h2><p>{e(po['en'])}, {e(po['years'])}</p><div class='list'>{''.join(map(row, mine))}</div>{book}</main>")
    first = f"<article class='sher'>{verse(items[0])}<p style='margin-top:1rem'><a href='{url[items[0]['id']]}'>Mushkil lafz dekhiye</a></p></article>" if items else ""
    page("/", f"{cfg['page_name']}: shayari with meaning", "Ghalib, Mir, Kabir aur Rahim ke sher aur dohe, aasaan Hinglish matlab ke saath. Har shaam ek naya sher.",
         f"<div class='hero'><div class='w'><h1>{e(cfg['page_name_hi'])}</h1><p>Ghalib se Kabir tak. Har shaam ek sher, aasaan matlab ke saath.</p></div></div>"
         f"<main class='w'>{first}{book}<h2>अब तक के शेर</h2><div class='list'>{''.join(map(row, items))}</div></main>")
    if base:
        (out / "sitemap.xml").write_text("<?xml version='1.0' encoding='UTF-8'?><urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>"
                                         + "".join(f"<url><loc>{base}{p}</loc></url>" for p in paths) + "</urlset>")
    prefix = urlparse(base).path                          # e.g. /lafzon-ki-virasat on GitHub Pages
    if prefix:
        for f in [*out.rglob("*.html"), out / "s.css"]:
            t = f.read_text(encoding="utf-8")
            f.write_text(t.replace("href='/", f"href='{prefix}/").replace("url(/", f"url({prefix}/"), encoding="utf-8")
    (out / "robots.txt").write_text("User-agent: *\nAllow: /\n" + (f"Sitemap: {base}/sitemap.xml\n" if base else ""))
    return len(paths)


if __name__ == "__main__":
    print(f"site/ built: {build()} pages")
