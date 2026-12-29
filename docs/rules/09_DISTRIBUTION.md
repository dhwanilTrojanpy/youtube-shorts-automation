# 09 Reels: distribution rules (Your Channel)

> This rule file is shared with the long-form repo (github.com/dhwanilTrojanpy/youtube-long-form-automation) and written for every kind of video. Where it names a file this repo does not have, that file lives there. For a Short, `docs/RULEBOOK.md` and `docs/rules/04_STORY_METHOD.md` decide.

Written 2026-12-23. Standing rules. Part of `docs/RULEBOOK.md` (section 09).

**How a reel is written is in `docs/rules/02_STORYTELLING.md` part 7 (the four reels) and part 8 (endings). How it looks is in `docs/rules/04_DESIGN.md`. This file is about posting them:** order, spacing, titles, hashtags, the link to the long video, first frame, loop, and other platforms.

Every long video has four reels (YouTube Shorts, 9:16): reel 1 is the trailer (25 to 40 s), reels 2 to 4 each explain one topic (35 to 58 s). The standalone daily reach Shorts in `docs/REACH.md` are a separate workflow and are not covered here, except for spacing (9.3.5).

Sources saved in `research/ops/`.

---

## 9.1 What YouTube says about Shorts and long videos

| Fact | What it means for us | Source |
|---|---|---|
| The system learns a viewer's interests across Shorts, long videos and posts. A viewer of your long videos may be shown your Shorts. But YouTube says crossing formats "is not common behavior". | Reels build reach and recognition. Do not expect most reel viewers to watch the long video. Each reel must be worth watching alone. | [Good to know about recommendations](https://support.google.com/youtube/answer/16559651) |
| The Shorts feed "may tune up on the recency of content". | Spread the four reels over days, so there is always a recent one. | same |
| Trying a new format does not confuse the system or hurt the channel. Each piece is judged on how viewers respond to it. | Four reels a video is safe. A weak reel does not punish the long video. | same |
| One weak video does not penalise a channel. | Post the planned reels even if the first is slow. | same |
| A Shorts view now counts when the Short starts to play. "Engaged views" is the older, stricter number. | Judge reels by engaged views and by viewed-versus-swiped, never by raw views. | [Get started with Shorts](https://support.google.com/youtube/answer/10059070) |
| A related video can be set on a Short. Viewers see a link under the channel handle. It needs advanced feature access. The target must be public or unlisted. | Every reel links to its long video. The long video must be public first. | [Add a related video to your Shorts](https://support.google.com/youtube/answer/14075157) |
| Square or vertical video up to 3 minutes is a Short. | No `#Shorts` tag is needed. | [Three-minute Shorts](https://support.google.com/youtube/answer/15424877) |
| A Short over one minute with any active copyright claim is blocked everywhere. | A reel with a news excerpt or a library track is 60 s or less. Always. | same |
| A/B testing of titles and thumbnails does not work on Shorts. | A reel's first frame and title are chosen once, carefully. | [A/B test titles and thumbnails](https://support.google.com/youtube/answer/13861714) |
| Publish time is not known to affect long-term performance. | Fixed, simple slots. No time folklore. | [Performance FAQ](https://support.google.com/youtube/answer/141805) |

## 9.2 Order

| # | Rule | Why |
|---|---|---|
| 9.2.1 | The long video goes public first. No reel is posted before it. | The related-video link needs a public target, and a reel that sends people to nothing wastes its best hours. |
| 9.2.2 | **Reel 1 (the trailer) is first**, the same day, 2 to 3 hours after the long video. | It asks the question the long video answers, while the long video is new. |
| 9.2.3 | Reels 2, 3 and 4 follow in order of strength: the one the review gate scored highest goes next. Ties: the one with a number in its hook. | The strongest topic reel gets the freshest window and teaches us most. |
| 9.2.4 | The last reel is the one whose topic sits latest in the long video. | It keeps something back for the final push. If this clashes with 9.2.3, 9.2.3 wins for the second slot only. |

## 9.3 Spacing

The cycle posts a long video on Wednesday and on Sunday (`docs/CYCLE.md`).

| Slot | When | What |
|---|---|---|
| D0 | POST day, at the chosen time (rule file 11, part 11.3) | long video goes public |
| D0 + 2 to 3 h | same day | reel 1 (trailer) |
| D+1 | next day, the reel slot | strongest topic reel |
| D+2 | the day after | second topic reel |
| D+3 | the day after that, at least 4 h before the next long video if one is due | last topic reel |

Rules:

1. One reel from the long video per day. Never two within 20 hours.
2. The reel slot is the same clock time each day. Until the channel has its own numbers, use the slot in the channel file (`schedule.slot_note`). After 10 reels with 7 days of data each, move it by the method in rule file 11 (11.3).
3. A reel is uploaded private, checked in Studio for claims, then scheduled.
4. If the long video is delayed, every reel moves with it. If the long video is pulled, unposted reels are held.
5. Reach Shorts (`docs/REACH.md`) share the channel. Keep 3 hours or more between any two Shorts on the channel, and no more than 3 Shorts a day in all. A reel from the long video has priority over a reach Short for a slot.
6. If a correction is open on the long video, hold the reel that repeats the corrected claim until its script and captions are fixed and re-checked.
7. **Never publish Shorts in a batch.** One Short at a time; nothing else goes public within the 3 hours of rule 5, and the posting queue takes one Short a day (`tools/short_queue.py`). Why: in each batch posted within minutes on this channel, one Short took most of the views (1,181 against 126, 64 and 60; 862 against 288, 252 and 207; 1,088 against 305 and 193; read 28 December 2026).

## 9.4 The link to the long video

1. Every reel: in Studio, Content, open the Short, set **Related video** to the long video, save. [Help page](https://support.google.com/youtube/answer/14075157).
2. This needs advanced feature access (owner step, once; rule file 11, part 11.10). Until then the reel's description carries the long video's title in words, and the pinned comment on the reel names it.
3. The spoken ending line of each reel points to the full video in different words (`docs/rules/02_STORYTELLING.md` part 8).
4. The channel's reply or pinned comment on a reel may hold the long video's link once the owner's standing approval exists (rule file 10).
5. After posting, check that the link shows under the handle on a phone.

## 9.5 Titles, descriptions, hashtags

| # | Rule | Why | Source |
|---|---|---|---|
| 9.5.1 | Title 40 to 60 characters. The most important words in the first 30. | Only part of a title shows in the feed. | [Title tips](https://support.google.com/youtube/answer/12340300) |
| 9.5.2 | The title is not the on-screen hook repeated. Hook and title work as a pair: one names the surprise, the other the person or event. | Two chances to hold a viewer, not one said twice. | `docs/rules/03_TITLE_AND_THUMBNAIL.md` part 6 |
| 9.5.3 | No title shape, first word or hook reused from any earlier reel, or shared between the four. | Nothing repeated. | `docs/CYCLE.md` |
| 9.5.4 | The fairness rule holds in full. A reel title never states as fact what the script only reports. No verdict word. No question that implies guilt. | A reel title is read by the largest audience of all. | `docs/rules/03_TITLE_AND_THUMBNAIL.md` part 7 |
| 9.5.5 | Limited capitals, no emoji, no "you won't believe". | YouTube's own title advice; and cheap-looking titles lose trust. | [Title tips](https://support.google.com/youtube/answer/12340300) |
| 9.5.6 | Description: 1 or 2 sentences on what the reel explains; then "Full story: [the long video's title]"; then "Sources:" with the 1 to 3 links that support this reel; then the compact credits for what is shown; then the voice line; then hashtags. | A reel stands alone, so its sources travel with it. | rule file 08 |
| 9.5.7 | Hashtags: 2 or 3. The person or company, the topic, `#YourChannel`. None in the title. | Up to three show; unrelated ones can remove the video. | [Hashtags](https://support.google.com/youtube/answer/6390658) |
| 9.5.8 | Settings: not made for kids; altered content "No" with the same reason as the long video; category as the long video; captions uploaded from the reel's `.srt`. | Same rules as the long video. | rule file 08 |
| 9.5.9 | Each reel's words pass `/fact-check-story` Gate B before posting. | New sentences can carry new errors. | rule file 01 |

## 9.6 First frame

A Short has no reliable custom thumbnail from a computer upload, and in the feed it simply starts. So the first frame is the thumbnail and the hook.

1. Frame 1 is a real picture of the subject, full height, with the on-screen hook already readable (6 words or fewer, one key word marked). No fade from black. No logo first. No title card first.
2. The first spoken word is at 0.0 s. Music at 0.0 s.
3. The hook text sits in the safe middle: nothing important in the top 12% or the bottom 25% of the height, or within 6% of the sides. The app's buttons, the handle, the caption and the related-video link cover those areas.
4. Frame 1 is viewed as a still at phone size (about 270 by 480) before posting: the face or object reads, and the hook reads in under one second.
5. The four reels' first frames differ from each other and from every earlier reel: a different picture, a different hook, a different dominant colour.
6. A face in frame 1 follows the fairness rule: no crime word beside it, no red stamp, no bars.
7. In Studio's thumbnail picker (mobile), choose frame 1 or the nearest frame that holds the hook text.

## 9.7 The loop

Shorts replay by themselves. A replay counts, and a clean seam keeps a viewer for a second pass.

1. No dead air at the end: 0.3 s or less after the last spoken word. No fade to black. No end logo hold longer than 0.8 s.
2. The last frame and the first frame share one thing (the same picture family, or the hook's key word returning), so the restart does not feel like a cut to something new.
3. The ending line may hand back to the hook ("...which is why the number was fifty.") when it reads naturally. Never force it.
4. The ask stays (3 to 8 words, `docs/rules/02_STORYTELLING.md` part 8). It is spoken over moving picture, not over a static card.
5. The seam is checked by viewing the last 1 s and the first 1 s joined.

## 9.8 Other platforms (only if the owner asks)

**Default: reels are posted to YouTube only.** Nothing is posted to Instagram, TikTok, Facebook, X or anywhere else unless the owner asks in his own words, per platform. If he does:

1. He creates and signs in to the account. The assistant never creates an account and never types a password.
2. Export a clean file: no YouTube words in the ask ("subscribe" becomes "follow"), no YouTube interface in frame, same captions burned in.
3. The same fact-checked script. No new claims.
4. News excerpts carry the same copyright risk on every platform, and each platform has its own claim system. Reels with an excerpt are cross-posted only with his specific yes.
5. Our own music cues only. Library tracks may be claimed there too.
6. The description holds the sources lines. The profile link points to the YouTube channel.
7. Post there 24 hours or more after YouTube, so YouTube has the first window.
8. Log each post in `projects/<slug>/POSTED.md`: platform, address, date.

## 9.9 After posting

1. At 24 h and 7 days, record for each reel: engaged views, viewed versus swiped, average percentage viewed, likes, comments, subscribers gained, and clicks on the related video if Studio shows them. Save in `research/reach/` beside the reach Shorts table.
2. Compare the four: which hook kind held (number, object, contrast, question).
3. After 5 videos (20 reels), write the hook kinds that held twice into `config/playbook.md` and drop the ones that failed twice.
4. A reel is never deleted and re-uploaded to "try again". Learn and apply it to the next video.

---

## Pass or fail checklist

Before posting each reel:

- [ ] The long video is public.
- [ ] The reel passed the review gate (rule file 12) and Gate B.
- [ ] 60 s or less if it holds a news excerpt or a library track.
- [ ] Frame 1: real picture, hook readable, inside the safe area, checked at phone size.
- [ ] First word and music at 0.0 s.
- [ ] Last 0.3 s clean; seam checked.
- [ ] Title 40 to 60 characters, not reused, fair.
- [ ] Description has the reel's sources and credits. 2 or 3 hashtags.
- [ ] Not made for kids. Altered content answered. Captions uploaded.
- [ ] Related video set to the long video (or named in words if the feature is not unlocked).
- [ ] 20 hours or more since the last reel from this video; 3 hours or more since any Short on the channel.
- [ ] Posted to YouTube only, unless the owner asked for another platform.

Any unticked box is a fail.
