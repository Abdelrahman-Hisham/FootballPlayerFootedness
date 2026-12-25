# Software design notes

| Field | Value |
|---|---|
| Purpose | A record of the software engineering decisions in this repository and why they were made |
| Scope | The implementation only. The research design is in `Study Design/Footedness_Study_Design_v1.3.md`, and decisions are recorded in `docs/decision_log.md` |
| Status | Living document: updated when an important engineering decision is made |
| Last updated | 2026-12-22 (Phase 0.1) |

---

## 1. Module responsibilities

```
data/statsbomb_2015_16/ (raw, read-only)
        │
        ▼
src/footedness/io.py ──► structural records ──► integrity.py (checks, hashing)
        │                                     └► schedule.py  (calendar, partition)
        ▼
scripts/run_phase0_1.py (orchestration: calls the modules, writes artefacts)
        │
        ▼
data/manifest_2015_16.csv · data/match_periods_2015_16.csv · reports/*.json|md
```

| Unit | Responsibility | Boundary: it does **not** |
|---|---|---|
| `io.py` | Builds raw-file paths. Loads match metadata. Loads event files one match at a time and **projects** each event onto `STRUCTURAL_EVENT_FIELDS` (id, index, period, time, team id, type name). | Check data, decide anything scientific, or write files. |
| `integrity.py` | Content digests for the manifest. Pure structural checks: ids, index contiguity, teams, periods, fixtures, metadata blocks. `audit_match_events` combines the per-match checks. `EventIdRegistry` checks ids across matches. | Read raw files (apart from hashing), repair data, or print. Each check reports and nothing more. |
| `schedule.py` | `MatchSchedule` records. Calendar audit. The partition rule: `select_cutoff_dates`, `assign_period_by_cutoffs`, `verify_partition`, `summarise_partition`. | Read files, or see events, foot labels or outcomes. |
| `scripts/run_phase0_1.py` | The orchestration layer. It calls the modules in order, applies a "blocking problem" gate before writing the partition, and writes the artefacts and the JSON results. | Contain scientific definitions. Every rule it uses is in a tested module. |
| `tests/` | Specifies and verifies each function on small synthetic inputs. | Touch the real data (see Section 6). |

**How separation of concerns is applied.** Reading, checking and deciding are kept apart. The
partition rule therefore does not depend on how files are stored, and the checks can be tested
without files. Each module has one reason to change (the single responsibility principle):
`io.py` changes if the raw layout changes; `schedule.py` changes only if the approved partition
definition changes, and that requires a decision-log entry.

**Why a script for orchestration rather than a notebook.** It runs headless and gives the same
result on every run, with no hidden kernel state. Notebooks remain for exploration.

## 2. Data classes and data contracts

`MatchSchedule` is a `@dataclass(frozen=True)` with typed fields: match id, competition, date,
kick-off, matchweek, teams.

- **Why a record instead of the raw dict.**
  - Raw metadata is nested JSON (`record["home_team"]["home_team_id"]`). The knowledge of that
    nesting is confined to one function, `schedule_from_metadata`. Everything downstream uses
    `row.home_team_id`.
  - If StatsBomb's layout changes, only that function changes.
- **One object per observation.** Each `MatchSchedule` instance represents one match. A list of
  them represents the cohort.
- **Data contract.**
  - The class definition states which fields exist and their types. Type annotations document
    the contract and let editors and type checkers catch misuse.
  - Python does **not** enforce them at run time.
  - The projected event dict from `io.project_event_structure` is a second, informal contract:
    exactly the keys in `STRUCTURAL_EVENT_FIELDS`. A test enforces it.
- **Information-access rules.**
  - A field that does not exist cannot be used by accident. `MatchSchedule` has no score.
  - Projected events have no `body_part`, `outcome`, `under_pressure`, `pass` or `shot`.
  - Phase 0.1 code therefore cannot compute foot or outcome statistics, for period C or any
    other period.
  - This is *least privilege* enforced by the data structure, not by discipline.
