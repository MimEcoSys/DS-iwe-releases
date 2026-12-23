"""Column «проверено на агентах» for a release and the list of rows without a full mark (WP-529 Д-35).

Format agreed by letters WP-529 → WP-592 (14.12.2026) and WP-592 → WP-529 (16.12.2026):

- a row is one record of the template's CHANGELOG, linked by its pull request number; the number is
  expected at the start of the record, «(#NNNN)», and is taken from anywhere in it with a warning
  until that rule is in force;
- marks come from agents/parity.yaml, written by WP-592 only; every mark names the release
  candidate (tag or commit) it was checked on; a mark for another candidate is kept and warned about,
  never dropped;
- each agent (claude, codex, kimi) has its own state from a closed set: «проверено» needs evidence of
  a run by that very agent, «частично» needs the reason (which scenarios did not pass), «не нужно»
  needs the reason «не меняет слой агентов», «нет» means not checked yet;
- the rows are the records of the release's composition: the keys of «Состав: что взято» in the
  release's decisions.md, or, while it is empty, every «Unreleased» record (pilot, 09.12.2026: all that
  passes the check on the candidate goes into the release);
- the output releases/<X>.N/<N>/agents-unmarked.md lists the whole column and, separately, the rows
  WP-592 still has to mark (any agent missing or «нет»).

Usage: python3 tools/agents_parity.py --repo . --release 0.44 --changelog <template CHANGELOG.md>
       --candidate <tag or commit the page is built for> [--check]
--check rebuilds in memory and fails when the committed page differs. Exit 1 on a format error.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
from changelog import changelog_sections  # noqa: E402

AGENTS = ("claude", "codex", "kimi")
STATES = ("проверено", "частично", "нет", "не нужно")
NOT_NEEDED_REASON = "не меняет слой агентов"
LEADING_PR = re.compile(r"^\(#(\d+)\)")
ANY_PR = re.compile(r"#(\d+)\b")
KEY = re.compile(r"\bU-[0-9a-f]{6}\b")
TAKEN_ROW = "Состав: что взято"


class FormatError(Exception):
    """agents/parity.yaml breaks the agreed format."""


def pr_of(record: dict, warnings: list[str]) -> int | None:
    """The pull request number of a CHANGELOG record: leading «(#N)», otherwise the first «#N» with a warning."""
    leading = LEADING_PR.match(record["text"])
    if leading:
        return int(leading.group(1))
    anywhere = ANY_PR.search(record["text"])
    if anywhere:
        warnings.append(f"{record['key']}: номер запроса #{anywhere.group(1)} не в начале записи")
        return int(anywhere.group(1))
    warnings.append(f"{record['key']}: в записи нет номера запроса, отметку к ней не привязать")
    return None


def check_agent_mark(pr: int, agent: str, mark) -> dict:
    if not isinstance(mark, dict) or mark.get("state") not in STATES:
        raise FormatError(f"#{pr} {agent}: state must be one of {STATES}, got {mark!r}")
    state = mark["state"]
    if state == "проверено" and not str(mark.get("evidence") or "").strip():
        raise FormatError(f"#{pr} {agent}: «проверено» needs evidence of a run by {agent}")
    if state == "частично" and not str(mark.get("reason") or "").strip():
        raise FormatError(f"#{pr} {agent}: «частично» needs the reason (which scenarios did not pass)")
    if state == "не нужно" and NOT_NEEDED_REASON not in str(mark.get("reason") or ""):
        raise FormatError(f"#{pr} {agent}: «не нужно» is allowed only with the reason «{NOT_NEEDED_REASON}»")
    return mark


def load_marks(path: Path, known_prs: set[int]) -> dict[int, dict]:
    """agents/parity.yaml checked against the format; an absent file means no marks yet."""
    if not path.exists():
        return {}
    declared = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if declared.get("schema_version") != 1:
        raise FormatError(f"{path}: schema_version must be 1")
    marks: dict[int, dict] = {}
    for entry in declared.get("records") or []:
        pr = entry.get("pr")
        if not isinstance(pr, int):
            raise FormatError(f"record without an integer pr: {entry!r}")
        if pr in marks:
            raise FormatError(f"#{pr}: listed twice")
        if pr not in known_prs:
            raise FormatError(f"#{pr}: no CHANGELOG record names this pull request")
        if not str(entry.get("candidate") or "").strip():
            raise FormatError(f"#{pr}: candidate (tag or commit of the release candidate) is required")
        if not str(entry.get("by") or "").strip():
            raise FormatError(f"#{pr}: by (who checked) is required")
        for agent in AGENTS:
            if agent in entry:
                check_agent_mark(pr, agent, entry[agent])
        marks[pr] = entry
    return marks


def taken_keys(decisions: Path) -> set[str]:
    """Keys of «Состав: что взято» in the release's decisions.md; empty while the row is not filled."""
    if not decisions.exists():
        return set()
    for line in decisions.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == TAKEN_ROW and len(cells) > 1:
            return set(KEY.findall(cells[1]))
    return set()


def outside_label(record: dict) -> str:
    """A record key with its pull request number, when the record names one."""
    found = ANY_PR.search(record["text"])
    return f"{record['key']} (#{found.group(1)})" if found else record["key"]


def release_section(sections: dict[str, list[dict]], release: str) -> str:
    """The CHANGELOG section that holds the release's records.

    Every release has its own folder, so the release names exactly one version: «0.44» is 0.44.0,
    «0.44.1» is 0.44.1. The release branch renames «Unreleased» to that version; before the cut the
    records are still under «Unreleased».
    """
    version = release if release.count(".") == 2 else f"{release}.0"
    return version if version in sections else "Unreleased"


def agent_cell(entry: dict | None, agent: str) -> str:
    if not entry or agent not in entry:
        return "**—**"
    mark = entry[agent]
    note = mark.get("reason") or mark.get("evidence") or ""
    return mark["state"] + (f" ({note})" if note else "")


def unmarked_agents(entry: dict | None) -> list[str]:
    return [a for a in AGENTS if not entry or a not in entry or entry[a]["state"] == "нет"]


def build_page(release: str, candidate: str, records: list[dict], marks: dict[int, dict],
               composition_source: str, warnings: list[str]) -> tuple[str, int]:
    """The page text and the number of rows WP-592 still has to mark."""
    rows, todo = [], []
    for record in records:
        pr = record["pr"]
        entry = marks.get(pr) if pr is not None else None
        stale = entry is not None and str(entry["candidate"]) != candidate
        if stale:
            warnings.append(f"#{pr}: проверено на другом кандидате ({entry['candidate']})")
        missing = unmarked_agents(entry)
        pr_text = f"#{pr}" if pr is not None else "нет номера"
        cells = " | ".join(agent_cell(entry, a) for a in AGENTS)
        on = str(entry["candidate"]) + (" — **другой кандидат**" if stale else "") if entry else "—"
        rows.append(f"| {pr_text} | {record['key']} | {cells} | {on} |")
        if missing:
            todo.append(f"- {pr_text} ({record['key']}): нет отметки — {', '.join(missing)}")
    out = [
        f"# Выпуск {release}: проверено на агентах",
        "",
        "Собрано программой `tools/agents_parity.py` из журнала изменений шаблона и файла отметок "
        "РП-592 (`agents/parity.yaml`); руками не править.",
        "",
        f"Кандидат, для которого собрано: `{candidate}`. Строки: {composition_source}.",
        "Состояния: проверено (прогоном этого агента) / частично / нет / не нужно (не меняет слой агентов); "
        "**—** — отметки нет.",
        "",
        "| Запрос | Запись | Claude | Кодекс | Кими | Проверено на кандидате |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
        f"## Нужна отметка РП-592 ({len(todo)})",
        "",
        *(todo or ["Все строки состава отмечены."]),
        "",
    ]
    if warnings:
        out += ["## Предупреждения сборки", "", *[f"- {w}" for w in warnings], ""]
    return "\n".join(out), len(todo)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--release", required=True)
    ap.add_argument("--changelog", type=Path, required=True, help="template CHANGELOG.md of the candidate")
    ap.add_argument("--candidate", required=True, help="tag or commit of the candidate the page is built for")
    ap.add_argument("--check", action="store_true", help="fail when the committed page is out of date")
    args = ap.parse_args()

    sections = changelog_sections(args.changelog.read_text(encoding="utf-8"))
    warnings: list[str] = []
    section = release_section(sections, args.release)
    pool = sections.get(section, [])
    section_label = "«Ещё не выпущено»" if section == "Unreleased" else f"раздела «{section}»"
    known_prs = {int(n) for recs in sections.values() for r in recs for n in ANY_PR.findall(r["text"])}
    try:
        marks = load_marks(args.repo / layout.AGENTS_PARITY, known_prs)
    except FormatError as err:
        print(f"agents_parity: {err}", file=sys.stderr)
        return 1
    folder = args.repo / layout.release_dir(args.release)
    taken = taken_keys(folder / "decisions.md")
    if taken:
        records = [r for r in pool if r["key"] in taken]
        missing = sorted(taken - {r["key"] for r in records})
        if missing:
            # A page without these rows would pass --check and read as «all marked».
            print(f"agents_parity: {len(missing)} of {len(taken)} composition keys are not in the CHANGELOG "
                  f"section «{section}»: {', '.join(missing)}", file=sys.stderr)
            return 1
        outside = [outside_label(r) for r in pool if r["key"] not in taken]
        if outside:
            # Not an error: the release keeper decides the composition, but the page must not read as «all marked».
            warnings.append(f"в журнале {len(outside)} записей {section_label} вне состава, строк на странице "
                            f"у них нет: {', '.join(outside)}")
        composition_source = f"состав из формы решений ({len(records)} взято, записи {section_label} журнала)"
    else:
        records = pool
        composition_source = (f"состав ещё не утверждён — все записи {section_label} ({len(records)}), "
                              "по решению пилота 09.12.2026")
    if not records:
        print(f"agents_parity: the CHANGELOG section «{section}» has no records for release {args.release}",
              file=sys.stderr)
        return 1
    for record in records:
        record["pr"] = pr_of(record, warnings)
    page, todo = build_page(args.release, args.candidate, records, marks, composition_source, warnings)
    target = folder / "agents-unmarked.md"
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != page:
            print(f"agents_parity: {target} is out of date, rebuild it", file=sys.stderr)
            return 1
        return 0
    target.write_text(page, encoding="utf-8")
    for warning in warnings:
        print(f"agents_parity: {warning}", file=sys.stderr)
    print(f"agents_parity: {target} written, {todo} rows need a mark")
    return 0


if __name__ == "__main__":
    sys.exit(main())
