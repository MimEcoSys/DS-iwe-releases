"""Shape of releases/other-systems.yaml: people write it by hand, other programs will read it."""

import copy
import datetime as dt
import re
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from layout import OTHER_SYSTEMS  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
FIELDS = {"system", "version", "released_on", "state", "change", "codes", "evidence"}
LINK = re.compile(r"https://[^/\s]+\.[^/\s]+/\S+")
CODE = re.compile(r"Ц\d+-\d{2}")


def problems(data):
    found = []
    if data.get("schema_version") != 1:
        found.append("schema_version")
    seen = set()
    for number, item in enumerate(data["releases"], 1):
        if set(item) != FIELDS:
            found.append(f"{number}: fields {sorted(set(item) ^ FIELDS)}")
            continue
        for field in ("system", "version", "evidence"):
            if not isinstance(item[field], str) or not item[field].strip():
                found.append(f"{number}: {field}")
        if type(item["released_on"]) is not dt.date:
            found.append(f"{number}: released_on")
        if item["state"] != "released":
            found.append(f"{number}: state")
        if not LINK.fullmatch(str(item["change"])):
            found.append(f"{number}: change")
        codes = item["codes"]
        if not isinstance(codes, list) or any(not CODE.fullmatch(str(code)) for code in codes) or len(set(codes)) != len(codes):
            found.append(f"{number}: codes")
        key = (str(item["system"]).casefold(), str(item["version"]))
        if key in seen:
            found.append(f"{number}: duplicate")
        seen.add(key)
    return found


@pytest.fixture
def data():
    return yaml.safe_load((REPO / OTHER_SYSTEMS).read_text(encoding="utf-8"))


def test_repository_file_is_well_formed(data):
    assert data["releases"]
    assert problems(data) == []


@pytest.mark.parametrize("field, value", [
    ("version", 1.6),
    ("released_on", "29.12.2026"),
    ("state", "planned"),
    ("change", "8e54fdb1"),
    ("change", "https://"),
    ("codes", ["Ц4-2"]),
    ("codes", ["Ц4-02", "Ц4-02"]),
    ("codes", "Ц4-02"),
    ("evidence", " "),
])
def test_bad_value_is_named(data, field, value):
    data["releases"][0][field] = value
    assert problems(data) == [f"1: {field}"]


def test_missing_field_and_repeated_version_are_named(data):
    second = copy.deepcopy(data["releases"][0])
    second["system"] = second["system"].lower()
    data["releases"].append(second)
    assert problems(data) == [f"{len(data['releases'])}: duplicate"]
    del second["evidence"]
    assert problems(data) == [f"{len(data['releases'])}: fields ['evidence']"]
