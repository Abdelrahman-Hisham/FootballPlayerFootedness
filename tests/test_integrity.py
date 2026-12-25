"""Tests for footedness.integrity using known values and injected defects."""

import hashlib
from pathlib import Path

import pytest

from footedness import integrity


def uid(n: int) -> str:
    """Deterministic, valid UUID string for tests."""
    return f"00000000-0000-4000-8000-{n:012d}"


# --- digests -----------------------------------------------------------------

def test_digests_match_known_values(tmp_path: Path):
    path = tmp_path / "hello.txt"
    path.write_bytes(b"hello\n")
    sha256_hex, git_sha1_hex = integrity.compute_file_digests(path, chunk_size=2)
    assert sha256_hex == hashlib.sha256(b"hello\n").hexdigest()
    # Known value: `printf 'hello\n' | git hash-object --stdin`
    assert git_sha1_hex == "ce013625030ba8dba906f756967f9e9ca394464a"


def test_empty_file_git_blob(tmp_path: Path):
    path = tmp_path / "empty"
    path.write_bytes(b"")
    # Git's well-known id of the empty blob.
    assert integrity.compute_file_digests(path)[1] == (
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
    )


def test_manifest_rows_sorted_and_relative(tmp_path: Path):
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "2.json").write_bytes(b"[]")
    (tmp_path / "a.json").write_bytes(b"{}")
    rows = integrity.build_manifest_rows(tmp_path, tmp_path.rglob("*.json"))
    assert [row["relative_path"] for row in rows] == ["a.json", "b/2.json"]
    assert set(rows[0]) == set(integrity.MANIFEST_FIELDS)
    assert rows[0]["size_bytes"] == 2


def test_write_rows_csv(tmp_path: Path):
    out = tmp_path / "sub" / "x.csv"
    integrity.write_rows_csv([{"a": 1, "b": 2}], out, ["a", "b"])
    assert out.read_text(encoding="utf-8").splitlines() == ["a,b", "1,2"]


# --- pure checks -----------------------------------------------------------------

def test_find_duplicate_values():
    assert integrity.find_duplicate_values([1, 2, 2, 3, 3, 3]) == {2: 2, 3: 3}
    assert integrity.find_duplicate_values(["a", "b"]) == {}


def test_compare_match_id_sources():
    result = integrity.compare_match_id_sources({1, 2, 3}, {1, 2, 4}, {1, 2, 3})
    assert result["metadata_without_events"] == {3}
    assert result["events_without_metadata"] == {4}
    assert result["metadata_without_lineups"] == set()
    assert result["lineups_without_metadata"] == set()


def test_index_contiguity_ok():
    result = integrity.check_index_contiguity([1, 2, 3])
    assert result["is_contiguous"] and result["in_file_order"]


@pytest.mark.parametrize(
    "indices, field, expected",
    [
        ([1, 2, 4], "gaps", [3]),
        ([1, 2, 2, 3], "duplicates", {2: 2}),
        ([1, None, 2], "n_missing", 1),
        ([2, 3, 4], "gaps", [1]),        # does not start at 1
        ([1, 3, 2], "in_file_order", False),
    ],
)
def test_index_contiguity_defects(indices, field, expected):
    result = integrity.check_index_contiguity(indices)
    assert result[field] == expected
    if field != "in_file_order":
        assert not result["is_contiguous"]


def test_event_teams_all_consistent():
    result = integrity.check_event_teams([10, 20, 10], {10, 20})
    assert result == {"n_missing_team": 0, "unexpected": {}, "expected_without_events": []}


def test_event_teams_unexpected_and_missing_reported_separately():
    result = integrity.check_event_teams([10, 20, 99, None, None], {10, 20})
    assert result["unexpected"] == {99: 1}
    assert result["n_missing_team"] == 2


def test_event_teams_absent_expected_team_detected():
    # Regression: no unexpected ids does NOT imply both teams are present.
    result = integrity.check_event_teams([10, 10, 10], {10, 20})
    assert result["unexpected"] == {}
    assert result["expected_without_events"] == [20]


def make_events(spec):
    return [{"period": period, "type_name": name} for period, name in spec]


def test_standard_period_structure():
    events = make_events([(1, "Half Start"), (1, "Pass"), (1, "Half End"),
                          (2, "Half Start"), (2, "Half End")])
    summary = integrity.summarise_period_structure(events)
    assert summary["periods"] == (1, 2)
    assert integrity.is_standard_two_halves(summary)


@pytest.mark.parametrize(
    "spec",
    [
        [(1, "Half Start"), (1, "Half End")],                                   # no period 2
        [(1, "Half Start"), (1, "Half End"), (2, "Half Start")],                # no end of 2
        [(1, "Half Start"), (1, "Half End"), (2, "Half Start"), (2, "Half End"),
         (3, "Half Start"), (3, "Half End")],                                   # extra time
    ],
)
def test_non_standard_period_structure(spec):
    summary = integrity.summarise_period_structure(make_events(spec))
    assert not integrity.is_standard_two_halves(summary)


