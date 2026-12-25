"""File provenance hashing and structural integrity checks.

Responsibilities
----------------
- Compute content digests for the raw-data manifest (SHA-256, and git
  blob SHA-1 for comparison with the upstream GitHub repository).
- Provide small, pure check functions. Each takes plain Python data and
  returns its findings; none of them reads files or prints, so each can
  be tested on hand-made examples.
- Detect event UUIDs duplicated *across* matches with an on-disk
  registry (``EventIdRegistry``), without holding about 5.3 million ids
  in memory.

Scope restriction
-----------------
These checks use only structural fields (ids, indices, periods, team
ids, event type names). They compute no foot-use or outcome statistics.
"""

from __future__ import annotations

import csv
import hashlib
import sqlite3
import uuid
from collections import Counter
from collections.abc import Hashable, Iterable, Mapping, Sequence
from datetime import datetime, timezone
from itertools import permutations
from pathlib import Path
from types import TracebackType
from typing import Any

# ---------------------------------------------------------------------------
# Provenance: digests and manifest
# ---------------------------------------------------------------------------


def compute_file_digests(path: Path, chunk_size: int = 1 << 20) -> tuple[str, str]:
    """Compute the SHA-256 and git blob SHA-1 of a file in one streamed pass.

    Parameters
    ----------
    path : Path
        File to hash. It is opened read-only.
    chunk_size : int, default 1 MiB
        Bytes read per iteration; bounds memory use.

    Returns
    -------
    tuple of (str, str)
        ``(sha256_hex, git_blob_sha1_hex)``.

    Raises
    ------
    OSError
        If the number of bytes read differs from the size recorded before
        reading, which would mean the file changed during hashing.

    Notes
    -----
    Git identifies file content by ``SHA-1(b"blob <size>\\0" + content)``.
    Because the download script saved the bytes exactly as served by
    GitHub, this digest can be compared with the blob ids in the upstream
    repository history, for example to narrow down which upstream commit
    the local copy corresponds to. SHA-1 is used here only as git's
    content identifier, not for security; SHA-256 is the integrity digest.
    """
    expected_size = path.stat().st_size
    sha256 = hashlib.sha256()
    git_blob_sha1 = hashlib.sha1(
        f"blob {expected_size}\0".encode("ascii"), usedforsecurity=False
    )
    bytes_read = 0
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            sha256.update(chunk)
            git_blob_sha1.update(chunk)
            bytes_read += len(chunk)
    if bytes_read != expected_size:
        raise OSError(
            f"{path} changed while hashing ({expected_size} -> {bytes_read} bytes)"
        )
    return sha256.hexdigest(), git_blob_sha1.hexdigest()


MANIFEST_FIELDS: tuple[str, ...] = (
    "relative_path",
    "size_bytes",
    "sha256",
    "git_blob_sha1",
    "modified_utc",
)


def build_manifest_rows(root: Path, files: Iterable[Path]) -> list[dict[str, Any]]:
    """Describe each file by path, size, digests and modification time.

    Parameters
    ----------
    root : Path
        Directory that relative paths are expressed against.
    files : iterable of Path
        Files under ``root``.

    Returns
    -------
    list of dict
        One row per file with the keys in ``MANIFEST_FIELDS``, sorted by
        relative path (POSIX separators) so the manifest is deterministic.

    Notes
    -----
    The modification time is only *approximate* evidence of when a file
    was downloaded; copying or restoring files can change it.
    """
    rows = []
    for path in files:
        sha256_hex, git_sha1_hex = compute_file_digests(path)
        status = path.stat()
        rows.append(
            {
                "relative_path": path.relative_to(root).as_posix(),
                "size_bytes": status.st_size,
                "sha256": sha256_hex,
                "git_blob_sha1": git_sha1_hex,
                "modified_utc": datetime.fromtimestamp(
                    status.st_mtime, tz=timezone.utc
                ).isoformat(timespec="seconds"),
            }
        )
    return sorted(rows, key=lambda row: row["relative_path"])


