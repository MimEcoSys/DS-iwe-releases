#!/bin/bash
# After the confirmed rollback (install is 0.42.2 again, governance hooks stayed at the candidate version):
# 1) an ordinary commit in the governance repo; 2) closing a work product whose inbound mailbox has no «новое» entries.
. "$HOME/.zshenv"
D="$IWE_WORKSPACE/$IWE_GOVERNANCE_REPO"; cd "$D" || exit 9
echo "== 1. ordinary commit"
echo "note $(date +%s)" >> inbox/fleeting-notes.md
git add inbox/fleeting-notes.md; git commit -m "note: probe" 2>&1 | tail -6; echo "rc=${PIPESTATUS[0]}"
echo "== 2. work product 901 with a mailbox, entry processed, then closing by git mv"
mkdir -p inbox/WP-901
printf -- '---\nid: WP-901\ntitle: Probe\nstatus: in_progress\n---\n# WP-901\n\n## Осталось\n- [ ] probe\n' > inbox/WP-901/WP-901.md
git add inbox/WP-901; git commit -q -m "wp-901: card" 2>&1 | tail -4
bash "$IWE_SCRIPTS/wp-inbox.sh" add --to WP-901 --from "probe session" --pointer "docs/x.md" --summary "probe entry"; echo "add rc=$?"
bash "$IWE_SCRIPTS/wp-inbox.sh" mark --wp WP-901 --id 1 --by "tester"; echo "mark rc=$?"
echo "new entries: $(bash "$IWE_SCRIPTS/wp-inbox.sh" count --wp WP-901)"
git add inbox/WP-901; git commit -q -m "wp-901: mailbox" 2>&1 | tail -4; echo "commit mailbox rc=${PIPESTATUS[0]}"
mkdir -p archive/wp-contexts; git mv inbox/WP-901 archive/wp-contexts/WP-901
git commit -m "wp-901: close" 2>&1 | tail -8; echo "close rc=${PIPESTATUS[0]}"
git log --oneline -4; git status --short | head
