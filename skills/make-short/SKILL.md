---
name: make-short
description: "Builds one story Short from a fact-checked script: voice line by line, picture timed to the measured voice on a fold engine, voice-and-music mix with a seamless loop, delivery files, cover and machine checks. Use when the owner says make the Short, build it, render the Short, or after Gate A passes."
---

# Make a Short

Run from the repo folder on `projects/<slug>/`. **Stop if `FACT_CHECK.md` does not say PASS.** Read `docs/RULEBOOK.md` steps 9 to 14, `docs/rules/04_STORY_METHOD.md` 4.6 to 4.9, `docs/FOLD_ENGINE.md` and the comment block at the top of the engine you will use.

One heavy job at a time. Check `.venv/bin/python tools/supervisor.py live` before a voice run or a render.

**Trend first.** Before choosing anything here, read `docs/TREND_FIRST.md` and apply it: start from what is trending on YouTube now, name three trends with examples and why they move, then find this channel's angle on one. Borrow the mechanism, never a specific video.

## Steps

1. **Voice.** `.venv/bin/python tools/short_voice.py projects/<slug>`. Read every printed transcript. A wrong name, number or legal word means the line is reworded in `lines.json` (`say`) and recorded again. Where `VOICE.md` asks for takes, record them and ask the owner to pick.
2. **Assemble.** `.venv/bin/python tools/short_assemble.py projects/<slug>` writes `voice.wav` and `voice_times.json`.
3. **Pictures.** Cut the real pictures to size with a script in the project (crop only; never mirror or paint over). Put them in `remotion/public/jobs/<slug>/`.
4. **Props.** Write `projects/<slug>/build_props.py`. It reads `voice_times.json` and writes the engine's props file. Every time in it comes from a spoken word ("this panel opens on the word 'gone'"), never from a typed number. Start from `examples/fold-demo/props.json` or `examples/room-walk-demo/props.json`. The engine and palette must differ from the last Short's.
5. **Look before rendering.** Render two or three stills, one with `"debug": true` to see the safe box: `cd remotion && npx remotion still src/index.ts <Engine> out.png --props=<props.json> --frame=<n>`. Look at them. Fix what is cut off or unreadable.
6. **Render.** `cd remotion && npx remotion render src/index.ts <Engine> ../projects/<slug>/work/render.mp4 --props=<props.json> --crf=15 --concurrency=3 --log=error`. The engine stops with a message if the timing is wrong.
7. **Sound.** `.venv/bin/python tools/short_mix.py projects/<slug> --props <props.json> --music <licensed file> --from <seconds>`. Voice and music only. Read the join levels it prints.
8. **Finish.** `.venv/bin/python tools/short_finish.py projects/<slug> projects/<slug>/work/render.mp4`.
9. **Cover.** `.venv/bin/python tools/short_cover.py projects/<slug> --photo <real photo> --words "LINE ONE|LINE TWO"`.
10. **Checks.** `.venv/bin/python tools/short_check.py projects/<slug>`, then `.venv/bin/python tools/short_listen.py projects/<slug>` on the finished file. Fix every FAIL. Look at every WARN by eye, above all the plays-twice file.

## Report
Say what was built, what the checks measured, and what no person has heard or seen yet. Do not call the loop seamless unless someone watched the plays-twice file; say what the numbers show instead.

Next: `/short-review projects/<slug>`. Nothing is delivered or uploaded without its PASS.
