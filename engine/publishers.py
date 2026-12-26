"""Posting to Instagram (Reels), Facebook Page (Reels) and YouTube (Shorts).

Every day: a Reel + a Story on Instagram, a Reel + a Story on the Facebook Page,
and a Short on YouTube (YouTube has no Stories).

Every platform works in two steps so the post can go live at an exact time:
  prepare  -> upload / process ahead of time (done right after rendering)
  publish  -> make it live (done at the post time, e.g. 6:00 PM IST)

Instagram + Facebook: official Meta Graph API with a Page access token.
YouTube, two modes:
  "make" (default, free): the video is hosted on a GitHub release and a Make.com
          scenario (free plan) uploads it to YouTube through Make's verified
          YouTube connection, so it goes up as PUBLIC.
  "api":  direct YouTube Data API upload. Only use after Google has approved your
          API project's compliance audit, otherwise YouTube locks videos private.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import requests

GRAPH_VERSION = os.getenv("GRAPH_API_VERSION", "v26.0")
GRAPH = f"https://graph.facebook.com/{GRAPH_VERSION}"
TIMEOUT = 120
MAKE_MAX_BYTES = 4_800_000          # Make.com free plan handles files up to 5 MB


class PublishError(RuntimeError):
    pass


def _check(r: requests.Response, what: str) -> dict:
    try:
        data = r.json()
    except ValueError:
        data = {"raw": r.text[:500]}
    if r.status_code >= 400 or (isinstance(data, dict) and "error" in data):
        raise PublishError(f"{what} failed ({r.status_code}): {data}")
    return data


# ----------------------------------------------------------------------------- Instagram
def _ig_container(video: Path, params: dict, what: str, log=print) -> str:
    """Create a container, upload the video, wait until Instagram has processed it."""
    token = os.environ["META_PAGE_TOKEN"]
    ig_id = os.environ["IG_USER_ID"]
    size = video.stat().st_size
    data = _check(requests.post(f"{GRAPH}/{ig_id}/media", data={**params, "upload_type": "resumable",
                                                                 "access_token": token}, timeout=TIMEOUT),
                  f"Instagram {what} container")
    container = data["id"]
    log(f"  instagram {what} container {container}")

    headers = {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size),
               "Content-Type": "application/octet-stream"}
    body = video.read_bytes()
    r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{GRAPH_VERSION}/{container}",
                      headers=headers, data=body, timeout=600)
    if r.status_code >= 400:   # some accounts get the un-versioned path
        r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{container}", headers=headers, data=body, timeout=600)
    _check(r, f"Instagram {what} upload")

    for _ in range(40):         # up to ~10 minutes of processing
        st = _check(requests.get(f"{GRAPH}/{container}", params={"fields": "status_code,status", "access_token": token},
                                 timeout=TIMEOUT), f"Instagram {what} status")
        code = st.get("status_code")
        if code == "FINISHED":
            return container
        if code in ("ERROR", "EXPIRED"):
            raise PublishError(f"Instagram {what} processing {code}: {st.get('status')}")
        time.sleep(15)
    raise PublishError(f"Instagram {what} processing timed out")


def instagram_prepare(video: Path, caption: str, thumb_offset_ms: int, log=print,
                      audio_name: str | None = None, ai_label: bool = False, song: str | None = None,
                      collaborators: list[str] | None = None) -> str:
    """Reel: caption, hashtags, cover frame, a song from Instagram's own library, and an invite to
    show the Reel on a second profile too. If Instagram refuses the song or the invite, the Reel
    goes up without them: extras must never cost us the day's post."""
    params = {"media_type": "REELS", "caption": caption, "share_to_feed": "true",
              "thumb_offset": str(thumb_offset_ms)}
    if audio_name:
        params["audio_name"] = audio_name[:100]          # Instagram lets this be set once, at creation
    if ai_label:
        params["is_ai_generated"] = "true"               # adds Instagram's "AI info" label
    extra = {}
    if collaborators:
        extra["collaborators"] = json.dumps(collaborators[:3])
    if song:
        extra["audio_configuration"] = json.dumps({"audio_id": song, "audio_volume": 100, "video_volume": 1})
    if extra:
        try:
            with_song = {k: v for k, v in params.items() if not (song and k == "audio_name")}
            return _ig_container(video, {**with_song, **extra}, "reel", log)
        except (PublishError, requests.RequestException) as e:
            log(f"  song/collab refused, posting without them: {e}")
    return _ig_container(video, params, "reel", log)


