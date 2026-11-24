# H8 deviation log

## Preparation and freeze — 2026-11-23 (NO model call)

- **Request:** the user asked to prepare H8 (higher-order epistemic hysteresis
  and PAER beyond depth 3) with Claude Sonnet 5.5 and GPT-6 Astra, to run
  offline tests, compute the exact budget, freeze the design in Git and stop for
  authorization. No live call was made.
- **Feasibility finding:** the existing protocol has no certified depth-5 belief
  probe, and depth 4 exists only for flag reports and only for the recipient.
  Two prototypes were tried in scratch code, never in the repository:
  - an echo-note chain, in which every note gets a "received" reply: **no**
    certified depth-4/5 contrast;
  - a confirmation chain, in which each confirmation is confirmed by the next
    and the last is unanswered: certified contrasts at depth 3 (C = 1), 4
    (C = 2) and 5 (C = 3).

  The confirmation chain was adopted.
- **Decision by the user (2026-11-23):** PAER v1.0 rendered verbatim is
  incomplete at depth 4 and contains a false ledger sentence at depth 5. The
  user chose **"v1.1 primary, v1.0 secondary"**. PAER v1.1 is a new, separately
  versioned module. `rich/paer.py` (v1.0) is unchanged.
- **Additive code changes, with no change to any earlier prompt or target**
  (25,958 prompts in 27 run configs re-rendered identically):
  - `rich/protocol.py`: new ack regimes `mutual2` / `mutual3`, padded layouts
    `a<k>` / `b<k>`, surfaces t7–t10;
  - `rich/model.py`: new probe set `h8`;
  - `rich/baselines.py`: legacy translation reads the layout letter;
  - `rich/validation.py`: certificate verification looks up any probe set;
  - `rich/heldout.py`: resolves `H8_` cells;
  - `rich/runner.py`: renders method `PAER11` with `rich/paer_v11.py`.
- **New modules and scripts:**
  - `rich/h8_design.py`, `rich/h8_analysis.py`, `rich/h8_power.py`,
    `rich/paer_v11.py`;
  - `scripts/h8_prepare.py`, `scripts/h8_run.py`, `scripts/h8_verify.py`,
    `scripts/h8_analyze.py`;
  - `paper/figure_scripts/figs_h8.py`;
  - `tests/test_h8.py`.
- **Earlier experiments:** nothing was run or changed (H1–H7). H7 Stage B, the
  original H3 and the H5b live-probe extension remain unrun.

## GPT-only authorization, Codex watchdog, confound addendum — 2026-11-24 (before any H8 call)

- **Authorization (user, 2026-11-24):** the GPT-6 Astra portion of H8 only:
  4,680 planned invocations, strict cap 5,148 attempts (ledger
  `h8-gpt_astra`), Codex CLI subscription only, no metered API fallback. The
  Claude H8 portion, H7, H3 and any other experiment are **not** authorized.
  H8d (generalization across models) therefore cannot be evaluated in this
  stage and will be reported as "not evaluated", not as a verdict.
- **Codex watchdog (authorized by the user).** New operational tool:
  `src/epistemic_hysteresis/agents/codex_watchdog.py` and
  `scripts/codex_watchdog.py`. It is a separate detached process attached to
  the runner PID.
  - It terminates only `node.exe` / `codex.exe` descendants of that runner
    that were created after the watchdog started and are older than 420 s,
    together with everything they spawned. 420 s is the frozen adapter
    timeout of 300 s plus 120 s of grace.
  - It is PID-reuse safe, logs crash-safely (JSONL, fsync), stops after at
    most 200 terminations, never starts a process and never re-sends a prompt.
  - Retries stay the adapter's (`max_retries` 2), and every attempt is charged
    to the ledger and the cap. Usage limits still stop the run
    (`QuotaExhausted`).
  - Tested offline in `tests/test_codex_watchdog.py`, with no model call. The
    tests include an end-to-end reproduction of the H6 Part II Windows pipe
    hang, using the real adapter and a fake CLI: 2 attempts charged, one
    record, no duplicate.
  - No frozen file is changed. The manifest hashes are identical and
    `scripts/h8_verify.py` gives 20 PASS.
- **Depth-role confound documented** in `docs/h8_depth_role_confound.md`. The
  asked agent is the recipient at d3 and d5 and the source at d4. H8a
  (d5 − d3) is role-matched; H8b and H8c pool d4–5 and are role-mixed.
  Documentation only: no outcome, rule or analysis changed.
