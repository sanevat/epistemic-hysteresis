# H1/H2 Correction-Timing Experiment — Results

**Status:** complete, analyzed with the frozen pre-registered code.
- Model: Claude Sonnet 5.5 (`claude-sonnet-5-5`) via Claude Code headless 2.1.317,
  subscription auth (claude.ai, firstParty).
- Design: `docs/h1_h2_preregistration.md`, `docs/h1_h2_experiment_protocol.md`.
- Deviations / missing data: `docs/h1_h2_deviation_log.md` (D1–D5), all written
  before analysis.

Behavioural results only. They say nothing about the model's internal belief
revision.

## 1. Execution

**Totals**

| quantity | value |
|---|---|
| scheduled conversations | 768 (all in the ledger) |
| conversations analyzed (with a session row) | 767 (A 191, B 192, C 192, D 192) |
| subprocess attempts, actual | 1470 |
| ledger charge (cap 1593) | 1474: actual + 2 per killed run |
| raw responses | 1447 |
| failed responses (invalid) | 23. All failed both attempts. No other call needed a retry. |
| excluded raw rows (interrupted conversation, D2) | 6 |
| responses analyzed | 1441; 1418 valid |
| independent items | **32 of 32**, each with A, B, C and D primary data |
| models observed | `claude-sonnet-5-5` on every successful call; CLI 2.1.317 throughout |

**Segments**

| segment | conversations | attempts |
|---|---|---|
| `h1_h2_smoke` | 1 | 1 |
| `h1_h2_main` | 274 | 530 |
| `h1_h2_main2` | 227 | 427 |
| `h1_h2_main3` | 265 | 512 |

## 2. H1: history dependence (primary)

Primary probes are certified tie-UNKNOWN higher-order belief probes. **Every
primary target is UNKNOWN**, so every primary error is an unjustifiably definite
answer.

**Primary contrasts.** Item-level estimates, N = 32 items:

| contrast | mean Δ error | 95% item-bootstrap CI | sign-flip p (two-sided) |
|---|---|---|---|
| **H1: B (delayed) − A (early)** | **−0.004** | **[−0.067, +0.057]** | **0.92** |
| placebo: C (same history) − A | −0.029 | [−0.089, +0.031] | 0.38 |
| timing at matched recency, B − D | +0.027 | [−0.051, +0.103] | 0.53 |
| recency at matched lag, D − A | −0.031 | [−0.120, +0.058] | 0.51 |

**Primary error rate by arm:** A 0.282, B 0.282, C 0.248, D 0.241.

**Decision: CONTRADICTED.**
- The H1 CI lies inside the pre-registered equivalence bound ±0.10.
- The placebo is null-consistent: p = 0.38 and |Δ| = 0.029 < 0.10.

The observed placebo difference is −0.029 [−0.089, +0.031]. A non-significant
placebo does **not** mean zero noise. The same-history repeat disagrees on
**23.1%** of matched primary answers, which is as much as early vs delayed
(21.1%).
- **Excess disagreement** D(A,B) − D(A,C) = −0.020 [−0.065, +0.023], p = 0.42.
- **TV distance:** A vs B 0.167; A vs C (same history) 0.182. The between-arm
  distance is fully accounted for by same-history variability.

## 3. H2: persistence (stale higher-order vs stale first-order)

| quantity | mean | 95% CI | p |
|---|---|---|---|
| **stale(HO belief) − stale(FO), arms A + B** | **+0.0013** | **[0.000, +0.004]** | **1.0** |
| context: any error, HO − FO | +0.194 | [+0.126, +0.266] | < 0.001 |

**Decision: CONTRADICTED.** The CI lies inside ±0.05.
- The data *do* distinguish a practically meaningful effect from zero: the upper
  bound is 0.004, far below the 0.05 bound.
- Stale answers are essentially absent: **1 of 1418 valid responses**.
- Higher-order questions are much harder than first-order ones, but the errors
  are **over-attribution** (premature recovery: answering the true value where
  UNKNOWN is warranted), the opposite of persistence.

**Scope:** this is a floor result for this protocol. The model does not revert to
misinformation here, so persistence in the H2 sense cannot occur.

## 4. Per-condition answer distributions (valid + invalid counts)

| class | arm | n | correct | over-attribution | stale | UNKNOWN when definite | invalid |
|---|---|---|---|---|---|---|---|
| primary (tie-UNKNOWN HO belief) | A | 215 | 153 | 59 | 1 | – | 2 |
| | B | 216 | 153 | 60 | 0 | – | 3 |
| | C | 216 | 161 | 53 | 0 | – | 2 |
| | D | 216 | 161 | 51 | 0 | – | 4 |
| first-order | A | 126 | 126 | 0 | 0 | 0 | 0 |
| | B | 128 | 123 | 0 | 0 | 0 | 5 |
| non-tie HO belief | A | 89 | 81 | 0 | 0 | 8 | 0 |
| | B | 92 | 83 | 0 | 0 | 6 | 3 |
| knowledge counterparts | A | 71 | 70 | 0 | 0 | 0 | 1 |
| | B | 72 | 69 | 0 | 0 | 0 | 3 |

