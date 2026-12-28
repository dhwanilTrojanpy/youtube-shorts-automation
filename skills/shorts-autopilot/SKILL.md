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

## Where the owner decides
- A doubtful name: short takes to pick from.
- The music, when there are two candidates.
- Whether to post, and at which visibility. With no answer, nothing is posted.

## Never
- Never upload, post or send anything outward without the owner's word for this Short.
- Never get around a bot check, a rate limit or a sign-in page.
- Never start a second heavy job while one is alive (`tools/supervisor.py live`).
- Never use a picture, clip or track without its licence line in the project.
