#!/usr/bin/env python3
"""Run the Shorts workflow one step at a time, or see what each step does.

  python pipeline.py list                         every step: what it is, its rule, its gate
  python pipeline.py show <step>                  one step in full: command, inputs, outputs, rule file
  python pipeline.py run <step> [project] [args]  run one step alone (tool steps run here; agent steps print or start Claude Code)
  python pipeline.py status projects/<slug>       which steps have left their output in a project
  python pipeline.py swarm list                   the seats of both agent swarms
  python pipeline.py swarm show <seat>            print one seat's persona
  python pipeline.py doctor                       check that ffmpeg, Node, the Python environment and the skills are in place

Steps are of two kinds. A "tool" step is a Python program in tools/ and runs by itself. An "agent" step is a skill in
skills/ that Claude Code follows (it needs judgement: choosing a story, writing the script, reviewing the Short). For an agent
step, `run` prints the exact prompt; add --agent to start Claude Code with it (`claude -p`), if the CLI is installed.
The full procedure, with every rule and gate, is docs/RULEBOOK.md.
"""
import json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable

# name, phase, kind, what it does, command (tool) or prompt (agent), rule file, gate, outputs (relative to the project unless they start with research/)
STEPS = [
    ("policy", "1 Research", "tool", "Check YouTube's policy pages for changes since the last run.",
     "{py} tools/policy_watch.py", "docs/rules/00_YOUTUBE_PLATFORM_RULES.md", "No rule change blocks the format.", ["research/policy/"]),
    ("channels", "1 Research", "tool", "Find and track the niche's channels, so the radar knows whose Shorts to read. Pass the niche key (config/niches.json).",
     "{py} tools/channel_intel.py scan {args}", "docs/rules/01_HOW_SHORTS_SPREAD.md", "none", ["research/channels/"]),
    ("radar", "1 Research", "tool", "Shorts radar: Shorts in the niche with 3 times their channel's usual views, and what they share.",
     "{py} tools/shorts_radar.py {channel}", "docs/rules/01_HOW_SHORTS_SPREAD.md part 4, docs/rules/02_WHAT_WINS_NOW.md", "Read for shape only. Nothing is downloaded or copied.", ["research/reach/"]),
    ("news", "1 Research", "tool", "News radar: the stories of the last 1 to 3 days, with outlet count and ad-safety colour.",
     "{py} tools/news_radar.py --youtube", "docs/rules/04_STORY_METHOD.md 4.3", "Only stories confirmed by 3 or more outlets go forward.", ["research/news/"]),
    ("topic-check", "1 Research", "tool", "Numbers for each candidate: Wikipedia reads, Shorts this month, median and best views. Pass the candidates JSON.",
     "{py} tools/topic_check.py {args}", "docs/rules/04_STORY_METHOD.md 4.2", "none (numbers for the swarm)", ["research/topics/"]),
    ("shorts-radar", "1 Research", "agent", "Runs the four research steps and writes 6 to 10 original candidates.",
     "/shorts-radar", "skills/shorts-radar/SKILL.md", "6 to 10 candidates with numbers.", ["research/topics/"]),
    ("story", "2 Story", "agent", "Topic swarm, sources, pictures list, hook, script, lines for the voice, upload sheet.",
     "/short-story", "docs/rules/04_STORY_METHOD.md", "Seven topic tests, no veto, line rules pass.", ["TOPIC.md", "sources.md", "PICTURES.md", "SCRIPT_DRAFT.md", "lines.json", "script.json"]),
    ("unique", "2 Story", "tool", "Is it different from our last Shorts, and is the title free on YouTube?",
     "{py} tools/short_unique.py {project} --search", "docs/rules/01_HOW_SHORTS_SPREAD.md part 5", "No BLOCK.", ["output/UNIQUE.json"]),
    ("fact-check", "3 Gate A", "agent", "A fresh agent checks every claim, the title and the cover words against the sources, and every person against the fairness rule.",
     "/fact-check-story {project}", "docs/RULEBOOK.md step 8", "Zero WRONG, zero NOT FOUND, every fairness item passes. No voice before this.", ["FACT_CHECK.md"]),
    ("voice", "4 Build", "tool", "Record each line and print what speech-to-text hears. Add line numbers to redo only those.",
     "{py} tools/short_voice.py {project}", "docs/rules/05_VOICE.md", "Every name and number heard right.", ["voice_parts/"]),
    ("assemble", "4 Build", "tool", "Join the lines into voice.wav and write the word clock the picture is cut to.",
     "{py} tools/short_assemble.py {project}", "docs/rules/04_STORY_METHOD.md 4.7", "none", ["voice.wav", "voice_times.json"]),
    ("make", "4 Build", "agent", "Voice, props timed to the voice, stills, render, mix, delivery files, cover, machine checks.",
     "/make-short {project}", "skills/make-short/SKILL.md", "Machine checks pass.", ["output/SHORT.mp4"]),
    ("mix", "4 Build", "tool", "Voice and music only, loop with no seam. Pass: --props <file> --music <file> [--from seconds].",
     "{py} tools/short_mix.py {project} {args}", "docs/rules/04_STORY_METHOD.md 4.8", "Join has no step; about -14.5 LUFS.", ["work/mix/fin.wav"]),
    ("finish", "4 Build", "tool", "Put the sound on the render and write the upload, phone, plays-twice, first-frame and contact-sheet files. Pass the rendered file.",
     "{py} tools/short_finish.py {project} {args}", "docs/RULEBOOK.md step 12", "Plays-twice file exists.", ["output/SHORT.mp4", "output/SHORT_plays_twice_phone.mp4"]),
    ("cover", "4 Build", "tool", "The 9:16 cover from one real photo. Pass: --photo <file> --words \"LINE|LINE\".",
     "{py} tools/short_cover.py {project} {args}", "docs/rules/04_STORY_METHOD.md 4.9", "Under 2 MB.", ["output/cover.jpg"]),
    ("check", "5 Checks", "tool", "Machine checks: size, length, pace, loudness, still stretches, loop frames, first frame, upload sheet.",
     "{py} tools/short_check.py {project}", "config/shorts.json", "No FAIL.", ["output/SHORT_CHECK.json"]),
    ("listen", "5 Checks", "tool", "Transcribe the finished file and compare it with the written lines.",
     "{py} tools/short_listen.py {project}", "docs/rules/05_VOICE.md", "No name or number misheard.", ["output/SHORT_LISTEN.json"]),
    ("review", "6 Review", "agent", "Seven fresh agents review; the chair merges one fix list; the builder fixes; repeat until PASS or the round limit.",
     "/short-review {project}", "skills/short-review/SKILL.md", "Weighted 7.8, hook 8 or more, zero blockers.", ["SHORT_REVIEW.md"]),
    ("approval", "7 Owner", "tool", "Email the finished Short to the owner and wait for APPROVE, CHANGES or REJECT (server use).",
     "{py} deploy/approval.py request {project} --kind short", "deploy/README.md", "Nothing is posted without APPROVE for this file.", ["APPROVAL_short.md"]),
    ("upload", "8 Upload", "agent", "Upload at the visibility the owner chose. Never without the owner's word for this Short.",
     "/upload-video {project}", "skills/upload-video/SKILL.md", "Private unless the owner said otherwise.", ["POSTED.md"]),
    ("autopilot", "9 All of it", "agent", "The whole workflow for one Short, stopping for the owner before anything is posted.",
     "/shorts-autopilot", "skills/shorts-autopilot/SKILL.md", "Every gate above.", []),
]
BY = {s[0]: s for s in STEPS}


