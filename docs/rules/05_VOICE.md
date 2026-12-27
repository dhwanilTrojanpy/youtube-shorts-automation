# 05 Voice rules (Your Channel)

> This rule file is shared with the long-form repo (github.com/dhwanilTrojanpy/youtube-long-form-automation) and written for every kind of video. Where it names a file this repo does not have, that file lives there. For a Short, `docs/RULEBOOK.md` and `docs/rules/04_STORY_METHOD.md` decide.

Written 2026-12-23. Standing rules. Part of `docs/RULEBOOK.md` (section 05).

**Current rule (owner, 2026-12-26): the narrator of new videos is the made-up soft voice `cb:nc_S1`, set per video with `"voice_for_this_video"`, until he says otherwise.** It is nobody's voice: no name, face, biography or claimed expertise, and never a copy of a real person's voice. Recipe and settings: last section of this file; decision: `docs/RULEBOOK.md` item 32. Where a rule below says `cb:owner`, read "the narrator set for this video"; the checks (5.4 to 5.6) apply to any narrator.

**Kept for his return to it: the owner's own voice (owner, 2026-12-23).** It is built from his cleaned recording and stays set up (`cb:owner`, `cb:owner_deep`); the channel file's locked `voice` is not changed. His voice files never leave this Mac.

| Thing | Where |
|---|---|
| His recordings (private, never uploaded) | `voice_reference/` |
| The voice reference the model reads | `assets/voices/owner.wav` |
| The tool | `tools/owner_voice.py` (`clean`, `sample`, `align`) |
| The setting | `"voice": "cb:owner"` in `config/channels/your-channel.json` |
| The pronunciation list | `config/pronunciation.json` |
| The per-video voice sheet | `projects/<slug>/VOICE.md` and the per-scene fields in `narration.json` |

Honest limit: nobody on the build can hear. Every rule here is gated by a measurement or a transcript. The owner's ears are the last check (5.10).

---

## 5.1 One voice, kept the same

