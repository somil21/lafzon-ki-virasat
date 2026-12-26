"""Captions, hashtags and YouTube titles. Every caption carries the poet credit,
the meaning and the word glossary — the added value that keeps the page original."""
from __future__ import annotations

import datetime as dt
import hashlib
import random

import shop

HOOKS = {
    "ishq": ["{age} saal purana sher — aur mohabbat aaj bhi yahi kehti hai", "Ishq ko isse behtar kisi ne nahi samjhaya",
             "Jinhe kabhi mohabbat hui hai, woh is sher pe ruk jaayenge"],
    "husn": ["Khoobsurti ki tareef {age} saal pehle aise hoti thi", "Ek misra, aur poori tasveer ban jaati hai"],
    "shokhi": ["{age} saal pehle bhi shayar itne hi shararati the", "Is sher pe muskuraaye bina scroll nahi kar paaoge"],
    "dard": ["Kuchh dard sirf shayari samajhti hai", "{age} saal baad bhi ye dard utna hi taaza hai",
             "Agar aaj dil bhaari hai, to ye sher aapke liye hai"],
    "tanhai": ["Tanhai ko isse khoobsurat lafz kisi ne nahi diye", "Raat ke is pehar ka sher"],
    "intezaar": ["Intezaar karne waalon ke naam", "{age} saal pehle bhi log aise hi intezaar karte the"],
    "yaad": ["Kuchh yaadein kabhi purani nahi hoti", "Jo chala gaya, uske naam ek sher"],
    "zindagi": ["Zindagi ka poora falsafa, sirf do misron mein", "{age} saal purani baat, aaj bhi utni hi sach",
                "Isse chhota aur isse gehra zindagi ka sabak nahi milega"],
    "naseehat": ["{age} saal purani seekh, jo aaj sabse zyada zaroori hai", "Ek line jo aapka din badal sakti hai"],
    "adab": ["Urdu adab ki shaan", "Shayar jab shayari ki baat kare"],
    "umeed": ["Jab sab mushkil lage, ye padhna", "Haar maanne se pehle ye sher yaad rakhna"],
    "ruhaniyat": ["Ek sher jo sochne pe majboor kar de", "Khuda, insaan aur zindagi — do misron mein"],
    "watan": ["Watan ke naam ek sher", "Ye baat har Hindustani ko yaad honi chahiye"],
    "dosti": ["Dosti ki asli pehchaan", "Is sher ko us dost ko bhejo jo hamesha saath raha"],
}

QUESTIONS = {
    "ishq": "Aapke hisaab se ishq aag hai ya dawa? Comment mein likhiye.",
    "husn": "Is sher ka kaunsa lafz sabse khoobsurat laga?",
    "shokhi": "Is sher pe aapki pehli reaction kya thi? 😄",
    "dard": "Kaunsa lafz seedha dil pe laga?",
    "tanhai": "Aap tanhai mein kya padhna pasand karte hain?",
    "intezaar": "Kabhi aisa intezaar kiya hai? Bas haan ya na likhiye.",
    "yaad": "Ye sher padh ke kiski yaad aayi? (naam mat likhna 🙂)",
    "zindagi": "Zindagi ke baare mein aapka pasandida sher kaunsa hai?",
    "naseehat": "Aaj ke daur mein ye seekh kitni zaroori hai — 1 se 10?",
    "adab": "Aapka pasandida shayar kaun hai? Agla sher unka laayenge.",
    "umeed": "Mushkil waqt mein aap khud ko kya kehte hain?",
    "ruhaniyat": "Is sher ka aapke liye kya matlab hai?",
    "watan": "Hindustan ki kaunsi baat aapko sabse pyaari hai?",
    "dosti": "Us dost ko tag kariye jo naseehat nahi, saath deta hai.",
}

MOOD_TAG = {
    "ishq": "ishq", "husn": "romanticshayari", "shokhi": "urdushayari", "dard": "sadshayari", "tanhai": "tanhai",
    "intezaar": "intezaar", "yaad": "yaadein", "zindagi": "zindagi", "naseehat": "lifelessons", "adab": "urduadab",
    "umeed": "umeed", "ruhaniyat": "sufi", "watan": "hindustan", "dosti": "dosti",
}


def _age(poet: dict) -> str:
    years = dt.date.today().year - int(poet["died"])
    return f"{years // 10 * 10}+" if years > 100 else f"{years}"


