#!/usr/bin/env python3
"""Show the automation in a Google Calendar: what is scheduled, what ran and whether it passed, what waits for you,
and which videos are posted or scheduled.

  .venv/bin/python tools/calendar_sync.py test                      write one test event, to prove the settings work
  .venv/bin/python tools/calendar_sync.py plan [--days 7]           (re)write the coming runs from this repo's cron schedule
        (default days: CALENDAR_PLAN_DAYS in .env, else 7; the comment line above a job becomes its description)
  .venv/bin/python tools/calendar_sync.py job-start <job>           used by deploy/run_job.sh
  .venv/bin/python tools/calendar_sync.py job-end <job> <exit code> [log file]
  .venv/bin/python tools/calendar_sync.py event <kind> "<title>" [--when 2027-01-05T15:00:00Z] [--minutes 30] [--desc "text"] [--link URL]
        kinds: waiting (needs your decision), approved, rejected, posted, scheduled, info
  .venv/bin/python tools/calendar_sync.py show [--days 7]           print the plan without touching the calendar

Settings (in .env; the key file goes in secrets/, never in a chat or in git):
  CALENDAR_ID=xxxxxxxx@group.calendar.google.com       the calendar's ID (its settings page, "Integrate calendar")
  CALENDAR_KEY_FILE=secrets/calendar_key.json          a service-account key; share the calendar with that account's
                                                       address, permission "Make changes to events"
  CALENDAR_QUIET_JOBS=approvals,remind,health,policy,kpis,calendar   jobs that appear only when they FAIL (they run often)
  CALENDAR_SERVICE_ACCOUNT=name@project.iam.gserviceaccount.com
        use this INSTEAD of a key file on a Google Cloud server (needed where key creation is switched off): give the
        server's own service account the role "Service Account Token Creator" on this account, and enable the
        "IAM Service Account Credentials API". No secret is stored anywhere.
Use a calendar made for this, not your personal one: `plan` deletes and rewrites the future "planned" events it made.

What you see
  planned   grey    a run that cron will start (quiet jobs and jobs that run more than 12 times a day are one line a day)
  RUNNING   yellow  a job that started; becomes PASSED (green) or FAILED (red, with the last log lines) when it ends
  WAITING FOR YOU   orange   a file or a change needs your APPROVE; POSTED blue, SCHEDULED purple at the publish time
Without settings every command prints "calendar not set up" and exits 0, so nothing else breaks.
A calendar cannot take your answer: approvals are still given by email reply or in person.
"""
import contextlib, datetime as dt, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import api_queue  # noqa: E402   one writer at a time on this machine, and a retry when Google says slow down
REPO = ROOT.name.replace("youtube-", "").replace("-automation", "")
STATE = ROOT / "logs/cron/calendar_state.json"
COLORS = {"planned": "8", "running": "5", "passed": "10", "failed": "11", "waiting": "6", "approved": "2", "rejected": "4", "posted": "9", "scheduled": "3", "info": "7"}
UTC = dt.timezone.utc
NOTES = {}     # job name -> the comment line above it in the schedule


def env():
    vals = {}
    f = ROOT / ".env"
    for line in (f.read_text().splitlines() if f.exists() else []):
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1); vals[k.strip()] = v.strip()
    vals.update({k: v for k, v in os.environ.items() if k.startswith("CALENDAR_")})
    return vals


def service():
    e = env(); cid = e.get("CALENDAR_ID"); key = ROOT / e.get("CALENDAR_KEY_FILE", "secrets/calendar_key.json")
    acct = e.get("CALENDAR_SERVICE_ACCOUNT", "").strip(); scopes = ["https://www.googleapis.com/auth/calendar.events"]
    if not cid or not (key.exists() or acct):
        return None, None
    from googleapiclient.discovery import build
    import logging, warnings
    logging.getLogger("google_auth_httplib2").setLevel(logging.ERROR); warnings.filterwarnings("ignore", message=".*per-request timeout.*")
    if key.exists():
        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_file(str(key), scopes=scopes)
    else:      # no key file: this machine's own Google Cloud identity acts as the service account for a few minutes at a time
        import google.auth
        from google.auth import impersonated_credentials
        source, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        creds = impersonated_credentials.Credentials(source_credentials=source, target_principal=acct, target_scopes=scopes, lifetime=600)
    return _Line(build("calendar", "v3", credentials=creds, cache_discovery=False).events()), cid


class _Line:
    """The calendar's events(), with every request sent through api_queue.run (retry on a rate limit)."""
    def __init__(self, ev):
        self._ev = ev

    def __getattr__(self, name):
        def call(*a, **k):
            req = getattr(self._ev, name)(*a, **k)
            return type("Req", (), {"execute": staticmethod(lambda: api_queue.run(req))})
        return call


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def body(kind, title, start, minutes=30, desc="", extra=None):
    return {"summary": title[:200], "description": desc[:7000], "colorId": COLORS.get(kind, "7"),
            "start": {"dateTime": iso(start)}, "end": {"dateTime": iso(start + dt.timedelta(minutes=max(1, minutes)))},
            "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": 0}] if kind in ("failed", "waiting") else []},
            "extendedProperties": {"private": dict({"src": REPO, "kind": kind}, **(extra or {}))}}


