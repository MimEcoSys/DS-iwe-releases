# Red-team report: `wp529-043-precut-fix-c` (82e82edb vs 3b79fee1)

Scope: `scripts/archive-done-wp.sh` inbox gate, `IWE_GOVERNANCE_REPO_PATH`, `scripts/test-wp-inbox.sh`, CI step, manifest, CHANGELOG.
Method: two local clones of the worktree (head and base) plus synthetic governance repos under `review-c/fx/`; nothing real was touched. Harness scripts: `review-c/bin/a1.sh` … `a4.sh`.

## Verdict: PASS WITH FINDINGS

The gate does what is claimed: no way was found to archive a WP with a tool-written «новое» entry through `archive-done-wp.sh`, and nothing is written before the refusal. No blocker for 0.43. Three things should be fixed before or with the merge (F1, F2, F3); the rest are low.

## Gate table

| # | Claim / check | Result | Evidence |
|---|---|---|---|
| 1 | Refuses on «новое», exit 1 | holds | 12 combinations of argument spelling (`7`, `WP-7`, `WP-007`, `007`, `wp-7`, `~~WP-7~~`) x folder (`WP-7/`, `WP-007/`): all rc=1, folder stays, `/bin/bash` 3.2.57 and bash 5.3.15 |
| 2 | Refuses on hand-edited header | holds | `Новое`, trailing space, nbsp, hyphens instead of `·`, CRLF: rc=1 |
| 3 | Nothing written/removed before refusal | holds | Snapshot (content, mtime, mode of every file incl. `.git` and a `status: pending` archive stub) identical before/after; `TMPDIR` clean; stdout empty, all text on stderr |
| 4 | No bypass by env/args | holds | `IWE_ARCHIVE_ALLOW_PENDING=1`, `FORCE=1`, `IWE_WORKSPACE`, `LC_ALL=C/ru_RU`, `POSIXLY_CORRECT`, `GREP_OPTIONS=-v`, `IFS=x`, extra args `--force`, `--day-close`: all rc=1 |
| 5 | Mailbox present, `wp-inbox.sh` missing: refuses | holds | rc=1 even for an empty mailbox; also when the script is reached through a symlink (tool looked up next to the symlink, fail closed) |
| 6 | No regression without `INBOX.md` | holds | folder card, flat legacy card, no `wp-inbox.sh` at all: archived, rc=0 |
| 7 | Broken UTF-8, NUL bytes, no trailing newline, symlink to a real file, unreadable file | holds | all rc=1 |
| 8 | `IWE_GOVERNANCE_REPO_PATH` | holds | absolute, trailing `/` and `//`, relative, `.`: correct repo; empty string = default; nonexistent and `/`: "не найден", rc=1; `wp-list.py` fallback (flat card) and transfer-completeness check act on the selected repo, the `$IWE_ROOT` repo untouched |
| 9 | #954 lookup | holds | `test_issue_954_wp_number_forms.sh` 345 passed, `test_issue_954_locate.sh` 106 passed, both shells |
| 10 | `test-wp-inbox.sh` 57 ok | holds | 57 ok / 0 FAIL / rc 0 in 6 runs: 2 shells x (`IWE_TEMPLATE` unset, set, set to a nonexistent path) |
| 11 | Test fails on old code | holds | new test + old `archive-done-wp.sh`: 8 FAIL (as CHANGELOG says). Old tree: 4 FAIL without `IWE_TEMPLATE`, 2 with it (as CHANGELOG says) |
| 12 | Test asserts observable results | holds | 7 mutants of the gate all killed (gate removed; only rc 1 refuses; missing tool skipped; gate after frontmatter write; gate after stub removal; `ALLOW_PENDING` honoured; refusal text silenced) |
| 13 | CI wiring | holds on reading | step in job `validate` (ubuntu, repo-guarded), plain `bash scripts/test-wp-inbox.sh`; not executed on Linux here |
| 14 | Manifest, CHANGELOG fields | holds | `verify-manifest.sh` rc 0; `check-changelog-fields.py` "68 записей", rc 0; `shellcheck -S warning` clean; `git diff --check` clean |
| 15 | Author-source gate | FAILS as committed | see F2 |
| 16 | CHANGELOG honesty | one false statement, one placeholder | see F3 |

## Findings

### F1 (medium) — the refusal prints a command that fails for the template's default folder spelling
`create-wp.sh` names folders zero-padded (`inbox/WP-007/`). `archive-done-wp.sh` passes the bare number to `check-text --wp`, so the refusal says `wp-inbox.sh mark --wp 7 --id K …`. `wp-inbox.sh` builds `inbox/WP-$n` from the spelling it was given and does not strip or add zeros.

