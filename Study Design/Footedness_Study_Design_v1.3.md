---
title: "Adding Context to Player Footedness"
subtitle: "Study Design v1.3: context-dependent foot usage and context-adjusted foot-specific proficiency"
author: "Abdelrahman H. M. Abdelsamad, Chair of Sports Analytics, Saarland University"
date: "17 December 2026 (final corrections 21 December 2026)"
---

# Document control

| Item | Value |
|---|---|
| Version | 1.3 (consolidated design) |
| Date | 17 December 2026; final corrections 21 December 2026 (same version) |
| Status | Approved scientific design (final review 21 December 2026); Phase 0 in progress |
| Supersedes | Study Design v1.2 (16 December 2026) |
| Previous versions | `Footedness_Study_Design_v1.1.pdf` and `Footedness_Study_Design_v1.2.pdf`, retained unchanged in `Study Design/` |
| Decision history | `docs/decision_log.md` |
| Phase 0 implementation plan | `docs/phase0_plan.md` |

This document is self-contained. It replaces v1.2 as the governing methodological
reference. Appendix A summarises the changes from v1.2.

**Status labels.** Every decision that is not settled is labelled:

- **[EV]**: requires empirical evidence from *development data only* (periods A and B,
  Section 8). It must be fixed before any test-period result for the corresponding
  experiment is accessed.
- **[D2]**: fixed when the Experiment 2 protocol is frozen, after Experiment 1 is complete
  (Section 13).
- **[V]**: a fact or reference that must be verified before it is used in a manuscript.

All unlabelled statements are confirmed decisions.

**Notation.**

| Symbol | Meaning |
|---|---|
| $i$ | an action (pass or shot attempt) |
| $p = p(i)$ | the player performing action $i$ |
| $m = m(i)$ | the match containing action $i$ |
| $a = a(i)$ | action group: short pass, long pass, shot |
| $F_i \in \{0,1\}$ | executing foot; $F_i = 1$ right foot, $F_i = 0$ left foot |
| $f = f(i) \in \{\mathrm{L},\mathrm{R}\}$ | executing foot as a label (Experiment 2) |
| $S_i \in \{0,1\}$ | success of action $i$ (Section 4.6) |
| $q_i$ | context-based success probability (difficulty model, Section 5.2) |
| $\mathcal{F}_1,\dots,\mathcal{F}_4$ | cumulative feature sets F1–F4 of Experiment 1 (Section 4.4) |
| $\mathbf{x}_{k,i}$ | feature vector of action $i$ under feature set $\mathcal{F}_k$ |
| $x_s, y_s, x_e, y_e$ | start and end coordinates of an action (Section 4.2) |
| $\ell, d, \gamma, L, \varphi, u$ | lateral start position, distance to goal, shot goal angle, observed pass length, goal-relative pass direction, pressure flag (Section 4.3) |
| $c$ | short/long pass-length threshold |
| $\mathcal{I}$, $\mathcal{S}$ | interaction set ($\mathcal{F}_4$) and random-slope set (M2) |
| $\alpha, \nu_p, \boldsymbol{\beta}_k, \mathbf{b}_p$ | Experiment 1: intercept, player intercept deviation, shared slopes, player slope deviations |
| $\theta_p, \delta_{p,f}$ | Experiment 2: general player ability, foot-specific deviation |
| $R, K, E_i$ | Elo rating, step size, expected success probability |
| $\sigma(z) = 1/(1+e^{-z})$ | logistic function; $\operatorname{logit}$ is its inverse |
| A, B, C | fit, validation and test periods (Section 8) |

# 1 Scientific motivation and research gap

This study belongs to the research direction of **player strength estimation**. Its unit
of scientific interest is the **individual player**.

Footedness in football has mainly been studied at the level of the player label: a
preferred foot, or the share of actions executed with each foot. Studies of professional
matches relate foot use to position, pitch zone and distance to goal, mostly by comparing
groups [1]–[4]. Player-level summaries of event data characterise individual playing
style [5], [6]. However, they have not been used to model *which foot a given player uses
in a given situation*.

Event data that record the executing foot of every pass and shot allow two individual-level
questions:

1. Does a player's foot use depend on the situation, and do players differ in how their foot
   use depends on the situation?
2. Does a player's success differ between feet once the difficulty of each action is
   accounted for, and do match-by-match updates of such estimates add predictive value?

**Research gap (to be confirmed by the ongoing literature review [V]).** The following have
not been established, as far as is currently known:

- individual-level models of conditional foot use with player-specific contextual
  responses;
- foot-specific, context-adjusted proficiency estimates evaluated on later matches.

The joint application of the two experiments is **individual player profiling through
usage–proficiency asymmetry** (Section 15).

# 2 Research questions and estimands

**RQ1 (Experiment 1, foot selection; core analysis).** *To what extent do contextual and
action-specific characteristics improve the estimation of individual players' foot-use
probabilities, and does accounting for player-specific contextual effects provide
additional predictive value?*

The estimand is the conditional probability that player $p$ executes action $i$ with the
right foot, given the observed characteristics of the action:

$$
\pi_i = \Pr\left(F_i = 1 \mid \mathbf{x}_i,\ p(i)\right), \qquad 1 - \pi_i = \Pr\left(F_i = 0 \mid \mathbf{x}_i,\ p(i)\right).
$$

This is **conditional foot-usage estimation**:

- It is not pre-action forecasting. $\mathbf{x}_i$ includes observed execution
  characteristics such as recorded pass length and direction (Section 4).
- It is associational. Estimated effects are not interpreted causally (Section 12).

**RQ2 (Experiment 2, foot-specific proficiency; extension).** *To what extent do
foot-specific estimation and dynamic rating updates improve the prediction of action
outcomes after accounting for action difficulty?*

The estimand is the success probability of action $i$:

$$
\Pr\left(S_i = 1 \mid q_i,\ p(i),\ f(i),\ \mathcal{H}_{m(i)}\right),
$$

where $\mathcal{H}_{m(i)}$ is the information from matches played before match $m(i)$.
Dynamic Elo ratings are an integral part of Experiment 2. They are not a separate
experiment.

**Joint application (not a research question).** Section 15 describes player profiles that
combine:

- foot usage from Experiment 1;
- context-adjusted foot-specific proficiency, its signed and absolute asymmetry, and the
  estimation uncertainty, from Experiment 2.

# 3 Data sources and cohort

**Source.** StatsBomb Open Data, season 2015/16 (`season_id` 27), men's top-flight league
football. The event data record the executing body part of passes and shots.

**Local copy.**

- Location: `data/statsbomb_2015_16/` (match metadata, events and lineups, one JSON file per
  match). It is treated as read-only raw data.
- The files were downloaded from the `master` branch of the public repository. The
  upstream commit was not recorded, and is to be identified if possible **[V]**.
- Match metadata report `data_version` 1.1.0. Two matches have no metadata block, and this
  is to be documented in Phase 0.1.

**Primary cohort.** 1,517 matches:

| League | Competition id | Matches |
|---|---|---|
| Premier League | 2 | 380 |
| La Liga | 11 | 380 |
| Serie A | 12 | 380 |
| Ligue 1 | 7 | 377 |

**Exclusions and gaps.**

- **Bundesliga excluded.** It has 34 matches, all of which involve Bayer Leverkusen. This
  single-club panel answers a narrower question.
- **Ligue 1 gaps.** Three fixtures are absent from the source:
  - Bastia v Gazélec Ajaccio (matchweek 14);
  - Saint-Étienne v Paris Saint-Germain (matchweek 23);
  - Troyes v Bordeaux (matchweek 36).

  The reason they are absent is **[V]**.