def write_rows_csv(
    rows: Iterable[Mapping[str, Any]], path: Path, fieldnames: Sequence[str]
) -> None:
    """Write dictionaries to a UTF-8 CSV file with a fixed column order.

    Parameters
    ----------
    rows : iterable of mapping
        Records to write; every record must have exactly ``fieldnames``.
    path : Path
        Output file (overwritten). Must not be inside the raw data folder.
    fieldnames : sequence of str
        Column order.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fieldnames))
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------------------
# Pure structural checks
# ---------------------------------------------------------------------------


def find_duplicate_values(values: Iterable[Hashable]) -> dict[Hashable, int]:
    """Return every value that occurs more than once, with its count.

    Parameters
    ----------
    values : iterable of hashable
        For example match ids or event UUIDs.

    Returns
    -------
    dict
        ``{value: count}`` for values with count >= 2; empty if all unique.
    """
    counts = Counter(values)
    return {value: count for value, count in counts.items() if count > 1}


def compare_match_id_sources(
    metadata_ids: set[int], event_file_ids: set[int], lineup_file_ids: set[int]
) -> dict[str, set[int]]:
    """Cross-check that metadata, event files and lineup files correspond.

    Parameters
    ----------
    metadata_ids : set of int
        Match ids listed in the match-list files.
    event_file_ids : set of int
        Ids of the event files on disk.
    lineup_file_ids : set of int
        Ids of the lineup files on disk.

    Returns
    -------
    dict of str to set of int
        Discrepancies by kind; every set is empty when the three sources
        correspond one-to-one.
    """
    return {
        "metadata_without_events": metadata_ids - event_file_ids,
        "metadata_without_lineups": metadata_ids - lineup_file_ids,
        "events_without_metadata": event_file_ids - metadata_ids,
        "lineups_without_metadata": lineup_file_ids - metadata_ids,
    }


def check_index_contiguity(indices: Sequence[int | None]) -> dict[str, Any]:
    """Check that event indices form the sequence 1, 2, ..., n.

    StatsBomb numbers events within a match by ``index``, starting at 1.
    Gaps or duplicates would break any reconstruction of event order (for
    example "prior action in possession" in Phase 0.2).

    Parameters
    ----------
    indices : sequence of int or None
        The ``index`` value of every event of one match, in file order.

    Returns
    -------
    dict
        ``n_events``; ``n_missing`` (None values); ``duplicates``
        ({index: count}); ``gaps`` (sorted integers absent from 1..max);
        ``in_file_order`` (indices strictly increasing in file order);
        ``is_contiguous`` (True only if the indices are exactly 1..n).

    Notes
    -----
    This is a *contiguity* check only. An empty sequence is vacuously
    contiguous (n = 0). Whether a match has any events at all is a
    separate *completeness* question, answered by ``audit_match_events``
    (``is_empty``), so an empty file cannot pass unnoticed.
    """
    present = [index for index in indices if index is not None]
    duplicates = find_duplicate_values(present)
    maximum = max(present, default=0)
    gaps = sorted(set(range(1, maximum + 1)) - set(present))
    in_file_order = all(a < b for a, b in zip(present, present[1:]))
    n_missing = len(indices) - len(present)
    return {
        "n_events": len(indices),
        "n_missing": n_missing,
        "duplicates": duplicates,
        "gaps": gaps,
        "in_file_order": in_file_order,
        "is_contiguous": (
            n_missing == 0
            and not duplicates
            and not gaps
            and min(present, default=1) == 1
        ),
    }


def is_valid_event_id(value: object) -> bool:
    """Return True if ``value`` is a UUID string in 36-character hyphenated form.

    StatsBomb event ids look like ``"9f6e2ee3-6c4e-4a1b-..."``. Anything
    else (None, empty string, non-string, malformed text) is invalid.

    Parameters
    ----------
    value : object

    Returns
    -------
    bool
    """
    if not isinstance(value, str) or len(value) != 36:
        return False
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


def check_event_ids(event_ids: Sequence[object]) -> dict[str, Any]:
    """Classify the event ids of one match: missing, invalid or duplicated.

    The three categories are deliberately kept apart. A *missing* id
    (None or an empty string) means the field is absent. An *invalid*
    id is present but malformed. A *duplicate* is a valid id that occurs
    more than once within the match. Cross-match duplicates are checked
    by ``EventIdRegistry``, which receives valid ids only.

    Parameters
    ----------
    event_ids : sequence of object
        The ``id`` value of every event of one match, in file order.

    Returns
    -------
    dict
        ``n_ids``; ``n_missing``; ``invalid`` (list of the malformed
        values, as ``repr`` strings); ``duplicates`` ({id: count}, valid
        ids only).
    """
    missing = [value for value in event_ids if value is None or value == ""]
    present = [value for value in event_ids if not (value is None or value == "")]
    invalid = [repr(value) for value in present if not is_valid_event_id(value)]
    valid = [value for value in present if is_valid_event_id(value)]
    return {
        "n_ids": len(event_ids),
        "n_missing": len(missing),
        "invalid": invalid,
        "duplicates": find_duplicate_values(valid),
    }


def check_event_teams(
    event_team_ids: Iterable[int | None], expected_team_ids: set[int]
) -> dict[str, Any]:
    """Check event team ids against the two teams in the match metadata.

    Two different questions are answered, because the absence of
    unexpected ids does not prove that both teams are present:

    1. Does any event carry a team id that is *not* one of the two teams?
    2. Does each of the two teams have *at least one* event?

    Missing team ids (None) are counted separately from unexpected ids.

    Parameters
    ----------
    event_team_ids : iterable of int or None
        ``team_id`` of every event of one match.
    expected_team_ids : set of int
        Home and away team ids from the match metadata.

    Returns
    -------
    dict
        ``n_missing_team`` (events without a team id); ``unexpected``
        ({team_id: n_events} for ids outside the expected set);
        ``expected_without_events`` (sorted expected ids with no event).
    """
    counts = Counter(event_team_ids)
    n_missing_team = counts.pop(None, 0)
    unexpected = {team_id: n for team_id, n in counts.items()
                  if team_id not in expected_team_ids}
    expected_without_events = sorted(team_id for team_id in expected_team_ids
                                     if counts.get(team_id, 0) == 0)
    return {
        "n_missing_team": n_missing_team,
        "unexpected": unexpected,
        "expected_without_events": expected_without_events,
    }


def summarise_period_structure(events: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Summarise which match periods occur and how they are delimited.

    Parameters
    ----------
    events : iterable of mapping
        Projected events with ``period`` and ``type_name``.

    Returns
    -------
    dict
        ``periods`` (sorted tuple of the periods present),
        ``half_start_counts`` and ``half_end_counts`` ({period: count}).
    """
    periods: set[int] = set()
    half_starts: Counter[int] = Counter()
    half_ends: Counter[int] = Counter()
    for event in events:
        period = event.get("period")
        periods.add(period)
        if event.get("type_name") == "Half Start":
            half_starts[period] += 1
        elif event.get("type_name") == "Half End":
            half_ends[period] += 1
    return {
        "periods": tuple(sorted(periods, key=lambda p: (p is None, p))),
        "half_start_counts": dict(half_starts),
        "half_end_counts": dict(half_ends),
    }


