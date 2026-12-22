"""Writes one line of numbers a day to state/growth.json: followers, and how the last
seven Reels did. The weekly money report reads this file. Never stops a post: any
error just leaves that number out."""
from __future__ import annotations

import datetime as dt
import json
import os

import requests

from insights import fetch_stats
from publishers import GRAPH
from templates import ROOT

FILE = ROOT / "state" / "growth.json"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _followers(node: str, token: str) -> int | None:
    try:
        r = requests.get(f"{GRAPH}/{node}", params={"fields": "followers_count", "access_token": token}, timeout=30)
        return r.json().get("followers_count") if r.status_code < 400 else None
    except (requests.RequestException, ValueError):
        return None


def record(posted: list[dict], log=print) -> dict | None:
    token = os.getenv("META_PAGE_TOKEN")
    if not token:
        return None
    row = {"date": dt.datetime.now(IST).date().isoformat(), "posts": len(posted)}
    for name, env in (("ig_followers", "IG_USER_ID"), ("fb_followers", "FB_PAGE_ID")):
        n = _followers(os.getenv(env, ""), token) if os.getenv(env) else None
        if n is not None:
            row[name] = n
    totals = {"reach": 0, "saved": 0, "shares": 0}
    seen = 0
    for p in posted[-7:]:
        try:
            s = fetch_stats(p["instagram"], token) if p.get("instagram") else None
        except (requests.RequestException, ValueError, KeyError):
            s = None
        if s:
            seen += 1
            for k in totals:
                totals[k] += s.get(k, 0)
    if seen:
        row["last_reels"] = {"count": seen, **totals}
    rows = json.loads(FILE.read_text()) if FILE.exists() else []
    rows = [r for r in rows if r["date"] != row["date"]] + [row]
    FILE.write_text(json.dumps(rows[-400:], indent=1))
    log(f"growth: {row}")
    return row
