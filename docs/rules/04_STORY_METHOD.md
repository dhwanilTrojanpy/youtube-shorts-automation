# 04 The story Short: topic, hook, script

Read `00_YOUTUBE_PLATFORM_RULES.md` first. It beats everything here. Then `01_HOW_SHORTS_SPREAD.md` (what the feed rewards and what YouTube pays for) and `02_WHAT_WINS_NOW.md` (the latest scan).

This file is the writing procedure. It exists so that no decision about a Short is left to taste.

## 4.1 What a story Short is

One strange, true act, paper or place, told in 25 to 45 seconds, with the reason held to the end.

| It is | It is not |
|---|---|
| A person facing a decision, with a number as the consequence | A topic label ("How AI is changing X") |
| Complete by itself: the hook is answered in the Short | A teaser that holds the answer back for a long video |
| Made from real, credited material plus our own drawings | A clip of someone else's video with a voice on top |
| New in angle: nobody on YouTube tells it from this side | A trend copied because it is getting views |

A Short does not need a long video. When one exists and truly answers the next question, it is linked (4.9).

## 4.2 Topic: the seven tests (all must pass)

| # | Test | How it is checked | Fail means |
|---|---|---|---|
| 1 | **Known door.** A viewer anywhere already knows the person, brand, place or event, or grasps it in one picture. | `tools/topic_check.py` (Wikipedia reads, search interest) | Drop it. "Everyone wants to see" is the bar. |
| 2 | **One act.** The whole story is one thing someone did, wrote or built. | Say it in one sentence with a subject and a verb. | Narrow it or drop it. |
| 3 | **Held reason.** There is a real "why" that can wait until the last third. | Write the last line first (4.5). | It is a fact, not a story. Drop it. |
| 4 | **The record exists.** Two or more sources, one of them primary (a document, a filing, the original photo, a named report). | `/fact-check-story` at Gate A | Drop it. |
| 5 | **Real pictures exist** that we may use: public domain, CC, our own captures of public pages, short news excerpts with credit. | Fill `PICTURES.md` before writing. | Drop it or make it a drawing-led Short. |
| 6 | **Different angle.** Search YouTube for the title and the subject. Our side of the story is not already a Short. | `tools/short_unique.py --search`, and a manual search of the title | Find another side (the owner's, the clerk's, the paper's). |
| 7 | **Safe to monetise and fair.** No accusation beyond the record, no tragedy as entertainment, no minor, no medical or money advice. | `ad-safety-officer` and `record-keeper` seats | Veto. Nothing overrides it. |

Mix: about two stories anyone in the world can follow for each one from the channel's home country (`config/shorts.json`, `story_mix`). Local terms are explained in three words.

## 4.3 Where topics come from

1. `tools/shorts_radar.py`: Shorts in the niche with 3 times their channel's usual views. Read for the *shape* of the promise, never the words.
2. `tools/news_radar.py --youtube`: stories of the last 1 to 3 days confirmed by 3 or more outlets. Take the side door: not "what happened" but "why it could happen".
3. Renowned events and objects: the paper, room or rule behind something everyone has seen.
4. The channel's own long videos: one act inside the long story that stands alone.

The topic swarm (`/shorts-radar` then `/short-story`) scores 6 to 10 candidates. Nothing is written until one passes.

## 4.4 The hook: first 2 seconds

The feed's strongest signal is whether people stay or swipe (`01`, part 4). So the first second carries the whole decision.

| Rule | Why |
|---|---|
| 4.4.1 The first frame is the strongest real picture, already moving. No logo, title card, greeting or fade. | A still or a logo reads as an advert. |
| 4.4.2 The first spoken word is part of the story. | "Did you know" and "In this video" spend the second. |
| 4.4.3 The first line is a true, specific statement about a person, with a gap in it. | A question asks the viewer to work; a half-told fact makes them wait. |
| 4.4.4 Two to four words of it are on screen from frame 0, inside the picture. | Many watch muted. |
| 4.4.5 It never promises what the Short does not show. | A broken promise is the fastest way to "not interested". |

Six hook shapes that keep these rules. Use a different one from the last three Shorts.

| Shape | Pattern | Example (invented) |
|---|---|---|
| The odd order | Someone needs something small done, and it matters later | "A clerk is told to burn one drawer of files by Friday." |
| The number with a person | One figure, one name | "She is paid one rupee for this signature." |
| The object | A thing everyone knows, and one unknown fact about its paper | "This ticket was never meant to be sold." |
| The last minute | The clock before something turned | "Eleven minutes before the vote, a note arrives." |
| The reversal | The popular version, about to break | "The photo is real. The story with it is not." |
| The rule | A rule that sounds absurd and is true | "By law, this bridge must be repainted every single day." |

## 4.4a The second hook: seconds 5 to 10

| Rule | Why |
|---|---|
| 4.4a.1 Between second 5 and second 10 a new picture arrives, and the line spoken there adds a new piece of the story. | On the channel's own Shorts the opening held and about 4 in 10 viewers left in this window (10 Shorts measured, 28 December 2026). |
| 4.4a.2 That line is never set-up, background, a date or a restated hook. Move those later or cut them. | The hook bought two seconds. The next line has to buy the rest. |
| 4.4a.3 The "holds to the end" review seat names the line and the picture in this window and judges them. | A rule nobody checks is not kept. |

## 4.5 Script procedure (in this order)

1. **Write the last line first.** It gives the reason. It must also run into the first line, so the Short loops.
2. **Write the first line** (4.4).
3. **Fill the middle with three to five lines**, each one new fact that changes the picture. No line explains; every line shows someone doing something.
4. **Cut to length:** 60 to 100 words for 25 to 40 seconds. `tools/short_check.py` measures words per second.
5. **Read it aloud.** Any word a listener could mishear gets replaced. Check every name against how it is said in its own language; list doubtful ones in `VOICE.md` with a respelling.
6. **Mark the picture for every line** in `PICTURES.md`: file, source, licence, and what is cut away.
7. **Write `lines.json`:** `{"say": "...", "text": "..."}` per line. `say` may respell a name for the voice; `text` is what is printed.

Line rules:

| Rule | Check |
|---|---|
| Present tense, short sentences, one idea each. | Longest sentence 14 words. |
| A person does something in every line. | No line starts with "This is because". |
| No sentence pattern from the last six Shorts opens this one. | Read the last six first lines side by side. |
| No instruction to the viewer ("watch till the end", "wait for it"). | Search the script for "watch", "wait", "you won't". |
| The ending is not a question to the viewer and not a call to subscribe. | The last line is a statement that completes the first. |
| Nothing is claimed beyond the record. Roles ("suspect", "accused") only as a named source gives them. | Gate A. |

## 4.6 The look: one object, opened

Each Short has **one made object** that opens: a folded strip of paper, a crate, a letter under a torch, a walk through a room. Real pictures and documents appear *on* it. Everything else changes each time: palette, paper, music, the kind of ending.

- Engines: `remotion/src/FoldStrip.tsx`, `FoldCrate.tsx`, `FoldTorch.tsx`, `RoomWalk.tsx`. How to drive them: `docs/FOLD_ENGINE.md`. The design reasoning: `03_EDITING_LANGUAGE.md`.
- Never the same engine with the same palette twice in a row.
- Text is printed inside the picture, 2 to 6 words at a time, and stays. Never on an empty background.
- A made object carries no emblem, seal, signature or invented quote, and is labelled "Illustration" in the description.
- Every real picture carries its source on screen for 1.5 seconds or more.
- A picture is never mirrored or painted over. It may be cropped; `PICTURES.md` says what was cut away and why.

## 4.7 Voice

One narrator for the channel (`config/channels/<channel>.json`, `voice`): a soft, made-up voice, or the channel owner's own voice copy (`cb:owner_*`), which exists only where the private file `config/owner_voice.local.json` holds the owner's written permission and names the reader that makes it. Never any other real person's cloned voice, and never one voice quietly in place of the other: if the owner's voice cannot be made, the run stops and the owner is told. Recorded line by line and read back by speech-to-text (`tools/short_voice.py`). The owner picks between short takes when a name is doubtful.

## 4.8 Sound and the loop

- **Voice and music only.** No sound effect when a picture, page or fold changes. Changes land on the music's beat.
- One piece of licensed music, chosen by ear by the owner when possible, never the track of the last Short. Licence line kept by `tools/music.py`.
- **Seamless loop:** the last word runs into the first. No closing move, pause or fade. Voice, music and camera carry through the join. `tools/short_mix.py` builds the sound for this; the plays-twice file is how it is judged.
- **The last line earns the loop.** It gives a reason to stay to the final word, or it makes the first shot mean something new on the second pass. The "loop" review seat quotes it and judges it. On the channel's own Shorts only 13 to 31% of viewers reached the last second (10 Shorts measured, 28 December 2026), so a clean join alone is not enough.

## 4.9 Title, description, cover, links

| Item | Rule |
|---|---|
| Title | Person or thing plus the surprising fact, without the answer. 70 characters or fewer. Search YouTube for it first; change it if a Short already has it. |
| Title, what our numbers hint | Build it on one person, one decision or one sum of money, with the answer held back. **Weak evidence:** the four most-viewed Shorts to 28 December 2026 had this shape, but they were also the winners of same-minute batches, which could explain the gap alone. A preference, not a gate. |
| Description | Two sentences that tell the story, then "What the record shows", then which pictures are drawings or reconstructions, then SOURCES with links and dates, then the voice line (a made-up voice: that it is synthetic and nobody's voice; the owner's voice copy: "The narrator is an AI version of the channel owner's own voice, made with their permission.", no name). |
| Hashtags | 0 to 3, only the real event or subject. |
| Cover | Three ideas that differ, one picked by a fresh reviewer at small size, and a check that must pass before the Short is queued (`tools/short_cover.py make`, `pick`, `check`). 9:16, 2160 x 3840, JPG under 2 MB so the upload route accepts it. One real, licensed picture with one clear subject shown large. Two to four big words that raise a question the video answers. Words and subject sit between 8% and 75% of the height and 6% in from the sides: the title is printed over the bottom quarter and the tile can be cropped. Nothing the story does not say; a drawing is labelled. Layout, picture and first word differ from the last covers. |
| Where a cover is seen | Search results, Shorts shelves and the channel's Shorts tab. Not the swipe feed, where the video itself plays. So a cover earns the tap from a list, and the first frame earns the stay in the feed. |
| First frame | The strongest picture of the Short, clear with the sound off: the subject and the on-screen words read in under a second at phone size. Judged by name in the review. |
| Setting the cover | The upload sets it once, after YouTube has finished processing the video, and reads it back. If YouTube refuses (a channel that is not verified, the daily cover limit) or processing takes too long, the owner's calendar entry says "Set this cover in Studio" with the file. The video upload is never repeated or held back for a cover. |
| Related video | Set only when a long video answers the next question. Otherwise chain to the previous Short. |
| Subtitles | A full `.srt` in English; other languages are machine translated, back-checked, and labelled so. |

## 4.10 What to measure afterwards

At 48 hours, 7 days and 28 days, from YouTube Studio: chose-to-view %, average view duration, average percentage viewed, engaged views, subscribers gained, clicks to the related video. Compare with the channel's own median after 10 to 15 Shorts.

| Reading | Fix |
|---|---|
| Low chose-to-view | The first 2 seconds. |
| Good start, then a drop | The middle: a line that explains instead of showing. |
| Both good, little reach | Topic or competition: test 1 of 4.2. |
