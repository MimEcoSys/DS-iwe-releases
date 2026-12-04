#!/bin/bash
# Program-only protocol rows 5 and 8 of release 0.43 on a fresh clone of the candidate.
# Usage: rows-5-8.sh <rc_tag> <unused>
set -uo pipefail
rc_tag="${1:?rc tag}"
clone="$PWD/clone"
rm -rf "$clone"
git clone -q --depth 1 --branch "$rc_tag" https://github.com/TserenTserenov/FMT-exocortex-template.git "$clone" || exit 2
cd "$clone" || exit 2
git config user.name rc-rows
git config user.email rc-rows@test.local
git log --oneline -1

fails=0
run() {
    local row="$1" rc=0
    shift
    "$@" > "$clone/../row.log" 2>&1 || rc=$?
    echo "row $row | rc=$rc | $*"
    if [ "$rc" -ne 0 ]; then
        tail -15 "$clone/../row.log"
        fails=$((fails + 1))
    else
        tail -1 "$clone/../row.log"
    fi
}
run 5 bash .claude/hooks/tests/test-memory-write-permission.sh
run 5 bash scripts/tests/test_issue_1606_name_registry.sh
run 5 python3 -m pytest -q -p no:cacheprovider scripts/tests/test_security_notice_build.py
run 5 bash scripts/tests/test_iwe_notify_direct.sh
inbox_test=scripts/test-wp-inbox.sh
[ -f "$inbox_test" ] || inbox_test=scripts/tests/test-wp-inbox.sh
run 8 bash "$inbox_test"
test -f scripts/wp-inbox-close-gate.sh && echo "row 8 | close gate present" || { echo "row 8 | close gate MISSING"; fails=$((fails + 1)); }
echo "failed: $fails"
[ "$fails" -eq 0 ]
