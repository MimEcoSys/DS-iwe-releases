#!/bin/bash
# Experiment F1: first push of the governance repository and what the push check still guards.
# Real `git push` through the installed .githooks/pre-push to local bare remotes. Runs inside the fixture.
set -uo pipefail
W="$WORKSPACE_DIR"; G="$W/DS-strategy"; T="$W/FMT-exocortex-template"; LAB="$W/rt-push"
rm -rf "$LAB"; mkdir -p "$LAB"
g() { git -C "$G" "$@"; }
echo "hooksPath=$(g config core.hooksPath) branch=$(g branch --show-current)"
cmp -s "$T/seed/strategy/.githooks/pre-push" "$G/.githooks/pre-push" && echo "installed pre-push == candidate seed" || echo "installed pre-push DIFFERS from seed"
g status --porcelain | head -3
[ -z "$(g status --porcelain)" ] || { g add -A && g commit -qm "rt: fixture state"; }
new_wp() { mkdir -p "$G/inbox/WP-$1"; printf -- '---\nwp: %s\nstatus: done\n---\n' "$1" > "$G/inbox/WP-$1/WP-$1.md"
  printf '# Входящие РП-%s\n\n## И-1 · 2026-11-10 · из РП-1 · %s\nВыжимка: x\n' "$1" "$2" > "$G/inbox/WP-$1/INBOX.md"; }

echo "== 1. first push to an empty remote named origin"
git init -q --bare "$LAB/origin.git"
g remote remove origin 2>/dev/null; g remote add origin "$LAB/origin.git"
g push -u origin main 2>&1 | tail -4; echo "push rc=${PIPESTATUS[0]}"
echo "remote now has: $(git -C "$LAB/origin.git" rev-parse --short refs/heads/main 2>&1)"

echo "== 2. ordinary push after that; then a closing with an unprocessed entry"
new_wp 907 "новое"; new_wp 908 "учтено"
g add inbox && g commit -qm "rt: two WPs" ; echo "commit rc=$?"
g push origin main 2>&1 | tail -2; echo "push rc=${PIPESTATUS[0]}"
mkdir -p "$G/archive/wp-contexts"
g mv inbox/WP-907 archive/wp-contexts/WP-907
g commit -qm "rt: close 907 by hand" 2>&1 | tail -3; echo "closing commit through pre-commit rc=${PIPESTATUS[0]}"
g reset -q --hard
# The same closing made where pre-commit does not run (rebase/cherry-pick are such paths): plumbing commit.
g mv inbox/WP-907 archive/wp-contexts/WP-907
TREE=$(g write-tree); C=$(g commit-tree "$TREE" -p HEAD -m "rt: close 907, no pre-commit"); g reset -q --hard "$C"
g push origin main 2>&1 | tail -3; echo "ordinary push of the closing rc=${PIPESTATUS[0]} (expected 1)"

echo "== 3. the same closing commit through paths with no base"
echo "-- 3a. new branch, origin/main known (control: must refuse)"
g push origin HEAD:refs/heads/rt-new 2>&1 | tail -2; echo "rc=${PIPESTATUS[0]}"
echo "-- 3b. a second remote with another name, empty"
git init -q --bare "$LAB/second.git"; g remote add backup "$LAB/second.git"
g push backup main 2>&1 | tail -4; echo "rc=${PIPESTATUS[0]}"
echo "-- 3c. tracking refs of origin removed locally (git remote rename origin old), new branch on the same server"
g remote rename origin old 2>&1 | tail -1
g push old HEAD:refs/heads/rt-new2 2>&1 | tail -4; echo "rc=${PIPESTATUS[0]}"
echo "server refs: $(git -C "$LAB/origin.git" for-each-ref --format='%(refname:short)' | tr '\n' ' ')"
echo "-- 3d. and then a fast-forward of main from that server branch is an ordinary push with a known remote tip"
g push old HEAD:refs/heads/main 2>&1 | tail -3; echo "rc=${PIPESTATUS[0]}"
g remote rename old origin 2>&1 | tail -1

echo "== 4. gate program missing (IWE_SCRIPTS unset, template folder hidden): fallback branch of the hook"
mv "$T/scripts/wp-inbox-close-gate.sh" "$T/scripts/wp-inbox-close-gate.sh.rt-hidden"
git init -q --bare "$LAB/third.git"; g remote add third "$LAB/third.git"
g push third main 2>&1 | tail -3; echo "first push without gate rc=${PIPESTATUS[0]}"
g push origin HEAD:refs/heads/rt-new3 2>&1 | tail -3; echo "new branch with closing, without gate rc=${PIPESTATUS[0]} (expected 1)"
mv "$T/scripts/wp-inbox-close-gate.sh.rt-hidden" "$T/scripts/wp-inbox-close-gate.sh"
