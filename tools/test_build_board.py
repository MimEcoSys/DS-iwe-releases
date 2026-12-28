"""Tests for the author <-> template block of build_board.py (WP-529 F259)."""
import hashlib
import importlib.util
import sys
from pathlib import Path

import pytest
import yaml

spec = importlib.util.spec_from_file_location("build_board", Path(__file__).parent / "build_board.py")
board = importlib.util.module_from_spec(spec)
sys.modules["build_board"] = board
spec.loader.exec_module(board)

BY_CODE = {"Ц34-10": {"code": "Ц34-10"}}
FMT_SHA = "1a4b9afc47d5a186a875fe3c9ac1a45aace059cb"


def measurement(tmp_path, **overrides):
    doc = {
        "schema_version": 1,
        "measured_at": "2026-11-06T08:34:19Z",
        "template_commit": FMT_SHA,
        "duration_s": 146,
        "complete": True,
        "incomplete_reasons": [],
        "files": [
            {"path": "CLAUDE.md", "category": "template_has_foreign_edits"},
            {"path": "memory/protocol-close.md", "category": "would_update"},
            {"path": "memory/protocol-open.md", "category": "accepted_base_unproven"},
        ],
        **overrides,
    }
    path = tmp_path / "author-ahead.yaml"
    path.write_text(yaml.safe_dump(doc, allow_unicode=True))
    return path


def lines_for(aa, fmt_sha=FMT_SHA):
    return "\n".join(board.author_ahead_lines(aa, fmt_sha))


def test_missing_measurement_is_reported_not_faked(tmp_path):
    aa = board.load_author_ahead(tmp_path / "author-ahead.yaml")
    assert aa == {"present": False, "files": []}
    assert "не приложен" in lines_for(aa)


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"schema_version": 2}, "schema_version"),
        ({"complete": "yes"}, "complete"),
        ({"files": [{"path": "a", "category": "weird"}]}, "unknown category"),
        ({"files": ["a"]}, "needs a path"),
        ({"files": [{"path": "a|b", "category": "would_update"}]}, "breaks the board table"),
        ({"files": [{"path": "a", "category": "would_update"}] * 2}, "twice"),
        ({"complete": False, "incomplete_reasons": []}, "incomplete_reasons"),
        ({"complete": True, "incomplete_reasons": ["x"]}, "no incomplete_reasons"),
        ({"template_commit": None}, "template_commit"),
    ],
)
def test_broken_measurement_stops_the_build(tmp_path, overrides, message):
    with pytest.raises(SystemExit, match=message):
        board.load_author_ahead(measurement(tmp_path, **overrides))


def test_measurement_without_required_field_stops_the_build(tmp_path):
    path = measurement(tmp_path)
    doc = yaml.safe_load(path.read_text())
    del doc["duration_s"]
    path.write_text(yaml.safe_dump(doc))
    with pytest.raises(SystemExit, match="duration_s"):
        board.load_author_ahead(path)


def test_each_file_shown_once_in_its_group(tmp_path):
    aa = board.load_author_ahead(measurement(tmp_path))
    board.apply_file_links(aa, {"CLAUDE.md": {"result": ["Ц34-10"]}}, BY_CODE)
    text = lines_for(aa)
    assert board.count_measured_rows(text) == 3
    assert "### Уйдёт в шаблон при синхронизации: 1" in text
    assert "### Расходится с шаблоном — сверить вручную: 1" in text
    assert "### Не доказано — нужна проверка Разработчика: 1" in text
    assert "| `CLAUDE.md` | в шаблоне есть свои правки; нужна сверка версий | Ц34-10 |" in text
    assert "| `memory/protocol-close.md` | синхронизация перенесёт версию Разработчика в шаблон | не привязано |" in text
    assert "другой версии шаблона" not in text


def test_measurement_against_other_template_commit_is_flagged(tmp_path):
    aa = board.load_author_ahead(measurement(tmp_path))
    board.apply_file_links(aa, {}, BY_CODE)
    assert "другой версии шаблона, чем табло (ffffffffff)" in lines_for(aa, "f" * 40)


def test_incomplete_measurement_shows_reasons_not_files(tmp_path):
    aa = board.load_author_ahead(measurement(tmp_path, complete=False, incomplete_reasons=["тайм-аут 900 с"]))
    board.apply_file_links(aa, {}, BY_CODE)
    text = lines_for(aa)
    assert "Замер неполный" in text and "тайм-аут 900 с" in text
    assert board.count_measured_rows(text) == 0


def test_count_measured_rows_ignores_other_tables():
    page = "## На обкатке\n\n| S-1 | x |\n" + board.AUTHOR_AHEAD_HEADING + "\n\n### A: 1\n\n| `a.md` | x | y |\n\n## Дальше\n\n| `b.md` | z |\n"
    assert board.count_measured_rows(page) == 1
    assert board.count_measured_rows("## другое\n| `a.md` |\n") == 0


def test_every_declared_file_link_is_validated(tmp_path):
    aa = board.load_author_ahead(measurement(tmp_path))
    with pytest.raises(SystemExit, match="Ц99-01"):
        board.apply_file_links(aa, {"deleted.md": {"result": ["Ц99-01"]}}, BY_CODE)


def test_empty_files_section_is_allowed(tmp_path):
    aa = board.load_author_ahead(measurement(tmp_path))
    assert board.apply_file_links(aa, None, BY_CODE) == []
    assert all(f["link"] == {} for f in aa["files"])


def test_links_to_files_missing_from_complete_measurement_are_reported(tmp_path):
    aa = board.load_author_ahead(measurement(tmp_path))
    stale = board.apply_file_links(aa, {"old.md": {"service": "x"}, "CLAUDE.md": {"service": "y"}}, BY_CODE)
    assert stale == ["old.md"]


def test_proposed_link_is_labelled_as_proposal(tmp_path):
    aa = board.load_author_ahead(measurement(tmp_path))
    board.apply_file_links(aa, {"CLAUDE.md": {"proposed": {"goal": 34, "what": "w"}}}, BY_CODE)
    assert "| `CLAUDE.md` | в шаблоне есть свои правки; нужна сверка версий | новый результат цели 34 |" in lines_for(aa)




