# Working in this repo

This repo makes story Shorts for a YouTube channel. Read these before doing anything:

1. `docs/rules/00_YOUTUBE_PLATFORM_RULES.md`: beats every creative rule.
2. `docs/RULEBOOK.md`: the numbered procedure. Each step names its rule, its tool or skill, its gate and the file it leaves.
3. `docs/rules/04_STORY_METHOD.md`: topic tests, hook rules, script procedure.

## Rules that never bend
- **Trend first:** every choice of topic, opening, title, cover, tags or post starts from what is trending on YouTube now (Shorts most of all), then finds this channel's angle on it. Rule and pass-or-fail check: `docs/TREND_FIRST.md`.
- **Fairness:** no topic, title, cover, line or picture pairing may read as an accusation or claim more than the record shows.
- **Nothing is uploaded, posted or sent outward without the owner's word for that Short.** With no answer on visibility, an upload is private.
- **Original only:** own script, own structure, real credited material. Nothing is copied from a trending Short. No AI pictures or clips of real people or events.
- **Voice and music only.** No sound effect on a cut. Music is licensed and the licence line is kept.
- **Gates are gates:** no voice before Gate A passes; nothing delivered before `/short-review` says PASS.
- **Keys and sign-ins** live in `.env` or `secrets/`. Never ask for them in chat, never print them, never commit them.
- **Never get around** a bot check, a rate limit, a paywall or a sign-in page.
- **One heavy job at a time** (voice, render): check `tools/supervisor.py live` first.
- `projects/`, `research/`, `data/`, `assets/voices/` and `assets/music/library/` are never committed.

## How to work
- Run steps through `python pipeline.py run <step> projects/<slug>`; `python pipeline.py list` shows them all.
- Every timing in a props file comes from `voice_times.json`, never from a typed number.
- Look at stills before a full render. Watch the plays-twice file before calling a loop clean.
- Report what was measured and what no person has seen or heard yet. Do not round a machine check up to "verified".