def test_missing_metadata_blocks():
    records = [{"match_id": 3, "metadata": {"data_version": "1.1.0"}},
               {"match_id": 2}, {"match_id": 1, "metadata": {}}]
    assert integrity.find_missing_metadata_blocks(records) == [1, 2]


def test_round_robin_complete_and_with_gap():
    teams = [1, 2, 3]
    complete = [(h, a) for h in teams for a in teams if h != a]
    assert integrity.find_missing_round_robin_fixtures(complete) == []
    assert all(n == 4 for n in integrity.count_matches_per_team(complete).values())

    with_gap = [pair for pair in complete if pair != (3, 1)]
    assert integrity.find_missing_round_robin_fixtures(with_gap) == [(3, 1)]
    counts = integrity.count_matches_per_team(with_gap)
    assert counts[3] == 3 and counts[1] == 3 and counts[2] == 4


# --- event ids --------------------------------------------------------------------

def test_is_valid_event_id():
    assert integrity.is_valid_event_id(uid(1))
    for bad in (None, "", "abc", 123, uid(1)[:-1] + "z", uid(1) + "0"):
        assert not integrity.is_valid_event_id(bad)


def test_check_event_ids_distinguishes_missing_invalid_duplicate():
    result = integrity.check_event_ids([uid(1), uid(2), uid(2), None, "", "not-a-uuid", 7])
    assert result["n_ids"] == 7
    assert result["n_missing"] == 2                 # None and ""
    assert result["invalid"] == ["'not-a-uuid'", "7"]
    assert result["duplicates"] == {uid(2): 2}


# --- per-match audit ----------------------------------------------------------------

def event(i, team=10, period=1, type_name="Pass", event_id=None):
    return {"id": uid(i) if event_id is None else event_id, "index": i,
            "period": period, "team_id": team, "type_name": type_name}


def clean_match():
    return [event(1, 10, 1, "Half Start"), event(2, 20, 1), event(3, 10, 1, "Half End"),
            event(4, 20, 2, "Half Start"), event(5, 10, 2), event(6, 20, 2, "Half End")]


def test_audit_clean_match_has_no_problems():
    audit = integrity.audit_match_events(clean_match(), {10, 20})
    assert audit["problems"] == [] and not audit["is_empty"]


def test_audit_empty_event_file_is_reported():
    # Regression: contiguity alone is vacuously True for an empty match.
    assert integrity.check_index_contiguity([])["is_contiguous"]
    audit = integrity.audit_match_events([], {10, 20})
    assert audit["is_empty"]
    assert "empty event file" in audit["problems"]


def test_audit_reports_missing_ids_and_teams():
    events = clean_match()
    events[1]["id"] = None
    events[4]["team_id"] = None
    problems = " | ".join(integrity.audit_match_events(events, {10, 20})["problems"])
    assert "1 events without id" in problems
    assert "1 events without team id" in problems


def test_audit_reports_team_without_events():
    events = [dict(e, team_id=10) for e in clean_match()]
    problems = integrity.audit_match_events(events, {10, 20})["problems"]
    assert "teams without events [20]" in problems


def test_audit_reports_period_order_and_index_gap():
    events = clean_match()
    events[2]["period"] = 2        # period sequence becomes 1, 1, 2, 1, 2, 2,
    events[3]["period"] = 1        # which is not non-decreasing in file order
    del events[4]                  # index 5 missing
    problems = " | ".join(integrity.audit_match_events(events, {10, 20})["problems"])
    assert "periods not non-decreasing" in problems
    assert "not contiguous" in problems


# --- event-id registry -------------------------------------------------------------

def test_registry_finds_only_cross_match_duplicates():
    with integrity.EventIdRegistry(":memory:") as registry:
        registry.add_match(1, [uid(1), uid(2), uid(3)])
        registry.add_match(2, [uid(4), uid(2)])
        registry.add_match(3, [uid(5), uid(2), uid(3)])
        assert registry.count() == 8
        assert registry.find_cross_match_duplicates() == {uid(2): [1, 2, 3], uid(3): [1, 3]}


def test_registry_ignores_within_match_repeats():
    # Within-match duplicates are a separate check (check_event_ids).
    with integrity.EventIdRegistry(":memory:") as registry:
        registry.add_match(1, [uid(1), uid(1)])
        registry.add_match(2, [uid(2)])
        assert registry.find_cross_match_duplicates() == {}


@pytest.mark.parametrize("bad", [None, "", "x"])
def test_registry_rejects_invalid_ids_explicitly(bad):
    # Regression: previously None raised an unexplained sqlite3.IntegrityError
    # and "" was stored silently.
    with integrity.EventIdRegistry(":memory:") as registry:
        with pytest.raises(ValueError, match="missing or malformed"):
            registry.add_match(1, [uid(1), bad])
        assert registry.count() == 0          # nothing partially inserted


def test_registry_default_uses_temporary_disk_database():
    with integrity.EventIdRegistry() as registry:
        registry.add_match(1, [uid(9)])
        assert registry.count() == 1
