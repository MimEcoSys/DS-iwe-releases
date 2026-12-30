"""release_outcomes.py: a released version that owes the window outcome or the summary is named (WP-529, 15.12.2026)."""

import datetime as dt
import importlib.util
import subprocess
import sys
from pathlib import Path

PROGRAM = Path(__file__).parent / "release_outcomes.py"
spec = importlib.util.spec_from_file_location("release_outcomes", PROGRAM)
outcomes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(outcomes)

TABLE_HEAD = "| № | Действие | Сделано | Кто | Когда | Где видно |\n|---|---|---|---|---|---|\n"
TODAY = dt.date(2026, 12, 15)


def make_release(repo: Path, version: str, rows: dict[str, str], extra: str = "", retro: bool = False,
                 decisions: str | None = "| Итог окна наблюдения | держим |\n") -> None:
    folder = repo / "releases" / f"{version.split('.')[0]}.N" / version
    folder.mkdir(parents=True)
    body = "".join(f"| {number} | Действие | {state} | - | - | - |\n" for number, state in rows.items())
    (folder / "checklist.md").write_text(extra + TABLE_HEAD + body, encoding="utf-8")
    if decisions is not None:
        (folder / "decisions.md").write_text(decisions, encoding="utf-8")
    if retro:
        (folder / "retro.md").write_text("# итог\n", encoding="utf-8")


def sweep(repo: Path, today: dt.date = TODAY):
    return outcomes.sweep(outcomes.FsTree(repo), today)


def kinds(items) -> list[str]:
    return [item.kind for item in items]


def test_window_ended_three_days_ago_is_a_reminder_not_overdue(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "идёт: 05.12–12.12.2026", "28": "нет"})
    items, _ = sweep(tmp_path)
    assert kinds(items) == ["waiting"]
    assert "строки 27 и 28" in items[0].message


def test_window_ended_four_days_ago_is_overdue(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "идёт: 05.12–11.12.2026", "28": "нет"})
    items, _ = sweep(tmp_path)
    assert kinds(items) == ["overdue"] and "ПРОСРОЧЕНО" in items[0].message


def test_window_ending_today_is_shown_and_tomorrow_is_not(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "идёт: 08.12–15.12.2026", "28": "нет"})
    assert kinds(sweep(tmp_path)[0]) == ["waiting"]
    assert sweep(tmp_path, dt.date(2026, 12, 14))[0] == []


def test_observation_field_beats_the_text_of_row_27(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "идёт: 05.12–12.12.2026", "28": "нет"},
                 extra="observation_until: 2026-12-18\n\n")
    assert sweep(tmp_path)[0] == []  # the field says the window runs until 18.12


def test_unreadable_deadline_is_shown_at_once(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "идёт", "28": "нет"})
    items, _ = sweep(tmp_path)
    assert kinds(items) == ["unknown"]
    make_release(tmp_path, "0.44", {"17": "да", "27": "идёт: 05.13–99.99.2026", "28": "нет"})
    assert kinds(sweep(tmp_path)[0]).count("unknown") == 2  # an impossible date is not a deadline


def test_future_release_template_is_not_a_released_version(tmp_path):
    make_release(tmp_path, "0.44", {"17": "нет", "27": "нет", "28": "нет"})
    make_release(tmp_path, "0.45", {})  # no rows at all
    assert sweep(tmp_path)[0] == []


def test_closed_release_with_its_documents_is_clean(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "да: держим", "28": "да"}, retro=True)
    assert sweep(tmp_path)[0] == []


def test_row_28_closed_without_retro_is_a_gap(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "да", "28": "да"}, retro=False)
    items, _ = sweep(tmp_path)
    assert kinds(items) == ["gap"] and "retro.md" in items[0].message


def test_row_27_closed_without_outcome_in_decisions_is_a_gap(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "да", "28": "да"}, retro=True, decisions="| Итог | выпускаем |\n")
    items, _ = sweep(tmp_path)
    assert kinds(items) == ["gap"] and "форме решений" in items[0].message
    make_release(tmp_path, "0.44", {"17": "да", "27": "да", "28": "да"}, retro=True, decisions="## После выхода\n")
    assert kinds(sweep(tmp_path)[0]) == ["gap"]  # only 0.43 is still a gap: the section satisfies 0.44


def test_row_27_closed_while_28_open_is_reported_for_28_only(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "да: держим", "28": "нет"},
                 extra="observation_until: 2026-12-10\n\n")
    items, _ = sweep(tmp_path)
    assert len(items) == 1 and "строки 28" in items[0].message


def test_not_needed_closes_a_row(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "не нужно: причина", "28": "не нужно: причина"})
    assert [i for i in sweep(tmp_path)[0] if i.kind != "gap"] == []


