# 00 YouTube platform rules (every channel, every video)

> This rule file is shared with the long-form repo (github.com/dhwanilTrojanpy/youtube-long-form-automation) and written for every kind of video. Where it names a file this repo does not have, that file lives there. For a Short, `docs/RULEBOOK.md` and `docs/rules/04_STORY_METHOD.md` decide.

Written 2026-12-23 on the owner's order: "keep this rules most important so that no one misses it. find each and every rules for all departments and update workflows".

**Read this file first, before any other rule file, on every channel.** It lists what YouTube itself requires and forbids, taken from YouTube's own pages (opened 2026-12-23, links in each row). The other rule files say how we make good videos. This file says what gets a video removed, a channel struck, or monetization refused. When a creative rule and this file disagree, this file wins. Only the fairness rule in `docs/RULEBOOK.md` is stricter.

It applies to: long videos, thumbnails, titles, descriptions, tags, comments, community posts, and every channel in `config/channels/`, including any channel or workflow added later. A new workflow is not allowed to post until it names the gate that enforces each part of this file.

Not covered here: the first video was built before this file. The owner said on 2026-12-23 not to rework it. Everything after it follows this file.

`tools/policy_watch.py` re-reads these pages each cycle. When it reports CHANGED, update this file the same day.

---

## The twelve things that end or demonetize a channel

1. **Videos that look made from one template.** Same structure, same beats, same look, different nouns. YouTube calls this inauthentic content and judges the whole channel.
2. **Mass production by automation.** Many near-identical videos made with AI scripts, the same music and the same imagery. This is also in the spam policy, so it can bring strikes, not only lost ads.
3. **Other people's content without real added value.** Clips, compilations or re-uploads with little narration of our own. Credit, a disclaimer or permission does not fix it.
4. **Copyright takedowns.** Three strikes in 90 days can end the channel. A few seconds can still be claimed. Fair use is decided by courts, not by us.
5. **Misleading title, thumbnail, description or tags.** The video must deliver what they promise.
6. **A real person made to say or do what they did not,** or a realistic made-up scene, without the altered-content label. Repeated non-disclosure can suspend monetization.
7. **Manipulated or misattributed footage.** Old footage shown as new, footage from one place shown as another, doctored clips.
8. **Content that is not advertiser-friendly.** Strong profanity in a title or thumbnail, graphic violence, shock, exploiting a tragedy, hateful or demeaning content.
9. **Impersonation.** Copying another channel's name, look or branding, or a person's voice or likeness.
10. **Fake engagement and spam.** Bought views, sub-for-sub, bots, repeated comments, repeated low-effort polls, videos made mainly to send people off YouTube.
11. **Harassment, hate, doxxing, threats,** in a video or in anything we write under it.
12. **Tricks to dodge detection.** Mirroring, speeding up, pitch-shifting or filtering someone else's material so it is not matched.

---

## Rules by department

"Gate" names what stops a video that breaks the rule.

