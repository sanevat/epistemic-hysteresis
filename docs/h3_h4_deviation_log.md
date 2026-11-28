# H4 / Protocol-Invariance Experiment — Deviation and Missing-Data Log

Entries are written **before** any analysis. The pre-registration
(`docs/h3_h4_preregistration.md`), prompts, oracle, slots, baselines and
analysis code are frozen at commit `d034783`.

## Execution summary (2026-11-04)
- **Run:** smoke (schedule index 0), then main (indices 1–1223), each in a
  single, uninterrupted run with prefix `results/h3_h4_main`.
- **Calls:** 1224 attempts, 0 retries, 0 failed calls, 0 invalid responses.
- **Model and CLI:** `claude-sonnet-5-5` on every call; CLI 2.1.317 with an
  unchanged binary hash throughout.
- **Deviations:** none. No missing-data rule had to be applied.
- **Reporting note (not a deviation of the design):** the frozen taxonomy's
  candidate presumptions predate the mutual-acknowledgment confirmation (f2).
  An f2-extended rationalizer analysis is reported as post-hoc exploratory in
  `results/h3_h4_error_mechanisms.json`; it changes no classification.
