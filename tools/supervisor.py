"""Pipeline supervisor + debug agent. Every step runs under it; when a step fails it gets fixed and re-run.

  .venv/bin/python tools/supervisor.py start <plan.json>     # detached: keeps running if Claude/the terminal closes
  .venv/bin/python tools/supervisor.py run   <plan.json>     # same, in the foreground
  .venv/bin/python tools/supervisor.py status [run_name]
  .venv/bin/python tools/supervisor.py live                  # only runs whose process is alive right now ("no live run" if none);
                                                             # a run that says "running" but whose process is gone is marked stopped

plan.json:
 {"name": "2026-12-19_rerender", "email": true,
  "steps": [{"name": "aksum long", "cmd": ".venv/bin/python tools/make_video.py projects/aksum-africas-rome --only long",
             "expect": ["projects/aksum-africas-rome/output/LONG_aksum-africas-rome.mp4"], "optional": false}, ...]}

What happens on failure (max 3 tries per step):
 1. Checkpoint: finished steps are saved in research/runs/<name>/state.json, so a restarted run resumes
    at the step that stopped (no work is redone).
 2. Known problems are fixed by playbook: rate limits (wait with backoff, never work around them),
    out of memory / killed renders (free memory, halve render concurrency), render timeouts (longer timeout),
    network drops (wait), Ollama down (restart it), disk full (clear caches).
 3. Unknown errors go to the debug agent: a headless Claude Code session with the step, the command and the
    log. It finds the cause, makes the smallest fix inside this folder, and writes what it did to
    research/runs/debug_fixes.md. New fixes it learns are added to the playbook list in that file.
 4. After 3 failed tries: an optional step is skipped, a required one stops the run; either way you get an email.
The debug agent never uploads, never touches keys or .env, and never bypasses rate limits or bot checks.
"""
import json, os, re, shutil, signal, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
RUNS = ROOT / "research/runs"
FIXLOG = RUNS / "debug_fixes.md"
MAX_TRIES = 3

PLAYBOOK = [  # (name, regex on the log tail, fix function name)
    ("rate limit", r"HTTP(?: Error)? 429|status(?: code)?[ =:]+429|429 Client Error|rate.?limit|Too Many Requests|quota", "fix_rate_limit"),  # not a bare 429: progress lines count frames
    ("out of memory / killed", r"MemoryError|out of memory|ENOMEM|Killed|SIGKILL|signal 9|JavaScript heap", "fix_memory"),
    ("render timeout", r"Timeout|timed out|TimeoutError|delayRender", "fix_timeout"),
    ("network", r"Temporary failure in name resolution|URLError|ConnectionError|Connection reset|ECONNRESET|getaddrinfo|Max retries exceeded", "fix_network"),
    ("ollama down", r"11434|Ollama", "fix_ollama"),
    ("disk full", r"No space left on device|ENOSPC", "fix_disk"),
]


def log(run, msg):
    line = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(line, flush=True)
    with open(RUNS / run / "supervisor.log", "a") as f:
        f.write(line + "\n")


# ---- playbook fixes: each returns extra env for the retry
def fix_rate_limit(run, step, tries, env):
    wait = [15, 45, 90][min(tries - 1, 2)] * 60
    log(run, f"  rate limited: waiting {wait // 60} min before retrying (no workaround)")
    time.sleep(wait); return env