**Units of analysis.**

- **Players:** outfield players. Goalkeepers are excluded, and the operational definition
  of a goalkeeper is set in Phase 0.2 **[EV]**.
- **Actions:** passes and shots whose recorded body part is the left or right foot.
- **Excluded actions:** throw-ins, actions with no foot label (headers, other body parts or
  a missing body part) and penalties.
- **Set pieces:** the inclusion of other set-piece passes and shots (corners, free kicks,
  goal kicks, kick-offs) is **[EV]**.

**Action groups.**

- Short passes and long passes are separated by a threshold $c$ on observed pass length,
  set on period A **[EV]**.
- Shots are included subject to feasibility.
- Passes are the primary action. A passes-only study is an acceptable outcome and does not
  change the experimental framework.

**Suitability of the single season.** The current single-season dataset is the primary
feasibility dataset. Its suitability as the final study dataset is assessed by Phase 0.

**Reporting.** Feasibility and descriptive results are reported per league and for the pooled
cohort.

# 4 Feature definitions and information availability

## 4.1 Information timing and observed versus intended characteristics

Every candidate feature is classified by when its information exists:

- **pre-action:** known before the action starts;
- **concurrent:** describes the circumstances at execution;
- **observed execution:** recorded properties of the executed action;
- **post-outcome:** known only after the outcome.

**Observed** characteristics are distinguished from **intended** ones:

- The recorded end location of a pass is where the ball was recorded as ending. The
  intended target is not observed.
- The relation between recorded and intended end location depends on the pass outcome
  category, and it is audited in Phase 0.2 (Section 4.6). The study does not assume that
  every unsuccessful pass was intercepted or truncated.

## 4.2 Coordinate system

StatsBomb coordinates place the pitch on $[0,120] \times [0,80]$, in units of yards **[V]**.

- $x$ increases towards the goal of the team in possession's opponent.
- $y$ increases downwards in the provider's pitch diagram.
- Events are normalised so that every team attacks towards $x = 120$. The centre of the
  opponent's goal is at $(120, 40)$ **[V]**: orientation and coordinate ranges are confirmed
  in Phase 0.2.

All geometric features below flip the $y$-axis (they use $-y$) so that standard
counterclockwise angle conventions apply.

## 4.3 Feature definitions

For an action that starts at $(x_s, y_s)$ and, for passes, ends at $(x_e, y_e)$:

**Lateral start position.**
$$
\ell_i = 40 - y_s .
$$
In the flipped frame, this is the signed distance from the pitch centre line along the
$y$-axis. Positive values lie on the side where the StatsBomb $y$-coordinate is below 40.

**Distance to the goal centre.**
$$
d_i = \sqrt{(120 - x_s)^2 + (40 - y_s)^2}.
$$

**Shot goal angle.** The opening angle $\gamma_i \in [0, \pi)$ subtended at the shot
location by the two goalposts at $(120, 36)$ and $(120, 44)$ **[V: post coordinates]**:
$$
\gamma_i = \left\lvert \operatorname{atan2}\!\big(\mathbf{w}_1 \times \mathbf{w}_2,\ \mathbf{w}_1 \cdot \mathbf{w}_2\big) \right\rvert,
\quad \mathbf{w}_1 = (120 - x_s,\ y_s - 36),\ \ \mathbf{w}_2 = (120 - x_s,\ y_s - 44),
$$
where $\mathbf{s} \times \mathbf{t} = s_x t_y - s_y t_x$ denotes the scalar two-dimensional cross product.

**Observed pass length** $L_i$: the recorded pass length, an observed execution
characteristic. Its agreement with the Euclidean distance between start and end location is
checked in Phase 0.2.

**Goal-relative pass direction** $\varphi_i$. Define, in the flipped frame, the goal vector
and the pass vector:
$$
\mathbf{g}_i = (120 - x_s,\ y_s - 40), \qquad \mathbf{v}_i = (x_e - x_s,\ y_s - y_e),
$$
$$
\varphi_i = \operatorname{atan2}\!\big(g_x v_y - g_y v_x,\ g_x v_x + g_y v_y\big) \in (-\pi, \pi].
$$

- **Zero.** $\varphi_i = 0$ is a pass directed towards the centre of the opponent's goal.
- **Sign.** Positive angles are counterclockwise *relative to the goal vector*, and
  negative angles are clockwise. No assumption is made about the player's body
  orientation.
- **Backward passes.** $|\varphi_i| = \pi$ is a pass directed straight away from the goal
  centre. The value $-\pi$ is mapped to $+\pi$.
- **Undefined cases.** $\varphi_i$ is undefined (missing) if $\lVert \mathbf{v}_i \rVert = 0$
  or $\lVert \mathbf{g}_i \rVert = 0$.
- **Unit tests.** The implementation covers forward, backward, clockwise, counterclockwise
  and degenerate cases.
- **Use in models.** Regression models use $(\sin\varphi_i, \cos\varphi_i)$, which keeps
  circular continuity. $\varphi_i$ itself is retained for interpretation.
- **Directional variation.** It is summarised with circular measures: the mean resultant
  length $\bar{\rho} = \big\lvert n^{-1}\sum_{i} e^{\mathrm{i}\varphi_i} \big\rvert$ and the
  circular standard deviation $\sqrt{-2\ln \bar{\rho}}$.

**Pressure.** $u_i \in \{0,1\}$ is the native StatsBomb `under_pressure` flag attached to
the action event itself. It indicates whether the player was recorded as under pressure at
execution.

- Pressure is **not** reconstructed from linked Pressure events, timestamps or durations.
- Observed encoding: the key is present only when true. An absent key is coded $u_i = 0$.
- The official definition, the applicable data-specification version and the
  absent-means-false convention must be verified against the StatsBomb Open Data events
  specification, and cited in the feature audit **[V]**.

**Play pattern.** The StatsBomb `play_pattern` of the possession, for example Regular Play,
From Counter or From Free Kick. This is pre-action information.

**Prior action in the possession.** The type and location of the preceding on-ball event in
the same possession.

- It is derived from the **complete, ordered event stream** before any filtering to passes
  and shots.
- It never uses the foot label of any event.
- The exact definition (which event types count, and how concurrent events such as Pressure
  or Duel are handled) is **[EV]**.

**Action group and type.**

- Indicators for short pass, long pass and shot. Group membership depends on observed
  length, so it is an observed execution characteristic.
- Set-piece type indicators, if set pieces are included **[EV]**.

## 4.4 Feature sets for Experiment 1

The feature sets are cumulative, $\mathcal{F}_1 \subset \mathcal{F}_2 \subset \mathcal{F}_3 \subset \mathcal{F}_4$:

| Set | Adds | Timing |
|---|---|---|
| $\mathcal{F}_1$ | start location $x_s$, lateral start position $\ell$, distance to goal $d$ | pre-action |
| $\mathcal{F}_2$ | action-group and set-piece indicators; observed pass length $L$; pass direction $(\sin\varphi, \cos\varphi)$; shot goal angle $\gamma$ | pre-action and observed execution |
| $\mathcal{F}_3$ | pressure $u$; play pattern; prior action in the possession | concurrent and pre-action |
| $\mathcal{F}_4$ | a prespecified interaction set $\mathcal{I}$ (below) | as its components |

**Action-specific terms.** Pass-specific features ($L$, $\varphi$ and their interactions) are
set to zero for shots, and $\gamma$ is set to zero for passes. This happens after
standardisation within the applicable action type, so that each term is active only where
it is defined. Level differences are absorbed by the action-group indicators.