def is_standard_two_halves(period_summary: Mapping[str, Any]) -> bool:
    """Return True if a match has exactly periods 1 and 2, each delimited.

    League matches have no extra time, so any period other than 1 and 2,
    or a half without a ``Half Start`` and a ``Half End`` event, is
    flagged for inspection. The exact number of delimiter events per half
    is not assumed (StatsBomb may record one per team).

    Parameters
    ----------
    period_summary : mapping
        Output of ``summarise_period_structure``.

    Returns
    -------
    bool
    """
    if period_summary["periods"] != (1, 2):
        return False
    return all(
        period_summary["half_start_counts"].get(period, 0) >= 1
        and period_summary["half_end_counts"].get(period, 0) >= 1
        for period in (1, 2)
    )


def audit_match_events(
    events: Sequence[Mapping[str, Any]], expected_team_ids: set[int]
) -> dict[str, Any]:
    """Run all within-match structural checks on one match's projected events.

    The checks are kept conceptually separate, and each reports its own
    finding:

    - completeness: the file contains at least one event (``is_empty``);
    - ids: missing, invalid and duplicated UUIDs (``check_event_ids``);
    - ordering: index contiguity and file order (``check_index_contiguity``),
      and periods non-decreasing in file order;
    - teams: unexpected, missing and absent teams (``check_event_teams``);
    - periods: two delimited halves (``is_standard_two_halves``).

    Parameters
    ----------
    events : sequence of mapping
        Projected events of one match (see ``footedness.io``).
    expected_team_ids : set of int
        Home and away team ids from the match metadata.

    Returns
    -------
    dict
        The individual results plus ``problems``: a list of short
        human-readable findings, empty when the match passes every check.
        Nothing is repaired or removed; the function only reports.
    """
    ids = check_event_ids([event.get("id") for event in events])
    index = check_index_contiguity([event.get("index") for event in events])
    teams = check_event_teams([event.get("team_id") for event in events],
                              expected_team_ids)
    periods = summarise_period_structure(events)
    period_sequence = [event.get("period") for event in events
                       if event.get("period") is not None]
    periods_in_order = all(a <= b for a, b in zip(period_sequence, period_sequence[1:]))

    problems: list[str] = []
    if not events:
        # Reported explicitly: an empty match passes contiguity vacuously.
        problems.append("empty event file")
    if ids["n_missing"]:
        problems.append(f"{ids['n_missing']} events without id")
    if ids["invalid"]:
        problems.append(f"{len(ids['invalid'])} malformed event ids")
    if ids["duplicates"]:
        problems.append(f"{len(ids['duplicates'])} event ids duplicated within match")
    if events and not index["is_contiguous"]:
        problems.append("event index not contiguous 1..n")
    if not index["in_file_order"]:
        problems.append("event index not increasing in file order")
    if not periods_in_order:
        problems.append("periods not non-decreasing in file order")
    if teams["n_missing_team"]:
        problems.append(f"{teams['n_missing_team']} events without team id")
    if teams["unexpected"]:
        problems.append(f"unexpected team ids {sorted(teams['unexpected'])}")
    if teams["expected_without_events"]:
        problems.append(f"teams without events {teams['expected_without_events']}")
    if events and not is_standard_two_halves(periods):
        problems.append(f"non-standard periods {periods['periods']}")

    return {
        "n_events": len(events),
        "is_empty": not events,
        "ids": ids,
        "index": index,
        "periods_in_order": periods_in_order,
        "teams": teams,
        "periods": periods,
        "problems": problems,
    }


