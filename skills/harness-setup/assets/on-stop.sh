#!/usr/bin/env bash
# .claude/hooks/on-stop.sh
# Runs fast deterministic checks when Claude attempts to finish a turn in a remote/container session.
# Intentionally skips local sessions because hooks execute outside the local OS sandbox.

[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 2

LOG_FILE="/tmp/check.log"
TRIES_FILE="/tmp/check.tries"

if bash scripts/check.sh > "$LOG_FILE" 2>&1 < /dev/null; then
  rm -f "$TRIES_FILE"
  exit 0
fi

# Circuit breaker: stop retrying after three consecutive failures so broken checks do not loop forever.
echo try >> "$TRIES_FILE"
if [ "$(wc -l < "$TRIES_FILE")" -gt 3 ]; then
  rm -f "$TRIES_FILE"
  echo '{"systemMessage": "scripts/check.sh is still failing after three tries; stopping for human inspection."}'
  exit 0
fi

echo "scripts/check.sh failed:" >&2
tail -n 80 "$LOG_FILE" | tail -c 8000 >&2
echo "If a check is wrong or you cannot reach a required dependency, do not work around or weaken tests. Stop and explain what is blocking you." >&2
echo "Checks failed"
exit 2
