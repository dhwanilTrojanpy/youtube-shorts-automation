# 06 Music and sound rules (Your Channel)

> This rule file is shared with the long-form repo (github.com/dhwanilTrojanpy/youtube-long-form-automation) and written for every kind of video. Where it names a file this repo does not have, that file lives there. For a Short, `docs/RULEBOOK.md` and `docs/rules/04_STORY_METHOD.md` decide.

Written 2026-12-23. Standing rules. Part of `docs/RULEBOOK.md` (section 06).

Two sources of music, and nothing else:

1. **Our own cues**, made on this Mac by `tools/music.py`. Seven tense styles (`longform_tense(seconds, style, intensity, seed)`): `dread`, `chase`, `heartbeat`, `strings`, `politik`, `grief`, `reveal`. Plus `longform_opening` (the trailer cue with a build and a clean stop), `longform_thriller`, `longform_bed`, and short stings (`sting(kind)`). No claim risk.
2. **The free-licence library** in `assets/music/library/` (index: `INDEX.md`, licences in `licences/`, uses in `USAGE_LOG.md`). CC BY 4.0 or CC0 tracks, each with its credit line in a `.json` beside it.

Never: music from the reference videos, commercial songs, a track with no saved licence, a track found by search without its licence page saved.

**The honest limit.** Nobody on the build can hear. Styles are chosen by description and measurement. Levels are gated by numbers. The owner's ears are the last check (6.9).

Measured targets come from `trailer_reference/TRAILER_BRIEF.md` (section "Music") and `video_reference/STYLE_GUIDE.md` (section 9).

---

## 6.1 The seven styles

| Style | Tempo (BPM) | Character | Use for |
|---|---|---|---|
| `dread` | 60 to 70 | very low, slow, heavy | a threat building, a secret, the night before |
| `chase` | 120 to 132 | driving, fast | deadlines, a scramble, markets moving, a run of events |
| `heartbeat` | 70 to 80 | a pulse and a clock | waiting, a vote, a countdown, a hearing about to start |
| `strings` | 100 to 116 | tense strings, moving | confrontation, testimony, two sides in a room |
| `politik` | 112 to 124, in 7/8 | uneven, restless | power games, back rooms, deals, lobbying |
| `grief` | 54 to 63 | slow, sparse, less bass | loss, cost, a fall, the human price |
| `reveal` | 84 to 100 | a build that opens | the turn, the document that changes the story, the answer |

`tools/music.py longform_tense_plan(style, intensity, seed)` returns the tempo, metre and key a cue will have. Write these in `EDIT_PLAN.md`.

## 6.2 Choosing music by video kind

| | The Full Story | The Case | The Profile |
|---|---|---|---|
| Model | a cue per chapter mood | one bed that tightens | one theme that returns |
| Styles per video | 4 to 6 of the seven | 2 (one main, one for the counter-argument) plus `reveal` for the answer | 2 or 3; `grief` or `strings` family leads |
| Opening | `longform_opening`, bass-heavy, build to the title, clean stop | short `longform_opening` (45 to 60 s) built on `heartbeat` or `politik` | begins thin under the person's own voice, builds only in the last 20 s |
| Intensity | 0.5 to 0.9, rising into each turn | 0.4 to 0.7, one step up at each evidence turn | 0.3 to 0.6, lowest of the three |
| Hits | on turns and chapter cards | two only: the title, the answer | fewest: the title and the fall |
| Under a person's clip | down 6 dB more, or out | down 6 dB more | almost nothing |
| Ending | the opening style returns, changed | the main bed resolves | the theme alone, then quiet |

Source: `docs/rules/02_STORYTELLING.md` part 5 ("Music character" for each kind). Our decision.

## 6.3 Choosing music per chapter

1. Write one mood word per chapter in `EDIT_PLAN.md`, taken from what happens, not from how we want the viewer to feel about a person.
2. Map the word to a style with the table in 6.1.
3. Two chapters in a row never use the same style. If the mood is the same, change the intensity by 0.2 or more and the seed.
4. The midpoint reversal gets `reveal`. The last chapter (the cost) gets `grief` or low `strings`. The chapter before a reveal gets `heartbeat` or `dread`.
5. Each cue ends before the chapter card. The card has 1 s of quiet, then the next cue starts.
6. Each cue uses a new seed. A seed and style pair is never reused on the channel. Log them in `research/longform_music_used.md` (date, video, chapter, style, intensity, seed, or library track).
7. Fairness in music: no menacing cue placed under a named person who is accused but not convicted. Use a neutral pulse (`heartbeat`, low `strings`). Music can imply guilt as surely as words can. No tension music over victims or a death; use `grief` at low intensity or silence.
8. When a library track is used in place of a made cue: pick from the folder with the same mood name, check its length covers the chapter without a loop seam, and never use one track in two videos in a row.

