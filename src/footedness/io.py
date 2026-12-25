"""Read-only access to the local StatsBomb 2015/16 raw files.

Responsibilities
----------------
- Build paths to the raw match-list, event and lineup files.
- Load match metadata (one small file per competition).
- Load event files **one match at a time** and project every event onto
  a whitelist of structural fields (``STRUCTURAL_EVENT_FIELDS``).

Why a structural projection (least privilege)
---------------------------------------------
Phase 0.1 checks data integrity and builds the temporal partition. It
must not compute foot-use or action-success statistics, and it must never
touch period-C foot labels or outcomes (Study Design v1.3, Section 11).
``json.load`` necessarily parses the whole file, but the projected
records returned here contain no ``body_part``, ``outcome``, ``pass`` or
``shot`` information. Downstream Phase 0.1 code therefore *cannot*
access target information, even by accident.

Raw files are opened read-only and never modified.

Expected directory layout (as written by ``data/download_data.py``)::

    <root>/matches/<competition_id>/<season_id>.json
    <root>/events/<match_id>.json
    <root>/lineups/<match_id>.json
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

SEASON_ID_2015_16 = 27

# Primary cohort (decision DAT-02): four complete men's leagues.
COHORT_COMPETITIONS: dict[int, str] = {
    2: "Premier League",
    11: "La Liga",
    12: "Serie A",
    7: "Ligue 1",
}

# Downloaded but excluded (decision DAT-03): a single-club panel
# (34 Bayer Leverkusen matches). It is audited for integrity only and
# must have no influence on the partition.
EXCLUDED_COMPETITIONS: dict[int, str] = {9: "1. Bundesliga"}

# The only event fields Phase 0.1 is allowed to see.
STRUCTURAL_EVENT_FIELDS: tuple[str, ...] = (
    "id",
    "index",
    "period",
    "timestamp",
    "minute",
    "second",
    "team_id",
    "type_name",
)


def matches_file(
    root: Path, competition_id: int, season_id: int = SEASON_ID_2015_16
) -> Path:
    """Return the path of a competition's match-list file.

    Parameters
    ----------
    root : Path
        Root of the raw data directory (``data/statsbomb_2015_16``).
    competition_id : int
        StatsBomb competition id.
    season_id : int, default 27
        StatsBomb season id (27 = 2015/16).

    Returns
    -------
    Path
        ``<root>/matches/<competition_id>/<season_id>.json``.
    """
    return root / "matches" / str(competition_id) / f"{season_id}.json"


def events_file(root: Path, match_id: int) -> Path:
    """Return the path of a match's event file (``<root>/events/<id>.json``)."""
    return root / "events" / f"{match_id}.json"


def lineups_file(root: Path, match_id: int) -> Path:
    """Return the path of a match's lineup file (``<root>/lineups/<id>.json``)."""
    return root / "lineups" / f"{match_id}.json"


def read_json(path: Path) -> Any:
    """Parse a UTF-8 JSON file opened in read-only mode.

    Parameters
    ----------
    path : Path
        File to read.

    Returns
    -------
    Any
        The parsed JSON value.

    Raises
    ------
    FileNotFoundError
        If ``path`` does not exist.
    json.JSONDecodeError
        If the file is not valid JSON.
    """
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_match_metadata(
    root: Path, competition_id: int, season_id: int = SEASON_ID_2015_16
) -> list[dict[str, Any]]:
    """Load all match-metadata records of one competition and season.

    Parameters
    ----------
    root : Path
        Root of the raw data directory.
    competition_id : int
        StatsBomb competition id.
    season_id : int, default 27
        StatsBomb season id.

    Returns
    -------
    list of dict
        One raw metadata record per match, in file order. The records
        are returned unmodified; consumers select the fields they need.

    Raises
    ------
    ValueError
        If the file does not contain a JSON list.
    """
    records = read_json(matches_file(root, competition_id, season_id))
    if not isinstance(records, list):
        raise ValueError(
            f"Match list for competition {competition_id} is not a JSON list"
        )
    return records


def match_ids_on_disk(directory: Path) -> set[int]:
    """Return the match ids implied by ``<match_id>.json`` file names.

    Parameters
    ----------
    directory : Path
        An ``events`` or ``lineups`` directory.

    Returns
    -------
    set of int
        Ids parsed from file stems. Files whose stem is not an integer
        are ignored here; integrity checks report them separately if
        needed.
    """
    return {
        int(path.stem)
        for path in directory.glob("*.json")
        if path.stem.isdigit()
    }


def project_event_structure(raw_event: dict[str, Any]) -> dict[str, Any]:
    """Keep only the structural fields of one raw StatsBomb event.

    Parameters
    ----------
    raw_event : dict
        One event exactly as stored in the raw file.

    Returns
    -------
    dict
        Exactly the keys in ``STRUCTURAL_EVENT_FIELDS``. Missing source
        fields become ``None``, so that integrity checks can detect and
        count them instead of raising here.

    Notes
    -----
    ``team`` and ``type`` are nested objects in the raw data; only their
    ``id`` / ``name`` are kept. Fields that could reveal the executing
    foot or the outcome (``pass``, ``shot``, ``body_part``, ``outcome``,
    ``under_pressure`` and so on) are deliberately not copied.
    """
    team = raw_event.get("team") or {}
    event_type = raw_event.get("type") or {}
    return {
        "id": raw_event.get("id"),
        "index": raw_event.get("index"),
        "period": raw_event.get("period"),
        "timestamp": raw_event.get("timestamp"),
        "minute": raw_event.get("minute"),
        "second": raw_event.get("second"),
        "team_id": team.get("id"),
        "type_name": event_type.get("name"),
    }


def load_structural_events(root: Path, match_id: int) -> list[dict[str, Any]]:
    """Load one match's events, projected onto the structural fields.

    Parameters
    ----------
    root : Path
        Root of the raw data directory.
    match_id : int
        StatsBomb match id.

    Returns
    -------
    list of dict
        Projected events in file order (see ``project_event_structure``).

    Raises
    ------
    ValueError
        If the event file does not contain a JSON list.
    """
    raw_events = read_json(events_file(root, match_id))
    if not isinstance(raw_events, list):
        raise ValueError(f"Event file of match {match_id} is not a JSON list")
    # The raw list goes out of scope when this function returns, so only
    # the projected records stay in memory.
    return [project_event_structure(event) for event in raw_events]


def iter_structural_events(
    root: Path, match_ids: Iterable[int]
) -> Iterator[tuple[int, list[dict[str, Any]]]]:
    """Yield ``(match_id, projected_events)`` one match at a time.

    A generator keeps peak memory bounded by a single match (a few MB)
    instead of the whole season (about 4.5 GB of raw JSON).

    Parameters
    ----------
    root : Path
        Root of the raw data directory.
    match_ids : iterable of int
        Matches to load, in the order they should be yielded.

    Yields
    ------
    tuple of (int, list of dict)
        The match id and its projected events.
    """
    for match_id in match_ids:
        yield match_id, load_structural_events(root, match_id)


def load_lineup_team_ids(root: Path, match_id: int) -> list[int]:
    """Return the team ids listed in a match's lineup file.

    Only team identity is read. Player-level lineup content (positions,
    cards) is not needed for Phase 0.1.

    Parameters
    ----------
    root : Path
        Root of the raw data directory.
    match_id : int
        StatsBomb match id.

    Returns
    -------
    list of int
        Team ids in file order; normally exactly two.
    """
    lineup = read_json(lineups_file(root, match_id))
    return [team.get("team_id") for team in lineup]