def channel_key():
    """The active channel: CHANNEL_KEY in .env, else the first name in config/channel.json."""
    env = ROOT / ".env"
    for line in (env.read_text().splitlines() if env.exists() else []):
        if line.startswith("CHANNEL_KEY=") and line.split("=", 1)[1].strip():
            return line.split("=", 1)[1].strip()
    return json.loads((ROOT / "config/channel.json").read_text()).get("channels", ["your-channel"])[0]


def fill(text, project, args):
    slug = Path(project).name if project else "<slug>"
    return (text.replace("{py}", PY).replace("{channel}", channel_key()).replace("{project}", f'"{project}"' if project else "projects/<slug>")
            .replace("{slug}", slug).replace("{args}", " ".join(f'"{a}"' for a in args)))


def cmd_list():
    phase = None
    for name, ph, kind, what, *_ in STEPS:
        if ph != phase:
            phase = ph; print(f"\n{ph}")
        print(f"  {name:<16} {kind:<6} {what}")
    print("\nRun one:  python pipeline.py run <step> projects/<slug>      Details:  python pipeline.py show <step>")


def cmd_show(name):
    if name not in BY:
        sys.exit(f"no step called {name!r}. See: python pipeline.py list")
    n, ph, kind, what, cmd, rule, gate, outs = BY[name]
    print(f"{n}  ({ph}, {kind} step)\n\n{what}\n")
    print(("Command:  " if kind == "tool" else "Prompt for Claude Code:  ") + fill(cmd, None, ["<arguments>"] if "{args}" in cmd else []))
    print(f"Rule:     {rule}\nGate:     {gate}\nLeaves:   {', '.join(outs) or 'a printed report'}")


