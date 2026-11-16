# H7 — Experiment Protocol

Pre-registration: `docs/h7_preregistration.md`. Every stage needs its own
explicit authorization. Nothing runs automatically.

## Stages

| stage | content | sessions | calls (max / hard cap) | authorization |
|---|---|---|---|---|
| prepare | `python scripts/h7_run.py prepare`: schedules + manifest | — | 0 | — |
| A (dev) | memory arm only, 4 H6 compliance-pilot families, 1 replicate: checks the memory mechanics and compliance with memory. Exploratory; never pooled with B | 24 | 240 / 264 | `h7-dev` |
| B (test) | both arms, 8 confirmatory families, 2 replicates | 192 | 1,800 / 1,980 | `h7-test` |
| analysis | `python scripts/h7_run.py analyze`; raw data committed before analysis | — | 0 | — |

Smoke: the first session of the stage (`--slice 0:1`), then the rest
(`--slice 1:`), as in H5.

**Gate A → B:** B runs only if in A the memory mechanics work (no fork/continuity
errors) and memory-arm compliance is ≥ 80%. Nothing in the design, prompts or
analysis may change after A; if A fails, H7 is stopped and the failure reported.

## Commands

```
python scripts/h7_run.py run --stage dev  --slice 0:1 --prefix results/h7_dev_smoke --execute
python scripts/h7_run.py run --stage dev  --slice 1:  --prefix results/h7_dev       --execute
python scripts/h7_run.py run --stage test --slice 0:1 --prefix results/h7_test_smoke --execute
python scripts/h7_run.py run --stage test --slice 1:  --prefix results/h7_test      --execute
python scripts/h7_run.py analyze --sessions results/h7_test_smoke_sessions.jsonl,results/h7_test_sessions.jsonl --out results/h7_results.json
```

`run` refuses to start if the schedule or any frozen code file differs from
`results/h7_manifest.json`.

## Access and cost

Claude Code headless, subscription login, API-key variables stripped (as H5/H6).
Memory sessions are written to Claude Code's session store under a dedicated
temporary directory per thread and deleted after the session. The raw call log
keeps every prompt hash, reply and session id. Context grows within a session
(≤ ~8 turns), so memory-arm calls are longer than stateless ones. Expect a
usage-limit pause in Stage B (H5 Stage B: one pause at ~1,660 calls).
