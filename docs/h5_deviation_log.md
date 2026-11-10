# H5 (PAER) — Deviation & Event Log

Per `docs/h5_preregistration.md`, every deviation is recorded here **before**
analysis. Absence of an entry means the frozen protocol was followed exactly.

## Stage A (development) — authorized 2026-11-05

**Authorization.** H5 Stage A only: 288 planned Claude Sonnet 5.5 invocations,
strict 317-attempt cap, subscription billing only, no metered API. Stage B not
authorized.

### Pre-execution environment notes (not deviations)
- **Two `claude` CLIs on PATH.** This machine has the npm shim
  `C:\Users\User\AppData\Roaming\npm\claude.CMD` (version **2.1.317**) and a
  WinGet install (version **2.1.29**). The harness binds deterministically to
  `shutil.which("claude")`, which resolves to the npm shim at 2.1.317 — this is
  what both the runner's `expected_cli_version` guard (`_claude_cli_version`) and
  the headless adapter use, and it matches the frozen config. A bare-name
  `subprocess(["claude"])` can hit the 2.1.29 WinGet binary, but the harness never
  does. Recorded for provenance; no action needed.
- **Pre-execution verification:** `results/h5_dev_preexecution_verification.json`
  — all checks pass (579/579 offline tests; config hashes match the frozen
  manifest; 288/288 planned prompts match frozen manifest SHA-256 after
  replicate-label normalization; 0 isolation leaks; model/auth/caps correct;
  ledger `h5-dev` clean). No model calls made by verification.

### Execution events
- **2026-11-05 — Stage A executed, no deviations.** Smoke (`results/h5_dev_smoke`,
  slice `0:1`, 1 call) then main (`results/h5_dev`, slice `1:`, 287 calls) under
  ledger `h5-dev` with `DISABLE_AUTOUPDATER=1`. Totals: **288 invocations, 288
  attempts charged** (≤ 317 cap), **0 errors, 0 retries, 0 invalid parses**; all
  calls `claude-sonnet-5-5` / CLI `2.1.317` / `claude_headless` (subscription);
  288/288 sessions complete; **288/288 executed-prompt SHA-256 match the frozen
  manifest**. List-equivalent cost $18.13 (subscription, not metered API). The
  frozen order was followed exactly; no interruption, no resumption, no missing
  data.
- **2026-11-05 — Analysis, no deviations.** Ran `eh h5-analyze --stage dev` with
  the H4 S0 reference sessions + the dev sessions, and `--raw` for the token/cost
  secondary outcome (`results/h5_dev_analysis.json`).
- **2026-11-05 — Revision rule evaluated: NO REVISION.** No pre-registered
  condition fired (invalid 0% < 5%; 0 ledger-wording misreadings in 96 PAER
  outputs; PAER J_M 0.958 ≫ max(U,C) 0.208). PAER v1.0 remains frozen and carries
  into Stage B unchanged. Decision record: `results/h5_dev_stageA_decision.json`.
  No second version exists to preserve.

## Stage B (confirmatory) — authorized 2026-11-10

**Authorization.** Full H5 Stage B: 2,304 planned Claude Sonnet 5.5 invocations,
strict global ceiling of 2,534 subprocess attempts (ledger `h5-test`),
subscription billing only, no metered API. All eight methods (S0, U, C, PAER,
A1–A4). Not authorized: H6, the original H3, free-form agent experiments, domain
generalization.

### Pre-execution verification (not a deviation)
- `results/h5_test_preexecution_verification.json` — all checks pass, no model
  call made: HEAD `70cf82d`; `src/`, `configs/`, `tests/` byte-identical to the
  preparation commit `2f7d0b6` (PAER v1.0, analysis code and thresholds
  unchanged); config hashes match the frozen manifest; 12 test families, 4 per
  report variant, disjoint from dev; the regenerated schedule is identical to the
  frozen randomized order; 2,304/2,304 planned prompts match the frozen manifest
  SHA-256 (after replicate-label normalization) with identical oracle targets and
  certificates; 0 isolation leaks; 579/579 offline tests pass; ledger `h5-test`
  empty and no `results/h5_test*` data file exists (no Stage B result inspected);
  CLI 2.1.317, subscription login (`claude.ai`, first party), API-key variables
  stripped from the child; caps 2,304 planned / 2,534 hard.
