# H6 (cross-model generalization) — Deviation & Event Log

Per `docs/h6_preregistration.md`, every deviation is recorded here **before**
analysis. Absence of an entry means the frozen protocol was followed exactly.

## Preparation — 2026-11-11 (no model calls)

- Design, families, schedules, analysis and power frozen in Git. No model was
  called for H6; no H6 authorization exists.
- New-model slots (`gpt`, `gemini`, `open`) are unpinned: identifiers, dated
  snapshots, prices and cost limits are null in `configs/h6_models.json`.
- Changes to shared code are additive and leave every earlier prompt unchanged
  (the H4/H5 manifest hash tests pass): four new vocabularies in
  `rich/protocol.py`, H6 item resolution in `rich/heldout.py`, method dispatch
  through `rich/h6_methods.py` in `rich/runner.py`, two HTTP providers in
  `agents/providers.py`. `rich/paer.py` is byte-identical to `70cf82d`.

## Stage 0 (pin and smoke) — not authorized

## Stage I (Part I, single-model) — not authorized

## Stage II (Part II, two-agent) — not authorized
