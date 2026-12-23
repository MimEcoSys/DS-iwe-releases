"""agents_parity.py: column «проверено на агентах» and the rows WP-592 still has to mark (WP-529 Д-35)."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

PROGRAM = Path(__file__).parent / "agents_parity.py"
spec = importlib.util.spec_from_file_location("agents_parity", PROGRAM)
parity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parity)

CHANGELOG = """# Changelog

## [Unreleased]

### Changed

- [behavior] (#1881) Kimi Code gets memory and style
- [behavior] (#1883) Codex gets style
- [optional] Translation of the guide, merged as #1828
- [behavior] A record without any request number

## [0.43.2] - 2026-12-11

- [behavior] (#1835) old fix
"""

CHECKED = {"state": "проверено", "evidence": "run 42 by this agent"}
NOT_NEEDED = {"state": "не нужно", "reason": "не меняет слой агентов"}


def write_repo(tmp_path: Path, parity_yaml: str | None, taken: str = "") -> Path:
    repo = tmp_path / "repo"
    folder = repo / "releases" / "0.N" / "0.44"
    folder.mkdir(parents=True)
    (folder / "decisions.md").write_text(
        f"| Решение | Значение | Предложение |\n|---|---|---|\n| Состав: что взято | {taken} | |\n", encoding="utf-8")
    if parity_yaml is not None:
        (repo / "agents").mkdir()
        (repo / "agents" / "parity.yaml").write_text(parity_yaml, encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    return repo


def run(tmp_path: Path, repo: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(PROGRAM), "--repo", str(repo), "--release", "0.44",
         "--changelog", str(tmp_path / "CHANGELOG.md"), "--candidate", "v0.44.0-rc.1", *extra],
        capture_output=True, text=True, check=False)


def page(repo: Path) -> str:
    return (repo / "releases" / "0.N" / "0.44" / "agents-unmarked.md").read_text(encoding="utf-8")


def test_without_marks_every_unreleased_row_needs_a_mark(tmp_path):
    repo = write_repo(tmp_path, None)
    result = run(tmp_path, repo)
    assert result.returncode == 0, result.stderr
    text = page(repo)
    assert "состав ещё не утверждён — все записи «Ещё не выпущено» (4)" in text
    assert "## Нужна отметка РП-592 (4)" in text
    assert "- #1881 (" in text and "нет отметки — claude, codex, kimi" in text
    assert "#1835" not in text  # released records are not rows


def test_full_marks_leave_the_row_out_of_the_todo_list(tmp_path):
    marks = {"pr": 1881, "candidate": "v0.44.0-rc.1", "by": "WP-592",
             "claude": NOT_NEEDED, "codex": NOT_NEEDED, "kimi": CHECKED}
    import yaml
    repo = write_repo(tmp_path, yaml.safe_dump({"schema_version": 1, "records": [marks]}, allow_unicode=True))
    assert run(tmp_path, repo).returncode == 0
    text = page(repo)
    assert "## Нужна отметка РП-592 (3)" in text
    assert "- #1881 (" not in text
    assert "| #1881 |" in text and "проверено (run 42 by this agent)" in text


def test_nyet_counts_as_unmarked(tmp_path):
    import yaml
    marks = {"pr": 1883, "candidate": "v0.44.0-rc.1", "by": "WP-592",
             "claude": NOT_NEEDED, "codex": {"state": "нет"}, "kimi": CHECKED}
    repo = write_repo(tmp_path, yaml.safe_dump({"schema_version": 1, "records": [marks]}, allow_unicode=True))
    assert run(tmp_path, repo).returncode == 0
    assert "нет отметки — codex" in page(repo)


def test_number_not_at_the_start_is_linked_with_a_warning(tmp_path):
    repo = write_repo(tmp_path, None)
    run(tmp_path, repo)
    text = page(repo)
    assert "| #1828 |" in text
    assert "номер запроса #1828 не в начале записи" in text
    assert "в записи нет номера запроса" in text


def test_mark_for_another_candidate_is_kept_and_warned(tmp_path):
    import yaml
    marks = {"pr": 1881, "candidate": "v0.44.0-rc.0", "by": "WP-592",
             "claude": NOT_NEEDED, "codex": NOT_NEEDED, "kimi": CHECKED}
    repo = write_repo(tmp_path, yaml.safe_dump({"schema_version": 1, "records": [marks]}, allow_unicode=True))
    assert run(tmp_path, repo).returncode == 0
    text = page(repo)
    assert "v0.44.0-rc.0 — **другой кандидат**" in text
    assert "#1881: проверено на другом кандидате (v0.44.0-rc.0)" in text


def test_composition_from_decisions_limits_the_rows(tmp_path):
    sections = parity.changelog_sections(CHANGELOG)
    key = sections["Unreleased"][1]["key"]
    repo = write_repo(tmp_path, None, taken=key)
    assert run(tmp_path, repo).returncode == 0
    text = page(repo)
    assert "состав из формы решений (1 взято, записи «Ещё не выпущено» журнала)" in text
    assert "| #1883 |" in text and "| #1881 |" not in text


RELEASE_BRANCH_CHANGELOG = CHANGELOG.replace("## [Unreleased]\n", "## [Unreleased]\n\n## [0.44.0] - 2026-12-22\n", 1)


def test_a_section_heading_with_an_em_dash_is_read(tmp_path):
    # The template CHANGELOG writes «## [0.44.0] — 2026-12-22» (em dash), not a hyphen.
    key = parity.changelog_sections(CHANGELOG)["Unreleased"][1]["key"]
    repo = write_repo(tmp_path, None, taken=key)
    (tmp_path / "CHANGELOG.md").write_text(RELEASE_BRANCH_CHANGELOG.replace(" - 2026-12-22", " — 2026-12-22"),
                                           encoding="utf-8")
    result = run(tmp_path, repo)
    assert result.returncode == 0, result.stderr
    assert "записи раздела «0.44.0» журнала" in page(repo)


def test_section_records_outside_the_composition_are_named(tmp_path):
    # Records of the candidate left out of the composition get no row; the page names them instead of
    # reading as «all rows marked».
    records = parity.changelog_sections(CHANGELOG)["Unreleased"]
    repo = write_repo(tmp_path, None, taken=records[1]["key"])
    result = run(tmp_path, repo)
    assert result.returncode == 0, result.stderr
    others = [parity.outside_label(r) for r in records if r["key"] != records[1]["key"]]
    assert f"вне состава, строк на странице у них нет: {', '.join(others)}" in page(repo)


def test_on_the_release_branch_the_version_section_holds_the_rows(tmp_path):
    # The release branch renames «Unreleased» to the version: reading only «Unreleased» gave an empty,
    # all-green column on the real candidate (v0.44.0-rc.2, 23.12.2026).
    key = parity.changelog_sections(CHANGELOG)["Unreleased"][1]["key"]
    repo = write_repo(tmp_path, None, taken=key)
    (tmp_path / "CHANGELOG.md").write_text(RELEASE_BRANCH_CHANGELOG, encoding="utf-8")
    result = run(tmp_path, repo)
    assert result.returncode == 0, result.stderr
    text = page(repo)
    assert "состав из формы решений (1 взято, записи раздела «0.44.0» журнала)" in text
    assert "## Нужна отметка РП-592 (1)" in text and "- #1883 (" in text


@pytest.mark.parametrize("taken", ["U-abcdef", "{key} U-abcdef"])
def test_composition_key_missing_from_the_section_stops_the_build(tmp_path, taken):
    key = parity.changelog_sections(CHANGELOG)["Unreleased"][1]["key"]
    repo = write_repo(tmp_path, None, taken=taken.format(key=key))
    result = run(tmp_path, repo)
    assert result.returncode == 1
    assert "not in the CHANGELOG section «Unreleased»: U-abcdef" in result.stderr
    assert not (repo / "releases" / "0.N" / "0.44" / "agents-unmarked.md").exists()


def test_an_empty_section_without_composition_stops_the_build(tmp_path):
    repo = write_repo(tmp_path, None)
    (tmp_path / "CHANGELOG.md").write_text(RELEASE_BRANCH_CHANGELOG.replace(
        "## [0.44.0] - 2026-12-22\n", "## [0.44.0] - 2026-12-22\n\n## [0.43.3] - 2026-12-21\n", 1), encoding="utf-8")
    result = run(tmp_path, repo)
    assert result.returncode == 1
    assert "«0.44.0» has no records" in result.stderr


@pytest.mark.parametrize("release, section", [("0.44", "0.44.0"), ("0.44.1", "0.44.1"), ("0.45", "Unreleased"),
                                              ("0.44.2", "Unreleased")])
def test_the_release_names_exactly_one_section(release, section):
    # A released 0.44.0 left on main must not be read for 0.45 or for a patch not cut yet.
    sections = {"Unreleased": [], "0.44.1": [], "0.44.0": []}
    assert parity.release_section(sections, release) == section


@pytest.mark.parametrize("entry, message", [
    ({"pr": 1881, "by": "x", "kimi": CHECKED}, "candidate"),
    ({"pr": 1881, "candidate": "c", "kimi": CHECKED}, "by (who checked)"),
    ({"pr": 9999, "candidate": "c", "by": "x"}, "no CHANGELOG record"),
    ({"pr": 1881, "candidate": "c", "by": "x", "kimi": {"state": "проверено"}}, "needs evidence"),
    ({"pr": 1881, "candidate": "c", "by": "x", "kimi": {"state": "частично"}}, "needs the reason"),
    ({"pr": 1881, "candidate": "c", "by": "x", "kimi": {"state": "не нужно", "reason": "лень"}}, "не меняет слой агентов"),
    ({"pr": 1881, "candidate": "c", "by": "x", "kimi": {"state": "да"}}, "state must be one of"),
])
def test_format_errors_stop_the_build(tmp_path, entry, message):
    import yaml
    repo = write_repo(tmp_path, yaml.safe_dump({"schema_version": 1, "records": [entry]}, allow_unicode=True))
    result = run(tmp_path, repo)
    assert result.returncode == 1
    assert message in result.stderr
    assert not (repo / "releases" / "0.N" / "0.44" / "agents-unmarked.md").exists()


def test_duplicate_pr_is_refused(tmp_path):
    import yaml
    entry = {"pr": 1881, "candidate": "c", "by": "x"}
    repo = write_repo(tmp_path, yaml.safe_dump({"schema_version": 1, "records": [entry, entry]}))
    result = run(tmp_path, repo)
    assert result.returncode == 1 and "listed twice" in result.stderr


def test_check_mode_detects_an_outdated_page(tmp_path):
    repo = write_repo(tmp_path, None)
    assert run(tmp_path, repo).returncode == 0
    assert run(tmp_path, repo, "--check").returncode == 0
    target = repo / "releases" / "0.N" / "0.44" / "agents-unmarked.md"
    target.write_text(target.read_text(encoding="utf-8") + "edited by hand\n", encoding="utf-8")
    assert run(tmp_path, repo, "--check").returncode == 1
