---
name: shorts-radar
description: "Finds what Shorts in the channel's niche are getting unusual reach right now, and turns that into 6 to 10 original story candidates with numbers. Use when the owner says shorts radar, what is trending in Shorts, find Shorts topics, or before /short-story."
---

# Shorts radar

Run from the repo folder. Read `docs/rules/00_YOUTUBE_PLATFORM_RULES.md`, then `docs/rules/01_HOW_SHORTS_SPREAD.md` part 4 and `docs/rules/04_STORY_METHOD.md` 4.2 and 4.3.

The radar is for learning the **shape** of what works. Nothing is downloaded, and no title, line, picture or structure is copied. A candidate that only repeats a trending Short fails test 6.

**Trend first.** Before choosing anything here, read `docs/TREND_FIRST.md` and apply it: start from what is trending on YouTube now, name three trends with examples and why they move, then find this channel's angle on one. Borrow the mechanism, never a specific video.

## Steps

1. **Policy.** `.venv/bin/python tools/policy_watch.py`. If a rule changed, read it before going on.
2. **Outliers.** `.venv/bin/python tools/shorts_radar.py <channel-key>`. It reads public pages slowly and stops at a bot check or a 429. Never get around either; the next run carries on. Output: `research/reach/<date>_<channel-key>_radar.md`.
3. **News.** `.venv/bin/python tools/news_radar.py --youtube`. Keep stories confirmed by 3 or more outlets.
4. **Read the outliers for shape.** For each one write three things: the known subject, the claim that reverses it, and whether it stands alone. Compare with "What the winners share" in `docs/rules/02_WHAT_WINS_NOW.md`. If the scan is more than 14 days old, write a new dated section under it; do not overwrite the old one.
5. **Write 6 to 10 candidates** into `research/topics/<date>_short_candidates.json`: `[{"topic": "...", "wiki": "<Wikipedia article title>", "query": "<YouTube search words>", "one_sentence": "...", "known_door": "...", "held_reason": "...", "first_line": "...", "last_line": "...", "primary_source": "...", "home_or_world": "world"}]`. Keep the mix in `config/shorts.json` (`story_mix`). At least half must come from renowned events or objects, not from this week's news.
6. **Numbers.** `.venv/bin/python tools/topic_check.py research/topics/<date>_short_candidates.json`.
7. **Report** the candidates in a table: one sentence, known door, numbers, the primary source, and which hook shape (4.4) it would use. Say plainly what the radar could not read.

## Never
- Never copy a trending Short's words, pictures or order.
- Never use a candidate whose only source is another video.
- Never pick a story about a private person, a minor, or a tragedy told as entertainment.
