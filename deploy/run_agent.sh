#!/bin/bash
# Start one unattended Claude Code run with the brief. Used by cron through run_job.sh.
#   deploy/run_agent.sh ["extra instruction for this run"]
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
command -v claude >/dev/null || { echo "the claude command is not installed"; exit 127; }
PROMPT="Read deploy/AGENT_BRIEF.md and do exactly one scheduled run as it describes. ${1:-}"
# Unattended runs cannot answer permission prompts. This server is a dedicated machine for this project only.
# A usage limit is not a failure of the work: wait and try again, up to 3 times.
for TRY in 1 2 3 4; do
  OUT=$(claude -p "$PROMPT" --dangerously-skip-permissions 2>&1); CODE=$?
  if [ $CODE -ne 0 ] && [ $TRY -lt 4 ] && echo "$OUT" | tail -5 | grep -qiE "usage limit|rate limit|limit reached|overloaded"; then
    echo "$(date '+%F %T') Claude's limit was reached; waiting ${RETRY_WAIT_MIN:-30} minutes (try $TRY)"; sleep $(( ${RETRY_WAIT_MIN:-30} * 60 )); continue
  fi
  break
done
echo "$OUT"
[ $CODE -ne 0 ] && exit $CODE
echo "$OUT" | grep -q "RUN_RESULT: failed" && exit 1
echo "$OUT" | grep -q "RUN_RESULT: ok" || { echo "the run ended without a RUN_RESULT line"; exit 2; }
exit 0