def state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save_state(s):
    STATE.parent.mkdir(parents=True, exist_ok=True); STATE.write_text(json.dumps(s))


# ---------------------------------------------------------------- the cron schedule
def field(spec, lo, hi):
    out = set()
    for part in spec.split(","):
        step = 1
        if "/" in part:
            part, s = part.split("/"); step = int(s)
        a, b = (lo, hi) if part == "*" else (map(int, part.split("-")) if "-" in part else (int(part), int(part)))
        out |= set(range(a, b + 1, step))
    return out


def cron_jobs():
    """(name, minute set, hour set, day set, month set, weekday set) for every run_job.sh line of this repo's schedule.
    The installed crontab is read first; if none is installed, deploy/crontab.example."""
    try:
        text = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        text = ""
    m = re.search(rf"# >>> {re.escape(ROOT.name)} >>>(.*?)# <<< {re.escape(ROOT.name)} <<<", text, re.S)
    installed = bool(m); text = m.group(1) if m else (ROOT / "deploy/crontab.example").read_text()
    jobs = []; note = ""
    for line in text.splitlines():
        p = line.split()
        if line.startswith("#"):
            note = line.lstrip("# ").strip(); continue
        if len(p) > 6 and "run_job.sh" in line:
            name = p[p.index(next(x for x in p if x.endswith("run_job.sh"))) + 1]
            try:
                jobs.append((name, field(p[0], 0, 59), field(p[1], 0, 23), field(p[2], 1, 31), field(p[3], 1, 12), {d % 7 for d in field(p[4], 0, 7)}))
                NOTES[name] = note
            except ValueError:
                pass
        note = ""
    return jobs, installed


def upcoming(days):
    """Runs in the next `days`, in the server's local time. Returns (runs for calendar events, {day: [often-running job lines]}, installed)."""
    jobs, installed = cron_jobs(); now = dt.datetime.now().astimezone().replace(second=0, microsecond=0); runs, often = [], {}
    for name, mi, ho, dom, mon, dow in jobs:
        per_day = len(mi) * len(ho); t = now + dt.timedelta(minutes=1); end = now + dt.timedelta(days=days); mine = []
        while t < end:
            if t.month in mon and t.day in dom and (t.isoweekday() % 7) in dow and t.hour in ho:
                mine += [t.replace(minute=m) for m in sorted(mi) if t.replace(minute=m) > now]
                t = (t + dt.timedelta(hours=1)).replace(minute=0)
            else:
                t = (t + dt.timedelta(hours=1)).replace(minute=0)
        if per_day > 12 or quiet(name):
            for d in sorted({x.date() for x in mine}):
                often.setdefault(d, []).append(f"{name}: {sum(x.date() == d for x in mine)} runs")
        else:
            runs += [(x, name) for x in mine]
    return sorted(runs), often, installed


# ---------------------------------------------------------------- commands
def cmd_plan(days, write=True):
    runs, often, installed = upcoming(days)
    if not write:
        print(f"schedule read from {'the installed crontab' if installed else 'deploy/crontab.example (nothing is installed yet)'}")
        for t, name in runs:
            print(" ", t.strftime("%a %d %b %H:%M"), name)
        for d, lines in often.items():
            print(" ", d.strftime("%a %d %b"), "often:", "; ".join(lines))
        return
    ev, cid = service()
    if not ev:
        print("calendar not set up (CALENDAR_ID in .env and the key file in secrets/): nothing written"); return
    now = dt.datetime.now(UTC); page = None; old = []
    while True:
        r = ev.list(calendarId=cid, timeMin=iso(now - dt.timedelta(days=2)), privateExtendedProperty=[f"src={REPO}", "kind=planned"], singleEvents=True, maxResults=250, pageToken=page).execute()
        old += [x["id"] for x in r.get("items", [])]; page = r.get("nextPageToken")
        if not page:
            break
    for i in old:
        ev.delete(calendarId=cid, eventId=i).execute()
    if not installed:
        print("the schedule is not installed (deploy/install_cron.sh), so no planned runs were written"); return
    for t, name in runs:
        ev.insert(calendarId=cid, body=body("planned", f"{REPO}: {name} (planned)", t, 15, (NOTES.get(name, "") + "\n\nPlanned. It turns into RUNNING, then PASSED or FAILED, when it starts.").strip())).execute()
    for d, lines in (often.items() if days <= 14 else []):
        b = body("planned", f"{REPO}: frequent jobs", dt.datetime.now(), 1, "These run many times a day and appear only if one fails:\n" + "\n".join(lines))
        b["start"] = {"date": d.isoformat()}; b["end"] = {"date": (d + dt.timedelta(days=1)).isoformat()}; b["transparency"] = "transparent"
        ev.insert(calendarId=cid, body=b).execute()
    print(f"calendar: removed {len(old)} old planned event(s), wrote {len(runs)} run(s)")


def quiet(job):
    return job in [x.strip() for x in env().get("CALENDAR_QUIET_JOBS", "approvals,remind,health,policy,kpis,calendar").split(",")]


