"""Phase 0.1 entry point: provenance, structural integrity, calendar audit
and the candidate temporal partition.

Usage (from the repository root, with the project's conda environment
active; see ``environment.yml``)::

    python -I scripts/run_phase0_1.py
    python -I scripts/run_phase0_1.py --skip-manifest

Responsibilities
----------------
This script is the *orchestration layer*. It wires the tested functions
in ``footedness.io``, ``footedness.integrity`` and ``footedness.schedule``
together and writes the artefacts. It contains no scientific rule of its
own; every definition lives in the tested modules.

Outputs
-------
- ``data/manifest_2015_16.csv``: path, size, SHA-256, git blob SHA-1
  and mtime of every raw file (unless ``--skip-manifest``).
- ``data/match_periods_2015_16.csv``: the CANDIDATE partition
  (scheduling and identification fields only). It is not frozen.
- ``reports/phase0_1_audit_results.json``: every structural finding,
  in machine-readable form, from which the written report is drafted.

Information-access restrictions (Study Design v1.3, Section 11)
---------------------------------------------------------------
- Events are read through ``io.iter_structural_events`` only: id, index,
  period, time, team id and type name. No foot, outcome, pressure,
  player or location field reaches this script.
- Schedule records drop scores. Raw metadata dictionaries are used only
  for ids, metadata blocks and provenance fields; scores are never
  written anywhere.
- The partition uses cohort match dates and counts only.
- Raw files are opened read-only.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from footedness import integrity, io, schedule  # noqa: E402

RAW_ROOT = REPO_ROOT / "data" / "statsbomb_2015_16"
MANIFEST_PATH = REPO_ROOT / "data" / "manifest_2015_16.csv"
PARTITION_PATH = REPO_ROOT / "data" / "match_periods_2015_16.csv"
RESULTS_PATH = REPO_ROOT / "reports" / "phase0_1_audit_results.json"

# Audit parameters (descriptive only; they do not affect the partition).
RESCHEDULE_TOLERANCE_DAYS = 7
MATCHWEEK_SPLIT = (19, 28)  # last matchweek of A and of B (comparison only)
CUMULATIVE_TARGETS = (0.50, 0.75)

PARTITION_FIELDS = (
    "match_id", "competition_id", "competition_name", "match_date", "kick_off",
    "match_week", "home_team_id", "home_team_name", "away_team_id",
    "away_team_name", "period",
)

ALL_COMPETITIONS = {**io.COHORT_COMPETITIONS, **io.EXCLUDED_COMPETITIONS}


def git_state() -> dict[str, Any]:
    """Return the current commit and whether the working tree has changes."""
    def run(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True,
                              text=True, check=False).stdout.strip()
    return {"commit": run("rev-parse", "--short", "HEAD"),
            "uncommitted_changes": bool(run("status", "--porcelain"))}


def describe_row(row: schedule.MatchSchedule) -> dict[str, Any]:
    """Identification fields of a match, for the findings lists."""
    return {"match_id": row.match_id,
            "competition": ALL_COMPETITIONS[row.competition_id],
            "match_date": row.match_date.isoformat(),
            "match_week": row.match_week,
            "fixture": f"{row.home_team_name} v {row.away_team_name}"}


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------


def audit_metadata(metadata: dict[int, list[dict[str, Any]]]) -> dict[str, Any]:
    """Provenance fields, metadata blocks and match-id uniqueness."""
    records = [record for recs in metadata.values() for record in recs]
    blocks = [record.get("metadata") or {} for record in records]
    last_updated = sorted(r["last_updated"] for r in records if r.get("last_updated"))
    missing_blocks = integrity.find_missing_metadata_blocks(records)
    rows_by_id = {r["match_id"]: r for r in records}
    return {
        "n_records": len(records),
        "duplicate_match_ids": integrity.find_duplicate_values(r["match_id"] for r in records),
        "data_version": dict(Counter(b.get("data_version") for b in blocks)),
        "shot_fidelity_version": dict(Counter(b.get("shot_fidelity_version") for b in blocks)),
        "xy_fidelity_version": dict(Counter(b.get("xy_fidelity_version") for b in blocks)),
        "match_status": dict(Counter(r.get("match_status") for r in records)),
        "last_updated_min": last_updated[0] if last_updated else None,
        "last_updated_max": last_updated[-1] if last_updated else None,
        "missing_metadata_blocks": [
            {"match_id": mid,
             "competition": ALL_COMPETITIONS[rows_by_id[mid]["competition"]["competition_id"]],
             "match_date": rows_by_id[mid]["match_date"]}
            for mid in missing_blocks
        ],
    }


def audit_competitions(rows: list[schedule.MatchSchedule]) -> dict[str, Any]:
    """Match counts per league and team, missing and duplicated fixtures."""
    names = {}
    for row in rows:
        names[row.home_team_id] = row.home_team_name
        names[row.away_team_id] = row.away_team_name
    result = {}
    for competition_id, name in ALL_COMPETITIONS.items():
        league = [r for r in rows if r.competition_id == competition_id]
        fixtures = [(r.home_team_id, r.away_team_id) for r in league]
        per_team = integrity.count_matches_per_team(fixtures)
        entry: dict[str, Any] = {
            "n_matches": len(league),
            "n_teams": len(per_team),
            "duplicate_fixtures": [f"{names[h]} v {names[a]}" for (h, a), _ in
                                   integrity.find_duplicate_values(fixtures).items()],
        }
        if competition_id in io.COHORT_COMPETITIONS:
            entry["matches_per_team_not_38"] = {
                names[team]: n for team, n in sorted(per_team.items()) if n != 38}
            entry["missing_fixtures"] = [
                f"{names[h]} v {names[a]}"
                for h, a in integrity.find_missing_round_robin_fixtures(fixtures)]
        else:
            # A single-club panel: a round-robin check is not meaningful.
            entry["note"] = "excluded competition; round-robin check not applicable"
        result[name] = entry
    return result


def audit_events(rows: list[schedule.MatchSchedule]) -> dict[str, Any]:
    """Stream every event file once and run the structural checks."""
    expected = {r.match_id: {r.home_team_id, r.away_team_id} for r in rows}
    meta = {r.match_id: r for r in rows}
    problems_by_match: dict[int, list[str]] = {}
    period_patterns: Counter[str] = Counter()
    lineup_mismatches = []
    n_events_total = 0
    n_invalid_ids_total = 0
    with integrity.EventIdRegistry() as registry:
        for count, (match_id, events) in enumerate(
                io.iter_structural_events(RAW_ROOT, sorted(expected)), start=1):
            audit = integrity.audit_match_events(events, expected[match_id])
            n_events_total += audit["n_events"]
            period_patterns[str(audit["periods"]["periods"])] += 1
            if audit["problems"]:
                problems_by_match[match_id] = audit["problems"]
            valid_ids = [e["id"] for e in events if integrity.is_valid_event_id(e["id"])]
            n_invalid_ids_total += len(events) - len(valid_ids)
            registry.add_match(match_id, valid_ids)

            lineup_teams = io.load_lineup_team_ids(RAW_ROOT, match_id)
            if len(lineup_teams) != 2 or set(lineup_teams) != expected[match_id]:
                lineup_mismatches.append({**describe_row(meta[match_id]),
                                          "lineup_team_ids": lineup_teams})
            if count % 250 == 0:
                print(f"  events audited: {count}/{len(expected)} matches", flush=True)
        cross_match = registry.find_cross_match_duplicates()
        n_registered = registry.count()
    return {
        "n_matches_audited": len(expected),
        "n_events_total": n_events_total,
        "n_ids_registered": n_registered,
        "n_missing_or_invalid_ids": n_invalid_ids_total,
        "cross_match_duplicate_ids": {k: v for k, v in list(cross_match.items())[:50]},
        "n_cross_match_duplicate_ids": len(cross_match),
        "period_patterns": dict(period_patterns),
        "matches_with_problems": {
            str(mid): {**describe_row(meta[mid]), "problems": probs}
            for mid, probs in sorted(problems_by_match.items())},
        "lineup_team_mismatches": lineup_mismatches,
    }


def audit_calendar(cohort: list[schedule.MatchSchedule]) -> dict[str, Any]:
    """Per-league calendar structure, inversions, potentially rescheduled
    fixtures (more than the tolerance from the matchweek reference date)
    and matchweek split."""
    result: dict[str, Any] = {}
    without_week = [r for r in cohort if r.match_week is None]
    with_week = [r for r in cohort if r.match_week is not None]
    mw_labels = {r.match_id: schedule.assign_matchweek_period(r.match_week, *MATCHWEEK_SPLIT)
                 for r in with_week}
    violations = schedule.find_chronology_violations(with_week, mw_labels)
    inversions = schedule.find_matchweek_inversions(cohort)
    rescheduled = schedule.find_rescheduled_fixtures(cohort, RESCHEDULE_TOLERANCE_DAYS)

    for competition_id, name in io.COHORT_COMPETITIONS.items():
        league = sorted((r for r in cohort if r.competition_id == competition_id),
                        key=lambda r: r.match_date)
        dates = sorted({r.match_date for r in league})
        gaps = [((b - a).days, a, b) for a, b in zip(dates, dates[1:])]
        longest_gap = max(gaps) if gaps else None
        league_inv = [(a, b) for a, b in inversions if a.competition_id == competition_id]
        weeks = Counter(r.match_week for r in league)
        result[name] = {
            "first_date": dates[0].isoformat(), "last_date": dates[-1].isoformat(),
            "n_match_dates": len(dates),
            "matchweeks": [min(weeks), max(weeks)] if None not in weeks else None,
            "matches_per_matchweek_min_max": [min(weeks.values()), max(weeks.values())],
            "longest_gap_between_match_dates_days": longest_gap[0] if longest_gap else None,
            "longest_gap_from_to": ([longest_gap[1].isoformat(), longest_gap[2].isoformat()]
                                    if longest_gap else None),
            "n_matchweek_inversion_pairs": len(league_inv),
            "n_matches_in_inversions": len({r.match_id for pair in league_inv for r in pair}),
            "rescheduled_fixtures": [
                {**describe_row(r), "deviation_days": d}
                for r, d in rescheduled if r.competition_id == competition_id],
            "matchweek_split_violations": [
                {**describe_row(r), "matchweek_period": label}
                for r, label in violations if r.competition_id == competition_id],
        }
    pooled_mw = schedule.summarise_partition(with_week, mw_labels, io.COHORT_COMPETITIONS)
    result["matches_without_matchweek"] = [describe_row(r) for r in without_week]
    result["matchweek_split_summary"] = [
        {**s, "first_date": str(s["first_date"]), "last_date": str(s["last_date"])}
        for s in pooled_mw]
    return result


def build_partition(all_rows: list[schedule.MatchSchedule],
                    blocking: list[str]) -> dict[str, Any]:
    """Select global cutoffs on the cohort, assign, verify and summarise."""
    cohort = schedule.filter_cohort(all_rows, io.COHORT_COMPETITIONS)
    cutoffs = schedule.select_cutoff_dates((r.match_date for r in cohort), CUMULATIVE_TARGETS)
    # Verification that excluded competitions have no influence: cutoffs
    # computed from cohort rows obtained in a different way (dropping
    # every non-cohort row explicitly) must be identical.
    cohort_alt = [r for r in all_rows if r.competition_id not in io.EXCLUDED_COMPETITIONS]
    independent = (schedule.select_cutoff_dates((r.match_date for r in cohort_alt),
                                                CUMULATIVE_TARGETS) == cutoffs)
    labels = {r.match_id: schedule.assign_period_by_cutoffs(r.match_date, cutoffs)
              for r in cohort}
    problems = schedule.verify_partition(cohort, labels, io.COHORT_COMPETITIONS, cutoffs)
    if not independent:
        problems.append("cutoffs depend on excluded competitions")
    summary = schedule.summarise_partition(cohort, labels, io.COHORT_COMPETITIONS)
    pooled = {s["period"]: s for s in summary if s["scope"] == "Pooled"}
    share_a = pooled["A"]["share"]
    share_ab = share_a + pooled["B"]["share"]

    if not problems and not blocking:
        ordered = sorted(cohort, key=lambda r: (r.match_date, r.kick_off or "", r.match_id))
        integrity.write_rows_csv(
            ({"match_id": r.match_id, "competition_id": r.competition_id,
              "competition_name": io.COHORT_COMPETITIONS[r.competition_id],
              "match_date": r.match_date.isoformat(), "kick_off": r.kick_off,
              "match_week": r.match_week, "home_team_id": r.home_team_id,
              "home_team_name": r.home_team_name, "away_team_id": r.away_team_id,
              "away_team_name": r.away_team_name, "period": labels[r.match_id]}
             for r in ordered),
            PARTITION_PATH, PARTITION_FIELDS)
    return {
        "status": "CANDIDATE (not frozen; pending researcher review)",
        "written": not problems and not blocking,
        "targets": list(CUMULATIVE_TARGETS),
        "cutoffs": [d.isoformat() for d in cutoffs],
        "cumulative_share_A": share_a,
        "cumulative_share_AB": share_ab,
        "deviation_pp_A": 100 * (share_a - CUMULATIVE_TARGETS[0]),
        "deviation_pp_AB": 100 * (share_ab - CUMULATIVE_TARGETS[1]),
        "excluded_competitions_have_no_influence": independent,
        "verification_problems": problems,
        "blocking_integrity_problems": blocking,
        "summary": [{**s, "first_date": str(s["first_date"]),
                     "last_date": str(s["last_date"])} for s in summary],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skip-manifest", action="store_true",
                        help="do not re-hash the raw files (about 4.5 GB)")
    args = parser.parse_args()

    results: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "git": git_state(),
        "parameters": {"reschedule_tolerance_days": RESCHEDULE_TOLERANCE_DAYS,
                       "matchweek_split_last_weeks": list(MATCHWEEK_SPLIT),
                       "cumulative_targets": list(CUMULATIVE_TARGETS)},
    }

    if not args.skip_manifest:
        print("1/6 hashing raw files for the manifest ...", flush=True)
        files = sorted(p for p in RAW_ROOT.rglob("*") if p.is_file())
        manifest = integrity.build_manifest_rows(RAW_ROOT, files)
        integrity.write_rows_csv(manifest, MANIFEST_PATH, integrity.MANIFEST_FIELDS)
        mtimes = sorted(row["modified_utc"] for row in manifest)
        results["manifest"] = {
            "n_files": len(manifest),
            "total_bytes": sum(row["size_bytes"] for row in manifest),
            "files_by_folder": dict(Counter(row["relative_path"].split("/")[0]
                                            for row in manifest)),
            "modified_utc_min": mtimes[0], "modified_utc_max": mtimes[-1]}

    print("2/6 match metadata ...", flush=True)
    metadata = {cid: io.load_match_metadata(RAW_ROOT, cid) for cid in ALL_COMPETITIONS}
    results["metadata"] = audit_metadata(metadata)
    all_rows = schedule.schedule_from_metadata(
        record for records in metadata.values() for record in records)

    print("3/6 file correspondence and league structure ...", flush=True)
    correspondence = integrity.compare_match_id_sources(
        {r.match_id for r in all_rows},
        io.match_ids_on_disk(RAW_ROOT / "events"),
        io.match_ids_on_disk(RAW_ROOT / "lineups"))
    results["file_correspondence"] = {k: sorted(v) for k, v in correspondence.items()}
    results["competitions"] = audit_competitions(all_rows)

    print("4/6 event files (structural fields only) ...", flush=True)
    results["events"] = audit_events(all_rows)

    print("5/6 calendar audit ...", flush=True)
    cohort = schedule.filter_cohort(all_rows, io.COHORT_COMPETITIONS)
    results["calendar"] = audit_calendar(cohort)

    # Problems that would invalidate a date-based partition of the cohort.
    cohort_ids = {r.match_id for r in cohort}
    blocking = []
    if results["metadata"]["duplicate_match_ids"]:
        blocking.append("duplicate match ids")
    if any(set(v) & cohort_ids for v in results["file_correspondence"].values()):
        blocking.append("cohort metadata and files do not correspond")

    print("6/6 candidate temporal partition ...", flush=True)
    results["partition"] = build_partition(all_rows, blocking)

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(f"done: {RESULTS_PATH.relative_to(REPO_ROOT)}")
    ok = results["partition"]["written"]
    print("candidate partition written" if ok else "partition NOT written (see results)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
