---
name: debug-agent
description: "Fixes a failed pipeline step and gets the run going again. Use when any step of the faceless channel workflow fails or stops (render, narration, research, OASIS, thumbnails, email), when the supervisor emails that a run stopped, or when the user says something broke, failed, is stuck or stopped."
---

# Debug agent

The supervisor (`tools/supervisor.py`) calls this automatically for errors its playbook does not know. You can also run it by hand.

1. Find the failure: `.venv/bin/python tools/supervisor.py status`, then read `research/runs/<run>/supervisor.log` and the newest `<step>_<try>.log` in that folder (or the step's own log such as `projects/<slug>/render.log`).
2. Find the root cause before changing anything: read the code and data the error points to. Check `research/runs/debug_fixes.md` first: the same problem may already have a known fix.
3. Make the smallest fix inside this folder (code bug, bad script.json data, missing folder, missing package in `.venv`). Check it quickly (python -c, `npx tsc -p remotion`), not by re-running the whole render.
4. Restart the run: `.venv/bin/python tools/supervisor.py start <plan.json>`. Finished steps are skipped; it resumes at the failed one.
5. Append to `research/runs/debug_fixes.md`: date, step, cause, fix, files changed. If the fix is a pattern (same error text will come back), add it to `PLAYBOOK` in `tools/supervisor.py` so next time it is fixed without you.

Hard rules: never upload or publish; never read, print or change `.env` or `secrets/`; never bypass rate limits, bot checks or Cloudflare (a 429 means wait); never install system-wide software without the owner's OK; never delete finished outputs; tell the owner in plain words what broke and what you changed.
