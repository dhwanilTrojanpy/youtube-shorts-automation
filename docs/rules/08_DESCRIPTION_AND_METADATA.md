# 08 Description and metadata rules (Your Channel)

> This rule file is shared with the long-form repo (github.com/dhwanilTrojanpy/youtube-long-form-automation) and written for every kind of video. Where it names a file this repo does not have, that file lives there. For a Short, `docs/RULEBOOK.md` and `docs/rules/04_STORY_METHOD.md` decide.

Written 2026-12-23. Standing rules. Part of `docs/RULEBOOK.md` (section 08).

Covers everything typed into YouTube Studio except the title and thumbnail (those are `docs/rules/03_TITLE_AND_THUMBNAIL.md`): description, chapters, sources, corrections, credits, disclosure lines, tags, hashtags, category, language, captions, end screen, cards, pinned comment, and the two audience questions.

The build writes all of it into `output/UPLOAD_LONG_<slug>.txt` and `.json`. Nothing here is typed from memory at upload time.

Sources saved in `research/ops/`.

---

## 8.1 What YouTube says matters

| Fact | Source |
|---|---|
| The description tells viewers and the system what the video is about. Viewers see only the first lines before "more". Put the description of the video there. | [Tips for video descriptions](https://support.google.com/youtube/answer/12948449) |
| Pick 1 or 2 main words and use them in both the title and the description. Every video needs a unique description. | same |
| Search matches the query against title, description and the video's content. | [Performance FAQ](https://support.google.com/youtube/answer/141805) |
| Limit: 5,000 characters. | [Edit video settings](https://support.google.com/youtube/answer/57404) |
| Tags are "not important". They help with common misspellings. Stuffing tags into the description breaks the spam policy. | [Performance FAQ](https://support.google.com/youtube/answer/141805); [Tags](https://support.google.com/youtube/answer/146402) |
| Lists of keywords or repeated sentences in a description are not allowed. | [Hashtags page, "non-hashtags"](https://support.google.com/youtube/answer/6390658) |
| A title, thumbnail or description that promises what the video does not deliver is a policy violation. | [Spam and deceptive practices](https://support.google.com/youtube/answer/2801973) |

So: the description is written for a person who is deciding whether to watch, in plain sentences. No keyword list.

## 8.2 Description structure (long video)

Order is fixed. Lengths are limits.

| # | Block | Rule | Why |
|---|---|---|---|
| 8.2.1 | **Line 1** | One sentence, 120 characters or fewer. Says what the video is, with the 1 or 2 main search words (the person or event) in the first 60 characters. Not a copy of the title. | Only the first lines show in search and under the player. |
| 8.2.2 | **Line 2** | One sentence, 140 characters or fewer. The central question or the promise of the opening. No spoilers of the ending. | Gives a reason to click "more" or to watch. |
| 8.2.3 | Blank line, then **the hook paragraph** | 2 to 4 sentences. Restates the opening in new words. Names the documents the video rests on. | Unique text helps search and shows the work. |
| 8.2.4 | **Fairness note** | 1 to 3 sentences where the story needs it: who is not named, which claims are reported and untested, that news excerpts are short and credited. | Sets the frame before anyone reads a claim. |
| 8.2.5 | **Chapters** | See 8.3. Full Story: the chapter names. Case and Profile: plain stamps of what each stretch covers, so the viewer can navigate. | Chapters help viewers find and rewatch parts. |
| 8.2.6 | **Corrections** | Only when there is one. The line `Correction:` alone, then `m:ss what is right`, placed after the chapters. | YouTube then shows a "View corrections" card. See 8.4. |
| 8.2.7 | **Sources block** | From `output/SOURCES_BLOCK.txt` (written by `/fact-check-story`). "Fact-checked on [date]." Primary sources first, by chapter, one line per key claim with its link. Then "Disputed or not yet known". Under about 1,800 characters. | Every claim can be checked by a viewer. |
| 8.2.8 | **Corrections promise** | One line: "Corrections: if we got something wrong, tell us in the comments. Fixes are pinned within 24 hours." | The channel's standing promise. |
| 8.2.9 | **Credits, compact** | Grouped by licence: "CC BY 4.0: names", "Public domain and public filings: ...", "News excerpts (not licensed; short, for commentary): outlets". Then "Full credits with titles and links: pinned comment." | CC licences require credit. The full list is too long for 5,000 characters. |
| 8.2.10 | **Music credit** | One line per library track in the exact form from rule file 06 (6.8.7), or "Music and effects: made by this channel." | Licence condition. |
| 8.2.11 | **How it was made** | "Narration: the channel's narrator. Script researched and written for this channel. Pictures, clips and documents are real and credited; nothing shown is AI-generated." See 8.9 for the voice wording. | Honest, and it tells a policy reviewer the content is original. |
| 8.2.12 | **Hashtags** | Up to 3, last line. See 8.6. | They show above the title. |

Rules for the whole description:

1. Total 5,000 characters or fewer. Studio counts characters, also for translated descriptions (seen 2026-12-26: a translated description of 4,557 characters and 5,930 bytes was accepted, counter 4557/5000). Only the project's own `tools/upload_youtube.py` cuts by bytes (4,990), so a long description in an Indian script goes in through Studio, not that tool. If over, shorten credits first (group them by licence, one line per licence, names only), then sources to the key claims. Never cut the fairness note or the "disputed" lines.
2. Every sentence is true to the fact-check table. The description goes through Gate B.
3. No verdict words, no motive, no accusation (the fairness rule).
4. No link to anything but sources, licences and our own videos or playlists. No shortened links.
5. Nothing that names or hints at the owner. No personal email. No location.
6. No "subscribe" begging, no emoji rows, no ALL CAPS lines.
7. Not the same first two lines as any earlier video. Not a fixed paragraph repeated across videos, apart from 8.2.8 and 8.2.11.

## 8.3 Chapters

| # | Rule | Source |
|---|---|---|
| 8.3.1 | First stamp is `0:00`. At least 3 stamps. Rising order. Each chapter 10 s or longer. | [Video chapters](https://support.google.com/youtube/answer/9884579) |
| 8.3.2 | Stamps come from the render (`output/CHAPTERS.txt`), never typed by hand. After any re-render they are made again. | OURS |
| 8.3.3 | `0:00` is named for the story, not "Intro" or "Opening": 2 to 4 words that carry the hook. | viewers see it in the progress bar |
| 8.3.4 | Names are 1 to 4 words, the same words as the chapter cards. No verdict words. No spoilers of the last chapter's answer. | `docs/rules/02_STORYTELLING.md` part 5 |
| 8.3.5 | Format `m:ss Name`, one per line, nothing else on the line. | [Video chapters](https://support.google.com/youtube/answer/9884579) |
| 8.3.6 | Manual chapters override automatic ones. Leave "Allow automatic chapters" on; ours win. | same |
| 8.3.7 | Chapters are not shown if the channel has an active strike. Nothing to do but know it. | same |

## 8.4 Corrections line

Shape, after the chapters:

```
Correction:
7:42 The filing is dated November 12, not November 11.
```

"Correction:" must be in English and on its own line. The card does not show if the channel has an active strike. The same correction heads the pinned comment (rule file 01, part 1.9). Source: [Edit video settings](https://support.google.com/youtube/answer/57404).

## 8.5 Tags

1. 20 to 25 tags, 500 characters or fewer in total, counted YouTube's way (owner, 2026-12-26: "put really good tags"). This replaces the earlier "5 to 10 tags".
2. The correct names first, then the names as people misspell them, then the event in 2 or 3 words, then the same names in the story's own language (local spellings for a regional story).
5. Check: `tools/short_check.py projects/<slug>`.
3. No tag that is not in the video. No other channel's name. No trending word that does not apply.
4. Tags never go in the description.

Why: tags play a minimal role; misspellings are their one real use. [Tags](https://support.google.com/youtube/answer/146402).

## 8.6 Hashtags

1. Exactly 3 on a long video, on the last line of the description: the person or company, the place or topic area, and a third that people search for in this story (the party, the event) or the channel (`#YourChannel`). Three is the number that shows above the title; more do not help reach.
2. No spaces inside a hashtag. No hashtag in the title of a long video.
3. Only hashtags that describe this video. Never a hashtag that targets or mocks a person.
4. Reels: not in use since 2026-12-26.

Why: up to three show above the title; over 60 and all are ignored; misleading or harassing hashtags can remove the video. [Hashtags](https://support.google.com/youtube/answer/6390658).

## 8.7 Category, language, licence, other settings

| Setting | Value | Why |
|---|---|---|
| Category | **Education** by default. **News & Politics** when the main event is under 30 days old. Owner decision; see the rulebook's decision list. | The category helps viewers find the video; it is a small signal. Documentary explainers sit naturally in Education. [Edit video settings](https://support.google.com/youtube/answer/57404) |
| Video language | English | Needed for captions and automatic features. |
| Caption certification | "This content has never aired on television in the U.S." | True. |
| Recording date | left empty | The video is made of many dates. |
| Location | left empty | Anonymity. |
| Licence | Standard YouTube licence | Third-party CC material inside does not make the whole video ours to relicense. [Licence types](https://support.google.com/youtube/answer/2797468) |
| Embedding | allowed | Reach. |
| Notify subscribers | on for the long video | OURS |
| Comments | on; held for review: "Basic" (rule file 10) | |
| Playlist | the bucket's playlist from the channel file (Power, Money, Sports, Fame) | Session watch time. |
| Paid promotion | No | |
| Made for kids | **No, not made for kids** | The content is for a general adult audience. A wrong "yes" removes comments, end screens and cards. [Made for kids](https://support.google.com/youtube/answer/9528076) |
| Age restriction | none, unless the owner decides a red story needs it | |

## 8.8 The altered or synthetic content setting

YouTube requires a "yes" when realistic content: makes a real person appear to say or do something they did not, alters footage of a real event or place, or shows a realistic scene that did not happen. It lists as needing no disclosure: help with scripts, titles, thumbnails and infographics, captions, audio repair, and "cloning one's own voice to create voice overs or dubs". [Disclosing use of GenAI content](https://support.google.com/youtube/answer/14328491).

| # | Rule |
|---|---|
| 8.8.1 | Answer **No** when: every picture and clip is real and unaltered in meaning, made graphics and stylised collage pictures are plainly graphics, and the narrator is a made-up voice (`cb:nc_*`) or the owner's own voice model. This is the normal case. The description always says the narrator is an AI voice (8.9). On an election or news story the label would sit on the player as if the footage were made up, so it is not set without cause. |
| 8.8.2 | Answer **Yes** if a video ever holds a realistic made scene, an altered clip, or any synthetic voice of a real person. Our own rules forbid all three, so a "yes" means a rule was broken: stop and check. |
| 8.8.3 | Write the answer and the reason in the SETTINGS line of the upload file. |
| 8.8.4 | YouTube may add a label by itself. Do not argue with it; note it in the project. |
| 8.8.5 | Re-read the Help page in every `/policy-watch` run. This rule follows the page, and the page changes. |

## 8.9 The voice line in the description

With the made-up narrator (the rule since 2026-12-26) the line is: **"The narrator is an AI voice (text-to-speech). It is a made-up voice, not the voice of any real person."** YouTube does not ask for a label for this; viewers still get a straight answer.

When the owner's own voice model is used instead, the wording is: **"Narration: the channel's narrator. Some narration is produced with voice synthesis built from the narrator's own recordings."**

- Never the owner's name, never "my voice", never the tool's brand name.
- If the owner reads a whole script himself (option A), the second sentence is dropped.
- The owner may shorten this to "Narration: the channel's narrator." That is his decision (see the rulebook's decision list).
- If a commenter asks "is this AI?", the answer is in rule file 10 (10.4).

## 8.10 Captions

1. Upload our own `.srt` for the long video ("Upload file", "With timing"). Do not rely on automatic captions or on YouTube's automatic translation.
7. Translated subtitles, titles and descriptions are a standard step after posting: `docs/RULEBOOK.md` item 39 (same cues and time codes as the English, a separate back-translation check, each description keeps sources and credits and stays under 5,000 characters, said plainly to be machine translated).
2. The `.srt` holds the normal spelling of names (not the respellings given to the voice).
3. It is made from the final narration timing, then real clips' words are added with the speaker's name in brackets on first appearance: `[Speaker Name] ...`.
4. Lines of 42 characters or fewer, 2 lines at most, 1 to 6 s on screen.
5. Words spoken in a real clip are transcribed exactly. If a word is unclear, write `[inaudible]`. Never guess a real person's words.
6. After any re-render the `.srt` is made again.

Why: captions make every word searchable and readable with sound off, and wrong automatic captions on a name or a legal word are a fairness risk. [Add subtitles and captions](https://support.google.com/youtube/answer/2734796).

## 8.11 End screen

| # | Rule | Source |
|---|---|---|
| 8.11.1 | The video's end card holds for 8 to 15 s with clear space for the elements. The end screen sits inside the last 5 to 20 s. | [End screens](https://support.google.com/youtube/answer/6388789) |
| 8.11.2 | Elements: one video element set to "Best for viewer" (until we have 5 or more long videos, then our closest related video), one playlist element once a playlist holds 3 or more videos, and the subscribe element. Three elements, four at most. | same (up to four elements) |
| 8.11.3 | The spoken ask finishes before the last 3 s. The elements are on screen while it is spoken. | `docs/rules/02_STORYTELLING.md` part 8 |
| 8.11.4 | End screens are set in Studio. The assistant lists the element positions and times in the upload file; the owner (or Greenroom, if it can) sets them. | owner step |

## 8.12 Cards

1. 0 to 3 cards a video. 5 is the limit. [Info cards](https://support.google.com/youtube/answer/6140493)
2. A card appears only where the narration mentions something we have a video about. Never in the first 60 s. Never in the last 20 s (the end screen hides it).
3. With fewer than 3 long videos on the channel, use no cards.
4. A claimed video may lose its cards. Nothing to do.

## 8.13 The pinned comment

**Since 2026-12-26: no comment is posted unless the owner says so for that video. Sources and credits live in the description, so the video is complete without a pinned comment.** When he asks for one, it follows the structure below; rules for tone and approval are in rule file 10.

Structure:

1. Correction lines, if any, at the very top.
2. One sentence on what the video rests on.
3. One real question with two sides (rule file 10, part 10.6). Not bait.
4. "Full credits:" then every picture, clip, document and track: title, author, source link, licence. From `output/CREDITS_LONG_<slug>.txt`.
5. If the credits pass the comment length limit, they continue in a reply to the pinned comment.

## 8.14 Reel metadata

Not in use: Shorts were taken out of the workflow on 2026-12-26 (owner). Old rules: `(archived, not in this repo) `.

---

## 8.15 Fill-in template (long video)

```
TITLE:
<from PACKAGING.md, passed Gate B>

DESCRIPTION:
<Line 1: what this is, main names in the first 60 characters, 120 or fewer>
<Line 2: the central question or promise, 140 or fewer>

<Hook paragraph: 2 to 4 sentences, new words, names the documents>

<Fairness note: who is not named; which claims are reported and untested; news excerpts short and credited>

0:00 <2 to 4 words for the hook>
<m:ss> <Chapter name>
<m:ss> <Chapter name>
...

<only if needed>
Correction:
<m:ss> <what is right>

Fact-checked on <date>. Sources by chapter:
<Chapter name>
- <claim in a few words>: <link>
...
Disputed or not yet known:
- <point>: <who says what>
Corrections: if we got something wrong, tell us in the comments. Fixes are pinned within 24 hours.

Pictures, clips and documents are real and credited on screen.
- <Licence>: <authors>
- Public domain and public filings: <sources>
- News excerpts (not licensed; short, for commentary): <outlets>
Thumbnail photos: <author, licence, what was changed>

Music: <"Title" by Author (link). Licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Edited.>  OR  Music and effects: made by this channel.
The narrator is an AI voice (text-to-speech). It is a made-up voice, not the voice of any real person. No AI-made pictures are used.

#<PersonOrCompany> #<PlaceOrTopic> #<PartyEventOrYourChannel>

TAGS (20 to 25, 500 characters or fewer):
<name>, <name>, <misspelling>, <event in 2 or 3 words>, ..., <the same names in the story's own language>

PINNED COMMENT (only if the owner asks for one):
<Correction lines if any>
<One sentence: what the video rests on.>
<One question with two sides.>
Full credits:
<title, author, link, licence> ...

END SCREEN: last <n> s. Video element (best for viewer) at <x,y>; subscribe at <x,y>; playlist <name> at <x,y>.
CARDS: <m:ss -> video title> or none.

SETTINGS: Category <Education | News & Politics> | Language English | Not made for kids | Altered or synthetic content: No (real material, unaltered; narrator's own voice model) | Licence standard | Comments on, hold: Basic | Playlist <name> | Captions: upload <file>.srt | Notify subscribers: yes
```

---

## Pass or fail checklist

- [ ] Line 1 is 120 characters or fewer and holds the main names in its first 60. Line 2 is 140 or fewer. Neither repeats the title or an earlier video.
- [ ] Description is 5,000 characters or fewer and passed Gate B.
- [ ] Chapters: `0:00` first, 3 or more, rising, each 10 s or longer, taken from the final render.
- [ ] Sources block present, primary sources first, with the "disputed or not yet known" lines.
- [ ] Corrections promise line present. A "Correction:" block after the chapters if one exists.
- [ ] Credits grouped by licence, in the description; thumbnail photo credits; news excerpts named as not licensed.
- [ ] Music credit line matches the usage log.
- [ ] AI-voice line present; nothing names or hints at the owner.
- [ ] Exactly 3 hashtags; 20 to 25 tags within 500 characters, in English and the story's own language; no keyword lists in the description. `tools/short_check.py projects/<slug>` has no FAIL.
- [ ] Category, language, licence, playlist set as in 8.7.
- [ ] Not made for kids. Altered content answered with its reason.
- [ ] `.srt` made from the final render, names spelled normally, clip speakers labelled.
- [ ] End card holds 8 to 15 s; end screen elements and times listed.
- [ ] Translated titles, descriptions and subtitles made and checked, or listed as left (rulebook item 39). A pinned comment only if the owner asked.

Any unticked box is a fail.

## 8.x Image file sizes (owner, 2026-12-23)

Every image that gets uploaded is taken from an `upload_ready/` folder, never from the working files. `tools/upload_images.py make <folder>` writes the copies; `check` fails if one is missing, stale or over its limit. Limits we keep (stricter of YouTube Help, read 2026-12-23, and the owner's 6 MB ceiling): banner under 4 MB at 2560x1440 (YouTube: 6 MB), profile picture under 4 MB, watermark PNG under 1 MB with transparency, thumbnails under 2 MB. The run summary (`tools/longform_run.py summary`) makes and checks the project's copies; after changing channel art run `tools/upload_images.py make channel_art/your-channel`. Originals are kept.
