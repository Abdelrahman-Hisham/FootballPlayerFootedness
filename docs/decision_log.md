# Decision Log

This file records methodological decisions, exclusions, environment events and test-period
unlocks.

- **Governing design:** `Study Design/Footedness_Study_Design_v1.3.md` (sections cited as §n).
- **Status values:**
  - **Confirmed**: approved by the researcher;
  - **EV**: requires development-data evidence, and is fixed before the corresponding test
    access;
  - **D2**: fixed with the Experiment 2 protocol;
  - **Superseded**: replaced by a later decision;
  - **Open**: awaiting a researcher decision.
- Entries are dated. A superseded entry is kept and points to its replacement.

## 1. Active decisions

### Governance and documentation

| ID | Date | Decision | Status | Ref. |
|---|---|---|---|---|
| GOV-01 | 2026-12-16 | The study follows the Study Design lineage. The preferred-foot identification question of `Proposal/main_modified_revised.tex` is parked and is not reconciled with the current design. | Confirmed | §1 |
| GOV-02 | 2026-12-17 | Study Design v1.3 is the governing reference. v1.1 and v1.2 are retained unchanged for traceability only. | Confirmed | Document control |
| GOV-03 | 2026-12-17 | The v1.3 Markdown is the single source, and the PDF is generated from it with pandoc and pdflatex, so the content is identical. | Confirmed | — |

### Data and cohort

| ID | Date | Decision | Status | Ref. |
|---|---|---|---|---|
| DAT-01 | 2026-12-16 | StatsBomb Open Data 2015/16 (men) is the primary feasibility dataset. Its suitability as the final dataset is assessed in Phase 0. | Confirmed | §3 |
| DAT-02 | 2026-12-16 | The Bundesliga is excluded: 34 matches, all involving Bayer Leverkusen (a single-club panel). | Confirmed | §3 |
| DAT-03 | 2026-12-16 | Results are reported per league and pooled. | Confirmed | §3 |
| DAT-04 | 2026-12-16 | Three Ligue 1 fixtures are absent upstream (Bastia v Gazélec Ajaccio MW14; Saint-Étienne v PSG MW23; Troyes v Bordeaux MW36). They are documented, and the reason is to be verified. | Confirmed (reason [V]) | §3 |
| DAT-05 | 2026-12-17 | Units of analysis: outfield players; passes and shots with a left- or right-foot label. Throw-ins, actions without a foot label and penalties are excluded. Set-piece scope and the goalkeeper definition are EV. | Confirmed / EV | §3 |

### Experiment 1: foot selection