**Interaction set $\mathcal{I}$ for $\mathcal{F}_4$.** $\mathcal{I}$ is a small, scientifically
motivated subset of the following candidates:
$$
\mathcal{C}_{\mathcal{I}} = \big\{\, u\ell,\ \ uL,\ \ u(\sin\varphi, \cos\varphi),\ \ \ell(\sin\varphi, \cos\varphi) \,\big\},
$$
that is: pressure $\times$ lateral start position, pressure $\times$ pass length,
pressure $\times$ pass direction, and lateral start position $\times$ pass direction.

- An interaction with direction enters as the pair of products with $\sin\varphi$ and
  $\cos\varphi$.
- Every candidate is defined for passes, so $\mathcal{F}_4$ applies to a passes-only analysis.
- All corresponding main effects remain in the model.
- $\mathcal{I}$ is fixed before any model evaluation **[EV]**. It is not chosen by searching
  over validation performance.
- It is justified by football knowledge together with a **descriptive interaction audit**
  on the fit data, period A (Phase 0.3). The audit examines:
  - conditional foot-use proportions and the observation counts per condition;
  - within-player contextual variation and within-player conditional differences;
  - contextual coverage and support;
  - descriptive visualisations.
- Within-player relationships are distinguished from patterns produced by differences in
  player composition across situations.
- Differences in raw proportions are not treated as formal evidence of interaction on the
  log-odds scale. The audit involves no exhaustive search, hypothesis testing or model
  fitting.
- The justification for each retained interaction is recorded in the decision log.

**Interactions and random slopes are different things.**

- Interactions are *fixed effects* shared by all players.
- Random slopes (Section 5.1) are *player-specific deviations* of a coefficient.

## 4.5 Information available to each experiment and model

What a model may use depends on its target. Two terms are used below:

- **Training window:** the matches used to fit a model (A during development; A $\cup$ B for
  the final refit; Section 8).
- **Evaluation matches:** the matches whose actions are being predicted (B during
  development; C in the final evaluation).

| Information | Experiment 1 predictors (target: foot $F_i$) | Difficulty model $q$ (target: success $S_i$) | B0–B5 (target: success $S_i$) |
|---|---|---|---|
| Executing foot of the predicted action $i$ | **target**; never a predictor | excluded | **required** by B3 and B5 to select $\delta_{p,f(i)}$ or $R_{p,f(i)}$; not used by B0, B1, B2, B4 |
| Foot labels of other actions in evaluation matches | excluded | excluded | not used |
| Foot labels in training-window matches | permitted: model fitting, H0 and H1 | excluded | permitted: fitting B3 (and hence initialising B5) |
| Success $S_i$ of the predicted action | not used | **target** | **target**; never an input |
| Successes in training-window matches | not used | permitted: fitting $q$ | permitted: fitting B0, B2, B3 |
| Successes in earlier evaluation matches | not used | not used ($q$ is frozen) | B4 and B5 only: rating updates after each completed match |
| Player identity | permitted (player effects) | excluded | permitted (player effects) |
| Observed end location, pass length, pass direction | permitted ($\mathcal{F}_2$) | excluded | used only to assign the short/long action group |
| Pass recipient, ball receipt | excluded | excluded | excluded |
| `pass.technique`; `inswinging`/`outswinging` flags | excluded (direct foot proxies) | excluded | not used |
| `statsbomb_xg` | excluded | excluded | not used |
| Shot `freeze_frame`, 360 or tracking data | excluded (out of scope) | excluded | not used |

The rules behind the table:

1. **Experiment 1.**
   - The executing foot is the target.
   - Foot labels from training-window matches may be used to fit the models and to compute
     H0 and H1.
   - No foot label from any evaluation match enters a predictor or a baseline. This covers
     the predicted action itself, other actions in the same match, and other evaluation
     matches. Model parameters and baselines are frozen during evaluation.
   - Observed characteristics of the predicted action (Section 4.4) are permitted, in line
     with the conditional-usage estimand.
2. **Experiment 2, difficulty model $q$.** The predictors exclude the executing foot,
   player identity, outcome, recipient, ball receipt and all observed end-location
   information.
3. **Experiment 2, B3 and B5.** The success probability is conditional on the observed
   executing foot and on the action group:
   $\Pr(S_i = 1 \mid q_i, p(i), f(i), \mathcal{H}_{m(i)})$. The foot of action $i$ is
   therefore an input, not a target. The use of the foot in Experiment 2 does not make foot
   labels admissible as predictors in Experiment 1.
4. **Timing of information within a match.**
   - *Pre-match information:* every action in match $m$ uses the ratings $R^{(m)}$, which
     are computed only from matches before $m$, and frozen static parameters.
   - *Action-specific information:* $q_i$, the action group and (in B3/B5) the observed
     foot of action $i$ are known when predicting action $i$.
   - The outcomes of match $m$ are used only *after* match $m$, to update the ratings. They
     never predict any action in match $m$.

## 4.6 Outcome definition (Experiment 2)

- **Passes.** $S_i = 1$ if the pass is recorded as complete; in StatsBomb, the `outcome`
  attribute is then absent. $S_i = 0$ for a recorded unsuccessful outcome.
- **Shots.** $S_i = 1$ if the shot outcome is Goal, and $0$ otherwise.

All pass outcome categories present in the data are inventoried in Phase 0.2. The sample
inspection found Incomplete, Out, Pass Offside, Unknown and Injury Clearance. The treatment
of non-standard categories (for example Unknown and Injury Clearance) is **[EV]**: they may
be coded as failures or excluded. For each category, Phase 0.2 also documents what the
recorded end location represents.

## 4.7 Feature availability by experiment

| Feature | Timing | Experiment 1 | Difficulty model $q$ (Exp. 2) |
|---|---|---|---|
| $x_s$, $\ell$, $d$ | pre-action | $\mathcal{F}_1$ | yes |
| shot goal angle $\gamma$ | pre-action | $\mathcal{F}_2$ | yes (shots) |
| action group, set-piece type | observed execution / pre-action | $\mathcal{F}_2$ | used to define the group; set-piece type as input |
| observed pass length $L$, direction $\varphi$ | observed execution | $\mathcal{F}_2$ | **no** |
| pressure $u$ | concurrent | $\mathcal{F}_3$ | yes |
| play pattern | pre-action | $\mathcal{F}_3$ | yes |
| prior action in possession | pre-action | $\mathcal{F}_3$ | yes |
| interactions $\mathcal{I}$ | as components | $\mathcal{F}_4$ | no |
| success $S$ | post-outcome | never | target |

The conditional-usage objective of Experiment 1 does **not** make observed pass length or
direction admissible in the difficulty model. The final $q$ feature list adapts the
literature models (Section 5.2) **[V], [D2]**.

# 5 Mathematical model specifications

## 5.1 Experiment 1: conditional foot usage

All historical quantities below are computed from the relevant **training window**
(Section 8). Continuous features are standardised with training-window statistics. The
treatment of indicator variables is fixed at the start of modelling **[EV]**.

**Historical baseline H0 (overall usage).** With $N_p$ foot-labelled attempts of player $p$,
of which $N^{\mathrm{R}}_p$ used the right foot:
$$
\hat{\pi}^{\mathrm{H0}}_{p} = \frac{N^{\mathrm{R}}_p + 0.5}{N_p + 1}.
$$

