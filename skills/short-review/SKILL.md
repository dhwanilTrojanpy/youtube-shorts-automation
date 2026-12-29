---
name: short-review
description: "Reviews a finished Short with a swarm of fresh agents (hook, loop, sound, originality, facts, policy, one plain viewer), merges one fix list, has the builder fix it and reviews again until it passes or the round limit is reached. Use when the owner says review the Short, is it ready, or before any Short is delivered or uploaded."
---

# Short review

Run from the repo folder on `projects/<slug>/`. This is a gate: nothing is sent to the owner, packaged or uploaded until `SHORT_REVIEW.md` says PASS.

Reviewers see **finished files only**: `output/SHORT.mp4` (or frames from it), `output/SHORT_first.jpg`, `output/contact_sheet.jpg`, `output/SHORT_plays_twice_phone.mp4`, `output/cover.jpg`, `output/covers/covers_sheet.jpg`, `output/COVER.json`, `output/SHORT_CHECK.json`, `work/mix/MIX.json`, the transcript from `tools/short_listen.py`, `script.json` and `sources.md`. They do not see the builder's notes or reasons.

## One round

1. Start one fresh subagent per seat in `config/swarm.json` (`review_swarm`: critics, checkers, viewers), each with its persona from `agents/`. They answer in JSON and do not see each other.
2. `fact-and-fairness-checker` opens each source and checks every spoken and printed claim, the title and the cover words. `policy-officer` runs the pass-or-fail list in `docs/rules/01_HOW_SHORTS_SPREAD.md` part 5, one line per item.
3. `swarm-chair` computes the weighted score from `rubric_weights`, lists blockers (any veto, any WRONG or NOT FOUND, any policy FAIL), and merges one fix list, ordered by the viewer's answers. It writes `projects/<slug>/SHORT_REVIEW.md` with: the verdict, the score table, each blocker with its evidence, the fix list, and what no reviewer could check (for example: nobody listened).
4. **PASS** needs every number in `review_swarm.pass` and zero blockers.

Four things are judged by name in every round (`docs/rules/04_STORY_METHOD.md` 4.4a, 4.8 and 4.9). They change no weight and no pass mark:
- **The first frame as a cover**, in the "hook" item: `output/SHORT_first.jpg` is looked at as a still at phone size. It must be the strongest picture of the Short and be clear with the sound off: the subject reads and the on-screen words read in under a second. `SHORT_REVIEW.md` says what a viewer sees in it. In the swipe feed this frame is the only cover there is.
- **The cover**, in the "title and cover" item: `output/cover.jpg` and `output/covers/covers_sheet.jpg` are judged at the small size on the sheet. One clear subject, two to four words that raise a question the video answers, nothing the story does not say, and `output/COVER.json` says PASS. A missing or failed cover check is a blocker.
- **Seconds 5 to 10**, in the "holds to the end" item: a new picture and a new piece of the story must land there. `SHORT_REVIEW.md` names the line and the picture in that window.
- **The last line**, in the "loop" item: it gives a reason to stay, or makes the first shot mean something new. `SHORT_REVIEW.md` quotes it and says which.

## The loop

- On FAIL, the builder (`/make-short`) applies the fix list, top first, re-runs the checks the fixes touch, and a **new** set of reviewers runs the next round. Reviewers never review their own earlier round.
- Stop after `max_rounds` (2 by default). Stop early if the score drops. In both cases report to the owner what is still open; do not keep polishing.
- A fix that would break the fairness rule or a platform rule is never applied, whatever it would do for the score.

## Then
Gate B: `/fact-check-story projects/<slug>` on the finished file. Then the owner watches. On a server that is `deploy/approval.py request projects/<slug> --kind short`.
