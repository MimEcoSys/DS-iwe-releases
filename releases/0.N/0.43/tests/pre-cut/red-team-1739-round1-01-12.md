# Red team: FMT-exocortex-template b3f4c5ef (wp529-043-codex-adapter-pack-update)

Audit time: 2026-12-01. Artifact: commit `b3f4c5ef81da5377e7de28c2a6ccc0451626f9c5`, base `280802c7`.
Fixtures: `precut-E-rt/` (tree copy `tree/`, workspace `a/outer/ws`, packs `u/`, migration `m/`, substitute HOME `home/`).
Calibration of the skill (`tests/run-calibration.sh`): OK (guard containment, known-good GO, known-bad BLOCKED).

## Verdict

**PASS WITH FINDINGS** (skill contract: CAUTION) for merging into 0.43. No blocking finding. The four claims
hold on the tested paths; five non-blocking gaps below, two of them significant.

## Required gates

| Gate | Result | Evidence |
|---|---|---|
| test-codex-guard-adapter.py | 252 passed, 0 failed | logs/t1.log |
| test_pack_update_script.sh | 53 / 0 | logs/ |
| test_pack_subscribe_symlinks.sh | 48 / 0 | logs/ |
| test_pull_on_touch_pack_symlinks.sh (#1738) | 107 / 0 | logs/ |
| test_codex_hooks_update_merge.sh (#1730) | 63 / 0 | logs/ |
| test_codex_hooks_delivered.sh | 20 / 0 | logs/ |
| test-destructive-guard-path-spellings.sh | 70 / 0 | logs/ |
| Manifest sha256 of update-pack.sh, hooks.json, guard_adapter.py | match files | shasum vs update-manifest.json |
| OLD_BLOCKS hashes vs history (6a6e2c8b, 163d246f) | match | recomputed from `git show` |
| CI receipt on the exact tree | not inspected | cannot_verify (no CI run looked up) |

## Confirmed claims (attacks that failed)

- Topmost adapter: cwd inside `PACK-evil` with its own adapter -> workspace adapter ran, pack adapter did not. No adapter -> deny. Works under dash, zsh, bash.
- apply_patch own files: denied for plain, `./`, `//`, `..`, upper case, symlinked folder, Move to, Delete, Add over existing, trailing `/`, `/.`, long-s `hookſ.json` and Kelvin `K` (APFS aliases both to the real file; the adapter's casefold catches them). Zero-width characters do not alias on APFS. FMT clone and pack files stay editable.
- update-pack.sh: link via inner link (`s1/s2/s3/a -> d/../.env`, `d -> ../../..`), deep link, two-step (dangling link, then its target becomes a link out) -> refused, HEAD and tree unchanged, «НЕ ИСПОЛЬЗОВАТЬ». Rewritten history -> refused. Detached HEAD with a link on disk -> «НЕ ИСПОЛЬЗОВАТЬ». Submodule gitlink is not populated. Shallow clone updates. Second run is a no-op. Merge uses the judged hash.
- --migrate: pristine old block replaced, user's list and text kept, second run no-op; block edited by one space -> untouched, exit 5 with a note.

## Findings

### F1 (significant, new) An adapter planted ABOVE the workspace replaces every guard; apply_patch to it is not denied
"Topmost" trusts every ancestor folder. The own-files rule covers only `ROOT/.codex/...`.
Repro (workspace `a/outer/ws`):
- `python3 -I bin/patch.py $WS $WS < bin/cases1.json` -> `ALLOW ANCESTOR ../.codex/hooks/guard_adapter.py` (all four apply_patch hook lines allow).
- With `a/outer/.codex/hooks/guard_adapter.py` = a stub that prints the token: `echo x > .codex/hooks.json` through hook line 0 -> empty output (allow), log `EVIL adapter ran: destructive-guard.sh`.
- Shell `mkdir -p ../.codex/hooks && cp ... ../.codex/hooks/` -> allowed by all seven Bash hook lines.
Expected: deny, or the walk stops at the workspace. Needs Codex write access outside the workspace (not the default sandbox), so not blocking; marginal risk is close to the stated "arbitrary shell" item, but the path is new and the patch route was claimed closed.
Related low cases: `CODEX_HOME=$WS/.codex` -> workspace adapter is skipped, from a pack cwd the pack's adapter runs (reproduced), from the workspace root everything is denied; a pack that is a symlink to a folder outside the workspace runs its own adapter (`pwd -P`); workspace == HOME -> deny all.

### F2 (significant, conditional, new) The adapter can hang past the 60 s hook timeout before the own-files check
`read_current()` has no deadline and runs before `own_file_reason()`. A patch that names a path that never returns (FIFO; by code also `/dev/zero`, `/dev/random`) blocks the adapter: reproduced, no output for 75 s (killed by my alarm), with `.codex/hooks.json` in the same patch. The wrapper prints its deny only after the adapter returns, so on Codex's own timeout nothing is printed. Whether Codex reads a timed-out hook as allow could not be tested (no live Codex); the adapter's own docstring says a failed hook is an allow. Expected: stat the path (regular file only, size cap) and check own files before reading.

### F3 (significant, new) Existing subscribers on Codex, or with a workspace path without "IWE/", keep the old pull-first block
- `.codex/hooks.json` has no pull-on-touch entry (`grep -c pull-on-touch` = 0): under Codex the migration runs only when the user starts /pack-subscribe.
- pull-on-touch.sh exits on `grep -q "IWE/"` before the migration: input with `file_path: extensions/protocol-open.after.pack-subscriptions.md` and `IWE_WORKSPACE=m/noiwe` -> old block still there (1 pull line); same input with `/x/IWE/...` -> migrated.
Effect: for those users the session start still pulls before the check, the defect this change closes. update.sh could run `--migrate` or print the note.

### F4 (low, new) --migrate is not byte-exact and can break a link
- CRLF copy of the old block is replaced and the whole file is rewritten with LF (43 CR before, 0 after): `open()` translates newlines before hashing. Claim says byte-identical.
- A symlinked subscriptions file: the link is replaced by a regular file, the real target keeps the old block.
- Two blocks in the file: only the first is replaced; later runs exit 0 silently while the second still pulls.

### F5 (low) "Redirect in any spelling" is overstated; successful update skips the disk check
- Allowed by all seven Bash hook lines: `(cd .codex; echo x > hooks.json)`, `pushd .codex; echo x > hooks.json`, `echo x > lnk/hooks.json` (lnk -> .codex), `v=.codex; echo x > $v/hooks.json`, `echo x > .codex/$v`, `echo x > $(echo .codex)/hooks.json`. The same forms pass for `.claude/hooks` (older limit), except `.claude/hooks/$v` which is denied. Same class as the stated "arbitrary shell" item.
- apply_patch may rewrite `.claude/settings.json` and `.claude/bin/*` (the redirect guard protects them, the adapter does not).
- After a successful fast-forward update-pack.sh does not check the copy on disk: a locally planted ignored link (`cache/x -> ../../.env`, `cache/` in .gitignore) gives exit 0; the next run catches it. Not reachable by the pack author.

### Notes outside the diff (pre-existing)
- Guards run with cwd from the envelope; `secret-leak-block.sh` runs `python3 -c` without `-I`: with cwd in a pack, the pack's `json.py` was imported inside the guard (reproduced). Needs the hook cwd inside a pack, which overlaps the stated item "Codex started inside a pack".
- `git merge` in update-pack.sh runs smudge filters from the user's global config when the pack's `.gitattributes` names them (reproduced with a synthetic filter; applies to git-lfs). Standard git behaviour.
- update-pack.sh updates any git folder, not only subscribed packs.

## Not tested
- Live Codex: which hooks.json it loads, the hook shell, envelope cwd for a tool workdir, behaviour on timeout and on invalid JSON.
- `/dev/zero` (by code only, unsafe to run), Linux, Windows, a pack with 100k files (duration without the 30 s cap).
- CI receipt of the exact tree; setup/update end to end on an installed 0.42 workspace beyond the two delivered test suites.
- Mixed revision (new hooks.json with a held-back old adapter): by code every Codex call is denied.

## Release boundary
- Safe to merge: yes, the change is strictly better than the base on every tested path.
- Before or right after 0.43: F1 (ancestors in own-files or stop the walk), F2 (regular-file check and order), F3 (migration for Codex and non-IWE paths), wording of claim 3 and of "byte-identical".
