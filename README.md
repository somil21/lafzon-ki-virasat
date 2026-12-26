# Shayari Engine — Lafzon Ki Virasat

A free, fully automatic shayari channel. Every day at **6:00 PM IST** a GitHub Action:

1. picks the next sher/doha from `data/shayari.json` (Ghalib, Mir, Momin, Zauq, Daagh, Kabir, Rahim …),
2. designs a 1080×1920 Reel: your painting for romantic and longing moods (it opens on the painting, then softens it behind the words), designed themes for the rest, word-by-word reveal and a meaning card,
3. composes **original** background music for it (tanpura drone + raga-based strings — no copyright claims),
4. writes the caption (hook, Roman text, meaning, word glossary, question, 5 hashtags),
5. posts it at the same moment as an **Instagram Reel + Story**, a **Facebook Page Reel + Story** and a **YouTube Short**, with the music named on Instagram (e.g. "Raag Yaman tanpura · Lafzon Ki Virasat").

Page names, bios and channel descriptions to paste in once are in **PROFILE-TEXT.md**.

It starts at about 5:07 PM, renders and uploads everything, then waits and goes live at exactly 6:00 PM.

Cost: ₹0. Runs on GitHub's free runners and Make.com's free plan. Your time: about 15 minutes a day replying to comments. Everything else runs by itself.

---

## Folder map

```
data/shayari.json        the content library (103 classic pieces from 14 poets)
config.json              page name, handle, hashtag, post time (18:00), platforms, Stories on/off, audio name
PROFILE-TEXT.md          names, bios and descriptions for Instagram, Facebook and YouTube (paste once)
engine/main.py           run | batch | status | check
engine/khat.py           the old-letter design ("In English we say… But in Urdu…")
engine/templates.py      the earlier designs, and picks which design to use
engine/music.py          the music generator
engine/captions.py       captions, hashtags, YouTube titles
engine/publishers.py     Instagram / Facebook / YouTube upload code
engine/insights.py       learns from Instagram saves/shares every week and tunes what gets posted next
engine/brand.py          makes profile picture, YouTube banner, Facebook cover from your painting
assets/art/              your paintings + art.json (which moods use which painting)
assets/khat/             paper and pencil-sketch pictures for the letter design
tools/make_khat_assets.py  remakes assets/khat from your painting (laptop only)
voice/                   optional: your own recitation, named <id>.m4a
state/posted.json        what has been posted (the bot updates it)
.github/workflows/       daily.yml (auto post) and youtube-batch.yml (weekly YouTube pack)
```

---

## One-time setup (about 60–90 minutes)

### 1. Create the accounts (only you can do this — needs your phone/OTP)
1. **Instagram**: new account → name *Lafzon Ki Virasat* (or your pick) → Settings → *Account type and tools* → **Switch to professional account** → Creator → category *Writer* or *Digital creator*.
2. **Facebook Page**: from your Facebook → Pages → Create Page with the same name.
3. **Link them**: Facebook Page → Settings → *Linked accounts* → Instagram → connect.
4. **YouTube**: on a Gmail of your choice → YouTube → Create a channel → same name and handle.
5. Put the same handle in `config.json` (`page_name`, `handle`, `brand_hashtag`).

### 2. Put the code on GitHub
1. Create a GitHub account (if needed) and a **new public repository**. It must be public: YouTube's upload step fetches the video from the repo's public download link, and public repos also get unlimited free Action minutes.
2. Upload everything in this folder (keep the folder structure, including `.github`).

### 3. Get the Meta keys (Graph API Explorer — no coding needed)
1. Go to **developers.facebook.com** → My Apps → **Create App** → choose the use case for managing a Page / Instagram content (type *Business*). Name it e.g. "Lafzon Bot".
2. In the app, add the **Instagram** product → *API setup with Facebook login*.
3. Open **Tools → Graph API Explorer**. Select your app. Click *Get User Access Token* and tick:
   `pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic, instagram_content_publish, instagram_manage_insights, business_management`.
   Approve the pop-up and choose your Page + Instagram account.