**Historical baseline H1 (action-specific usage).** For action group $a$:
$$
\hat{\pi}^{\mathrm{H1}}_{p,a} =
\begin{cases}
\dfrac{N^{\mathrm{R}}_{p,a} + 0.5}{N_{p,a} + 1}, & N_{p,a} > 0,\\[2ex]
\hat{\pi}^{\mathrm{H0}}_{p}, & N_{p,a} = 0.
\end{cases}
$$

- Both baselines use fixed Jeffreys smoothing: the posterior mean under a
  $\mathrm{Beta}(\tfrac12,\tfrac12)$ prior. This keeps all probabilities strictly inside
  $(0,1)$, so log loss is finite.
- H1 is computed directly from the player's observations in group $a$. H0 is **not** used as
  a prior inside H1. It is only the fallback when there is no history.
- No smoothing hyperparameter is tuned.

**Shared-context model M1.k** ($k = 1,\dots,4$):
$$
\operatorname{logit} \pi_i = \alpha + \nu_p + \boldsymbol{\beta}_k^{\top}\mathbf{x}_{k,i},
\qquad \nu_p \sim \mathcal{N}(0, \sigma_\nu^2).
$$

**Player-specific-context model M2.k:**
$$
\operatorname{logit} \pi_i = \alpha + \nu_p + (\boldsymbol{\beta}_k + \mathbf{b}_p)^{\top}\mathbf{x}_{k,i},
\qquad
b_{p,j} \sim \mathcal{N}(0, \sigma_{b,j}^2)\ \text{for } j \in \mathcal{S}_k,\quad
b_{p,j} = 0\ \text{for } j \notin \mathcal{S}_k.
$$

Interpretation of the parameters:

- $\alpha + \nu_p$ is player $p$'s baseline tendency on the logit scale. The symbol $\nu$
  avoids a clash with the action-group index $a$.
- $\boldsymbol{\beta}_k$ contains the shared contextual coefficients.
- $\mathbf{b}_p$ contains player $p$'s contextual deviations.

**Random-effects structure.**

- All random effects ($\nu_p$ and every $b_{p,j}$) are mutually independent and zero-centred.
  The random-effects covariance matrix is diagonal.
- Each random slope has its own variance component $\sigma_{b,j}^2$. There is no common slope
  variance.
- When the direction pair $(\sin\varphi, \cos\varphi)$ is in $\mathcal{S}$, each component
  has its own variance.

**Random-slope set $\mathcal{S}$.** $\mathcal{S}$ is the small set of features that receive
player-specific slopes. $\mathcal{S}_k = \mathcal{S} \cap \mathcal{F}_k$.

- Candidates: pressure $u$, long-pass indicator, lateral start position $\ell$, pass
  direction $(\sin\varphi, \cos\varphi)$.
- $\mathcal{S}$ is fixed from development-data feasibility evidence on within-player
  variation (Phase 0.3) before any model evaluation **[EV]**.
- Random slopes are not assigned to every feature.

**Partial pooling.** The normal distributions shrink sparse players' intercepts and slopes
towards the population values: $\alpha$ and $\boldsymbol{\beta}_k$. Players who used only one
foot during the training window therefore receive finite estimates. No exclusion of
one-sided players is required for model fitting.

**Joint fitting.** Passes and shots are fitted jointly. Action-specific terms are active
only where they apply (Section 4.4). In a passes-only study the same equations apply
without shot terms.

**Redundancy rules.**

- M2.k is fitted only if $\mathcal{S}_k \neq \emptyset$. Otherwise it is identical to M1.k.
- If $\mathcal{I} = \emptyset$, then $\mathcal{F}_4 = \mathcal{F}_3$ and step 4 is not fitted.
- **M1$_{\text{final}}$** and **M2$_{\text{final}}$** denote the highest non-redundant step
  of each family. With a non-empty $\mathcal{I}$, these are M1.4 and M2.4.

**Infeasibility of M2.** If development data support no random slope
($\mathcal{S} = \emptyset$), M2 is not fitted. The comparison M1$_{\text{final}}$ vs H1 is
retained, and the feasibility limitation of M2 is documented: the second part of RQ1 is
then reported as not estimable with these data.

## 5.2 Experiment 2: context-adjusted foot-specific proficiency

All Experiment 2 models are fitted **separately for each action group** $a$. The subscript
$a$ is suppressed below.

**Difficulty model.** $q_i$ is the context-based probability of success.

- **Passes:** the model adapts the context terms of the event-based pass-completion model of
  Szczepański and McHale **[V]**.
- **Shots:** the model adapts the event-only expected-goals model of Fernández et al.,
  Appendix 5 **[V]**.
- **Adaptation:** the difficulty model uses event data only, without tracking data. It
  excludes player identity, executing foot, outcome-dependent information (outcome,
  receipt, recipient) and pass end locations, including observed length and direction.
- Developing a novel xPass or xG model is not a contribution of this study.
- Calibration is checked per action group on period B, together with descriptive stability
  over time.

**Shared backbone.** Every context-adjusted model has the form
$\Pr(S_i = 1) = \sigma\big(\operatorname{logit} q_i + \eta_i\big)$ with the same $q_i$.

| Model | Level | Updating | Specification |
|---|---|---|---|
| B0 | player | none | $\hat{p}_p = (N^{S}_{p} + 0.5)/(N_{p} + 1)$: historical success rate, Jeffreys smoothing |
| B1 | context only | none | $\Pr(S_i = 1) = q_i$ |
| B2 | player | static | $\eta_i = \theta_p$, $\ \theta_p \sim \mathcal{N}(0, \sigma_\theta^2)$ |
| B3 | player $\times$ foot | static | $\eta_i = \theta_p + \delta_{p,f(i)}$, $\ \delta_{p,f} \sim \mathcal{N}(0, \tau^2)$ |
| B4 | player | dynamic | $\eta_i = R_p^{(m)}$ (player Elo) |
| B5 | player $\times$ foot | dynamic | $\eta_i = R_{p,f(i)}^{(m)}$ (foot-specific Elo) |

Here $N_p$ is the number of attempts of player $p$ in the training window and $N^{S}_{p}$ the
number of successes.

**B3 hierarchical structure.**

- $\theta_p$ is the player's general ability, estimated jointly from the attempts of both
  feet.
- $\delta_{p,\mathrm{L}}$ and $\delta_{p,\mathrm{R}}$ are separate foot-specific deviations.
- All are independent and zero-centred, conditional on the variance components
  $\sigma_\theta^2$ and $\tau^2$, which are estimated from training data.
- Partial pooling shrinks a sparsely observed foot towards the player's own general
  ability, rather than towards the population.

B2 is the special case $\tau^2 = 0$ of B3. The B3 formulation is not replaced by
centred foot coding, a single random slope or correlated random effects.

**Player effects use out-of-fold difficulty.** B2 and B3 are fitted on out-of-fold estimates
of $q$ within the training window. The fold scheme is **[EV]**, with all events of a match in
the same fold. The difficulty model is then frozen for evaluation.

**Dynamic ratings (B4, B5).** Ratings are on the same logit-offset scale as $\theta$. For the
$m$-th match of a player in the update period:
$$
E_i = \sigma\big(\operatorname{logit} q_i + R^{(m)}\big), \qquad
R^{(m+1)} = R^{(m)} + K \sum_{i \in m} \big(S_i - E_i\big).
$$

- **One update per match.** All attempts in a match use the same pre-match rating
  $R^{(m)}$, because proficiency is assumed constant within a match. A rating with no
  attempts in a match is unchanged.
- **B4** sums over all of the player's attempts in the action group.
- **B5** keeps a separate rating per foot and sums only over the attempts made with that
  foot.

