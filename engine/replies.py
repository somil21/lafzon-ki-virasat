"""Answers comments on the page's own Instagram Reels.

It only thanks people, points to the book, and notes poet requests. Everything else
(questions, complaints, abuse, sad or personal messages, tags, links, anything unclear)
is left for Somil. One reply per person per post, never on other people's posts.

The repo and its run logs are public, so no comment text or username is ever printed or
saved. What has been answered is read back from Instagram itself, so nothing is stored.

Needs instagram_manage_comments on the Meta token. Without it, the run says so and stops."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
import time

import requests

from publishers import GRAPH
from templates import ROOT

MAX_PER_RUN = 15
POST_DAYS, COMMENT_DAYS = 14, 3

REPLIES = {
    "praise": ["Shukriya 🌙 Kaunsa lafz sabse zyada pasand aaya?", "Bahut shukriya ✨ Aapka pasandida shayar kaun hai?",
               "Shukriya, dil khush kar diya 🌙", "Meherbani 🙏 Kal shaam 6 baje ek aur sher aayega.",
               "Shukriya ❤️ Ye sher aap kise bhejenge?", "Aapka shukriya ✨ Aise hi saath bane rahiye."],
    "book": ["Poori kitaab ka link bio mein hai 📚", "Ji, link bio mein hai 📚 103 sher, matlab ke saath.",
             "Kitaab bio waale link par mil jaayegi 📚", "Bio mein link hai 📚 PDF ke saath 103 status cards bhi hain.",
             "Link bio mein rakha hai 📚 Shukriya poochhne ke liye."],
    "poet": ["Note kar liya, unka sher jald aayega ✨", "Zaroor ✨ Unka ek sher jald laate hain.",
             "Achhi pasand 🌙 Unka sher jald aayega.", "Farmaish note kar li ✨ Jald aayega.",
             "Ji bilkul, unki baari jald aayegi 🌙"],
}

# only the poets in our library: a promise about anyone else couldn't be kept
POETS = {
    "ghalib": r"ghalib|galib|ग़ालिब|गालिब", "mir": r"\bmeer\b|\bmir taqi|मीर", "dagh": r"daagh?\b|dagh|दाग़|दाग",
    "momin": r"momin|मोमिन", "zauq": r"zauq|zauk|ज़ौक़|जौक", "zafar": r"\bzafar\b|ज़फ़र|जफर", "amir": r"ameer minai|amir minai|मीनाई",
    "akbar": r"akbar allahabadi|अकबर इलाहाबादी", "nazeer": r"nazeer|nazir akbarabadi|नज़ीर", "iqbal": r"iqbal|इक़बाल|इकबाल",
    "kabir": r"kabir|kabeer|कबीर", "rahim": r"rahim|raheem|रहीम", "dard": r"khwaja mir dard|mir dard|मीर दर्द", "tulsi": r"tulsi|तुलसी",
}
BAD = re.compile(  # complaints, abuse, money trouble, and anything that could be a person in pain
    r"\b(nahi|nahin|nhi|nai|mat|not|no|never|don'?t|isn'?t|wrong|galat|ghalat|bakwas|bekar|bekaar|ganda|worst|bad|boring|cringe|fake|"
    r"copy|chor|chori|fraud|scam|spam|report|refund|return|paise|paisa|paid|payment|problem|issue|error|help|madad|"
    r"suicide|marna|mar ?ja\w*|maut|jeena|die|dying|kill|death|akela|akeli|alone|depress\w*|cry\w*|rona|ro ?raha|ro ?rahi|"
    r"breakup|tut|toot\w*|toota|broken|hurt|miss|sorry|dard|sad|pain|chutiy\w*|bc|mc|bsdk|madarc\w*|behenc\w*|harami|kutt\w*|"
    r"sex\w*|hot|sexy|nude\w*|pagal|idiot|stupid|hate|muslim|hindu|pakistan\w*|modi|bjp|congress)\b"
    r"|नहीं|नही|मत |गलत|ग़लत|बकवास|बेकार|मरना|मर जा|मौत|अकेल|दर्द|रोना|मदद|पैसे|धोखा|चोर|😭|😢|💔|🥺|😞|😔|😡|🤬|🤮|👎|🖕|😒|🙄|🤡|💩", re.I)
BOOK = re.compile(r"\b(book|kitaa?b|pdf|ebook|e-book)\b|किताब", re.I)
ASKS = re.compile(r"\?|؟|\b(kya|kyu|kyun|kyon|kaun|kon|kaise|kab|kaha|kahan|kitna|kitne|kisne|kiska|who|what|why|when|where|how|which|"
                  r"meaning|matlab|collab\w*|promot\w*|dm|follow ?back|check)\b|क्या|कौन|कैसे|कब|कहाँ|मतलब|क्यों", re.I)
WANTS = re.compile(r"\b(next|agla|agli|please|pls|plz|bhi|laao|lao|laiye|sunao|sunaiye|post|chahiye|request|farmaish|ka sher|ke sher|ki shayari)\b"
                   r"|अगला|सुनाओ|चाहिए|भी", re.I)
PRAISE = re.compile(r"\b(w+a+h+|waa+h+|nice|beautiful|superb?|great|amazing|awesome|lovely|love|loved|best|perfect|classic|fab\w*|wow|"
                    r"shandaar|shaandar|lajawab|lajawaab|khoobsurat|khubsurat|bahut khoob|bohot khoob|bahut khub|umda|behtareen|behatareen|"
                    r"zabardast|badhiya|badiya|acch?a|achh?a|achh?i|mast|dil chhu|dil ko chhu|kamaal|kya baat(?: hai)?|irshad|mashallah|subhanallah)\b"
                    r"|वाह|बहुत ख़ूब|बहुत खूब|शानदार|लाजवाब|ख़ूबसूरत|खूबसूरत|बेहतरीन|क्या बात|उम्दा|कमाल|सुंदर|बढ़िया", re.I)
HAPPY = set("❤🧡💛💚💙💜🤍🖤💖💕💞💓💗💝🔥👏👌🙌😍🥰😘🤩💯✨🌙⭐🌟🌹🌸🌺💐🙏👍😊☺🫶🎉💫")
IGNORABLE = re.compile("[\\s\ufe0f\u200d\U0001F3FB-\U0001F3FF.!,~]")


def classify(text: str, post_poet: str | None = None) -> tuple[str, str | None]:
    """('praise'|'book'|'poet'|'hold', requested poet). When unsure, always 'hold'."""
    t = (text or "").strip()
    if not t or len(t) > 140 or "@" in t or re.search(r"https?:|www\.|\.com|wa\.me", t, re.I):
        return "hold", None
    named = [k for k, rx in POETS.items() if re.search(rx, t, re.I)]
    if "dard" in named:                                 # the poet Dard, not the feeling
        named = ["dard"]
        checked = re.sub(POETS["dard"], " ", t, flags=re.I)
    else:
        checked = t
    if BAD.search(checked):
        return "hold", None
    if BOOK.search(t):
        return ("hold" if re.search(r"hard ?copy|print|paper ?back|deliver|free|muft|download|open", t, re.I) else "book"), None
    other = [k for k in named if k != post_poet]
    asked = ASKS.search(re.sub(r"kya baat(?: hai)?|क्या बात(?: है)?", " ", t, flags=re.I))
    if asked:
        return "hold", None
    if len(other) == 1 and (WANTS.search(t) or len(t.split()) <= 3):
        return "poet", other[0]
    bare = IGNORABLE.sub("", t)
    if bare and all(ch in HAPPY for ch in bare):
        return "praise", None
    if PRAISE.search(t):
        return "praise", None
    return "hold", None


# used while config.json says shop.bio_link is false
BOOK_ADDRESS = ["Poori kitaab yahan hai: {short} 📚", "Ji, {short} par mil jaayegi 📚 103 sher, matlab ke saath.",
                "Kitaab {short} par hai 📚", "{short} par dekhiye 📚 PDF ke saath 103 status cards bhi hain.",
                "Yahan rakhi hai: {short} 📚 Shukriya poochhne ke liye."]


def use_shop(shop: dict):
    if not shop.get("bio_link") and shop.get("short"):
        REPLIES["book"] = [t.format(short=shop["short"]) for t in BOOK_ADDRESS]


def choose(kind: str, comment_id: str, used: set[str]) -> str:
    """A different wording for each person while there are unused ones on this post."""
    options = [r for r in REPLIES[kind] if r not in used] or REPLIES[kind]
    return options[int(hashlib.md5(comment_id.encode()).hexdigest()[:8], 16) % len(options)]


class NoPermission(RuntimeError):
    pass


def _get(path: str, **params) -> dict:
    r = requests.get(f"{GRAPH}/{path}", params={**params, "access_token": os.environ["META_PAGE_TOKEN"]}, timeout=60)
    data = r.json()
    if "error" in data:
        code = data["error"].get("code")
        if code in (10, 190, 200, 3):
            raise NoPermission(f"Meta error {code}")
        raise RuntimeError(f"Meta error {code}")          # never print the message: logs are public
    return data


def _comments(media: str) -> list[dict]:
    out, after = [], None
    for _ in range(6):
        extra = {"after": after} if after else {}
        d = _get(f"{media}/comments", fields="id,text,username,timestamp,hidden,replies.limit(50){username,text}", limit=50, **extra)
        out += d.get("data", [])
        after = d.get("paging", {}).get("cursors", {}).get("after")
        if not after or not d.get("paging", {}).get("next"):
            break
    return out


def _age_days(stamp: str, now: dt.datetime) -> float:
    return (now - dt.datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", stamp.replace("Z", "+00:00")))).total_seconds() / 86400


def plan(posted: list[dict], me: str, now: dt.datetime, fetch=None, available: set[str] | None = None) -> tuple[list[dict], int]:
    """What to answer now, and how many recent comments are waiting for a human.
    available = poets who still have an unposted sher, so a promise is only made if it can be kept."""
    fetch = fetch or _comments
    todo, waiting = [], 0
    for p in reversed(posted[-POST_DAYS * 2:]):
        if not p.get("instagram") or not p.get("at") or _age_days(p["at"], now) > POST_DAYS:
            continue
        comments = fetch(p["instagram"])
        mine = lambda c: [r for r in c.get("replies", {}).get("data", []) if r.get("username") == me]
        answered = {c.get("username") for c in comments if mine(c)}
        used = {r.get("text", "") for c in comments for r in mine(c)}
        for c in sorted(comments, key=lambda c: c["timestamp"]):
            who = c.get("username")
            if not who or who == me or who in answered or c.get("hidden") or _age_days(c["timestamp"], now) > COMMENT_DAYS:
                continue
            kind, poet = classify(c.get("text", ""), p.get("poet"))
            if kind == "hold" or (kind == "poet" and available is not None and poet not in available):
                waiting += 1
                continue
            text = choose(kind, c["id"], used)
            used.add(text)
            answered.add(who)
            todo.append({"id": c["id"], "kind": kind, "poet": poet, "text": text})
    return todo, waiting


def requested_poets(posted: list[dict], me: str, now: dt.datetime, fetch=None) -> list[str]:
    """Poets people asked for since the last few posts, so 'jald aayega' comes true."""
    fetch = fetch or _comments
    want: list[str] = []
    for p in posted[-7:]:
        if not p.get("instagram"):
            continue
        for c in fetch(p["instagram"]):
            if c.get("username") == me:
                continue
            kind, poet = classify(c.get("text", ""), p.get("poet"))
            done = any(q["poet"] == poet and q.get("at", "") > c["timestamp"] for q in posted)
            if kind == "poet" and poet not in want and not done:
                want.append(poet)
    return want


def my_name() -> str:
    return _get(os.environ["IG_USER_ID"], fields="username")["username"]


def permission() -> str:
    """'yes', 'no', or 'unknown' if Meta won't say. Without it Instagram can answer with an empty list, not an error."""
    try:
        d = _get("debug_token", input_token=os.environ["META_PAGE_TOKEN"])["data"]
        return "yes" if "instagram_manage_comments" in d["scopes"] else "no"
    except Exception:
        return "unknown"


