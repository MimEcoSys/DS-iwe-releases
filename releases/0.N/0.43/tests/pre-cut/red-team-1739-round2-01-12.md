# Red team, round 2: FMT-exocortex-template 43343e1c (wp529-043-codex-adapter-pack-update)

Audit time: 2026-12-01. Artifact: commit `43343e1ccda21416a766ad84cb53ab4d8601c73e`, round base `b3f4c5ef`.
Fixtures: `precut-E-rt/round2/` (tree copy `tree/`, workspace `a/outer/ws`, packs `u/`, migration `m/`, merge `mg/`, substitute HOME `home/`). Scripts: `bin/`.
Calibration of the skill was run in round 1 in the same environment (OK).

## Verdict

**PASS WITH FINDINGS** (skill contract: CAUTION) for merging into 0.43. No blocking and no significant finding.
All five round-1 findings are closed on the tested paths. What remains is low or stated open.

## Required gates

| Gate | Result |
|---|---|
| test-codex-guard-adapter.py | 278 passed, 0 failed |
| test_pack_update_script.sh | 73 / 0 |
| test_pack_subscribe_symlinks.sh | 48 / 0 |
| test_pull_on_touch_pack_symlinks.sh (#1738) | 107 / 0 |
| test_codex_hooks_update_merge.sh (#1730) | 63 / 0 |
| test_codex_hooks_delivered.sh | 20 / 0 |
| test-destructive-guard-path-spellings.sh | 72 / 0 |
| Manifest sha256 of the changed hook files | match |
| CI receipt on the exact tree | not inspected (cannot_verify) |

## Round-1 findings

| Round 1 | Status | Evidence (round2 fixtures) |
|---|---|---|
| F1 adapter above the workspace | closed for apply_patch | `../.codex/hooks/guard_adapter.py`, `../.codex/hooks.json`, two levels up, `/.codex/...`, upper case, `../.codex/hooks` as a file -> DENY; siblings `../ws2/.codex/hooks/x.py`, `../sib/.codex/hooks.json`, the template clone, pack files -> ALLOW. `CODEX_HOME=<ws>/.codex` from a pack -> deny, pack adapter not run. Adapter in `$HOME/.codex` with the workspace under HOME -> deny. |
| F2 hang before the own-files check | closed | FIFO, `/dev/zero`, folder -> deny in under a second; FIFO plus `.codex/hooks.json` in one patch -> denied by the guard-file rule. Hanging adapter -> the line's deny at 55 s; hanging guard -> deny at 50 s. No python3 in PATH -> deny. |
| F3 old pull-first block survives | closed as far as testable | pull-on-touch with a path without "IWE/" and `IWE_WORKSPACE` pointing elsewhere migrates the file beside the hook. The SessionStart line migrates from the workspace and from a pack cwd, prints valid JSON, is silent on the second run, without a workspace and with a voided CODEX_HOME. Not run in a live Codex. |
| F4 --migrate not byte-exact | closed | CRLF, one stray CR, symlink, two blocks, new plus old block -> exit 5, file unchanged, a line says why; pristine block replaced, second run silent. |
| F5 wording, disk check | closed | ignored link planted locally -> "обновлён" then «НЕ ИСПОЛЬЗОВАТЬ», exit 1. |
| python without -I | closed | 15 stdlib-named modules in the pack as cwd, all 7 Bash, 4 apply_patch, 3 MCP lines and PostToolUse: 0 imports from the pack. |

Update merge (#1730) with the new event: a user file built from 280802c7 and from b3f4c5ef plus the user's own PreToolUse and SessionStart hooks -> 16 of 16 platform lines present, both user hooks kept, no old adapter lines left, second merge byte-identical. The existing merge test does not mention SessionStart.

## Findings

### N1 (low, new) A guard's child processes outlive the adapter's own 50 s limit
Claim 2 says the supervisor kills the adapter and its guards. When the adapter's 50 s limit fires first, it kills only the guard's bash and answers a deny; the guard's children stay. Repro: `python3 -I bin/hang.py <round2>` case A (guard = `( sleep 80; echo ORPHAN-SURVIVED >> log ) & sleep 300`): deny at 50 s, `sleep 300` still alive minutes later with the adapter's process group, log holds ORPHAN-SURVIVED. The answer is still a deny. Fix: kill the group in the adapter on timeout, or lower the supervisor below the adapter.
Side note: when the adapter exits but a detached child keeps its stdout open, the supervisor's `os.killpg` raises PermissionError on macOS (case C); the line still denies.

### N2 (low, new) The SessionStart line has no time limit and passes tracebacks into the context
- Subscriptions file = link to a FIFO: the line hangs (stopped by my 20 s alarm; Codex would wait its 60 s). `migrate` accepts a link before it checks what it points at.
- Dangling link or a file that is not UTF-8: exit 1 with a Python traceback as the note (exit code not in the documented list).
- pull-on-touch prints the same note twice when `$IWE_WORKSPACE` is the workspace that holds the hook.
All need a change of the user's own file; none opens a guard.

### N3 (stated open, wider than stated) A pack that is a link to a folder outside the workspace
Besides the adapter, the SessionStart line then runs that pack's `.claude/skills/pack-subscribe/update-pack.sh` and puts its output into the context: reproduced, `additionalContext: "PACK-CODE-RAN"`. Same root as the stated item; worth naming in it.

### Carried over (low, unchanged)
- apply_patch may rewrite `.claude/settings.json` and `.claude/bin/*`; the redirect guard protects them, the adapter does not.
- `~/.codex/hooks.json` is protected only when HOME is above the workspace (reproduced: HOME elsewhere -> ALLOW). Matches the wording "any ancestor".
- A shell program can still plant `../.codex/hooks/guard_adapter.py` (stated open: arbitrary shell).

## Not tested
- Live Codex: whether 0.169 runs SessionStart from the project hooks.json and reads its additionalContext, the hook shell, behaviour on timeout.
- Linux and a case-sensitive file system (by code: the case-blind compare only over-denies there), Windows.
- CI receipt of the exact tree; full update.sh run beyond the delivered merge test and the direct merge-script run.

## Release boundary
- Safe to merge: yes.
- Not proven: the SessionStart entry in a live Codex.
- Suggested after merge: N1, N2, name the SessionStart effect in the open item of N3, add SessionStart to the merge test.