**Why the summed residual.** The match-level Bernoulli log-likelihood is
$\ell_m(R) = \sum_{i \in m} \left[ S_i \log E_i + (1 - S_i) \log(1 - E_i) \right]$. Its
derivative is
$$
\frac{\partial \ell_m}{\partial R} = \sum_{i \in m} (S_i - E_i).
$$
Each update is therefore one gradient-ascent step on the match-level log-likelihood,
evaluated at the pre-match rating.

- **$K$ is fixed.** $K$ is the learning rate, fixed within each selected configuration. It
  does not change with the number of attempts.
- **What drives the size of an update.** The magnitude of the rating update depends on the
  number and direction of the accumulated residuals $S_i - E_i$. Every attempt contributes
  one residual.
- **No other normalisation.** No alternative normalisation is used unless the feasibility
  or validation analysis identifies a material stability problem.

*Worked example (left-foot short passes).* A player completes 8 of 10 attempts, and the
pre-match expectations sum to $\sum_i E_i = 7.2$. The update is $+0.8K$. If the
expectations had summed to $9.0$, the same eight completions would give $-1.0K$.

**Initialisation from the static models.** Ratings start at the end of the static model's
fit window and are updated forward only:
$$
R_{p}^{(0)} = \hat{\theta}_p \quad (\text{B4, from B2}), \qquad
R_{p,f}^{(0)} = \hat{\theta}_p + \hat{\delta}_{p,f} \quad (\text{B5, from B3}).
$$
A player without a static estimate starts at $R = 0$, the population value.

**Nesting.** With $K = 0$, B4 is identical to B2 and B5 is identical to B3. The difference
between a dynamic model and its static counterpart therefore isolates the value of
updating. This equivalence is verified numerically in the implementation.

**Step sizes.** $K$ is tuned separately for each action group and each dynamic model (B4,
B5) on period B. The grid includes $K = 0$, and $K$ is frozen for testing.

**Volatility approximation.** Conditional on the pre-match rating and the difficulty
estimates, and under the working assumption that event outcomes are conditionally
independent within a match:
$$
\operatorname{SD}(\Delta R) \approx K \sqrt{\textstyle\sum_{i \in m} E_i (1 - E_i)} .
$$
The event probabilities $E_i$ are heterogeneous. Within-match residual correlation would
make this approximation inaccurate (Section 12). Empirical residual covariance may be
reported descriptively in Experiment 2 where it can be estimated. No covariance-adjusted
update equations are used.

**Descriptive benchmark.** The mean observed-minus-expected performance
$\bar{r}_{p,f} = n_{p,f}^{-1}\sum_{i} (S_i - q_i)$ is reported per player and foot. It is
not a probability forecast and is not part of the scored comparison.

# 6 Baselines and experimental comparisons

## 6.1 Experiment 1

There are three prespecified comparisons. All are reported regardless of their direction or
statistical significance.

| Label | Comparison | Role | Interpretation |
|---|---|---|---|
| E1-P | M2$_{\text{final}}$ vs H1 | **primary** | overall improvement over historical usage |
| E1-X1 | M1$_{\text{final}}$ vs H1 | explanatory | overall improvement of the contextual model over historical estimation |
| E1-X2 | M2$_{\text{final}}$ vs M1$_{\text{final}}$ | explanatory | additional value of player-specific contextual effects |

How to read these comparisons:

- **E1-X1 is not a pure feature effect.** M1 and H1 differ both in their information
  (contextual features) and in how they estimate and regularise: a partially pooled logistic
  model versus smoothed proportions. The improvement is therefore not attributed
  exclusively to contextual features.
- **E1-X2 has a valid null outcome.** A finding that contextual information improves
  estimation while player-specific contextual parameters add no predictive value is a valid
  scientific result.
- **No equivalence claims.** A non-significant difference is not interpreted as evidence
  of equivalence.
- **Descriptive ladder.** Successive feature-set steps within each family, and H1 vs H0,
  are reported descriptively. A step that adds a bundle of features cannot be attributed
  to any single feature in the bundle.
- **If M2 is not feasible** (Section 5.1), E1-P and E1-X2 are not estimable. E1-X1 is then
  reported with the documented limitation.

## 6.2 Experiment 2

These comparisons are made per action group, on identical attempts:

| Question | Comparisons |
|---|---|
| Individual player effects | B2 vs B1 |
| Foot-specific estimation | B3 vs B2 (static); B5 vs B4 (dynamic) |
| Dynamic updating | B4 vs B2 (player level); B5 vs B3 (foot level) |
| Reference | B1 vs B0 |

The central structure is the $2 \times 2$ design:

|  | Player level | Foot specific |
|---|---|---|
| Static | B2 | B3 |
| Dynamic | B4 | B5 |

Designating a single primary Experiment 2 comparison is **[D2]**. No further model families,
training windows or comparisons are part of this study.

# 7 Parameter estimation and regularisation

- **Model class.** All hierarchical models (M1, M2, B2, B3) are logistic models with
  normally distributed random effects (partial pooling).
- **Estimation procedure [EV].** The procedure (for example penalised likelihood with
  penalties equivalent to the variance components, or approximate marginal likelihood) is
  finalised at the start of modelling. It must preserve the formulations of Section 5.
- **Experiment 1 variance components.** $\sigma_\nu^2$ and $\sigma_{b,j}^2$ are estimated or
  selected using training and validation data only. Where they are selected, the criterion
  is validation player-macro log loss.
- **Experiment 2 variance components.** $\sigma_\theta^2$ and $\tau^2$ are estimated from
  training data.
- **Step sizes.** $K$ is tuned per action group and dynamic model by validation player-macro
  log loss, with $K = 0$ in the grid.
- **Baselines.** H0, H1 and B0 use fixed Jeffreys smoothing and have no tuned parameters.
- **Fixed in advance.** The interaction set $\mathcal{I}$ and the random-slope set
  $\mathcal{S}$ are fixed before model evaluation (Sections 4.4 and 5.1).

# 8 Temporal evaluation design

**Within-season design.** The design is within one season. It answers a narrower,
short-horizon question than a design that evaluates returning players across seasons, and
it is reported as such.

**Periods.** Fit (A), validation (B) and test (C) are defined by **global calendar-date
cutoffs** on the pooled cohort, targeting approximately 50/25/25 % of matches. Matches
played on the same date are never split across periods.

- A matchweek-based split is computed in Phase 0 for comparison only. Rescheduled fixtures
  make matchweek order differ from chronological order.
- **Cutoffs use schedule information only.** The cutoff dates are determined in Phase 0.1
  from match dates and match counts only. Deterministic tie and boundary rules apply.
  The partition is then reviewed and **frozen before any target-dependent analysis**
  (Section 11).
- **No later redefinition.** Later Phase 0 steps describe the frozen partition. They do not
  redefine the test boundary after development targets have been inspected. Any change must
  be documented with its justification and must not use period-C target information.

**Procedure.**

1. *Development.* Models are fitted on A and tuned and selected on B. For the dynamic
   models, static models are fitted on A, ratings start at the beginning of B, and $K$ is
   chosen by the scores in B.
2. *Final refit.* Models are refitted on the **final training window A $\cup$ B**. This is
   the preferred window, subject to the Phase 0.4 feasibility assessment **[EV]**. Only one
   final window is used.
3. *Test.* Each experiment is evaluated once on C, after its protocol is frozen.
   - The difficulty model and all static parameters are frozen.
   - Dynamic ratings start at the beginning of C from the refitted static estimates, and
     update after each match of C.
   - Every action in C is predicted using pre-match ratings only.