def cmd_run(name, rest):
    if name not in BY:
        sys.exit(f"no step called {name!r}. See: python pipeline.py list")
    n, ph, kind, what, cmd, rule, gate, outs = BY[name]
    use_agent = "--agent" in rest
    rest = [a for a in rest if a != "--agent"]
    project = None
    if "{project}" in cmd:
        if not rest:
            sys.exit(f"{n} needs a project folder: python pipeline.py run {n} projects/<slug>")
        project, rest = str(Path(rest[0]).resolve()), rest[1:]
        if not Path(project).is_dir():
            sys.exit(f"project folder not found: {project}")
    if "{args}" in cmd and not rest:
        sys.exit(f"{n} needs arguments. See: python pipeline.py show {n}")
    line = fill(cmd, project, rest) + ("" if "{args}" in cmd or not rest else " " + " ".join(rest))
    print(f"[{n}] {what}\n[{n}] gate: {gate}")
    if kind == "tool":
        print(f"[{n}] $ {line}\n")
        code = subprocess.run(line, shell=True, cwd=ROOT).returncode
        print(f"\n[{n}] {'done' if code == 0 else 'FAILED (exit ' + str(code) + ')'}. Leaves: {', '.join(outs) or 'the report above'}")
        sys.exit(code)
    if use_agent:
        if not shutil.which("claude"):
            sys.exit("the `claude` command is not installed. Open Claude Code in this folder and type the prompt below.\n\n  " + line)
        sys.exit(subprocess.run(["claude", "-p", line], cwd=ROOT).returncode)
    print(f"\nThis is an agent step. Open Claude Code in this folder and type:\n\n  {line}\n\nOr let this script start it:  python pipeline.py run {n} {'projects/<slug> ' if project else ''}--agent")


def cmd_status(project):
    p = Path(project).resolve()
    if not p.is_dir():
        sys.exit(f"project folder not found: {p}")
    slug = p.name
    print(f"{slug}\n")
    for name, ph, kind, what, cmd, rule, gate, outs in STEPS:
        mine = [o.replace("{slug}", slug) for o in outs if not o.startswith("research/")]
        if not mine:
            continue
        have = [o for o in mine if (p / o).exists()]
        mark = "done   " if len(have) == len(mine) else ("partly " if have else "-      ")
        print(f"  {mark} {name:<16} {', '.join(mine)}")
    rs = p / "output/SHORT_CHECK.json"
    if rs.exists():
        j = json.loads(rs.read_text())
        print(f"\n  machine checks: {'ALL PASSED' if j.get('pass') else 'SOME FAILED'}")


def seats():
    return {f.stem: f for f in sorted((ROOT / "agents").glob("*.md"))}


def groups():
    cfg = json.loads((ROOT / "config/swarm.json").read_text())
    r = cfg["review_swarm"]
    return {"short-story": cfg["topic_swarm"]["seats"], "short-review": r["critics"] + r["checkers"] + r["viewers"], "both": ["swarm-chair"]}


def cmd_swarm(rest):
    s = seats()
    if not rest or rest[0] == "list":
        for group, names in groups().items():
            print(f"\n{group}" + ("" if group == "both" else f"  (skill: /{group})"))
            for name in names:
                if name in s:
                    f = s[name]
                    desc = next((l[13:].strip('"') for l in f.read_text().split("\n") if l.startswith("description: ")), "")
                    print(f"  {name:<28} {desc.split('. ', 2)[1] if desc.count('. ') > 1 else desc}")
        print("\nRead one:  python pipeline.py swarm show <seat>     Settings: config/swarm.json")
        return
    if rest[0] == "show" and len(rest) > 1:
        if rest[1] not in s:
            sys.exit(f"no seat called {rest[1]!r}. See: python pipeline.py swarm list")
        print(s[rest[1]].read_text())
        return
    sys.exit("usage: python pipeline.py swarm list | swarm show <seat>")


def cmd_doctor():
    rows = [("ffmpeg", bool(shutil.which("ffmpeg")), "brew install ffmpeg"),
            ("node and npm", bool(shutil.which("node") and shutil.which("npm")), "brew install node"),
            ("Python environment (.venv)", (ROOT / ".venv/bin/python").exists(), "./setup.sh"),
            ("Remotion packages", (ROOT / "remotion/node_modules").exists(), "cd remotion && npm install"),
            ("voice model (Kokoro)", (ROOT / "models/kokoro-v1.0.onnx").exists(), "./setup.sh"),
            ("expressive voice (Chatterbox, .venv-tts)", (ROOT / ".venv-tts/bin/python").exists(), "./setup.sh"),
            ("private settings file (.env)", (ROOT / ".env").exists(), "cp config/env.example .env"),
            ("skills installed in .claude/skills", (ROOT / ".claude/skills/short-story").exists(), "./setup.sh"),
            ("swarm seats installed in .claude/agents", (ROOT / ".claude/agents/swipe-judge.md").exists(), "./setup.sh"),
            ("Claude Code CLI (for agent steps)", bool(shutil.which("claude")), "https://code.claude.com/docs")]
    for name, ok, fix in rows:
        print(f"  {'ok     ' if ok else 'MISSING'} {name}" + ("" if ok else f"   ->  {fix}"))
    sys.exit(0 if all(r[1] for r in rows[:3]) else 1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
    elif a[0] == "list":
        cmd_list()
    elif a[0] == "show" and len(a) > 1:
        cmd_show(a[1])
    elif a[0] == "run" and len(a) > 1:
        cmd_run(a[1], a[2:])
    elif a[0] == "status" and len(a) > 1:
        cmd_status(a[1])
    elif a[0] == "swarm":
        cmd_swarm(a[1:])
    elif a[0] == "doctor":
        cmd_doctor()
    else:
        sys.exit(__doc__)