4. Make the token long-lived: open in your browser (fill the 3 values from App settings → Basic and the Explorer):
   `https://graph.facebook.com/v26.0/oauth/access_token?grant_type=fb_exchange_token&client_id=APP_ID&client_secret=APP_SECRET&fb_exchange_token=SHORT_TOKEN`
5. In Graph API Explorer, paste that long-lived token and run `me/accounts` → copy your Page's **`access_token`** (this Page token does not expire) and **`id`** (= `FB_PAGE_ID`).
6. Run `<FB_PAGE_ID>?fields=instagram_business_account` → the id inside is **`IG_USER_ID`**.
7. **Switch the app to Live** (top of the app dashboard). Needs a privacy-policy URL — use the link to `PRIVACY.md` in your repo. Without Live mode, posts made by the app are visible only to you.

### 4. Add the keys to GitHub
Repo → Settings → *Secrets and variables* → Actions → **New repository secret**:

| Secret | Value |
|---|---|
| `META_PAGE_TOKEN` | Page access token from step 3.5 |
| `FB_PAGE_ID` | Page id |
| `IG_USER_ID` | Instagram business account id |
| `MAKE_WEBHOOK_URL` | Your Make.com webhook link (YouTube section below) |

### 5. Test, then go live
1. Actions tab → **Daily shayari post** → *Run workflow* → tick **dry_run** → Run. Download the artifact and check the video.
2. Run it again **without** dry_run → your first Reel goes live straight away on all three (a run you start by hand doesn't wait for 6 PM).
3. From now on it posts every day at **6:00 PM IST** by itself. To change the time, edit `post_time_ist` in `config.json` and move the cron in `.github/workflows/daily.yml` to about 55 minutes earlier (cron is in UTC; IST = UTC + 5:30).

---

## YouTube Shorts — automatic through Make.com (free, ~15 minutes to set up)

YouTube locks any video uploaded through its API to **private** unless the API project has passed Google's compliance audit, and locked videos can't be made public. Make.com's YouTube connection is already verified, so the engine hands each day's video to a free Make.com scenario, which uploads it **publicly**.

How it works each day: the engine makes a YouTube copy under 5 MB (the free-plan limit), puts it on your repo's "media" release (public link, only the newest 10 kept), and at 6:00 PM sends the link, title, description and tags to your Make webhook.

**Set up once:**
1. Sign up free at **make.com** (use the brand Gmail). Free plan = 1,000 credits a month; this uses 3 a day (~90 a month).
2. **Create a new scenario.** First module: **Webhooks → Custom webhook** → *Add* → name it `shayari-youtube` → **Save** → **Copy address to clipboard**. That link is your `MAKE_WEBHOOK_URL` secret.
3. Make now says it is waiting for data. Open this in your phone browser, with your webhook link in front (all on one line):
   `<your webhook link>?video_url=https://example.com/a.mp4&file_name=a.mp4&title=Test&description=Test&tags=test`
   Make shows "Successfully determined".
4. Add module **HTTP → Get a file** (called *Download a file* in newer Make versions). URL = map `video_url` from the webhook.
5. Add module **YouTube → Upload a Video**. Connect your YouTube channel. Map: *File* → the file from the HTTP module (file name = `file_name`), *Title* → `title`, *Description* → `description`, *Tags* → `tags`, *Privacy status* → **Public**, *Category* → People & Blogs, *Made for kids* → **No**.
6. **Save**, then switch the scenario **ON** (scheduling: *Immediately as data arrives*).
7. Add the webhook link as the GitHub secret `MAKE_WEBHOOK_URL`.

To test: Actions → *Daily shayari post* → *Run workflow* (dry_run off). Within ~2 minutes the Short appears on your channel.

**No Make account yet?** Set `"youtube": false` in `config.json` and use **Actions → YouTube weekly batch** instead: it renders 7 videos with titles and descriptions; upload them in YouTube Studio and schedule each for 6:00 PM.

**Later, optional:** if Google approves a compliance audit for your own API project, add `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, a repository variable `YT_API_AUDITED=true`, and set `"youtube_mode": "api"`.

---

## The design (old letter, "In English we say… But in Urdu…")

Every post is an old letter on aged paper: a plain English line people say every day, then the classic sher that says it better, with the poet's name. The English line is on screen from the first frame (the hook), the sher appears word by word, and the whole card stays up for reading. Kabir, Rahim and Tulsi say "But in Hindi:".

- The English lines live in `data/shayari.json` as `"en"` for every piece. Add one when you add a new shayari.
- Romantic moods show the couple, waiting/sad moods one figure and the moon, wisdom posts the moon and flowers.
- The paper and the pencil-sketch pictures are in `assets/khat/`, cut from your painting by `tools/make_khat_assets.py` (run it on a laptop only if you change the painting: `pip install opencv-python-headless numpy`, then `python tools/make_khat_assets.py`).
- To go back to the earlier coloured designs, set `"style": "classic"` in `config.json`.

## Your paintings (assets/art)

`mehfil-e-ishq.jpg` (the moonlit mehfil you made in ChatGPT) is the background for every **ishq, husn, shokhi, intezaar, yaad and tanhai** sher — 24 of the 57. Each post zooms on a different part of it (her, him, both, the moon and dome, the arch, the flowers), so it doesn't repeat the same picture. Other moods (dard, zindagi, Kabir and Rahim's dohe…) use the designed themes until you add a painting for them.

**Add another painting:** make it in the same tool, save it as `.jpg` or `.png` in `assets/art/`, and add an entry to `art.json`: the file name, the moods it fits, and 4–6 `focus` points (`[x%, y%, label]` — where faces or the main subject are). If two paintings share a mood, each post picks one of them.

Prompts that match the first painting's style (paste into ChatGPT, one at a time; ask for a vertical 2:3 image, no text):

| Moods | Prompt |
| --- | --- |
| dard | Same warm, detailed painterly Mughal-era style as my moonlit mehfil image. A young man in a sherwani sitting alone on the steps of an old haveli at night, light rain, one oil lamp flickering beside him, a torn letter in his hand, deep blue and amber tones. Vertical 2:3, no text. |
| zindagi, naseehat (Kabir, Rahim) | Same style. An old weaver with a white beard working at a wooden handloom under a huge banyan tree in a village at golden hour, a few villagers sitting and listening, dust in the sunlight. Vertical 2:3, no text. |
| umeed, ruhaniyat, watan | Same style. Sunrise over the Yamuna in old Delhi, domes, minarets and temple spires on the same skyline, a boy flying a kite from a rooftop, soft gold and rose sky. Vertical 2:3, no text. |
| adab | Same style. A candle-lit mushaira in a Mughal courtyard, an elderly poet in a white angarkha reciting from a diary, listeners on carpets with paan and lanterns. Vertical 2:3, no text. |
| dosti | Same style. Two friends laughing over cups of chai on the terrace of an old haveli at dusk, kites in the sky, pigeons on the parapet. Vertical 2:3, no text. |

Then add, for example: `{"file": "barsaat.jpg", "moods": ["dard"], "focus": [[50, 55, "him"], [70, 60, "lamp"], [50, 30, "rain"], [50, 50, "full"]]}`.

**Channel graphics:** `python engine/brand.py` writes `profile-picture.png`, `youtube-banner.png` (text kept inside YouTube's desktop-safe middle strip) and `facebook-cover.png` into `out/brand/`. They use the page name, Hindi name and tagline from `config.json`, so run it again if you change the name.

Images made with ChatGPT carry "made with AI" credentials. Meta may show a small "AI info" label on posts made with them; that is expected for AI illustrations. Don't use paintings that look like real photos of real people.

## What runs by itself, and the one thing that doesn't

**Automatic:** picking the shayari, design, painting crop, music, caption, hashtags, Reel + Story on Instagram and Facebook, the YouTube Short, a weekly read of your Instagram stats (it posts more of the moods people save and share; report on the GitHub run page → Summary), and, when all 103 have been posted, starting again with the oldest (90+ days old) in a fresh design.

**Yours, about 15 minutes a day:** reply to comments in the first hour after 6 PM. Replies from a real person are what grow a page, so this stays human.

**Optional, once:** make 5 more paintings with the prompts in *Your paintings* so every mood gets one. **Optional, any time:** add more shayari to `data/shayari.json`, or record a voice note (`voice/<id>.m4a`); posts work fine without voice.

## Commands (if you run it on a laptop)

```bash
pip install -r requirements.txt && python -m playwright install chromium   # plus ffmpeg on PATH
python engine/main.py run --dry-run          # render next one, post nothing
python engine/main.py run --id ghalib-007    # render + post a specific one
python engine/main.py batch 7                # next 7 for YouTube
python engine/main.py status
```

## If something breaks
- The run turns **red** and GitHub emails you. Open the run → *Render and publish* step → read the `✗` line.
- `missing secret` → a secret name is wrong or missing.
- YouTube Short didn't appear → open your scenario in Make → *History* to see the error (most often the YouTube connection needs reconnecting).
- `(#10) / permission` errors → regenerate the token with all permissions from step 3.3.
- `Error validating access token` → you changed your Facebook password; redo step 3.4–3.5 and update `META_PAGE_TOKEN`.
- Instagram `ERROR` status → usually a temporary Meta issue; re-run the workflow with the same `id`.
- When every shayari has been posted, the bot restarts with the oldest ones (posted 90+ days ago) in a new design. If all were posted more recently than that, the run stops and asks for more shayari.

## Rules this engine follows on purpose
- **Copyright:** only out-of-copyright poets (in India, 60 years after the poet's death). No Faiz, Jaun Elia, Gulzar, Rahat Indori, Javed Akhtar, Bashir Badr, Ahmad Faraz etc. — their work is still protected.
- **Music:** generated from scratch; never add film songs.
- **Originality:** every post adds an original meaning, glossary and design; add your voice for full originality.
- **Instagram:** max 5 hashtags (platform limit).

---

## Earning (added 22 Dec 2026)

| Piece | What it does |
| --- | --- |
| `engine/gate.py` | GitHub starts jobs hours late, so the workflow fires hourly and this lets exactly one post a day through, live at 6 PM. |
| `clock.yml` | Starts the daily post and the replies every hour. It needs the environment `every-hour` with a 60-minute wait timer. If it ever stops: Actions → Hourly clock → Run workflow. |
| `shop` in `config.json` | Paste the book's Topmate link in `url`. From the next post, captions sell the book, and every third Reel ends on it. Empty = no selling. |
| `engine/growth.py` | Saves followers and Reel numbers to `state/growth.json` once a day. |
| `engine/website.py` | Builds a free website in `site/`. `site.yml` puts it on GitHub Pages after every post. One-time switch: repo Settings > Pages > Source > **GitHub Actions**. |

Check everything without posting: `python3 tests/test_money.py`

## Comment replies (added 22 Dec 2026)

`engine/replies.py` runs about once an hour (workflow "Reply to comments"). On the page's own Instagram Reels it thanks people, points to the book and notes poet requests (that poet is then posted next). Questions, complaints, sad or personal messages and tags are left for you. One reply per person per post. The wording is in `REPLIES`.

It needs one more permission on the Meta token: `instagram_manage_comments`. Make the token as in step 3 with that box ticked too, and replace the `META_PAGE_TOKEN` secret. Until then it does nothing.

Switch off: `auto_reply` → `"instagram": false` in `config.json`. Test: `python3 tests/test_replies.py`

## Reach update (27 Dec 2026)

Why: the first 8 Reels were watched for 2-4.5 seconds of 14, and 40-80% of people skipped them.

| Part | What it does | Switch in `config.json` |
|---|---|---|
| Short Reels | 7-8.5 s, bigger first line, whole sher up in about 3 s | `timeline()` in `engine/khat.py` |
| Library songs | Instagram Reels play a song Meta clears for this (`engine/songs.py`). Facebook, YouTube and Stories keep our tanpura | `songs` |
| Collab invite | Each Reel and card post invites these accounts. It shows on their profile only after they tap Accept | `collaborators` |
| Lunchtime cards | `cards.yml`: 3-4 sher for one feeling, 12:30-4:30 PM IST, Instagram and Facebook | `cards` |
| Numbers | Actions > **Stats report** > Run workflow (read-only) | - |

If Instagram refuses a song or an invite, the post still goes up without it.