**Test eligibility.** A player is test-eligible if they have history in the final training
window and at least $m_{\text{test}}$ test actions **[EV]**. Both feet are **not** required
in C, and the same test actions are used for all models within an experiment.

# 9 Statistical evaluation and uncertainty

## 9.1 Metrics

For metric-eligible players $p \in \mathcal{P}$ ($P = |\mathcal{P}|$), with $n_p$ test
actions and predicted probability $\hat{y}_i$ for the binary target $Y_i$ ($Y_i = F_i$ in
Experiment 1, $Y_i = S_i$ in Experiment 2):

**Player-macro log loss (primary).**
$$
\mathrm{LL}_{\text{macro}} = \frac{1}{P}\sum_{p \in \mathcal{P}} \frac{1}{n_p}\sum_{i:\,p(i)=p}
-\left[\,Y_i \log \hat{y}_i + (1 - Y_i)\log(1 - \hat{y}_i)\,\right].
$$

Macro averaging gives every player equal weight, matching the individual player as the unit
of interest.

**Numerical stability.** In exact arithmetic, every compared predictor gives probabilities
strictly inside $(0,1)$, through the logistic function or Jeffreys smoothing, so the design
needs no clipping.

- **The problem.** Floating-point implementations can still saturate: for large $|z|$,
  $\sigma(z)$ rounds to exactly $0$ or $1$, and $\log \hat{y}_i$ or $\log(1-\hat{y}_i)$
  becomes $-\infty$.
- **The remedy.** Logistic probabilities and log loss are implemented in numerically stable
  form. For model-based predictions, log loss is computed directly from the logit
  $z_i = \operatorname{logit} \hat{y}_i$:
  $$
  -\left[Y_i \log\sigma(z_i) + (1-Y_i)\log(1-\sigma(z_i))\right] = \operatorname{softplus}(z_i) - Y_i z_i,
  \qquad \operatorname{softplus}(z) = \max(z,0) + \log\!\left(1 + e^{-|z|}\right).
  $$
  This form never evaluates the logarithm of a rounded probability.
- **Testing and teaching.** The implementation is tested with extreme logits. The reasons
  for the instability, the mathematics behind it and the tests are explained when the
  metrics are implemented in the modelling phase.

**Secondary metrics.**

- event-level log loss;
- player-macro Brier score $P^{-1}\sum_p n_p^{-1}\sum_i (Y_i - \hat{y}_i)^2$;
- calibration: reliability diagrams, and calibration intercept and slope.

**Usage-share error (Experiment 1).** For short passes, long passes and shots separately,
let $\bar{\pi}_{p,a}$ be the mean predicted right-foot probability and $\bar{F}_{p,a}$ the
observed right-foot share of player $p$ in group $a$. The left share is the complement.
$$
\mathrm{MAE}_a = \frac{100}{|\mathcal{P}_a|}\sum_{p \in \mathcal{P}_a} \left\lvert \bar{\pi}_{p,a} - \bar{F}_{p,a} \right\rvert \quad \text{(percentage points)}.
$$
$\mathcal{P}_a \subseteq \mathcal{P}$ contains the metric-eligible players with at least one
test action in group $a$. For other players, group $a$ is marked unavailable.

Experiment 2 metrics are computed per action group.

## 9.2 Uncertainty in aggregate model performance

All paired comparisons use a **paired player-cluster bootstrap** of frozen held-out
predictions. For a loss metric and a comparison of a candidate model against a reference
model, let $d_p = s_p^{\text{ref}} - s_p^{\text{cand}}$ be the per-player score difference,
where $s_p$ is player $p$'s mean loss. Positive values favour the candidate.

1. Observed difference: $\hat{\Delta} = P^{-1}\sum_{p} d_p$.
2. For $b = 1,\dots,10\,000$: draw $P$ players from $\mathcal{P}$ with replacement and
   compute $\hat{\Delta}^{*}_b$ as the mean of $d_p$ over the draws.
   - Duplicated players keep their sampled multiplicity.
   - Each player's predictions from both models stay together, which preserves the
     pairing.
3. Report the 95 % percentile interval $\big[\hat{\Delta}^{*}_{(0.025)},\ \hat{\Delta}^{*}_{(0.975)}\big]$.

Further rules:

- **Event-level metrics.** Each sampled player contributes all of their test actions, with
  the same multiplicity.
- **No refitting.** Models are not refitted within the bootstrap.
- **Seed.** The random seed is fixed and documented in the frozen statistical analysis plan.
- **Limitation.** Residual dependence between players who share matches or teams is not
  captured. No match-level, multi-way or additional bootstrap configuration is used.
- **Multiplicity.** No multiplicity adjustment is applied. The explanatory comparisons are
  interpreted as explanatory.

## 9.3 Uncertainty in individual player estimates

Individual player estimates include $\nu_p$, $\mathbf{b}_p$, $\theta_p$, $\delta_{p,f}$, usage
shares and asymmetries.

- Their uncertainty comes from the fitted hierarchical models. The method (for example
  approximate posterior or Laplace intervals) is **[EV]**, fixed at the start of modelling.
- It is reported separately from the aggregate performance uncertainty of Section 9.2.
- Individual-profile reporting (Section 15) uses only this individual-level uncertainty.
- **Dynamic ratings.** The method for quantifying uncertainty in final dynamic (Elo)
  ratings is deferred to the Experiment 2 protocol **[D2]**.
  - Intervals obtained for the static initial estimates are **not** assumed to remain
    valid after sequential updates.
  - If no scientifically defensible method is available, dynamic ratings are reported as
    point estimates only.
- **Individual inferences that need intervals.** These use the **static hierarchical
  model** (B3, $\hat{\theta}_p + \hat{\delta}_{p,f}$). This includes the proficiency
  equivalence assessment of Section 15.

## 9.4 Statistical analysis plan

Before the test period is accessed, each experiment's statistical analysis plan is frozen and
recorded as a version-controlled checkpoint (a git tag). The plan covers:

- final specifications, $\mathcal{I}$, $\mathcal{S}$, hyperparameters and $K$;
- eligibility thresholds and the bootstrap seed.

# 10 Eligibility and feasibility criteria

Three eligibility levels are kept distinct. All thresholds are set on development data only
**[EV]**.

| Level | Purpose | Expected stringency |
|---|---|---|
| (i) Model eligibility | who enters model fitting | minimal; partial pooling handles sparse and one-sided players |
| (ii) Metric eligibility | who enters the player-macro metrics | a minimum number of test actions $m_{\text{test}}$, to limit noise from low-volume players |
| (iii) Profile eligibility | whose individual estimates are reported | based on estimation precision and counts per foot and context |

**Development evidence.**

- Retention curves or tables show the number of retained players and retained actions
  across candidate thresholds. They are computed on development data only, separately for
  Experiments 1 and 2.
- Retained and excluded players are compared on position, minutes, volume, usage share,
  league and team to assess selection bias.
- Results are additionally reported by strata of one-sidedness. One-sidedness is defined by
  training-window usage share, with bands **[EV]**.

**Phase 0 decision matrix.** Phase 0 issues separate Go / Modify / No-go recommendations
for each experiment, action group and model tier:

- **Experiment 1 tiers:** historical baselines; the shared-context model M1; the
  player-specific-context model M2.
- **Experiment 2 tiers:** the B0 and B1 references; the static models B2 and B3; the
  dynamic models B4 and B5.

The criteria are drafted before Phase 0.3 is executed. A No-go for one cell, for example
foot-specific shooting, does not invalidate the others, for example passing.