def instagram_story_prepare(video: Path, log=print, ai_label: bool = False) -> str:
    """Story: the same video, full screen for 24 hours (stories take no caption)."""
    params = {"media_type": "STORIES"}
    if ai_label:
        params["is_ai_generated"] = "true"
    return _ig_container(video, params, "story", log)


def instagram_publish(container: str) -> str:
    token = os.environ["META_PAGE_TOKEN"]
    ig_id = os.environ["IG_USER_ID"]
    pub = _check(requests.post(f"{GRAPH}/{ig_id}/media_publish", data={"creation_id": container, "access_token": token},
                               timeout=TIMEOUT), "Instagram publish")
    return pub["id"]


def instagram_carousel_prepare(image_urls: list[str], caption: str, ai_label: bool = False,
                               collaborators: list[str] | None = None, log=print) -> str:
    """Swipe post. Instagram fetches the pictures itself, so they need public links."""
    token, ig_id = os.environ["META_PAGE_TOKEN"], os.environ["IG_USER_ID"]

    def ready(container: str) -> str:
        for _ in range(30):
            st = _check(requests.get(f"{GRAPH}/{container}", params={"fields": "status_code,status", "access_token": token},
                                     timeout=TIMEOUT), "Instagram cards status")
            if st.get("status_code") == "FINISHED":
                return container
            if st.get("status_code") in ("ERROR", "EXPIRED"):
                raise PublishError(f"Instagram cards: {st.get('status')}")
            time.sleep(5)
        raise PublishError("Instagram cards timed out")

    kids = [ready(_check(requests.post(f"{GRAPH}/{ig_id}/media", data={"image_url": u, "is_carousel_item": "true",
                                                                         "access_token": token}, timeout=TIMEOUT), "Instagram card")["id"])
            for u in image_urls]
    base = {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": caption, "access_token": token}
    if ai_label:
        base["is_ai_generated"] = "true"
    if collaborators:
        try:
            return ready(_check(requests.post(f"{GRAPH}/{ig_id}/media", data={**base, "collaborators": json.dumps(collaborators[:3])},
                                              timeout=TIMEOUT), "Instagram carousel")["id"])
        except PublishError as e:
            log(f"  collab refused, posting without it: {e}")
    return ready(_check(requests.post(f"{GRAPH}/{ig_id}/media", data=base, timeout=TIMEOUT), "Instagram carousel")["id"])


def facebook_photos(images: list[Path], message: str) -> str:
    token, page = os.environ["META_PAGE_TOKEN"], os.environ["FB_PAGE_ID"]
    ids = [_check(requests.post(f"{GRAPH}/{page}/photos", data={"published": "false", "access_token": token},
                                files={"source": (p.name, p.read_bytes(), "image/jpeg")}, timeout=300), "Facebook photo")["id"] for p in images]
    data = {"message": message, "access_token": token}
    data.update({f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)})
    return _check(requests.post(f"{GRAPH}/{page}/feed", data=data, timeout=TIMEOUT), "Facebook post")["id"]


def instagram_reel(video: Path, caption: str, thumb_offset_ms: int, log=print) -> str:
    return instagram_publish(instagram_prepare(video, caption, thumb_offset_ms, log))


# ----------------------------------------------------------------------------- Facebook
def facebook_reel(video: Path, description: str, log=print) -> str:
    """Upload and publish in one go (takes a few seconds, so it runs at post time)."""
    token = os.environ["META_PAGE_TOKEN"]
    page = os.environ["FB_PAGE_ID"]
    start = _check(requests.post(f"{GRAPH}/{page}/video_reels", data={"upload_phase": "start", "access_token": token},
                                 timeout=TIMEOUT), "Facebook start")
    vid = start["video_id"]
    url = start.get("upload_url") or f"https://rupload.facebook.com/video-upload/{GRAPH_VERSION}/{vid}"
    log(f"  facebook video {vid}")
    _check(requests.post(url, headers={"Authorization": f"OAuth {token}", "offset": "0",
                                       "file_size": str(video.stat().st_size)},
                         data=video.read_bytes(), timeout=600), "Facebook upload")
    _check(requests.post(f"{GRAPH}/{page}/video_reels", data={
        "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
        "description": description, "access_token": token}, timeout=TIMEOUT), "Facebook publish")
    return vid


