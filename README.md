# Football Player Footedness

**Contextual foot use and foot-specific proficiency of professional football players, estimated
from event data.**

This repository contains the research code, design documents and reproducibility records of a
PhD project on football footedness. The project asks two questions:

1. **Conditional foot use (Experiment 1).** How far do situational and action-specific
   characteristics improve the estimation of an individual player's probability of using the
   right foot, beyond that player's historical usage? The estimand is
   P(foot = Right | observed context, player). It is associational, not causal.
2. **Foot-specific proficiency (Experiment 2).** Do foot-specific estimates and dynamic
   (Elo-type) rating updates improve the prediction of action outcomes, after accounting for
   action difficulty?

The full, approved methodology is in
[`Study Design/Footedness_Study_Design_v1.3.md`](Study%20Design/Footedness_Study_Design_v1.3.md).

## Project status

| Phase | Content | Status |
|---|---|---|
| Study design | Design v1.3 approved (git tag `study-design-v1.3`) | Done |
| 0.0 | Repository, environment and decision log | Done |
| 0.1 | Raw-data manifest and provenance, structural integrity audit, calendar audit, candidate temporal partition | Done. The partition is a **candidate under review, not frozen** |
| 0.2–0.6 | Extraction, feature audit, player-level, temporal and dynamic-rating feasibility, feasibility report | Not started |
| Experiments 1 and 2 | Modelling and held-out evaluation | Not started; after Phase 0 is approved |

The experiments run in sequence: Phase 0, then Experiment 1 completed and frozen, then
Experiment 2.

## Data

- **Source:** [StatsBomb Open Data](https://github.com/statsbomb/open-data), season 2015/16.
- **Cohort:** Premier League, La Liga, Serie A and Ligue 1; 1,517 matches. The 1. Bundesliga
  files are downloaded but excluded, because the open data cover a single club.
- **Not included in this repository.** The raw data are not redistributed here. Use of the data
  is subject to StatsBomb's terms, including attribution; see the StatsBomb Open Data
  repository.
- **Integrity record.** [`data/manifest_2015_16.csv`](data/manifest_2015_16.csv) lists every
  raw file with its size, SHA-256 digest and git blob SHA-1. A downloaded copy must match it
  before use. Retrieval, versions, known gaps and limitations are documented in
  [`docs/data_provenance.md`](docs/data_provenance.md).

## Repository structure

```
.
├── Study Design/        Approved study design (v1.3, Markdown and PDF) and superseded versions
├── Proposal/            Original proposal (superseded; kept for traceability)
├── docs/
│   ├── decision_log.md      Record of methodological and engineering decisions
│   ├── phase0_plan.md       Phase 0 implementation plan
│   ├── data_provenance.md   Data source, retrieval, versions and limitations
│   └── software_design.md   Software design notes (modules, contracts, testing)
├── src/footedness/      Python package
│   ├── io.py                Raw-file paths and loading; structural event projection
│   ├── integrity.py         Content digests and structural integrity checks
│   └── schedule.py          Calendar audit and the global date-cutoff partition
├── scripts/
│   └── run_phase0_1.py      Phase 0.1 entry point (manifest, audits, candidate partition)
├── tests/               pytest test suite
├── data/
│   ├── download_data.py         Download script for the raw data
│   ├── manifest_2015_16.csv     Content-hash manifest of the raw files
│   └── match_periods_2015_16.csv  Candidate A/B/C period per cohort match (schedule fields only)
├── reports/             Phase reports and machine-readable audit results
├── notebooks/           Exploratory notebooks (Phase 0)
├── env/                 Exact environment snapshots (conda explicit list, pip freeze)
└── environment.yml      Portable conda environment specification
```

The raw data folder `data/statsbomb_2015_16/` and third-party literature are excluded by
[`.gitignore`](.gitignore).

## Reproducing Phase 0.1

1. **Create the environment** from `environment.yml` (exact versions are in `env/`), and
   activate it.
2. **Download the raw data** into `data/statsbomb_2015_16/`:
   ```
   cd data
   python download_data.py
   cd ..
   ```
   The script downloads from the `master` branch of StatsBomb Open Data. Upstream files are
   revised over time, so a new download can differ from the copy analysed here. The rerun in
   step 4 recomputes the manifest; compare it with the committed
   `data/manifest_2015_16.csv` (for example with `git diff`).
3. **Run the tests:**
   ```
   python -I -m pytest -q -p no:cacheprovider
   ```
4. **Run the Phase 0.1 audit:**
   ```
   python -I scripts/run_phase0_1.py
   ```
   It recomputes the manifest, audits structural integrity and the match calendar, and writes
   the candidate partition and `reports/phase0_1_audit_results.json`. The human-readable report
   is [`reports/phase0_1_integrity_calendar.md`](reports/phase0_1_integrity_calendar.md).

## Research integrity

- **Temporal evaluation.** Matches are split into fit (A), validation (B) and test (C) periods
  by global calendar-date cutoffs, chosen from match dates and counts only.
- **Test-period protection.** Foot labels, outcomes and other target-related information of the
  test period are not inspected during development. Phase 0 reports test-period *volume* only.
  The partition is frozen before any target-dependent analysis.
- **Raw data are read-only.** Data issues are documented, not silently repaired, imputed or
  removed.
- **Decisions are recorded** in [`docs/decision_log.md`](docs/decision_log.md). Frozen
  checkpoints are marked with git tags.

## Licence

No licence has been chosen yet. Until one is added, all rights are reserved by the author.
The StatsBomb data are subject to StatsBomb's own terms.

## Author

Abdelrahman Hisham, PhD candidate.