Reproduction (fixture `fx/rem`, card `inbox/WP-007/WP-007.md`, one «новое» entry):
- `archive-done-wp.sh 7` -> rc 1, text "Затем: wp-inbox.sh mark --wp 7 --id K"
- `wp-inbox.sh mark --wp 7 --id 1 --by x` -> "у РП-7 нет ящика входящих", rc 1
- `wp-inbox.sh count --wp 7` -> `0`, while `pending` lists `WP-007 1`
- `wp-inbox.sh add --to WP-7 …` -> "у РП-7 нет карточки … (закрыт или не заведён)", rc 1
- `wp-inbox.sh mark --wp WP-007 --id 1 --by x` -> works

The gate stays closed, so nothing is lost, but the user is told the mailbox does not exist by the very command the refusal names. The hook delegate (`wp-inbox-close-gate.sh`) prints "РП-007" for the same case, i.e. the working spelling. The root cause is older than this diff (`wp-inbox.sh` was not moved to `lib/wp-num.sh` in #954), but this diff is what routes users into it, and `test-wp-inbox.sh` only uses the unpadded `WP-7/` folder. Suggested: pass the found folder's own spelling to `--wp` (the number part of `$FOLDER_NAME`) and add a padded-folder case to section 10.

### F2 (medium, process) — author-source CI gate fails on this commit as it stands
`scripts/test-wp-inbox.sh` is listed in `.github/author-sourced-paths.txt`. `bash .github/scripts/author-source-gate.sh 3b79fee1 82e82edb` with an empty PR body -> rc 1 ("the PR changes files that have an author source: scripts/test-wp-inbox.sh"). The commit message has no `Author-Source:` trailer; the PR description must carry `Author-Source: pending #<issue>`. Related risk: until the author source is updated, the next `template-sync` run restores the author's test, which without `IWE_TEMPLATE` exits 4 in section 10 — the new CI step would turn red.

### F3 (low-medium) — CHANGELOG entry: one false statement and a placeholder
- The entry says the governance-hook check (`wp-inbox-close-gate.sh`) is "в шаблон не перенесены". It is in the template: present at base 3b79fee1, in `update-manifest.json`, called by `seed/strategy/.githooks/pre-commit` and `pre-push`, smoke test passes, and the same `[Unreleased]` section (the #1681 entry, line 279) says it "теперь есть в шаблоне". The two entries contradict each other.
- `(#PRNUM)` is still a placeholder (the only one in the file); nothing in CI catches it.
- Everything else checked in the entry is accurate (57 ok, 8 FAIL on old code, 4/2 failing checks before, 345/106, no bypass via `IWE_ARCHIVE_ALLOW_PENDING`, Day Close does not call the script).

### F4 (low) — `IWE_GOVERNANCE_REPO_PATH` = isolated copy checks only that copy's working tree
Fixture `fx/iso`: a git worktree copy without `INBOX.md`, the shared checkout has an uncommitted «новое» entry -> archived, rc 0. The mailbox is written by other sessions, so with several checkouts an entry that has not reached the copy is invisible to the gate (`wp-inbox.sh` has `--rev` for reads; the gate does not use it). Worth naming among the open items of the entry.

### F5 (low) — inputs the gate does not treat as a mailbox with new entries (all need hand edits)
Archived with rc 0:
- `INBOX.md` is a dangling symlink, a directory, or a fifo (`-f` is false, gate skipped);
- header not in the parser's shape: BOM before the first header, UTF-16 file, bare-CR line ends, `##  И-1` (two spaces), `##<TAB>И-1`, leading space, `### И-1`, lowercase `и-1`, Latin `I-1`, and `… · новое · учтено` (status hidden in the "from" field);
- entries in another file: `INBOX-2.md`, `sub/INBOX.md`;
- mailbox in a sibling folder: card in `WP-007/` plus `WP-7/INBOX.md`, or flat card `inbox/WP-7-slug.md` plus `inbox/WP-7/INBOX.md`.
None of these is producible by `wp-inbox.sh add`; they match what `wp-inbox.sh count` reports. "No bypass" is true for env and arguments; editing a header to «учтено» by hand still passes, by design.

### F6 (low) — CRLF mailbox is always refused, with a misleading reason
A fully processed mailbox with CRLF line ends -> rc 1, "заголовок правили руками". Fail closed, but a checkout with `core.autocrlf=true` can never archive a WP with a mailbox.

### F7 (info)
- The main Close path in the template (`memory/protocol-close.md`, raw `git mv inbox/WP-N archive/wp-contexts/WP-N`) does not go through this script; it is covered only by the seed hooks. The script header still says `called-by=day-close`.
- A set `IWE_GOVERNANCE_REPO_PATH` silently overrides the positional `IWE_ROOT` argument.
- No padded-folder case in `test-wp-inbox.sh` (a gate that built the mailbox path from the number instead of the found card would pass the test).

## Not tested
- Linux: Docker was down, so the CI step was not executed on Ubuntu (GNU grep, mawk, GNU coreutils); CI wiring was checked by reading only.
- The GitHub workflow itself, `update.sh` delivery to an installed workspace, Windows.
- A race between the check and `git mv` (another session appending in between).
- Real governance repositories (by instruction).
