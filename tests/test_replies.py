"""python3 tests/test_replies.py  (no network, nothing is sent)"""
import datetime as dt, io, json, os, sys, contextlib
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "engine"))
import hooks, replies, main
C = lambda t, poet="ghalib": replies.classify(t, poet)[0]
for t in ["❤️", "🔥🔥🔥", "Wah!", "waaah kya baat hai", "Kya baat", "Bahut khoob 👏", "beautiful lines", "वाह", "बहुत ख़ूब", "Ghalib 🔥 lajawab", "Superb ❤️❤️", "acha hai", "👍🏽"]:
    assert C(t) == "praise", t
for t in ["Book kaha milegi?", "kitaab ka link", "PDF chahiye", "किताब"]:
    assert C(t) == "book", t
for t, p in [("Kabir ke dohe bhi sunao", "kabir"), ("next Rahim please", "rahim"), ("Mir Dard ka sher bhi laao", "dard"), ("इक़बाल", "iqbal")]:
    assert replies.classify(t, "ghalib") == ("poet", p), t
hold = ["Iska matlab kya hai?", "acha nahi hai", "not good", "bakwas", "ye galat likha hai", "Maine paise diye, book nahi mili", "book hard copy mein hai?",
        "😭😭", "💔", "mann karta hai mar jaun", "main bahut akela hoon", "breakup ho gaya aaj", "@rahul dekh", "check www.x.com", "follow back", "collab?",
        "Jaun Elia ka bhi laao", "Gulzar sahab ka sher", "", "hmm", "Ghalib ne ye kab likha", "sad but beautiful", "wah " * 60, "nice copy", "🤡",
        "Beautiful, but the second line is wrong", "मुझे मदद चाहिए", "kitaab ke paise wapas karo", "🙏😢", "love you baby hot"]
for t in hold:
    assert C(t) == "hold", (t, replies.classify(t))
now = dt.datetime(2026, 12, 23, 14, tzinfo=dt.timezone.utc); T = lambda h: (now - dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%S+0000")
P = [{"id": "ghalib-001", "poet": "ghalib", "instagram": "M1", "at": "2026-12-22T12:30:00+00:00"}, {"id": "mir-001", "poet": "mir", "instagram": "OLD", "at": "2026-11-22T12:30:00+00:00"}, {"id": "x", "poet": "mir", "at": "2026-12-22"}]
data = [dict(id="1", username="a", text="❤️", timestamp=T(5)), dict(id="2", username="a", text="wah", timestamp=T(4)), dict(id="3", username="b", text="wah", timestamp=T(4), replies={"data": [{"username": "me", "text": "x"}]}),
        dict(id="4", username="b", text="nice", timestamp=T(1)), dict(id="5", username="me", text="wah", timestamp=T(1)), dict(id="6", username="c", text="nice", timestamp=T(100)),
        dict(id="7", username="d", text="matlab?", timestamp=T(2)), dict(id="8", username="e", text="Kabir bhi", timestamp=T(2)), dict(id="9", username="f", text="🔥", timestamp=T(2), hidden=True), dict(id="10", username="g", text="🔥", timestamp=T(2)),
        dict(id="11", username="h", text="Tulsi bhi", timestamp=T(1))]
F = lambda m: data if m == "M1" else (_ for _ in ()).throw(AssertionError("old post read"))
todo, waiting = replies.plan(P[::-1], "me", now, F, {"kabir"})
assert [j["id"] for j in todo] == ["1", "8", "10"] and waiting == 2, (todo, waiting)     # one per person, none to self/old/hidden, no promise for a used-up poet
assert todo[0]["text"] != todo[2]["text"]
assert replies.requested_poets(P[:1], "me", now, F) == ["kabir", "tulsi"]
D = main.load()[0]; S = {"posted": [{"id": "ghalib-001", "poet": "ghalib", "mood": "ishq"}]}
assert main.pick_next(D, S, 1, {}, ["kabir"])[0]["poet"] == "kabir" and main.pick_next(D, S, 1, {})
assert main.pick_next(D, S, 1, {}, ["ghalib"])[0]["poet"] != "ghalib"                    # never the same poet two days running
# a full run: posts replies, logs nothing personal, survives missing permission
os.environ.update(META_PAGE_TOKEN="SECRET", IG_USER_ID="1"); sent = []
class A:
    def __init__(s, d, c=200): s.d, s.status_code = d, c
    def json(s): return s.d
fresh = dt.datetime.now(dt.timezone.utc); stamp = fresh.strftime("%Y-%m-%dT%H:%M:%S+0000")
real = json.loads((R / "state/posted.json").read_text())["posted"]; live = [p for p in real if p.get("instagram") and (fresh - dt.datetime.fromisoformat(p["at"])).days < 14]
def get(u, params=None, timeout=0):
    if u.endswith("/comments"): return A({"data": [dict(id="c" + u[-20:-9], username="privateperson", text="wah secretwords", timestamp=stamp)]})
    return A({"username": "me"})
replies.requests.get = get; replies.requests.post = lambda u, data=None, timeout=0: sent.append((u, data["message"])) or A({"id": "1"}); replies.time.sleep = lambda s: 0
out = io.StringIO()
with contextlib.redirect_stdout(out): sys.argv = ["x"]; replies.main()
assert len(sent) == len(live) and "privateperson" not in out.getvalue() and "secretwords" not in out.getvalue() and "SECRET" not in out.getvalue(), out.getvalue()
replies.requests.get = lambda *a, **k: A({"error": {"code": 10, "message": "SECRET"}}, 400); out = io.StringIO()
with contextlib.redirect_stdout(out): replies.main()
assert "needs instagram_manage_comments" in out.getvalue() and "SECRET" not in out.getvalue()
moods = {i["mood"] for i in D["items"]}; assert moods <= set(hooks.OPEN) and moods <= set(hooks.CLOSE)
assert all(len(v) <= 300 for vs in replies.REPLIES.values() for v in vs) and all(5 <= len(v) <= 6 for v in replies.REPLIES.values())
for scopes, want in ((["instagram_basic"], "Nothing was sent"), (["instagram_manage_comments"], "answered")):
    sent.clear(); out = io.StringIO()
    replies.requests.get = lambda u, params=None, timeout=0, sc=scopes: A({"data": {"scopes": sc}}) if "debug_token" in u else get(u)
    with contextlib.redirect_stdout(out): replies.main()
    assert want in out.getvalue() and bool(sent) == (scopes[0] != "instagram_basic"), out.getvalue()
print("replies: all checks passed")
