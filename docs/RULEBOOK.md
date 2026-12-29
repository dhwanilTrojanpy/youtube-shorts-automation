# Rulebook: one story Short, from radar to 28 days after posting

One numbered list. For each step: the rule file, the tool or skill, the gate, and the file it leaves in `projects/<slug>/`.
`python pipeline.py list` prints the same steps; `python pipeline.py run <step> projects/<slug>` runs one alone.

**Before anything:** `docs/rules/00_YOUTUBE_PLATFORM_RULES.md`. It beats every creative rule.
**The fairness rule is absolute:** no topic, title, cover, line or picture pairing may read as an accusation or claim more than the record shows.
**Nothing is uploaded without the owner's word for that Short.** With no answer about visibility, an upload is private.

| # | Step | Rule | Tool or skill | Gate | Leaves |
|---|---|---|---|---|---|
| 1 | Policy watch | `rules/00` | `tools/policy_watch.py` | No change blocks the format | `research/policy/` |
| 2 | Shorts radar | `rules/01` part 4, `rules/02` | `tools/shorts_radar.py`, skill `/shorts-radar` | Report names outliers and their shape; nothing is downloaded | `research/reach/` |
| 3 | News radar | `rules/04` 4.3 | `tools/news_radar.py --youtube` | Only stories confirmed by 3 or more outlets | `research/news/` |
| 4 | Candidates and numbers | `rules/04` 4.2 | `tools/topic_check.py` | 6 to 10 candidates with numbers | `research/topics/` |
| 5 | Topic swarm | `rules/04` 4.2 | skill `/short-story` phase 1; seats in `agents/` | All seven tests; no veto; angle is new | `TOPIC.md` |
| 6 | Sources and pictures | `rules/04` 4.2 tests 4 and 5 | `tools/capture_page.py`, `tools/media.py`, `tools/footage.py` | 2 or more sources, 1 primary; every picture has a licence line | `sources.md`, `PICTURES.md`, `reference/INDEX.md` |
| 7 | Script | `rules/04` 4.4, 4.5 | skill `/short-story` phase 2 | Line rules pass; hook shape differs from the last three | `SCRIPT_DRAFT.md`, `lines.json`, `script.json`, `VOICE.md` |
| 8 | **Gate A: fact check** | `rules/00`, fairness rule | skill `/fact-check-story` (a fresh agent) | Zero WRONG, zero NOT FOUND, every fairness item passes. **No voice is made before this.** | `FACT_CHECK.md` |
| 9 | Voice | `rules/05` | `tools/short_voice.py`, then `tools/short_assemble.py` | Speech-to-text hears every name and number right | `voice_parts/`, `voice.wav`, `voice_times.json` |
| 10 | Picture build | `rules/03`, `rules/04` 4.6, `docs/FOLD_ENGINE.md` | a `build_props.py` in the project that reads `voice_times.json`; Remotion render | The engine's own timing checks pass; one still looked at with `"debug": true` | `props.json`, `work/render.mp4` |
| 11 | Sound | `rules/04` 4.8, `rules/06` | `tools/short_mix.py` | Voice and music only; join has no step; about -14.5 LUFS | `work/mix/fin.wav`, `MIX.json` |
| 12 | Finish | `rules/04` 4.8 | `tools/short_finish.py` | Plays-twice file exists | `output/SHORT.mp4` and phone files |
| 13 | Cover | `rules/04` 4.9 | `tools/short_cover.py` | Real photo, under 2 MB, words in the middle band | `output/cover.jpg` |
| 14 | Machine checks | `config/shorts.json` | `tools/short_check.py`, `tools/short_listen.py`, `tools/short_unique.py` | No FAIL | `output/SHORT_CHECK.json` |
| 15 | **Review swarm** | `rules/01` part 5 (the pass-or-fail list), `rules/04` | skill `/short-review` | Weighted 7.8; hook 8 or more; zero blockers; at most 2 rounds (numbers in `config/swarm.json`) | `SHORT_REVIEW.md` |
| 16 | **Gate B: fact check on the finished file** | fairness rule | skill `/fact-check-story` | Same as Gate A, on the final transcript and frames | `FACT_CHECK.md` (second part) |
| 17 | Owner watches | | `deploy/approval.py request ... --kind short` on a server, or send the phone file | APPROVE, CHANGES or REJECT | `APPROVAL_short.md` |
| 18 | Upload | `rules/08`, `rules/04` 4.9 | skill `/upload-video` | Only the approved file; private unless the owner said otherwise | `POSTED.md` |
| 19 | Numbers | `rules/04` 4.10 | the analysis repo, or YouTube Studio | Read at 48 hours, 7 days, 28 days | `research/` |

## Standing rules

**0. Trend first.** Read `docs/TREND_FIRST.md` before step 1. The radar's reading of what is trending now chooses the subject; the channel chooses the angle. The topic notes must list three current trends with examples and why each moves.


1. **Original, never mass-produced.** Before each Short, read the first lines and endings of the last six. If a stranger could guess this one's structure, change it (`rules/01`, "What keeps a series from counting as repetitive").
2. **Real material only.** No AI pictures or clips of real people or events. Our drawings are labelled as drawings.
3. **Under 60 seconds** whenever any third-party material is in it.
4. **Music is licensed**, and the licence line is kept with the project.
5. **No sound effects on cuts.** Voice and music only.
6. **Every Short differs** in palette, paper, object, music and kind of ending. The narrator and the small channel mark stay.
7. **Everything fetched is kept** in `projects/<slug>/reference/` with `INDEX.md`. `projects/` is never committed.
8. **One heavy job at a time** (voice, render), through `tools/supervisor.py`.
9. **Keys and sign-ins** live in `.env` or `secrets/`, never in a chat and never in git.
10. **Proof of work is kept:** scripts, source lists and project files, in case the channel is ever reviewed.
