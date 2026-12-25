# Phase 0.1: researcher's predictions (learning exercise)

Recorded 2026-12-22, **before** the real-data integrity and calendar audit
was run. These predictions are part of a learning exercise. They are not
research hypotheses, and they did not influence the audit
implementation, any exclusion, the cutoff selection or any research
decision. The comparison with the observed results is in Appendix A of
`reports/phase0_1_integrity_calendar.md`.

| # | Topic | Prediction | Researcher's reasoning (summarised) |
|---|---|---|---|
| 1 | Event UUID duplicates across matches | None | The provider assigns unique identifiers to individual events. This is an empirical assumption to be checked. |
| 2 | Event index continuity | No gaps or duplicates within matches | Phase 0.1 keeps the full event sequence and restricts only the fields, so the original index sequence should be preserved. Any gap would point to the source or the loader. (The initial expectation of gaps came from imagining pass-only selection.) |
| 3 | Unexpected team ids | None | An event's team id and an individual's id are different entities. Event team ids should match the metadata home or away team. |
| 4a | League with most matchweek–date inversions | Premier League | Fixture congestion, European and cup commitments, postponements. A qualitative expectation, not a causal claim. |
| 4b | Rescheduled fixtures (more than 7 days from the matchweek reference date), four leagues | 6 | As above. |
| 5 | Matchweek split 1–19 / 20–28 / 29–38 | Chronology violations in at least one league | Postponed matches can cross the intended boundaries. |
| 6a | Month of $d_1$ | December 2015 | — |
| 6b | Month of $d_2$ | February 2016 | — |
| 6c | Deviation of realised cumulative shares from 50% and 75% | Within ±1 percentage point each | Whole dates are kept, and with 1,517 matches the per-date granularity is small. |
