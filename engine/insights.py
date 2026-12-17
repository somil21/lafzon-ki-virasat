"""Learns from Instagram stats, once a week, by itself.

Reads reach, saves and shares for the Reels posted in the last 60 days, scores each
mood by (saves x 3 + shares x 4) per 1,000 accounts reached, and stores a weight per
mood in state/posted.json. The daily pick then leans towards the moods people save and
share most, while still never repeating a poet or mood two days running.
A short report appears on the GitHub run page (Actions -> the run -> Summary).

Needs the instagram_manage_insights permission on the Meta token. If it is missing,
or there isn't enough data yet, nothing changes and posting carries on as normal."""
from __future__ import annotations

import datetime as dt
import os
from collections import defaultdict

import requests

from publishers import GRAPH


def _value(entry: dict) -> int:
    if "total_value" in entry:
        return int(entry["total_value"].get("value", 0) or 0)
    vals = entry.get("values") or [{}]
    return int(vals[0].get("value", 0) or 0)


def fetch_stats(media_id: str, token: str) -> dict | None:
    r = requests.get(f"{GRAPH}/{media_id}/insights",
                     params={"metric": "reach,saved,shares", "access_token": token}, timeout=60)
    if r.status_code >= 400:
        return None
    return {e["name"]: _value(e) for e in r.json().get("data", [])}


def summary(md: str):
    path = os.getenv("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(md + "\n")


def maybe_tune(state: dict, cfg: dict, log=print) -> bool:
    """Re-score moods if the last tuning is 6+ days old. Returns True if state changed."""
    if not cfg.get("smart_queue", True):
        return False
    token = os.getenv("META_PAGE_TOKEN")
    if not token:
        return False
    now = dt.datetime.now(dt.timezone.utc)
    tuning = state.get("tuning", {})
    if tuning.get("at"):
        last = dt.datetime.fromisoformat(tuning["at"])
        if (now - last).days < 6:
            return False

    rows = []
    for p in state["posted"][-60:]:
        media = p.get("instagram")
        if not media or not p.get("at"):
            continue
        age = (now.date() - dt.date.fromisoformat(p["at"][:10])).days
        if not 2 <= age <= 60:                      # let numbers settle; ignore old posts
            continue
        stats = fetch_stats(media, token)
        if not stats:
            continue
        reach = max(stats.get("reach", 0), 1)
        score = (stats.get("saved", 0) * 3 + stats.get("shares", 0) * 4) * 1000 / reach
        rows.append({"id": p["id"], "mood": p["mood"], "reach": stats.get("reach", 0),
                     "saved": stats.get("saved", 0), "shares": stats.get("shares", 0), "score": round(score, 1)})

    tuning = {"at": now.isoformat(timespec="seconds"), "posts_scored": len(rows),
              "mood_weight": tuning.get("mood_weight", {})}
    if len(rows) >= 6:
        by_mood = defaultdict(list)
        for r in rows:
            by_mood[r["mood"]].append(r["score"])
        overall = sum(r["score"] for r in rows) / len(rows) or 1.0
        tuning["mood_weight"] = {m: round(min(1.8, max(0.6, (sum(s) / len(s)) / overall)), 2)
                                 for m, s in by_mood.items() if len(s) >= 2}
        tuning["top"] = sorted(rows, key=lambda r: r["score"], reverse=True)[:5]
        lines = ["## Weekly learning from Instagram", "",
                 f"Scored {len(rows)} Reels from the last 60 days (saves x3 + shares x4, per 1,000 reached).", "",
                 "| Mood | Weight (1.0 = average) |", "| --- | --- |"]
        lines += [f"| {m} | {w} |" for m, w in sorted(tuning["mood_weight"].items(), key=lambda x: -x[1])]
        lines += ["", "**Best Reels**", "", "| Shayari | Reach | Saves | Shares |", "| --- | --- | --- | --- |"]
        lines += [f"| {r['id']} | {r['reach']} | {r['saved']} | {r['shares']} |" for r in tuning["top"]]
        summary("\n".join(lines))
        log(f"learned mood weights from {len(rows)} Reels: {tuning['mood_weight']}")
    else:
        log(f"not enough Instagram data to learn from yet ({len(rows)} Reels scored)")
    state["tuning"] = tuning
    return True