BOARD_FIXTURE = """Командное табло не менять.

| Стадия | Результатов |
|---|---:|
| 1. План | 5 |
| 2. В работе | 3 |
| 3. Сделано | 2 |
| 4. Отложено | 1 |
| **Всего** | **11** |
"""
PREVIOUS_NOW = "# Что сейчас\n\nпрежняя версия страницы\n"
CATALOG_FIXTURE = {
    "schema_version": 1,
    "versions": [
        {"version": "0.2", "state": "testing", "as_of": "2026-11-01", "summary": "проверка",
         "links": {"release": "releases/0.N/0.2/README.md"}},
        {"version": "0.1", "state": "released", "as_of": "2026-11-01", "summary": "первый выпуск",
         "published_tag": "v0.1.0", "historical": True, "links": {"shipped": "releases/0.N/0.1/shipped.md"}},
    ],
}


def write_catalog_fixture(repo, catalog=None):
    for relative in ("releases/0.N/0.2/README.md", "releases/0.N/0.1/shipped.md"):
        (repo / relative).parent.mkdir(parents=True, exist_ok=True)
        (repo / relative).write_text("x\n")
    (repo / "releases" / "index.yaml").write_text(yaml.safe_dump(catalog or CATALOG_FIXTURE, allow_unicode=True))
    board.release_catalog.write_outputs(repo, board.release_catalog.load_catalog(repo))


def public_fixture(tmp_path, status="в работе"):
    repo = tmp_path / "repo"
    (repo / "board").mkdir(parents=True)
    (repo / "README.md").write_text("# IWE\n\nРучная навигация и правила.\n")
    (repo / "NOW.md").write_text(PREVIOUS_NOW)
    (repo / "board" / "README.md").write_text(BOARD_FIXTURE)
    write_catalog_fixture(repo)
    snapshot = {
        "snapshot": {"collected_at": "2026-11-11"},
        "results": [{"code": "Ц77-04", "status": status, "evidence": "release evidence"}],
    }
    declared = {
        "placement": {"Ц77-04": {"place": "released-0.37-0.41.11", "version": "0.41.10", "evidence": "release evidence"}},
        "public_board": {"schema_version": 1, "entries": [
            {"code": "Ц77-04", "show": True, "title": "Увидеть изменения", "updated_at": "2026-11-14"},
        ]},
    }
    for _, page, _ in (*board.STAGES, *board.DONE_SUBSETS):
        if page:
            (repo / "board" / page).write_text("| Ц77-04 | тестовый результат |\n")
    write_public_fixture(repo, snapshot, declared)
    return repo, snapshot, declared


def write_public_fixture(repo, snapshot, declared):
    for name, value in (("snapshot.yaml", snapshot), ("developer-links.yaml", declared)):
        (repo / "board" / name).write_text(yaml.safe_dump(value, allow_unicode=True))


def run_public_cli(repo, option):
    import subprocess

    return subprocess.run(
        [sys.executable, str(Path(board.__file__)), option, "--repo", str(repo)],
        capture_output=True, text=True,
    )