# 11 Leakage and selection-bias safeguards

**Temporal leakage.**

- Date-based periods, with no split dates.
- Thresholds, $\mathcal{I}$, $\mathcal{S}$, hyperparameters and $K$ are chosen without test
  data.
- The difficulty model is frozen, and player effects are fitted on out-of-fold $q$.
- Dynamic ratings only move forward, with pre-match ratings held fixed within each match.

**Label leakage.** The rules are experiment- and model-specific, and Section 4.5 is the
authoritative reference.

- **Experiment 1:** no foot label from an evaluation match enters any predictor or baseline.
  Training-window foot labels are used only for fitting and for H0 and H1.
- **Difficulty model $q$:** the executing foot, player identity, outcome, recipient, ball
  receipt and observed end-location information are excluded.
- **B3 and B5:** the observed foot of the predicted action selects the foot-specific effect
  or rating. Success is the target and is never an input.
- **Dynamic models:** each action in match $m$ uses pre-match ratings only. The outcomes of
  match $m$ are used only after the match.
- The direct foot proxies of Section 4.5 are excluded from every model.

**Temporal partitioning and test-target protection.** The order of steps is fixed:

1. **Cutoffs from schedule information only.** The chronological cutoffs are determined
   from match dates and match counts only (Phase 0.1).
2. **Freeze.** Periods A, B and C are then reviewed and frozen, and recorded in the decision
   log, before any target-dependent analysis.
3. **Development-only target analysis.** Detailed foot-label and outcome analyses are
   performed only within A and B.
4. **Projection.** Expected test coverage and update opportunities in C are projected from
   information derived from A and B, together with permitted test-volume information.
5. **Actual test counts after unlock.** Actual foot-specific update opportunities in C are
   calculated only after the relevant experimental protocol is frozen and the corresponding
   test targets are unlocked.

**What Phase 0 may inspect across the complete dataset:**

- structural integrity;
- permitted volume information: numbers of matches, players appearing, and actions per
  action group (overall and per player), counted without distinguishing foot or outcome.

**What Phase 0 must not inspect or report for period C:** foot-label distributions,
success distributions, or any target-dependent summary. This includes player-foot counts and
foot-specific update opportunities. The rule applies to intermediate tables, notebooks,
reports and diagnostic outputs.

**No silent change of the boundary.** The frozen test boundary is not redefined after
development targets have been inspected. Any later change must be documented with its
justification in the decision log, and must not use period-C target information.

**Storage and access.**

- Test-period actions are stored separately from development data, and development code does
  not read them.
- Test access is unlocked once per experiment, after its protocol is frozen, and the unlock
  is recorded in the decision log.
- During the Experiment 1 test evaluation, outcome variables (the Experiment 2 targets) are
  not loaded.
- Experiment 2 modelling starts only after Experiment 1 is complete and frozen.

**Selection bias.** Eligibility effects are quantified (Section 10). One-sided players are
retained in model fitting through partial pooling.

# 12 Interpretation and limitations

**Associational estimand.** Experiment 1 estimates associations conditional on observed
situations.

- Observed pass length and direction, and possibly the pressure annotation, are partly
  *consequences* of the foot used, not only its context.
- Improvements from these features therefore describe how well foot use can be estimated
  given what was recorded. They do not show that context causes foot choice.

**Observed versus intended outcomes.**

- Intended pass targets are unobserved. For some unsuccessful outcomes the recorded end
  location may differ from the intended target. Not every unsuccessful pass was intercepted
  or truncated, and the meaning of the end location is audited per outcome category.
- Where recorded length is affected by the outcome, it can carry outcome information
  correlated with foot.
- Grouping passes as short or long by observed length can misclassify some unsuccessful
  long passes.

**Limits of Experiment 2.**

- **Context-adjusted performance only.** Experiment 2 measures context-adjusted
  performance, not latent execution proficiency. Without the intended destination, $q$
  cannot fully represent pass difficulty, so player effects can combine execution skill
  with risk-taking.
- **Elo working assumptions.** The volatility approximation assumes outcomes are
  conditionally independent within a match. The summed update gives more weight to
  high-volume matches.
- **Separate foot ratings.** After initialisation, the two foot ratings of a player evolve
  independently.
- **Dynamic-rating uncertainty.** Sequential Elo updates have no built-in uncertainty.
  Final dynamic ratings may be reported only as point estimates (Section 9.3).
- **Updating is not learning.** A predictive gain from updating shows the value of new
  evidence. On its own, it does not establish a change in latent ability.

**Statistical scope.**

- One season, within-season evaluation and a short test horizon.
- The player-cluster bootstrap does not capture dependence between players who share
  matches or teams.
- The diagonal random-slope covariance for $(\sin\varphi, \cos\varphi)$ depends on the
  chosen reference direction (the goal vector).

**Data definitions.** The results depend on StatsBomb's annotation definitions, notably of
`under_pressure` and the outcome categories.

**Interpretation of comparisons.** See Section 6.1: E1-X1 is not a pure feature effect, and
non-significance is not equivalence.

# 13 Sequential execution and completion criteria

1. **Phase 0, data feasibility (shared).** Integrity, provenance and temporal partitioning (0.1); feature
   availability (0.2); player and foot feasibility (0.3); temporal feasibility (0.4); dynamic
   rating feasibility (0.5); feasibility report (0.6). No models are fitted in Phase 0.
2. **Experiment 1.** It is complete only when all of the following exist:
   - a frozen experimental protocol and statistical analysis plan;
   - final model specifications;
   - hyperparameter selection;
   - a single held-out evaluation;
   - the statistical analysis;
   - final tables and figures;
   - draft Methods and Results sections;
   - a reproducible, version-controlled results checkpoint.

   Its results are then frozen.
3. **Experiment 2.** Modelling begins only after Experiment 1 is frozen, and the same
   completion criteria apply.
4. **Joint profiling** (Section 15).

# 14 Reproducibility and version control

- **Version control.** The project is under git version control, with raw and derived data
  excluded. Frozen protocols and results checkpoints are git-tagged.
- **Raw data.** Raw data are never modified. A file manifest (path, size, SHA-256 and git
  blob SHA-1, the identifier git uses for file contents) and a provenance note document the
  data.
- **Derived tables.** Interim tables are derived from raw data by scripts and can be
  regenerated.
- **Environment.** The existing `Python3_11` conda environment is used. Packages are
  installed only after the exact changes are approved. Two environment artefacts are kept:
  - a portable dependency specification (`environment.yml`);
  - an exact snapshot (`conda list --explicit` and `pip freeze`).
- **Randomness.** Random seeds are fixed and documented.
- **Decisions.** Methodological decisions, exclusions and test unlocks are recorded in
  `docs/decision_log.md`. Earlier design versions are retained unchanged.

# 15 Joint scouting application

For profile-eligible players, a profile reports:

- usage shares by action group (Experiment 1);
- foot-specific context-adjusted proficiency (Experiment 2):
  - the static estimate $\hat{\theta}_p + \hat{\delta}_{p,f}$, with intervals;
  - the final dynamic rating, as a point estimate unless an uncertainty method is fixed in
    the Experiment 2 protocol (Section 9.3);
- signed and absolute proficiency asymmetry;
- estimation uncertainty where a defensible method exists (Section 9.3).

**Less-used foot.** The foot used less often is called the **less-used foot**. It is not
called the "weak foot" unless proficiency has been independently established.

**Flagging an underused foot.** A less-used foot is flagged as underused only if *all* of
the following hold:

1. adequate absolute performance of that foot **[EV: criterion]**;
2. clear usage asymmetry;
3. proficiency equivalence: the interval for the proficiency asymmetry, taken from the
   static hierarchical model (B3), lies inside a prespecified equivalence margin
   **[EV: margin]**;
4. contextual overlap: the feet are compared within overlapping difficulty and situation
   ranges;
5. sufficient estimation precision (profile eligibility).

Wide intervals are reported as inconclusive. External comparison with independent ratings,
such as Football Manager or video assessment, is optional and deferred.

# 16 Outstanding decisions

**Requiring development-data evidence [EV]** (all are fixed before the corresponding test
access):

- the short/long threshold $c$; set-piece scope; treatment of non-standard pass outcome
  categories;
- the operational goalkeeper definition; the prior-action definition;
- the interaction set $\mathcal{I}$ and the random-slope set $\mathcal{S}$;
- the eligibility thresholds (i)–(iii), $m_{\text{test}}$ and the one-sidedness bands;
- confirmation of A $\cup$ B as the final training window. The cutoff dates themselves are
  not [EV]: they are set in Phase 0.1 from match dates and counts only, then frozen;
- the inclusion of shots (Go / Modify / No-go);
- the estimation procedure, the method for individual intervals, and the treatment of
  indicator variables in standardisation;
- the out-of-fold scheme for $q$;
- the adequacy criterion and equivalence margin for profiles.

**Fixed with the Experiment 2 protocol [D2]:**

- the final difficulty-model feature list, after the literature models are verified;
- the designation of a primary Experiment 2 comparison;
- the $K$ grid;
- the uncertainty method for final dynamic ratings, or reporting them as point estimates.

**To verify [V]:**

- the official `under_pressure` definition, the data-specification version and the
  missing-value convention;
- coordinate conventions and goalpost coordinates;
- the upstream data commit;
- the reason for the three missing Ligue 1 fixtures;
- whether `statsbomb_xg` uses body part;
- the research-gap statement;
- the references marked [V] in Section 17.

# 17 References and methodological foundations

**Footedness and event-data analysis** (in the project bibliography `Proposal/footedness_references.bib`):

[1] D. P. Carey, G. Smith, D. T. Smith, J. W. Shepherd, J. Skriver, L. Ord, and A. Rutland,
"Footedness in world soccer: An analysis of France '98," *Journal of Sports Sciences*, 2001.
(`carey_footedness_2001`)

[2] D. P. Carey, D. T. Smith, D. Martin, G. Smith, J. Skriver, A. Rutland, and J. W. Shepherd,
"The bi-pedal ape: Plasticity and asymmetry in footedness," *Cortex*, 2009,
doi:10.1016/j.cortex.2008.05.011. (`carey_bi-pedal_2009`)

[3] A. J. Marcori, B. Giovanini, P. H. M. Monteiro, V. B. Nascimento, D. Brito de Souza, and
V. H. A. Okazaki, "How positional constraints affect footedness in football: A notational
analysis of five leagues in Europe," *Journal of Motor Behavior*, 2022,
doi:10.1080/00222895.2021.1980367. (`marcori_how_2022`)

[4] G. Morganti et al., "Footedness in male international football: Its association with
selection and progression," *International Journal of Sports Science & Coaching*, 2026,
doi:10.1177/17479541261418576. (`morganti_footedness_2026`)

[5] T. Decroos and J. Davis, "Player vectors: Characterizing soccer players' playing style
from match event streams," in *Machine Learning and Knowledge Discovery in Databases*, 2020,
doi:10.1007/978-3-030-46133-1_34. (`decroos_player_2020`)

[6] J. Brooks, M. Kerr, and J. Guttag, "Using machine learning to draw inferences from pass
location data in soccer," *Statistical Analysis and Data Mining*, 2016,
doi:10.1002/sam.11318. (`brooks_using_2016`)

**Held in the researcher's reference collection, not yet in the project bibliography.**
These are verified during the literature review, and no duplicate entries are created.

- Carter, StatsBomb conference report on left- and right-footed players (2024) **[V]**.
- "un-xPass: Measuring soccer player's creativity" (full text in `Literature/`) **[V: citation details]**.
- "Evaluating aerial duel ability of football players using height-adjusted Elo rating model"
  (full text in `Literature/`) **[V: citation details]**.

**Methodological foundations cited by the design but not yet held locally [V].** These are
not cited in any manuscript until they have been obtained and checked.

- Szczepański and McHale, event-based pass-completion (xPass) model; the basis of the pass
  difficulty model.
- Fernández et al., event-only expected-goals model (Appendix 5); the basis of the shot
  difficulty model.
- StatsBomb Open Data events specification; the definitions of `under_pressure`, body part,
  outcomes and coordinates.
- Brier, definition of the Brier score.
- Elo, the Elo rating system.
- A reference text on regularisation and statistical learning (cited in v1.2).
- A reference text on multilevel (hierarchical) models and partial pooling.
- A reference for the Jeffreys prior.

# Appendix A: Changes from v1.2

| Topic | v1.2 | v1.3 |
|---|---|---|
| Data | at least three consecutive seasons; women's pilot (WSL) | StatsBomb 2015/16 men's, four leagues; single season is the primary feasibility dataset |
| Evaluation periods | cross-season A/B/C for returning players; refit on B alone | within-season A/B/C by global date cutoffs; final refit on A $\cup$ B (preferred, subject to Phase 0) |
| Experiment 1 estimand | left-foot usage (left = 1) | conditional right-foot probability $\Pr(F=1 \mid \mathbf{x}, p)$; not pre-action |
| RQ1 | context and individual responses vs historical usage | revised wording (Section 2), with explicit second part on player-specific effects |
| M1/M2 | per-player intercept; L2 on slopes | partially pooled intercept; M2 slopes $\boldsymbol{\beta} + \mathbf{b}_p$, diagonal covariance, separate variances, small set $\mathcal{S}$ |
| Both-feet requirement | both labels required in the fit period | removed for fitting; one-sidedness reported as strata |
| F4 | shot $\times$ pressure, shot $\times$ goal distance | prespecified interactions among F1–F3 features, valid for passes only |
| Pass direction | unspecified | goal-relative angle $\varphi$, sine/cosine encoding |
| Historical baselines | smoothing to be prespecified | fixed Jeffreys smoothing for H0, H1 and B0 |
| Primary metric | macro Brier score | player-macro log loss (Brier score secondary) |
| Comparisons (Exp. 1) | M2 vs M1, feature-set steps | primary M2$_{\text{final}}$ vs H1; explanatory M1$_{\text{final}}$ vs H1 and M2$_{\text{final}}$ vs M1$_{\text{final}}$ |
| Bootstrap | by player, all windows together | paired player-cluster, 10,000 replicates, percentile intervals |
| B3 | foot-specific logistic effect | hierarchical $\theta_p + \delta_{p,f}$ with estimated variance components |
| Elo | ratings start at zero in the fit period | initialised from static estimates; forward-only; nesting at $K=0$ |
| Pressure | recorded pressure | native StatsBomb `under_pressure` flag; no reconstruction |
| Execution | not specified | Phase 0, then Experiment 1 completed and frozen, then Experiment 2 |
| Test protection | not specified | cutoffs from match dates and counts only, frozen before any target analysis; test volume only in Phase 0; locked test data; unlock once per experiment |
| Label use | foot labels withheld during evaluation | experiment- and model-specific information rules (Section 4.5) |
| Dynamic-rating uncertainty | not specified | method deferred to the Experiment 2 protocol; otherwise point estimates; intervals from the static model |
