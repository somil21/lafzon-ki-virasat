"""python3 tests/test_money.py  (no network, nothing is posted)"""
import datetime as dt, json, sys, os, tempfile, shutil
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "engine"))
import gate, shop, captions, growth, website, main

I = gate.IST; at = lambda d, h, m=0: dt.datetime(2026, 12, d, h, m, tzinfo=I)
post = lambda t: {"id": "x", "at": t.astimezone(dt.timezone.utc).isoformat(timespec="seconds")}
assert gate.decide(at(22, 9), [])[0] is False                      # morning: too early
assert gate.decide(at(22, 12, 29), [])[0] is False
assert gate.decide(at(22, 12, 30), [])[0] is True                  # 5.5 h window for GitHub's own late starts
assert gate.decide(at(23, 12, 49), [post(at(22, 18))])[0] is True  # 23 Dec: the only start of the day came at 12:49 PM
assert gate.decide(at(22, 15, 59), [], early=gate.CLOCK_EARLY_HOURS)[0] is False
assert gate.decide(at(22, 16), [], early=gate.CLOCK_EARLY_HOURS)[0] is True
for first in range(60):                                            # hourly clock, any minute: one post, on time
    done = []
    for k in range(48):
        t = at(22, 5) + dt.timedelta(minutes=first + 62 * k)
        if gate.decide(t, done, early=gate.CLOCK_EARLY_HOURS)[0]: done.append(post(max(t + dt.timedelta(minutes=4), dt.datetime.combine(gate.posting_day(t), dt.time(18), I))))
    assert [dt.datetime.fromisoformat(p["at"]).astimezone(I).strftime("%d %H:%M") for p in done] == ["22 18:00", "23 18:00"], (first, done)
assert gate.decide(at(22, 21), [])[0] is True                      # late start still posts
assert gate.decide(at(22, 21), [post(at(22, 18))])[0] is False     # never twice
assert gate.decide(at(23, 1, 30), [post(at(22, 18))])[0] is False  # after midnight = same evening
assert gate.decide(at(23, 1, 30), [])[0] is True                   # missed evening is rescued
assert gate.decide(at(22, 16), [post(at(22, 1, 58))])[0] is True   # last night's 1:58 AM post doesn't block today
# a full day of hourly triggers, each 4-9 h late -> exactly one post, every day for 60 days
import random
random.seed(4); missed = late = 0
for day in range(60):
    base = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=day); posted = []; free = base
    for t in sorted(base + dt.timedelta(hours=h, minutes=17) + dt.timedelta(hours=random.uniform(4, 9)) for h in range(1, 15)):
        t = max(t, free)
        if gate.posting_day(t) != gate.posting_day(base + dt.timedelta(hours=12)): continue
        if gate.decide(t, posted)[0]:
            target = dt.datetime.combine(gate.posting_day(t), dt.time(18), I); live = max(t + dt.timedelta(minutes=4), target)
            posted.append(post(live)); free = live
            late += live > target + dt.timedelta(minutes=5)
    assert len(posted) <= 1; missed += not posted
print(f"60 simulated days with GitHub 4-9 h late: missed {missed}, late {late}")
assert missed == 0 and late == 0

data = json.loads((R / "data/shayari.json").read_text()); cfg = json.loads((R / "config.json").read_text())
off = {**cfg, "shop": {**cfg["shop"], "url": ""}}; on = {**cfg, "shop": {**cfg["shop"], "url": "https://topmate.io/test/1", "bio_link": True}}
typed = {**on, "shop": {**on["shop"], "bio_link": False}}
for it in data["items"]:
    a = captions.build(it, data["poets"][it["poet"]], off, 1)
    assert "📚" not in a["instagram"] + a["facebook"] + a["youtube_description"]
    for n in range(3):
        b = captions.build(it, data["poets"][it["poet"]], on, n)
        assert len(b["instagram"]) <= 2200 and "Link bio mein" in b["instagram"] and "http" not in b["instagram"]
        assert "https://topmate.io/test/1?utm_source=facebook" in b["facebook"] and len(b["youtube_title"]) <= 100
        t = captions.build(it, data["poets"][it["poet"]], typed, n)
        assert "topmate.io/lafzonkivirasat" in t["instagram"] and "bio mein" not in t["instagram"].lower() and len(t["instagram"]) <= 2200
        assert "bio" not in shop.video_cta(typed, n).lower()
