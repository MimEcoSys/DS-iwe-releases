# Red-team report, round 2: `wp529-043-precut-fix-c` (6279f90d on top of 82e82edb, base 3b79fee1)

Scope: the fix commit `82e82edb..6279f90d` (`scripts/archive-done-wp.sh`, `scripts/wp-inbox.sh`, `scripts/test-wp-inbox.sh`, `CHANGELOG.md`, `update-manifest.json`), read against the full diff from 3b79fee1.
Method: a local clone of the worktree at 6279f90d (`review-c2/head`), mutant copies (`review-c2/mut/`), synthetic governance repos (`review-c2/fx/`). Harness: `review-c2/bin/b1.sh` (41 byte-level `check-text` cases, old vs new), `review-c2/bin/b2.sh` (archive-level cases). Nothing real was touched; no commits, pushes or PRs.

## Verdict: PASS WITH FINDINGS

F1, F3 (text), F6 (as scoped) and F7 are closed. The CR change opens no bypass for a mailbox written by the tool or converted by git; one hand-made byte shape moved from "refused" to "passes" (N2, low). No blocker for 0.43. Two things remain to do at PR time (N4: `#PRNUM`, `Author-Source` line), one behaviour is worth a sentence in the CHANGELOG (N1). Linux was again not executed.

## Round-1 findings

