# H6 Part II — Stage II-B execution plan (prepared 2026-11-19; NOT RUN, awaiting authorization)

- **Status:** no Stage II-B model call has been made.
- **Design:** the frozen H6 design (`docs/h6_preregistration.md`, Part II)
  plus the addendum `docs/h6_part2_addendum_preregistration.md`, registered
  today before any session.
- **Unchanged:** PAER v1.0 and the Part I results.

## 1. What was verified (offline, no model call)

`scripts/h6_part2_verify.py` writes
`results/h6_part2_preexecution_verification.txt`. Result: **44 PASS, 0 FAIL**.

| area | result |
|---|---|
| frozen artifacts | config hashes = manifest; PAER v1.0 source = `7012d1f`; `h6_analysis`, `h6_design`, `h6_methods`, `h6_power`, `paer` unchanged since the freeze `38e9844`; `live.py` changed only by the logged QuotaExhausted stop (`f7ade9e`); Part I results unchanged since `7eb2468` |
| schedule | 288 sessions = 12 families × 4 ordered pairs × 3 cells × 2 source roles, each once, in the frozen seeded order; live families disjoint from the 4 pilot families; both models pass the Part I gate (Claude 0.17%, GPT 0.06% invalid) |
| genuine exchange | in all 288 designed runs every message an agent receives was produced earlier by its partner's own move (1,032 receipts, 0 exceptions); a rule-following stand-in complies at all 1,776 decision points |
| private histories, isolation | 0 partner-private observations (reading, verification, undelivered messages) in any action or probe prompt; every prompt is rendered from the acting agent's own observations and the public rules |
| correction handling | the source sends exactly one correction in every session (96 per cell); Mp: correction, reply and confirmation all delivered; Mm: the confirmation is lost; Me: the recipient's reply to the correction is lost (twin of Mm, same recipient state) |
| delivery uncertainty | lost messages per cell logged; every Me session loses the reply |
| comparable conditions | recipient S0/PAER probe prompts in Mp/Mm are byte-identical to the frozen Part I prompts (384/384); oracle targets Mp TRUE, Mm and Me UNKNOWN |
| stop rule | a deviation ends the session as NONCOMPLIANT without probes |
| pipeline | mock 288-session run → frozen `analyze_live` → addendum; constant answers give BA 0.5 and δ 0 |
| real pilot data (96 sessions, 956 calls) | every logged move and probe prompt re-renders exactly from the agent's own prefix (576 steps); every receipt in compliant sessions follows the partner's produced move; every answer from the pinned model |
| CLIs | Claude Code 2.1.317 and codex-cli 0.167.2 installed = pinned (version query only) |
| tests | full offline suite: **632 passed** (6 new in `tests/test_h6_part2.py`) |

## 2. The four pairs

| ordered pair (A, B) | type | sessions | moves (max) | probes (max) | calls (max) |
|---|---|---|---|---|---|
| Claude–Claude | homogeneous | 72 | 444 | 288 | 732 |
| GPT–GPT | homogeneous | 72 | 444 | 288 | 732 |
| Claude–GPT | heterogeneous | 72 | 444 | 288 | 732 |
| GPT–Claude | heterogeneous | 72 | 444 | 288 | 732 |
| **total** | | **288** | **1,776** | **1,152** | **2,928** |

- **Models:**
  - Claude: `claude-sonnet-5-5` via Claude Code `claude -p`.
  - GPT: `gpt-6-astra` via Codex CLI, effort medium.
- **Configs:** probes use each model's Part I config unchanged. Moves use the
  frozen `ACT_SYSTEM`.
- **Families:** 12 live families (6 `new_structure`, 6 `new_surface`) × cells
  Mp, Mm, Me × source A/B.
- **Probes:** every compliant session is probed under **S0 and PAER v1.0**:
  - the recipient's depth-3 licM probe;
  - the source's depth-2 counterpart.
- **Calls per model (max):** Claude 1,464 (888 moves, 576 probes); GPT 1,464.
- **Budget:** hard cap **3,220 attempts** (1.10 × maximum), shared by both
  models, under authorization `h6-live-claude-gpt_astra`. Realised calls are
  lower, because a noncompliant session stops early and has no probes.

## 3. Analyses (all fixed before data)

- **Primary H6p** (frozen):
  - Estimand: δ_f = [BA(Claude,GPT) + BA(GPT,Claude)]/2 − [BA(Claude,Claude)
    + BA(GPT,GPT)]/2, under standard prompting. It cancels every additive model,
    role and family effect.
  - Test: exact sign-flip over the 12 families, plus a family bootstrap CI.
  - Decisions: SUPPORTED / CONTRADICTED (±0.20) / INCONCLUSIVE.
  - CONTRADICTED is the expected outcome if both models follow the protocol,
    because delivery is normalized.
- **Frozen secondaries:**
  - the same contrast under PAER;
  - live PAER − S0 on J_M per recipient model;
  - compliance by model, act and pair;
  - cross-agent prediction;
  - the Mm/Me twin check.
- **Addendum** (secondary, Holm within each family):
  - A: directional partner effects DBA(Y → X) − DBA(X → X);
  - B: pair type on over-attribution (Mm, Me);
  - C: pair type on epistemic recovery (Mp).
- **Addendum, descriptive and sensitivity:**
  - descriptive direction asymmetry;
  - episode-level stratified permutation sensitivity.
