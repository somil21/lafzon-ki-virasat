"""Read-only: prints how every post did (views, watch time, skips, sends, new followers).
Run from Actions -> "Stats report". Nothing is posted or changed."""
from __future__ import annotations

import json
import os

import requests

from insights import _value, summary
from publishers import GRAPH
from templates import ROOT

METRICS = ["views", "reach", "likes", "comments", "saved", "shares", "total_interactions",
           "ig_reels_avg_watch_time", "reels_skip_rate", "follows"]


def one(media: str, token: str) -> dict:
    """Ask for each number on its own, so one that Instagram refuses doesn't hide the rest."""
    out = {}
    for m in METRICS:
        r = requests.get(f"{GRAPH}/{media}/insights", params={"metric": m, "access_token": token}, timeout=60)
        if r.status_code < 400 and r.json().get("data"):
            out[m] = _value(r.json()["data"][0])
    return out


def main():
    token, ig, fb = (os.environ[k] for k in ("META_PAGE_TOKEN", "IG_USER_ID", "FB_PAGE_ID"))
    posted = json.loads((ROOT / "state" / "posted.json").read_text(encoding="utf-8"))["posted"]
    lines = ["| Post | Date | " + " | ".join(METRICS) + " |", "|" + " --- |" * (len(METRICS) + 2)]
    for p in posted[-60:]:
        for key in ("instagram", "instagram_carousel"):
            if p.get(key):
                s = one(p[key], token)
                lines.append(f"| {p['id']}{' (cards)' if 'car' in key else ''} | {p['at'][:16]} | " + " | ".join(str(s.get(m, '-')) for m in METRICS) + " |")
        if p.get("facebook"):
            r = requests.get(f"{GRAPH}/{p['facebook']}", params={"fields": "views,length,likes.summary(true)", "access_token": token}, timeout=60).json()
            lines.append(f"| {p['id']} (facebook) | {p['at'][:16]} | {r.get('views', '-')} |")
    print("\n".join(lines))
    summary("\n".join(lines))
    me = requests.get(f"{GRAPH}/{ig}", params={"fields": "username,name,biography,website,followers_count,follows_count,media_count", "access_token": token}, timeout=60).json()
    print(json.dumps(me, ensure_ascii=False))
    r = requests.get(f"{GRAPH}/ig_audio", params={"audio_type": "music", "user_id": ig, "access_token": token}, timeout=60)
    print("music library:", r.status_code, r.text[:1500].replace(token, "***"))


if __name__ == "__main__":
    main()
