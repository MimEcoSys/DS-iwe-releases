#!/bin/bash
# Run a command inside a fixture: macOS sandbox (iso.sh) + the candidate's own boundary guard.
# Usage: guarded.sh [--net] <fixture-dir> <cwd-relative-to-fixture> -- <command...>
RT=/private/tmp/claude-501/s/226582404783/scratchpad/rc3-redteam
opts=()
while [ "${1:-}" = "--net" ] || [ "${1:-}" = "--bash5" ]; do opts+=("$1"); shift; done
fix="$1"; rel="$2"; shift 2; [ "$1" = "--" ] && shift
exec /bin/bash "$RT/bin/iso.sh" ${opts[@]+"${opts[@]}"} "$fix" "$fix" -- \
  /usr/bin/env IWE_REDTEAM_FIXTURE_ROOT="$fix" /bin/bash "$RT/cand/.claude/skills/iwe-platform-redteam/boundary-guard.sh" -- \
  /bin/bash -c 'cd "$1" || exit 96; shift; exec "$@"' _ "$rel" "$@"
