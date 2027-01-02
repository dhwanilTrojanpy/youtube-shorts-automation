# youtube-shorts-automation

A Claude Code plugin, and the toolbox it drives, for making **story Shorts** (vertical videos of 25 to 45 seconds): one strange, true act, paper or place, told with real material, with the reason held to the end. It covers the whole path: finding what is spreading in your niche, choosing a story nobody tells from your side, writing the hook and script, building the picture on a paper-fold engine, mixing a seamless loop, review, and an upload that waits for your word.

It is the sister of [youtube-long-form-automation](https://github.com/dhwanilTrojanpy/youtube-long-form-automation) and can be used alone.

Three ideas run through it:

1. **Learn the shape of a trend, never copy it.** The radar finds Shorts that got three times their channel's usual views and asks what they share. The story, words, pictures and structure are always your own. That is also what YouTube's 2026 rule on mass-produced content asks for.
2. **Every step has a written rule and a gate.** Hook rules, script procedure, the monetization checklist, the loop: each is a numbered rule with a check, so nothing is left to taste.
3. **Every step also runs alone.** `python pipeline.py run <step>` runs one step, so you can use only the radar, only the loop mix, or only the checks.

| | | | |
|---|---|---|---|
| ![The strip, folded](docs/img/fold_45.jpg) | ![First panel open](docs/img/fold_150.jpg) | ![Second panel](docs/img/fold_280.jpg) | ![Third panel](docs/img/fold_400.jpg) |

These frames were rendered by this repo from `examples/fold-demo/props.json`. The pictures are drawn placeholders; your real, credited photos go there.

---

## Contents

- [What it makes](#what-it-makes)
- [How Shorts spread, in one table](#how-shorts-spread-in-one-table)
- [The hook](#the-hook)
- [Staying monetizable](#staying-monetizable)
- [How it works](#how-it-works)
- [Install](#install)
- [Make a Short](#make-a-short)
- [Run one step alone](#run-one-step-alone)
- [The picture engines](#the-picture-engines)
- [The two swarms](#the-two-swarms)
- [Run it on a server](#run-it-on-a-server)
- [The rule files](#the-rule-files)
- [What each tool does](#what-each-tool-does)
- [Folder map](#folder-map)
- [Honest limits](#honest-limits)
- [Licence and material](#licence-and-material)

---

## What it makes

A story Short has one made object that opens: a folded strip of paper, a crate, a letter under a torch, or a walk through a room. Real photos, pages and short clips sit *on* that object with their source. Words are printed inside the picture. A soft narrator tells the story; one piece of licensed music sits under the voice; nothing else makes a sound. The last word runs into the first, so the Short loops without a seam.

| It is | It is not |
|---|---|
| A person facing a decision, with the reason held to the end | A topic label ("How AI is changing X") |
| Complete by itself | A teaser that holds the answer for a long video |
| Real, credited material plus drawings labelled as drawings | Someone else's clip with a voice on top |
| A new angle | A trend copied because it is getting views |

![The room engine](docs/img/room_60.jpg)

## How Shorts spread, in one table

The full research, with sources and dates, is [docs/rules/01_HOW_SHORTS_SPREAD.md](docs/rules/01_HOW_SHORTS_SPREAD.md). The order below is a reading of the evidence; YouTube has not published a ranking.

| # | Signal | What it means for the making |
|---|---|---|
| 1 | They stay instead of swiping | The first frame and first word carry the decision |
| 2 | They keep watching | Every line adds a fact; a clean loop pushes past 100% |
| 3 | They are satisfied | The payoff answers the hook, in the Short |
| 4 | Topic fits the viewer | Stay in one subject area so the feed learns who to show it to |
| 5 | The channel is original | A gate, not a score: failing it lowers reach for everything |
| 6 | Freshness | News helps through a side door: "why could this happen", not "what happened" |

Little or no evidence of a direct effect in the swipe feed: posting hour, hashtag count, daily volume, subscriber count, the cover.

### Covers

The swipe feed plays the video, so there the **first frame** is the cover: it holds the strongest picture and is clear with the sound off. A cover picture is what people see in search, in Shorts shelves and on the channel's Shorts tab, small, with the title over its bottom quarter. So every Short gets:

1. **Three ideas that really differ**, written in `projects/<slug>/cover_plan.json`: one real, licensed picture each, one clear subject shown large, two to four big words that raise a question the video answers.
2. **A fresh reviewer's pick**, made from a sheet that shows the three at phone size (`tools/short_cover.py make`, then `pick`).
3. **A check that must pass** (`tools/short_cover.py check`): size, word count, readable at 120 px wide, words and subject inside the safe area, nothing lying over the words, every cover word found in the script, title or description, licence and source recorded, and a layout, picture and first word unlike the last covers. `tools/short_queue.py add` refuses a Short without it (`config/shorts.json`, `cover.needs_check`).

The upload sets the cover once YouTube has finished processing the video. If that does not work, the owner's calendar entry names the file to set in Studio, and the video upload is never repeated or held back. Letters are set in Anton (`assets/fonts/`, SIL Open Font License).

What the latest scan of winners found is in [docs/rules/02_WHAT_WINS_NOW.md](docs/rules/02_WHAT_WINS_NOW.md). It dates quickly. `/shorts-radar` writes a fresh one for your niche.

## The hook

From [docs/rules/04_STORY_METHOD.md](docs/rules/04_STORY_METHOD.md), part 4.4:

- The first frame is the strongest real picture, already moving. No logo, greeting or fade.
- The first spoken word is part of the story.
- The first line is a true, specific statement about a person, with a gap in it. Not a question.
- Two to four words of it are on screen from frame 0.
- It never promises what the Short does not show.

Six hook shapes keep those rules (the odd order, the number with a person, the object, the last minute, the reversal, the rule). A Short never uses the shape of the last three, and `tools/short_unique.py` checks it.

## Staying monetizable

YouTube's rules are in [docs/rules/00_YOUTUBE_PLATFORM_RULES.md](docs/rules/00_YOUTUBE_PLATFORM_RULES.md) and the Shorts checklist is part 5 of [01_HOW_SHORTS_SPREAD.md](docs/rules/01_HOW_SHORTS_SPREAD.md). The policy seat runs it one line at a time on every finished Short. In short:

| Rule | How this repo keeps it |
|---|---|
| Own story, adds meaning | Script written from sources, never read from an article; Gate A |
| Not a slideshow, not a template | New object, palette, music, hook shape and ending each time; `tools/short_unique.py` |
| Clips are evidence, not the show | Real material sits on our own made object, with a source line |
| No realistic fake pictures | No AI pictures or clips of real people or events; drawings are labelled |
| Music cleared | Licensed tracks only, licence line kept with the project |
| Under 60 seconds with third-party material | `config/shorts.json` caps length at 58 s; one claim blocks a longer Short |
| Fair to people | The fairness rule and two fact-check gates |
| Proof of work | Scripts, sources and project files are kept for every Short |

`tools/policy_watch.py` re-reads YouTube's policy pages and flags changes. Thresholds for joining the Partner Program change; read the dated table in the research file and check YouTube's own page before relying on it.

## How it works

```
radar ─ candidates ─ topic swarm ─ sources + pictures ─ script ─ GATE A (facts)
                                                                     │
   owner watches ─ GATE B ─ review swarm ⇄ fixes ─ checks ─ cover ─ finish ─ mix ─ render ─ voice
        │
     upload (private unless told otherwise) ─ numbers at 48 h, 7 d, 28 d
```

The whole procedure, with every gate and the file each step leaves, is [docs/RULEBOOK.md](docs/RULEBOOK.md).

## Install

You need a Mac or Linux machine, [ffmpeg](https://ffmpeg.org), [Node.js](https://nodejs.org) 20 or newer and [Claude Code](https://code.claude.com/docs).

```bash
git clone https://github.com/dhwanilTrojanpy/youtube-shorts-automation.git
```

```bash
cd youtube-shorts-automation && ./setup.sh
```

`setup.sh` keeps everything inside the folder: a Python 3.12 environment in `.venv`, a second one in `.venv-tts` for the expressive voice (about 2 GB with PyTorch), the Kokoro voice model in `models/`, the Remotion packages in `remotion/node_modules`, and the skills and review seats in `.claude/`. The only things outside are `uv` in `~/.local/bin` if it is missing. It is safe to run again.

```bash
.venv/bin/python pipeline.py doctor
```

Then set your channel: copy `config/channels/your-channel.json`, name it for your channel, put that name first in `config/channel.json`, and set the corner mark in `remotion/src/channelBrand.ts`.

As a plugin only (skills and seats, without the tools): `/plugin marketplace add dhwanilTrojanpy/youtube-shorts-automation`, then `/plugin install youtube-shorts-automation`.

## Make a Short

Open Claude Code in the folder.

| Say | What happens |
|---|---|
| `/shorts-radar` | Policy check, outlier Shorts in your niche, news, and 6 to 10 original candidates with numbers |
| `/short-story` | The topic swarm picks one; sources and pictures are collected; hook, script and upload sheet are written |
| `/fact-check-story projects/<slug>` | Gate A. No voice is made before it passes |
| `/make-short projects/<slug>` | Voice, picture timed to the measured voice, loop mix, delivery files, three cover ideas with one picked and checked, machine checks |
| `/short-review projects/<slug>` | Seven fresh agents review; fixes; review again, two rounds at most |
| `/upload-video projects/<slug>` | Only after you say so for this Short |
| `/shorts-autopilot` | All of the above for one Short, stopping for you before anything is posted |

## Run one step alone

```bash
.venv/bin/python pipeline.py list
```

```bash
.venv/bin/python pipeline.py show mix
```

```bash
.venv/bin/python pipeline.py run check projects/my-short
```

Tool steps run by themselves. Agent steps print the prompt for Claude Code, or start it with `--agent`. `pipeline.py status projects/<slug>` shows which steps have left their file.

## The picture engines

All are Remotion compositions at 1080 x 1920, 30 fps, driven by one props file. Details: [docs/FOLD_ENGINE.md](docs/FOLD_ENGINE.md). The design reasoning: [docs/rules/03_EDITING_LANGUAGE.md](docs/rules/03_EDITING_LANGUAGE.md).

| Engine | The object | Demo |
|---|---|---|
| `FoldStrip` | A strip of paper that opens panel by panel, hinges touching | `examples/fold-demo/props.json` |
| `FoldCrate` | A crate whose sides fall open | props described in the file's header |
| `FoldTorch` | A dark page read by a moving torch | props described in the file's header |
| `RoomWalk` | A walk through a room with words on its walls and floor | `examples/room-walk-demo/props.json` |

```bash
cd remotion && npx remotion still src/index.ts FoldStrip ../out.png --props=../examples/fold-demo/props.json --frame=150
```

Each engine stops with a plain message when a timing is wrong (a panel still swinging when its text is due, a line that does not fit), instead of rendering something broken.

## The two swarms

Personas are in `agents/`; weights, vetoes and pass marks in `config/swarm.json`. `python pipeline.py swarm list` prints them.

| Seat | Owns | Topic | Review |
|---|---|---|---|
| swipe-judge | The first two seconds | yes | yes |
| loop-judge | Held to the end, and the join | yes | yes |
| share-judge | Would someone pass it on | yes | |
| originality-judge | Is the angle new | yes | yes |
| record-keeper | Can it be proven and shown fairly (veto) | yes | |
| ad-safety-officer | Policy and advertiser risk (veto) | yes | |
| sound-critic | Every word heard, licensed music, silent join | | yes |
| fact-and-fairness-checker | Every claim against its source | | yes |
| policy-officer | The monetization checklist, line by line | | yes |
| viewer-thumb-scroller | When a real viewer would swipe | | yes |
| swarm-chair | Vetoes, weights, one fix list | yes | yes |

A Short passes review at a weighted 7.8 with the hook at 8 or more and no blocker (`config/swarm.json`). The loop stops after two rounds or when the score drops.

## Run it on a server

`deploy/` holds cron jobs, email alerts and approval by email, so a server can make Shorts and send each one to you. You reply APPROVE, CHANGES or REJECT; nothing is posted without APPROVE for that exact file. See [deploy/README.md](deploy/README.md).

## The rule files

| File | What it holds |
|---|---|
| [docs/RULEBOOK.md](docs/RULEBOOK.md) | The numbered procedure and the standing rules |
| [docs/LEARNINGS.md](docs/LEARNINGS.md) | Dated lessons from research, reviews and the first numbers: what was learned, the evidence, what it changed |
| [00_YOUTUBE_PLATFORM_RULES.md](docs/rules/00_YOUTUBE_PLATFORM_RULES.md) | YouTube's rules by department. Beats everything else |
| [01_HOW_SHORTS_SPREAD.md](docs/rules/01_HOW_SHORTS_SPREAD.md) | The feed, the 2026 originality change, view counting, signals, monetization checklist, sources |
| [02_WHAT_WINS_NOW.md](docs/rules/02_WHAT_WINS_NOW.md) | A dated scan of winning and weak Shorts and what each group shares |
| [03_EDITING_LANGUAGE.md](docs/rules/03_EDITING_LANGUAGE.md) | The fold as an editing language: grid, timing, text, devices |
| [04_STORY_METHOD.md](docs/rules/04_STORY_METHOD.md) | Topic tests, hook rules and shapes, script procedure, look, sound, title, measuring |
| 05, 06, 08, 09, 10 | Voice, music, description, distribution, comments (shared with the long-form repo) |

## What each tool does

| Tool | Job |
|---|---|
| `shorts_radar.py` | Outlier Shorts in the niche and what they share |
| `channel_intel.py` | Find and track the niche's channels |
| `news_radar.py`, `deep_research.py` | Current stories with outlet counts; subjects people look up |
| `topic_check.py` | Wikipedia reads and Shorts demand per candidate |
| `short_unique.py` | Different from your last Shorts; title not crowded on YouTube |
| `capture_page.py`, `media.py`, `footage.py`, `polite_fetch.py` | Collect pages, pictures and clips with their licence, slowly |
| `short_voice.py`, `short_assemble.py` | Record line by line with a read-back; build the word clock |
| `config/owner_voice.local.json` (private, never in git) | Optional: the channel owner's own voice copy. Holds the voice id (`cb:owner_*`), the owner's written permission and the reader command that makes each line. Without it only made-up voices work; `tests/test_owner_voice.py` |
| `short_mix.py` | Voice and music only; seamless loop; about -14.5 LUFS |
| `short_finish.py` | Upload file, phone file, plays-twice file, first frame, contact sheet |
| `short_cover.py` | Three 9:16 cover ideas from real photos (`make`), the reviewer's choice (`pick`) and the pass-or-fail list (`check`): readable at phone size, inside the safe area, true to the story, licence recorded, not like the last covers |
| `short_check.py`, `short_listen.py` | Machine checks and a final listen by speech-to-text |
| `music.py` | Music library with licence lines |
| `policy_watch.py` | Watches YouTube's policy pages for changes |
| `upload_youtube.py` | Upload through the YouTube API with your own sign-in. It refuses any file that has no approval record: an `APPROVED.json` in `queue/<date>/` or `projects/<slug>/` with the file's SHA-256 and the owner's words. The file is looked up by its content, so a copy in another folder cannot get round it, and no option skips it |
| `approval_audit.py` | Daily check: lists every video on the channel that has no matching approval record, with a calendar entry if one is found |
| `short_queue.py` | The posting queue. Posting days and hour are in `config/shorts.json` (`posting`). A Short is uploaded only when the owner's yes is on record for that exact file (`short_queue.py approve --date <day> --words "..."`, matched by SHA-256): a rebuilt file needs a new yes, and without one the Short stays in the queue with one request in the calendar. `next` names the next free posting day, `move` takes a held Short to another day. **Going public needs no person:** `schedule` (cron, every half hour) uploads an approved Short ahead of its day, private, with YouTube's own publish time set to the posting hour (`tz`, `schedule_ahead`); `confirm` (cron, after the hour) reads the video back and writes POSTED, or a FAILED entry with what YouTube says. The owner is asked only for his yes |
| `supervisor.py`, `notify.py` | One heavy job at a time; email alerts |

## Folder map

```
.claude-plugin/   plugin manifest
agents/           review and topic seats (personas)
skills/           the workflows Claude Code follows
docs/             RULEBOOK, rule files, engine guide, pictures
tools/            Python tools, one job each
remotion/         the picture engines (React)
examples/         demo props you can render now
config/           channel, niche, swarm and Shorts settings; env.example
deploy/           cron, alerts and approval by email for a server
projects/         your Shorts (never committed)
```

## Honest limits

- **No tool can promise views.** The radar and scores rank options; they are not forecasts.
- **Machine checks are not eyes or ears.** `short_check.py` and `short_listen.py` measure; the plays-twice file still has to be watched by a person before a loop is called clean.
- **The research files are dated.** YouTube changes its feed and thresholds. `02_WHAT_WINS_NOW.md` is one scan from late 2026.
- **The radar reads public pages** and stops at a bot check or a rate limit. It never gets around one, so a run can come back partial.
- **`FoldCrate` and `FoldTorch` have no demo props** in this repo. Their headers describe the props; `FoldStrip` and `RoomWalk` have working demos.
- **Speed without a graphics card.** On a 4-CPU Linux server with no GPU, the 20-second demo rendered in about 8 minutes and two voice lines took under 5 minutes including the first model download. Both environments need about 7 GB of disk.
- **Uploads need your own Google sign-in** (`secrets/`), which you set up yourself.

## Licence and material

Code and documents: MIT, see [LICENSE](LICENSE). Remotion has its own licence (free for individuals and small teams; check [remotion.dev](https://www.remotion.dev/docs/license)). The demo pictures and textures are generated by scripts in this repo. Nothing here gives you rights to third-party photos, clips or music: collect your own, keep the licence line, and credit on screen.
