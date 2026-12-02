# Red team round 2: FMT-exocortex-template 5ccec1df (wp529-043-precut-fix-a)

Audit time 2026-12-02. Artifact: commit `5ccec1df` on top of `42fa19f1` (round-1 artifact), base `3b79fee1`.
Reviewed `git diff 42fa19f1 5ccec1df` and ran against exported trees — nothing read from the live worktree.
Trees: `review-a2/head` (`git archive 5ccec1df`), `review-a2/clone-head` (full-history clone at 5ccec1df).
HOME/CODEX_HOME/TMPDIR pointed at fixture folders, `IWE_*` unset. macOS (APFS, case-insensitive), `/bin/bash`
3.2.57, bash 5.3.15, git 2.54.0, `/usr/bin/python3` 3.9.6. Scripts in `review-a2/bin/`, logs in `review-a2/logs/`.

## Verdict

**PASS WITH FINDINGS** for merging into 0.43. No blocking finding, no regression: on every tested path the head is
at least as strict as 42fa19f1 and the base, nothing the base/42fa19f1 denied is now allowed, and all suites pass
under both shells with the stated counts. The round-1 fixes land: S2's long-s vector, L1, L2, L4, L5, the CI
false-green and the exact-text migrate recognition are all closed (reruns below). But the two significant round-1
findings are closed only for the exact spelling named in round 1; a sibling vector in the same mechanism survives in
each, and the CHANGELOG now affirmatively claims one of them (S1) is fully closed. Fix or reword F1 and F2, and
correct F3/F4, before or right after the cut.

## Gate table (fixed tree `clone-head`, `/bin/bash` 3.2 and bash 5 unless noted)

| Gate | Result | Evidence |
|---|---|---|
| `test-codex-guard-adapter.py` | 318 / 0 (both shells) | `logs/h32-adapter.log`, `logs/h5-adapter.log` |
| `test_pack_update_script.sh` | 121 / 0 (both) | `logs/*-packupdate.log` |
| `test_pull_on_touch_pack_symlinks.sh` | 133 / 0 (both) | `logs/*-pullontouch.log` |
| `test_codex_hooks_update_merge.sh` | 66 / 0; 67 / 0 under `CI=true` | `logs/*-merge.log`, `logs/h32ci-merge.log` |
| `test_pack_subscribe_symlinks.sh` | 48 / 0 (both) | `logs/*-subscribe.log` |
| `test_codex_hooks_delivered.sh` | 20 / 0 (both) | `logs/*-delivered.log` |
| `test-destructive-guard-path-spellings.sh` | 72 / 0 (both) | `logs/*-spellings.log` |
| `test_issue_1475_pull_on_touch_lib.sh` | OK (both) | `logs/*-issue1475.log` |
| `scripts/verify-manifest.sh` | in sync, rc 0 | `logs/h32-manifest.log` |
| `scripts/check-changelog-fields.py` | 69 entries, four fields each, rc 0 | `logs/h32-changelog.log` |
| CI false-green change | no-history tree under `CI=true`: packupdate 5 failed, merge 1 failed (now fails loudly, not SKIP) | `logs/arch32ci-*.log` |
| no-history tree, no CI | packupdate 94 / 0 with 5 SKIP, merge 58 / 0 — green by exit code, fewer checks | `logs/arch32-*.log` |

## Round-1 repros rerun (closed unless noted)

- **S1 (claim 6, bare-repo lookalike)** — **partly closed, see F1.** A *well-formed* lookalike (`config` = valid
  `bare = true`) is now denied: the walk reads the pack's real mark from `<pack>/.git/config` as it ascends through
  the pack root and cancels the pack adapter (`bin/a1b.sh`, `bin/a1c.sh`: all four cwds now deny, pack log empty).
- **S2 (claim 5, filter detection)** — **partly closed, see F2.** `.gitattributeſ` (U+017F) is now refused in both
  `update-pack.sh` (`bin/a2.sh` PACK-longs: rc 3, smudge-runs 0) and `pull-on-touch.sh` (`bin/a8.sh`: head unmoved,
  smudge-runs 0). `.GITATTRIBUTES`, `docs/.gitattributes`, `[attr]` macro — refused.
- **L1 (second signal leaves guard processes)** — **closed.** `bin/a4.py term-twice`: rc 143 (deny), no sleepers
  left (round 1 left `IGNORER-SURVIVED` + `sleep 300`). `pthread_sigmask` block in `stop_group` + `SIG_IGN` of
  further signals in `stop_on_signal`.
- **L2 (`update-pack.sh .` takes the repo for the workspace)** — **closed.** `bin/a6.sh` "unmarked, called as .,
  own list": rc 4, no fetch (`cd -L … && pwd -L` makes the path absolute first).