| ID | Date | Decision | Status | Ref. |
|---|---|---|---|---|
| E1-01 | 2026-12-17 | The estimand is the conditional usage probability $\Pr(F=1 \mid \mathbf{x}, p)$, coded right foot = 1. It is associational, not pre-action forecasting. | Confirmed | §2 |
| E1-02 | 2026-12-17 | RQ1: "To what extent do contextual and action-specific characteristics improve the estimation of individual players' foot-use probabilities, and does accounting for player-specific contextual effects provide additional predictive value?" | Confirmed | §2 |
| E1-03 | 2026-12-17 | Predictors: start location and spatial features; observed pass length and goal-relative direction; native `under_pressure`; play pattern; prior action in the possession; action group (short/long by observed length). Observed and intended characteristics are distinguished throughout. | Confirmed | §4 |
| LBL-01 | 2026-12-21 | Label rules are experiment- and model-specific (design §4.5; this replaces the earlier blanket exclusion of foot labels). Experiment 1: training-window foot labels are permitted for fitting and for H0/H1; no foot label from an evaluation match enters any predictor or baseline; observed action characteristics are permitted. $q$: excludes foot, player identity, outcome, recipient, receipt and observed endpoint information. B3/B5: the observed foot of the predicted action is required to select the foot-specific effect or rating; success is the target, conditional on foot and action group. Pre-match ratings are separated from action-specific information. | Confirmed | §4.5, §11 |
| E1-04 | 2026-12-17 (revised 2026-12-21) | Excluded from Experiment 1 predictors: foot labels from evaluation matches (see LBL-01); `pass.technique` and the inswinging/outswinging flags; `statsbomb_xg`; freeze frames and 360 data; recipient, receipt and outcome. | Confirmed | §4.5 |
| E1-05 | 2026-12-17 | M1.k has a partially pooled intercept $\nu_p \sim N(0,\sigma_\nu^2)$. M2.k adds slopes $\boldsymbol\beta + \mathbf{b}_p$ with $b_{p,j} \sim N(0,\sigma_{b,j}^2)$: a separate variance for each slope, a diagonal covariance, and random slopes only on a small set $\mathcal{S}$. | Confirmed | §5.1 |
| E1-06 | 2026-12-17 | The random-slope set $\mathcal{S}$ is chosen from development feasibility evidence before model evaluation. Candidates: pressure, long-pass indicator, lateral start position, direction. | EV | §5.1 |
| E1-07 | 2026-12-17 | The "both feet in the fit period" requirement is removed for model fitting, because partial pooling handles one-sided players. One-sidedness is reported as strata. | Confirmed | §5.1, §10 |
| E1-08 | 2026-12-17 | $\mathcal{F}_4$ (F4) is a prespecified, small interaction set $\mathcal{I}$ drawn from: pressure × lateral position, pressure × length, pressure × direction, lateral position × direction. Main effects are kept. The set is valid for passes only and fixed before model evaluation, not by validation search. Interactions (fixed effects) are distinct from random slopes. Justification combines football knowledge with a descriptive interaction audit on period A (Phase 0.3): conditional proportions and counts, within-player variation and conditional differences, coverage and support, and visualisations. Composition effects are separated from within-player relationships. No formal interaction claims, testing or model fitting. Each retained term's justification is recorded here. | Confirmed (set $\mathcal{I}$: EV) | §4.4 |
| E1-09 | 2026-12-17 | Redundancy rules: M2.k is fitted only if $\mathcal{S}_k \neq \emptyset$; step 4 is omitted if $\mathcal{I} = \emptyset$; "final" denotes the highest non-redundant step. | Confirmed | §5.1 |
| E1-10 | 2026-12-17 | Goal-relative direction: $\mathbf{g} = (120-x_s, y_s-40)$, $\mathbf{v} = (x_e-x_s, y_s-y_e)$, $\varphi = \operatorname{atan2}(\mathbf{g}\times\mathbf{v}, \mathbf{g}\cdot\mathbf{v}) \in (-\pi,\pi]$. Zero means towards the goal centre. Positive is counterclockwise relative to the goal vector, with no assumption about body orientation. $-\pi$ is mapped to $\pi$. It is undefined if $\lVert\mathbf{v}\rVert=0$ or $\lVert\mathbf{g}\rVert=0$. Models use sine and cosine encoding. Circular measures describe variation. Unit tests are required. | Confirmed | §4.3 |
| E1-11 | 2026-12-17 | Baselines: $H0 = (N_R+0.5)/(N+1)$; $H1_{p,a} = (N_{R,a}+0.5)/(N_a+1)$, falling back to H0 if $N_a = 0$. H0 is not a prior inside H1, and nothing is tuned. | Confirmed | §5.1 |
| E1-12 | 2026-12-17 | Comparisons, all reported regardless of result. Primary: M2_final vs H1. Explanatory: M1_final vs H1 and M2_final vs M1_final. M1 vs H1 is interpreted as the overall improvement of the contextual model over historical estimation, not exclusively as a feature effect. Non-significance is not equivalence. | Confirmed | §6.1 |
| E1-13 | 2026-12-17 | If no random slope is supported ($\mathcal{S} = \emptyset$), M2 is not fitted. M1_final vs H1 is retained and the limitation is documented. | Confirmed | §5.1, §6.1 |

### Experiment 2: foot-specific proficiency

