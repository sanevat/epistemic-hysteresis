# H8 results — GPT-6 Astra stage

- **Run:** 2026-11-24/25, segment `results/h8_gpt_astra_s1`. Raw data were committed before analysis.
- **Design:** frozen at commit `1ab97b6`; preregistration in `docs/h8_preregistration.md`.
- **Authorization:** GPT-6 Astra slot only. The Claude Sonnet 5.5 slot of H8 has **not** been run, so **H8d (generalization across models) is not evaluated**.
- **Sources:** all numbers below are read from `results/h8_analysis.json`, produced by the frozen `rich/h8_analysis.py`. Full tables are in `docs/h8_tables.md`.

## Execution and integrity

| | |
|---|---|
| conversations / calls | 3,600 / 4,680 (all planned), frozen randomized order, one segment |
| attempts charged | 4,687 (cap 5,148); cost $0, Codex CLI subscription |
| served model / CLI | `gpt-6-astra` (requested id; Codex does not echo the server model) / codex-cli 0.167.2 |
| prompts | every executed prompt's sha256 = frozen manifest. These prompts are certified (main probes: surface-matched depth certificates), have 0 isolation leaks, and every target = the oracle |
| technical failures | 2 (Codex "Reconnecting… request timed out" / "workspace routing discovery failed"), excluded by the missing-data rule; 7 calls retried |
| watchdog | 2 events, both at a wake from host sleep, 1 termination; no error |
| integrity | `scripts/h8_integrity.py` ALL PASS (`results/h8_gpt_astra_integrity.txt`) |

The host PC slept twice, on 2026-11-24 from 15:53 to 16:25 and on 2026-11-25 from 05:03 to 13:12. Details are in `docs/h8_deviation_log.md`.

## Primary tests

Unit: family (15). 95% family-bootstrap CI. Two-sided family sign-flip. Holm over H8a–c.

| test | estimate [95% CI] | p (Holm) | decision |
|---|---|---|---|
| **H8a** depth: BA(d5) − BA(d3), S0 | −0.022 [−0.083, +0.044] | 0.793 | **CONTRADICTED**: no depth effect within ±0.10 |
| **H8b** hysteresis: BA delayed − early, S0, d4–5 | −0.025 [−0.075, +0.022] | 0.793 | **CONTRADICTED**: no hysteresis within ±0.10 |
| placebo: exact repeat − early | +0.014 [−0.008, +0.039] | — | null, as expected (sampling noise) |
| **H8c** PAER v1.1 − S0: J, d4–5 | +0.200 [+0.111, +0.294] | 0.006 | **SUPPORTED** |
| **H8d** generalization | — | — | **NOT EVALUATED**: Claude slot not run |

All three verdicts hold under the valid-answers-only sensitivity analysis.

## What GPT-6 Astra does

**Every scaffold is at ceiling.**
- PAER v1.1, frozen PAER v1.0, E and A1 all reach BA = J = 1.000, with every family correct, at d3, d4 and d5, in every cell and on every foil.
- PAER v1.1 − v1.0 = 0 at every depth.
- PAER v1.1 − E = 0 and PAER v1.1 − A1 = 0 on J at d4–5. The preregistered label is MATCHED.
- The incomplete d4 ledger and the false sentence in the d5 ledger of PAER v1.0 did **not** cost GPT any accuracy.

**Standard prompting (S0) makes one kind of error: over-attribution in the m cell.**
- In the m cell the last link is lost and the target is UNKNOWN. In some of these cases S0 answers the true value instead.
- S0 never errs in p cells or on foils. There are no stale or under-attribution answers and no invalid answers.

**Accuracy in the m cell (S0, early correction, family means):**

| | d3 (recipient) | d4 (source) | d5 (recipient) |
|---|---|---|---|
| S0 \| early | 0.678 | 0.967 | 0.633 |
| S0 \| delayed | 0.611 | 0.922 | 0.578 |
| S0 \| exact repeat | 0.656 | 0.956 | 0.700 |
| PAER v1.1 − S0 on J | +0.322 [+0.122, +0.533] | +0.033 [0.000, +0.067] | +0.367 [+0.200, +0.544] |

