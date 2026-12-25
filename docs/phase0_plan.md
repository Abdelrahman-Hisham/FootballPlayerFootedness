# Phase 0 Implementation Plan: Data Feasibility Assessment

| Item | Value |
|---|---|
| Version | 1.1, aligned with Study Design v1.3 (final corrections, 21 December 2026) |
| Governing design | `Study Design/Footedness_Study_Design_v1.3.md` (sections cited as §n) |
| Decision record | `docs/decision_log.md` |
| Status | 0.0 done (2026-12-21); 0.1 executed 2026-12-22, candidate partition awaiting review and freeze; 0.2 onwards require separate approval |

## 1. Purpose and boundaries

Phase 0 is shared by both experiments. It produces evidence for:

- the Go / Modify / No-go matrix (§10);
- every decision labelled **[EV]** in §16 of the design.

Phase 0 fits **no predictive models**: no foot-usage models, no difficulty model, no Elo and
no hyperparameter tuning.

**Order of temporal partitioning and target analysis** (§8, §11):

1. **0.1:** chronological cutoffs are determined from **match dates and match counts only**.
2. **End of 0.1:** periods A, B and C are reviewed and **frozen**. The freeze is recorded in
   the decision log and with a git tag, before any target-dependent analysis.
3. **0.2–0.5:** foot-label and outcome analyses use **A and B only**.
4. **0.4–0.5:** test coverage and update opportunities in C are **projected** from A/B
   information and permitted test volume.
5. **After the protocol freeze and target unlock of each experiment:** actual foot-specific
   counts in C are calculated. This is outside Phase 0.

**Permitted across the complete dataset (including C):**

- structural integrity checks, which read only the fields they need;
- volume: numbers of matches, players appearing, and actions per action group (overall and
  per player), counted without distinguishing foot or outcome.

**Forbidden for period C in Phase 0:**

- foot-label distributions;
- success distributions;
- player-foot counts and foot-specific update opportunities;
- any other target-dependent summary.

These rules apply to intermediate tables, notebooks, reports and diagnostic outputs. Code
enforces them by reading only whitelisted fields and by storing test-period actions in a
separate file that development code does not read.

**No silent boundary change.** Later steps describe the frozen partition. A change after
development targets have been inspected must be logged with its justification and must not
use period-C target information.

**Workflow per component** (CLAUDE.md):

1. State the problem, responsibility, inputs and outputs, design principle, algorithm, and
   failure modes.
2. Write the tests first.
3. Implement.
4. The researcher predicts the results.
5. Run on real data.
6. Report.
7. Stop for review.

## 2. Minimal architecture

The architecture is functions only. One small class is allowed where it must hold state; it
is explained when introduced. Python runs in the existing `Python3_11` environment.
*As implemented in 0.1 (ENG-06, ENG-07):* `EventIdRegistry` (stateful, in `integrity.py`) and
the immutable record `MatchSchedule` (frozen dataclass, in `schedule.py`); orchestration in
`scripts/run_phase0_1.py`. Details: `docs/software_design.md`.

```
src/footedness/
  io.py          paths and JSON loading; one match file at a time; whitelisted structural fields
  integrity.py   file hashing / manifest; structural integrity checks (standard library only)
  schedule.py    match schedule, matchweek-vs-date audit, cutoff selection, period assignment
                 (not "calendar.py": that name shadows a standard-library module)
  extract.py     (0.2) ordered events -> slim rows; lineups -> appearance rows
  context.py     (0.2) prior-action / possession context from the FULL ordered stream
  geometry.py    (0.2) goal-relative direction, lateral position, distance, goal angle
scripts/         reproducible, non-interactive runners for each step (write outputs to reports/)
notebooks/       interactive exploration and interpretation only; no reusable logic
tests/           pytest on small hand-built fixtures with injected defects
reports/         one Markdown report per step; final feasibility report
data/interim/    regenerable derived tables (development and locked test partitions)
```

**Why the runners are scripts.** A plain script runs headlessly, in a fixed order, with no hidden
kernel state, so every step can be re-executed identically. Notebooks are optional and are for
exploring the outputs. *Correction 2026-12-22:* the earlier statement that `nbconvert` is not
installed was wrong. The exact snapshot (`env/pip-freeze.txt`) lists `nbconvert 7.16.4` and
`nbclient 0.11.0` in `Python3_11`. Headless notebook execution has not been tested, and the
script-runner decision does not depend on it.

**Dependencies.** Phase 0.1 uses the standard library and the existing `pytest`. Parquet
storage in 0.2 is likely to need `pyarrow`. The exact package and version will be submitted
for approval at that point.

## 3. Steps

Legend: **[E]** essential; **[O]** optional. Optional items require separate approval.