- **Frozen: motivation and limits.**
  - `frozen=True` raises an error on attribute assignment (`row.match_date = ...`), so a
    schedule record cannot be changed after the partition has used it. Frozen instances are
    also hashable.
  - Immutability is **shallow**. A frozen dataclass holding a list or dict still allows
    `row.some_list.append(...)`.
  - `MatchSchedule` holds only immutable values (int, str, `date`, `None`), so in this case it
    is effectively immutable. That would no longer hold if a mutable field were added.

## 3. Stateful classes and resource management: `EventIdRegistry`

- **Why state is needed.**
  - Within one match, duplicate ids can be found with a pure function.
  - *Across* matches, every match's ids must be compared with those of all earlier matches.
    Something has to remember what has been seen between calls. That memory is state.
- **Why an object.** The state (an open database connection and its table) and the operations on
  it (`add_match`, `count`, `find_cross_match_duplicates`, `close`) belong together. A class
  bundles them, so the caller holds one object instead of passing a connection around.
- **Why SQLite rather than a Python `set`.**
  - The 1,551 downloaded matches contain 5,436,699 events (Phase 0.1 audit). A set of that many 36-character strings
    needs roughly 0.5 GB of RAM.
  - `sqlite3.connect("")` creates a private *temporary on-disk* database. The data stays on
    disk, and the duplicate query (`GROUP BY … HAVING COUNT(DISTINCT match_id) > 1`) runs inside
    SQLite.
  - **Trade-off:** it is slower than a set because of the disk writes and the index build, but
    memory stays small and bounded. `sqlite3` is in the standard library, so there is no new
    dependency. Tests use `":memory:"`.
- **Why one connection for the whole run.** All matches must be in the *same* database for the
  cross-match query to see them. Opening a connection per match would lose the earlier data.
- **Context manager.**
  - `with EventIdRegistry() as registry:` opens the connection (`__init__`).
  - `__exit__` calls `close()` however the block ends: normally, by `return`, or by an
    exception. It does not suppress the exception.
  - Closing deletes the temporary database.
- **Lifetime.** The registry and everything stored in it live exactly as long as the `with`
  block in `audit_events`. Nothing persists after the run; the results are copied into the JSON
  before the block ends.
- **Input contract.**
  - `add_match` accepts valid UUID strings only. Anything else raises `ValueError` *before*
    inserting, so invalid ids are neither stored nor dropped without notice.
  - Missing and malformed ids are counted separately by `check_event_ids`.
- **Statefulness versus dataclasses.**
  - *Stateful* describes behaviour: the object remembers across calls. A *dataclass* is a Python
    mechanism for declaring classes from typed fields.
  - The two are independent. A dataclass can be mutable and stateful, and a hand-written class
    can be immutable. Here `MatchSchedule` is a frozen dataclass without behaviour, and
    `EventIdRegistry` is a regular class with state.

## 4. Interfaces and dependency boundaries

- **Interface as a contract.**
  - Each public function's interface is its signature (parameter and return types) plus its
    docstring: what it accepts, returns and raises, and its assumptions.
  - Example: `check_event_teams(event_team_ids, expected_team_ids) -> dict` with three documented
    keys. Callers depend on that contract, not on how the function works.
- **Explicit Python mechanisms** (`abc.ABC`, `typing.Protocol`) formalise interfaces that
  *several interchangeable implementations* must share. Phase 0.1 has no such case: there is one
  loader, one registry and one partition rule. Adding them would be unnecessary abstraction
  (YAGNI). They may become relevant in the modelling phases, for example interchangeable models
  sharing `fit` and `predict`.
- **Dependency direction.**
  - `integrity.py` and `schedule.py` import only the standard library. They do not import
    `io.py` or each other, and they receive plain data.
  - Only the orchestration script imports all three. This keeps coupling low: each module can
    be tested and changed alone.
- **Explicit dependencies.**
  - Paths and parameters are function arguments or named constants in the script
    (`RESCHEDULE_TOLERANCE_DAYS`, `MATCHWEEK_SPLIT`, `CUMULATIVE_TARGETS`).
  - There are no hidden globals, and no configuration read from the environment.

## 5. Numerical correctness: `select_cutoff_dates`

