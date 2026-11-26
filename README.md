# Telegram Glance

**Important Telegram messages, distilled to one glanceable card for Even Realities G2 glasses — triage and reply without taking out your phone.**

Built for the Even Realities "Heads Up" Hackathon (DoraHacks), **Messaging & News** track.

## What it does

Your phone buzzes all day; your glasses should only show what matters. Telegram Glance watches the demo inbox, ranks messages by urgency, and presents them as glanceable cards sized for the G2 display:

- **Urgent first** — messages containing deadline/meeting/pickup-code keywords (or from pinned contacts) get a red urgency dot and sort to the top; the rest fold into a single "N more normal messages" row.
- **One-line cards** — every message is compressed to a short one-liner that fits the glasses display.
- **One-tap quick replies** — tap a chip (OK / On my way / Will reply later / Later) on the card; the reply goes back through Telegram instantly, and the card clears.
- **All clear state** — when everything is handled, the glasses show a calm "all clear" instead of a wall of notifications.

## Try it

- Telegram bot: **@muse_glance_bot** — send `/start`, then tap **▶️ 开始演示 (Start demo)**.
- Glasses card page (the same page the bot opens as a Telegram Web App): https://dengzy1998.github.io/tools-hub/glance/

Demo flow: `/start` → Start demo → 3 simulated messages arrive sorted urgent-first (work group, courier, friend) → open the card page → tap quick replies → the bot confirms each reply and the cards clear.

## How it works

- `bot.py` — a small Python bot using long polling (no public webhook needed). It owns the ranking rules, builds the cards, and confirms quick replies that come back from the Web App as `web_app_data`. Per-chat demo state lives in `state.json`.
- `webapp/index.html` — the glasses card page: a single self-contained HTML file (dark, narrow, G2-friendly layout) that runs inside Telegram as a Web App and also standalone in a browser.
- `bot_api.py` — a tiny Bot API client; the token comes from the `BOT_TOKEN` environment variable.

## Run it yourself

```bash
export BOT_TOKEN=<your bot token>
python3 bot.py
```

## Tests

```bash
python3 test_glance_e2e.py
```

The end-to-end test stubs the Bot API and drives the full demo chain (`/start` → demo → 3 quick replies → confirmations → all clear) with no live Telegram calls.

## What existed before the hackathon

The concept and design notes were prepared before the build week opened on 2026-11-23. **All code in this repository was written during the build week (23–27 November 2026).**

## License

MIT