| # | Rule | Why | Source |
|---|---|---|---|
| 5.1.1 | Every video uses one narrator from start to end: the voice set for that video (now `cb:nc_S1`), with the same reference file and the same base seed. Never A/B test the voice inside a video. Never mix in another narrator. | The voice is the channel's face. Viewers return to a voice they know. | OURS (owner) |
| 5.1.2 | Never clone or imitate any other real person. People in the story are heard only in their own real recordings. | Deception, and YouTube requires a label when a real person is made to say something. | [YouTube: disclosing altered content](https://support.google.com/youtube/answer/14328491) |
| 5.1.3 | (Applies when his own voice is used.) The voice model is a clone of the owner's own voice. YouTube lists "cloning one's own voice to create voice overs or dubs" among things that need no disclosure. | So the "altered content" answer stays "No" for the voice. | [same page](https://support.google.com/youtube/answer/14328491) |
| 5.1.4 | The channel is anonymous. No file name, description, comment or credit says whose voice it is. The description says "Narration: the channel's narrator" (rule file 08). | The owner's identity is never revealed. | OURS (owner) |
| 5.1.5 | `voice_reference/` and `assets/voices/owner.wav` never leave this Mac. They are never uploaded, never sent to an online service. | A voice sample can be used to imitate him. | OURS |

## 5.2 Targets (measured on every build)

`tools/short_check.py` writes these into `output/LONGFORM_CHECKS.json` (`voice` block). A number outside its range fails the build.

| Measure | Target | Hard limit | Why | Source |
|---|---|---|---|---|
| Speed while talking | 170 to 190 words a minute | under 150 or over 200 fails | The liked references sit here. Slower reads as dull, faster loses the ear. | `docs/rules/04_STYLE.md` part A (measured from the reference videos) |
| Speed overall (gaps counted) | 130 to 165 words a minute | over 170 fails | Gaps are where pictures and music work. | first video measured 135 |
| Voice-free time, body | 4 to 9 s every minute | under 2.5 fails | A narrator who never stops is the owner's top dislike (0.4 s a minute in the disliked sample). | `dont_like_videos/AVOID_BRIEF.md` |
| Voice-free share, opening | 40% or more | under 35% fails | The trailer is carried by pictures, clips and music. | `docs/rules/02_STORYTELLING.md` part 6 |
| Longest run with no gap of 1.5 s | 45 s or less | over 60 s fails | Breathing room. | `docs/rules/04_STYLE.md` |
| Pitch range | 10 semitones or more | under 8 fails | The disliked sample measured 7.8 and sounds flat. | `docs/rules/04_STYLE.md` part B |
| Sentence length, opening | most lines 3 to 8 words, none over 12 | any line over 12 fails | Short lines can be landed one by one. | `docs/rules/02_STORYTELLING.md` part 6 |
| Sentence length, body | about 16 words on average, mixed; none over 30 | a sentence over 30 words is split | The voice model drifts on very long sentences. | OURS |

## 5.3 The voice sheet (`VOICE.md`)

One row per scene. Columns: scene, section, pace, energy (`exaggeration`), `cfg_weight`, pause between sentences, pause after, note, first words. The top of the sheet lists the stressed words and the refrain.

Use these settings by scene type. They are the starting point. Change a row only with a reason in the note column.

| Scene type | Pace | Energy | cfg | Pause between sentences | Pause after the scene | Notes |
|---|---|---|---|---|---|---|
| Trailer line (opening) | 0.94 to 0.98 | 0.65 to 0.75 | 0.45 | 0.5 s | 2.0 to 5.0 s (pictures answer) | slower and bigger; one idea per line |
| Central question | 0.94 | 0.72 to 0.76 | 0.45 | 0.9 s | 2.0 s | the last word is the stressed word |
| Title line | 0.93 | 0.60 to 0.65 | 0.45 | 0.5 s | 0.3 s, then 1 to 2 s of true silence | the silence is the rule |
| Step back ("So, 1993.") | 0.95 | 0.50 | 0.50 | 0.3 s | 0.4 s | calm reset |
| Set-up and context | 1.00 | 0.50 | 0.50 | 0.3 s | 0.45 s | about 160 to 175 words a minute |
| Quick list, run-up to a reveal | 1.05 to 1.08 | 0.60 | 0.50 | 0.24 s | 0.45 s | up to 190 words a minute |
| Reveal, hard fact | 0.90 to 0.94 | 0.55 | 0.50 | 0.6 s | 1.0 s of quiet | slow down for the fact itself |
| Grave passage (harm, loss, a death) | 0.92 | 0.40 to 0.45 | 0.55 | 0.6 s | 1.0 s | lower energy; never dramatic |
| Line that sets up a real clip | 1.00 | 0.50 | 0.50 | 0.3 s | 0.15 to 0.25 s, then the clip | the voice stops completely for the clip |
| Line after a clip | 1.00 | 0.50 | 0.50 | 0.3 s | 0.45 s | 0.2 to 0.4 s of air before it |
| Document read aloud | 0.96 | 0.45 | 0.55 | 0.5 s | 0.6 s | flat and exact; these are someone else's words |
| Button line (end of chapter) | 0.92 | 0.60 | 0.48 | 0.7 s | 1.5 to 2.0 s | read aloud for beat before narrating |
| Closing line | 0.90 | 0.55 | 0.48 | 0.8 s | 1.0 s of quiet | slowest line of the video |
| The ask | 0.98 | 0.55 | 0.50 | 0.3 s | none | warm, plain, one sentence |

Rules:

1. A full stop is a full pause. A comma is a short one. A line break in the script is a 1.5 s gap for a clip or music.
2. Pauses are real silence in the narration track, so pictures and music can fill them.
3. Two scenes in a row never share the same pace and energy for more than 4 scenes, unless they are one list. Variation is what makes it sound spoken.
4. Stress is set by word order first: the word that matters ends the sentence.

## 5.4 Spoken forms: numbers, dates, abbreviations

The script that goes to the voice is written as it is spoken. The on-screen text keeps the written form.

| Written | Spoken (in `narration.json`) |
|---|---|
| 1993 | nineteen ninety-three |
| 2025, 2026 | twenty twenty-five, twenty twenty-six |
| 2005 | two thousand five |
| 23 Nov 2026 | November twenty-third, twenty twenty-six |
| $189 million | a hundred and eighty-nine million dollars |
| $4.2 billion | four point two billion dollars |
| $1 | one dollar |
| 50% | fifty percent |
| 3.5% | three and a half percent (or three point five percent) |
| 253 pages | two hundred and fifty-three pages |
| 1,400 | fourteen hundred (or one thousand four hundred; pick one per video) |
| 11 days | eleven days |
| 1st, 2nd, 23rd | first, second, twenty-third |
| No. 1 | number one |
| 8-K, 10-Q | eight K, ten Q |
| SEC, CEO, AI, U.S. | S E C, C E O, A I, U S (letters apart) |
| NASA, CUDA (said as a word) | written as a respelling in the pronunciation list |
| vs. | versus |
| Q3 | the third quarter |
| 9:40 a.m. | nine forty in the morning |
| Mr., Dr., Sen., Rep. | Mister, Doctor, Senator, Representative |
| "..." a quoted phrase | no "quote, unquote"; a short pause before and after |

Rules:

1. Round only where the script already rounds and the fact-check row allows it. The spoken number and the number on screen are the same number.
2. No symbol goes to the voice: no $, %, &, /, #, brackets or dashes.
3. A number is never the first word of a trailer line unless it is the hook.

## 5.5 Pronunciation procedure

The list file is `config/pronunciation.json`. Its format is described at the top of the file. Each entry has `term` (as written), `say` (the respelling given to the voice), `hear` (spellings the speech-to-text check accepts), optional `alt` (other respellings to try), `case`, `status` and `note`.

**Before the voice is made:**

1. List every name, place, company, product, foreign word and abbreviation in the script.
2. For each one not yet in the list, find how it is said. Best source first: a recording of the person saying their own name, or being introduced at an official hearing. Then the company's own video. Then a major broadcaster. Write the source in `note`.
3. Add the entry with `"status": "unheard"`.
4. Apply the list to the text that goes to the voice (longest term first). The on-screen text and captions keep the normal spelling.

**After each sentence is spoken (the check):**

5. Transcribe the sentence audio with faster-whisper (`small.en`, the same model `tools/tts.py` and `tools/owner_voice.py` use).
6. Normalise both sides: lower case, no punctuation, numbers to words, every `hear` form mapped back to its `term`.
7. Compare word by word. A sentence passes when the word error rate is 8% or less and every listed term in it is heard as one of its `hear` forms.
8. A sentence also fails when: it is more than 25% longer or shorter than its word count predicts at the scene's pace, it has a silent hole over 1.2 s inside it, or it ends cut off (last word missing).

**When a sentence fails:**

9. Try 1: speak it again with the next seed.
10. Try 2: use the next respelling in `alt` (or write one), same seed.
11. Try 3: split the sentence at a comma into two shorter sentences and speak them separately, or move the hard word away from the start of the sentence.
12. After 3 failed tries the sentence is **flagged**: written to `projects/<slug>/work/VOICE_FLAGS.md` with the text, what was heard, and the audio file name. The build goes on with the best take.
13. A flagged sentence that holds a person's name, a number or a legal word ("alleged", "charged", "acquitted", "denies") blocks the render until it passes. A wrong name or a dropped "alleged" is a fairness failure, not a style point.
14. Other flags are listed for the owner in the final report. Three or more flags in one video means the review gate (rule file 12) marks voice as a fix.

**Keeping the list right:**

15. When the owner hears a term said wrong, he says which. The entry's `say` is fixed and the status stays `unheard` until he confirms. When he confirms, set `"status": "checked"`.
16. Never delete an entry. A term that worked keeps its respelling for every later video.

Limit: the check hears through a transcript. It catches wrong, missing and extra words. It cannot judge stress, tone or a slightly odd vowel. That is why the list has a `status` field and the owner's ears come last.

As of 2026-12-23 the tools do not yet read `config/pronunciation.json` by themselves. Until that is built (listed in the rulebook's open items), the build agent applies the list and runs steps 5 to 14 with a short script in the project folder, and saves the result as `projects/<slug>/work/VOICE_CHECK.json`.

## 5.6 Loudness and clean-up

| # | Rule | Target | Why | Source |
|---|---|---|---|---|
| 5.6.1 | Narration stem, before mixing | -18 LUFS integrated, true peak -2 dBTP or lower | Headroom for music and clips; the same numbers `owner_voice.py clean` uses. | `tools/owner_voice.py` |
| 5.6.2 | Sentence-to-sentence level | within 2 dB of each other (short-term loudness) | The model's level drifts between takes. | OURS |
| 5.6.3 | Final mix | -14 LUFS integrated, plus or minus 1; true peak -1 dBTP or lower | YouTube plays louder uploads down to about this level, so louder gains nothing. This number is what players show in practice; no Help page states it. | observed; `research/ops/INDEX.md` note |
| 5.6.4 | Voice in the final mix | the loudest steady element whenever it speaks; music at least 12 dB under it (rule file 06) | Every word must be understood on a phone speaker. | OURS |
| 5.6.5 | Noise in pauses of the narration stem | -60 dBFS or lower | Hiss in gaps is heard when the music drops. | OURS |
| 5.6.6 | No clipping, no clicks at sentence joins | joins get a 10 to 20 ms fade | Joined takes click without it. | OURS |

## 5.7 Breathing room

1. After the title: 1 to 2 s with no voice and no music (true silence, or a 20 dB drop).
2. After the hardest fact of each chapter: 1.0 s with no voice.
3. Before a real clip: the voice ends 0.15 to 0.25 s before the clip's first sound. After it: 0.2 to 0.4 s before the voice returns.
4. At each chapter card or stamp: 1.5 to 2.5 s with no voice.
5. Before the closing line: 0.8 s. After it: 1.0 s.
6. Never fill a planned pause with a filler line to hit a length.

## 5.8 When to re-record the reference

The reference is replaced only by the owner. Ask him (do not do it for him) when any of these is true:

1. Over two videos in a row, more than 5% of sentences fail the check on the first try.
2. The measured pitch range is under 8 semitones on a whole video with normal energy settings.
3. Noise in pauses is above -55 dBFS, or the level drifts more than 3 dB between sentences after clean-up.
4. He says it does not sound like him, or sounds tired, nasal or roomy.
5. He wants a different delivery (more energy, lower, slower).

How: he records 1 to 2 minutes in a quiet room (steps in `voice_reference/READ_ME.txt`), then `tools/owner_voice.py sample <file>` writes a new `assets/voices/owner.wav`. Keep the old one as `owner_<date>.wav`. Render the 90-second sample text with both and give him both files. The new reference is used only after he says yes. Never change the reference in the middle of a video.

Option A (he reads a whole script himself) stays open: `owner_voice.py clean` then `align`. Sentences the aligner cannot find are listed for him to read again.

## 5.9 What the voice never does

1. Never plays another person. Never reads a quote in an accent or an imitation.
2. Never speaks over a clip that has its own speech.
3. Never says a greeting, the channel name before the hook, or an ask in the opening.
4. Never says the owner's name or anything that identifies him.
5. Never dramatises harm: no rising energy over a death, an injury or a victim.

## 5.10 The owner's ears

Before the first video with the new voice is posted, and after any change to the reference, the owner listens to: the opening and one chapter, on a phone speaker and on headphones. Until he has said yes once, every video's report says "voice not yet heard by a person". After that the measurements gate each video and he listens when he chooses.

---

## Pass or fail checklist

- [ ] Channel file says `"voice": "cb:owner"`; `assets/voices/owner.wav` exists.
- [ ] Every name and term in the script has an entry in `config/pronunciation.json`.
- [ ] No symbol or written number in the text sent to the voice (5.4).
- [ ] `VOICE.md` has a row for every scene and uses the scene-type table.
- [ ] `LONGFORM_CHECKS.json` voice block: talking speed 170 to 190, body voice-free 4 to 9 s a minute (never under 2.5), opening voice-free 40% or more, longest run without a gap 45 s or less, `pass: true`.
- [ ] Every sentence transcribed and compared; `VOICE_CHECK.json` saved; word error rate 8% or less per sentence.
- [ ] No flagged sentence holds a name, a number or a legal word.
- [ ] Narration stem -18 LUFS; final mix -14 LUFS plus or minus 1; true peak -1 dBTP or lower.
- [ ] True silence of 1 to 2 s after the title.
- [ ] The voice stops for every clip that speaks.
- [ ] Nothing in any public text names the narrator.

Any unticked box is a fail.

---

## 5.4b Delivery gate (owner, 2026-12-23)

The rules for punctuation, pauses, suspense and pace are in `docs/rules/02_STORYTELLING.md`, section "Delivery" (rules 1 to 23). Steps:

1. Before narration: `.venv/bin/python tools/script_delivery.py projects/<slug>`. A fail (D1 to D7) is fixed in the script; if a fix changes a claim, that line goes back to `/fact-check-story`.
2. After narration: `.venv/bin/python tools/short_listen.py projects/<slug> --voice cb:owner --fix` (every sentence is written down again by speech-to-text; a sentence scoring under 0.82 is spoken again alone, up to 4 takes, names respelled from `config/pronunciation.json`).
3. Then `.venv/bin/python tools/script_delivery.py projects/<slug> --audio` (A1 to A4: planned pauses exist, pace spread 12% or more, 150 to 185 words a minute, no sentences run together). Report: `output/DELIVERY.json`.
4. The reviewer (`docs/rules/12_REVIEW_GATE.md`) reads `DELIVERY.json` and `VOICE_CHECK.json` in the pack's audio folder and marks delivery under "story" and "pacing".
5. Tone, accent and whether a pause feels right cannot be measured. The owner's ears decide; his notes go into `config/playbook.md`.

## 5.4c Heard right in the final mix (owner, 2026-12-23)

The owner watched "Eleven Days" and marked words that were unclear or wrong in the voice. These rules stop that from repeating.

1. **A line is verified only when it is heard right in the final mix**, not just on the clean voice track. After the render, run `.venv/bin/python tools/short_listen.py projects/<slug>`. It transcribes the finished video and lines the heard words up against the script. A guard word (below) that is not heard fails the video.
2. **Guard words** are every name, every legal or money word the story turns on, and every word the owner has marked before. They come from `config/pronunciation.json` (the channel list, which grows with every video) and from `"guard_words"` in the project's script (the per-video list, written at script time).
3. **Words that run together.** Never put "his", "is", "was" or "its" directly before "candor": spoken, "his candor" is heard as "scandal". Pairs like this are listed under `"traps"` in `config/pronunciation.json`, and `tools/script_delivery.py` fails a script that uses one (check D9). When a new pair is found, add it to the list.
4. **Re-speak for clarity, keep the voice.** For a marked word: `.venv/bin/python tools/voice_respeak.py projects/<slug> --line "<part of the sentence>" --word <word>`. It speaks the sentence again with several seeds and keeps the take where the word is heard with the highest confidence. It never changes the voice. If no take is clear, reword the line (reworded lines go back to the fact check).
5. **A bare name is not a sentence.** A two-word sentence such as "Curtis Priem." comes out unstable in the cloned voice. Put a name inside a longer sentence.
6. **Every delivery report lists the doubtful words** with time codes for the owner's ears (from `output/FINAL_LISTEN.json`).
7. **The reference recording.** The current sample is 41 seconds and was noisy. A recording of 3 to 5 minutes in a quiet room, reading a page with names, numbers and questions, would make names steadier and reduce odd stresses (see 5.8).

## Deeper, clearer voice and thriller lines (owner, 2026-12-24)

The owner: "make the voice deeper ... everything is about the voice ... put thriller voice at some of the parts of the video when making transition and making a suspense."

1. The channel voice is `cb:owner_deep` (`assets/voices/owner_deep.wav`, made from his own recording by `tools/voice_depth.py ref`: pitch about two semitones lower, nothing else). It is still his voice; it never leaves this Mac.
2. Every scene in `narration.json` carries `"fx": "deep"` (warmth, presence and a steady level, through `tools/voice_depth.py fx`) with `"fx_semitones": -1.5, "fx_formant": 0.97`. Suspense lines carry `"fx": "thriller"` instead, with pace 0.97, exaggeration 0.62 and cfg_weight 0.35: lower, slower, closer. Use it on 6 to 10 lines a video (transitions and the line before a reveal), never on a whole section.
3. Compare candidates before changing any of this: `tools/voice_depth.py candidates` writes labelled samples to `voice_reference/depth_test/` with the measured pitch, pace and what a listening model heard. A lower setting that costs clear words is rejected.
4. If the voice sheet's `fx` values change, delete `work/long/voice_*.wav` (the narration file's key does not include them).
5. A 3 to 5 minute recording from the owner (quiet room, read low and slow, with names, numbers and questions) would give real depth instead of processed depth. Ask for it in the delivery report until it exists.

## Made-up soft female narrator (owner, 2026-12-24 evening; replaced as the default by `cb:nc_S1` on 2026-12-26)

The owner asked for a female voice, then for a soft one, on the second video and its Shorts. It was the default until 26 Dec 2026; the narrator is now `cb:nc_S1` (top of this file). The recipe is kept because the method (a made-up voice set per video) is the same. His own voice setup (`cb:owner`, `cb:owner_deep`, the files in `assets/voices/` and `voice_reference/`) stays untouched, and the channel file's `voice` is not changed until he confirms.

Recipe, so it can be reproduced:
1. Voice: `cb:nc_F1` (reference `assets/voices/nc_F1.wav`, a made-up narrator candidate from `voice_reference/narrator_candidates/`). It is nobody's voice: no name, face, biography or claimed expertise is ever given to it.
2. Set it for one video with `"voice_for_this_video": "cb:nc_F1"` at the top of `script.json`. `tools/short_voice.py` accepts only `cb:nc_*` voices there.
3. Every line: `"fx": "soft"` (suspense lines `"soft_close"`), `"fx_semitones": 0.0`, `"fx_formant": 1.0` (natural pitch), `exaggeration` 0.36 (0.42 on suspense lines), `cfg_weight` 0.5 (0.45), `pace` 1.05 (0.98). Presets are in `tools/voice_depth.py`. Warm, calm, quiet tension; never the deep or thriller presets.
4. Names: `tools/tts.py` `ENGINE_SPELLING` holds spellings the engine says correctly for `cb:nc_*` voices (for example a name whose first letter the engine drops). Add a name there after testing it by speech-to-text.
5. Checks: `tools/voice_respeak.py` for an unclear word, then `tools/short_listen.py` on the final mix. A name misheard only under music is listed for the owner to listen to.
6. Description and settings: the sheets say "Narration: a synthetic narrator voice (text-to-speech). It is a made-up voice, not the voice of any real person." and the altered-content answer stays "No" (no real person is made to say anything). The tools write this when `voice_for_this_video` is set. Rules 5.1.1 and 5.1.3 above describe the owner-voice case and do not apply to such a video.

## Softer narrator candidates for AI-news Shorts (2026-12-25, not locked)

The owner asked (25 Dec, overnight) for "another softer tone and voice that feel soothing". Three made-up candidates were built; none is the channel voice until he picks one. The channel file's `voice` is unchanged.

1. How they are made: two or three commercially usable stock voices of the Kokoro engine (Apache 2.0) are blended, and the blend is the reference for Chatterbox (MIT). No real person, no other channel's narrator, is a reference or a target. Recipes: `voice_reference/narrator_candidates/soft_recipes.json`; builder `build_soft.py` there; measurements `SOFT_RESULTS.json`.
2. `cb:nc_S1` soft warm (af_heart 0.5 + af_nicole 0.5): 170 Hz, pitch range 22 semitones, about 189 words a minute, clarity 0.98. Used for the five AI-news Shorts of 25 Dec.
3. `cb:nc_S2` soft bright (af_aoede 0.5 + af_sky 0.5): 170 Hz, range 11 semitones, about 219 words a minute, clarity 0.99.
4. `cb:nc_S3` soft calm (af_nova 0.4 + af_nicole 0.3 + af_sarah 0.3): 172 Hz, range 10 semitones, about 206 words a minute, clarity 1.0. The fallback.
5. Listening files: `voice_reference/narrator_candidates/S1_soft_warm.wav`, `S2_soft_bright.wav`, `S3_soft_calm.wav` (the same 20 s passage). These stay on this Mac.
6. Use: `"voice_for_this_video": "cb:nc_S1"` in `script.json`; lines keep `"fx": "soft"` as in the section above. Same disclosure line and the same altered-content answer ("No").

7. Owner, 26 Dec 2026: S1 is the voice he wants ("the softer voice like you did it in ai reels"). It is the default narrator until he says otherwise (`docs/RULEBOOK.md` item 32). `cb:nc_F1` is no longer the default.