### 1. Topic and research

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P1.1 | Each video has its own topic and angle. No topic repeated, no angle already told by 3 or more of the top results. | [Channel monetization policies](https://support.google.com/youtube/answer/1311392): repetitive content | `tools/short_unique.py --search` |
| P1.2 | Never build a video to profit from a tragedy, and never use a tragic event's keywords to pull traffic. Loss of life is covered only as factual, non-exploitative explanation. | [Advertiser-friendly guidelines](https://support.google.com/youtube/answer/6162278): sensitive events | news radar colours; owner's OK for red stories |
| P1.3 | Child abuse, sexual abuse, self-harm, suicide, eating disorders, domestic abuse and abortion are never the main subject of a video without the owner's word. A passing mention is allowed. | same page: controversial issues | owner; `compliance.py` sensitive-topic warning |
| P1.4 | No health, election or census claims that go against official sources. No get-rich-quick promises. | [Misinformation](https://support.google.com/youtube/answer/10834785), [Spam and scams](https://support.google.com/youtube/answer/2801973) | `/fact-check-story` |
| P1.5 | Money and politics videos explain and cite. The narrator never poses as a licensed expert or gives personal advice. | Channel monetization policies: AI personas presenting as human experts are not monetized | fact check; review gate |

### 2. Script

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P2.1 | Our own words. No run of 12 or more words from anyone else's video, under 2% shared 8-word phrases. Never read an article or headline list aloud. | Reused content | `tools/short_unique.py` |
| P2.2 | Each script differs from our earlier ones: under 25% shared phrasing, a different opening line, a different structure. | Inauthentic content: "looks like it's made with a template" | `tools/short_check.py` |
| P2.3 | Real commentary carries the video: explanation, context, timeline, numbers, what happens next. | Reused content: "significant original commentary" | review gate |
| P2.4 | No strong profanity anywhere. No profanity at all in the first 30 seconds. No slurs. No graphic description of violence or injury. | Advertiser-friendly: inappropriate language, violence | `tools/short_check.py` |
| P2.5 | Nothing that shames, insults or singles out a person or a group. | Advertiser-friendly: hateful and derogatory, incendiary and demeaning | fairness rule; fact check |
| P2.6 | Every fact is sourced. What is not yet known is said to be unknown. | Misinformation | `/fact-check-story` Gate A and Gate B |

### 3. Voice

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P3.1 | Only the channel's own narrator voice. Never a clone or imitation of any other real person. | [Altered content](https://support.google.com/youtube/answer/14328491); [impersonation](https://support.google.com/youtube/answer/9229980) | rule file 05; `tools/short_listen.py` |
| P3.2 | Real people are heard only in their own real recordings, unaltered in meaning. | Altered content; manipulated content | rule file 06 part 6.7 |
| P3.3 | The owner's cloned own voice needs no disclosure. Any other synthetic voice of a real person would, and we do not make one. | Altered content: "cloning your own voice for voiceovers" is exempt | rule file 08 part 8.8 |

### 4. Pictures, clips and animation

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P4.1 | Other people's moving footage is a supporting layer under our narration. Each clip 15 s or less, all moving clips 45% of the running time or less. | Reused content | `tools/short_check.py` |
| P4.2 | TV news excerpts: 10 s or less each (15 s hard limit), under 20% of the running time, from the broadcaster's own official channel or site, banner kept, source and date on screen, our narration before and after. | Reused content; [fair use](https://support.google.com/youtube/answer/9783148): amount used, effect on the original | `tools/short_check.py` |
| P4.3 | Never mirror, speed up, slow down, re-pitch, crop out a banner or filter someone else's clip to avoid a match. | Spam policy: detection evasion | rule file 06 part 6.7; review gate |
| P4.4 | Never show old footage as current, or footage of one place or event as another. Every clip and picture carries its real source and date. | Misinformation: misattributed content | source-line check in `tools/short_check.py`; fact check |
| P4.5 | Never cut, reorder or subtitle a clip so a person seems to say something they did not. | Misinformation: manipulated content | fact check Gate B |
| P4.6 | No AI picture or AI clip of a real person, a real event or a real place shown as real. Your Channel shows no AI visuals at all. A channel that does use them (Second Channel) labels each on screen and answers "Yes" to altered content when the scene looks realistic. | Altered content | `tools/short_check.py` (no AI visuals; no named person in a prompt) |
| P4.7 | Animation, layout, colour, transitions and music change from video to video. No more than 15% of scenes reuse an earlier set-up. Only the logo, watermark and voice stay. | Inauthentic content | variety rule B; `tools/short_unique.py` animation check; theme ledgers |
| P4.8 | Never a slideshow of stills or scrolling text with thin narration. Something we made moves on screen throughout. | Inauthentic content: "image slideshows or scrolling text with minimal or no narrative" | `tools/short_check.py` (3 or more kinds of visuals); review gate |
| P4.9 | No gore, dead bodies, graphic injury or shock imagery, in the video or its first seconds. | Advertiser-friendly: violence, shocking content | review gate; contact sheet |
| P4.10 | Nothing from the study folders or from a competitor's video is ever reused. | Reused content; copyright | `tools/short_check.py` |
| P4.11 | Pictures are public domain, free-licence with credit, official, or our own. No news-agency photos. | Copyright | credit files; `tools/short_check.py` |

### 5. Music and sound

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P5.1 | Music is made by our own tools or properly licensed and logged. No commercial track, no music performance inside a clip. | Copyright; [Shorts monetization](https://support.google.com/youtube/answer/12504220): a Short over one minute with claimed content cannot be monetized | rule file 06 parts 6.8, 6.9 |
| P5.2 | The same music is not reused video after video. | Spam policy: mass-produced channels "reusing the same music" | `research/longform_music_used.md` |

### 6. Title and thumbnail

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P6.1 | The title and thumbnail promise only what the video delivers. Every claim in them is in the script and passed the fact check. | Spam policy: misleading metadata and thumbnails; [thumbnails policy](https://support.google.com/youtube/answer/9229980) | `03_TITLE_AND_THUMBNAIL.md` part 8; `tools/short_check.py`; Gate B |
| P6.2 | No profanity, no "shocking", "18+", "gone wrong" style bait, no gore, no sexual imagery in a title or thumbnail. | Advertiser-friendly; thumbnails policy | `tools/short_check.py` |
| P6.3 | No copying of another channel's thumbnail layout, name, logo or branding. No real person's likeness altered. | Thumbnails policy: impersonation | review gate shelf; `tools/short_unique.py` title check |
| P6.4 | No tragic-event keywords used for reach. | Advertiser-friendly: sensitive events | fact check; owner for red stories |
| P6.5 | Thumbnail layout, colour and word shape differ from the last video. | Inauthentic content | variety rule B |

### 7. Description, tags and settings

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P7.1 | Description, tags and hashtags describe this video only. No unrelated or trending keywords, no competitor names as bait. | Spam policy: misleading metadata | rule file 08 parts 8.5, 8.6 |
| P7.2 | "Not made for kids" on every upload. | [Made for kids](https://support.google.com/youtube/answer/9528076) | rule file 08 part 8.7 |
| P7.3 | "Altered or synthetic content" is answered for every upload, with its reason written in the settings line. | Altered content | rule file 08 part 8.8 |
| P7.4 | Links go only to sources and our own pages. Never to anything a viewer would be misled or harmed by. | Spam policy: off-platform diversion; misinformation applies to links | rule file 08 part 8.2 |
| P7.5 | Paid promotion is ticked if a video is ever sponsored. Today: none. | Ad policies | rule file 08 part 8.7 |
| P7.6 | Sources are listed. A correction is added openly when a fact proves wrong. | Misinformation | rule file 01 part 1.9 |

### 8. Reels and daily reach Shorts (not in use since 2026-12-26)

Shorts were taken out of the workflow on 2026-12-26 (owner). Archived rules: (archived, not in this repo) . The platform facts below are kept for reference; no step uses them.

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P8.1 | Every Short passes the same platform checks as a long video before it can post: compliance, facts, sources, no repeated formula. Volume is allowed. Sameness is not. | Channel monetization policies; spam policy; Shorts monetization: views of non-original Shorts do not count | `reach_short.py check` |
| P8.2 | A Short posts only when its check result exists and says pass. A missing result means do not post. | same | Greenroom |
| P8.3 | Once a week the last 14 Shorts of each channel are compared side by side for repeated hooks, structure and visuals, and the owner sees the result. | Inauthentic content is judged across several videos in a row | `reach_short.py weekly <channel>` |
| P8.4 | Never download, re-upload, re-voice or re-cut someone else's Short. | Reused content; scraped content | `(archived, not in this repo) REACH.md` |
| P8.5 | A Short over one minute must carry no claimable music or clip. | Shorts monetization | `(archived, not in this repo) 09_REELS_DISTRIBUTION.md` |

### 9. Publishing

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P9.1 | Never upload the same video twice, or a near-copy of one already posted. | Spam policy: a few variations are allowed, mass copies are not | `"variant_of"`; Greenroom |
| P9.2 | On any takedown or strike: stop all uploads and tell the owner the same day. | [YPP eligibility](https://support.google.com/youtube/answer/72851): no active strikes | rule file 11 parts 11.8, 11.9 |
| P9.3 | Only the owner disputes a copyright claim. | A rejected dispute can become a takedown | rule file 11 part 11.8 |
| P9.4 | The channel posts at least once every 6 months. | YPP: monetization may be turned off after 6 months without uploads | cycle |
| P9.5 | While a Partner Program application is under review, no videos are deleted and no big metadata changes are made. | Channel monetization policies | owner |

### 10. Comments and community

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P10.1 | Asking viewers to like, subscribe or comment is fine. Never offer anything in return, never sub-for-sub, never buy views or use bots. | Spam policy: engagement manipulation | rule file 10 |
| P10.2 | No repeated or copy-pasted comments, ours or on other channels. No stream of low-effort polls. | Spam policy: comment spam, fake engagement | rule file 10 parts 10.3, 10.10 |
| P10.3 | Hate, threats and private details in comments are removed and reported, never answered. | Community Guidelines: harassment, hate | rule file 10 part 10.8 |
| P10.4 | Nothing is posted or replied in public by an assistant without the owner's standing approval. | owner | rule file 10 part 10.9 |

### 11. The channel as a whole, and adding channels

| # | Rule | Why (YouTube) | Gate |
|---|---|---|---|
| P11.1 | A reviewer watching any five videos in a row must see five different pieces of work. | Inauthentic content is judged on the channel, and reviewers "may check other parts of your channel" | variety rule B; ledgers |
| P11.2 | Each channel has its own subject, look, voice and formats. No video, script or picture set is shared between channels. Channels do not link to or promote each other in bulk. | Spam policy covers "coordinated channel networks" | one video, one channel (CLAUDE.md) |
| P11.3 | Never open a second channel to get around a strike or a rejection. | Community Guidelines: circumvention | owner |
| P11.4 | The channel's name, logo and banner are our own and copy nobody. | Impersonation | brand kit |
| P11.5 | Partner Program entry: 1,000 subscribers plus 4,000 public watch hours in 12 months or 10 million Shorts views in 90 days, 2-Step Verification on, no active strikes. After a first rejection, re-apply after 30 days. | YPP eligibility | owner |

---

## The gaps found on 2026-12-23, closed in code on 2026-12-24

1. (Not in use since 2026-12-26.) **Reach Shorts get the platform checks.** `tools/reach_short.py check` now also needs: `FACT_CHECK.md` saying PASS, 2 sources from 2 different sites, no profanity, graphic words or shock bait, and under 25% shared phrasing with any earlier script.
2. (Not in use since 2026-12-26.) **Repeated formula.** The same check compares the spoken hook, the closing question, the end card and the order of visuals with the channel's last 5 reach Shorts. `tools/reach_short.py weekly <channel>` writes the side-by-side table of the last 14 to `research/reach/` for the owner.
3. (Not in use since 2026-12-26.) **Greenroom posts a reach Short only on a pass.** Both `SHORTS_CHECK.json` and `REACH_CHECK.json` must exist and say pass. A missing result never posts.
4. **News excerpts.** `tools/short_check.py` blocks a video whose broadcaster excerpts pass 20% of the running time or whose excerpt has no link to the broadcaster's own channel or site in its credit file, and warns on an excerpt over 10 s (15 s still blocks).
5. **Title and thumbnail.** Shock bait, profanity in the narration, and a title whose words are mostly absent from the story now stop the video.

Still judged by a person or the review gate, not by code: whether the commentary is substantial (P2.3), whether an excerpt really comes from the official channel (the code checks that a link is recorded, not where it leads), gore or shock in pictures (P4.9), and copied thumbnail layouts (P6.3).

## Pass or fail checklist (every video, before it posts)

- [ ] Own topic, own angle, own script. Not a repeat of ours or anyone's.
- [ ] Structure, look, music and hook differ from the last video.
- [ ] Our narration carries it. Clips within the limits, credited, dated, unaltered.
- [ ] No AI visual shown as real. No real person made to say or do anything.
- [ ] Title, thumbnail, description and tags are true to the video and free of bait.
- [ ] No profanity early, no gore, no shock, no tragedy used for reach.
- [ ] Every fact sourced, fact check PASS.
- [ ] Not made for kids. Altered content answered with its reason.
- [ ] Check results exist and say pass.

Any unticked box means the video does not post.