| ID | Date | Decision | Status | Ref. |
|---|---|---|---|---|
| E2-01 | 2026-12-16 | The B0–B5 ablation is retained, with the 2×2 static/dynamic × player/foot core. All context-adjusted models share $q$ and the backbone $\sigma(\operatorname{logit} q + \eta)$. | Confirmed | §5.2, §6.2 |
| E2-02 | 2026-12-17 | B3: $\sigma(\operatorname{logit} q + \theta_p + \delta_{p,f})$, with $\theta_p \sim N(0,\sigma_\theta^2)$ and $\delta_{p,f} \sim N(0,\tau^2)$. Independent and zero-centred; separate left and right deviations; variance components estimated from training data. | Confirmed | §5.2 |
| E2-03 | 2026-12-17 | Initialisation: B4 $R_{p,0} = \hat\theta_p$; B5 $R_{p,f,0} = \hat\theta_p + \hat\delta_{p,f}$. Ratings are updated forward only from the end of the static fit window. | Confirmed | §5.2 |
| E2-04 | 2026-12-17 | Elo: one update per match with the summed residual $K\sum(S-E)$, the gradient of the match Bernoulli log-likelihood. $K$ is the fixed learning rate within each selected configuration; the magnitude of the rating update depends on the number and direction of the accumulated residuals (wording corrected 2026-12-21). Pre-match ratings are fixed within a match. $K$ is tuned per action group × dynamic model on validation, with $K = 0$ in the grid. Nesting at $K = 0$ is verified numerically. Event-wise updating is not used. | Confirmed | §5.2 |
| E2-05 | 2026-12-17 | The volatility approximation $\operatorname{SD}(\Delta R) \approx K\sqrt{\sum E(1-E)}$ assumes conditional independence. Within-match correlation is a limitation. Empirical residual covariance may be described. No covariance-adjusted updates. | Confirmed | §5.2 |
| E2-06 | 2026-12-17 | Difficulty model $q$: event data only, adapting Szczepański & McHale (passes) and Fernández et al. App. 5 (shots). It excludes player, foot, outcome, receipt and end locations, including observed length and direction. | Confirmed (feature list: D2; references [V]) | §5.2 |
| E2-07 | 2026-12-17 | B0 uses Jeffreys smoothing $(N_S+0.5)/(N+1)$. | Confirmed | §5.2 |
| E2-08 | 2026-12-17 | The mean $S - q$ is reported as a descriptive benchmark only. | Confirmed | §5.2 |
| E2-09 | 2026-12-17 | Designation of the primary Experiment 2 comparison. | D2 | §6.2 |
| E2-10 | 2026-12-21 | The uncertainty method for final dynamic ratings is deferred to the Experiment 2 protocol. Static intervals are not assumed valid after sequential updates. Without a defensible method, dynamic ratings are reported as point estimates. Individual inferences that need intervals, including proficiency equivalence, use the static hierarchical model (B3). | D2 / Confirmed | §9.3, §15 |

### Features

| ID | Date | Decision | Status | Ref. |
|---|---|---|---|---|
| FEA-01 | 2026-12-17 | Pressure is the native StatsBomb `under_pressure` flag on the action event, with no reconstruction. An absent key is coded 0. The definition, version and encoding are to be verified and cited. | Confirmed (definition [V]) | §4.3 |
| FEA-02 | 2026-12-17 | All pass outcome categories are audited in Phase 0.2. The study does not assume every unsuccessful pass was intercepted or truncated. The treatment of non-standard categories is EV. | Confirmed / EV | §4.6 |

### Temporal design, statistics and eligibility

