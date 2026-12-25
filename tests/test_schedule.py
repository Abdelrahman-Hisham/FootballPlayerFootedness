"""Tests for footedness.schedule (everything except select_cutoff_dates)."""

from datetime import date, timedelta

import pytest

from footedness import schedule
from footedness.schedule import MatchSchedule

D0 = date(2015, 8, 1)


def match(match_id, day, week=None, competition=2, home=1, away=2):
    """Synthetic schedule row; ``day`` is an offset from D0."""
    return MatchSchedule(match_id, competition, D0 + timedelta(days=day), None,
                         week, home, away, f"T{home}", f"T{away}")


def test_schedule_from_metadata_drops_scores():
    record = {
        "match_id": 7, "match_date": "2015-09-19", "kick_off": "11:45:00.000",
        "match_week": 6, "home_score": 2, "away_score": 0,
        "competition": {"competition_id": 2},
        "home_team": {"home_team_id": 1, "home_team_name": "H"},
        "away_team": {"away_team_id": 2, "away_team_name": "A"},
    }
    (row,) = schedule.schedule_from_metadata([record])
    assert row.match_date == date(2015, 9, 19) and row.match_week == 6
    assert not hasattr(row, "home_score")


def test_filter_cohort():
    rows = [match(1, 0, competition=2), match(2, 0, competition=9)]
    assert [r.match_id for r in schedule.filter_cohort(rows, {2})] == [1]


def test_matchweek_inversions_within_league_only():
    rows = [
        match(1, 0, week=1), match(2, 7, week=2),
        match(3, 30, week=1),              # week-1 match postponed past week 2
        match(4, 1, week=5, competition=7),  # other league: never compared
    ]
    pairs = schedule.find_matchweek_inversions(rows)
    assert [(a.match_id, b.match_id) for a, b in pairs] == [(3, 2)]


def test_rescheduled_fixtures_lower_median():
    rows = [match(1, 0, week=1), match(2, 1, week=1), match(3, 2, week=1),
            match(4, 40, week=1)]
    # Lower median of {0, 1, 2, 40} is day 1; only match 4 exceeds 3 days.
    flagged = schedule.find_rescheduled_fixtures(rows, tolerance_days=3)
    assert [(r.match_id, d) for r, d in flagged] == [(4, 39)]
    with pytest.raises(ValueError):
        schedule.find_rescheduled_fixtures(rows, tolerance_days=-1)


@pytest.mark.parametrize("week, expected", [(1, "A"), (19, "A"), (20, "B"),
                                            (28, "B"), (29, "C"), (38, "C")])
def test_assign_matchweek_period(week, expected):
    assert schedule.assign_matchweek_period(week) == expected


def test_chronology_violations():
    rows = [match(1, 0), match(2, 10), match(3, 20), match(4, 5)]
    clean = {1: "A", 4: "A", 2: "B", 3: "C"}
    assert schedule.find_chronology_violations(rows, clean) == []
    # Match 4 (day 5) labelled C although B started on day 10 and A ended on day 0:
    # it is played before the last B match -> violation.
    dirty = {1: "A", 2: "B", 3: "C", 4: "C"}
    assert [r.match_id for r, _ in schedule.find_chronology_violations(rows, dirty)] == [4, 2]


@pytest.mark.parametrize("day, expected", [(0, "A"), (9, "A"), (10, "B"),
                                           (19, "B"), (20, "C")])
def test_assign_period_by_cutoffs_boundaries(day, expected):
    cutoffs = (D0 + timedelta(days=9), D0 + timedelta(days=19))
    assert schedule.assign_period_by_cutoffs(D0 + timedelta(days=day), cutoffs) == expected


@pytest.mark.parametrize("cutoffs", [(D0, D0), (D0 + timedelta(1), D0), (D0,)])
def test_assign_period_rejects_bad_cutoffs(cutoffs):
    with pytest.raises(ValueError):
        schedule.assign_period_by_cutoffs(D0, cutoffs)


def partitioned_rows():
    rows = [match(i, day) for i, day in enumerate([0, 0, 1, 2, 2, 3])]
    cutoffs = (D0 + timedelta(1), D0 + timedelta(2))
    labels = {r.match_id: schedule.assign_period_by_cutoffs(r.match_date, cutoffs)
              for r in rows}
    return rows, labels, cutoffs


def test_verify_partition_passes_on_valid_partition():
    rows, labels, cutoffs = partitioned_rows()
    assert schedule.verify_partition(rows, labels, {2}, cutoffs) == []


def test_verify_partition_detects_defects():
    rows, labels, cutoffs = partitioned_rows()
    broken = dict(labels)
    broken[1] = "B"                    # same date as match 0 (A): split date
    del broken[5]                      # cohort not covered
    problems = schedule.verify_partition(rows, broken, {2}, cutoffs)
    text = " | ".join(problems)
    assert "dates split" in text
    assert "do not cover" in text
    assert "inconsistent" in text
    assert "does not strictly precede" in text


def test_verify_partition_detects_foreign_competition_and_empty_period():
    rows = [match(1, 0), match(2, 5, competition=9)]
    problems = schedule.verify_partition(rows, {1: "A", 2: "A"}, {2})
    text = " | ".join(problems)
    assert "non-cohort" in text and "period B is empty" in text


def test_summarise_partition_counts_and_shares():
    rows, labels, _ = partitioned_rows()
    summary = schedule.summarise_partition(rows, labels, {2: "EPL"})
    pooled = {s["period"]: s for s in summary if s["scope"] == "Pooled"}
    assert [pooled[p]["n_matches"] for p in "ABC"] == [3, 2, 1]
    assert pooled["A"]["share"] == pytest.approx(0.5)
    assert pooled["B"]["n_dates"] == 1 and pooled["C"]["first_date"] == D0 + timedelta(3)
