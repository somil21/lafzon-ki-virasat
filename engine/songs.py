"""Songs from Instagram's own library (Meta Sound Collection) for each mood.

The ids come from GET /ig_audio, which returns only audio Meta clears for posts like ours. Big film
songs are not offered there. All of these have sound in the first second, because Instagram always
plays a song from its start. Only Instagram uses them; Facebook and YouTube keep our own music.
To drop a song, delete its line. To turn songs off: "songs": false in config.json."""
from __future__ import annotations

import hashlib

ROMANCE = {
    "776168433866270": "Dil Aasmaan, Saee Tembhekar",
    "568078901613288": "Teri Meri Ye Kahani, Moin - Tapan",
    "2558053764283667": "Sukoon, Dhruv Goel",
    "649135317201397": "Pyar Ka Kalma (Instrumental), Prateek Gandhi",
}
LONGING = {
    "280826401324037": "Missing You, Somchanda Bhattacharya",
    "422257070044002": "Har Din Guzar Raha Hai, Sashank Navaladi",
    "1085899805683756": "Soch, Jazzy Sadhu",
    "2901292166597584": "Luna, Scott Dugdale",
}
WISDOM = {
    "682087063881321": "Prayers, Dhruv Goel",
    "1021797429437962": "Daman (Instrumental), Meenal Jain",
    "969464239907446": "Kesariya Balam (Instrumental), Janapriyan Levine",
    "823145229909724": "Maya Maya (Instrumental), Neha Karode",
}


def pick(item: dict, cfg: dict) -> str | None:
    if not cfg.get("songs", True):
        return None
    pool = ROMANCE if item["mood"] in ("ishq", "husn", "shokhi") else \
        LONGING if item["mood"] in ("intezaar", "yaad", "tanhai", "dard") else WISDOM
    ids = sorted(pool)
    return ids[int(hashlib.md5((item.get("seed", item["id"]) + "song").encode()).hexdigest()[:8], 16) % len(ids)] if ids else None


def name(song: str | None) -> str:
    return {**ROMANCE, **LONGING, **WISDOM}.get(song or "", "")
