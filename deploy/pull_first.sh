#!/bin/bash
# Before a scheduled job: bring this copy up to date with GitHub, safely.   deploy/pull_first.sh [job-name]
#
# - Reads only (a public repo needs no sign-in). Never pushes, never forces, never resets, never stashes.
# - Does nothing while another job is running in this repo: code is not changed under a running build.
# - New code is checked before it is used: every Python file must compile, every shell script must parse and the
#   tests must pass in a scratch copy. If not, this copy stays on its last good version.
# - Local work is never lost: uncommitted changes stay as they are (a pull that would touch the same files is
#   skipped), and local commits are rebased only when the folder is clean.
# - If GitHub cannot be reached the job goes on with the local copy.
# One line per run in logs/cron/pull_first.log. Always exits 0: a pull must never stop a job.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT" || exit 0
JOB="${1:-}"; mkdir -p logs/cron logs/locks
say() { echo "$(date '+%F %T') [${JOB:-manual}] $*" >> logs/cron/pull_first.log; exit 0; }
PY="$ROOT/.venv/bin/python"; [ -x "$PY" ] || PY=python3

exec 8> logs/locks/_pull.lock
flock -n 8 || say "skipped: another pull is going"
for f in logs/locks/*.lock; do
  case "$f" in logs/locks/_pull.lock|"logs/locks/${JOB}.lock") continue ;; esac
  ( exec 7< "$f" && flock -n 7 ) || say "skipped: job $(basename "$f" .lock) is running"
done
[ -d .git/rebase-merge ] || [ -d .git/rebase-apply ] || [ -f .git/MERGE_HEAD ] && say "skipped: a merge or rebase is unfinished here"

timeout 60 git fetch -q origin main 2>/dev/null || say "GitHub not reached: going on with the local copy"
NEW=$(git rev-parse origin/main) || say "no origin/main"; OLD=$(git rev-parse HEAD)
[ "$NEW" = "$OLD" ] && say "up to date"
git merge-base --is-ancestor "$NEW" "$OLD" && say "up to date ($(git rev-list --count "$NEW..$OLD") local commit(s) not on GitHub yet)"

T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
git archive "$NEW" | tar -x -C "$T" || say "could not unpack the new version: kept $(git rev-parse --short HEAD)"
BAD=""
while IFS= read -r f; do "$PY" -c 'import sys; compile(open(sys.argv[1], encoding="utf-8").read(), sys.argv[1], "exec")' "$f" 2>/dev/null || BAD="$BAD ${f#$T/}"; done < <(find "$T/tools" "$T/deploy" "$T/tests" -name '*.py' 2>/dev/null)
while IFS= read -r f; do bash -n "$f" 2>/dev/null || BAD="$BAD ${f#$T/}"; done < <(find "$T/deploy" "$T/setup.sh" -name '*.sh' 2>/dev/null)
if [ -z "$BAD" ]; then
  for t in "$T"/tests/test_*.py; do [ -f "$t" ] || continue; timeout 180 "$PY" "$t" > /dev/null 2>&1 || BAD="$BAD tests/$(basename "$t")"; done
fi
[ -n "$BAD" ] && say "new version $(git rev-parse --short "$NEW") FAILED its check ($BAD ): kept the last good version $(git rev-parse --short HEAD)"

if git merge-base --is-ancestor "$OLD" "$NEW"; then
  git merge -q --ff-only "$NEW" 2>/dev/null && say "pulled $(git rev-list --count "$OLD..$NEW") commit(s), now $(git rev-parse --short HEAD)"
  say "not pulled: local uncommitted work touches the same files; kept $(git rev-parse --short HEAD)"
fi
if [ -z "$(git status --porcelain --untracked-files=no)" ]; then
  git rebase -q "$NEW" 2>/dev/null && say "local commits rebased onto GitHub's, now $(git rev-parse --short HEAD)"
  git rebase --abort 2>/dev/null; say "not pulled: local commits do not rebase cleanly; kept $OLD"
fi
say "not pulled: local commits and uncommitted work, and GitHub has moved; kept $(git rev-parse --short HEAD)"
