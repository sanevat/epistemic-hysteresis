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
  call made: HEAD `de51687`; `src/`, `configs/`, `tests/` byte-identical to the
  preparation commit `0ab2f6d` (PAER v1.0, analysis code and thresholds
  unchanged); config hashes match the frozen manifest; 12 test families, 4 per
  report variant, disjoint from dev; the regenerated schedule is identical to the
  frozen randomized order; 2,304/2,304 planned prompts match the frozen manifest
  SHA-256 (after replicate-label normalization) with identical oracle targets and
  certificates; 0 isolation leaks; 579/579 offline tests pass; ledger `h5-test`
  empty and no `results/h5_test*` data file exists (no Stage B result inspected);
  CLI 2.1.317, subscription login (`claude.ai`, first party), API-key variables
  stripped from the child; caps 2,304 planned / 2,534 hard.

### Execution events
- **2026-11-10 20:58 CEST — smoke** (`results/h5_test_smoke`, frozen index 0):
  1 invocation, 1 attempt, `claude-sonnet-5-5`, CLI 2.1.317, prompt hash matches
  the manifest, session complete.
- **2026-11-10 20:58 → 2026-11-11 00:55 CEST — main segment 1**
  (`results/h5_test`, frozen indices 1–1665, detached runner,
  `DISABLE_AUTOUPDATER=1`). 1,665 conversations logged: 1,662 successful (all
  `claude-sonnet-5-5`; 2 succeeded on a second attempt, indices 476 and 1568 of
  the segment) and 3 failed.
- **D1 (interruption, usage limit) — 2026-11-11 00:55 CEST.** The subscription
  usage limit was reached. Three consecutive calls failed (`exit 1`, empty
  stderr, 2 attempts each) and the watcher stopped the runner as specified.
  Recorded before any analysis; no Stage B answer has been inspected (only
  error / model / attempt fields).
  - **Failed conversations (frozen indices 1663–1665; session rows with
    `parse_status = error`):**
    `H34_none_d11e11cr0d31e31__value__Mm__a__srcB__t2__r2__mPAER`,
    `H34_flag_d11e10cr0d31e31__value__Mp__a__srcB__t2__r1__mA4`,
    `H34_none_d11e11cr1d31e31__value__Mp__a__srcA__t2__r3__mA1`.
    Per the fixed missing-data rule they are excluded and **not re-run** (the
    runner refuses duplicates).
  - **Ledger:** segment 1 has a `start` entry without `finish` (runner killed),
    so it is charged crash-safely: 1,670 logged attempts + 2 in-flight allowance
    + 1 smoke = **1,673 of 2,534** used; 861 remain for the 638 remaining
    conversations.
  - **Resumption:** frozen order from index **1666**, new prefix
    `results/h5_test_r2`, same ledger and cap, after the usage limit reset.
- **2026-11-11 03:21 → 04:48 CEST — main segment 2** (`results/h5_test_r2`,
  frozen indices 1666–2303). 638 invocations, 638 attempts, 0 errors, 0 retries;
  clean `finish` entry in the ledger.
- **Run complete (recorded before analysis).** 2,304 of 2,304 scheduled
  conversations logged exactly once, in the frozen order (session files
  concatenated equal the frozen schedule). 2,301 valid responses
  (`claude-sonnet-5-5`, CLI 2.1.317 throughout); 3 failed calls (D1) excluded and
  not re-run; 0 unparseable responses. 2,304/2,304 executed-prompt SHA-256 match
  the frozen manifest. Ledger `h5-test`: **2,311 of 2,534** attempts charged
  (2,309 actual subprocess attempts + 2 crash-safe allowance for the killed
  segment). List-equivalent cost $144.54 (subscription, not metered API).
- **Missing data by cell (D1):** one response each from PAER licM value:Mm
  (family `H34_none_d11e11cr0d31e31`), A4 licM value:Mp
  (`H34_flag_d11e10cr0d31e31`) and A1 licM value:Mp
  (`H34_none_d11e11cr1d31e31`). Each affected family × method × cell keeps 7 of 8
  responses; family rates are means over valid responses, as pre-registered.
- **2026-11-11 — Analysis, no deviations.** Raw data were committed first
  (`7225eea`). Ran `eh h5-analyze --stage test` with the three session files
  and `--raw` for the cost outcome (`results/h5_test_analysis.json`), using the
  analysis code unchanged since `0ab2f6d`. PAER, prompts, items and thresholds
  were not modified after any Stage B response was observed.
- **2026-11-11 — Supplementary report (post-run addition, not a deviation).**
  `rich/h5_supplement.py` was written after the confirmatory analysis and
  produces `results/h5_test_supplement.json`: per-family tables, effect sizes, a
  global Holm adjustment, and robustness checks (leave-one-family-out,
  worst-case imputation of the D1 calls, split-half, segments, bootstrap seeds,
  S0 replication vs H4). Blocks not named in the pre-registration are labelled
  `post_hoc`; no pre-registered decision depends on this file. Results:
  `docs/h5_results.md`.