### 0.0 Project setup

- [E] `git init`. A `.gitignore` excludes:
  - raw data and regenerable interim data;
  - caches, notebook checkpoints and LaTeX build files;
  - environment-specific temporary files and credentials;
  - third-party literature.
- [E] Create the folders `src/footedness/`, `notebooks/`, `tests/`, `docs/`, `reports/`,
  `env/` and `data/interim/`.
- [E] Environment artefacts:
  - a portable `environment.yml`, hand-written with top-level dependencies;
  - an exact snapshot: `env/conda-explicit-win64.txt` and `env/pip-freeze.txt`.
- [E] Create an initial commit (approved documentation and structure) and the tag
  `study-design-v1.3`. Nothing is pushed or configured remotely.

### 0.1 Data integrity, provenance and temporal partitioning

This step uses the standard library only. It reads match metadata, lineups and events one
file at a time. Event access is limited to structural fields (id, index, period, team, event
type), and **no foot or outcome field is read**.

- [E] **Manifest** `data/manifest_2015_16.csv`: relative path, size, SHA-256, git blob
  SHA-1, and file modification time for every raw file.
- [E] **Provenance** `docs/data_provenance.md`:
  - source, retrieval method and script;
  - `data_version` and fidelity metadata;
  - the range of `last_updated` values;
  - file timestamps, treated as approximate evidence of retrieval time;
  - the limits that follow from the unrecorded upstream commit.

  No exact download date or commit is claimed without evidence.
- [E] **Integrity checks:**
  - unique match identifiers;
  - metadata, events and lineups correspond one-to-one;
  - expected match counts per league and team, and missing double round-robin fixtures;
  - event `index` continuity;
  - event UUID uniqueness within and across matches;
  - event teams agree with match metadata;
  - period structure;
  - missing metadata blocks;
  - documentation of the Ligue 1 gaps.
- [E] **Calendar audit** (per league):
  - matchweek versus chronological order;
  - fixtures played more than 7 days from their matchweek reference date (potentially
    rescheduled);
  - matchweek–date inversions;
  - boundary violations under a matchweek split (1–19 / 20–28 / 29–38);
  - differences between leagues in calendar structure.
- [E] **Temporal partitioning** (approved cohort only; the Bundesliga plays no part):
  - Candidate cutoff dates $d_1 < d_2$ whose pooled cumulative match shares are closest to
    0.50 and 0.75. A calendar date is never split.
  - Deterministic tie-break: when two dates are equally close to a target, the **earlier**
    date is chosen.
  - Assignment: A = date $\le d_1$; B = $d_1 <$ date $\le d_2$; C = date $> d_2$.
  - **Verification** that:
    - the periods are mutually exclusive;
    - their union equals the cohort;
    - no date spans two periods;
    - max(A) < min(B) and max(B) < min(C);
    - the result is unchanged when excluded competitions are present in the input.
- [E] **Outputs:**
  - `data/match_periods_2015_16.csv`: match id, competition, match date, kick-off,
    matchweek, home and away team, and period. Scheduling and identification information
    only.
  - `reports/phase0_1_integrity_calendar.md`.
- [E] **Review and freeze.** The proposed partition is reviewed by the researcher and frozen
  (decision log and git tag) **before** Phase 0.2.
- **Hands-on exercise (researcher):** implement `select_cutoff_dates` in `schedule.py`
  against tests provided in advance.
- **Predictions before the real-data results are shown:** duplicate UUIDs, index
  continuity, matchweek–date inversions, potentially rescheduled fixtures, the dates $d_1$ and $d_2$,
  and the realised shares.

### 0.2 Extraction and feature availability audit (A and B for all target-dependent content)

- [E] Build the interim tables (`matches`, `events_slim`, `actions`, `appearances`).
  Test-period actions go to a separate locked file.
- [E] **Feature audit table** `reports/feature_audit.md`, with the columns of §4.1/§4.7 and
  §4.5 of the design (information use by experiment and model).
- [E] **Pressure:**
  - verify and cite the StatsBomb `under_pressure` definition, version and encoding;
  - distributions by league, period (A/B), action group and foot (A/B).
- [E] **Pass outcome categories:**
  - inventory all categories (A/B);
  - what the recorded end location represents in each category;
  - length and direction by category and foot (A/B).

  The audit does not assume that every unsuccessful pass was intercepted or truncated.
- [E] **Foot-label availability** by outcome, pass type, play pattern, league and period
  (A/B).
- [E] **Prior-action ordering:** event `index` versus timestamp order within possessions.
- [E] **Geometry:**
  - unit tests for $\varphi$ (forward, backward, clockwise, counterclockwise, degenerate,
    and $-\pi \mapsto \pi$);
  - orientation and coordinate checks;
  - recorded versus Euclidean pass length.
