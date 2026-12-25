"""Match calendar audit and the global date-cutoff temporal partition.

Responsibilities
----------------
- Turn raw match metadata into schedule records that contain scheduling
  and identification information only. Scores are excluded: they are
  outcomes and are not needed to build the partition.
- Audit the calendar: matchweek order versus date order, fixtures
  played far from their matchweek's reference date (potentially
  rescheduled), and how a matchweek split (1-19 / 20-28 / 29-38) would
  violate chronology.
- Define the temporal partition (Study Design v1.3, Section 8; decisions
  TMP-02 and TMP-04):
    * global calendar-date cutoffs d1 < d2 over the pooled cohort;
    * period A: date <= d1;  period B: d1 < date <= d2;  period C: date > d2;
    * a date is never split between periods;
    * cutoffs are chosen from match dates and counts only, never from
      foot labels or outcomes.
- Verify and summarise a partition (volume only).

The partition is frozen after review (decision log and a git tag); it is
not redefined after any target-dependent analysis.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from itertools import accumulate
from typing import Any


PERIOD_LABELS: tuple[str, ...] = ("A", "B", "C")
DEFAULT_CUMULATIVE_TARGETS: tuple[float, float] = (0.50, 0.75)


@dataclass(frozen=True)
class MatchSchedule:
    """Scheduling and identification information of one match.

    A frozen dataclass is used as a plain, immutable record: named,
    typed fields with no behaviour. It is not the start of a class
    hierarchy.

    Attributes
    ----------
    match_id : int
    competition_id : int
    match_date : datetime.date
        Local match date as given by StatsBomb.
    kick_off : str or None
        Local kick-off time string (for example ``"20:00:00.000"``).
    match_week : int or None
    home_team_id, away_team_id : int
    home_team_name, away_team_name : str
    """

    match_id: int
    competition_id: int
    match_date: date
    kick_off: str | None
    match_week: int | None
    home_team_id: int
    away_team_id: int
    home_team_name: str
    away_team_name: str


def schedule_from_metadata(records: Iterable[Mapping[str, Any]]) -> list[MatchSchedule]:
    """Build schedule records from raw StatsBomb match metadata.

    Parameters
    ----------
    records : iterable of mapping
        Raw match-metadata records.

    Returns
    -------
    list of MatchSchedule
        In input order. ``home_score``, ``away_score`` and every other
        outcome-related field are intentionally dropped.

    Raises
    ------
    KeyError
        If a required field (id, date, competition, teams) is missing.
    ValueError
        If ``match_date`` is not an ISO date (YYYY-MM-DD).
    """
    rows = []
    for record in records:
        rows.append(
            MatchSchedule(
                match_id=record["match_id"],
                competition_id=record["competition"]["competition_id"],
                match_date=date.fromisoformat(record["match_date"]),
                kick_off=record.get("kick_off"),
                match_week=record.get("match_week"),
                home_team_id=record["home_team"]["home_team_id"],
                away_team_id=record["away_team"]["away_team_id"],
                home_team_name=record["home_team"]["home_team_name"],
                away_team_name=record["away_team"]["away_team_name"],
            )
        )
    return rows


def filter_cohort(rows: Iterable[MatchSchedule], competition_ids: Iterable[int]) -> list[MatchSchedule]:
    """Keep only matches of the cohort competitions.

    This runs *before* cutoff selection, so excluded competitions (the
    Bundesliga) cannot influence the cutoff dates.

    Parameters
    ----------
    rows : iterable of MatchSchedule
    competition_ids : iterable of int
        Cohort competition ids.

    Returns
    -------
    list of MatchSchedule
    """
    allowed = set(competition_ids)
    return [row for row in rows if row.competition_id in allowed]


# ---------------------------------------------------------------------------
# Calendar audit
# ---------------------------------------------------------------------------


def find_matchweek_inversions(rows: Sequence[MatchSchedule]) -> list[tuple[MatchSchedule, MatchSchedule]]:
    """Find pairs where matchweek order contradicts date order.

    Within one competition, the pair ``(earlier_week, later_week)`` is
    an inversion if the earlier matchweek's match is played on a strictly
    later date. Matches without a matchweek are skipped.

    Parameters
    ----------
    rows : sequence of MatchSchedule

    Returns
    -------
    list of (MatchSchedule, MatchSchedule)
        ``(row_with_lower_week, row_with_higher_week)`` for every
        inverted pair. The pairwise comparison is O(n^2) per league,
        about 72,000 comparisons for 380 matches.
    """
    # Keep comparison rows separate per competition so fixtures from
    # different leagues are never compared with each other.
    by_competition: dict[int, list[MatchSchedule]] = defaultdict(list)
    for row in rows:
        # A matchweek is required to test ordering.
        if row.match_week is not None:
            by_competition[row.competition_id].append(row)

    inversions = []
    for competition_rows in by_competition.values():
        # Compare every fixture with every other fixture in the competition.
        for first in competition_rows:
            for second in competition_rows:
                # An inversion means the later matchweek is played earlier:
                # matchweek increases while match date decreases.
                if (
                    first.match_week < second.match_week
                    and first.match_date > second.match_date
                ):
                    inversions.append((first, second))

    return inversions


def find_rescheduled_fixtures(rows: Sequence[MatchSchedule], tolerance_days: int) -> list[tuple[MatchSchedule, int]]:
    """Flag matches played far from their matchweek's typical date.

    For each (competition, matchweek), the reference date is the *lower
    median* of its match dates. This is deterministic, and robust to the
    few outlying matches it is meant to detect. A match is flagged if
    it deviates from the reference by more than ``tolerance_days``.

    A flag is an observed calendar irregularity ("potentially
    rescheduled fixture"). It does not by itself establish that the
    fixture was formally rescheduled; the function name is kept for
    stability of the audit output.

    Parameters
    ----------
    rows : sequence of MatchSchedule
    tolerance_days : int
        Allowed absolute deviation in days (a normal matchweek spreads
        over a few days, for example Friday to Monday).

    Returns
    -------
    list of (MatchSchedule, int)
        Flagged rows with their signed deviation in days (positive =
        played later than the matchweek's reference date), sorted by
        competition, matchweek and date.

    Raises
    ------
    ValueError
        If ``tolerance_days`` is negative.
    """
    # Negative tolerance would make the deviation check meaningless.
    if tolerance_days < 0:
        raise ValueError("tolerance_days must be non-negative")

    # Collect dates by the (competition, matchweek) pair.
    # This prevents fixtures from different leagues or matchweeks
    # from influencing one another's reference date.
    dates_by_week: dict[tuple[int, int], list[date]] = defaultdict(list)
    for row in rows:
        if row.match_week is not None:
            dates_by_week[(row.competition_id, row.match_week)].append(row.match_date)

    # The lower median is the centre-left date for an even number of dates.
    # It is deterministic and less sensitive to a small number of
    # outlying fixtures.
    reference = {key: sorted(dates)[(len(dates) - 1) // 2]  # lower median
        for key, dates in dates_by_week.items()}

    # Each row is compared with the typical date of its own matchweek.
    flagged = []
    for row in rows:
        if row.match_week is None:
            continue
        # Positive means the match was played later than the reference date;
        # negative means it was played earlier.
        deviation = (row.match_date - reference[(row.competition_id, row.match_week)]).days
        if abs(deviation) > tolerance_days:
            flagged.append((row, deviation))
    # Stable output order makes audit results easy to inspect and test.
    return sorted(
        flagged,
        key=lambda item: (item[0].competition_id, item[0].match_week, item[0].match_date),
    )


def assign_matchweek_period(match_week: int, last_week_a: int = 19, last_week_b: int = 28) -> str:
    """Assign a period under the comparison-only matchweek split.

    Parameters
    ----------
    match_week : int
    last_week_a : int, default 19
    last_week_b : int, default 28

    Returns
    -------
    str
        ``"A"`` for weeks <= 19, ``"B"`` for 20-28, ``"C"`` for >= 29.
    """
    if match_week <= last_week_a:
        return "A"
    if match_week <= last_week_b:
        return "B"
    return "C"


def find_chronology_violations(rows: Sequence[MatchSchedule], labels: Mapping[int, str]) -> list[tuple[MatchSchedule, str]]:
    """Find matches whose period label contradicts date order in their league.

    Within a competition, a match in period P violates chronology if it
    is played *after* the earliest match of a later period, or *before*
    the latest match of an earlier period. A date-cutoff partition has
    no violations by construction; a matchweek split can have some.

    Parameters
    ----------
    rows : sequence of MatchSchedule
    labels : mapping of int to str
        ``{match_id: period label}``.

    Returns
    -------
    list of (MatchSchedule, str)
        Violating matches and their label, sorted by competition and date.
    """
    # For every (competition, period) pair, remember its chronological
    # boundaries inside that competition.
    # Example: if period B has dates 10, 12, and 15, then
    # first_date[(league, "B")] is 10 and last_date[(league, "B")] is 15.
    first_date: dict[tuple[int, str], date] = {}
    last_date: dict[tuple[int, str], date] = {}
    for row in rows:
        # labels[row.match_id] tells us whether this match belongs to A, B, or C.
        # Lookup by match_id keeps the period assignment separate from the date.
        key = (row.competition_id, labels[row.match_id]) ###el label da byb2a 
        # min finds the earliest match date seen so far for this pair.
        first_date[key] = min(first_date.get(key, row.match_date), row.match_date)
        # max finds the latest match date seen so far for this pair.
        last_date[key] = max(last_date.get(key, row.match_date), row.match_date)

    # Now test each fixture against every period boundary in its competition.
    violations = []
    for row in rows:
        # Convert "A", "B", "C" to numeric positions 0, 1, 2.
        # This makes it easy to decide whether another period is earlier or later.
        own = PERIOD_LABELS.index(labels[row.match_id])
        for other_position, other_label in enumerate(PERIOD_LABELS):
            key = (row.competition_id, other_label)
            # A period may not exist in this competition, so skip it.
            if key not in first_date:
                continue
            # A match from period A is chronologically wrong if it is played
            # after period B or C has already started.
            played_after_later_period_started = (other_position > own and row.match_date > first_date[key])
            # A match from period C is chronologically wrong if it is played
            # before period A or B has finished.
            played_before_earlier_period_ended = (other_position < own and row.match_date < last_date[key])
            if played_after_later_period_started or played_before_earlier_period_ended:
                violations.append((row, labels[row.match_id]))
                # One match only needs to appear once in the result,
                # even if it overlaps more than one period boundary.
                break
    # Sorting by competition and date gives the audit a predictable reading order.
    return sorted(violations, key=lambda item: (item[0].competition_id, item[0].match_date))


# ---------------------------------------------------------------------------
# Global date-cutoff partition
# ---------------------------------------------------------------------------


def select_cutoff_dates(
    match_dates: Iterable[date],
    cumulative_targets: Sequence[float] = DEFAULT_CUMULATIVE_TARGETS,
) -> list[date]:
    """Choose global calendar-date cutoffs for the A/B/C partition.

    Implemented by the researcher (Phase 0.1 exercise) against the
    approved rule (decision TMP-04) and the specification tests in
    ``tests/test_select_cutoff_dates.py``.

    Parameters
    ----------
    match_dates : iterable of datetime.date
        One date per cohort match. Duplicates are expected (many matches
        share a date). The order is arbitrary.
    cumulative_targets : sequence of float, default (0.50, 0.75)
        Target cumulative shares of matches at the end of periods A and
        B. Each must lie strictly between 0 and 1, and the sequence must
        be strictly increasing.

    Returns
    -------
    list of datetime.date
        One cutoff per target. A cutoff is the **last date of the earlier
        period**: period A = dates <= d1, B = d1 < date <= d2,
        C = date > d2.

    Raises
    ------
    ValueError
        - if ``match_dates`` is empty;
        - if ``cumulative_targets`` is empty, not strictly increasing,
          or has a value outside the open interval (0, 1);
        - if two targets select the same cutoff date (a period would be
          empty);
        - if a cutoff is the last match date (period C would be empty).

    Algorithm
    ---------
    1. Count matches per distinct date and sort the distinct dates.
    2. For each distinct date d, the cumulative share is
       s(d) = (number of matches on dates <= d) / (total matches).
    3. For each target t, choose the date d minimising |s(d) - t|.
       On an exact tie, choose the **earlier** date.
    4. Validate the cutoffs as described under Raises.

    Because every cutoff is a whole date, a date's matches always fall
    in one period; the realised shares therefore only approximate the
    targets.

    Implementation notes
    --------------------
    - Exact arithmetic: a target is converted with ``Fraction(str(t))``,
      which reads the decimal value the user wrote (0.8 -> 4/5).
      ``Fraction(t)`` would give the binary float value instead
      (0.8 -> 3602879701896397/4503599627370496, slightly above 4/5),
      and that would break exact ties. With t = p/q and N matches,
      |c/N - p/q| is compared through the integer |c*q - N*p|, which is
      the same quantity scaled by the positive constant N*q. The scaling
      preserves the ordering and involves no rounding.
    - ``min`` returns the first minimiser, so exact ties go to the
      earlier date.
    - Complexity: O(n) to count n matches, O(D log D) to sort the D
      distinct dates, and O(K * D) for the K targets.
    """
    # Count matches per distinct date.
    counts = Counter(match_dates)

    if not counts:
        raise ValueError("At least one match is required")

    # Convert the targets to exact fractions (see Implementation notes).
    targets = [Fraction(str(t)) for t in cumulative_targets]

    if not targets or any(not 0 < t < 1 for t in targets):
        raise ValueError("Targets must not be empty and numbers are between 0 and 1")

    # Check the target constraints.
    if any(a >= b for a, b in zip(targets, targets[1:])):
        raise ValueError("Targets must be strictly increasing")

    # Sorted distinct dates.
    days = sorted(counts)

    # Cumulative number of matches on dates <= days[j].
    cumulative = list(accumulate(counts[d] for d in days))
    total_matches = cumulative[-1]

    result = []

    for t in targets:
        # Compare exact integers: for each match day, the distance between
        # its cumulative share and the target, scaled by N * q.
        i = min(
            range(len(days)),
            key=lambda j: abs(cumulative[j] * t.denominator - total_matches * t.numerator),
        )

        if i == len(days) - 1 or (result and days[i] <= result[-1]):
            raise ValueError("Selected cutoffs leave empty period")

        result.append(days[i])

    return result


def assign_period_by_cutoffs(match_date: date, cutoffs: Sequence[date]) -> str:
    """Assign one match to period A, B or C from two cutoff dates.

    Parameters
    ----------
    match_date : datetime.date
    cutoffs : sequence of two datetime.date
        ``(d1, d2)`` with d1 < d2; each is the last date of its period.

    Returns
    -------
    str
        ``"A"`` if date <= d1, ``"B"`` if d1 < date <= d2, else ``"C"``.

    Raises
    ------
    ValueError
        If there are not exactly two strictly increasing cutoffs.
    """
    if len(cutoffs) != 2 or not cutoffs[0] < cutoffs[1]:
        raise ValueError("Expected two strictly increasing cutoff dates (d1, d2)")
    last_date_a, last_date_b = cutoffs
    if match_date <= last_date_a:
        return "A"
    if match_date <= last_date_b:
        return "B"
    return "C"


def verify_partition(
    rows: Sequence[MatchSchedule],
    labels: Mapping[int, str],
    cohort_competition_ids: Iterable[int],
    cutoffs: Sequence[date] | None = None,
) -> list[str]:
    """Check the structural requirements of a temporal partition.

    Parameters
    ----------
    rows : sequence of MatchSchedule
        The cohort matches that were partitioned.
    labels : mapping of int to str
        ``{match_id: period}``.
    cohort_competition_ids : iterable of int
        Competitions allowed in the cohort.
    cutoffs : sequence of date, optional
        If given, every label must equal ``assign_period_by_cutoffs``.

    Returns
    -------
    list of str
        Human-readable problems; an **empty list means every check
        passed**. The checks are:

        1. match ids are unique in ``rows``;
        2. only cohort competitions are present;
        3. the labelled ids equal the cohort ids (union = cohort, no extras);
        4. every label is A, B or C (periods are exclusive by construction
           of a mapping) and every period is non-empty;
        5. no date appears in two periods;
        6. all A dates precede all B dates, and all B dates precede all C dates;
        7. optional consistency with the cutoffs.
    """
    problems: list[str] = []
    allowed = set(cohort_competition_ids)

    match_ids = [row.match_id for row in rows]
    if len(set(match_ids)) != len(match_ids):
        problems.append("duplicate match ids in cohort rows")

    foreign = sorted({row.competition_id for row in rows} - allowed)
    if foreign:
        problems.append(f"non-cohort competitions present: {foreign}")

    if set(labels) != set(match_ids):
        missing = len(set(match_ids) - set(labels))
        extra = len(set(labels) - set(match_ids))
        problems.append(f"labels do not cover the cohort ({missing} missing, {extra} extra)")

    invalid = sorted({label for label in labels.values() if label not in PERIOD_LABELS})
    if invalid:
        problems.append(f"invalid period labels: {invalid}")

    dates_by_period: dict[str, set[date]] = {label: set() for label in PERIOD_LABELS}
    periods_by_date: dict[date, set[str]] = defaultdict(set)
    for row in rows:
        label = labels.get(row.match_id)
        if label in dates_by_period:
            dates_by_period[label].add(row.match_date)
            periods_by_date[row.match_date].add(label)

    for label in PERIOD_LABELS:
        if not dates_by_period[label]:
            problems.append(f"period {label} is empty")

    split_dates = sorted(day for day, periods in periods_by_date.items() if len(periods) > 1)
    if split_dates:
        problems.append(f"dates split across periods: {split_dates}")

    for earlier, later in zip(PERIOD_LABELS, PERIOD_LABELS[1:]):
        if dates_by_period[earlier] and dates_by_period[later]:
            if not max(dates_by_period[earlier]) < min(dates_by_period[later]):
                problems.append(f"period {earlier} does not strictly precede period {later}")

    if cutoffs is not None:
        inconsistent = [
            row.match_id for row in rows
            if labels.get(row.match_id) != assign_period_by_cutoffs(row.match_date, cutoffs)
        ]
        if inconsistent:
            problems.append(f"{len(inconsistent)} labels inconsistent with the cutoffs")

    return problems


def summarise_partition(
    rows: Sequence[MatchSchedule],
    labels: Mapping[int, str],
    competition_names: Mapping[int, str],
) -> list[dict[str, Any]]:
    """Summarise period volume and date ranges, per league and pooled.

    Volume only: number of matches, distinct dates and date range. No
    foot or outcome information is involved.

    Parameters
    ----------
    rows : sequence of MatchSchedule
    labels : mapping of int to str
        ``{match_id: period}``.
    competition_names : mapping of int to str
        Display names of the competitions.

    Returns
    -------
    list of dict
        One row per (scope, period) with ``scope`` (league name or
        ``"Pooled"``), ``period``, ``n_matches``, ``share`` (of the
        scope's matches), ``n_dates``, ``first_date`` and ``last_date``.
        Leagues follow the order of ``competition_names``; Pooled is last.
    """
    scopes: list[tuple[str, list[MatchSchedule]]] = [
        (name, [row for row in rows if row.competition_id == competition_id])
        for competition_id, name in competition_names.items()
    ]
    scopes.append(("Pooled", list(rows)))

    summary = []
    for scope_name, scope_rows in scopes:
        total = len(scope_rows)
        for label in PERIOD_LABELS:
            period_dates = [row.match_date for row in scope_rows
                            if labels[row.match_id] == label]
            summary.append(
                {
                    "scope": scope_name,
                    "period": label,
                    "n_matches": len(period_dates),
                    "share": len(period_dates) / total if total else 0.0,
                    "n_dates": len(set(period_dates)),
                    "first_date": min(period_dates, default=None),
                    "last_date": max(period_dates, default=None),
                }
            )
    return summary
