"""Decides whether this run should post. Standard library only, so it answers in seconds.

GitHub starts scheduled jobs hours late (4 to 9 hours late on 18-21 Dec 2026). So the
workflow now fires every hour, and this gate lets exactly one run a day through:
  too early          -> stop, a later run will do it
  within 3 h of 6 PM -> go; main.py renders, then waits and posts at 6 PM sharp
  after 6 PM         -> go and post at once, if today's post is still missing
  already posted     -> stop

A "posting day" runs from 5 AM to 5 AM IST, so a post that slips past midnight still
counts for the evening it belonged to."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
EARLY_HOURS = 3
DAY_STARTS = 5


def posting_day(t: dt.datetime) -> dt.date:
    return (t.astimezone(IST) - dt.timedelta(hours=DAY_STARTS)).date()


def decide(now: dt.datetime, posted: list[dict], post_time: str = "18:00") -> tuple[bool, str]:
    now = now.astimezone(IST)
    today = posting_day(now)
    for p in posted[-10:]:
        at = p.get("at", "")
        if len(at) > 10 and posting_day(dt.datetime.fromisoformat(at)) == today:
            return False, f"already posted today ({p['id']})"
    h, m = (int(x) for x in post_time.split(":"))
    target = dt.datetime.combine(today, dt.time(h, m), IST)
    if now < target - dt.timedelta(hours=EARLY_HOURS):
        return False, "too early, a later run will post"
    return True, "posting"


def main():
    if os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch":
        go, why = True, "started by hand"
    else:
        cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
        state = ROOT / "state" / "posted.json"
        posted = json.loads(state.read_text(encoding="utf-8"))["posted"] if state.exists() else []
        go, why = decide(dt.datetime.now(IST), posted, cfg.get("post_time_ist") or "18:00")
    print(f"go={go}: {why}")
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"go={'true' if go else 'false'}\n")


if __name__ == "__main__":
    main()
