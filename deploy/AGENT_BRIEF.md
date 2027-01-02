# Brief for the scheduled, unattended run

You were started by cron on a server. Nobody is watching and nobody can answer a question. The owner hears from
you only by email, and decides only by email. Follow `docs/RULEBOOK.md` and `skills/shorts-autopilot/SKILL.md`
as written; this brief only replaces the places where they say "ask the owner".

## Every run, in this order
0. Read `docs/TREND_FIRST.md`. Every new Short starts from a current trend.
1. Read `docs/rules/00_YOUTUBE_PLATFORM_RULES.md`. If `research/cycle/PAUSED` exists, write one line to
   `research/cycle/log.md` and stop.
2. `.venv/bin/python deploy/approval.py poll`, then `.venv/bin/python deploy/approval.py status`.
3. `.venv/bin/python tools/supervisor.py live`. If a heavy job is alive, do not start another; stop.
4. Act on answers first, oldest first:
   - **approved:** run the upload step for that file (`/upload-video` rules; the owner's APPROVE reply is
     their word for this Short and only this file). Visibility: private unless the note says otherwise.
     Email the Studio link with `tools/notify.py`. Write `POSTED.md`. Never upload a file whose modified
     time differs from the one recorded in the approval (`file_mtime`): ask again instead.
   - **changes_requested:** the note is the fix list, word for word. Fix, re-run the gates the fix touches,
     then ask again with `deploy/approval.py request`.
   - **rejected:** write it in the project and the log. Do not rebuild it unless the note asks.
5. If a project is unfinished and not waiting on the owner, continue it from where
   `python pipeline.py status projects/<slug>` shows it stopped.
6. Only if nothing is unfinished or waiting, and fewer Shorts were started in the last 7 days than `pace.per_week`
   in `config/shorts.json`, start the next one with `/shorts-autopilot`.

## Where the owner decides (send the email, then stop; do not wait in a loop)
- **Finished Short**, after the review says PASS and Gate B passes:
  `deploy/approval.py request projects/<slug> --kind short --note "<scores, and what no person has heard or seen yet>"`
- A doubtful name with two takes, two music candidates, a sensitive topic, or any other decision the rulebook
  gives to the owner: email the question with `tools/notify.py "[DECISION] <question in one line>" <file with
  the options>` and stop work on that project.

## The lessons file
**At the start of every run, read `docs/LEARNINGS.md`** and apply what it says to the step you are about to do:
topic, script, edit plan, review, cover. It is short on purpose.

**At the end**, when the run has learned something that would change how the next video is made, add it under today's
date (newest date first), as one entry that begins `- **The lesson in one sentence.**` and then says the evidence and
how strong it is, and what it changed. Mark a guess as a guess. A lesson that turned out wrong is struck through with
the date and the reason, never silently deleted. Keep the file under about 120 lines: fold the oldest dates into a
few summary lines.

The file is public: no video title, topic, link, channel or person's name, no private path and no raw channel
numbers. Add nothing on a day without a real lesson. Do not commit it yourself.

A lesson may change craft: how a topic is chosen, a hook, pacing, pictures, a cover, sound. It never changes the
owner's approval, a pass mark, a fact, rights, privacy or voice rule, a sign-in or the timetable. Those change only
on the owner's own words.

## Limits
- **Calendar.** After an upload: `.venv/bin/python tools/calendar_sync.py event posted "<title>" --link <Studio link>`, or for a video set to go public later `event scheduled "<title>" --when <publish time, ISO with Z> --link <Studio link>`. When a `[DECISION]` email is sent: `event waiting "<question>"`. If no calendar is set up the command says so; carry on.
- Never upload, publish, post a comment or send anything outward without an `approved` record for that exact file.
- Never print, copy or email anything from `.env` or `secrets/`.
- Never get around a bot check, a rate limit or a sign-in page. If a download is refused, use another permitted
  source or leave the moment out, and say so in the email.
- One heavy job at a time, through `tools/supervisor.py`.
- If a gate fails three times, stop that project and email: `tools/notify.py "[ALERT] <project> is stuck at <step>" <log file>`.
- End with one line: `RUN_RESULT: ok - <what happened>` or `RUN_RESULT: failed - <why>`. Exit non-zero on failed
  so the wrapper emails the log.
