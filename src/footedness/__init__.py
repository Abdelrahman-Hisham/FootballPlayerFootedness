"""Footedness study: analysis package.

This package holds the reusable, tested logic of the footedness PhD
project (StatsBomb 2015/16, four leagues). Notebooks and the runner
scripts in ``scripts/`` import from here; they do not duplicate logic.

Planned modules (Phase 0.1, standard library only):

- ``io``: locating raw StatsBomb files and streaming structurally
  projected records one match at a time (raw data is read-only).
- ``integrity``: file manifest hashing and structural integrity checks.
- ``schedule``: calendar audit and the global date-cutoff temporal
  partition (periods A/B/C).

Governing documents: ``Study Design/Footedness_Study_Design_v1.3.md``,
``docs/phase0_plan.md`` and ``docs/decision_log.md``.
"""