- **Objective.**
  - Let the cohort's distinct match dates be d₁ < … < d_D, with c_j matches on or before d_j
    and N matches in total.
  - For each target t, choose j* = argmin_j |c_j/N − t|. An exact tie goes to the smallest j,
    the earlier date.
  - The cutoff is the last date of the earlier period, so whole dates are never split.
- **The floating-point problem.**
  - 0.7, 0.8 and 0.9 have no exact binary representation. In Python
    `0.8 − 0.7 = 0.10000000000000009` but `0.9 − 0.8 = 0.09999999999999998`.
  - A float comparison would therefore resolve a true tie (shares 0.7 and 0.9, target 0.8) in
    favour of the *later* date. Test `test_tie_is_exact_not_floating_point` covers this.
- **Representation used.**
  - Each target is converted with `Fraction(str(t))`, the exact decimal the user wrote
    (0.8 → 4/5). `Fraction(0.8)` would capture the binary value, which is slightly above 4/5,
    and the tie would be lost again.
  - With t = p/q, the distance |c_j/N − p/q| is compared through the integer |c_j·q − N·p|. That
    is the same quantity multiplied by the positive constant N·q, so the ordering is unchanged
    and no rounding occurs.
- **Why the earlier date on ties.** A deterministic rule is required for reproducibility. The
  earlier date is the conservative choice: it never moves a match into an earlier training
  period because of a tie.
- **Complexity.**
  - Counting is O(n) for n matches, and sorting the distinct dates is O(D log D).
  - Selection is O(K·D) for K targets.
  - For the 1,517 cohort matches (D in the low hundreds) this is negligible.
  - A binary search (O(K log D)) would be possible but is unnecessary.

## 6. Testing strategy

| Kind | Example | Establishes | Cannot establish |
|---|---|---|---|
| Unit tests | `test_round_robin_complete_and_with_gap` | A function meets its contract on known inputs | That the contract is the right one for the data |
| Edge-case tests | empty input, a single date, invalid targets, exact ties | Defined behaviour at the boundaries | Every possible boundary |
| Regression tests | empty event file; absent team; invalid ids rejected by the registry | A defect found once stays fixed | Defects not yet found |
| Specification tests written first | `tests/test_select_cutoff_dates.py` | The behaviour was agreed before the code existed | Hidden assumptions shared by test and code |
| Synthetic data | hand-made fixtures, `tmp_path` raw directories | Inputs whose correct output is known exactly | Real-data quirks |
| Integration checks | `verify_partition` on the real output; cohort-independence check in the runner | The pieces fit and the invariants hold on the real data | That the source data are correct |
| Real-data audit | `scripts/run_phase0_1.py` | What the actual files contain: counts, gaps, anomalies | Correctness of the provider's labels, or anything outside the structural fields |

Tests never read `data/statsbomb_2015_16/`. Real data are examined only by the audit script,
which uses the restricted representations.

## 7. Future maintenance

Add an entry here when an engineering decision has lasting consequences (a new class, storage
format, dependency, or architectural boundary). Use this template:

> **Problem** · **Adopted solution** · **Motivation** · **Alternatives considered** · **Trade-offs**

Do not copy research decisions here; reference the decision-log id instead.

### Decision entries

| Id | Problem | Solution | Alternatives | Trade-offs |
|---|---|---|---|---|
| SD-01 | Cross-match UUID check over about 5.3M ids | `EventIdRegistry` (temporary on-disk SQLite, context manager) | in-memory `set` | slower, but bounded memory and no new dependency |
| SD-02 | Prevent target information reaching Phase 0.1 code | Whitelisted structural projection in `io.py`; `MatchSchedule` without scores | Rely on discipline in each function | parses full JSON then discards; access is restricted by construction |
| SD-03 | Exact ties in cutoff selection | `Fraction(str(t))` with integer comparison | float comparison; tolerance `ε` | exact and simple; a tolerance would need an arbitrary `ε` |
| SD-04 | Running tests without installing the package | `pyproject.toml` with `pythonpath = ["src"]` for pytest; the runner adds `src/` to `sys.path` | `pip install -e .` (changes the environment) | no packaging metadata yet; revisit if the package is distributed |
