"""The words that open and close every Reel. The opening line is on screen from the very
first frame, so people know in one second who the sher is for. The ending asks for a send,
the signal that carries a Reel to people who don't follow the page yet."""
from __future__ import annotations

import hashlib

OPEN = {
    "ishq": ["Jise dil de baithe ho, uske liye", "Ishq hua hai? To ye padho", "Jo keh nahi paaye, woh ye sher kehta hai"],
    "husn": ["Kisi ki tareef karni ho, to aise", "Jiski aankhein bhoolti nahi, uske liye"],
    "shokhi": ["Ye padh ke muskuraoge zaroor", "Shayar bhi kam shararati nahi the"],
    "dard": ["Jo dard bataya nahi jaata", "Jab dil bhaari ho, ye padho"],
    "tanhai": ["Bheed mein bhi akela lagta hai?", "Raat ko akele ho? Ye padho"],
    "intezaar": ["Kisi ke reply ka intezaar hai?", "Jo ab tak nahi aaya, uske naam"],
    "yaad": ["Jise bhool nahi paaye, uske liye", "Ek purani yaad ke naam"],
    "zindagi": ["Zindagi samajh nahi aa rahi? Ye padho", "Do line mein poori zindagi"],
    "umeed": ["Haar maanne se pehle ye padho", "Mushkil waqt chal raha hai? Ye lo"],
    "naseehat": ["Ye baat kisi ne school mein nahi batayi", "Do line jo sadiyon se sach hain"],
    "dosti": ["Asli dost ki pehchaan", "Us ek dost ke liye"],
    "ruhaniyat": ["Ek sher jo sochne pe majboor kar de", "Jaldi mat karna, dhyaan se padho"],
    "watan": ["Har Hindustani ko ye yaad hai", "Is mitti ke naam"],
    "adab": ["Jab shayar khud shayari pe bole", "Shayari se pyaar hai? Ye padho"],
}

CLOSE = {
    "ishq": "Jiska naam dil mein hai, use bhejo", "husn": "Jiski tareef banti hai, use bhejo",
    "shokhi": "Us shararati dost ko bhejo", "dard": "Jo samajh jaaye, us ek ko bhejo",
    "tanhai": "Us dost ko bhejo jo door hai", "intezaar": "Jiska intezaar hai, use bhejo",
    "yaad": "Jiski yaad aayi, use bhejo", "zindagi": "Us dost ko bhejo jo aaj uljha hua hai",
    "umeed": "Jo mushkil mein hai, use bhejo", "naseehat": "Ghar ke group mein bhejo",
    "dosti": "Us dost ko bhejo jo hamesha saath raha", "ruhaniyat": "Jo gehri baatein karta hai, use bhejo",
    "watan": "Ek Hindustani dost ko bhejo", "adab": "Shayari ke shaukeen ko bhejo",
}


def opening(item: dict) -> str:
    lines = OPEN.get(item["mood"], OPEN["zindagi"])
    return lines[int(hashlib.md5((item.get("seed", item["id"]) + "open").encode()).hexdigest()[:8], 16) % len(lines)]


def closing(item: dict) -> str:
    return CLOSE.get(item["mood"], "Us ek dost ko bhejo")
