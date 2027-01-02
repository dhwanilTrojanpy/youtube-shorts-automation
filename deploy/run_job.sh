#!/bin/bash
# Run one scheduled job. If it fails, times out or is still running from last time, email the owner.
#
#   deploy/run_job.sh <job-name> [--timeout <hours>] -- <command ...>
#
# - One copy of a job at a time: a second start while the first is alive is skipped silently
#   (add --alert-overlap to get an email about it).
# - Everything the job prints goes to logs/cron/<job-name>_<date>.log
# - On any non-zero exit the last 80 log lines are emailed with tools/notify.py (settings in .env).
# - Before it starts, the repo is brought up to date with GitHub when that is safe (deploy/pull_first.sh), and after
#   it ends your own optional script deploy/after_job.local is run, for example to commit the day's lessons.
# - If a calendar is set up (tools/calendar_sync.py), the run shows there as RUNNING, then PASSED or FAILED.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
PY="$ROOT/.venv/bin/python"; [ -x "$PY" ] || PY=python3

NAME="${1:?job name missing}"; shift
HOURS=12; ALERT_OVERLAP=0
while [ $# -gt 0 ] && [ "$1" != "--" ]; do
  case "$1" in
    --timeout) HOURS="$2"; shift 2 ;;
    --alert-overlap) ALERT_OVERLAP=1; shift ;;
    *) echo "unknown option $1" >&2; exit 64 ;;
  esac
done
[ "${1:-}" = "--" ] && shift
[ $# -gt 0 ] || { echo "no command given" >&2; exit 64; }

mkdir -p logs/cron logs/locks
LOG="logs/cron/${NAME}_$(date +%Y-%m-%d).log"
HOST="$(hostname)"
mail() { "$PY" tools/notify.py "$1" "$2" >> "$LOG" 2>&1 || echo "$(date -Is) ALERT EMAIL NOT SENT: $1" >> logs/cron/UNSENT_ALERTS.log; }

exec 9> "logs/locks/${NAME}.lock"
if ! flock -n 9; then
  echo "$(date -Is) [$NAME] skipped: previous run still going" >> "$LOG"
  [ "$ALERT_OVERLAP" = 1 ] && mail "[ALERT] $NAME is still running from last time" "Job $NAME on $HOST was due again but its previous run has not finished. Log: $ROOT/$LOG"
  exit 0
fi

[ -x deploy/pull_first.sh ] && deploy/pull_first.sh "$NAME"

echo "$(date -Is) [$NAME] start: $*" >> "$LOG"
"$PY" tools/calendar_sync.py job-start "$NAME" >> "$LOG" 2>&1 || true
START=$(date +%s)
timeout --kill-after=60 "${HOURS}h" "$@" >> "$LOG" 2>&1
CODE=$?
MIN=$(( ($(date +%s) - START) / 60 ))
echo "$(date -Is) [$NAME] exit $CODE after ${MIN} min" >> "$LOG"
"$PY" tools/calendar_sync.py job-end "$NAME" "$CODE" "$ROOT/$LOG" >> "$LOG" 2>&1 || true
[ -x deploy/after_job.local ] && deploy/after_job.local "$NAME" "$CODE" >> "$LOG" 2>&1

if [ $CODE -ne 0 ]; then
  WHY="exit code $CODE"; [ $CODE -eq 124 ] || [ $CODE -eq 137 ] && WHY="stopped after the ${HOURS} hour limit"
  BODY="Job: $NAME
Server: $HOST
Result: FAILED ($WHY) after ${MIN} minutes
Command: $*
Full log: $ROOT/$LOG

Last 80 lines of the log:
----------------------------------------
$(tail -n 80 "$LOG")"
  mail "[ALERT] $NAME failed" "$BODY"
fi
exit $CODE