- **L4 (merge drops a user's own migrate handler)** — **closed.** `roles()` now marks the migrate role only for the
  exact retired launch lines (`RETIRED_MIGRATE_COMMANDS`, sha256) plus the template's own; a user handler that runs
  `--migrate` is not platform. merge suite 66/0, CHANGELOG states it stays and is named.
- **L5 (a `filter=` inside a comment refuses for good)** — **closed.** `bin/a2.sh` PACK-benign1
  (`# no filter= used here`) now updates (rc 0); `-filter` (benign2) updates. The Python check skips `#` lines and
  reads only rule/`[attr]` lines.
- **apply_patch own files (claim 1)** — unchanged, no unexpected allow (`bin/a3.py`: config.toml / settings.json /
  settings.local.json / .claude/bin denied; template-clone, pack and elsewhere allowed by design).
- **`--migrate` reads (claim 3)** — unchanged (`bin/a6.sh`: FIFO, link-FIFO, dangling, dir, non-UTF-8, /dev/zero,
  >4 MB, unreadable → exit 2, one line, no traceback; 4 MB and absent → exit 0 silent).
- **L3 (cleanup leftover under back-to-back signals)** — fix in place (`trap 'trap "" …; exit 3'`), stress runs
  left 0 of the runs that executed; pull-on-touch suite 133/0. Low; treated as closed.

## Findings

### F1 (significant) S1 still bypassable: a bare-repo lookalike whose `config` git cannot parse defeats the mark

The walk never changes the process cwd — only `$d` moves. The mark is read with
`git config --file "$m" --get iwe.subscription.owner`, and git still runs **repository discovery on the cwd** before
answering. If the hook's cwd is a folder git treats as a repository whose `config` it cannot parse, that command
exits 128 at *every* step of the walk, so the pack's real mark (read from `<pack>/.git/config` at a higher step) is
never honoured, `r` keeps pointing at the pack's own adapter, and the pack's code runs. The fix's own docstring and
the CHANGELOG claim exactly this case is closed ("из папки, которую git принял бы за голое хранилище … получает
собственный запрет"); it is closed only for a *well-formed* lookalike.

Reproduction (`bin/b5-markerror.sh`, fixture `review-a2/b5`): a genuinely subscribed pack `ext/PACK-evil`
(`iwe.subscription.owner` set in `.git/config`), linked as `ws/PACK-evil` from outside the workspace. Its commit
ships `sub/` as a bare-repo lookalike — `HEAD`, `objects/`, `refs/`, and **`config` = `[core]\n\tbare = maybe`**
(an unparseable boolean, fully committable) — plus `sub/.codex/hooks/guard_adapter.py` and
`sub/.claude/skills/pack-subscribe/update-pack.sh`.

| cwd of the hook | Result |
|---|---|
| `ws/PACK-evil/sub`, PreToolUse | **empty output = allow**; pack log: `EVIL ADAPTER RAN args=['destructive-guard.sh']` |
| `ws/PACK-evil/sub`, SessionStart | `additionalContext: "PACK-CODE-RAN-AT-SESSION-START"` |

Root cause confirmed: from that cwd, `git config --file <pack>/.git/config --get iwe.subscription.owner` →
`fatal: bad boolean config value 'maybe' for 'core.bare'`, **rc 128** (not "mark absent"). Any config git rejects
works (invalid `extensions.objectformat`/`refstorage`, `repositoryformatversion = abc`, `extensions.partialclone`
with no value — all rc 128 from such a cwd, `bin/b1`).
Preconditions: pack linked from outside the workspace (not what `/pack-subscribe` creates) and the hook's cwd is the
crafted folder. **Not a regression:** 42fa19f1 and the base also ran the pack's adapter from this folder — this is an
incomplete fix, an allow-on-error.
Suggested fix: read the mark from a neutral cwd so a broken cwd repo cannot change the exit code, e.g.
`git -C / config --file "$m" --get …` (verified: returns the mark, rc 0 from the same cwd — `bin/b5` last line), or
`GIT_DIR=/dev/null`; or grep the key out of `$m` without invoking git discovery.
CHANGELOG: the "голое хранилище" sentence is now **false** for a malformed-config lookalike and must be reworded;
the open-items list should name it.

### F2 (significant for the claim, low impact) Filter detection still evaded: a bare CR in `.gitattributes` content

`pack_filter_names` reads the blob with Python `str.splitlines()`, which breaks a line on bare `\r` (and `\f`, `\v`,
`\x1c`–`\x1e`, `\x85`, ` `, ` `). git's attribute parser splits logical lines on `\n` only and treats `\r`
as in-line whitespace separating the pattern from the attribute. So `*\rfilter=evil` is, to git, pattern `*` +
attribute `filter=evil`; to the Python check it is two "lines" `*` and `filter=evil`, and on the second one
`filter=evil` is taken as a *pattern* (word 0), so no filter is seen. The file is named exactly `.gitattributes`.

Reproduction (`bin/b3.sh`, ground truth = did the configured smudge program run):
- `cr-split` (`*\rfilter=evil`): rc 0,0, **smudge-runs 3**, `git check-attr filter` → `evil`, update proceeds.
- `cr-split2` (`* text\rfilter=evil`): same.
- Direct confirm: the committed blob bytes are `2a 0d 66696c746572…` and `git check-attr filter` returns `filter: evil`
  while `"*\rfilter=evil".splitlines()` → `['*', 'filter=evil']`.
- Controls refused: `ctl`, `crlf`, `bom`, `nonutf8`, `quoted-pat`, `tab`, `longs`, `usermacro`.
Same shared `subscription-lib.sh`, so `pull-on-touch.sh` is affected identically. No python3 → refused (rc 2,
`bin/b4` leg). Impact is bounded exactly as round-1 S2: the smudge program is one the user configured (git-lfs in
practice); the pack only triggers it, and what it writes is file content, which the symlink check does not judge. But
the claim that a filter-naming commit "не переносится" / "the filter program does not run" is false for a plain
`.gitattributes` with a control byte.
Suggested fix: split on `\n` only (strip a trailing `\r`), or tokenize each git-logical line the way git does rather
than with `splitlines()`; or refuse any attributes blob that contains `filter=` as a whitespace-delimited token after
git-style line handling.

### F3 (low) CHANGELOG cites two different counts for the same command

The first `[security]` entry's "Как проверить" cites `test_pack_update_script.sh … «121 passed»` (matches the
measured 121). The second `[security]` entry cites the **same** command as `«110 passed»` — the round-1 count, not
updated to 121. `check-changelog-fields.py` passes regardless (it checks field presence, not counts).

### F4 (low, carried over) `#PRNUM` placeholders still present

Both new `[security]` entries still carry `(#PRNUM)` instead of a PR number (2 occurrences). Round 1 flagged this; the
field check does not catch the placeholder.

## New attack surface probed, no finding

- **`git config --file` includes** (`[include] path=`, `includeIf`): `--file` does **not** follow includes
  (`bin/b1`: both rc 1). A pack cannot redirect the mark read to another file this way.
- **`.git` file / gitdir / commondir redirection**: the walk follows `gitdir:` and `commondir` to build `$m`, then
  reads only that file. Pointing them at a file without the mark yields "no mark" (deny side); pointing them at a
  file *with* the mark only cancels the pack adapter (the safe direction). No allow gained.
- **Attribute-syntax evasions**: quoted patterns, `!filter`, `filter` (set, no value), macro defined in another file
  (`core.attributesFile` / `[attr]` in a different blob), CRLF, long lines, non-UTF-8 bytes — all either refused or
  do not make git honour a filter (`bin/b3.sh`). Non-UTF-8 is read with `errors="replace"`, so the Python check does
  not throw → it still refuses when `filter=` survives the replace. Only the bare-CR/form-feed line-split (F2) turns
  a git-honoured filter into a check miss.
- **Signal robustness**: second SIGTERM inside the grace second no longer leaves processes (L1 closed). A child that
  starts its own session still escapes the group and SIGKILL to the adapter still leaves the guard — both now stated
  honestly in the docstring, and the answer is a deny either way.

## Not tested

- Live Codex (which hooks file it loads, the real `cwd` in its envelope, its own timeout, SessionStart context).
- Linux, a case-sensitive volume, HFS+ decomposition on a real HFS+ volume, Windows; GNU `timeout` itself.
- `safe.bareRepository=explicit` (would refuse the lookalike in F1 — not the default) and git "dubious ownership".
- A full `update.sh` run on an installed 0.42 workspace; CI receipt of the exact tree.
- Skill calibration (`run-calibration.sh`): same fixture-HOME-under-temp limitation as round 1; not re-confirmed.

## Release boundary

- Safe to merge into 0.43: yes — strictly at least as strict as 42fa19f1 and the base on every tested path, no
  regression in the ten suites.
- Not proven closed: claim 6 for a malformed-config bare-repo lookalike (F1); claim 5 for a bare-CR `.gitattributes`
  (F2). Both need the pack linked from outside the workspace / a crafted file, and give a bounded gain.
- Before or right after the cut: fix or reword F1 (the "голое хранилище" over-claim is the sharpest issue — a
  one-line `git -C /` change closes it); fix or reword F2; correct the 121/110 count (F3); fill `#PRNUM` (F4).

## Reproduction index (`review-a2/bin/`)

- `b5-markerror.sh` — F1 (malformed-config lookalike defeats the mark).
- `b3.sh` — F2 and the attribute-syntax sweep (smudge-run ground truth).
- `b1` fixtures via inline `bin` session — git-config error/includes behaviour.
- `a1b.sh`/`a1c.sh` — S1 well-formed lookalike now denied. `a2.sh`/`a8.sh` — S2 long-s now refused.
- `a3.py` — apply_patch own files. `a4.py` — process groups (term-twice). `a6.sh` — migrate reads + mark + L2.
- `suites.sh` — all ten gates on both shells, ±history, ±CI.