def hashtags(item: dict, poet: dict, cfg: dict) -> list[str]:
    if item.get("form") == "doha":
        tags = ["dohe", poet["tag"], "hindipoetry", MOOD_TAG.get(item["mood"], "zindagi"), cfg["brand_hashtag"]]
    else:
        tags = ["shayari", poet["tag"], "urdupoetry", MOOD_TAG.get(item["mood"], "zindagi"), cfg["brand_hashtag"]]
    seen, out = set(), []
    for t in tags:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out[:5]                       # Instagram allows max 5 hashtags per post


HINDI_POETS = {"kabir", "rahim", "tulsi"}
# the name people actually say
CALLED = {"ghalib": "Ghalib", "mir": "Mir", "dagh": "Daagh", "momin": "Momin", "zauq": "Zauq", "zafar": "Zafar",
          "amir": "Ameer Minai", "akbar": "Akbar Allahabadi", "nazeer": "Nazeer", "iqbal": "Iqbal", "kabir": "Kabir",
          "rahim": "Rahim", "dard": "Mir Dard", "tulsi": "Tulsidas"}

# comment prompts made for the "English vs Urdu" format: people love to pick a side
VERSUS = [
    "English ya {lang} — kaunsa version dil ko laga? Bas 1 ya 2 likhiye 👇",
    "Aap kaunsa bolte: English wala ya {lang} wala? Comment mein batao 👇",
    "Ek lafz mein batao, ye {kind} padh ke kya mehsoos hua? 👇",
]


def build(item: dict, poet: dict, cfg: dict, n: int = 0) -> dict:
    rnd = random.Random(int(hashlib.md5(item.get("seed", item["id"]).encode()).hexdigest()[:8], 16))
    gloss = " · ".join(f"{g[1]} = {g[2]}" for g in item.get("glossary", []))
    kind = "Doha" if item.get("form") == "doha" else "Sher"
    lang = "Hindi" if item["poet"] in HINDI_POETS else "Urdu"
    tags = hashtags(item, poet, cfg)
    if item.get("en"):                                   # the "In English we say… But in Urdu…" format
        name = CALLED[item["poet"]] if item["poet"] in CALLED else poet["en"]
        heart = " 🤍" if item["mood"] in ("ishq", "husn", "yaad", "intezaar") else ""
        opener = f"In English we say: “{item['en']}”{heart}\nBut in {lang}, {name} said it like this 👇"
        ask = rnd.choice(VERSUS + [QUESTIONS.get(item["mood"], QUESTIONS["zindagi"])]).format(lang=lang, kind=kind.lower())
    else:
        opener = rnd.choice(HOOKS.get(item["mood"], HOOKS["zindagi"])).format(age=_age(poet))
        ask = QUESTIONS.get(item["mood"], QUESTIONS["zindagi"])
    body = (
        f"{opener}\n\n"
        f"{item['roman'][0]}\n{item['roman'][1]}\n\n"
        f"— {poet['en']} ({poet['years']})\n\n"
        f"📖 Matlab: {item['meaning']}\n\n"
        + (f"🔤 Lafz: {gloss}\n\n" if gloss else "")
        + f"{ask}\n"
        f"Save kar lijiye, aur us ek insaan ko bhejiye jiske liye ye {kind.lower()} likha gaya ho. 💌\n\n"
    )
    tag_line = " ".join("#" + t for t in tags)
    instagram = body + shop.line(cfg, "instagram", n) + tag_line
    facebook = body + shop.line(cfg, "facebook", n) + tag_line
    if item.get("en"):
        word = "Dohe" if kind == "Doha" else "Shayari"
        title = f"{item['en']} But in {lang}… | {poet['en']} {word} #Shorts"
        if len(title) > 100:
            title = f"{item['en'][:100 - len(poet['en']) - 30].rstrip()}… But in {lang}… | {poet['en']} #Shorts"
    else:
        title = f"{item['roman'][0]} | {poet['en']} {kind} with Meaning #Shorts"
    if len(title) > 100:
        title = f"{item['roman'][0][:100 - len(poet['en']) - 14].rstrip()}… | {poet['en']} #Shorts"
    yt_desc = (body + shop.line(cfg, "youtube", n) + f"Poet: {poet['en']} ({poet['years']}). Classic poetry, explained in simple Hinglish.\n"
               f"Background music: original tanpura & strings composed for {cfg['page_name']}.\n\n"
               + " ".join("#" + t for t in ["shorts", *tags[:4]]))
    return {
        "instagram": instagram,
        "facebook": facebook,
        "youtube_title": title,
        "youtube_description": yt_desc,
        "youtube_tags": [poet["en"], "shayari", "urdu poetry", "hindi shayari", item["mood"], "shayari with meaning",
                         "in english we say", cfg["page_name"]],
        "hashtags": tags,
    }
