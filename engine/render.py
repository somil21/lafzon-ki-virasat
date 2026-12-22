"""Render one shayari into: a 1080x1920 Reel/Short (MP4 with original music),
two 1080x1350 feed images (sher + meaning, usable as a carousel) and a cover JPG."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

from music import make_music
from templates import SHER_LEAD, ROOT, build_html, timeline

FPS = 30
PAUSE_JS = "() => { window.__A = document.getAnimations(); window.__A.forEach(a => a.pause()); return window.__A.length; }"
SEEK_JS = "t => { for (const a of window.__A) a.currentTime = t; }"


def _voice_for(item_id: str) -> Path | None:
    for ext in ("m4a", "mp3", "wav", "aac", "ogg", "opus"):
        p = ROOT / "voice" / f"{item_id}.{ext}"
        if p.exists():
            return p
    return None


def _duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def _open(pw, html: str, path: Path, w: int, h: int):
    path.write_text(html, encoding="utf-8")
    browser = pw.chromium.launch(args=["--font-render-hinting=none", "--force-color-profile=srgb"])
    page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
    page.goto(path.as_uri())
    page.evaluate("document.fonts.ready.then(() => true)")
    page.wait_for_timeout(150)
    page.evaluate("window.__fit()")
    page.evaluate(PAUSE_JS)
    return browser, page


def render_item(item: dict, poets: dict, cfg: dict, outdir: Path, make_post: bool = True, log=print) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    poet = poets[item["poet"]]
    voice = _voice_for(item["id"])
    extra = 0.0
    if voice:
        vdur = _duration(voice)
        base = timeline(item, 0.0, SHER_LEAD)
        need = base["l1"] + vdur + 1.2
        if need > base["end"]:
            extra = need - base["end"]
    html, tl = build_html(item, poet, cfg, "reel", extra)
    total = tl["end"]
    music = outdir / "music.wav"
    make_music(item.get("seed", item["id"]), item["mood"], total, str(music))

    video = outdir / f"{item['id']}.mp4"
    cover = outdir / f"{item['id']}_cover.jpg"
    if voice:
        audio_args = ["-i", str(music), "-i", str(voice), "-filter_complex",
                      f"[1:a]volume=0.22[m];[2:a]adelay={int(tl['l1'] * 1000)}|{int(tl['l1'] * 1000)},volume=1.0[v];[m][v]amix=inputs=2:duration=first:normalize=0[a]",
                      "-map", "0:v", "-map", "[a]"]
    else:
        audio_args = ["-i", str(music), "-map", "0:v", "-map", "1:a"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
           *audio_args,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
           "-r", str(FPS), "-g", str(FPS * 2), "-keyint_min", str(FPS * 2), "-sc_threshold", "0",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(video)]

    nframes = int(total * FPS)
    with sync_playwright() as pw:
        browser, page = _open(pw, html, outdir / "reel.html", 1080, 1920)
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        cover_t = tl["sher_out"] - 0.1
        for f in range(nframes):
            t = f * 1000 / FPS
            page.evaluate(SEEK_JS, t)
            buf = page.screenshot(type="jpeg", quality=92)
            ff.stdin.write(buf)
            if abs(t / 1000 - cover_t) < 0.5 / FPS:
                cover.write_bytes(buf)
        ff.stdin.close()
        if ff.wait() != 0:
            raise RuntimeError("ffmpeg failed")
        browser.close()

        slides = []
        if make_post:
            phtml, ptl = build_html(item, poet, cfg, "post")
            browser, page = _open(pw, phtml, outdir / "post.html", 1080, 1350)
            for name, t in (("1", ptl["sher_out"] - 0.05), ("2", ptl["end"] - 0.2)):
                page.evaluate(SEEK_JS, t * 1000)
                p = outdir / f"{item['id']}_post{name}.jpg"
                p.write_bytes(page.screenshot(type="jpeg", quality=93))
                slides.append(str(p))
            browser.close()

    if not cover.exists():
        shutil.copy(slides[0], cover) if slides else None
    log(f"rendered {item['id']}: {total:.1f}s reel, theme={tl['theme']}, font={tl['font']}, voice={'yes' if voice else 'no'}")
    return {"video": str(video), "cover": str(cover), "slides": slides, "duration": total,
            "thumb_offset_ms": int((tl["sher_out"] - 0.1) * 1000), "theme": tl["theme"]}


def shrink_video(src: Path, dst: Path, max_bytes: int) -> Path:
    """Re-encode to fit under max_bytes (two-pass, best quality for that size).
    Copies the file as-is when it is already small enough."""
    if src.stat().st_size <= max_bytes:
        shutil.copy(src, dst)
        return dst
    dur = _duration(src)
    audio = 96_000
    vbit = int(max_bytes * 8 * 0.94 / dur) - audio
    for _ in range(4):
        log = dst.with_suffix(".passlog")
        base = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c:v", "libx264", "-preset", "medium",
                "-b:v", str(vbit), "-maxrate", str(int(vbit * 1.3)), "-bufsize", str(vbit * 2),
                "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2), "-passlogfile", str(log)]
        subprocess.run(base + ["-pass", "1", "-an", "-f", "mp4", "/dev/null"], check=True)
        subprocess.run(base + ["-pass", "2", "-c:a", "aac", "-b:a", str(audio), "-movflags", "+faststart", str(dst)],
                       check=True)
        for f in dst.parent.glob(log.name + "*"):
            f.unlink(missing_ok=True)
        if dst.stat().st_size <= max_bytes:
            return dst
        vbit = int(vbit * 0.85)
    raise RuntimeError(f"could not fit {src.name} under {max_bytes} bytes")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    data = json.loads((ROOT / "data" / "shayari.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    ids = sys.argv[1:] or [data["items"][0]["id"]]
    for it in data["items"]:
        if it["id"] in ids:
            print(render_item(it, data["poets"], cfg, ROOT / "out" / it["id"]))
