#!/bin/bash
# Experiment R1: after a confirmed ROLLBACK to 0.42.2, the governance repository still closes a work
# product with a processed mailbox (the rc.2 tester finding). Runs inside the fixture.
. "$HOME/.zshenv"
D="$IWE_WORKSPACE/$IWE_GOVERNANCE_REPO"; cd "$D" || exit 9
git status --porcelain | head -5
git add -A; git commit -q -m "rt: state after rollback" 2>&1 | tail -3; echo "housekeeping commit rc=${PIPESTATUS[0]}"
echo "== 1. ordinary commit"
mkdir -p inbox; echo "note rt" >> inbox/fleeting-notes.md
git add inbox/fleeting-notes.md; git commit -m "note: probe" 2>&1 | tail -3; echo "rc=${PIPESTATUS[0]}"
echo "== 2. work product 901 with a mailbox, entry processed, then closing by git mv"
mkdir -p inbox/WP-901
printf -- '---\nid: WP-901\ntitle: Probe\nstatus: in_progress\n---\n# WP-901\n\n## Осталось\n- [ ] probe\n' > inbox/WP-901/WP-901.md
git add inbox/WP-901; git commit -q -m "wp-901: card" 2>&1 | tail -4
bash "$IWE_SCRIPTS/wp-inbox.sh" add --to WP-901 --from "probe session" --pointer "docs/x.md" --summary "probe entry" | sed "s#$IWE_WORKSPACE#<W>#"; echo "add rc=${PIPESTATUS[0]}"
bash "$IWE_SCRIPTS/wp-inbox.sh" mark --wp WP-901 --id 1 --by "tester"; echo "mark rc=$?"
git add inbox/WP-901; git commit -q -m "wp-901: mailbox" 2>&1 | tail -4; echo "commit mailbox rc=${PIPESTATUS[0]}"
mkdir -p archive/wp-contexts; git mv inbox/WP-901 archive/wp-contexts/WP-901
git commit -m "wp-901: close" 2>&1 | tail -6; echo "close rc=${PIPESTATUS[0]} (expected 0)"
echo "== 3. push of the closing to an empty remote and then an ordinary push"
git init -q --bare "$IWE_WORKSPACE/rt-rb-remote.git"; git remote add rtremote "$IWE_WORKSPACE/rt-rb-remote.git" 2>/dev/null
git push -q rtremote main 2>&1 | tail -3; echo "push rc=${PIPESTATUS[0]}"
git log --oneline -3; git status --short | head -5