def find_missing_metadata_blocks(records: Iterable[Mapping[str, Any]]) -> list[int]:
    """Return match ids whose ``metadata`` block is absent or empty.

    Parameters
    ----------
    records : iterable of mapping
        Raw match-metadata records.

    Returns
    -------
    list of int
        Sorted match ids lacking version and fidelity metadata.
    """
    return sorted(
        record["match_id"] for record in records if not record.get("metadata")
    )


def count_matches_per_team(fixtures: Iterable[tuple[int, int]]) -> Counter[int]:
    """Count the matches each team appears in (home or away).

    Parameters
    ----------
    fixtures : iterable of (int, int)
        ``(home_team_id, away_team_id)`` pairs of one competition.

    Returns
    -------
    Counter
        ``{team_id: n_matches}``. In a complete 20-team double round
        robin every team has 38.
    """
    counts: Counter[int] = Counter()
    for home_team_id, away_team_id in fixtures:
        counts[home_team_id] += 1
        counts[away_team_id] += 1
    return counts


def find_missing_round_robin_fixtures(
    fixtures: Iterable[tuple[int, int]],
) -> list[tuple[int, int]]:
    """List ordered ``(home, away)`` pairs absent from a double round robin.

    In a domestic league every team hosts every other team exactly once,
    so with T teams there are T * (T - 1) ordered fixtures. The team set
    is inferred from the fixtures themselves.

    Parameters
    ----------
    fixtures : iterable of (int, int)
        Observed ``(home_team_id, away_team_id)`` pairs.

    Returns
    -------
    list of (int, int)
        Sorted missing ordered pairs. Duplicated fixtures are not reported
        here; use ``find_duplicate_values`` on the pairs for that.

    Assumptions
    -----------
    Every team appears in at least one observed fixture. A team with no
    data at all would be invisible to this check.
    """
    observed = set(fixtures)
    teams = {team for pair in observed for team in pair}
    expected = set(permutations(sorted(teams), 2))
    return sorted(expected - observed)


