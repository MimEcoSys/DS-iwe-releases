#!/bin/bash
# NOT the row 4 check (that needs a live agent). Only the deterministic programs an agent calls during
# day open, a commit, and day close, run by hand on the clean candidate install. No network.
. "$HOME/.zshenv"; cd "$IWE_WORKSPACE" || exit 9
D="$IWE_WORKSPACE/$IWE_GOVERNANCE_REPO"; today=$(date +%Y-%m-%d)
step() { echo; echo "=== $*"; }
step "1. housekeeping session for day open"
bash "$IWE_SCRIPTS/session-guard.sh" open --housekeeping day-open --agent claude-code 2>&1 | tail -5; echo "rc=${PIPESTATUS[0]}"
step "2. day plan skeleton"
bash "$IWE_SCRIPTS/day-open-scaffold.sh" "$today" > "$D/current/DayPlan $today.md" 2> "$TMPDIR/scaffold.err"; echo "rc=$? bytes=$(wc -c < "$D/current/DayPlan $today.md" | tr -d ' ') headings=$(grep -c '^#' "$D/current/DayPlan $today.md") pending=$(grep -c 'PENDING' "$D/current/DayPlan $today.md")"
echo "stderr lines: $(wc -l < "$TMPDIR/scaffold.err" | tr -d ' ')"; head -8 "$TMPDIR/scaffold.err" | cut -c1-200
grep '^## ' "$D/current/DayPlan $today.md" | head -20
step "3. day open smoke"
bash "$IWE_SCRIPTS/day-open-smoke.sh" --human 2>&1 | tail -6; echo "rc=${PIPESTATUS[0]}"
step "4. commit of the day plan in the governance repo (through the installed hooks)"
( cd "$D" && git add "current/DayPlan $today.md" && git commit -m "day-open: $today" 2>&1 | tail -6; echo "rc=${PIPESTATUS[0]}" )
step "5. close the housekeeping session"
bash "$IWE_SCRIPTS/session-guard.sh" close --housekeeping day-open --agent claude-code 2>&1 | tail -5; echo "rc=${PIPESTATUS[0]}"
step "6. commit without any open session (the gate is expected to refuse or warn)"
( cd "$D" && echo x >> inbox/fleeting-notes.md && git add inbox/fleeting-notes.md && git commit -m "note without a session" 2>&1 | tail -6; echo "rc=${PIPESTATUS[0]}"; git reset -q HEAD inbox/fleeting-notes.md 2>/dev/null; git checkout -q -- inbox/fleeting-notes.md 2>/dev/null )
step "7. day close digest"
bash "$IWE_SCRIPTS/day-close-prepare.sh" > "$TMPDIR/digest.out" 2>&1; echo "rc=$? lines=$(wc -l < "$TMPDIR/digest.out" | tr -d ' ')"; head -40 "$TMPDIR/digest.out" | cut -c1-200
step "8. day close mechanical steps"
bash "$IWE_SCRIPTS/day-close.sh" > "$TMPDIR/dayclose.out" 2>&1; echo "rc=$? lines=$(wc -l < "$TMPDIR/dayclose.out" | tr -d ' ')"; tail -25 "$TMPDIR/dayclose.out" | cut -c1-200
