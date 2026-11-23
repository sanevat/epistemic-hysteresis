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
