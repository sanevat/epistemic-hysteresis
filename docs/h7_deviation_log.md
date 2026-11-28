# H7 (memory and hysteresis) — Deviation & Event Log

Per `docs/h7_preregistration.md`, every deviation is recorded here **before**
analysis. Absence of an entry means the frozen protocol was followed exactly.

## Preparation — 2026-11-16

- Design frozen in `results/h7_manifest.json` (schedules, code hashes, power).
- Mechanism check before freezing: 3 trivial Claude Code calls (not data, not in
  the ledger): `--session-id` then `--resume` recalled the earlier turn; a
  `--fork-session` branch recalled it too; the main thread did not see the fork.
  The test session store was deleted.
- Shared code changes are additive: new `agents/threads.py`, `rich/h7.py`,
  `scripts/h7_run.py`. `rich/live.py`, `rich/paer.py` and all H6 artifacts are
  unchanged.

## Stage A (dev)

- **Smoke 2026-11-16** (`results/h7_dev_smoke`, slice 0:1, authorization
  `h7-dev`): 12 calls, 0 errors, all `claude-sonnet-5-5`; memory arm, value:Mp;
  each agent's first call created its thread, later moves resumed it (uncached
  input grew turn by turn), all 4 probes ran on forks; session compliant; every
  thread store deleted afterwards.
- **Main 2026-11-16** (`results/h7_dev`, slice 1:, authorized by the author):
  228 calls, 0 errors, all `claude-sonnet-5-5`, clean `finish` in the ledger
  (the ledger's `config` field reads `h6-live`: `run_live` hard-codes that label;
  the authorization id `h7-dev` is the identifier). Stage A total: 240 calls,
  0 thread-continuity or fork errors, **24/24 sessions compliant** (every
  required act produced), no thread store left. **Gate A → B passes.**
- Descriptive only (memory arm; pilot families; NOT comparable as a contrast:
  the stateless numbers are the II-A pilot, a different run): recipient
  depth-3 S0 Mp 8/8, Mm 0/8, Me 0/8 (stateless II-A: 8/8, 1/8, 0/8); recipient
  PAER 8/8, 6/8, 5/8 (II-A: 24/24); source depth-2 S0 8/8, 8/8, 2/8 (II-A: 8/8,
  8/8, 7/8); source PAER 24/24. Every wrong answer attributes a definite value
  where the target is UNKNOWN; none is the stale (misread) value.

## Stage B (test) — not authorized
