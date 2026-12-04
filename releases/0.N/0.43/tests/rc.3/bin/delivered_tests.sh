#!/bin/bash
# Delivered regression tests of the rc.3 fixes on the candidate, plus mutation controls:
# the same tests against the rc.2 versions of the fixed programs must fail (otherwise false-green).
RT=/private/tmp/claude-501/s/226582404783/scratchpad/rc3-redteam
C="$RT/cand"; M="$RT/mut"
rm -rf "$M"; mkdir -p "$M"
echo "== candidate"
( cd "$C" && bash scripts/tests/wp-inbox-close-gate-smoke.sh 2>&1 | awk '/^ok/{o++} /^FAIL/{f++; print} END{print "inbox gate smoke: ok=" o+0 " FAIL=" f+0}' )
( cd "$C" && python3 -m pytest -q -p no:cacheprovider scripts/tests/test_pack_subscribe_catalog.py 2>&1 | tail -1 )
( cd "$C" && /bin/bash scripts/tests/test-wp529-043-rollback-restores-governance-hooks.sh 2>&1 | tail -3 ); echo "rollback hooks test rc=$?"
( cd "$C" && /bin/bash scripts/tests/test-wp529-043-rollback-keeps-codex-settings.sh 2>&1 | tail -1 )
echo "== mutation 1: rc.3 tests, rc.2 inbox gate and pre-push seed"
git -C "$C" worktree add -q --detach "$M/m1" v0.43.0-rc.3
git -C "$M/m1" show v0.43.0-rc.2:scripts/wp-inbox-close-gate.sh > "$M/m1/scripts/wp-inbox-close-gate.sh"
git -C "$M/m1" show v0.43.0-rc.2:seed/strategy/.githooks/pre-push > "$M/m1/seed/strategy/.githooks/pre-push"
( cd "$M/m1" && bash scripts/tests/wp-inbox-close-gate-smoke.sh 2>&1 | awk '/^ok/{o++} /^FAIL/{f++; print} END{print "inbox gate smoke: ok=" o+0 " FAIL=" f+0}' | cut -c1-160 )
echo "== mutation 2: rc.3 tests, rc.2 catalog.py"
git -C "$M/m1" checkout -q -- . ; git -C "$M/m1" show v0.43.0-rc.2:.claude/skills/pack-subscribe/catalog.py > "$M/m1/.claude/skills/pack-subscribe/catalog.py"
( cd "$M/m1" && python3 -m pytest -q -p no:cacheprovider scripts/tests/test_pack_subscribe_catalog.py 2>&1 | tail -1 )
echo "== mutation 3: rc.3 tests, rc.2 update.sh"
git -C "$M/m1" checkout -q -- . ; git -C "$M/m1" show v0.43.0-rc.2:update.sh > "$M/m1/update.sh"
( cd "$M/m1" && /bin/bash scripts/tests/test-wp529-043-rollback-restores-governance-hooks.sh 2>&1 | tail -3 ); echo "rollback hooks test rc=$?"
git -C "$C" worktree remove --force "$M/m1"