## 6.4 Variety across videos

1. No video uses the same set and order of styles as the video before it.
2. The opening cue's seed, tempo and key are new every video.
3. If the last video was all made cues, consider a library track for one chapter of this one, and the other way round. Not required.
4. Write the full music plan at the top of `EDIT_PLAN.md`: kind, model, style per chapter, intensity, seed, source.

Why: [YouTube's inauthentic content policy](https://support.google.com/youtube/answer/1311392) is about videos that feel interchangeable. Sound is part of that.

## 6.5 Levels

All levels are measured on the final mix against the voice's own short-term level. "Under the voice" means how many dB the music sits below the narration while it speaks.

| # | Where | Target | Hard limit | Why | Source |
|---|---|---|---|---|---|
| 6.5.1 | Music under the voice, body, Full Story | 12 to 16 dB under | less than 10 dB under fails (words masked) | The owner asked for present music on 2026-12-23; the first video sat at about 13. | OURS (owner); first video report |
| 6.5.2 | Music under the voice, Case | 16 to 22 dB under | as above | A steadier, quieter bed suits an argument. | STYLE_GUIDE section 9 (the collage model is quieter) |
| 6.5.3 | Music under the voice, Profile | 18 to 24 dB under | as above | The person's words lead. | OURS |
| 6.5.4 | Music under a real clip that speaks | 6 dB lower than under the narrator, or silent | a clip's words must pass the transcript check | The clip is the evidence. | OURS |
| 6.5.5 | Lift when the voice stops (gaps of 1.2 s or more) | up 9 to 14 dB, so the music sits 0 to 4 dB below the voice's level | under 9 dB fails unless the gap carries real clip sound | The liked references lift 14 to 18 dB; the disliked one 4.7 dB. | TRAILER_BRIEF "Music"; STYLE_GUIDE section 9 |
| 6.5.6 | Lift timing | up within 0.3 s of the voice ending; down 0.25 s before it returns | the first word after a gap must not be masked | So the first word is clean. | OURS |
| 6.5.7 | Opening against body | opening music 5 to 8 dB louder than the body bed, both under the voice and in gaps | opening quieter than body fails | "Far louder than the body" in every liked opening. | TRAILER_BRIEF "Music" |
| 6.5.8 | Build to the title | level rises over the last 8 to 15 s before the title; the loudest music moment of the video is the title hit | | A clear build, then a clean stop. | TRAILER_BRIEF "Music" |
| 6.5.9 | Silence after the title | 1 to 2 s at -60 dBFS or lower (true silence), or a drop of 20 dB or more | under 0.8 s fails | The hard sound drop is the signature of the liked openings. | TRAILER_BRIEF; `docs/rules/04_STYLE.md` |
| 6.5.10 | Section breaks | about 1 s of quiet (music down 15 dB or out) at each chapter card | | Lets the chapter land. | STYLE_GUIDE section 9 |
| 6.5.11 | Biggest turns | 1 or 2 full silences of about 1 s in the body | more than 4 is too many | Silence marks what matters. | STYLE_GUIDE section 9 |
| 6.5.12 | Low end | 70 to 90% of music energy below 300 Hz under the voice | over 95% and a phone speaker plays nothing | Bass sits under speech without masking it. | TRAILER_BRIEF; `music_audition.py` |
| 6.5.13 | Phone check | some music energy between 300 Hz and 4 kHz in gaps (2% or more at 1 to 4 kHz) | | A phone cannot play 60 Hz. The lift must be heard on a phone. | OURS |
| 6.5.14 | Whole mix | -14 LUFS integrated, plus or minus 1; true peak -1 dBTP or lower | | See rule file 05, 5.6.3. | observed |

## 6.6 Sound effects

Kit: `assets/sfx/` (made on this Mac by `tools/sfx.py`, licence note in `LICENSE.txt`): `hit`, `whoosh`, `ding`, `paper`, `shutter`, `click`, `typewriter`.

| # | Rule | Why |
|---|---|---|
| 6.6.1 | An effect marks an **arriving element**, not every cut: paper on a document or cut-out, shutter on a photo, click on a label or name card, typewriter on a date or a typed line, ding on a number landing, whoosh on a layout change, hit on the title, a chapter card and the 1 or 2 biggest turns. | The liked collage sample has 226 hits in 11 minutes, on elements rather than cuts. |
| 6.6.2 | Density: 12 to 22 effects a minute in collage sections; 4 to 10 a minute in clip runs; none inside a real clip that speaks. | Enough to feel alive, never a drum roll. |
| 6.6.3 | Level: 8 to 14 dB under the voice. The `hit` may reach the voice's level, in a gap only. | Effects are felt more than heard. |
| 6.6.4 | Each effect lands within 2 frames of its element's first visible frame. | A late sound reads as a mistake. |
| 6.6.5 | Vary pitch or pick a second take so the same effect is not heard identically more than 3 times in 10 s. | Repetition sounds machine-made. |
| 6.6.6 | No comic sounds. No effect on a person's face that suggests guilt or danger (no alarm, no slam, no gunshot-like hit on a portrait). | Fairness. |
| 6.6.7 | No effect over harm, a death or a victim. | Respect. |

## 6.7 Clip sound

1. A real clip that speaks plays its own sound (`own_audio: true`). The narrator is silent. Music follows 6.5.4.
2. The clip's speech is levelled to within 2 dB of the narrator's level.
3. A clip's sound is never altered beyond level, noise clean-up and a 5 to 10 frame fade at each end. Never re-timed, re-ordered or mixed with another clip so the meaning changes.
4. Music inside a broadcaster's clip (a news theme, a jingle) is the main Content ID risk. Cut the excerpt so it starts after the theme. If speech and theme overlap, use a different moment or the headline instead.
5. Crowd, room and b-roll sound may sit under the narrator at 18 to 24 dB under, so gaps are filled by real sound. In collage sections at least half of the gaps should carry real clip sound, or the music lift in 6.5.5 must be met.

## 6.8 Licences, logging and credit lines

| # | Rule | Why | Source |
|---|---|---|---|
| 6.8.1 | Every library track used gets one line in `assets/music/library/USAGE_LOG.md`: date, video slug, track file, where the credit was placed, claim received or not. | So a claim can be answered with proof. | OURS |
| 6.8.2 | A CC BY track needs its credit in the description: title, author, source link, licence name and link. Use the exact `attribution` text from the track's `.json`. | Credit is the condition of the licence. | [Creative Commons: recommended practices for attribution](https://wiki.creativecommons.org/wiki/Recommended_practices_for_attribution); [YouTube Audio Library help](https://support.google.com/youtube/answer/3376882) |
| 6.8.3 | The licence page as fetched is saved in `assets/music/library/licences/` before first use. | Licence pages change. | OURS |
| 6.8.4 | Our own cues are credited "Music and effects: made by this channel." | True, and it tells a reviewer there is nothing to claim. | OURS |
| 6.8.5 | If a library track is cut, looped or layered, the credit says "edited". | CC BY asks that changes be indicated. | [CC attribution practices](https://wiki.creativecommons.org/wiki/Recommended_practices_for_attribution) |
| 6.8.6 | A video that carries a Content ID claim cannot be given a Creative Commons licence on YouTube. We use the standard licence anyway. | Avoids a setting that fails. | [YouTube: licence types](https://support.google.com/youtube/answer/2797468) |
| 6.8.7 | Credit line shape: `Music: "Title" by Author (source link). Licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Edited.` | One line per track. | as 6.8.2 |

## 6.9 Content ID risk

Facts: a claim can monetise, track or block a video; it does not by itself hurt the channel. A takedown gives a strike. A Short over one minute with any active claim is blocked everywhere. [Claims](https://support.google.com/youtube/answer/6013276), [strikes](https://support.google.com/youtube/answer/2814000), [three-minute Shorts](https://support.google.com/youtube/answer/15424877).

| # | Rule |
|---|---|
| 6.9.1 | Correctly credited CC BY music can still be claimed, because others register well-known tracks or songs that sample them. Prefer our own cues for the opening. |
| 6.9.3 | After upload as private, wait for the "Checks" result in Studio before scheduling. A claim found then is handled before the video is public (rule file 11, part 11.8). |
| 6.9.4 | A claim on a library track: the owner disputes it with the saved licence and the usage log line. If the dispute is rejected, the track is replaced or muted with Studio's own tools, and the track is marked "claimed, do not use" in `INDEX.md`. |
| 6.9.5 | A claim on our own made cue is a false match. The owner disputes it as original work. |
| 6.9.6 | Never upload again to dodge a claim. |
| 6.9.7 | Only the owner files a dispute. A rejected dispute can become a takedown and a strike. |

## 6.10 The measurement gate and the owner's ears

Before the review gate, the build writes `output/AUDIO_REPORT.json` (or the audio block of `LONGFORM_CHECKS.json`) with:

1. Integrated loudness and true peak of the final mix.
2. Loudness over time in 1 s steps.
3. Music level against voice level for each scene (from the stems).
4. For each gap of 1.2 s or more: the lift in dB and whether real clip sound is present.
5. Opening level against body level.
6. Each silence of 0.8 s or more: start, length, level. The silence after the title is named.
7. The count and times of effects, and the largest distance between an effect and its element.
8. Share of music energy below 300 Hz and at 1 to 4 kHz.
9. Each library track used, with its usage log line.

Every number is compared with 6.5 and 6.6. A miss fails the build or is written as a named exception with a reason.

What measurement cannot tell: whether the music is good, whether it fits the feeling, whether two cues clash, whether a hit is ugly. So:

- The first video with any new style, new library track or new opening cue is marked "not yet heard by a person" in its report.
- The owner listens to the opening, one chapter change and the ending, on a phone speaker and on headphones, before the first post and whenever he chooses after that.
- His notes on music go into `config/playbook.md` and into this file's style table as "owner: use" or "owner: avoid".

---

## Pass or fail checklist

- [ ] Music plan at the top of `EDIT_PLAN.md`: kind, style per chapter, intensity, seed, source.
- [ ] Styles match the video kind (6.2). No two chapters in a row share a style. Not the same style order as the last video.
- [ ] No menacing cue under an accused, unconvicted person. No tension music over victims or a death.
- [ ] Music 12 dB or more under the narrator everywhere it speaks (never less than 10).
- [ ] Lift in gaps 9 dB or more, or real clip sound in the gap.
- [ ] Opening music 5 to 8 dB above the body bed; build to the title; title hit is the loudest music moment.
- [ ] 1 to 2 s of true silence (or a 20 dB drop) right after the title.
- [ ] About 1 s of quiet at each chapter card.
- [ ] Effects on arriving elements, 12 to 22 a minute in collage sections, each within 2 frames, none inside a speaking clip.
- [ ] Clip speech unaltered and within 2 dB of the narrator.
- [ ] Final mix -14 LUFS plus or minus 1, true peak -1 dBTP or lower.
- [ ] Every library track logged in `USAGE_LOG.md` with its credit line in the description.
- [ ] `AUDIO_REPORT.json` written and every number inside its range.
- [ ] Report says whether a person has heard this music yet.

Any unticked box is a fail.

## The video's own theme (owner, 2026-12-24)

The owner asked for thriller and suspense music through the whole video and an opening theme like the reference's own song. A reference video's music is never used (Content ID, and the rule on reference material). Instead:

1. Each video gets its own short theme, made here: `.venv/bin/python tools/theme_music.py projects/<slug>` writes `assets/music/theme_full.wav`, `theme_mid.wav`, `theme_bed.wav`, `theme_dark.wav` and `THEME.json` (name, tempo, seed). Change the seed, tempo and root per video so no two videos share a theme.
2. The opening uses it through `"music": {"opening_file": "<path to theme_full.wav>"}`; it starts on the first frame, under the cold-open clip.
3. The body is `"model": "chaptered"`: a `mood` on the first scene of each section, and `music.chapters` lists one track per mood mark in order. Mix the theme's versions with free-licence library tracks so the theme returns (at least at the first section, the turn and the ending) without playing for thirteen minutes.
4. There is music under every part of the video except the planned silences before the two or three biggest reveals.
5. Nobody has heard a new theme until the owner does: say so in the delivery report.

## Trailer music curve (owner, 2026-12-24)
The opening's music starts at medium energy (never slow), builds faster and louder, lands one impact on the title and stops. Rule, script fields and the pass check: `docs/rules/02_STORYTELLING.md`, section T1; tool `tools/trailer_cue.py` (writes `assets/music/theme_trailer.wav` and `TRAILER_CUE.json`).

## Owner preference, 24 Dec 2026
The owner dislikes percussion-and-synth cues and chose a produced strings, drums and choir track for the trailer. Prefer library tracks of that character (for example `reveal/interloper`, `strings/satiate`, `strings/oppressive-gloom`) for main cues, credited in the description and logged in `assets/music/library/USAGE_LOG.md`. Offer him two music versions of a trailer before cutting it in. `projects/<slug>/trailers/music_to_beats.py` lays a track on the trailer's level curve.

## Trailer music, the approved way (owner, 25 Dec 2026)
This replaces "Trailer music curve" above where they differ. The owner picks by ear from 2 to 3 licensed tracks, offered as 30 second audition files before the edit is built. The track climbs step by step through the whole trailer, its best passage opens the ending, and the title lands on its final stroke, which rings out. Never slow throughout and then suddenly fast. Full rule and the measured check: `docs/rules/02_STORYTELLING.md`, "Trailer: the approved method", points 11 to 14. Synthetic cues from `tools/music.py` are not used for trailers.
