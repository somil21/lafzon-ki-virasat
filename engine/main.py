"""Shayari engine — one command does the daily job.

  python engine/main.py run            # pick next sher, render, post to enabled platforms, save state
  python engine/main.py run --dry-run  # render + captions only, nothing is posted
  python engine/main.py run --id ghalib-007
  python engine/main.py batch 7        # render the next 7 unposted items for YouTube Studio scheduling
  python engine/main.py status         # how many posted / left
  python engine/main.py check          # validate data/shayari.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import captions                      # noqa: E402
import growth                        # noqa: E402
import insights                      # noqa: E402
import publishers                    # noqa: E402
import replies                       # noqa: E402
import shop                          # noqa: E402
import songs                         # noqa: E402
from render import render_item       # noqa: E402
from templates import MOOD_THEME, ROOT  # noqa: E402

STATE = ROOT / "state" / "posted.json"


def load():
    data = json.loads((ROOT / "data" / "shayari.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    state = json.loads(STATE.read_text()) if STATE.exists() else {"posted": []}
    return data, cfg, state


def pending(data, state):
    done = {p["id"] for p in state["posted"]}
    return [it for it in data["items"] if it["id"] not in done]


def recyclable(data, state, cfg):
    """When every shayari has been posted, start again with the ones posted longest ago
    (at least recycle_after_days back), each with a new seed so the design, painting crop,
    music and caption hook all come out different."""
    min_days = int(cfg.get("recycle_after_days", 90))
    last, count = {}, {}
    for p in state["posted"]:
        when = dt.date.fromisoformat(p["at"][:10]) if p.get("at") else dt.date(2000, 1, 1)
        last[p["id"]] = max(last.get(p["id"], when), when)
        count[p["id"]] = count.get(p["id"], 0) + 1
    today = dt.datetime.now(IST).date()
    old = [it for it in data["items"] if it["id"] in last and (today - last[it["id"]]).days >= min_days]
    old.sort(key=lambda it: last[it["id"]])
    return [{**it, "seed": f"{it['id']}#c{count[it['id']]}", "cycle": count[it["id"]]} for it in old]


def pick_next(data, state, count=1, cfg=None, wanted=()):
    """Next items: library order, never the same poet or mood two days running, and
    (once Instagram stats are in) leaning towards the moods people save and share most."""
    cfg = cfg or {}
    queue = pending(data, state) or recyclable(data, state, cfg)
    weights = state.get("tuning", {}).get("mood_weight", {})
    last = state["posted"][-1] if state["posted"] else {}
    last_poet, last_mood = last.get("poet"), last.get("mood")
    chosen = []
    while queue and len(chosen) < count:
        cands = ([it for it in queue if it["poet"] != last_poet and it["mood"] != last_mood][:8]
                 or [it for it in queue if it["poet"] != last_poet][:8] or queue[:1])
        asked = [it for it in queue if it["poet"] in wanted and it["poet"] != last_poet]
        pick = asked[0] if asked else max(cands, key=lambda it: (weights.get(it["mood"], 1.0), -queue.index(it)))
        chosen.append(pick)
        queue.remove(pick)
        last_poet, last_mood = pick["poet"], pick["mood"]
    return chosen


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def wait_for_post_time(cfg: dict):
    """Scheduled runs start early (render + upload take a few minutes and GitHub can start
    late), then sleep here so the post goes live exactly at post_time_ist.
    Manual runs (POST_NOW=true) and runs that start after the post time go out at once."""
    hhmm = cfg.get("post_time_ist")
    if not hhmm or os.getenv("POST_NOW", "").lower() == "true":
        return
    now = dt.datetime.now(IST)
    h, m = (int(x) for x in hhmm.split(":"))
    secs = (now.replace(hour=h, minute=m, second=0, microsecond=0) - now).total_seconds()
    if 0 < secs <= 6 * 3600:
        print(f"Ready. Waiting {secs / 60:.0f} min to post at {hhmm} IST…", flush=True)
        time.sleep(secs)


RAGA_NAMES = {"yaman": "Raag Yaman", "bhairavi": "Raag Bhairavi", "kafi": "Raag Kafi",
              "bhupali": "Raag Bhupali", "khamaj": "Raag Khamaj"}


def audio_name(item: dict, cfg: dict) -> str | None:
    """Name for the Reel's original audio on Instagram, e.g. 'Raag Yaman tanpura · Lafzon Ki Virasat'."""
    pattern = cfg.get("audio_name")
    if not pattern:
        return None
    from music import MOOD_MUSIC
    raga = MOOD_MUSIC.get(item["mood"], MOOD_MUSIC["zindagi"])[0]
    return pattern.format(raga=RAGA_NAMES.get(raga, raga.title()), page_name=cfg["page_name"])


