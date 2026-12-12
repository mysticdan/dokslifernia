#!/usr/bin/env bash
# Record a fixture-only command. Pass credentials through its environment, never arguments.
set -euo pipefail
: "${VERIFY_EVIDENCE_DIR:?}"
name=$1
shift
mkdir -p "$VERIFY_EVIDENCE_DIR"
log="$VERIFY_EVIDENCE_DIR/$name.log"
start=$SECONDS
{
  printf 'command:'
  printf ' %q' "$@"
  printf '\nstarted_utc: %s\n' "$(date -u +%FT%TZ)"
} | tee "$log"
set +e
"$@" 2>&1 | tee -a "$log"
statuses=("${PIPESTATUS[@]}")
set -e
printf 'exit_code: %s\nduration_seconds: %s\n' "${statuses[0]}" "$((SECONDS - start))" | tee -a "$log"
if (( statuses[1] != 0 )); then
  exit "${statuses[1]}"
fi
exit "${statuses[0]}"
