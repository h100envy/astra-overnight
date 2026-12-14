#!/usr/bin/env sh
# Checkpoint: insertions + deletions against main must stay at or under 600.
set -eu

stat_out=$(git diff --shortstat main...HEAD) || exit $?
CHANGED=$(printf '%s\n' "$stat_out" | awk '{print $4+$6}')
if [ "${CHANGED:-0}" -gt 600 ]; then
  echo "Diff $CHANGED lines > 600: human review required"
  exit 1
fi
exit 0
