"""Tests for footedness.io on a synthetic raw-data directory."""

import json
from pathlib import Path

import pytest  # pyright: ignore[reportMissingImports]

from footedness import io

SENSITIVE_EVENT = {
    "id": "uuid-1",
    "index": 1,
    "period": 1,
    "timestamp": "00:00:00.000",
    "minute": 0,
    "second": 0,
    "team": {"id": 10, "name": "Home FC"},
    "type": {"id": 30, "name": "Pass"},
    "under_pressure": True,
    "pass": {"body_part": {"name": "Left Foot"}, "outcome": {"name": "Incomplete"}},
}


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


@pytest.fixture
def raw_root(tmp_path: Path) -> Path:
    write_json(io.matches_file(tmp_path, 2), [{"match_id": 100}, {"match_id": 101}])
    write_json(io.events_file(tmp_path, 100), [SENSITIVE_EVENT])
    write_json(io.events_file(tmp_path, 101), [{"id": "uuid-2", "index": 1}])
    write_json(io.lineups_file(tmp_path, 100), [{"team_id": 10}, {"team_id": 20}])
    (tmp_path / "events" / "notes.json").write_text("[]", encoding="utf-8")
    return tmp_path


def test_paths_follow_download_layout(tmp_path: Path):
    assert io.matches_file(tmp_path, 7) == tmp_path / "matches" / "7" / "27.json"
    assert io.events_file(tmp_path, 5) == tmp_path / "events" / "5.json"
    assert io.lineups_file(tmp_path, 5) == tmp_path / "lineups" / "5.json"


def test_projection_keeps_only_structural_fields():
    projected = io.project_event_structure(SENSITIVE_EVENT)
    assert tuple(projected) == io.STRUCTURAL_EVENT_FIELDS
    assert projected["team_id"] == 10 and projected["type_name"] == "Pass"
    # Least privilege: no foot, outcome or pressure information survives.
    flat = json.dumps(projected)
    for forbidden in ("Left Foot", "Incomplete", "body_part", "under_pressure", "pass"):
        assert forbidden not in flat


def test_projection_tolerates_missing_fields():
    projected = io.project_event_structure({"id": "x"})
    assert projected["index"] is None and projected["team_id"] is None


def test_load_metadata_and_events(raw_root: Path):
    assert [r["match_id"] for r in io.load_match_metadata(raw_root, 2)] == [100, 101]
    loaded = dict(io.iter_structural_events(raw_root, [100, 101]))
    assert set(loaded) == {100, 101}
    assert loaded[101][0]["team_id"] is None


def test_match_ids_on_disk_ignores_non_numeric_names(raw_root: Path):
    assert io.match_ids_on_disk(raw_root / "events") == {100, 101}


def test_lineup_team_ids(raw_root: Path):
    assert io.load_lineup_team_ids(raw_root, 100) == [10, 20]


def test_non_list_metadata_raises(tmp_path: Path):
    write_json(io.matches_file(tmp_path, 2), {"match_id": 1})
    with pytest.raises(ValueError):
        io.load_match_metadata(tmp_path, 2)


def test_cohort_and_excluded_are_disjoint():
    assert not set(io.COHORT_COMPETITIONS) & set(io.EXCLUDED_COMPETITIONS)
