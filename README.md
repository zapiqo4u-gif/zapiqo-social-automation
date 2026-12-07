# Zapiqo Social Automation

Makes Zapiqo ad reels by itself and posts **2 reels a day** to the **Zapiqo Facebook Page** and **Instagram @zapiqo4u**
(reel + story on both). Runs on GitHub Actions — laptop and Claude Code can be off.

| When (IST) | What |
|---|---|
| ~10:45, 16:45, 22:45, 04:45 | `make.yml` makes 1 reel and keeps 2 story + 2 poster reels ready (GitHub release "stock") |
| ~08:15 | `publish.yml` posts a **story reel** (Gemini script + voice-over) |
| ~18:15 | `publish.yml` posts a **poster reel** (animated mock-up, music) |

Languages rotate Hindi / English, 1 Kannada reel a week. Every caption: hook, benefits, WhatsApp +91 99021 30982,
zapiqo.com, keywords and up to 12 hashtags.

## Switches (Settings → Secrets and variables → Actions → Variables)
- `AUTO_POST` = `on` / `off` — master switch for posting (off = nothing goes out)
- `FB_ENABLED`, `IG_ENABLED`, `STORIES` = `true` / `false`
- `STOCK_TARGET` (default 2), `MAKE_PER_RUN` (default 1)

## Secrets
`GEMINI_API_KEY`, `FB_PAGE_ID`, `FB_PAGE_TOKEN` (never expires), `IG_USER_ID`.

## Run by hand
Actions → "Post reel (FB + IG)" → Run workflow (tick *force* to post while AUTO_POST is off).
Local preview: `python zs.py local story` → `output/preview/`.

State (what was posted, topic rotation) is in `state/`; credits in `CREDITS.md`.