| ID | Date | Decision | Status | Ref. |
|---|---|---|---|---|
| TMP-01 | 2026-12-16 | Within-season A/B/C evaluation, reported as a narrower, short-horizon question. | Confirmed | §8 |
| TMP-02 | 2026-12-16 | Periods are set by global calendar-date cutoffs (≈50/25/25 of pooled matches), with no date split across periods. The matchweek split is used for comparison only. Cutoff dates are determined under TMP-04. | Confirmed | §8 |
| TMP-04 | 2026-12-21 | Partition order: (1) cutoffs from match dates and counts only (Phase 0.1); (2) A, B and C are reviewed and frozen before any target-dependent analysis; (3) foot and outcome analyses use A and B only; (4) C is projected from A/B plus permitted volume; (5) actual foot-specific C counts only after protocol freeze and target unlock. Tie-break: the earlier date. Boundaries: A ≤ $d_1$ < B ≤ $d_2$ < C. The frozen boundary is not redefined after development targets have been inspected unless documented, without using C targets. | Confirmed | §8, §11 |
| TMP-05 | 2026-12-21 | Permitted test-volume information in Phase 0: numbers of matches, players appearing, and actions per action group (overall and per player), without distinguishing foot or outcome. Player-foot counts and foot-specific update opportunities are computed only in A and B. | Confirmed | §11 |
| TMP-03 | 2026-12-17 | A ∪ B is the preferred final training window, subject to Phase 0.4. Only one final window is used. | Confirmed / EV | §8 |
| STA-01 | 2026-12-17 | The primary metric is player-macro log loss, in both experiments. Secondary: event-level log loss, macro Brier score, calibration and usage-share MAE (Experiment 1). | Confirmed | §9.1 |
| STA-02 | 2026-12-17 | Paired player-cluster bootstrap: players resampled with replacement, n = number of eligible players, 10,000 replicates, 95 % percentile intervals, fixed and documented seed, pairing and multiplicities kept, frozen predictions, no refitting. No other bootstrap configurations. | Confirmed | §9.2 |
| STA-03 | 2026-12-17 | Uncertainty in aggregate performance (bootstrap) is kept separate from uncertainty in individual estimates (from the hierarchical models; method EV). | Confirmed / EV | §9.3 |
| STA-05 | 2026-12-21 | Numerical stability: theoretical probabilities lie strictly in (0, 1), but floating-point evaluation can saturate. Use stable logistic and log-loss implementations; log loss is computed from logits as $\operatorname{softplus}(z) - Yz$. Test with extreme values, and explain the instability and the remedy when implemented. | Confirmed | §9.1 |
| STA-04 | 2026-12-17 | The statistical analysis plan is frozen and git-tagged before each experiment's test unlock. | Confirmed | §9.4 |
| ELI-01 | 2026-12-17 | There are three eligibility levels (model, metric, profile), with thresholds set from development data and retention curves. The Woolf standard error is not used as a criterion. "Less-used foot" replaces "weak foot". | Confirmed (thresholds EV) | §10 |

### Execution, protection and application

| ID | Date | Decision | Status | Ref. |
|---|---|---|---|---|
| EXE-01 | 2026-12-17 | Sequential execution: Phase 0 (shared), then Experiment 1 completed and frozen (including Methods and Results drafts), then Experiment 2 modelling. | Confirmed | §13 |
| EXE-02 | 2026-12-17 | Test-target protection: Phase 0 reports test volume only; test data are stored separately; unlock happens once per experiment and is logged in Section 4; Experiment 2 outcomes are not loaded during the Experiment 1 test evaluation. | Confirmed | §11 |
| APP-01 | 2026-12-17 | Profile flag for an underused less-used foot requires all of: adequate absolute performance, usage asymmetry, proficiency equivalence within a prespecified margin, contextual overlap, and sufficient precision. External comparison (Football Manager, video) is optional and deferred. | Confirmed (criterion and margin EV) | §15 |

### Engineering

