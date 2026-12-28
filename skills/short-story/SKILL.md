---
name: short-story
description: "Picks one story Short with the topic swarm, then writes it: sources, pictures list, hook, script, lines for the voice, and the upload sheet. Use when the owner says write a Short, next Short, pick a Shorts topic, or after /shorts-radar."
---

# Short story

Run from the repo folder. Read first: `docs/rules/00_YOUTUBE_PLATFORM_RULES.md`, `docs/rules/04_STORY_METHOD.md` (all of it), and the pass-or-fail list in `docs/rules/01_HOW_SHORTS_SPREAD.md` part 5.

**Trend first.** Before choosing anything here, read `docs/TREND_FIRST.md` and apply it: start from what is trending on YouTube now, name three trends with examples and why they move, then find this channel's angle on one. Borrow the mechanism, never a specific video.

## Phase 1: the topic swarm

1. Load the newest `research/topics/*_short_candidates.json` and its numbers. If there is none, run `/shorts-radar` first.
2. Read the first line and last line of the last six Shorts in `projects/` (their `lines.json`). The new one must not share a hook shape with the last three.
3. Start one fresh subagent per seat in `config/swarm.json` (`topic_swarm.seats`), each with its persona from `agents/<seat>.md`, the candidates and the numbers. Seats answer in JSON and do not see each other's answers.
4. Where two seats differ by 3 points or more on a candidate, show each the other's reason once and let them answer again.
5. Give all answers to `swarm-chair`. It applies the vetoes (`hard_veto`), the weights and the pass mark, and writes the ranking.
6. A candidate goes forward only if it passes all seven tests in 4.2 and no seat vetoed it. Search YouTube for its title and subject (`.venv/bin/python tools/short_unique.py projects/<slug> --search`); if a Short already tells it from this side, take another side or the next candidate.
7. Write `projects/<slug>/TOPIC.md`: the story in one sentence, each seat's score and reason, the vetoes, why this angle is new.

If nothing passes, say so and stop. A weak Short costs more than a missed day.

## Phase 2: sources and pictures (before any writing)

8. Collect sources, primary first: `tools/capture_page.py` for pages, `tools/media.py` and `tools/footage.py` for pictures and clips with their licence. Everything goes in `projects/<slug>/reference/` and is listed in `reference/INDEX.md`.
9. Write `sources.md` (claim, source, date, grade) and `PICTURES.md` (for each planned line: file, source, licence, what is cut away and why). A story with no usable real picture is dropped or told on drawings that are labelled as drawings.

## Phase 3: the script

10. Follow 4.5 in order: last line, first line, middle, cut to length, read aloud, names.
11. Write `SCRIPT_DRAFT.md` (the lines with their pictures and the reason for each), `lines.json`, `VOICE.md` (names with respellings, and which lines get two takes for the owner to pick), and `script.json` (title, description in the order of 4.9, hashtags, tags, sources, `kind: "story-short"`, `hook_shape`, `engine`, `palette`, and `guard_words`: the names and numbers that must be heard right).
12. Run the line rules as a checklist and write the result at the end of `SCRIPT_DRAFT.md`.

## Then
Gate A: `/fact-check-story projects/<slug>`. No voice is made before it passes. Then `/make-short projects/<slug>`.