def fix_memory(run, step, tries, env):
    subprocess.run(["pkill", "-f", "remotion/node_modules/.*chrom"], capture_output=True)  # stray headless browsers from our renders
    c = max(1, int(env.get("REMOTION_CONCURRENCY", "4")) // 2)
    log(run, f"  memory: closed stray render browsers, render concurrency -> {c}")
    time.sleep(20); return dict(env, REMOTION_CONCURRENCY=str(c))


def fix_timeout(run, step, tries, env):
    t = int(env.get("RENDER_TIMEOUT", "120000")) * 2
    log(run, f"  timeout: render timeout -> {t // 1000} s")
    return dict(env, RENDER_TIMEOUT=str(t), REMOTION_CONCURRENCY=str(max(1, int(env.get("REMOTION_CONCURRENCY", "4")) - 1)))


def fix_network(run, step, tries, env):
    w = int(os.environ.get("SUP_NET_WAIT", "180")); log(run, f"  network: waiting {w} s"); time.sleep(w); return env


def fix_ollama(run, step, tries, env):
    log(run, "  Ollama not answering: starting it")
    subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(20); return env


def fix_disk(run, step, tries, env):
    for p in [ROOT / "remotion/public/jobs", ROOT / ".cache/tmp", Path("/tmp/remotion-webpack-bundle")]:
        shutil.rmtree(p, ignore_errors=True)
    log(run, "  disk: cleared render jobs and temp caches"); return env


AGENT = {"off": None}  # set once the debug agent cannot be used in this run (no login, switched off, hung): never asked again


def debug_agent(run, step, logfile, tries):
    """Unknown error: hand it to a headless Claude Code debugging session. It can never stall or crash a run:
    switched off by "debug_agent": false in the plan or SUP_NO_AGENT=1, a short time limit, and after one
    failure to sign in (or to answer in time) the rest of the run goes straight to its normal retries."""
    try:
        return _debug_agent(run, step, logfile, tries)
    except BaseException as e:
        if isinstance(e, (_Stop, KeyboardInterrupt)):
            raise
        AGENT["off"] = f"crashed: {type(e).__name__}"
        log(run, f"  debug agent failed ({type(e).__name__}: {str(e)[:120]}); carrying on with the normal retries"); return False


def _debug_agent(run, step, logfile, tries):
    if AGENT["off"] or os.environ.get("SUP_NO_AGENT") == "1":
        log(run, f"  debug agent not used ({AGENT['off'] or 'SUP_NO_AGENT=1'}); retrying the step as it is"); return False
    claude = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    if not Path(claude).exists():
        log(run, "  debug agent: claude CLI not found"); return False
    tail = Path(logfile).read_text(errors="ignore")[-6000:]
    prompt = f"""You are the debug agent of the faceless YouTube pipeline in this folder. A pipeline step failed.
Step: {step['name']}
Command: {step['cmd']}
Attempt: {tries} of {MAX_TRIES}
Last part of its log:
-----
{tail}
-----
Find the root cause and make the smallest fix that lets this exact command succeed (code bug, bad data in a
project's script.json, a missing folder, a package missing from the project .venv, etc.). Read the files involved
before changing them. You may run quick checks (python -c, npx tsc, short test commands), but do NOT run the full
command yourself: the supervisor re-runs it after you finish.
Hard rules: never upload or publish anything; never read, print or change .env or secrets/; never bypass rate
limits, bot checks or Cloudflare (if the cause is a rate limit, change nothing and say so); never install
system-wide software; never delete project outputs; stay inside this folder; use .venv/bin/python.
When done, append a short entry to research/runs/debug_fixes.md: date, step, cause, fix, files changed.
Reply with one line: FIXED: <what> or CANNOT_FIX: <why>."""
    env = dict(os.environ)
    for line in (ROOT / ".env").read_text().splitlines() if (ROOT / ".env").exists() else []:
        if line.startswith("ANTHROPIC_API_KEY=") and line.split("=", 1)[1].strip():
            env["ANTHROPIC_API_KEY"] = line.split("=", 1)[1].strip()
    tools = "Read,Edit,Write,Grep,Glob,Bash(.venv/bin/python:*),Bash(npx tsc:*),Bash(ls:*),Bash(cat:*),Bash(tail:*),Bash(head:*),Bash(grep:*),Bash(.venv/bin/pip install:*),Bash(ffprobe:*)"
    log(run, "  unknown error: calling the debug agent (Claude)")
    try:
        r = subprocess.run([claude, "-p", prompt, "--allowedTools", tools, "--max-turns", "40"], cwd=ROOT, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=int(os.environ.get("SUP_AGENT_TIMEOUT", "900")), env=env)
        out = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-1:] or ["(no answer)"]
        log(run, f"  debug agent: {out[0][:300]}")
        if re.search(r"authenticat|401|log ?in|API key|expired|credit|unauthori", " ".join(((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-5:]), re.I) and "FIXED" not in out[0]:
            AGENT["off"] = "it cannot sign in"
            log(run, "  debug agent cannot sign in: run `claude` once in Terminal and log in (or set ANTHROPIC_API_KEY in .env). Not asked again in this run.")
            return False
        return out[0].startswith("FIXED") or ("FIXED" in out[0] and "CANNOT_FIX" not in out[0])
    except subprocess.TimeoutExpired:
        AGENT["off"] = "it did not answer in time"
        log(run, "  debug agent did not answer in time; not asked again in this run"); return False
    except Exception as e:
        AGENT["off"] = f"it could not start ({type(e).__name__})"
        log(run, f"  debug agent failed to run: {e}"); return False


def classify(logfile):
    tail = Path(logfile).read_text(errors="ignore")[-4000:] if Path(logfile).exists() else ""
    for name, rx, fn in PLAYBOOK:
        if re.search(rx, tail, re.I):
            return name, fn
    return None, None


def notify(subject, body, attach=()):
    """Email is best effort: a bad password or no network only leaves a line in the log."""
    if os.environ.get("SUP_NO_EMAIL") == "1":
        return
    try:
        import notify as nt
        nt.send(subject, body, list(attach))
    except BaseException as e:
        if isinstance(e, (_Stop, KeyboardInterrupt)):
            raise
        print("notify failed:", type(e).__name__, str(e)[:160], flush=True)


def last_line(lf, n=170):
    try:
        with open(lf, "rb") as f:
            f.seek(max(0, os.path.getsize(lf) - 3000))
            lines = [x.strip() for x in re.split(r"[\r\n]+", f.read().decode("utf-8", "ignore")) if x.strip()]
        return lines[-1][:n] if lines else "(no output yet)"
    except Exception:
        return "(log not readable)"


def run_step(run, cmd, lf, env):
    """Run one step in its own process group, with a line in supervisor.log every few minutes saying it is alive
    and what it last printed. Stopping the supervisor stops the step's whole process group (no orphaned renders)."""
    beat = int(os.environ.get("SUP_HEARTBEAT", "180"))
    with open(lf, "w") as f:
        pr = subprocess.Popen(cmd, shell=True, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, start_new_session=True)
        t0 = nxt = time.time()
        try:
            while True:
                try:
                    return pr.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
                if time.time() - nxt >= beat:
                    nxt = time.time(); log(run, f"  ... running {(nxt - t0) / 60:.0f} min: {last_line(lf)}")
        except BaseException:
            try:
                os.killpg(pr.pid, signal.SIGTERM); pr.wait(timeout=15)
            except Exception:
                try:
                    os.killpg(pr.pid, signal.SIGKILL)
                except Exception:
                    pass
            raise


class _Stop(BaseException):
    pass


def run_plan(plan_path):
    """Runs the plan and always leaves a final status in state.json, also when it is killed by a signal or crashes."""
    def on_signal(num, frame):
        raise _Stop(signal.Signals(num).name)
    for sg in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sg, on_signal)
    try:
        return _run_plan(plan_path)
    except (_Stop, KeyboardInterrupt, Exception) as e:
        if isinstance(e, Exception):
            import traceback; traceback.print_exc()
        why = f"stopped by {e}" if isinstance(e, _Stop) else "stopped by SIGINT" if isinstance(e, KeyboardInterrupt) else f"crashed: {type(e).__name__}: {e}"[:200]
        for sg in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            signal.signal(sg, signal.SIG_IGN)  # finish writing the status
        try:
            run = json.loads(Path(plan_path).read_text())["name"]; sf = RUNS / run / "state.json"
            state = json.loads(sf.read_text())
            if state.get("status") == "running":
                state.update(status=why, finished=datetime.now().isoformat(timespec="seconds"))
                sf.write_text(json.dumps(state, indent=1))
            log(run, f"run ended early: {why}")
        except Exception as e2:
            print("could not write final status:", e2)
        return 1