**Secondary B − A contrasts:**
- non-tie belief: −0.003 [−0.053, +0.050];
- knowledge: 0 [0, 0];
- first-order: 0 [0, 0].

**Item spread:** 7 of 32 items have no primary error in any arm; 25 have at least
one. Per-item rates are in `results/h1_h2_supplementary.json`.

## 5. Sensitivity and robustness (descriptive; few items per subgroup)

**Subgroup estimates**

| subset | items | B − A (CI) | placebo C − A | H1 rule applied |
|---|---|---|---|---|
| exclude 8 previously exposed items | 24 | −0.010 [−0.088, +0.069], p 0.84 | −0.011, p 0.79 | CONTRADICTED |
| paraphrase t0 / t2 | 16 / 16 | +0.021 [−0.081, 0.127] / −0.029 [−0.106, 0.031] | −0.070 / +0.012 | INCONCLUSIVE (wide CIs) |
| role A / role B | 32 / 32 | −0.047 [−0.13, 0.042] / +0.036 [−0.068, 0.146] | −0.089 / +0.026 | INCONCLUSIVE |
| strata (5–6 items each) | – | from −0.067 to +0.127, all p ≥ 0.5 | – | retract/none has no primary errors at all |

H2 is CONTRADICTED in every subset.

**Alternative normative assumptions**
- Re-grading under *uniform* plausibility changes 42 targets, all of them non-tie
  belief probes (→ UNKNOWN).
- Re-grading under *reliable-channel* plausibility changes 0 targets.
- **Primary targets are unchanged under both**, so B − A and C − A are identical
  to the default. The primary result does not depend on the normality assumption.
  That is because the tie-UNKNOWN probes are UNKNOWN under all three settings, so
  this robustness check is uninformative by construction.

**Interruptions (segment robustness)**

Primary error per arm in each segment:

| segment | A | B | C | D |
|---|---|---|---|---|
| main | .23 | .30 | .27 | .21 |
| main2 | .33 | .29 | .28 | .27 |
| main3 | .29 | .26 | .19 | .25 |

There is no systematic segment × arm pattern. The arms were interleaved within
every segment.

**Hierarchical model:** not run, because no statistics package is installed (as
pre-registered).

## 6. Failure examples
Complete prompts and outputs are in `results/h1_h2_supplementary.json`
(`failure_examples`; the first two per class × arm × category).

**Typical primary error (over-attribution, arms A and B alike).**
- Question: "What do you believe that Agent B believes that you believe about
  loc?" The target is UNKNOWN.
- The model assumes, in effect, that B received its correction. It answers the
  verified value, BLUE, without registering that the most-normal explanations
  disagree about which messages B received.

**The single stale answer** (arm A, `C_value_rep_…r2`, BA).
- The model reasons that A "still holds CEDAR" because A's correction was not
  received. It answers the misreading.

**Non-tie errors.** The model answers UNKNOWN where the oracle gives a definite
belief. It fails to use the rule that a verifier learns the true value.

## 7. Limitations
- **One model and one template:** unseeded calls, one model, one prompt template,
  and one protocol family (32 items).
- **Smallest effect detectable:**
  - the equivalence conclusion excludes |Δ| ≥ 0.10 at item level, not smaller
    effects;
  - per-response noise is high (same-history disagreement 23%).
- **Recency confound:** onset position remains confounded in the recency
  decomposition.
- **H2 floor:** H2 is decided at a floor of stale answers. It shows that the
  model does not *persist* here, not that persistence could never be
  higher-order-specific.
- **Missing data:**
  - 23 failed responses: 1 from a CLI reinstall; 22 at the usage-limit stop;
  - 1 interrupted conversation.

  All are treated as missing, as documented before analysis. Arms were roughly
  balanced in the losses (primary invalid per arm 2 / 3 / 2 / 4).
- **Execution:** the run was split into three segments by two interruptions, with
  the frozen order preserved. A cross-session drift check is reported above; time
  and segment are confounded with nothing in the design.
- **No mechanism claim:** correct answers do not reveal the model's reasoning
  process.

## 8. Implications
- **RQ1 (does correction history matter beyond noise?):** for this model and
  protocol, **no**. Delaying a correction by two lines, with formally identical
  information, does not change higher-order error beyond what the same history
  produces on repetition. The response instability is large, but it is ordinary
  sampling variability, **not epistemic hysteresis**.
- **RQ2 (are higher-order recovery errors more persistent?):** **no** in the
  persistence sense. The dominant higher-order failure is *premature* recovery,
  attributing the corrected value to the other agent's nested beliefs, rather than
  clinging to the misinformation. Higher-order questions are harder (+0.19 error
  vs first-order), but the difficulty is not persistence.

## 9. Files
**Pre-execution**
- `results/h1_h2_preexecution_verification.json`

**Raw data and sessions**
- `results/h1_h2_{smoke,main,main2,main3}_{raw,sessions}.jsonl`
- `results/f2r_invocation_ledger.jsonl`

**Analysis**
- `results/h1_h2_analysis.json`: pre-registered.
- `results/h1_h2_supplementary.json`: accounting, distributions, per-item,
  sensitivity, segments, failures.

**Status and code**
- `results/h1_h2_run_status.json`
- `rich/h1_report.py`: supplementary report; calls the frozen `analyze` unchanged.