# ---------------------------------------------------------------------------
# Cross-match event-id uniqueness
# ---------------------------------------------------------------------------


class EventIdRegistry:
    """On-disk registry of event UUIDs to find ids shared between matches.

    Motivation: a Python ``set`` of about 5.3 million UUID strings needs
    roughly 0.5 GB of memory. An SQLite table stored in a temporary file
    holds the same information on disk, and the duplicate query runs
    inside the database engine. SQLite is part of the standard library.

    The class owns a database connection, which is state with a life
    cycle (open, add, query, close). It is therefore a context manager::

        with EventIdRegistry() as registry:
            registry.add_match(match_id, event_ids)
            duplicates = registry.find_cross_match_duplicates()

    Duplicates *within* one match are checked separately, with
    ``find_duplicate_values`` on that match's ids.

    Parameters
    ----------
    database_path : str, default ""
        ``""`` creates a private temporary on-disk database that SQLite
        deletes when the connection closes. ``":memory:"`` is useful for
        small tests.
    """

    def __init__(self, database_path: str = "") -> None:
        self._connection = sqlite3.connect(database_path)
        self._connection.execute(
            "CREATE TABLE event_ids (event_id TEXT NOT NULL, match_id INTEGER NOT NULL)"
        )

    def __enter__(self) -> EventIdRegistry:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """Close the connection; the temporary database is deleted."""
        self._connection.close()

    def add_match(self, match_id: int, event_ids: Iterable[str]) -> None:
        """Register all event ids of one match.

        Parameters
        ----------
        match_id : int
            Match the ids belong to.
        event_ids : iterable of str
            Valid event UUIDs of that match. Callers filter with
            ``is_valid_event_id`` and report missing or malformed ids
            separately (``check_event_ids``).

        Raises
        ------
        ValueError
            If any id is not a valid UUID string. Nothing is inserted in
            that case, so invalid ids are neither silently stored nor
            silently discarded.
        """
        event_ids = list(event_ids)
        n_invalid = sum(not is_valid_event_id(event_id) for event_id in event_ids)
        if n_invalid:
            raise ValueError(
                f"match {match_id}: {n_invalid} missing or malformed event ids; "
                "report them with check_event_ids and register valid ids only"
            )
        self._connection.executemany(
            "INSERT INTO event_ids (event_id, match_id) VALUES (?, ?)",
            ((event_id, match_id) for event_id in event_ids),
        )
        self._connection.commit()

    def count(self) -> int:
        """Return the number of registered (event_id, match_id) rows."""
        return self._connection.execute("SELECT COUNT(*) FROM event_ids").fetchone()[0]

    def find_cross_match_duplicates(self) -> dict[str, list[int]]:
        """Return event ids that occur in more than one match.

        Returns
        -------
        dict of str to list of int
            ``{event_id: sorted match ids}``; empty if every id is unique
            across matches.
        """
        # The index makes the GROUP BY fast; it is built once, after loading.
        self._connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_event_id ON event_ids (event_id)"
        )
        cursor = self._connection.execute(
            """
            SELECT event_id, match_id FROM event_ids
            WHERE event_id IN (
                SELECT event_id FROM event_ids
                GROUP BY event_id
                HAVING COUNT(DISTINCT match_id) > 1
            )
            """
        )
        duplicates: dict[str, set[int]] = {}
        for event_id, match_id in cursor:
            duplicates.setdefault(event_id, set()).add(match_id)
        return {event_id: sorted(ids) for event_id, ids in sorted(duplicates.items())}