def cmd_job_start(job):
    ev, cid = service()
    if not ev or quiet(job):
        return
    now = dt.datetime.now(UTC)
    # the planned event for this run (within 20 minutes) is replaced by the real one
    r = ev.list(calendarId=cid, timeMin=iso(now - dt.timedelta(minutes=20)), timeMax=iso(now + dt.timedelta(minutes=20)), privateExtendedProperty=[f"src={REPO}", "kind=planned"], singleEvents=True).execute()
    for x in r.get("items", []):
        if x.get("summary", "").startswith(f"{REPO}: {job} "):
            ev.delete(calendarId=cid, eventId=x["id"]).execute()
    made = ev.insert(calendarId=cid, body=body("running", f"RUNNING {REPO}: {job}", now, 10, "Started " + iso(now), {"job": job})).execute()
    s = state(); s[job] = {"id": made["id"], "start": iso(now)}; save_state(s)


def cmd_job_end(job, code, log=None):
    ev, cid = service()
    if not ev or (quiet(job) and code == 0):
        return
    now = dt.datetime.now(UTC); s = state(); rec = s.pop(job, None); save_state(s)
    start = dt.datetime.strptime(rec["start"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC) if rec else now - dt.timedelta(minutes=1)
    mins = max(1, round((now - start).total_seconds() / 60))
    tail = ""
    if log and Path(log).exists():
        lines = Path(log).read_text(errors="replace").splitlines()
        result = next((l for l in reversed(lines) if "RUN_RESULT:" in l), "")
        tail = (result + "\n\n" if result else "") + ("Last lines of the log:\n" + "\n".join(lines[-25:]) if code else "") + f"\n\nFull log on the server: {log}"
    why = "stopped at its time limit" if code in (124, 137) else f"exit code {code}"
    kind = "passed" if code == 0 else "failed"
    b = body(kind, f"{'PASSED' if code == 0 else 'FAILED'} {REPO}: {job}" + ("" if code == 0 else f" ({why})"), start, mins, f"Ran {mins} min.\n{tail}".strip(), {"job": job})
    if rec:
        try:
            ev.update(calendarId=cid, eventId=rec["id"], body=b).execute(); return
        except Exception:
            pass
    ev.insert(calendarId=cid, body=b).execute()


def cmd_event(kind, title, when=None, minutes=30, desc="", link=""):
    ev, cid = service()
    if not ev:
        print("calendar not set up: nothing written"); return
    t = dt.datetime.fromisoformat(when.replace("Z", "+00:00")) if when else dt.datetime.now(UTC)
    if t.tzinfo is None:
        t = t.astimezone()
    label = {"waiting": "WAITING FOR YOU", "approved": "APPROVED", "rejected": "REJECTED", "posted": "POSTED", "scheduled": "SCHEDULED", "info": "NOTE"}.get(kind, kind.upper())
    made = ev.insert(calendarId=cid, body=body(kind, f"{label} {REPO}: {title}", t, minutes, (desc + ("\n" + link if link else "")).strip())).execute()
    print("calendar:", made.get("htmlLink", "event written"))


def send(kind, title, **kw):
    """For other tools: never raises, so a calendar problem cannot stop a job."""
    try:
        with api_queue.turn(f"calendar {REPO}: {kind}", wait=600):
            cmd_event(kind, title, **kw)
    except Exception as e:  # noqa: BLE001
        print("calendar: could not write the event:", str(e)[:200])


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda name, d=None: a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else d
    line = contextlib.ExitStack()
    try:
        if not a:
            sys.exit(__doc__)
        if a[0] in ("plan", "job-start", "job-end", "event", "test"):     # a job's own start and end marks wait at most 10 minutes
            line.enter_context(api_queue.turn(f"calendar {REPO}: {' '.join(a[:2])}", wait=None if a[0] == "plan" else 600))
        if a[0] == "show":
            cmd_plan(int(opt("--days", 7)), write=False)
        elif a[0] == "plan":
            cmd_plan(int(opt("--days", env().get("CALENDAR_PLAN_DAYS", 7))))
        elif a[0] == "job-start" and len(a) > 1:
            cmd_job_start(a[1])
        elif a[0] == "job-end" and len(a) > 2:
            cmd_job_end(a[1], int(a[2]), a[3] if len(a) > 3 else None)
        elif a[0] == "event" and len(a) > 2:
            cmd_event(a[1], a[2], opt("--when"), int(opt("--minutes", 30)), opt("--desc", ""), opt("--link", ""))
        elif a[0] == "test":
            if not service()[0]:
                sys.exit("calendar not set up: put CALENDAR_ID in .env, and either the key file at secrets/calendar_key.json or CALENDAR_SERVICE_ACCOUNT in .env")
            cmd_event("info", "calendar test, safe to delete", minutes=15, desc="Written by tools/calendar_sync.py test")
        else:
            sys.exit(__doc__)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001   a calendar problem must never fail the job that called this
        print("calendar: failed:", str(e)[:300]); line.close(); sys.exit(0 if a and a[0] in ("job-start", "job-end") else 1)
    finally:
        line.close()