**Profile across depths.**
- The depth profile is **not monotone**. S0 is nearly perfect at d4 and equally imperfect at d3 and d5. The d4 − d3 and d5 − d4 increments are +0.144 and −0.167 on BA, and the slope is −0.011 [−0.042, +0.022].
- **This is exactly the pattern the depth-role confound predicts.** That confound was documented before the run in `docs/h8_depth_role_confound.md`: at d4 the asked agent is the *source* of the correction, and at d3 and d5 it is the recipient.
- The role-matched comparison, d3 vs d5 (H8a), shows no depth effect.
- The d4 dip in errors therefore cannot be attributed to depth. In the frozen design it is not identifiable as a role effect either, so it is reported descriptively only.

**The PAER effect at d4–5 is carried by d5.** At d4, S0 is already near the ceiling. The H8c estimate (+0.200) therefore averages a large gain at d5 and almost none at d4.

**Foils.**
- Foils are correct at 1.000 for every method and depth, so the model does not follow the shallow rule "missing confirmation means UNKNOWN".
- Joint localization (main = UNKNOWN and foil = TRUE) equals the m-cell accuracy for S0, and is 1.000 for every scaffold.

**Mechanism (formal rationalizers).**
- Every S0 error is an over-attribution that the oracle makes correct only if the model presumes that an **earlier** link of the chain arrived at the nested level:
  - d2 / e2 / d3 at depth 3;
  - additionally f2 / f3 at depth 5.
- None of these errors is rationalized by presuming the lost last link arrived.

**Report variant.**
- Descriptively, S0 errors at d3 occur only for flag and value reports: none-report families are 90/90 correct, pooled over the three S0 arms.
- At d5 all three variants err.

## Answers to the H8 questions (GPT-6 Astra only)

1. **Does depth increase errors?** No. Role-matched d5 vs d3 shows no difference, within ±0.10.
2. **Hysteresis at d4–5?** No. Delayed vs early correction differs by no more than ±0.10, and the exact-repeat placebo is null.
3. **Does PAER help?**
   - Yes, under the preregistered test: PAER v1.1 improves J at d4–5 by +0.20, with the gain at d5.
   - The frozen PAER v1.0 does exactly as well.
   - The simple strong baselines E and A1 also do exactly as well, so at these depths the specific PAER ledger adds nothing beyond them for GPT.
4. **Generalization across models:** not evaluated.
5. **Mechanism:** over-attribution only, i.e. presuming an earlier link arrived. There are no stale answers.

## Limitations

- Single model. The Claude slot was not run.
- Depth is confounded with protocol role at d4, which affects H8b, H8c and the per-depth profile. Depth is also confounded with chain length and prompt length.
- Every scaffold is at ceiling, so method comparisons among PAER v1.1, v1.0, E and A1 cannot discriminate.
- The served model is not echoed by Codex.
- Two calls were excluded, and two host-sleep interruptions are logged.

## Files

- Analysis: `results/h8_analysis.json`, `docs/h8_tables.md`, `results/h8_export/h8_calls.csv`.
- Figures, each as PDF, SVG and 400-dpi PNG, with data in `paper/figure_data/h8_*.csv` and captions in `paper/figures/CAPTIONS.md`:
  - `fig_h8_depth`;
  - `fig_h8_primary`;
  - `fig_h8_mechanism`;
  - `fig_h8_design`.
- Scripts: `scripts/h8_analyze.py`, `scripts/h8_integrity.py`, `paper/figure_scripts/figs_h8.py`.

**Analysis-driver note:** with one model, `scripts/h8_analyze.py` reports H8d as NOT EVALUATED. It keeps the frozen rule's vacuous one-model output in `frozen_rule_output_with_one_model`. The frozen `rich/h8_analysis.py` is unchanged.