def facebook_story(video: Path, log=print, ai_label: bool = False) -> str:
    """Page Story with the same video (start -> upload -> finish)."""
    token = os.environ["META_PAGE_TOKEN"]
    page = os.environ["FB_PAGE_ID"]
    start = _check(requests.post(f"{GRAPH}/{page}/video_stories", data={"upload_phase": "start", "access_token": token},
                                 timeout=TIMEOUT), "Facebook story start")
    vid = start["video_id"]
    url = start.get("upload_url") or f"https://rupload.facebook.com/video-upload/{GRAPH_VERSION}/{vid}"
    _check(requests.post(url, headers={"Authorization": f"OAuth {token}", "offset": "0",
                                       "file_size": str(video.stat().st_size)},
                         data=video.read_bytes(), timeout=600), "Facebook story upload")
    finish = {"upload_phase": "finish", "video_id": vid, "access_token": token}
    if ai_label:
        finish["is_ai_generated"] = "true"
    _check(requests.post(f"{GRAPH}/{page}/video_stories", data=finish, timeout=TIMEOUT), "Facebook story publish")
    log(f"  facebook story {vid}")
    return vid


# ----------------------------------------------------------------------------- YouTube via Make.com (free)
def _gh(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)


def host_on_github_release(path: Path, keep: int = 10, log=print) -> str:
    """Upload a file to the repo's 'media' release and return its public download link.
    Keeps only the newest `keep` files there."""
    repo = os.environ["GITHUB_REPOSITORY"]          # set automatically inside GitHub Actions
    tag = "media"
    if _gh("release", "view", tag, "-R", repo, check=False).returncode != 0:
        _gh("release", "create", tag, "-R", repo, "--title", "Media for YouTube uploads",
            "--notes", "Videos the bot hands to Make.com for YouTube. Old files are removed automatically.")
    _gh("release", "upload", tag, str(path), "-R", repo, "--clobber")
    try:
        assets = json.loads(_gh("release", "view", tag, "-R", repo, "--json", "assets").stdout)["assets"]
        for old in sorted(assets, key=lambda a: a.get("createdAt", ""))[:-keep]:
            _gh("release", "delete-asset", tag, old["name"], "-R", repo, "-y", check=False)
    except Exception as e:                           # pruning is housekeeping only
        log(f"  (could not prune old release files: {e})")
    return f"https://github.com/{repo}/releases/download/{tag}/{path.name}"


def youtube_make_prepare(video: Path, log=print) -> dict:
    from render import shrink_video                  # local import keeps tests light
    small = video.with_name(video.stem + "_yt.mp4")
    shrink_video(video, small, MAKE_MAX_BYTES)
    log(f"  youtube copy {small.stat().st_size / 1e6:.1f} MB")
    url = host_on_github_release(small, log=log)
    log(f"  hosted at {url}")
    return {"video_url": url, "file_name": small.name}


def youtube_make_publish(prepared: dict, title: str, description: str, tags: list[str]) -> str:
    hook = os.environ["MAKE_WEBHOOK_URL"]
    r = requests.post(hook, json={**prepared, "title": title, "description": description,
                                  "tags": ", ".join(tags)}, timeout=60)
    if r.status_code >= 300:
        raise PublishError(f"Make webhook failed ({r.status_code}): {r.text[:300]}")
    return "handed to Make.com"


# ----------------------------------------------------------------------------- YouTube direct API (after audit)
def _yt_access_token() -> str:
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=TIMEOUT)
    return _check(r, "YouTube token")["access_token"]


def youtube_short(video: Path, title: str, description: str, tags: list[str], privacy: str = "public",
                  category: str = "22", log=print) -> str:
    if os.getenv("YT_API_AUDITED", "").lower() != "true":
        raise PublishError("YouTube API project not audited yet — uploads would be locked private. "
                           "Use youtube_mode \"make\" in config.json instead (see README).")
    token = _yt_access_token()
    meta = {
        "snippet": {"title": title, "description": description, "tags": tags, "categoryId": category,
                    "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(video.stat().st_size)},
                      json=meta, timeout=TIMEOUT)
    if r.status_code >= 400:
        raise PublishError(f"YouTube init failed ({r.status_code}): {r.text[:400]}")
    up = requests.put(r.headers["Location"], headers={"Content-Type": "video/mp4"}, data=video.read_bytes(), timeout=900)
    return _check(up, "YouTube upload")["id"]
