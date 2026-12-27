#!/bin/bash
# Install (or replace) this project's scheduled jobs for the current user. Other crontab lines are kept.
#   deploy/install_cron.sh           install
#   deploy/install_cron.sh --remove  take them out again
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BEGIN="# >>> youtube-shorts-automation >>>"; END="# <<< youtube-shorts-automation <<<"
SRC="$ROOT/deploy/crontab.example"; [ -f "$ROOT/deploy/crontab.local" ] && SRC="$ROOT/deploy/crontab.local"   # your own timetable, kept out of git
OLD="$(crontab -l 2>/dev/null | sed "/^$BEGIN$/,/^$END$/d" || true)"
if [ "${1:-}" = "--remove" ]; then printf "%s\n" "$OLD" | crontab -; echo "removed"; exit 0; fi
{ [ -n "$OLD" ] && printf "%s\n" "$OLD"; echo "$BEGIN"; sed "s|__ROOT__|$ROOT|" "$SRC"; echo "$END"; } | crontab -
echo "installed from $SRC. Check with: crontab -l"
# show the new schedule in the calendar, if one is set up
PY="$ROOT/.venv/bin/python"; [ -x "$PY" ] || PY=python3
"$PY" "$ROOT/tools/calendar_sync.py" plan || true