- **Statistical units:** each session is one independent episode, used once.
  Inference is over families (the frozen rule), with the episode-level
  permutation as a pre-registered sensitivity analysis.
- **H1–H5 in live sessions:**
  - Evaluable without changing definitions: only the H4b estimand (live J_M)
    and the H5a estimand (live PAER − S0), both descriptively per recipient
    model.
  - Not evaluable: H1, H2, H3, PI, H4a, H4c.
  - H5b needs a separate experiment (section 7).

## 4. Power (12 families, k = 2; 400 simulations each)

The estimand and test are the frozen ones (`h6_power._live_once` + sign-flip).

| true δ on BA | fully compliant (frozen) | compliance 0.95 (frozen) | one sloppy actor 0.70 (frozen) | calibrated |
|---|---|---|---|---|
| 0 (false SUPPORTED) | 0.02 | 0.02 | 0.03 | 0.03 |
| −0.10 | 0.32 | 0.24 | 0.12 | 0.34 |
| −0.15 | — | — | — | 0.67 |
| −0.20 | 0.92 | 0.72 | 0.38 | 0.84 |
| −0.30 | 1.00 | 0.98 | 0.72 | 1.00 |

- **Calibrated scenario:** recipient over-attribution from Part I (Claude 0.90,
  GPT 0.35) and session compliance from the pilots (Claude 0.98, GPT 1.00).
- **P(CONTRADICTED) when δ = 0:** 1.00 calibrated, 0.998 frozen.
- **Reading:** the design detects a pair-type effect of about 0.20 on BA with
  power ≈ 0.84. It cannot detect effects below about 0.10.
- **Data:** `results/h6_part2_plan.json`; figure `fig_h6p2_design_power`.

## 5. Model limits and time

| | Claude Code (subscription) | Codex CLI (subscription) |
|---|---|---|
| calls (max) | 1,464 | 1,464 |
| median latency (Part I) | ≈ 8 s | ≈ 8.5 s |
| time, sequential | ≈ 3.3 h | ≈ 3.5 h |
| limit experience | Part I: usage limit after 932, 767 and 1,066 calls | no limit in 3,936 calls |
| expected stops | 1–2 | 0 |

**Total:** about 6.8 hours of calls if there are no stops. Sessions alternate
between models, so a Claude stop also pauses GPT.

## 6. Crash-safe execution

- **Runner:** `scripts/h6_part2_run.py`.
- **Dry run by default:** it calls a model only with `--execute`, which may be
  used only after authorization.
- **Launch:** detached, as in Part I. Claude Code can reap background shells.

  ```
  Start-Process python 'scripts/h6_part2_run.py','--prefix','results/h6_live_k2_s1','--execute' -WindowStyle Hidden -RedirectStandardOutput results\h6_live_k2_s1_stdout.log -RedirectStandardError results\h6_live_k2_s1_stderr.log -PassThru
  ```

- **Resume:**
  - It continues the frozen order from the first session not in the ledger.
  - It refuses a ledger that is not a prefix of the order.
  - Every new segment gets a new prefix (`_s2`, `_s3`, …).
  - The remaining budget comes from the crash-safe ledger. A killed segment is
    charged from its raw log plus retries.
- **Watcher:** 3 consecutive technical failures stop the run. The count is
  shared across both models and across moves and probes, and catches the
  Claude limit, which shows only as `exit 1`.
  - Each failure ends its session, which is excluded and not re-run (frozen
    rule).
  - The third failing call is not logged, so its session runs on resume.
  - **Cost: at most 2 excluded sessions per stop.**
- **Codex usage limit:** a recognised limit stops the run at once.
- **Killed process:** a session that was in progress keeps its logged calls and
  is excluded.
- **Drift guards:**
  - each slot's CLI version is checked before the first call;
  - every call's served model string is checked against the pin;
  - a drift stops the run cleanly.
- **After the run:**
  1. Integrity check (counts, order, no duplicates, prompt hashes, model
     strings, budget).
  2. Deviation log.
  3. **Commit the raw data before analysis.**
  4. `python scripts/h6_part2_analyze.py`, which writes the frozen and addendum
     analysis JSON, statistical tables (`docs/h6_part2_tables.md`) and CSV
     exports of sessions, moves, probes and calls.
  5. `python paper/figure_scripts/make_all.py`.
  6. Report.

## 7. Separate experiment (prepared, not authorized, not budgeted here)

`docs/h6_part2_live_probe_extension_preregistration.md` re-probes the compliant
Stage II-B transcripts with U, C, E and A1, so that H5b and H6c can be tested
on live histories. It needs at most 1,152 calls and its own authorization.

## 8. Figures, tables, exports

- **Already drawn** (PDF, SVG, 400-dpi PNG, with CSV data and captions):
  - `fig_h6p2_design_power` (budget and power);
  - `fig_h6p2_pilot_pairs`, `fig_h6p2_pilot_recovery` and
    `fig_h6p2_pilot_compliance`: II-A pilots, 4 pilot families, labelled
    descriptive.
- **Stage II-B figures:** `fig_h6p2_main_pairs`, `fig_h6p2_main_recovery`
  and `fig_h6p2_main_compliance` are scripted and tested on mock data. They are
  drawn only once the Stage II-B analysis exists.
- **Pilot tables and exports:** `docs/h6_part2_pilot_tables.md`,
  `results/h6_part2_pilot_export/`.

## 9. Not done

- No Stage II-B call.
- H7 and the original H3 not started.
- The live probe extension not run.