def _run_plan(plan_path):
    plan = json.loads(Path(plan_path).read_text())
    run = plan["name"]; (RUNS / run).mkdir(parents=True, exist_ok=True)
    sf = RUNS / run / "state.json"
    state = json.loads(sf.read_text()) if sf.exists() else {"done": [], "skipped": [], "fixes": []}
    state.update(status="running", pid=os.getpid(), started=state.get("started") or datetime.now().isoformat(timespec="seconds"))
    sf.write_text(json.dumps(state, indent=1))
    env = dict(os.environ)
    if plan.get("debug_agent") is False:
        AGENT["off"] = "switched off in the plan"
    log(run, f"run {run}: {len(plan['steps'])} steps, {len(state['done'])} already done")
    for step in plan["steps"]:
        if step["name"] in state["done"] or step["name"] in state["skipped"]:
            continue
        ok, tries = False, 0
        max_tries = int(step.get("tries", MAX_TRIES))
        while not ok and tries < max_tries:
            tries += 1
            lf = RUNS / run / f"{re.sub(r'[^a-z0-9]+', '_', step['name'].lower())}_{tries}.log"
            log(run, f"step '{step['name']}' (try {tries}); its output: tail -f \"{lf.relative_to(ROOT)}\"")
            t0 = time.time()
            rc = run_step(run, step["cmd"], lf, env)
            missing = [p for p in step.get("expect", []) if not (ROOT / p).exists() or (ROOT / p).stat().st_mtime < t0]
            if rc == 0 and not missing:
                ok = True; break
            why = f"exit code {rc}" if rc else f"expected output not written: {missing}"
            log(run, f"  failed ({why}); log: {lf.relative_to(ROOT)}")
            if tries >= max_tries: break
            name, fn = classify(lf)
            if name:
                state["fixes"].append({"step": step["name"], "try": tries, "fix": name})
                env = globals()[fn](run, step, tries, env)
            else:
                fixed = debug_agent(run, step, lf, tries)
                state["fixes"].append({"step": step["name"], "try": tries, "fix": "debug agent" + ("" if fixed else " (could not fix)")})
            sf.write_text(json.dumps(state, indent=1))
        if ok:
            state["done"].append(step["name"]); log(run, f"  done in {(time.time() - t0) / 60:.1f} min")
        elif step.get("optional"):
            state["skipped"].append(step["name"]); log(run, f"  optional step skipped after {max_tries} tries")
            notify(f"Pipeline: skipped '{step['name']}'", f"Run {run}: step '{step['name']}' failed {MAX_TRIES} times and was skipped. Log: {lf}")
        else:
            state["status"] = f"stopped at {step['name']}"; sf.write_text(json.dumps(state, indent=1))
            log(run, f"  required step failed {max_tries} times: stopping (email if it works). Run the same plan again to continue from this step.")
            notify(f"Pipeline stopped: '{step['name']}' needs you",
                   f"Run {run} stopped at '{step['name']}' after {max_tries} tries (playbook fixes and the debug agent).\n"
                   f"Log: {lf}\n\nLast lines:\n{lf.read_text(errors='ignore')[-1500:]}\n\nRe-run with: .venv/bin/python tools/supervisor.py start {plan_path}")
            return 1
        sf.write_text(json.dumps(state, indent=1))
    state["status"] = "finished"; state["finished"] = datetime.now().isoformat(timespec="seconds")
    sf.write_text(json.dumps(state, indent=1))
    log(run, "run finished")
    if plan.get("email", True):
        fx = "\n".join(f"- {x['step']}: {x['fix']}" for x in state["fixes"]) or "none needed"
        notify(f"Pipeline finished: {run}", f"All steps done.\nSkipped: {state['skipped'] or 'none'}\nAuto-fixes:\n{fx}\n\n{plan.get('report', '')}",
               plan.get("attach", []))
    return 0


