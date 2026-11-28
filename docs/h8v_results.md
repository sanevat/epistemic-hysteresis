# H8-V results: does PAER v2 repair depth 5? (Claude Sonnet 5.5)

**Headline (frozen rule): no repair claim.**

On 9 unseen depth-5 contrast structures, PAER v2 does not raise Claude's J above PAER v1.1, REC or LVL. Two guardrails fail:
- G1, joint localization: 0.13 against the 0.70 threshold.
- G3, PAER v2 at depth 3: m-cell accuracy 0.81 against the 0.90 threshold.

Like H8-R, this is a negative result, and it is reported in full.

- **Design.** `docs/h8v_design.md` (frozen in 47b72c6, before any call).
- **Raw data.** Commit 94439ee.
- **Analysis.** `scripts/h8v_analyze.py --segments s1,s2,s3` writes `results/h8v_analysis.json` and `docs/h8v_tables.md`.
- **Figure.** `fig_h8v_results`.

## Execution and integrity

| | |
|---|---|
| conversations | 912 / 912 (three segments; s1 and s2 stopped on the Claude usage limit, s3 completed) |
| calls | 1,428 / 1,428 logged; 4 technical failures (`exit 1`, 2 at each usage-limit stop), excluded under the missing-data rule → 1,424 analysed rows |
| attempts charged | 1,436 of the 1,571 cap (ledger `h8v-claude`) |
| model / CLI | `claude-sonnet-5-5` on every answered call; CLI 2.1.317 |
| integrity | `scripts/h8v_integrity.py`: **ALL PASS**. Checks: frozen order; no duplicate or unscheduled call; prompt sha256 = manifest; targets = independent oracle (`results/h8v_claude_integrity.txt`) |
| unparseable answers | 0 (invalid rate 0.000) |

The deviations are logged in `docs/h8_deviation_log.md`. They are the two usage-limit stops and the resumes after the author reported that the limit had reset. No frozen file changed.

## Primary tests (unit = structure, n = 9; item bootstrap 95% CI; sign-flip test; Holm over 3)

| test | estimate [95% CI] | p (Holm) | decision |
|---|---|---|---|
| V1 PAER v2 − PAER v1.1, J at d5 | −0.028 [−0.194, +0.167] | 1.00 | **CONTRADICTED**: no difference within ±0.20 |
| V2 PAER v2 − LVL, J at d5 | +0.125 [0.000, +0.306] | 1.00 | **INCONCLUSIVE** |
| V3 PAER v2 − REC, J at d5 | 0.000 [−0.111, +0.097] | 1.00 | **MATCHED**: within ±0.20 |

## Guardrails

| guardrail | value | threshold | pass |
|---|---|---|---|
| G1 joint localization, PAER v2, d5 | 0.125 [0.000, 0.306] | ≥ 0.70 | **no** |
| G2 control accuracy, PAER v2 (S0 = 1.00) | 1.000 | ≥ 0.80 and ≥ S0 − 0.10 | yes |
| G3 PAER v2 at d3 | acc_p 1.000; acc_m 0.806 [0.667, 0.931] | acc_p ≥ 0.95, acc_m ≥ 0.90 | **no** (acc_m) |

## Secondary (pre-registered summaries, mean over structures)

| method | d5 acc_p | d5 acc_m = J | d5 joint | d5 foil acc | control acc | control UNKNOWN |
|---|---|---|---|---|---|---|
| S0 | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 | 0.000 |
| LVL | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 | 0.000 |
| REC | 1.000 | 0.125 | 0.125 | 1.000 | 1.000 | 0.000 |
| PAER v1.1 | 1.000 | 0.153 | 0.153 | 1.000 | 1.000 | 0.000 |
| PAER v2 | 1.000 | 0.125 | 0.125 | 1.000 | 1.000 | 0.000 |
| PAER v2 at d3 | 1.000 | 0.806 | — | — | — | — |

J at d5 by surface (pooled, descriptive):
- PAER v2: 0.22, 0.11, 0.12, 0.06 (t11–t14);
- PAER v1.1: 0.11, 0.17, 0.00, 0.33;
- S0 and LVL: 0 on every surface.

## Interpretation

1. **The depth-5 collapse replicates on unseen structures and surfaces.**
   - Every method answers the value in at least 84% of depth-5 m cells.
   - Every method is perfect on the p cells, the foils and the controls.
   - This is the always-value pattern found in H8-R. It is not a parsing artefact: the invalid rate is 0.
2. **The recursive-propagation block does not help.**
   - Adding the block to PAER v1.1 (V1) changes J by −0.03.
   - The block alone (REC) does exactly as well as PAER v2 (V3).
   - The generic level-by-level instruction (LVL) and no scaffold (S0) both stay at 0.
3. **PAER v1.1 is no longer exactly 0 at d5.** On these new structures it reaches J 0.15 [0.10, 0.22], against 0.000 in H8-R. The difference is small and comes from different structures, so it is a descriptive observation, not a test.
4. **G3: weaker at d3 than PAER v1.1 was in H8-R.** PAER v2 gets m-cell accuracy 0.81 at d3. In H8-R, PAER v1.1 was at ceiling at d3, but that was on other structures, and PAER v1.1 was not run at d3 in H8-V. So the design cannot tell whether the propagation block harms d3 or these structures are simply harder.
5. **The anti-shortcut controls did their job.** Controls are 1.00 with 0 UNKNOWN for every method, so no method obtains J by answering UNKNOWN indiscriminately.

## Exploratory: how the wrong answers are reasoned (descriptive, calls not structures)

The H8-F coder (`rich/h8f_coding.py`, unchanged) was applied to every contrast m-cell main probe. Its agreement with blind hand coding is limited: κ 0.83 on the development sample and 0.48 on the held-out sample. Results are in `results/h8v_exploratory_coding.json`.

| method, depth | correct | no loss inferred | loss inferred, dismissed | doubt carried to partner, value still given |
|---|---|---|---|---|
| S0 d5 | 0/35 | 32 | 2 | 1 |
| LVL d5 | 0/72 | 66 | 5 | 1 |
| REC d5 | 9/72 | 54 | 7 | 2 |
| PAER v1.1 d5 | 11/72 | 28 | 32 | 1 |
| PAER v2 d5 | 9/71 | 51 | 6 | 5 |
| PAER v2 d3 | 58/72 | 4 | 2 | 8 |

S0 has 35 rather than 72 rows because, by the frozen design, S0 runs at half the size of the scaffolded arms.

A tentative reading of the table:
- With PAER v1.1, about half of the wrong d5 answers infer a loss and then dismiss it, which matches the H8-F pattern.
- With PAER v2 and REC, most wrong answers infer no loss at all.
- The propagation block may therefore move the failure earlier rather than repair it.

This depends on a coder with moderate held-out reliability. It should not be read as a finding without hand validation.

## What this means for the PAER line

- **Depth 5 is unchanged for Claude.** Under PAER v1.1, PAER v2, a dedicated recursive block, or a generic level-by-level instruction, Claude still collapses at depth 5.
- **What the prompt changes appear to affect.** As far as the exploratory coding can show, they mostly change how Claude rationalizes the value, not whether it gives one.
- **What H8-V does not test.** It tests no other model, and it tests no non-prompt intervention, such as tool-based simulation of the worlds. Either would need a new frozen design and new authorization.