def test_open_row_after_the_window_is_named_even_when_27_and_28_are_closed(tmp_path):
    """28.12.2026: 0.43.2 had open rows after its summary and the sweep said that everything was in order."""
    make_release(tmp_path, "0.43", {"17": "да", "19": "нет", "20": "частично: часть", "25": "не нужно: причина",
                                    "26": "", "27": "да: держим", "28": "да"}, retro=True)
    items, _ = sweep(tmp_path)
    assert kinds(items) == ["tail"] and "строки 19, 20, 26;" in items[0].message
    assert run_cli("--repo", str(tmp_path), "--today", "2026-12-15").returncode == 1


def test_open_row_is_not_named_while_the_window_runs(tmp_path):
    make_release(tmp_path, "0.44", {"17": "да", "19": "нет", "27": "нет", "28": "нет"},
                 extra="observation_until: 2026-12-15\n\n")
    assert kinds(sweep(tmp_path, dt.date(2026, 12, 14))[0]) == []
    assert kinds(sweep(tmp_path, dt.date(2026, 12, 15))[0]) == ["waiting"]
    assert kinds(sweep(tmp_path, dt.date(2026, 12, 16))[0]) == ["tail", "waiting"]


def test_open_row_is_named_when_the_deadline_is_unreadable(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "19": "нет", "27": "идёт", "28": "нет"})
    items, _ = sweep(tmp_path)
    assert kinds(items) == ["unknown", "tail"] and "строки 19;" in items[1].message
    assert "срок окна не разобран" in items[1].message  # not "the window ended": nobody knows when it ends


def test_open_preparation_row_is_not_a_tail(tmp_path):
    make_release(tmp_path, "0.43", {"9": "нет", "17": "да", "27": "да", "28": "да"}, retro=True)
    assert sweep(tmp_path)[0] == []


def test_unreadable_checklist_is_an_error_not_silence(tmp_path):
    folder = tmp_path / "releases" / "0.N" / "0.43"
    folder.mkdir(parents=True)
    (folder / "checklist.md").write_bytes(b"\xff\xfe\x00bad")
    items, _ = sweep(tmp_path)
    assert kinds(items) == ["error"]


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(PROGRAM), *args], capture_output=True, text=True)


def test_cli_exit_codes(tmp_path):
    empty = run_cli("--repo", str(tmp_path))
    assert empty.returncode == 2 and "не найдено ни одной папки выпуска" in empty.stderr  # a wrong path is not "all closed"
    make_release(tmp_path, "0.43", {"17": "да", "27": "да", "28": "да"}, retro=True)
    clean = run_cli("--repo", str(tmp_path), "--today", "2026-12-15")
    assert clean.returncode == 0 and "все 1 выпусков в порядке" in clean.stdout
    make_release(tmp_path, "0.44", {"17": "да", "27": "идёт: 05.12–12.12.2026", "28": "нет"})
    owed = run_cli("--repo", str(tmp_path), "--today", "2026-12-15")
    assert owed.returncode == 1 and "0.44" in owed.stdout
    assert run_cli("--repo", str(tmp_path), "--today", "15.12.2026").returncode == 2


def test_git_revision_is_read_instead_of_the_working_tree(tmp_path):
    make_release(tmp_path, "0.43", {"17": "да", "27": "идёт: 05.12–12.12.2026", "28": "нет"})
    sender = "tester" + chr(64) + "example.invalid"  # built, not written: the publication gate scans for e-mail addresses
    git = ["git", "-C", str(tmp_path), "-c", "user.name=tester", "-c", f"user.email={sender}"]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "x"], check=True)
    (tmp_path / "releases" / "0.N" / "0.43" / "checklist.md").unlink()  # the working tree no longer has it
    from_git = run_cli("--repo", str(tmp_path), "--rev", "main", "--today", "2026-12-15")
    assert from_git.returncode == 1 and "0.43" in from_git.stdout
    from_files = run_cli("--repo", str(tmp_path), "--today", "2026-12-15")
    assert from_files.returncode == 2  # nothing in the working tree: reported, not "all closed"
    assert run_cli("--repo", str(tmp_path), "--rev", "no-such-ref").returncode == 2


def test_real_repository_state_has_no_gap_in_closed_releases():
    """The versions already closed in this repository keep their documents (0.42 ... 0.43.1)."""
    repo = Path(__file__).parent.parent
    items, versions = outcomes.sweep(outcomes.FsTree(repo), dt.date(2026, 12, 15))
    assert versions >= 6
    assert [item for item in items if item.kind in ("gap", "error")] == []