def start(plan_path):
    """Detach completely (new session) so the run survives Claude or the terminal closing; keep the Mac awake."""
    plan = json.loads(Path(plan_path).read_text()); (RUNS / plan["name"]).mkdir(parents=True, exist_ok=True)
    out = open(RUNS / plan["name"] / "console.log", "a")
    p = subprocess.Popen(["caffeinate", "-dims", sys.executable, __file__, "run", str(Path(plan_path).resolve())], cwd=ROOT,
                         stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    print(f"started run {plan['name']} (pid {p.pid}); watch: research/runs/{plan['name']}/supervisor.log")


def pid_alive(pid):
    """True only if the pid exists AND is a supervisor run (a dead run's pid can be reused by another program)."""
    if not pid:
        return False
    try:
        cmd = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout
    except Exception:
        return False
    return "supervisor.py" in cmd


def status(name=None):
    runs = [RUNS / name] if name else sorted([p for p in RUNS.iterdir() if (p / "state.json").exists()], key=lambda p: p.stat().st_mtime)[-3:]
    for r in runs:
        s = json.loads((r / "state.json").read_text())
        alive = pid_alive(s.get("pid"))
        note = " (process alive)" if alive else " (process gone: not running)" if s["status"] == "running" else ""
        print(f"{r.name}: {s['status']}{note}; done {len(s['done'])}, fixes {len(s['fixes'])}")


def live():
    """Print only the runs whose process is alive. Runs that say "running" but are dead get a final status."""
    n = 0
    for sf in sorted(RUNS.glob("*/state.json")):
        try:
            s = json.loads(sf.read_text())
        except Exception:
            continue
        if s.get("status") != "running":
            continue
        if pid_alive(s.get("pid")):
            n += 1; print(f"LIVE {sf.parent.name}: pid {s['pid']}, started {s.get('started')}, done {len(s['done'])}")
        else:
            s["status"] = "stopped (process gone, found by supervisor.py live)"
            sf.write_text(json.dumps(s, indent=1))
            print(f"stale {sf.parent.name}: said running but pid {s.get('pid')} is gone; marked stopped")
    print(f"{n} live run(s)" if n else "no live run")
    return n


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "start": start(sys.argv[2])
    elif cmd == "run": sys.exit(run_plan(sys.argv[2]))
    elif cmd == "status": status(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd in ("live", "--live"): live()
    else: sys.exit(__doc__)
