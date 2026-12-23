"""Decides whether this run should post. Standard library only, so it answers in seconds.

GitHub starts scheduled jobs hours late, and often only twice a day (seen 18-23 Dec 2026).
So the workflow is started two ways, and this gate lets exactly one run a day through:
  by clock.yml every hour        -> goes from 2 h before 6 PM
  by GitHub's own late schedule  -> goes from 5.5 h before 6 PM, as there may be no other
  too early          -> stop, a later run will do it
  inside the window  -> go; main.py renders, then waits and posts at 6 PM sharp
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
EARLY_HOURS = 5.5          # started by GitHub's schedule
CLOCK_EARLY_HOURS = 2      # started by clock.yml, which comes back every hour
DAY_STARTS = 5


def posting_day(t: dt.datetime) -> dt.date:
    return (t.astimezone(IST) - dt.timedelta(hours=DAY_STARTS)).date()


def decide(now: dt.datetime, posted: list[dict], post_time: str = "18:00", early: float = EARLY_HOURS) -> tuple[bool, str]:
    now = now.astimezone(IST)
    today = posting_day(now)
    for p in posted[-10:]:
        at = p.get("at", "")
        if len(at) > 10 and posting_day(dt.datetime.fromisoformat(at)) == today:
            return False, f"already posted today ({p['id']})"
    h, m = (int(x) for x in post_time.split(":"))
    target = dt.datetime.combine(today, dt.time(h, m), IST)
    if now < target - dt.timedelta(hours=early):
        return False, "too early, a later run will post"
    return True, "posting"


def main():
    clock = os.getenv("FROM_CLOCK", "").lower() == "true"
    if os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch" and not clock:
        go, why = True, "started by hand"
    else:
        cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
        state = ROOT / "state" / "posted.json"
        posted = json.loads(state.read_text(encoding="utf-8"))["posted"] if state.exists() else []
        go, why = decide(dt.datetime.now(IST), posted, cfg.get("post_time_ist") or "18:00",
                         CLOCK_EARLY_HOURS if clock else EARLY_HOURS)
    print(f"go={go}: {why}")
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"go={'true' if go else 'false'}\n")


if __name__ == "__main__":
    main()
