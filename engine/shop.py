"""Sells the book inside the normal posts. Nothing changes until shop.url in config.json
is filled in, so the channel can never point people at a page that doesn't exist."""
from __future__ import annotations

LINES = [
    "📚 Aise {count} sher, matlab ke saath, ek kitaab mein. Sirf {price}.",
    "📚 Ye sher pasand aaya? Poori kitaab mein {count} hain, mood ke hisaab se. {price}.",
    "📚 {count} sher aur dohe + {count} status cards, seedhe aapke phone par. {price}.",
]


def active(cfg: dict) -> bool:
    return str(cfg.get("shop", {}).get("url", "")).startswith("https://")


def _tagged(url: str, source: str) -> str:
    return f"{url}{'&' if '?' in url else '?'}utm_source={source}"


def where(cfg: dict) -> str:
    """Where Instagram readers find the book. Until the link is in the bio, give the short address to type."""
    s = cfg["shop"]
    return "Link bio mein" if s.get("bio_link") else f"Yahan milegi: {s['short']}"


def line(cfg: dict, platform: str, n: int) -> str:
    """One selling line for the caption. n = how many posts so far, so the wording rotates."""
    if not active(cfg):
        return ""
    s = cfg["shop"]
    text = LINES[n % len(LINES)].format(count=s.get("count", 103), price=s.get("price", "₹99"))
    if platform == "facebook":                       # links in Facebook captions can be tapped
        return f"{text}\n👉 {_tagged(s['url'], 'facebook')}\n\n"
    if platform == "instagram":
        return f"{text}\n👉 {where(cfg)}\n\n"
    return f"{text} Link channel page par.\n\n"


def video_cta(cfg: dict, n: int) -> str:
    """Every third Reel ends on the book instead of 'bhejo'."""
    normal = cfg.get("cta_on_video", "auto")
    if active(cfg) and n % 3 == 2:
        return "Poori kitaab • Link bio mein" if cfg["shop"].get("bio_link") else "Poori kitaab • Caption dekhiye"
    return normal
