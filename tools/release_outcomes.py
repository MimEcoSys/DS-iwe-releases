#!/usr/bin/env python3
"""Which released versions still owe the observation-window outcome or the release summary.

Found on 15.12.2026 (WP-529): the window of 0.43.0 ended on 12.12 and nobody recorded the outcome.
The checklist was right ("window runs 05.12-12.12"), but no program read it by date, and the duty
had been copied into a hand-kept list that lost it. This program walks EVERY version folder and says,
for each released version, whether rows 27 (window outcome) and 28 (release summary) of its checklist
are closed. Once the window is over it also names every other open "after release" row (17а-26): on
28.12.2026 nine such rows of 0.43, 0.43.1 and 0.43.2 were found open while this program, reading only
rows 27 and 28, said that everything was in order. It is a report: a cut of the next release is never blocked by it (a hotfix must not wait
for a summary). The reminder itself is the deadline calendar (the outcome date is a deadline in
the WP-529 card, pilot 15.12.2026); this program is the check run before that deadline is removed
and in the Monday review of the Release Lead.

A version counts as released only when row 17 of its checklist starts with "да" (a template of a
future release has the row, but not that word). The end of the window is, in this order: the line
`observation_until: YYYY-MM-DD` of checklist.md, or the range "dd.mm-dd.mm.yyyy" in the text of row 27;
when neither is readable the version is shown at once as "deadline unknown", never silently skipped.

Usage: python3 tools/release_outcomes.py [--repo PATH] [--rev REF] [--today YYYY-MM-DD]
  --rev REF reads the files from a git revision (for example origin/main) instead of the working tree.
Exit: 0 nothing owed; 1 something is owed (printed); 2 the sweep itself failed (unreadable checklist,
no release found at all) - an empty result caused by a wrong path must never look like "all closed".
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402

# "да" or "не нужно" closes a row; "нет", "частично", "идёт", an empty cell and a missing row do not.
CLOSED_STATE = re.compile(r"^(да|не нужно)(?![\w])", re.IGNORECASE)
CHECKLIST_ROW = re.compile(r"^\|\s*(\d+[а-я]?)\s*\|")
OBSERVATION_FIELD = re.compile(r"^observation_until:\s*(\d{4})-(\d{2})-(\d{2})\s*$", re.MULTILINE)
WINDOW_RANGE = re.compile(r"\d{2}\.\d{2}(?:\.\d{4})?\s*[–-]\s*(\d{2})\.(\d{2})\.(\d{4})")
CHECKLIST_PATH = re.compile(r"^releases/\d+\.N/([^/]+)/checklist\.md$")
WINDOW_MARKERS = ("Итог окна наблюдения", "## После выхода")

# Days after the end of the window before a missing outcome is called overdue. Until then it is
# a reminder: the Release Lead may still be waiting for late reports. One constant, one place.
GRACE_DAYS = 3


class Item(NamedTuple):
    version: str
    kind: str  # waiting | overdue | unknown | gap | tail | error
    message: str


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split(".") if part.isdigit())


def release_dir(version: str) -> str:
    return f"releases/{version.split('.', 1)[0]}.N/{version}"


class FsTree:
    """The working tree of a repository."""

    def __init__(self, repo: Path) -> None:
        self.repo = repo

    def versions(self) -> list[str]:
        found = [path.parent.name for path in (self.repo / "releases").glob("*.N/*/checklist.md")]
        return sorted(found, key=version_key)

    def read(self, rel: str) -> str | None:
        try:
            return (self.repo / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return None


class GitTree:
    """A git revision of a repository (origin/main of a stale checkout, for example)."""

    def __init__(self, repo: Path, rev: str) -> None:
        self.repo = repo
        self.rev = rev

    def _git(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True)

    def versions(self) -> list[str]:
        result = self._git("ls-tree", "-r", "--name-only", self.rev, "--", "releases")
        if result.returncode != 0:
            return []
        found = [m.group(1) for line in result.stdout.splitlines() if (m := CHECKLIST_PATH.match(line))]
        return sorted(found, key=version_key)

    def read(self, rel: str) -> str | None:
        try:
            result = self._git("show", f"{self.rev}:{rel}")
        except UnicodeDecodeError:
            return None
        return result.stdout if result.returncode == 0 else None


def row_states(checklist_md: str) -> dict[str, str]:
    """Row number -> the "Сделано" cell, first occurrence wins."""
    states: dict[str, str] = {}
    for line in checklist_md.splitlines():
        line = line.strip()
        if not CHECKLIST_ROW.match(line):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) >= 3:
            states.setdefault(cells[0], cells[2])
    return states


def window_end(checklist_md: str, row27: str) -> dt.date | None:
    field = OBSERVATION_FIELD.search(checklist_md)
    candidates = [(field.group(1), field.group(2), field.group(3))] if field else []
    ranged = WINDOW_RANGE.search(row27)
    if ranged:
        candidates.append((ranged.group(3), ranged.group(2), ranged.group(1)))
    for year, month, day in candidates:
        try:
            return dt.date(int(year), int(month), int(day))
        except ValueError:
            continue
    return None


def open_tail(version: str, states: dict[str, str], when: str = "окно наблюдения кончилось") -> list[Item]:
    """Open "after release" rows other than 27 and 28. Only rows present in the checklist: an old
    checklist without a row owes nothing here (release-checklist.py --closure reports missing rows)."""
    rows = [n for n in layout.AFTER_RELEASE_ACTIONS
            if n not in ("27", "28") and n in states and not CLOSED_STATE.match(states[n])]
    if not rows:
        return []
    return [Item(version, "tail", f"выпуск {version}: {when}, но открыты строки {', '.join(rows)}; "
                                  "доделать или записать «не нужно» с причиной")]


def check_release(tree, version: str, today: dt.date) -> list[Item]:
    base = release_dir(version)
    checklist = tree.read(f"{base}/checklist.md")
    if checklist is None:
        return [Item(version, "error", f"чек-лист выпуска {version} не прочитан")]
    states = row_states(checklist)
    if not states.get("17", "").lower().startswith("да"):
        return []  # not released yet
    items: list[Item] = []
    row27, row28 = states.get("27", ""), states.get("28", "")
    open_rows = [number for number, state in (("27", row27), ("28", row28)) if not CLOSED_STATE.match(state)]

    # A row marked closed must have its document: the checklist alone proves nothing.
    if "27" not in open_rows:
        decisions = tree.read(f"{base}/decisions.md")
        if decisions is None or not any(marker in decisions for marker in WINDOW_MARKERS):
            items.append(Item(version, "gap", f"выпуск {version}: строка 27 отмечена, но в форме решений нет итога окна наблюдения"))
    if "28" not in open_rows and tree.read(f"{base}/retro.md") is None:
        items.append(Item(version, "gap", f"выпуск {version}: строка 28 отмечена, но файла итога выпуска (retro.md) нет"))

    if not open_rows:
        return items + open_tail(version, states)
    rows = " и ".join(open_rows)
    end = window_end(checklist, row27)
    if end is None:
        items.append(Item(version, "unknown", f"выпуск {version}: срок окна наблюдения не разобран (нет observation_until), открыты строки {rows}; показываю сразу"))
        return items + open_tail(version, states, "срок окна не разобран")
    days = (today - end).days
    if days < 0:
        return items  # the window still runs
    if days > 0:
        items.extend(open_tail(version, states))
    when = "кончается сегодня" if days == 0 else f"кончилось {end:%d.%m.%Y}, прошло дней: {days}"
    if days > GRACE_DAYS:
        items.append(Item(version, "overdue", f"выпуск {version}: ПРОСРОЧЕНО, окно {when}, не закрыты строки {rows} (итог окна, итог выпуска)"))
    else:
        items.append(Item(version, "waiting", f"выпуск {version}: пора записать итог, окно {when}, не закрыты строки {rows}"))
    return items


def sweep(tree, today: dt.date) -> tuple[list[Item], int]:
    versions = tree.versions()
    items: list[Item] = []
    for version in versions:
        items.extend(check_release(tree, version, today))
    return items, len(versions)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--rev", help="read files from this git revision instead of the working tree")
    parser.add_argument("--today", help="YYYY-MM-DD, default: the local date")
    args = parser.parse_args(argv)
    try:
        today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    except ValueError:
        print(f"Дата {args.today!r} не разобрана: нужен вид ГГГГ-ММ-ДД", file=sys.stderr)
        return 2
    tree = GitTree(args.repo, args.rev) if args.rev else FsTree(args.repo)
    items, versions = sweep(tree, today)
    if versions == 0:
        print(f"Итоги выпусков: не найдено ни одной папки выпуска в {args.repo}"
              f"{' (' + args.rev + ')' if args.rev else ''}; проверьте путь, это не значит «всё закрыто»", file=sys.stderr)
        return 2
    for item in items:
        print(("⚠ " if item.kind != "waiting" else "• ") + item.message)
    if any(item.kind == "error" for item in items):
        return 2
    if items:
        return 1
    print(f"Итоги выпусков: все {versions} выпусков в порядке (вышедшие закрыты, идущие окна не кончились).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