def key_check() -> str:
    """Dry runs only: is the saved key the Page's own key, with everything daily posting needs? Prints no ids and no key."""
    need = {"pages_manage_posts", "pages_read_engagement", "instagram_basic", "instagram_content_publish"}
    try:
        d = _get("debug_token", input_token=os.environ["META_PAGE_TOKEN"])["data"]
        page = os.getenv("FB_PAGE_ID", "").strip()
        kind = str(d.get("type", "unknown")).lower()
        right = "yes" if page and str(d.get("profile_id")) == page else "no"
        return (f"key type: {kind} | right page: {right} | posting permissions: "
                f"{'yes' if need <= set(d['scopes']) else 'no'} | expires: {'no' if d.get('expires_at') == 0 else 'yes'}")
    except Exception:
        return "key type: could not check"


def shown_count(posted: list[dict], now: dt.datetime) -> int | None:
    """Comments Instagram itself counts on the same posts (replies included)."""
    try:
        return sum(_get(p["instagram"], fields="comments_count").get("comments_count", 0) for p in posted[-POST_DAYS * 2:]
                   if p.get("instagram") and p.get("at") and _age_days(p["at"], now) <= POST_DAYS)
    except Exception:
        return None


def main():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    if not cfg.get("auto_reply", {}).get("instagram"):
        return print("auto replies are off in config.json")
    use_shop(cfg.get("shop", {}))
    posted = json.loads((ROOT / "state" / "posted.json").read_text(encoding="utf-8"))["posted"]
    done = {p["id"] for p in posted}
    library = json.loads((ROOT / "data" / "shayari.json").read_text(encoding="utf-8"))["items"]
    available = {i["poet"] for i in library if i["id"] not in done}
    dry = "--dry-run" in sys.argv or os.getenv("DRY_RUN", "").lower() == "true"
    allowed = permission()
    now = dt.datetime.now(dt.timezone.utc)
    if dry:
        print(key_check())
        print(f"comment permission: {allowed} | comments on recent posts: {shown_count(posted, now)}")
    try:
        if allowed == "no":
            raise NoPermission("permission not on the token")
        todo, waiting = plan(posted, my_name(), now, available=available)
    except NoPermission as e:
        return print(f"Can't read comments yet ({e}): the Meta token needs instagram_manage_comments. Nothing was sent.")
    counts: dict[str, int] = {}
    for job in todo[:MAX_PER_RUN]:
        if not dry:
            r = requests.post(f"{GRAPH}/{job['id']}/replies",
                              data={"message": job["text"], "access_token": os.environ["META_PAGE_TOKEN"]}, timeout=60)
            if r.status_code >= 400:                       # rate limit or a deleted comment: stop, try again next hour
                print(f"Instagram refused a reply ({r.status_code}), stopping for now")
                break
            time.sleep(4)
        counts[job["kind"]] = counts.get(job["kind"], 0) + 1
    print(f"{'would answer' if dry else 'answered'}: {counts or 'none'} | left for you: {waiting}")


if __name__ == "__main__":
    main()
