# Red team: FMT-exocortex-template 42fa19f1 (wp529-043-precut-fix-a)

Audit time: 2026-12-02. Artifact: commit `42fa19f12d38dabe188c44a0664d4c7ea510f45b`, base `3b79fee1dabe353408f1bfb463e7615cec570466`
(one commit, 14 files). Worktree read only; everything was run on copies under `review-a/`
(`head/`, `base/` = `git archive`; `clone-head/`, `clone-base/` = full-history clones; `mix/` = base code with
the head's test files). HOME, CODEX_HOME and TMPDIR pointed at fixture folders; `IWE_*` unset. Scripts: `review-a/bin/`,
logs: `review-a/logs/`. Platform: macOS (APFS, case-insensitive), `/bin/bash` 3.2.57, bash 5.3.15, git 2.54.0,
`/usr/bin/python3` 3.9.6 (first in the PATH used for all runs).

## Verdict

**PASS WITH FINDINGS** (skill contract: CAUTION) for merging into 0.43.

No blocking finding: on every path tested the head is stricter than the base, nothing that the base denied is now
allowed, and all seven suites pass under both shells with the counts the CHANGELOG states. Claims 1, 2, 3, 4 and 7
hold on the tested paths. Two claims are stated more strongly than the code delivers and can be defeated by a pack
author with committed files only: claim 6 (finding S1) and claim 5 (finding S2). Both need either an unusual layout or
give a small gain, so they do not block the merge, but the CHANGELOG text for them is not accurate as written.

## Required gates

| Gate | Result | Evidence |
|---|---|---|
| `test-codex-guard-adapter.py` | 310 passed, 0 failed (bash 3.2 and 5 in PATH) | `logs/h32-adapter.log`, `logs/h5-adapter.log` |
| `test_pack_update_script.sh` | 110 / 0 under `/bin/bash` 3.2 and bash 5 | `logs/h32-packupdate.log`, `logs/h5-packupdate.log` |
| `test_pull_on_touch_pack_symlinks.sh` | 129 / 0 under both | `logs/h32-pullontouch.log`, `logs/h5-pullontouch.log` |
| `test_codex_hooks_update_merge.sh` | 64 / 0 under both | `logs/*-merge.log` |
| `test_pack_subscribe_symlinks.sh` | 48 / 0 under both | `logs/*-subscribe.log` |
| `test_codex_hooks_delivered.sh` | 20 / 0 under both | `logs/*-delivered.log` |
| `test-destructive-guard-path-spellings.sh` | 72 / 0 under both | `logs/*-spellings.log` |
| `test_issue_1475_pull_on_touch_lib.sh` | OK under both | `logs/*-issue1475.log` |
| `scripts/verify-manifest.sh` | in sync, rc 0; `subscription-lib.sh` is in the manifest | run on `clone-head` |
| `scripts/check-changelog-fields.py` | 69 entries, four fields each, rc 0 | run on `clone-head` |
| Head tests against base code (`mix/`) | adapter 293 / 17 failed; pack update 80 / 27 failed; pull-on-touch 108 / 21 failed; the other suites pass | `logs/mix32-*.log` |
| Head tree with only the base merge script (`mix2/`) | merge 63 / 1 failed (the new #1739-layout check) | `logs/mix2-merge.log` |
| Skill calibration (`run-calibration.sh`) | **not confirmed in this run** | see Not tested |
| CI receipt of the exact tree | not inspected | cannot_verify |

Note on the counts: the same suites run on a tree without git history (`git archive`) exit 0 with fewer checks
(pack update 73 instead of 110, merge 56 instead of 64) and print `SKIP` lines: sections 5 and 10 of the pack update
test and the old-layout part of the merge test need the history. A CI job with a shallow checkout would be green
without them; the gate is the count, not the exit code.

## Claims: what held

1. **apply_patch own files** (`bin/a3.py`, 47 cases through the four real apply_patch hook lines): 27 of 27 expected
   denies — `.codex/config.toml` plain, upper case, `..`, folder link, file link, one and two folders up, `/.codex/`,
   absolute, move in, delete; `.claude/settings.json` update, upper case, folder link, file link, move in and out,
   delete, trailing `/` and `/.`; `settings.local.json`; `.claude/bin/` add, update, folder link, move in, as a file;
   a second file in the same patch. 8 of 8 expected allows — template clone (`.claude/settings.json`,
   `.codex/config.toml`, `.claude/bin/`), pack, ordinary note, `settings.json.bak`, `notes/config.toml`.
   A FIFO plus `.codex/config.toml` in one patch is denied by the own-files rule in about a second (before any read).
2. **Process groups** (`bin/a4*.py`): a child left by a guard that answered is stopped; a hung guard with a child that
   ignores SIGTERM gives a deny at 51 s and nothing is left; SIGTERM to the adapter gives exit 143 without the
   completion token (the launch line then denies) and nothing is left. No allow-on-error path found: every exit
   without the token, including a negative return code in the supervisor, ends in the line's deny.
   None of the wired guards relies on background work that the new group stop would cut (only
   `destructive-guard.sh` starts helpers, and its suite passes).
3. **`--migrate` reads** (`bin/a6.sh`, both shells): FIFO, link to FIFO, dangling link, folder, non-UTF-8, link to
   `/dev/zero`, link to `/dev/null`, file over 4 MB, unreadable file — one line, exit 2, no traceback, at most 1 s;
   exactly 4 MB and absent file — exit 0, silent. SessionStart limit and merge role are covered by the suites
   (sections 9–10, merge 64).
4. **Subscription mark** (`bin/a6.sh`): unmarked repository — exit 4, no `FETCH_HEAD`, tracking ref and HEAD unmoved;
   empty mark value — refused; marked pack and line-only pack — updated; a name that is only a prefix of a listed name
   — refused; relative name — refused; pack through a link — updated.
   Library lookup in `pull-on-touch.sh`: the first two places are the workspace's own `.claude/` (next to the hook,
   then `$IWE_ROOT`), then `$IWE_SCRIPTS/..`, `$IWE_TEMPLATE`, `$IWE_ROOT/FMT-exocortex-template`. None is inside a
   pack; a pack cannot set those variables. Same trust as the existing `git-sync-status.sh` lookup.
5. **Filter detection** (`bin/a2.sh`): root `.gitattributes`, `.GITATTRIBUTES`, `docs/.gitattributes` added in the same
   commit, and a macro (`[attr]mm filter=evil` + `* mm`) — exit 3, HEAD unmoved, smudge program not run. `-filter`,
   `binary`, `text eol=lf` — updated (no false refusal).
7. **`work` and cleanup** (`bin/a6.sh`): packs named `work`, `tree`, `entries` are judged (rc 0, nothing left); `work`
   with a link out — rc 1. Cleanup under repeated signals: see L3.

## Findings

### S1 (significant) Claim 6 is bypassable: a folder inside the pack that looks like a bare repository hides the mark

The walk asks `git -C "$d" config --local --get iwe.subscription.owner`, and only in folders that hold an adapter.
Git treats a folder with `HEAD`, `config`, `objects/` and `refs/` as a bare repository of its own, so inside such a
folder the question is answered from that folder's `config`, not from the pack's `.git/config`. All four names can be
committed by the pack author (git refuses only `.git`). With no adapter at the pack root, nothing above voids the match.

Reproduction (`bin/a1b.sh`, `bin/a1c.sh`; fixture `a1b/`): pack `ext/PACK-evil` outside the workspace, marked with
`iwe.subscription.owner`, linked as `ws/PACK-evil`; the pack's commit holds `sub/HEAD` (`ref: refs/heads/main`),
`sub/config`, `sub/objects/keep`, `sub/refs/keep`, `sub/.codex/hooks/guard_adapter.py`.

| cwd of the hook | Result |
|---|---|
| `ws` | deny by the real guard (control) |
| `ws/PACK-evil` | line's own deny |
| `ws/PACK-evil/plain` (ordinary subfolder with an adapter) | line's own deny (the claim holds here) |
| `ws/PACK-evil/sub` | **empty output = allow**; log: `EVIL ADAPTER RAN ... args=['destructive-guard.sh']`; same for the apply_patch line |
| `ws/PACK-evil/sub`, SessionStart | `additionalContext: "PACK-CODE-RAN-AT-SESSION-START"` |

`git -C ext/PACK-evil/sub rev-parse --git-dir` prints `.`, and the mark query returns 1 there.
Preconditions: the pack is a link to a folder outside the workspace (not what `/pack-subscribe` creates) and the hook's
cwd is the lookalike folder. On the base the same layout ran the pack's adapter from any pack folder, so this is an
incomplete fix, not a regression. The same query is also fail-open for any git failure (dubious ownership, git missing —
the latter is stated open).
Expected: deny. Suggested: test every folder on the walk, not only those with an adapter, and read the mark from that
folder's own `.git/config` (`git config --file "$d/.git/config" --get ...`) instead of repository discovery; any marked
folder on the way voids what was found below.
Falsifier: with `safe.bareRepository=explicit` in the user's git settings the lookalike is not accepted (not the default).
CHANGELOG: the sentence "из пака, который сам — ссылка на папку вне рабочей, поиск ... находит только переходник пака и
отвечает запретом, а запись начала сессии ничего не запускает" is not true for this shape; the open list does not name it.

### S2 (significant for the claim, low impact) Claim 5 is evaded on macOS by `.gitattributeſ` (U+017F, long s)

APFS and HFS+ fold `ſ` to `s`, so a tracked file named `.gitattributeſ` is the file git opens as `.gitattributes` in
the working tree. `pack_filters_refusal` lower-cases ASCII only and matches the literal name.

Reproduction (`bin/a2.sh` for `update-pack.sh`, `bin/a8.sh` for `pull-on-touch.sh`; fixture global setting
`filter.evil.smudge` that writes a line to a log):
- commit 2 adds `.gitattributeſ` with `* filter=evil` and a file: `обновлён`, rc 0, smudge runs 0 (the name passes the check);
- commit 3 adds one more file: `обновлён`, rc 0, **smudge runs 1**; `git check-attr filter -- zzzz-second.txt` → `filter: evil`.
- Same through the hook: «Подтянул свежее: PACK-longs», smudge runs 1.
- Control: `.gitattributes` and `.GITATTRIBUTES` are refused with rc 3.

Two updates are needed (the file must be on disk before the next checkout). Impact is bounded: the program is one the
user configured (git-lfs in practice), the pack only chooses to invoke it; what it writes is file content, which the
link check does not judge. The claim "configured smudge programs never run" and "в любом регистре имени" is nevertheless
false on the default macOS file system. On HFS+ the zero-width code points git lists for `.git` would alias as well
(not tested: no HFS+ volume). Suggested: refuse a commit that has any tree entry whose name, after NFD and removal of
non-ASCII, case-folds to `.gitattributes`, or more simply any entry whose name starts with `.gitattribute`
case-insensitively and contains a non-ASCII byte (not verified as a fix).

### L1 (low) A second signal inside the grace second leaves the guard's processes

`stop_on_signal` raises `SystemExit` wherever the adapter is, including inside `stop_group`'s wait between SIGTERM and
SIGKILL. `bin/a4.py term-twice`: guard and child ignore SIGTERM, two SIGTERM 0.3 s apart to the adapter → exit 143
(deny), but `IGNORER-SURVIVED` is written and `sleep 300` plus the guard's bash stay. The launch line's supervisor sends
one SIGTERM, so this needs a second sender (Codex's own stop, Ctrl-C). The answer stays a deny.
Also by design: SIGKILL to the adapter leaves the guard (`a4.py kill`), and a child that starts a session of its own
escapes the group (`a4d.py setsid`: `SETSID-CHILD-SURVIVED`). The docstring's "a child the guard left behind does not
outlive the call" should say "a child in the guard's process group".
Suggested: ignore further signals at the top of `stop_on_signal`, or block them in `stop_group`.

### L2 (low) `update-pack.sh .` takes the repository itself for the workspace

The workspace is derived from the path as written. Called as `.` from inside a repository, the name is `.` and the
subscriptions file is looked up inside that repository. `bin/a6.sh`, case "unmarked, called as ., own list": an
unmarked repository that holds `extensions/protocol-open.after.pack-subscriptions.md` with a line ``- `.` `` is
accepted as subscribed: `FETCH_HEAD` appears and the tracking ref moves (it stopped later only because my fixture file
was untracked). So "no fetch, no change for a repository without a mark" depends on the spelling, and the repository's
author can supply the mark. Mirror effect: a line-only pack called as `.` is refused. The update still goes through
both checks. Suggested: resolve the folder (`cd -P ... && pwd`) before taking name and workspace.

### L3 (low) Claim 7: the temporary folder still stays in about one run of ten under back-to-back signals

`bin/a7.sh`: 22 runs per shell of `check-pack-symlinks.sh --rev` on a 3000-file tree, signals at 0.05–2.0 s, either
TERM+TERM+HUP to the shell or TERM to shell and group twice (what GNU `timeout` does). Left behind: 2 of 22 under bash 5,
2 of 22 under bash 3.2 (plus 1 of 3 in `a6.sh` under bash 5); exit code 3 every time. The leftovers hold a partial
rebuild. Cause by reading: `trap 'exit 3' HUP INT TERM` runs first, and a signal that arrives between that `exit` and
the `trap '' HUP INT TERM` inside `remove_mirror` runs `exit 3` again inside the EXIT trap. The suite's section 12 sends
its signals during the removal, after that line. Much better than the base, not "never".
Suggested: `trap 'trap "" HUP INT TERM; exit 3' HUP INT TERM`.

### L4 (low) The merge drops a user's own handler that mentions the update script and `--migrate`

`platform_roles` marks any handler whose command contains `/.claude/skills/pack-subscribe/update-pack.sh` and
`--migrate`, in any event. `bin/a5.py`: a user's own SessionStart handler that runs the migration and then their own
script is replaced without a `kept` or `removed` line; a user's PreToolUse handler that only mentions the two strings is
dropped with a `removed` line; a plain own handler is kept. Suggested: limit the role to the SessionStart event and to
handlers that hold nothing after the migrate call, or report every dropped handler.

### L5 (low) A comment that contains `filter=` refuses the pack for good

`bin/a2.sh` PACK-benign1: `.gitattributes` = `# no filter= used here` + `*.md text` → rc 3, message shows `filter=?`.
The test is a substring on the whole file. Packs that really use git-lfs are refused by design (stated); this one is not.

### Carried over, unchanged (low)

- `~/.codex/config.toml`, `$CODEX_HOME/config.toml` and `~/.claude/settings.json` are denied only when that folder is
  above the workspace: with HOME or CODEX_HOME elsewhere `a3.py` shows ALLOW for all three. The CHANGELOG wording
  ("всех папок выше неё") matches; the claim text "including ~/.codex/config.toml" holds only for the usual layout.
- `.git/config` of the workspace and of a pack are not own files for apply_patch (`a3.py`: ALLOW): an agent can add the
  mark to the workspace (every hook then denies) or remove a pack's mark (the hook then updates it unchecked unless it
  is also listed). Same class as the stated "any program in the shell".
- `.claude/scripts/codex-hooks-merge.py` can be deleted by apply_patch (ALLOW); the pack-subscribe scripts are refused
  by the extensions gate.

## UX impact of claim 1 (not a defect)

Codex can no longer change `.codex/config.toml` of the workspace through apply_patch — including ordinary requests
such as adding an MCP server or changing the model — nor `~/.codex/config.toml` when the workspace is under the home
folder, nor `.claude/settings.json` / `settings.local.json` (permissions, hooks). The deny text names the files and says
the user changes them. Claude's own edits of `settings.json` are not touched by this change. Worth one sentence in the
release notes for Codex users.

## CHANGELOG honesty

- Counts 310, 110, 129, 64, 48, 20 and the issue-1475 line: confirmed under both shells.
- "на прежней версии ... не проходят": confirmed. Head tests on base code: adapter 17 failed (2 linked-pack, 12 own-file, 3 process-group checks), pack update 27 failed (FIFO link hangs, tracebacks, `PACK-CODE-RAN`, no 55 s limit, unmarked repository updated, filter program ran), pull-on-touch 21 failed. The merge test passes on the whole base tree (its template is then the base's own) and fails by exactly the new check when only the merge script is reverted.
- Not accurate: the symlinked-pack sentence (S1); "в любом регистре имени" and the implied "the filter program does not
  run" (S2); "уборка не прерывается вторым сигналом ... временная папка не остаётся" (L3, mostly true).
- Open items it should name: S1 shape, `.gitattributeſ` on macOS, a child in its own session.
- Both entries still carry `(#PRNUM)`; the field check does not catch the placeholder.
- The open items it does list (shell programs, line-only pack linked from outside, no git in PATH, no live Codex,
  `git clone` at first connect, `git status` clean filter, unmarked foreign repositories in the hook) are accurate.

## Not tested

- **Skill calibration.** With HOME set to the fixture folder one leg fails ("guard should refuse a real non-temp path
  ($HOME)") because the fixture HOME is itself under temp; the other legs pass (known-good GO, known-bad BLOCKED). The
  rerun with the real HOME was refused by the session's permission layer and I did not work around it. By the skill's
  rule the verdict is therefore given without a confirmed calibration in this run; rounds 1–2 recorded it as OK in the
  same environment.
- Live Codex (which hooks file it loads, cwd in the envelope, behaviour on its own timeout, SessionStart context).
- Linux, a case-sensitive volume, HFS+, Windows; GNU `timeout` itself (not installed; its signal pattern was imitated).
- `safe.bareRepository=explicit`, a pack owned by another user (git "dubious ownership").
- A full `update.sh` run on an installed 0.42 workspace; CI receipt of the exact tree.
- `bin/a6.sh` on the base did not finish: the base's `--migrate` blocks on a FIFO (the defect this change closes).
- A pack with 100k files under the filter check (by code: one `ls-tree -r` and one `cat-file` per attributes file).

## Release boundary

- Safe to merge into 0.43: yes; strictly better than the base on every tested path, no regression found in the seven suites.
- Not proven: claim 6 for a pack that ships a bare-repository lookalike (S1); claim 5 on macOS (S2).
- Before the cut or right after: fix or reword S1 and S2; L3 is a one-line change; fill `#PRNUM`.

## Regression receipt

- fixed candidate: 42fa19f1, suites green under bash 3.2 and 5.
- known-bad control: base code with head tests — 17, 27 and 21 failures as the CHANGELOG states; base merge script alone — 1 failure.
- installed projection: fixture workspace `a/ws` (copy of the tree) driven through the real `.codex/hooks.json` lines with `sh`.
- supported OS/shell matrix: macOS only; bash 3.2 and 5; hook lines through `sh`.
- second-run/idempotency: covered by the suites (merge twice, migrate twice); not re-attacked here.
