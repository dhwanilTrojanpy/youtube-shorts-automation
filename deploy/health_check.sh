#!/bin/bash
# Daily health check: fails (so run_job.sh emails you) when the disk is nearly full, the Claude sign-in
# has stopped working. Alert emails that could not be sent are listed as a note.
#   deploy/run_job.sh health -- deploy/health_check.sh
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
BAD=0
USED=$(df --output=pcent "$ROOT" | tail -1 | tr -dc 0-9)
echo "disk used: ${USED}%"
[ "$USED" -ge "${DISK_ALERT_PERCENT:-85}" ] && { echo "PROBLEM: disk is ${USED}% full. Archive or delete old projects/*/work folders."; BAD=1; }
if command -v claude >/dev/null; then
  if OUT=$(timeout 120 claude -p "Reply with the single word OK" 2>&1) && echo "$OUT" | grep -q "OK"; then echo "claude sign-in: ok"
  else echo "PROBLEM: Claude Code did not answer. Sign in again on the server: run 'claude' and follow the link."; echo "$OUT" | tail -5; BAD=1; fi
else echo "PROBLEM: the claude command is not installed."; BAD=1; fi
if [ -s logs/cron/UNSENT_ALERTS.log ]; then
  # Not a failure: every failed job is already shown in the calendar. Set HEALTH_FAIL_ON_UNSENT_MAIL=1 to make it one again.
  echo "NOTE: these alert emails could not be sent earlier (the failed jobs themselves are in the calendar):"; cat logs/cron/UNSENT_ALERTS.log
  mv logs/cron/UNSENT_ALERTS.log "logs/cron/UNSENT_ALERTS_$(date +%s).old"
  [ "${HEALTH_FAIL_ON_UNSENT_MAIL:-0}" = "1" ] && BAD=1
fi
exit $BAD