| R1 | Status | Evidence |
|---|---|---|
| F1 refusal names a failing `mark --wp` | closed | Folder `WP-007/` with arguments `7`, `WP-7`, `007`, `WP-007`, `wp-7`, `~~WP-7~~`: rc 1, nothing changed on disk, refusal prints `--wp 007`; `mark --wp 007` works, `count` 0, archive rc 0. Legacy `WP-7/` prints `--wp 7`. Odd spellings found through `wp-list.py` (`WP-0007/`, `WP-07/`, `WP-00000000007/`) print their own spelling and the printed command works. New test section 10b covers it (padded-folder case from F7 added). |
| F2 author-source gate | open by nature (PR time) | `author-source-gate.sh 3b79fee1 6279f90d`: empty PR body rc 1; body `Author-Source: pending #N` rc 0. Now two author-sourced files are changed (`scripts/test-wp-inbox.sh`, `scripts/wp-inbox.sh`); CHANGELOG open item (5) names both. |
| F3 CHANGELOG false statement | closed; placeholder remains | The entry now says `wp-inbox-close-gate.sh` is delivered (#1633/#1681) and describes the old behaviour as "hook refuses at commit, card already touched". `(#PRNUM)` is still there (no PR exists yet). |
| F4 isolated copy sees only its tree | declared | Open item (1) of the entry. |
| F5 hand-made shapes | declared | Open item (2) of the entry; list matches what was found. |
| F6 CRLF mailbox always refused | closed for a processed mailbox | Processed CRLF: rc 0 (synthetic and a real `core.autocrlf=true` clone: 8 CR lines, archived, clean `git mv`). CRLF «новое»: rc 1 with the right reason. CRLF hand-edited: rc 2. See N1 for what is left. |
| F7 header, env precedence, padded test | closed | Header says `called-by=manual` with the reason; `docs/scripts-catalog.md` row does not depend on it; precedence of `IWE_GOVERNANCE_REPO_PATH` is stated in the CHANGELOG; padded-folder test added. |

## Gate table

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | `test-wp-inbox.sh` | holds | 70 ok / 0 FAIL / rc 0 in 6 runs: `/bin/bash` 3.2.57 and bash 5.3.15 x (`IWE_TEMPLATE` unset, set, set to a nonexistent path) |
| 2 | `test_issue_954_wp_number_forms.sh`, `test_issue_954_locate.sh` | holds | 345 and 106 checks passed, both shells |
| 3 | `wp-inbox-close-gate-smoke.sh` | holds | 29 ok / 0 FAIL, both shells (the hook delegate uses the same `check-text`) |
| 4 | `verify-manifest.sh`, `check-changelog-fields.py` | holds | rc 0; "68 записей" rc 0; `shellcheck -S warning` clean on the three scripts; `git diff --check` clean |
| 5 | CHANGELOG numbers | holds | 70 ok; old `archive-done-wp.sh` + `wp-inbox.sh` from 3b79fee1: 17 FAIL; only `archive-done-wp.sh` from 82e82edb: 6 FAIL; only `wp-inbox.sh` from 82e82edb: 4 FAIL — all three as written |
| 6 | CR handling, tool-written and git-converted mailboxes | holds | CRLF «новое» rc 1; LF+CRLF mixed either way rc 1; CR only at EOF rc 1; `\r\r\n` rc 2 (both statuses); CR inside the status word, before or after the last `·`, `\r` + space/tab rc 2; trailing space / nbsp / VT with CRLF rc 2; broken UTF-8 in body or in the "from" field + CRLF «новое» rc 1; 500 CRLF entries with the last «новое» rc 1 |
| 7 | Locale and shell independence | holds | The 41 cases give identical codes under `LC_ALL` = unset, `C`, `POSIX`, `en_US.UTF-8`, `ru_RU.UTF-8`, `ru_RU.KOI8-R`, `en_US.ISO8859-1`, a nonexistent locale, both shells; also `POSIXLY_CORRECT=1`, `IFS=x`, `LANG`/`LC_CTYPE` mix, `COMMAND_MODE` |
| 8 | Nothing written before refusal | holds | Content+tree snapshot identical before/after every refused run in `b2.sh` |
| 9 | `--wp "$FOLDER_NAME"` for flat cards | holds | `inbox/WP-7-slug.md`, `inbox/WP-007.md`, with and without `wp-list.py`: archived rc 0, no unbound-variable error (the gate is inside `MODE == folder`) |
| 10 | `--wp "$FOLDER_NAME"` for odd names | holds | Both lookups (`wp_num_card_path`, `wp-list.py` `^WP-(\d+)$`) can only yield `WP-<digits>`, which `normalize_wp` accepts; env `FOLDER_NAME=WP-1`, `wp=1` do not leak in |
| 11 | Env against the gate, tool-written mailbox | holds | `IWE_ARCHIVE_ALLOW_PENDING=1`, `LC_ALL`, `POSIXLY_CORRECT`, `IFS`, `GREP_OPTIONS=-v`/`-c`: rc 1 (see N3 for a hand-made box) |
| 12 | CI wiring | holds on reading | step `bash scripts/test-wp-inbox.sh` in `validate-template.yml`; no PR and no CI run exist for the branch yet |

## Findings

### N1 (low-medium, declared but understated) — on a CRLF mailbox `mark` reports success, writes, and changes nothing
Fixture: `core.autocrlf=true` clone, folder `WP-007/`, one «новое» entry (also synthetic CRLF, `b2.sh` sections F and J).
- `archive-done-wp.sh 7` -> rc 1, refusal names `mark --wp 007` (correct).
- `wp-inbox.sh mark --wp 007 --id 1 --by x` -> prints «И-1 помечена «учтено»», rc 0; the header still ends in `новое\r`; a line `Учтено: x` is appended. A second run appends a second line (not idempotent). The working file is now modified, so a later `git pull` of the real fix aborts ("local changes would be overwritten").
- `count` -> 0, `pending` -> empty, while the archive gate says 1 «новое».
- archive again -> rc 1. The user cannot leave this state with the tool.

The gate stays closed, nothing is lost. CHANGELOG open item (3) says `mark` "не сможет" mark the entry; it does not say that `mark` answers "marked" with rc 0 and edits the file. Cause is the pre-existing `sub(/ · новое$/…)` and `filter_status` without CR handling; this diff makes the archive refusal the first place a CRLF user meets it. Suggested: one sentence in item (3), and in the back-port make `mark` fail when the substitution did not happen.

### N2 (low) — one hand-made shape moved from "refused" to "passes"
`## И-1 · … · новое\r## И-2 · … · учтено\r\n` (a lone CR joining a «новое» header to an «учтено» header, CRLF at the end): `check-text` rc 2 at 82e82edb, rc 0 at 6279f90d; `archive-done-wp.sh` archives it. The LF-terminated twin passed already before. Same for `… · новое · учтено\r\n` (status in the "from" field, R1 F5). Neither `wp-inbox.sh add` (its `one_line` turns CR into a space) nor git line-end conversion produces a lone CR. Covered in spirit by open item (2) ("концы строк только CR", "статус внутри поля «из»"); no action needed beyond awareness.

### N3 (low, older than this diff) — `GREP_OPTIONS=-v` plus a header-only mailbox passes on macOS
A mailbox consisting only of entry headers (no title, no body lines — hand-made) with `GREP_OPTIONS=-v` in the environment: rc 0, archived. BSD grep on macOS honours `GREP_OPTIONS`; GNU grep 3.6+ ignores it, so Ubuntu CI is not affected. A tool-written mailbox under the same variable is refused (rc 1, garbled text). Round 1's "no bypass by env" holds for tool-written mailboxes only. Hardening, if wanted: `unset GREP_OPTIONS` at the top of `wp-inbox.sh`.

### N4 (process, PR time)
- `(#PRNUM)` in the CHANGELOG entry is still a placeholder; nothing in CI catches it.
- The PR description must carry `Author-Source: pending #<issue>` (gate rc 1 without it), now for two files.

### N5 (info)
- The test does not pin "only a CR right before the line end is dropped": a mutant with `tr -d '\r'` in place of the `sed` passes all 70 checks. The difference matters only for hand-made shapes (`\r\r\n`, CR inside a word).
- In test section 10b two checks run only if the script under test contains `wp_num_card_path` (kept so the author's script can run the same test); in the template they do run (counted in the 70).
- With both `WP-007/` (clean) and `WP-7/INBOX.md` («новое») present the WP is archived — R1 F5, declared in open item (2).

## CHANGELOG honesty
Checked and true: delivery of `wp-inbox-close-gate.sh` (#1633/#1681 are in history); `memory/protocol-close.md` moves the folder with a plain `git mv`; `--wp 012` vs the former `--wp 12`; CRLF behaviour; precedence of `IWE_GOVERNANCE_REPO_PATH`; the numbers 70 / 17 / 6 / 4 / 345 / 106; rollback text; open items (1), (2), (4), (5). Understated: open item (3), see N1. Placeholder: `#PRNUM`.

## Not tested
- Linux / GNU tools: Docker is down, no GNU sed/grep/awk on this machine, no CI run for the branch. By reading: the new lines use only `LC_ALL=C sed $'s/\r$//'`, `LC_ALL=C sed $'s/$/\r/'`, `grep -q $'\r$'` — nothing BSD-specific; but `wp-inbox.sh` and its test will run on Ubuntu (GNU grep, mawk) for the first time in this PR's CI, so the first CI run is the real evidence.
- The GitHub workflow itself, `update.sh` delivery, Windows / Git Bash (where CRLF is the realistic case).
- A race between the check and `git mv`.
- Real governance repositories (by instruction).