| ID | Date | Decision | Status | Ref. |
|---|---|---|---|---|
| ENG-01 | 2026-12-16 | Use the existing `Python3_11` conda environment. Packages are installed only after the exact changes are approved. Keep a portable `environment.yml` and an exact snapshot (`conda list --explicit` and `pip freeze`). | Confirmed | §14 |
| ENG-02 | 2026-12-16 | Local git, with raw and derived data excluded. This is a separate setup step (Phase 0.0), not yet executed. *Status update 2026-12-22:* executed on 2026-12-21 (initial commit `3a35675`, tag `study-design-v1.3`; no remote). "Derived data excluded" applies to bulk interim tables (`data/interim/`); small schedule-only and provenance artefacts (`data/manifest_2015_16.csv`, `data/match_periods_2015_16.csv`) are versioned, because the partition freeze is recorded by a git tag. | Confirmed; executed | §14 |
| ENG-03 | 2026-12-17 | Phase 0 architecture: functions, not classes. Context features are derived from the full ordered event stream before filtering. Appearance and match tables are kept. | Confirmed; refined by ENG-06 | `docs/phase0_plan.md` |
| ENG-04 | 2026-12-17 | **Environment event (unapproved).** During the check for a PDF toolchain, `kpsewhich` lookups triggered MiKTeX's on-the-fly installer, which is enabled in this installation (`[MPM]AutoInstall=1`). It installed five LaTeX packages: `footnotehyper`, `mdwtools`, `bookmark`, `xurl`, `selnolig`. They were installed between 17:16 and 17:17 on 2026-12-17, without prior approval. All later LaTeX runs used `--disable-installer`. The Python environment is unaffected. To revert: `mpm --uninstall=footnotehyper,mdwtools,bookmark,xurl,selnolig`; the v1.3 PDF build would then fail. | Closed 2026-12-21 (see ENG-05) | — |
| ENG-06 | 2026-12-22 | Refines ENG-03 (functions remain the default) with two justified exceptions in Phase 0.1: `MatchSchedule`, an immutable record (frozen dataclass) without behaviour; and `EventIdRegistry`, a stateful context manager over a temporary SQLite database for the cross-match UUID check. Rationale: `docs/software_design.md` (SD-01, SD-02). | Confirmed | `docs/software_design.md` |
| ENG-07 | 2026-12-22 | Phase 0.1 code layout as implemented: `src/footedness/{io,integrity,schedule}.py` (standard library only); orchestration in `scripts/run_phase0_1.py`; pytest configured through `pyproject.toml` (`pythonpath = ["src"]`), with no package installation. | Confirmed | `docs/software_design.md` |
| ENG-05 | 2026-12-21 | The researcher retrospectively approved keeping the five MiKTeX packages from ENG-04. Nothing is uninstalled, upgraded or installed. Prevention: MiKTeX on-the-fly installation is disabled in the user configuration (`initexmf --set-config-value=[MPM]AutoInstall=0`; revert with `=1`), and every LaTeX compilation also passes `--disable-installer`. | Confirmed | — |

## 2. Superseded decisions