def save_state(state: dict):
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2))


def write_meta(outdir: Path, cap: dict):
    (outdir / "caption_instagram.txt").write_text(cap["instagram"], encoding="utf-8")
    (outdir / "youtube_title.txt").write_text(cap["youtube_title"], encoding="utf-8")
    (outdir / "youtube_description.txt").write_text(cap["youtube_description"], encoding="utf-8")
    (outdir / "meta.json").write_text(json.dumps(cap, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_run(args):
    data, cfg, state = load()
    if args.id:
        items = [it for it in data["items"] if it["id"] == args.id]
        if not items:
            sys.exit(f"no item with id {args.id}")
    else:
        if not args.dry_run and insights.maybe_tune(state, cfg):
            save_state(state)
        wanted = []
        if cfg.get("auto_reply", {}).get("instagram") and not args.dry_run:
            try:
                wanted = replies.requested_poets(state["posted"], replies.my_name(), dt.datetime.now(dt.timezone.utc))
            except Exception as e:                     # a request is a bonus, never a reason not to post
                print(f"poet requests skipped ({type(e).__name__})")
        items = pick_next(data, state, cfg.get("posts_per_run", 1), cfg, wanted)
    if not items:
        sys.exit("Nothing to post: every shayari was posted in the last "
                 f"{cfg.get('recycle_after_days', 90)} days — add more to data/shayari.json")

    enabled = [p for p, on in cfg["platforms"].items() if on]
    any_fail = False
    for item in items:
        poet = data["poets"][item["poet"]]
        outdir = ROOT / "out" / item["id"]
        n = len(state["posted"])
        media = render_item(item, data["poets"], {**cfg, "cta_on_video": shop.video_cta(cfg, n)}, outdir)
        cap = captions.build(item, poet, cfg, n)
        write_meta(outdir, cap)
        print(f"\n--- {item['id']} ({poet['en']}, {item['mood']}) ---\n{cap['instagram']}\n")
        if args.dry_run:
            print("dry run: nothing posted")
            continue

        video = Path(media["video"])
        yt_mode = cfg.get("youtube_mode", "make")
        stories = cfg.get("stories", {})
        ai_label = bool(cfg.get("label_ai_art", True)) and media.get("theme") in ("tasveer", "khat")
        audio = audio_name(item, cfg)

        # the day's jobs, in the order they go live
        jobs = []
        for platform in enabled:
            jobs.append(platform)
            if platform in ("instagram", "facebook") and stories.get(platform):
                jobs.append(platform + "_story")

        # 1) upload and process everything ahead of time
        prepared, ok, failed = {}, 0, False
        song = songs.pick(item, cfg)
        for job in jobs:
            try:
                if job == "instagram":
                    prepared[job] = publishers.instagram_prepare(video, cap["instagram"], media["thumb_offset_ms"],
                                                                 audio_name=audio, ai_label=ai_label, song=song,
                                                                 collaborators=cfg.get("collaborators"))
                elif job == "instagram_story":
                    prepared[job] = publishers.instagram_story_prepare(video, ai_label=ai_label)
                elif job == "youtube" and yt_mode == "make":
                    prepared[job] = publishers.youtube_make_prepare(video)
                else:
                    prepared[job] = None               # done entirely at post time
            except KeyError as e:
                print(f"  ✗ {job}: missing secret {e}")
                failed = True
            except Exception as e:                     # keep going with the other platforms
                print(f"  ✗ {job}: {e}")
                failed = True

        # 2) wait for the post time, then go live everywhere together
        wait_for_post_time(cfg)
        result = {"id": item["id"], "poet": item["poet"], "mood": item["mood"]}
        if item.get("cycle"):
            result["cycle"] = item["cycle"]
        for job, prep in prepared.items():
            try:
                if job in ("instagram", "instagram_story"):
                    result[job] = publishers.instagram_publish(prep)
                elif job == "facebook":
                    result[job] = publishers.facebook_reel(video, cap["facebook"])
                elif job == "facebook_story":
                    result[job] = publishers.facebook_story(video, ai_label=ai_label)
                elif job == "youtube" and yt_mode == "make":
                    result[job] = publishers.youtube_make_publish(
                        prep, cap["youtube_title"], cap["youtube_description"], cap["youtube_tags"])
                elif job == "youtube":
                    result[job] = publishers.youtube_short(
                        video, cap["youtube_title"], cap["youtube_description"], cap["youtube_tags"],
                        cfg.get("youtube_privacy", "public"), cfg.get("youtube_category_id", "22"))
                print(f"  ✓ {job}: {result[job]}")
                ok += 1
            except KeyError as e:
                print(f"  ✗ {job}: missing secret {e}")
                failed = True
            except Exception as e:
                print(f"  ✗ {job}: {e}")
                failed = True
        result["at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        any_fail = any_fail or failed
        if ok:
            state["posted"].append(result)
            save_state(state)
            insights.summary(f"## Posted today\n\n**{item['id']}** ({poet['en']}, {item['mood']}): "
                             + ", ".join(k for k in result if k not in ("id", "poet", "mood", "at", "cycle")))
    if not args.dry_run:
        try:
            growth.record(state["posted"])
        except Exception as e:                         # numbers are nice to have, never a reason to fail
            print(f"growth numbers skipped: {e}")
    left = len(pending(data, state))
    if left:
        print(f"\n{left} shayari not posted yet.")
    else:
        print("\nEvery shayari has been posted once; the bot is now re-posting the oldest ones with fresh designs.")
    if any_fail and not args.dry_run:
        sys.exit(1)        # makes the GitHub run red so you get an email


def cmd_batch(args):
    data, cfg, state = load()
    items = pick_next(data, state, args.count, cfg)
    for i, item in enumerate(items, 1):
        outdir = ROOT / "out" / "batch" / f"{i:02d}_{item['id']}"
        render_item(item, data["poets"], cfg, outdir)
        write_meta(outdir, captions.build(item, data["poets"][item["poet"]], cfg))
    print(f"Rendered {len(items)} items into out/batch")


def cmd_status(_):
    data, _, state = load()
    print(f"posted: {len(state['posted'])}  left: {len(pending(data, state))}  total: {len(data['items'])}")
    for p in state["posted"][-5:]:
        print("  ", p["at"], p["id"])


def cmd_check(_):
    data, cfg, _ = load()
    ids, errors = set(), []
    for it in data["items"]:
        where = it.get("id", "?")
        if where in ids:
            errors.append(f"{where}: duplicate id")
        ids.add(where)
        for key in ("poet", "form", "mood", "hi", "roman", "meaning"):
            if key not in it:
                errors.append(f"{where}: missing {key}")
        if it.get("poet") not in data["poets"]:
            errors.append(f"{where}: unknown poet {it.get('poet')}")
        if it.get("mood") not in MOOD_THEME:
            errors.append(f"{where}: unknown mood {it.get('mood')}")
        if len(it.get("hi", [])) != 2 or len(it.get("roman", [])) != 2:
            errors.append(f"{where}: needs exactly 2 lines in hi and roman")
        for g in it.get("glossary", []):
            if len(g) != 3:
                errors.append(f"{where}: glossary entries are [devanagari, roman, meaning]")
    print("\n".join(errors) or f"OK — {len(data['items'])} items, {len(data['poets'])} poets")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--dry-run", action="store_true", default=os.getenv("DRY_RUN", "").lower() == "true")
    r.add_argument("--id")
    b = sub.add_parser("batch")
    b.add_argument("count", type=int, nargs="?", default=7)
    sub.add_parser("status")
    sub.add_parser("check")
    a = ap.parse_args()
    {"run": cmd_run, "batch": cmd_batch, "status": cmd_status, "check": cmd_check}[a.cmd](a)