def test_public_view_uses_source_state_date_and_preserves_other_files(tmp_path):
    repo, _, _ = public_fixture(tmp_path, "выпущено в 0.37–0.41.11")
    original = {p.relative_to(repo): p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    assert run_public_cli(repo, "--user-board-only").returncode == 0
    text = (repo / "NOW.md").read_text()
    assert "Состояния результатов по данным на 2026-11-11" in text
    assert "Состояния результатов по данным на 2026-11-14" not in text
    work, released = text.split("## Что вышло и доступно")
    assert "## Над чем идёт работа" in work
    assert "Доступно с 0.41.10" in released.split("## Как читать состояния")[0]
    assert "Доступно с 0.41.10" not in work
    assert "[Ц77-04](board/released-0.37-0.41.11.md)" in text
    assert text.startswith("# Что сейчас: выпуски шаблона IWE\n")
    assert "0 голосов" not in text
    assert run_public_cli(repo, "--user-board-only").returncode == 0
    assert (repo / "NOW.md").read_text() == text
    for path, content in original.items():
        if str(path) != "NOW.md":
            assert (repo / path).read_bytes() == content


def test_placement_does_not_promote_incomplete_work_to_released(tmp_path):
    repo, snapshot, declared = public_fixture(tmp_path)
    text = board.now_page_text(repo, snapshot, declared)
    released, developing = text.split("**В работе**")
    assert "Увидеть изменения" not in released
    assert "Увидеть изменения" in developing.split("**Рассматриваем**")[0]
    assert "Доступно с" not in text


def test_hiding_last_entry_removes_stale_text(tmp_path):
    repo, snapshot, declared = public_fixture(tmp_path)
    board.write_now_page(repo, board.now_page_text(repo, snapshot, declared))
    entry = declared["public_board"]["entries"][0]
    entry.update(show=False, title="PRIVATE_UNIQUE_SENTINEL")
    write_public_fixture(repo, snapshot, declared)
    assert run_public_cli(repo, "--user-board-only").returncode == 0
    text = (repo / "NOW.md").read_text()
    assert "PRIVATE_UNIQUE_SENTINEL" not in text and "Увидеть изменения" not in text
    assert "Пока нет опубликованных записей" not in text
    assert not any(f"**{group}**" in text for group in board.PUBLIC_GROUPS)
    assert run_public_cli(repo, "--check-user-board").returncode == 0


@pytest.mark.parametrize("status", ["у автора", "готово для передачи", "взято в 0.42", "неизвестно", "2.1"])
def test_ineligible_status_leaves_now_page_unchanged(tmp_path, status):
    repo, _, _ = public_fixture(tmp_path, status)
    before = (repo / "NOW.md").read_bytes()
    result = run_public_cli(repo, "--user-board-only")
    assert result.returncode != 0 and "not eligible" in result.stderr
    assert (repo / "NOW.md").read_bytes() == before


@pytest.mark.parametrize("mutation, message", [
    (lambda s, d: d["public_board"]["entries"].append(dict(d["public_board"]["entries"][0])), "duplicate public code"),
    (lambda s, d: s["results"].append(dict(s["results"][0])), "duplicate source code"),
    (lambda s, d: d["public_board"]["entries"][0].update(code="Ц99-99"), "unknown result code"),
    (lambda s, d: d["public_board"]["entries"][0].update(show="false"), "expected boolean"),
    (lambda s, d: d["public_board"]["entries"][0].update(updated_at="2026-02-30"), "invalid date"),
    (lambda s, d: d["public_board"]["entries"][0].update(updated_at="2999-01-01"), "future date"),
    (lambda s, d: d["public_board"]["entries"][0].update(owner="invented"), "unknown entry fields"),
    (lambda s, d: s["results"][0].update(mismatch="расходится"), "unresolved mismatch"),
])
def test_invalid_public_entry_is_rejected_before_writing(tmp_path, mutation, message):
    repo, snapshot, declared = public_fixture(tmp_path)
    before = (repo / "NOW.md").read_bytes()
    mutation(snapshot, declared)
    write_public_fixture(repo, snapshot, declared)
    result = run_public_cli(repo, "--user-board-only")
    assert result.returncode != 0 and message in result.stderr
    assert (repo / "NOW.md").read_bytes() == before


@pytest.mark.parametrize("field, value", [
    ("place", "author-only"), ("version", "0.42.0-rc.15"),
    ("version", "0.42.0"), ("evidence", ""), ("evidence", "another release"),
])
def test_released_claim_needs_consistent_stable_evidence(tmp_path, field, value):
    repo, snapshot, declared = public_fixture(tmp_path, "выпущено в 0.37–0.41.11")
    declared["placement"]["Ц77-04"][field] = value
    with pytest.raises(SystemExit, match="public_board"):
        board.now_page_text(repo, snapshot, declared)
    assert (repo / "NOW.md").read_text() == PREVIOUS_NOW


def test_plan_requires_recorded_selection_and_pause_requires_reason(tmp_path):
    repo, snapshot, declared = public_fixture(tmp_path, "план")
    entry = declared["public_board"]["entries"][0]
    with pytest.raises(SystemExit, match="not been selected"):
        board.now_page_text(repo, snapshot, declared)
    entry.update(vote_candidate=True, selection_url="https://github.com/MimEcoSys/DS-iwe-releases/pull/1")
    assert "Отобрано для обсуждения" in board.now_page_text(repo, snapshot, declared)
    snapshot["results"][0]["status"] = "отложено"
    entry.pop("vote_candidate")
    entry.pop("selection_url")
    with pytest.raises(SystemExit, match="pause_reason"):
        board.now_page_text(repo, snapshot, declared)
    entry.update(pause_reason="Ждём проверку", pause_source_url="https://github.com/MimEcoSys/DS-iwe-releases/issues/1")
    text = board.now_page_text(repo, snapshot, declared)
    assert "Ждём проверку" in text.split("**Приостановлено**")[1]


@pytest.mark.parametrize("url", ["javascript:alert(1)", "http://github.com/x", "https://user:secret" + "@" + "github.com/x", "https://github.com/x?token=secret"])
def test_bad_decision_url_is_rejected(tmp_path, url):
    repo, snapshot, declared = public_fixture(tmp_path, "план")
    declared["public_board"]["entries"][0].update(vote_candidate=True, selection_url=url)
    with pytest.raises(SystemExit, match="public GitHub URL"):
        board.now_page_text(repo, snapshot, declared)


def test_missing_source_row_preserves_now_page(tmp_path):
    repo, _, _ = public_fixture(tmp_path)
    before = (repo / "NOW.md").read_bytes()
    (repo / "board" / "in-work.md").write_text("| Ц77-05 | другая строка |\n")
    result = run_public_cli(repo, "--user-board-only")
    assert result.returncode != 0 and "missing from source page" in result.stderr
    assert (repo / "NOW.md").read_bytes() == before


def test_read_only_check_detects_stale_view_and_text_is_escaped(tmp_path):
    repo, snapshot, declared = public_fixture(tmp_path)
    before = (repo / "NOW.md").read_bytes()
    assert run_public_cli(repo, "--check-user-board").returncode != 0
    assert (repo / "NOW.md").read_bytes() == before
    declared["public_board"]["entries"][0]["title"] = "Text | [link](bad) <script>\nnext"
    write_public_fixture(repo, snapshot, declared)
    assert run_public_cli(repo, "--user-board-only").returncode == 0
    text = (repo / "NOW.md").read_text()
    assert r"Text \| \[link\]\(bad\) &lt;script&gt; next" in text
    assert run_public_cli(repo, "--check-user-board").returncode == 0


def test_failed_atomic_replace_keeps_previous_now_page(tmp_path, monkeypatch):
    repo, snapshot, declared = public_fixture(tmp_path)
    before = (repo / "NOW.md").read_bytes()

    def fail_replace(self, target):
        raise OSError("simulated write failure")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated write failure"):
        board.write_now_page(repo, board.now_page_text(repo, snapshot, declared))
    assert (repo / "NOW.md").read_bytes() == before
    assert not list(repo.glob(".now-*"))


PUBLIC_ONLY_FILES = {
    "board/developer-links.yaml", "README.md", "NOW.md", "releases/index.yaml", "releases/INDEX.md",
    "releases/HISTORY.md", "releases/NEXT.md", "releases/catalog.json",
}


def test_full_build_updates_public_view_without_changing_team_outputs(tmp_path):
    import subprocess

    src = tmp_path / "source"
    src.mkdir()
    for name in ("sbg.md", "staging.md", "result-codes.md", "weekplan.md", "fmt-files.txt"):
        (src / name).write_text("")
    (src / "map005.md").write_text("| Библиотека методов | 49 |\n")
    (src / "fmt-sha").write_text("a" * 40 + "\n")
    (src / "changelog.md").write_text("## [Unreleased]\n")
    outputs = []
    for name in ("legacy", "public"):
        repo = tmp_path / name
        (repo / "board").mkdir(parents=True)
        for version in ("0.36", "0.41.11"):
            (repo / "releases" / "0.N" / version).mkdir(parents=True)
        declared = {key: {} for key in ("links", "staging", "placement", "released_0_41_11", "released_0_42", "files")}
        if name == "public":
            declared["public_board"] = {"schema_version": 1, "entries": []}
            (repo / "README.md").write_text("# IWE\n\nРучной текст.\n")
            write_catalog_fixture(repo)
        (repo / "board" / "developer-links.yaml").write_text(yaml.safe_dump(declared))
        result = subprocess.run(
            [sys.executable, board.__file__, "--src", str(src), "--repo", str(repo)],
            capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr
        outputs.append({
            p.relative_to(repo): p.read_bytes() for p in repo.rglob("*")
            if p.is_file() and p.relative_to(repo).as_posix() not in PUBLIC_ONLY_FILES
            and "releases/0.N" not in str(p)
        })
    assert outputs[0] == outputs[1]
    assert "public_board" not in (tmp_path / "public/board/snapshot.yaml").read_text()
    assert "Пока нет опубликованных записей" not in (tmp_path / "public/NOW.md").read_text()
    assert (tmp_path / "public/README.md").read_text() == "# IWE\n\nРучной текст.\n"
    assert run_public_cli(tmp_path / "public", "--check-user-board").returncode == 0
    assert not (tmp_path / "legacy/NOW.md").exists()


def test_invalid_later_entry_does_not_partially_publish_valid_rows(tmp_path):
    repo, snapshot, declared = public_fixture(tmp_path)
    declared["public_board"]["entries"].append({"code": "Ц99-99", "show": True})
    write_public_fixture(repo, snapshot, declared)
    before = (repo / "NOW.md").read_bytes()
    result = run_public_cli(repo, "--user-board-only")
    assert result.returncode != 0 and "unknown result code" in result.stderr
    assert (repo / "NOW.md").read_bytes() == before



def test_generation_never_touches_the_hand_written_readme(tmp_path):
    repo, _, _ = public_fixture(tmp_path)
    readme = "# IWE\r\n\r\nРучной ввод.\r\n".encode()
    (repo / "README.md").write_bytes(readme)
    assert run_public_cli(repo, "--user-board-only").returncode == 0
    assert (repo / "README.md").read_bytes() == readme
    assert (repo / "NOW.md").read_text().startswith("# Что сейчас")
    assert run_public_cli(repo, "--check-user-board").returncode == 0


@pytest.mark.parametrize("status, field, extra", [
    ("план", "selection_url", {"vote_candidate": True}),
    ("отложено", "pause_source_url", {"pause_reason": "Ждём решение"}),
])
def test_decision_link_cannot_break_table_cells(tmp_path, status, field, extra):
    repo, snapshot, declared = public_fixture(tmp_path, status)
    entry = declared["public_board"]["entries"][0]
    entry.update(extra)
    entry[field] = r"https://github.com/MimEcoSys/DS-iwe-releases/issues/1#choice|next\[link]"
    text = board.now_page_text(repo, snapshot, declared)
    row = next(line for line in text.splitlines() if line.startswith("| Увидеть изменения"))
    assert row.count("|") == 4
    assert "#choice%7Cnext%5C%5Blink%5D)" in row
    assert row.endswith("| 2026-11-14 |")


def test_only_fully_ready_and_selected_results_move_to_taken():
    results = [
        {"code": "Ц1-01", "status": "готово для передачи"},
        {"code": "Ц1-02", "status": "готово для передачи"},
        {"code": "Ц1-03", "status": "готово для передачи"},
        {"code": "Ц1-04", "status": "в работе"},
    ]
    links = [
        {"key": "U-000001", "result": ["Ц1-01", "Ц1-02", "Ц1-04"]},
        {"key": "U-000002", "result": ["Ц1-02"]},
    ]
    board.apply_taken_results(results, links, {"U-000001"})
    assert [result["status"] for result in results] == [
        "взято в 0.42", "готово для передачи", "готово для передачи", "в работе",
    ]
    assert "нет прямой связи" in results[2]["mismatch"]
    assert "mismatch" not in results[1]


def test_general_board_preserves_workflow_stages_and_covers_unselected_results():
    source_text = "\n".join(
        f"| Ц1-{i:02} | 1 | гость | результат {i} | сайт | {stage} | фича | сайт | — | нет |"
        for i, stage in enumerate(("план", "в работе", "сделано", "отложено", "в работе", "в работе", "в работе",
                                   "в работе", "сделано", "сделано", "сделано"), 1)
    )
    results = [
        {"code": "Ц1-02", "status": "в работе"},
        {"code": "Ц1-03", "status": "у автора"},
        {"code": "Ц1-05", "status": "у автора"},
        {"code": "Ц1-06", "status": "готово для передачи"},
        {"code": "Ц1-07", "status": "взято в 0.42"},
        {"code": "Ц1-09", "status": "работает вне выпуска шаблона"},
        {"code": "Ц1-10", "status": "выпущено в 0.36"},
    ]
    states = board.general_result_states(source_text, results)
    assert len(states) == 11
    assert board.board_stage_counts(states) == {"план": 1, "в работе": 6, "сделано": 3, "отложено": 1}
    assert states["Ц1-03"]["source_stage"] == "сделано"
    assert states["Ц1-03"]["stage"] == "в работе"
    assert {code for code, row in states.items() if row["stage"] == "сделано"} == {"Ц1-09", "Ц1-10", "Ц1-11"}
    groups, work_lines = board.work_detail_groups(source_text, results)
    expected = {"Ц1-02", "Ц1-03", "Ц1-05", "Ц1-06", "Ц1-07", "Ц1-08"}
    listed = [code for group in groups for code in group["codes"]]
    assert set(listed) == expected == set(work_lines)
    assert len(listed) == len(set(listed)) == 6
    assert [len(group["codes"]) for group in groups] == [2, 2, 1, 1]
    assert groups[0]["codes"] == {"Ц1-02", "Ц1-08"}
    lines = board.board_lines("2026-11-11", source_text, results, "https://github.com/example/source/blob/sha/results.md")
    text = "\n".join(lines)
    assert "| **Всего** | **11** |" in text
    assert "| 2. В работе | 6 |" in text
    assert "| 3. Сделано | 3 |" in text
    assert "| 4. Отложено | 1 |" in text
    assert "| **Итого пункт 2** | **6** |" in text
    assert "**6 = 2 + 2 + 1 + 1**" in text
    assert "Этап не уточнён" not in text
    inventory = "\n".join(board.work_detail_inventory_lines(source_text, results, "https://github.com/example/source"))
    for code in expected:
        assert inventory.count(f"[{code}]") == 1
    assert "Ц1-09" not in inventory
    for group in groups:
        assert f'(completeness.md#{group["anchor"]})' in text
        assert f'id="{group["anchor"]}"' in inventory
    with pytest.raises(SystemExit, match="duplicate result codes"):
        board.work_detail_groups(source_text + "\n" + source_text, results)
    reconciliation = "\n".join(board.result_inventory_lines(set(states), source_text, "https://github.com/example/source", results))
    assert "| 2. В работе | 5 | 6 | +1 |" in reconciliation
    assert "| 3. Сделано | 4 | 3 | -1 |" in reconciliation
    assert "«сделано» в источнике → «в работе» на табло: **1**" in reconciliation
    assert "[Ц1-03](https://github.com/example/source#L3)" in reconciliation


@pytest.mark.parametrize(("results", "error"), [
    ([{"code": "Ц1-01", "status": "в работе"}] * 2, "duplicate result codes"),
    ([{"code": "Ц1-02", "status": "в работе"}], "workflow results absent from source"),
    ([{"code": "Ц1-01", "status": "неизвестно"}], "unknown board status"),
])
def test_general_board_rejects_invalid_workflow_input(results, error):
    source_text = "| Ц1-01 | 1 | гость | результат | сайт | в работе |"
    with pytest.raises(SystemExit, match=error):
        board.general_result_states(source_text, results)


def test_stage_pages_cover_every_result_and_detect_equal_count_substitution(tmp_path):
    source = "\n".join(
        f"| Ц1-{i:02} | 1 | гость | описание {i} | сайт | {stage} | фича | сайт | — | нет |"
        for i, stage in enumerate(("план", "в работе", "сделано", "сделано", "сделано", "сделано",
                                   "сделано", "сделано", "сделано", "отложено"), 1)
    )
    results = [{"code": f"Ц1-{i:02}", "status": status, "what": "готовая заметка"}
               for i, status in enumerate(("у автора", "выпущено в 0.37–0.41.11", "готово для передачи",
                                           "взято в 0.42", "выпущено в 0.36", "работает вне выпуска шаблона"), 3)]
    states = board.general_result_states(source, results)
    expected = {
        "plan.md": {"Ц1-01"}, "in-work.md": {"Ц1-02"}, "at-developer.md": {"Ц1-03"},
        "ready.md": {"Ц1-05"}, "taken.md": {"Ц1-06"}, "done.md": {"Ц1-04", "Ц1-07", "Ц1-08", "Ц1-09"},
        "deferred.md": {"Ц1-10"}, "outside-template.md": {"Ц1-08"},
        "released-0.37-0.41.11.md": {"Ц1-04"}, "released-0.42.md": set(), "released-0.42.1.md": set(),
        "released-0.42.2.md": set(), "released-0.43.md": set(), "released-0.43.1.md": set(),
        "released-0.43.2.md": set(), "released-0.44.md": set(),
    }
    assert board.stage_page_codes(states) == expected
    (tmp_path / "board").mkdir()
    by_code = {r["code"]: r for r in results}
    for page, codes in expected.items():
        text = "\n".join([f"# Этап: {len(codes)}", *board.stage_result_lines(
            codes, states, by_code, "https://github.com/example/source", "2.1 Разрабатывается")])
        (tmp_path / "board" / page).write_text(text)
    board.check_stage_pages(tmp_path, states)
    plan = tmp_path / "board" / "plan.md"
    original = plan.read_text()
    assert "[Ц1-01](https://github.com/example/source#L1)" in original
    assert "описание 1" not in original
    for broken in (original.replace("Ц1-01", "Ц1-02"), original.replace("Этап: 1", "Этап: 2"),
                   original + "\n| Ц1-01 | дубль |"):
        plan.write_text(broken)
        with pytest.raises(SystemExit, match="plan.md"):
            board.check_stage_pages(tmp_path, states)
    assert "готовая заметка" not in "\n".join(board.stage_result_lines(
        {"Ц1-07"}, states, by_code, None, "3. Сделано"))


def test_completeness_explains_separate_units_and_code_partition():
    source = {"Ц1-01", "Ц1-02", "Ц2-01"}
    source_text = "\n".join([
        "| Ц1-01 | 1 | a | b | c | план |",
        "| Ц1-02 | 1 | a | b | c | сделано |",
        "| Ц2-01 | 2 | a | b | c | в работе |",
    ])
    result_text = "\n".join(board.result_inventory_lines(source, source_text, "https://github.com/example/blob/sha/source.md", []))
    assert (
        '<summary>1. Результаты — <a href="https://github.com/example/blob/sha/source.md">'
        '3 в исходном документе</a></summary>' in result_text
    )
    assert "**3 = 1 + 1 + 1 + 0**" in result_text
    assert "| **Всего** | **3** | **3** | **0** |" in result_text
    assert "| 4. Отложено | 0 | 0 | 0 |" in result_text
    assert "225" not in result_text

    staging = [
        {"staging_status": "testing", "link": {"proposed": {"goal": 1, "what": "A"}}},
        {"staging_status": "promoted"},
        {"staging_status": "rejected"},
    ]
    unreleased = [
        {"proposed": {"goal": 1, "what": "A"}},
        {"proposed": {"goal": 2, "what": "B"}},
    ]
    released = {"0.36": {"0.36": [{}]}, "0.41.11": {"0.41.11": [{}, {}]}, "0.42": {"0.42.0": [{}, {}, {}]},
                "0.42.1": {"0.42.1": [{}]}, "0.42.2": {"0.42.2": [{}, {}]}, "0.43": {}, "0.43.1": {},
                "0.43.2": {}, "0.44": {}}
    record_text = "\n".join(board.record_inventory_lines(staging, unreleased, released, [{"status": "взято в 0.42"}], 2))
    assert "11 = 1 + 2 + 3 + 1 + 2 + 0 + 0 + 0 + 0 + 2" in record_text
    assert "[0.42.1](../releases/0.N/0.42.1/shipped.md)" in record_text
    assert "[0.42.2](../releases/0.N/0.42.2/shipped.md)" in record_text
    assert "3 = 1 + 1 + 1" in record_text
    assert "Предложений новых результатов: 2" in record_text
    assert "1 из обкатки + 2 из невыпущенных правок − 1" in record_text

    index = "| Ц1-01 |\n| Ц1-02 |\n| Ц2-01 |\n| Ц9-01 |\n| Ц9-01 |"
    code_text = "\n".join(board.code_inventory_lines(source, index))
    assert "Уникальных кодов в указателе: **4 = 3 + 1**" in code_text
    assert "Слагаемые — коды результатов и сохранённые коды других записей" in code_text
    assert "Кодов результатов, отсутствующих в указателе: **0**" in code_text


def test_source_link_points_only_to_matching_pinned_revision(tmp_path):
    source_text = "| Ц1-01 | 1 | a | b | c | план |\n"
    source_hash = hashlib.sha256(source_text.encode()).hexdigest()
    (tmp_path / "board").mkdir()
    (tmp_path / "board" / "developer-sources.yaml").write_text(
        "inputs:\n"
        "  - name: sbg.md\n"
        "    repo: https://github.com/example/source.git\n"
        "    path: Goals-State/state-by-goals.md\n"
        f"    revision: {'a' * 40}\n"
        f"    sha256: {source_hash}\n"
        "    public: true\n"
    )
    assert board.pinned_input_url(tmp_path, "sbg.md", source_text) == (
        f"https://github.com/example/source/blob/{'a' * 40}/Goals-State/state-by-goals.md"
    )
    assert board.pinned_input_url(tmp_path, "sbg.md", source_text + "extra") is None


PRIVATE_SOURCE = "https://github.com/example/private-source"


def pinned_manifest(tmp_path, source_text, visibility_line):
    (tmp_path / "board").mkdir(exist_ok=True)
    (tmp_path / "board" / "developer-sources.yaml").write_text(
        "inputs:\n"
        "  - name: sbg.md\n"
        f"    repo: {PRIVATE_SOURCE}.git\n"
        "    path: Goals-State/state-by-goals.md\n"
        f"    revision: {'c' * 40}\n"
        f"    sha256: {hashlib.sha256(source_text.encode()).hexdigest()}\n"
        + visibility_line
    )


@pytest.mark.parametrize("visibility_line", ["    public: false\n", ""])
def test_private_or_undeclared_source_gets_no_link_on_any_generated_page(tmp_path, visibility_line):
    source_text = "\n".join(
        f"| Ц1-{i:02} | 1 | гость | результат {i} | сайт | {stage} | фича | сайт | — | нет |"
        for i, stage in enumerate(("план", "в работе", "сделано", "отложено", "в работе"), 1)
    )
    results = [{"code": "Ц1-02", "status": "в работе"}, {"code": "Ц1-05", "status": "у автора"}]
    pinned_manifest(tmp_path, source_text, visibility_line)
    source_url = board.pinned_input_url(tmp_path, "sbg.md", source_text)
    assert source_url is None
    states = board.general_result_states(source_text, results)
    by_code = {r["code"]: r for r in results}
    generated = [
        *board.board_lines("2026-11-11", source_text, results, source_url),
        *board.work_detail_inventory_lines(source_text, results, source_url),
        *board.result_inventory_lines(set(states), source_text, source_url, results),
        *board.stage_result_lines(set(states), states, by_code, source_url, "2.1 В работе"),
        *board.outside_result_rows(
            [{"code": "Ц1-03", "where": "сайт", "evidence": "—", "what": "—"}], states, source_url),
    ]
    leaked = [line for line in generated if PRIVATE_SOURCE in line]
    assert leaked == []
    text = "\n".join(generated)
    assert "«Состояние по целям»" in text and "[«Состояние по целям»]" not in text
    assert "5 в исходном документе" in text and "<a href" not in text
    assert "| Ц1-02 |" in text and "[Ц1-02]" not in text


def test_manifest_declares_visibility_of_every_repository_input():
    doc = yaml.safe_load((Path(__file__).parents[1] / "board" / "developer-sources.yaml").read_text())
    undeclared = [i["name"] for i in doc["inputs"] if "repo" in i and not isinstance(i.get("public"), bool)]
    assert undeclared == []
    private = {i["name"] for i in doc["inputs"] if i.get("public") is False}
    assert {"sbg.md", "result-codes.md", "staging.md", "weekplan.md"} <= private


def test_committed_pages_carry_no_link_to_a_private_source():
    root = Path(__file__).parents[1]
    doc = yaml.safe_load((root / "board" / "developer-sources.yaml").read_text())
    private = {i["repo"].removesuffix(".git") + "/" for i in doc["inputs"] if i.get("public") is False}
    assert private
    pages = [root / "NOW.md", *sorted((root / "board").glob("*.md"))]
    leaked = [f"{page.name}:{n}" for page in pages for n, line in enumerate(page.read_text().splitlines(), 1)
              if any(repo in line for repo in private)]
    assert leaked == []


def test_outside_result_shows_implementation_evidence_separately_from_user_channel():
    row = {
        "code": "Ц82-05",
        "where": "среда на компьютере",
        "evidence": "DS-iwe-wp-panel — отдельное расширение VS Code",
        "what": "колонки стадий рабочих продуктов",
    }
    line, = board.outside_result_rows([row])
    assert "| среда на компьютере | DS-iwe-wp-panel — отдельное расширение VS Code |" in line


def links_file(tmp_path, links=None, released_042=None, placement=None, released_043=None,
               released_044=None):
    path = tmp_path / "developer-links.yaml"
    path.write_text(yaml.safe_dump({
        "links": links or {}, "released_0_42": released_042 or {}, "released_0_43": released_043 or {},
        "released_0_44": released_044 or {}, "staging": {}, "placement": placement or {},
    }, allow_unicode=True))
    return path


def test_done_results_move_to_released_042_only_when_no_record_is_pending(tmp_path):
    results = [
        {"code": "Ц1-01", "status": "сделано, не сверено"},
        {"code": "Ц1-02", "status": "сделано, не сверено"},
        {"code": "Ц1-03", "status": "в работе"},
        {"code": "Ц1-04", "status": "план"},
    ]
    path = links_file(
        tmp_path,
        links={"U-c3": {"result": ["Ц1-02"]}},
        released_042={"U-a1": {"result": ["Ц1-01", "Ц1-02", "Ц1-03"]}, "U-b2": {"result": ["Ц1-04"]}},
    )
    board.apply_links(results, [{"key": "U-c3"}], {"0.42": {"U-a1", "U-b2"}}, [], path)
    assert [r["status"] for r in results] == ["выпущено в 0.42", "готово для передачи", "в работе", "план"]
    assert "вышла" in results[3]["mismatch"]


def test_released_042_links_must_cover_exactly_the_042_records(tmp_path):
    path = links_file(tmp_path, released_042={"U-a1": {"service": "x"}})
    with pytest.raises(SystemExit, match=r"released_0_42: missing \['U-b2'\]"):
        board.apply_links([], [], {"0.42": {"U-a1", "U-b2"}}, [], path)


def test_newer_release_than_the_last_range_stops_the_build():
    assert board.released_range("0.42.0") == "0.42"
    assert board.released_range("0.42.1") == "0.42.1"
    assert board.released_range("0.42.2") == "0.42.2"
    assert board.released_range("0.43.0") == "0.43"
    assert board.released_range("0.43.1") == "0.43.1"
    assert board.released_range("0.43.2") == "0.43.2"
    assert board.released_range("0.44.0") == "0.44"
    assert board.released_range("0.41.11") == "0.41.11"
    # A linked release takes only its own version: a fix after a newer release, or one without a row, stops.
    for missing in ("0.41.12", "0.42.3", "0.43.3", "0.44.1"):
        with pytest.raises(SystemExit, match=f"{missing} has no board range; add a row to RELEASES"):
            board.released_range(missing)


def test_record_in_0421_wins(tmp_path):
    # WP-529 F276: released_0_42 links 0.42.0 and 0.42.1 records; the latest release of a record wins.
    results = [
        {"code": "Ц1-01", "status": "сделано, не сверено"},
        {"code": "Ц1-02", "status": "сделано, не сверено"},
    ]
    path = links_file(
        tmp_path,
        released_042={"U-a1": {"result": ["Ц1-01", "Ц1-02"]}, "U-f1": {"result": ["Ц1-02"]}},
    )
    board.apply_links(results, [], {"0.42": {"U-a1"}, "0.42.1": {"U-f1"}}, [], path)
    assert [r["status"] for r in results] == ["выпущено в 0.42", "выпущено в 0.42.1"]
    assert board.public_release("Ц1-01", results[0], {}) == "0.42.0"
    assert board.public_release("Ц1-02", results[1], {}) == "0.42.1"


def test_record_in_0422_wins(tmp_path):
    # WP-529: the latest release of a record wins; a 0.42.2 record makes the result «выпущено в 0.42.2».
    results = [
        {"code": "Ц1-01", "status": "сделано, не сверено"},
        {"code": "Ц1-02", "status": "сделано, не сверено"},
        {"code": "Ц1-03", "status": "сделано, не сверено"},
    ]
    path = links_file(
        tmp_path,
        released_042={"U-a1": {"result": ["Ц1-01", "Ц1-02", "Ц1-03"]}, "U-f1": {"result": ["Ц1-02", "Ц1-03"]},
                      "U-g1": {"result": ["Ц1-03"]}},
    )
    board.apply_links(results, [], {"0.42": {"U-a1"}, "0.42.1": {"U-f1"}, "0.42.2": {"U-g1"}}, [], path)
    assert [r["status"] for r in results] == ["выпущено в 0.42", "выпущено в 0.42.1", "выпущено в 0.42.2"]
    assert board.public_release("Ц1-03", results[2], {}) == "0.42.2"


def test_043_section(tmp_path):
    # Action 21 of the 0.43 checklist: 0.43.0 records are linked in released_0_43, not in released_0_42,
    # and a result with a 0.42.2 record and a 0.43.0 record is «выпущено в 0.43».
    results = [
        {"code": "Ц1-01", "status": "сделано, не сверено"},
        {"code": "Ц1-02", "status": "сделано, не сверено"},
    ]
    path = links_file(
        tmp_path,
        released_042={"U-g1": {"result": ["Ц1-01", "Ц1-02"]}},
        released_043={"U-h1": {"result": ["Ц1-02"]}, "U-h2": {"service": "x"}},
    )
    board.apply_links(results, [], {"0.42.2": {"U-g1"}, "0.43": {"U-h1", "U-h2"}}, [], path)
    assert [r["status"] for r in results] == ["выпущено в 0.42.2", "выпущено в 0.43"]
    assert board.public_release("Ц1-02", results[1], {}) == "0.43.0"
    # A 0.43.0 record left in released_0_42 stops the build.
    path = links_file(tmp_path, released_042={"U-g1": {"service": "x"}, "U-h1": {"service": "x"}})
    with pytest.raises(SystemExit, match=r"released_0_42: missing \[\], extra \['U-h1'\]"):
        board.apply_links([], [], {"0.42.2": {"U-g1"}, "0.43": {"U-h1"}}, [], path)


def test_record_in_0431_wins(tmp_path):
    # Action 21 of the 0.43.1 checklist: 0.43.1 records share released_0_43 with 0.43.0; the latest release wins.
    results = [
        {"code": "Ц1-01", "status": "сделано, не сверено"},
        {"code": "Ц1-02", "status": "сделано, не сверено"},
    ]
    path = links_file(
        tmp_path,
        released_043={"U-h1": {"result": ["Ц1-01", "Ц1-02"]}, "U-i1": {"result": ["Ц1-02"]}},
    )
    board.apply_links(results, [], {"0.43": {"U-h1"}, "0.43.1": {"U-i1"}}, [], path)
    assert [r["status"] for r in results] == ["выпущено в 0.43", "выпущено в 0.43.1"]
    assert board.public_release("Ц1-02", results[1], {}) == "0.43.1"


def test_record_in_0432_wins(tmp_path):
    # Action 21 of the 0.43.2 checklist: 0.43.2 records share released_0_43 with 0.43.0 and 0.43.1; the latest wins.
    results = [
        {"code": "Ц1-01", "status": "сделано, не сверено"},
        {"code": "Ц1-02", "status": "сделано, не сверено"},
    ]
    path = links_file(
        tmp_path,
        released_043={"U-i1": {"result": ["Ц1-01", "Ц1-02"]}, "U-j1": {"result": ["Ц1-02"]}},
    )
    board.apply_links(results, [], {"0.43.1": {"U-i1"}, "0.43.2": {"U-j1"}}, [], path)
    assert [r["status"] for r in results] == ["выпущено в 0.43.1", "выпущено в 0.43.2"]
    assert board.public_release("Ц1-02", results[1], {}) == "0.43.2"


def test_044_section(tmp_path):
    # Action 21 of the 0.44 checklist: 0.44.0 records are linked in released_0_44, not in released_0_43,
    # and a result with a 0.43.2 record and a 0.44.0 record is «выпущено в 0.44».
    results = [
        {"code": "Ц1-01", "status": "сделано, не сверено"},
        {"code": "Ц1-02", "status": "сделано, не сверено"},
    ]
    path = links_file(
        tmp_path,
        released_043={"U-j1": {"result": ["Ц1-01", "Ц1-02"]}},
        released_044={"U-k1": {"result": ["Ц1-02"]}},
    )
    board.apply_links(results, [], {"0.43.2": {"U-j1"}, "0.44": {"U-k1"}}, [], path)
    assert [r["status"] for r in results] == ["выпущено в 0.43.2", "выпущено в 0.44"]
    assert board.public_release("Ц1-02", results[1], {}) == "0.44.0"
    # A 0.44.0 record left in released_0_43 stops the build.
    path = links_file(tmp_path, released_043={"U-j1": {"service": "x"}, "U-k1": {"service": "x"}})
    with pytest.raises(SystemExit, match=r"released_0_43: missing \[\], extra \['U-k1'\]"):
        board.apply_links([], [], {"0.43.2": {"U-j1"}, "0.44": {"U-k1"}}, [], path)


def test_043_notes():
    released = {name: {} for name in board.RELEASED_RANGES}
    released["0.43"]["0.43.0"] = [{"key": "U-h1"}, {"key": "U-h2"}]
    links = {"U-h1": {"result": ["Ц1-01"]}, "U-h2": {"service": "x"}}
    counts = dict.fromkeys(("records", "repeated", *board.RELEASED_KINDS), 0)
    notes = board.stage_notes([], released, counts, 0, {"released_0_43": links})
    caption = notes["Вышло в 0.43"][1]
    assert "хотя бы одна из них — в выпуске 0.43." in caption
    assert "Журнал выпуска 0.43 — 2 записей ([состав](../releases/0.N/0.43/shipped.md))" in caption
    assert ("записанным результатам — 1, новым предложенным результатам — 0, "
            "служебные правки без видимого результата — 1") in caption
    assert "влита после 0.44" in notes["2.1 Разрабатывается"][0]
    assert ("Вышло в 0.43", "released-0.43.md", ("выпущено в 0.43",)) in board.RELEASED_PAGES
    assert "выпущено в 0.43" in {name: statuses for name, _, statuses in board.STAGES}["**3. Сделано**"]
    text = "\n".join(board.record_inventory_lines([], [], released, [], 0))
    assert "**2 = 0 + 0 + 0 + 0 + 0 + 2 + 0 + 0 + 0 + 0**" in text
    assert ("[0.42.2](../releases/0.N/0.42.2/shipped.md), [0.43](../releases/0.N/0.43/shipped.md), "
            "[0.43.1](../releases/0.N/0.43.1/shipped.md), [0.43.2](../releases/0.N/0.43.2/shipped.md), "
            "[0.44](../releases/0.N/0.44/shipped.md) и [ещё не выпущенные](ready.md)") in text


def test_0421_page_caption():
    released = {name: {} for name in board.RELEASED_RANGES}
    released["0.42"]["0.42.0"] = [{"key": "U-a1"}, {"key": "U-a2"}]
    released["0.42.1"]["0.42.1"] = [{"key": "U-f1"}, {"key": "U-f2"}, {"key": "U-f2"}]
    links = {"U-a1": {"result": ["Ц1-01"]}, "U-a2": {"service": "x"},
             "U-f1": {"proposed": {"goal": 1, "what": "A"}}, "U-f2": {"service": "x"}}
    counts = dict.fromkeys(("records", "repeated", *board.RELEASED_KINDS), 0)
    notes = board.stage_notes([], released, counts, 0, {"released_0_42": links})
    assert "Журнал выпуска 0.42.0 — 2 записей" in notes["Вышло в 0.42"][1]
    assert "[Вышло в 0.42.1](released-0.42.1.md)" in notes["Вышло в 0.42"][1]
    caption = notes["Вышло в 0.42.1"][1]
    assert "Журнал выпуска 0.42.1 — 3 записей ([состав](../releases/0.N/0.42.1/shipped.md))" in caption
    assert "записанным результатам — 0, новым предложенным результатам — 1, служебные правки без видимого результата — 2" in caption
    assert ("Вышло в 0.42.1", "released-0.42.1.md", ("выпущено в 0.42.1",)) in board.RELEASED_PAGES


def test_shipped_page_of_a_released_version_is_written_once(tmp_path):
    released = {"0.42": {"0.42.0": [{"key": "U-a1", "tag": "", "text": "правка"}]}}
    board.write_shipped(tmp_path, "> Собрано 1", released, {"0.42": {"U-a1": "Ц1-01"}})
    page = tmp_path / "releases" / "0.N" / "0.42" / "shipped.md"
    first = page.read_text()
    assert "# Выпуск 0.42: что добавилось к 0.41.11" in first and "— **Ц1-01**" in first
    board.write_shipped(tmp_path, "> Собрано 2", released, {})
    assert page.read_text() == first
    fix = {"0.42.1": {"0.42.1": [{"key": "U-f1", "tag": "security", "text": "исправление"}]}}
    board.write_shipped(tmp_path, "> Собрано 3", fix, {"0.42.1": {"U-f1": "служебное"}})
    fix_page = (tmp_path / "releases" / "0.N" / "0.42.1" / "shipped.md").read_text()
    assert "# Выпуск 0.42.1: что добавилось к 0.42" in fix_page
    assert "## 0.42.1 — записей: 1" in fix_page and "- [security] исправление — **служебное**" in fix_page
    assert page.read_text() == first


def test_handoff_of_a_released_version_is_closed(tmp_path):
    path = tmp_path / "developer-handoff.yaml"
    path.write_text(yaml.safe_dump({"release": "0.42", "groups": {}, "records": {"U-a1": {}}}))
    assert board.load_handoff(path, [], {"0.42"}) is None
    with pytest.raises(SystemExit, match="handoff: missing"):
        board.load_handoff(path, [{"key": "U-b2"}], set())


def test_candidates_page_names_an_untagged_entry(tmp_path):
    """FMT #1717 reached Unreleased without [docs]; the page names it «без метки» instead of failing the whole build."""
    record = {
        "rollback_unit": "107f64d0 (#1717) (прямой коммит)",
        "commits": ["107f64d0"],
        "user_gets": "уточнены инструкции подключения",
        "how_to_check": "открыть документ",
        "risk": "низкий: только документы",
        "recommendation": "взять: документы",
        "depends_on": [],
    }
    other = dict(record, rollback_unit="6c825357 (#1710)", commits=["74996ab5"])
    handoff = {"release": "0.43", "groups": {}, "records": {"U-b7992d": record, "U-aaaaaa": other}}
    unreleased = [
        {"key": "U-b7992d", "tag": "", "text": "В инструкциях по подключению указаны условия (#1717)."},
        {"key": "U-aaaaaa", "tag": "docs", "text": "Документ уточнён."},
    ]
    links = [{"key": "U-b7992d", "service": "x"}, {"key": "U-aaaaaa", "service": "y"}]
    (tmp_path / board.layout.release_dir("0.43")).mkdir(parents=True)
    board.write_candidates(tmp_path, "stamp", handoff, unreleased, links)
    page = (tmp_path / board.layout.release_dir("0.43") / "candidates.md").read_text()
    assert "документация — 1, без метки — 1." in page
    assert "| [U-b7992d](#u-b7992d) | без метки |" in page
    assert "**без метки** · результат: служебное" in page
