"""Specification tests for the researcher exercise ``select_cutoff_dates``.

These tests are written before the implementation (test-driven
development). They fail with NotImplementedError until the function in
src/footedness/schedule.py is implemented.
"""

from datetime import date, timedelta

import pytest  # pyright: ignore[reportMissingImports]

from footedness import schedule
from footedness.schedule import MatchSchedule, select_cutoff_dates

DAY = [date(2015, 8, 1) + timedelta(days=offset) for offset in range(10)]


def dates_from_counts(counts):
    """Expand per-day match counts into one date per match: [2, 1] -> [d0, d0, d1]."""
    return [DAY[day] for day, count in enumerate(counts) for _ in range(count)]


def test_worked_example():
    # Counts per day 2, 3, 1, 2, 2 (10 matches).
    # Cumulative shares:   0.2, 0.5, 0.6, 0.8, 1.0
    # Target 0.50 -> day 1 (share 0.5, exact).
    # Target 0.75 -> day 3 (|0.8-0.75| = 0.05 < |0.6-0.75| = 0.15).
    assert select_cutoff_dates(dates_from_counts([2, 3, 1, 2, 2])) == [DAY[1], DAY[3]]


def test_returns_one_date_per_target():
    result = select_cutoff_dates(dates_from_counts([1] * 8), cumulative_targets=(0.25, 0.5, 0.75))
    assert result == [DAY[1], DAY[3], DAY[5]]
    assert all(isinstance(cutoff, date) for cutoff in result)


def test_tie_goes_to_earlier_date():
    # Counts 2, 1, 2 -> shares 0.4, 0.6, 1.0; both are 0.1 from 0.5.
    assert select_cutoff_dates(dates_from_counts([2, 1, 2]), (0.5,)) == [DAY[0]]


def test_tie_is_exact_not_floating_point():
    # Counts 7, 2, 1 -> shares 0.7, 0.9, 1.0. Target 0.8 is exactly halfway
    # between 0.7 and 0.9, so the earlier date wins. In binary floating
    # point, 0.8 - 0.7 = 0.10000000000000009 > 0.9 - 0.8 = 0.09999999999999998,
    # so a naive float comparison picks the wrong date.
    assert select_cutoff_dates(dates_from_counts([7, 2, 1]), (0.8,)) == [DAY[0]]


def test_input_order_and_duplicates_do_not_matter():
    dates = dates_from_counts([2, 3, 1, 2, 2])
    assert select_cutoff_dates(list(reversed(dates))) == select_cutoff_dates(dates)


def test_accepts_any_iterable():
    dates = dates_from_counts([2, 3, 1, 2, 2])
    assert select_cutoff_dates(iter(dates)) == [DAY[1], DAY[3]]


def test_empty_input_raises():
    with pytest.raises(ValueError):
        select_cutoff_dates([])


@pytest.mark.parametrize(
    "targets",
    [(), (0.75, 0.5), (0.5, 0.5), (0.0, 0.5), (0.5, 1.0), (-0.1, 0.5), (0.5, 1.2)],
)
def test_invalid_targets_raise(targets):
    with pytest.raises(ValueError):
        select_cutoff_dates(dates_from_counts([1] * 10), cumulative_targets=targets)


def test_collapsed_cutoffs_raise():
    # Counts 1, 10, 2 -> shares 0.077, 0.846, 1.0: both targets pick day 1,
    # which would leave period B empty.
    with pytest.raises(ValueError):
        select_cutoff_dates(dates_from_counts([1, 10, 2]))


def test_cutoff_on_last_date_raises():
    # Counts 1, 1, 20 -> shares 0.045, 0.091, 1.0: target 0.75 picks the
    # last date, which would leave period C empty.
    with pytest.raises(ValueError):
        select_cutoff_dates(dates_from_counts([1, 1, 20]))


def test_single_date_raises():
    with pytest.raises(ValueError):
        select_cutoff_dates([DAY[0]] * 5)


def test_excluded_competition_has_no_influence():
    def row(match_id, day, competition):
        return MatchSchedule(match_id, competition, DAY[day], None, None, 1, 2, "H", "A")

    cohort = [row(i, day, 2) for i, day in enumerate([0, 0, 1, 2, 3, 4, 5, 6])]
    bundesliga = [row(100 + i, 6, 9) for i in range(20)]   # would shift cutoffs late
    cutoffs_cohort = select_cutoff_dates(r.match_date for r in cohort)
    filtered = schedule.filter_cohort(cohort + bundesliga, {2})
    assert select_cutoff_dates(r.match_date for r in filtered) == cutoffs_cohort


def test_result_produces_a_valid_partition():
    rows = [MatchSchedule(i, 2, d, None, None, 1, 2, "H", "A")
            for i, d in enumerate(dates_from_counts([2, 3, 1, 2, 2]))]
    cutoffs = select_cutoff_dates(r.match_date for r in rows)
    labels = {r.match_id: schedule.assign_period_by_cutoffs(r.match_date, cutoffs)
              for r in rows}
    assert schedule.verify_partition(rows, labels, {2}, cutoffs) == []