assert [shop.video_cta(on, n) for n in range(3)].count("Poori kitaab • Link bio mein") == 1
assert shop.video_cta(off, 2) == cfg["cta_on_video"]
import replies
replies.use_shop(typed["shop"])
assert len(set(replies.REPLIES["book"])) == 5 and all("topmate.io/lafzonkivirasat" in r and "bio" not in r.lower() for r in replies.REPLIES["book"])

# growth: normal answer, then API refusing everything
class R1:
    status_code = 200
    def json(self): return {"followers_count": 41}
os.environ.update(META_PAGE_TOKEN="t", IG_USER_ID="1", FB_PAGE_ID="2")
tmp = Path(tempfile.mkdtemp()); growth.FILE = tmp / "g.json"
growth.requests.get = lambda *a, **k: R1(); growth.fetch_stats = lambda *a: {"reach": 100, "saved": 3, "shares": 2}
row = growth.record([{"instagram": "9"}, {"instagram": "8"}], log=lambda *_: 0)
assert row["ig_followers"] == 41 and row["last_reels"] == {"count": 2, "reach": 200, "saved": 6, "shares": 4}
R1.status_code = 400; growth.fetch_stats = lambda *a: None
assert "ig_followers" not in growth.record([{"instagram": "9"}], log=lambda *_: 0) and len(json.loads(growth.FILE.read_text())) == 1

n = website.build(R, tmp / "site"); assert n >= 5
import re
for f in (tmp / "site").rglob("*.html"):
    for h in re.findall(r"href='(/[^']*)'", f.read_text()):
        h = h.removeprefix(website.urlparse(cfg.get("site_url", "")).path); t = tmp / "site" / h.strip("/"); assert t.is_file() or (t / "index.html").is_file(), (f, h)

# lunchtime cards: once a day, inside the window, every feeling before any repeat
import cards
on2 = {**cfg, "cards": {"enabled": True, "time_ist": "12:30"}}
assert [cards.due(at(28, h, 45), [], on2)[0] for h in (11, 12, 13, 16, 17)] == [False, True, True, False, False]
assert not cards.due(at(28, 13, 45), [post(at(28, 12, 40)) | {"key": "x"}], on2)[0]
assert cards.due(at(29, 12, 40), [post(at(28, 12, 40)) | {"key": "x"}], on2)[0]
done = []; allsets = cards.sets(data["items"]); byid = {i["id"]: i for i in data["items"]}
for _ in range(len(allsets) + 1): done.append(cards.choose(data["items"], done))
assert len({d["key"] for d in done[:-1]}) == len(allsets) and done[-1]["key"] == done[0]["key"]
for n, s2 in enumerate(allsets):
    assert 3 <= len(s2["ids"]) <= 4 and len(cards.caption(s2, byid, data["poets"], cfg, n, "instagram")) <= 2200
# Reels: short; a refused song must never stop the post
import khat, publishers, songs
for it in data["items"]:
    assert 7 <= khat.timeline(it)["end"] <= 8.5 and khat.timeline(it)["cta"] < khat.timeline(it)["end"] - 2 and songs.pick(it, cfg)
tried = []
def fake(video, params, what, log=print):
    tried.append(params)
    if "audio_configuration" in params: raise publishers.PublishError("no")
    return "ok"
publishers._ig_container = fake
assert publishers.instagram_prepare(None, "c", 1, log=lambda *_: 0, audio_name="a", song="1", collaborators=["x"]) == "ok"
assert len(tried) == 2 and "audio_name" not in tried[0] and tried[1]["audio_name"] == "a" and "collaborators" not in tried[1]
print(len(allsets), "card sets"); shutil.rmtree(tmp); print("all checks passed")