- [E] **Temporal stability:** completion and conversion rates by month within A and B.
- [E] Evidence for the goalkeeper definition and set-piece scope [EV].

### 0.3 Player-level and foot-level feasibility (A and B only)

- [E] **Per player**, for Experiments 1 and 2:
  - total observations; observations per foot; attempts, successes and failures per foot
    and action group;
  - pressure and non-pressure counts; foot $\times$ pressure; foot $\times$ action group;
  - distinct matches; spatial coverage;
  - variation in pass length, and directional variation (mean resultant length and circular
    SD);
  - zero-success and zero-failure players;
  - one-foot-only players and the distribution of usage share.
- [E] **Comparable situations across feet:** the share of less-used-foot actions in zone
  $\times$ action-group cells where the more-used foot is also observed.
- [E] **Within-player contextual variation** for each random-slope candidate. This is the
  evidence for $\mathcal{S}$ [EV].
- [E] **Descriptive interaction audit (period A only)** for each candidate interaction in
  $\mathcal{C}_{\mathcal{I}}$ (§4.4):
  - conditional foot-use proportions, with observation counts per condition (for example,
    right-foot share under pressure versus not under pressure, across lateral start
    positions);
  - within-player contextual variation, and within-player conditional differences (each
    player's difference between conditions, summarised across players), shown alongside
    pooled differences. This separates within-player relationships from **composition
    effects**, where different players populate different situations.
  - contextual coverage and support (players and actions per cell);
  - descriptive visualisations.

  Raw proportion differences are not treated as formal evidence of interaction on the
  log-odds scale. There is no exhaustive search, no hypothesis testing and no model fitting.
  Football knowledge combined with this evidence justifies a small set $\mathcal{I}$, and
  the justification for each retained term is recorded in the decision log.
- [E] **Retention curves** (players and actions) for model, metric and profile eligibility,
  separately for Experiments 1 and 2.
- [E] **Selection bias:** retained versus excluded players by position, minutes, volume,
  usage share, league and team.
- [E] Less-used-foot counts per player and action group.
- The Go / Modify / No-go criteria (§10) are drafted with the researcher **before** this step
  runs.

### 0.4 Temporal evaluation feasibility (frozen partition)

- [E] Describe the frozen global-date partition alongside the matchweek split:
  - volumes per period, per league and pooled;
  - eligible cohort counts (A/B target information; C volume only);
  - players who changed team or league; cross-league ordering conflicts.
- [E] Adequacy of A $\cup$ B as the final training window, using history counts per player
  in A and B [EV].
- [E] A 60/20/20 sensitivity check on **volumes only**. It is descriptive and does not
  change the frozen partition (§8).
- [E] **Projected test coverage and sample size:** permitted test volumes combined with A/B
  rates. No formal power calculation is performed.

### 0.5 Dynamic-rating feasibility (no Elo implementation)

- [E] Update opportunities (matches with at least one attempt), per player and per
  player-foot, by action group. **Computed in A and B only.**
- [E] **Projected** update opportunities in C, from A/B per-match rates and the permitted
  per-player volume in C (no foot information from C).
- [E] The distribution of attempts per update, and how heterogeneous attempt counts affect
  the summed-residual update. $K$ is a fixed learning rate within each configuration; the
  size of an update depends on the number and direction of the accumulated residuals.
- [E] **Volatility:** $\operatorname{SD}(\Delta R) \approx K\sqrt{\sum_i E_i(1-E_i)}$,
  evaluated with heterogeneous A/B rates as stand-ins for $E_i$, for low- and high-volume
  players and illustrative $K$ values. Within-match correlation is a limitation.
- [E] The share of validation players (in B) with a static initial estimate from A. For C,
  only a projection.

### 0.6 Feasibility report

`reports/phase0_feasibility.md` contains:

- the Go / Modify / No-go matrix for Experiment 1 and Experiment 2 $\times$ short pass / long
  pass / shot $\times$ model tier;
- recommendations for the §16 [EV] items;
- whether the single season is suitable as the final dataset;
- the limitations.

## 4. Verification

- pytest on synthetic fixtures with injected defects: duplicated UUIDs, a non-contiguous
  index, a foreign team id, an inverted matchweek, same-date ties at a cutoff, and
  degenerate inputs.
- Cross-checks against facts from the initial read-only inspection:
  - 1,551 files of each type (1,517 in the cohort);
  - 377 Ligue 1 matches and three missing fixtures;
  - two matches with an empty metadata block (version and fidelity fields absent).
- Manifest hashes are spot-checked by recomputation.
- Each Phase 0 output states which partition it was computed from.
