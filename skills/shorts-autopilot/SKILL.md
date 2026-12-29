---
name: shorts-autopilot
description: "Runs the whole Shorts workflow for one Short: radar, topic swarm, sources, script, Gate A, build, review loop, Gate B, then stops for the owner. Use when the owner says make a Short end to end, run the Shorts workflow, or on a schedule."
---

# Shorts autopilot

Follow `docs/RULEBOOK.md` from step 1 to step 17, in order. Each step has a skill or a tool; use it, do not improvise a replacement.

1. `/shorts-radar` (steps 1 to 4).
2. `/short-story` (steps 5 to 7).
3. `/fact-check-story projects/<slug>` (step 8, Gate A). On FAIL fix the script and check again. Two failures in a row: stop and report.
4. `/make-short projects/<slug>` (steps 9 to 14).
5. `/short-review projects/<slug>` (step 15), with its fix loop.
6. `/fact-check-story projects/<slug>` on the finished file (step 16, Gate B).
7. **Stop for the owner** (step 17). Send the phone file and the plays-twice file, the scores, and what no person has heard or seen. On a server: `.venv/bin/python deploy/approval.py request projects/<slug> --kind short --note "<scores and open points>"`, then end the run.

**Trend first.** Before choosing anything here, read `docs/TREND_FIRST.md` and apply it: start from what is trending on YouTube now, name three trends with examples and why they move, then find this channel's angle on one. Borrow the mechanism, never a specific video.

## When a Short fails: a new topic, then the best of the day
The pass mark is `review_swarm.pass.weighted` in `config/swarm.json`; a run never changes it (`short_attempts.py mark <score>` answers pass or not). A failed Short does not end the day: up to three are built and reviewed, each on a new topic, and the first that passes is queued. If none passes, the best of them goes up.
1. Before naming any topic: `.venv/bin/python tools/short_attempts.py status` (stop if it says no) and `... dropped` (never pick one of these, or a re-angle of one).
2. For the topic you want: `.venv/bin/python tools/short_attempts.py lookalikes "<search words>" "<other words>" --out projects/<slug>/TOPIC_LOOKALIKES.md`. It lists what YouTube's own search shows. Read every title. Three or more videos that tell the same story from the same side: take another topic, or another side of it. Do this before the script, not after the review.
3. `.venv/bin/python tools/short_attempts.py start "<topic>" --slug <slug>`, then build as usual.
4. If the review is still under the pass mark after its allowed rounds: `.venv/bin/python tools/short_attempts.py drop "<topic>" --why "<gate and score>" --score <the last round's weighted score> --slug <slug> --links "<look-alikes found>"`. Keep the finished file: it may still be the day's best.
   If the Short cannot go up at all (a WRONG or NOT FOUND fact, a policy or copyright block, or a file that fails `short_check.py` or `short_listen.py` three times): the same command with `--blocked` instead of `--score`. A blocked Short is never posted and does not use up one of the three.
   A topic dropped at the topic check, before any voice or build: `--quick` instead of `--score`.
5. If the drop answers that another attempt may start, go back to the radar's candidates (or run the topic step again), choose a **different** trend-based story that suits the channel, and build it.
6. If it answers no: `.venv/bin/python tools/short_attempts.py best`. It names the highest-scoring Short of the day that may go up. Queue that one as it is (no new edit), say in its `upload.json` notes for the owner that it is the best of the day with its real score, then `.venv/bin/python tools/short_attempts.py queued --best <slug>`. Only if `best` says there is none: `.venv/bin/python tools/short_attempts.py giveup` and end the run as failed, with every attempt's score in the result line.
7. When a Short passes and is queued: `.venv/bin/python tools/short_attempts.py queued`.
Limits are in `config/shorts.json` under `attempts`: 3 built Shorts a day, 3 blocked ones, no new attempt after the hour in `last_start`, a dropped topic rests for 7 days.

## Where the owner decides
- A doubtful name: short takes to pick from.
- The music, when there are two candidates.
- Whether to post, and at which visibility. With no answer, nothing is posted.

## Never
- Never upload, post or send anything outward without the owner's word for this Short.
- Never get around a bot check, a rate limit or a sign-in page.
- Never start a second heavy job while one is alive (`tools/supervisor.py live`).
- Never use a picture, clip or track without its licence line in the project.
