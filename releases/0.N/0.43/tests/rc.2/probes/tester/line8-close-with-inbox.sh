#!/bin/bash
# Row 8, second half, on the clean candidate install: closing a work product (WP) whose inbound mailbox holds
# an unprocessed «новое» entry must be refused with an explanation, and must succeed after the entry is processed.
# Environment as in a person's terminal (~/.zshenv of the install). No network.
. "$HOME/.zshenv"
D="$IWE_WORKSPACE/$IWE_GOVERNANCE_REPO"; cd "$D" || exit 9
inbox() { bash "$IWE_SCRIPTS/wp-inbox.sh" "$@"; }
card() { mkdir -p "inbox/WP-$1"; printf -- '---\nwp: %s\ntitle: "Проба закрытия %s"\nstatus: in_progress\n---\n# WP-%s — проба\n\n## Осталось\n- [ ] проба\n' "$1" "$1" "$1" > "inbox/WP-$1/WP-$1.md"; git add "inbox/WP-$1"; git commit -q -m "wp-$1: card"; echo "card WP-$1 committed rc=$?"; }
step() { echo; echo "=== $*"; }
echo "gate program present: $(ls "$IWE_SCRIPTS/wp-inbox-close-gate.sh" >/dev/null 2>&1 && echo yes || echo NO); hooksPath=$(git config --get core.hooksPath)"

step "A0. WP-801: card, one entry from another session, mailbox committed"
card 801
inbox add --to WP-801 --from "сессия РП-777" --pointer "docs/note.md" --summary "учесть новое требование"; echo "add rc=$?"
git add inbox/WP-801; git commit -q -m "wp-801: mailbox"; echo "commit mailbox rc=$?"
echo "«новое» entries: $(inbox count --wp WP-801)"; inbox list --wp WP-801

step "A1. archive program with an unprocessed entry -> must refuse and touch nothing"
before=$(git status --short | wc -l | tr -d ' '); h=$(git rev-parse HEAD)
bash "$IWE_SCRIPTS/archive-done-wp.sh" 801 "$IWE_ROOT"; echo "archive rc=$?"
echo "HEAD moved: $([ "$h" = "$(git rev-parse HEAD)" ] && echo no || echo YES); card still in inbox: $(test -f inbox/WP-801/WP-801.md && echo yes || echo NO); status lines before/after: $before/$(git status --short | wc -l | tr -d ' ')"

step "A2. manual closing (git mv + commit) with an unprocessed entry -> the commit hook must refuse"
git mv inbox/WP-801 archive/wp-contexts/WP-801
git commit -m "wp-801: close"; echo "commit rc=$?"
echo "HEAD moved: $([ "$h" = "$(git rev-parse HEAD)" ] && echo no || echo YES)"
git mv archive/wp-contexts/WP-801 inbox/WP-801; git status --short | head -5

step "A3. closing while deleting the entry by hand instead of processing it -> must refuse"
git mv inbox/WP-801 archive/wp-contexts/WP-801
python3 - <<'PY'
import re, pathlib
p = pathlib.Path("archive/wp-contexts/WP-801/INBOX.md"); t = p.read_text()
i = t.find("## И-1"); p.write_text(t[:i] if i >= 0 else t)
PY
git add archive/wp-contexts/WP-801; git commit -m "wp-801: close, entry removed by hand"; echo "commit rc=$?"
git reset -q --hard HEAD; git clean -fdq archive/wp-contexts/WP-801 2>/dev/null; echo "restored: card in inbox: $(test -f inbox/WP-801/WP-801.md && echo yes || echo NO), «новое»: $(inbox count --wp WP-801)"

step "A4. process the entry, then archive -> must succeed"
inbox mark --wp WP-801 --id 1 --by "владелец РП-801: перенесено в «Осталось»"; echo "mark rc=$?"
echo "«новое» entries: $(inbox count --wp WP-801)"
git add inbox/WP-801; git commit -q -m "wp-801: entry processed"; echo "commit rc=$?"
bash "$IWE_SCRIPTS/archive-done-wp.sh" 801 "$IWE_ROOT"; echo "archive rc=$?"
git status --short | head -5
git commit -m "wp-801: close"; echo "commit rc=$?"
echo "archived card: $(test -f archive/wp-contexts/WP-801/WP-801.md && echo yes || echo NO); status in card: $(grep -m1 '^status:' archive/wp-contexts/WP-801/WP-801.md); mailbox kept in archive: $(grep -c '^## И-' archive/wp-contexts/WP-801/INBOX.md) entry"

step "B. WP-802: manual closing by git mv after processing -> must succeed; control without a mailbox: WP-803"
card 802
inbox add --to WP-802 --from "сессия РП-778" --pointer "docs/n2.md" --summary "вторая запись" >/dev/null; inbox mark --wp WP-802 --id 1 --by "владелец" >/dev/null
git add inbox/WP-802; git commit -q -m "wp-802: mailbox processed"
git mv inbox/WP-802 archive/wp-contexts/WP-802; git commit -q -m "wp-802: close"; echo "WP-802 close commit rc=$?"
card 803
git mv inbox/WP-803 archive/wp-contexts/WP-803; git commit -q -m "wp-803: close"; echo "WP-803 (no mailbox) close commit rc=$?"

step "C. push path: a closing commit made around the commit hook (--no-verify) must be refused on push"
R="$HOME/remote-ds.git"; git init -q --bare "$R"; git remote add probe "$R" 2>/dev/null
git push -q probe main; echo "baseline push rc=$?"
card 804
inbox add --to WP-804 --from "сессия РП-779" --pointer "docs/n3.md" --summary "третья запись" >/dev/null
git add inbox/WP-804; git commit -q -m "wp-804: mailbox"
git mv inbox/WP-804 archive/wp-contexts/WP-804; git commit -q --no-verify -m "wp-804: close around the hook"; echo "bypass commit rc=$?"
git push probe main; echo "push rc=$?"
echo "remote has the closing commit: $([ "$(git --git-dir="$R" rev-parse main)" = "$(git rev-parse HEAD)" ] && echo YES || echo no)"
echo; git log --oneline -12
