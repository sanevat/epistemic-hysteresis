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
(to be appended as they occur)