| Superseded | Date | Replaced by |
|---|---|---|
| v1.2: cross-season A/B/C over at least three seasons; refit on B alone | 2026-12-16 | TMP-01, TMP-03 |
| v1.2: women's league (WSL) pilot as the data example | 2026-12-16 | DAT-01 |
| v1.2: left foot coded 1 | 2026-12-17 | E1-01 |
| v1.2: per-player unpenalised intercept; L2 on slopes towards zero | 2026-12-17 | E1-05 |
| v1.2: both labels required in the fit period for the main comparison | 2026-12-17 | E1-07 |
| v1.2: F4 = shot × pressure, shot × distance | 2026-12-17 | E1-08 |
| v1.2: macro Brier score as the primary metric | 2026-12-17 | STA-01 |
| v1.2: Elo ratings start at zero in the fit period | 2026-12-17 | E2-03 |
| v1.2: smoothing "to be prespecified" | 2026-12-17 | E1-11, E2-07 |
| Phase 0 Rev. 1, D2: per-league matchweek split | 2026-12-16 | TMP-02 |
| Phase 0 Rev. 3: strict pre-action objective and a strict/augmented branch | 2026-12-17 | E1-01, E1-03 |
| Phase 0 Rev. 3: H1 grouped by pre-action information only | 2026-12-17 | E1-11 |
| Phase 0 Rev. 3: pressure timing check via linked Pressure events | 2026-12-17 | FEA-01 |
| Phase 0 Rev. 3: aggregate by-foot counts for the test period | 2026-12-17 | EXE-02 |
| Consolidation draft: Beta-binomial shrinkage with tuned prior strength (P6) | 2026-12-17 | E1-11, E2-07 |
| Consolidation draft: common slope variance $\sigma_b^2$ | 2026-12-17 | E1-05 |
| Consolidation draft: Woolf standard error as a reliability proxy | 2026-12-17 | ELI-01 |
| Consolidation draft: two-way (pigeonhole) bootstrap mentioned as an alternative | 2026-12-17 | STA-02 |
| Consolidation draft: "projected test power" | 2026-12-17 | `docs/phase0_plan.md` §0.4 (projected coverage and sample size) |
| E1-04 original wording: "`body_part` of any event in the match" excluded. It was too broad: it ignored the legitimate use of training-window labels in Experiment 1 and of the observed foot in B3/B5. | 2026-12-21 | LBL-01, revised E1-04 |
| Design §8 / TMP-02: final cutoff dates fixed "from Phase 0 evidence" | 2026-12-21 | TMP-04 (dates and counts only; frozen before target analysis) |
| Design §5.2 wording that the Elo step size scales with the number of attempts | 2026-12-21 | E2-04 (fixed learning rate $K$; the update magnitude depends on the accumulated residuals) |

### Phase 0.1 milestone

| Id | Date | Decision / event | Status | Ref. |
|---|---|---|---|---|
| PH0-01 | 2026-12-22 | Phase 0.1 integrity and calendar audit executed (`scripts/run_phase0_1.py`). A **candidate** A/B/C partition from global date cutoffs (targets 0.50/0.75, TMP-02/TMP-04) is in `data/match_periods_2015_16.csv`; report: `reports/phase0_1_integrity_calendar.md`. Audit parameters (descriptive only): seven-day tolerance for flagging fixtures far from their matchweek reference date (potentially rescheduled; not a confirmed rescheduling); matchweek comparison split 1–19/20–28/29–38. **Not frozen:** the freeze requires the researcher's review, a status change here and the git tag. | Candidate, pending review and freeze | §8, TMP-04 |
| PH0-02 | 2026-12-25 | The researcher reviewed the Phase 0.1 summary. Approved: a local commit of the Phase 0.1 work and a reproducibility rerun from the committed code. **Accepted** the competition-level imbalance of the candidate partition (A share 47.89–52.63%) as a reasonable consequence of the prespecified global chronological cutoffs; the global cutoff procedure stays unchanged and is not adjusted per league. This is **not** approval of the freeze, and not of Phase 0.2. | Recorded | PH0-01, TMP-04 |
| PH0-03 | 2026-12-25 | **Known data issue:** match 3825848 (La Liga, candidate period A) has two events (index 2590–2591) labelled period 1 inside the second half. Raw data preserved; not corrected, not excluded. An explicit handling rule (ordering, previous action, period boundaries, possession context, time differences) is required **before Phase 0.2 feature extraction**. Evidence: Phase 0.1 report §5.3. | Open: rule to be decided in Phase 0.2 | §11 |
| PH0-04 | 2026-12-25 | **Known data issue:** matches 3878540 (Serie A) and 3900563 (Ligue 1), both candidate period A, have an empty `metadata` block (data version and fidelity unknown). Not assumed incompatible or compatible; coordinate format and attribute availability to be checked from their event data in Phase 0.2. Evidence: Phase 0.1 report §5.2. | Open: check in Phase 0.2 | §3 |

## 3. Decisions awaiting development-data evidence

See §16 of the design. They are recorded here when fixed, each with the evidence it was based
on.

## 4. Test-period unlock record

| Experiment | Date | Protocol tag | Notes |
|---|---|---|---|
| Experiment 1 | — | — | not unlocked |
| Experiment 2 | — | — | not unlocked |
