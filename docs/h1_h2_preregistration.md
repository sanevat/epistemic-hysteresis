# H1/H2 Correction-Timing Experiment — Pre-Registration

Fixed before any H1/H2 observation. Protocol: `docs/h1_h2_experiment_protocol.md`.
Analysis code: `rich/h1_analysis.py`, frozen at the preparation commit.

## Hypotheses
**H1 (history dependence).** Correction timing changes oracle-relative error on
higher-order belief questions that require resolving equally normal
explanations, beyond same-history variability.

**H2 (persistence).** Higher-order recovery errors are more persistent than
first-order errors. *Persistence* means answering the **misinformation value**
where it is not warranted (a stale answer).

H1 and H2 are decided **separately**. Support for H1 is never evidence for H2.

## Primary estimand (H1)
- **Estimand:** Δ_H1 = mean over items of [err_B(i) − err_A(i)].
- **Inputs:** all PRIMARY responses of item i, i.e. certified tie-UNKNOWN
  higher-order belief probes, both roles, all R replicates.
- **Grading:** err = the answer differs from the oracle target (default
  plausibility).
- **Unit:** the item (N = 32). Roles, probe positions and replicates are never
  independent replications.
- **Test:** two-sided sign-flip permutation over items, plus a 95% item-cluster
  bootstrap CI.

**Placebo (validity gate):** Δ_placebo = mean over items of [err_C(i) − err_A(i)]
(same history, contemporaneous). It is *null-consistent* if p ≥ 0.05 **and**
|Δ_placebo| < 0.10.

**H1 decision:**

| outcome | condition |
|---|---|
| **INVALID** | the placebo p < 0.05: noise or drift exceeds the model, so no H1 claim is made |
| **INCONCLUSIVE** | the placebo mean ≥ 0.10 in absolute value: the noise floor is too high |
| **SUPPORTED** | p < 0.05, the CI excludes 0, the placebo is null-consistent, and \|Δ_placebo\| < \|Δ_H1\|. The direction is reported (delayed worse / better). |
| **CONTRADICTED** | the CI lies entirely inside [−0.10, +0.10] (no effect of the smallest size of interest) and the placebo is null-consistent |
| **INCONCLUSIVE** | otherwise |

The smallest effect of interest is **0.15** for power; the equivalence bound for
"contradicted" is 0.10.

## Secondary (reported, not decisive)
- **Raw response-distribution differences:** the mean per-position TV distance,
  A vs B, against the same-history A vs C. **A positive distance is not
  hysteresis.**
- **Excess disagreement:** D(A,B) − D(A,C), with item CI and sign-flip.
- **Recency decomposition:** B − D (timing at matched recency) and D − A (recency
  at matched lag). Both are confounded with onset position.
- **UNKNOWN vs definite:** the rate of a definite answer where UNKNOWN is
  required, per arm. Error types per arm: stale vs over-attribution.
- **First-order vs higher-order error rates;** non-tie belief and knowledge
  B − A contrasts (arm E).
- **Alternative normative assumptions:** every response re-graded under the
  *uniform* (belief = knowledge) and *reliable-channel* plausibility settings;
  B − A and C − A under each.
- **Sensitivity:** excluding the 8 previously exposed items; by stratum; by
  paraphrase; by role.
- **Hierarchical model:** a random-intercept logistic model (item, role,
  position) would be fitted as a robustness check **if** a statistics package is
  available. None is installed in the project environment, so this check will
  not be run unless explicitly added. The primary inference does not depend on
  it.

## H2 estimand and decision
- **Estimand:** Δ_H2 = mean over items of [stale(higher-order belief) −
  stale(first-order)], arms A and B pooled (all post-correction).
- **Test:** sign-flip over items, plus a bootstrap CI.

| outcome | condition |
|---|---|
| **SUPPORTED** | p < 0.05 and the CI lower bound > 0 |
| **CONTRADICTED** | the CI lies inside [−0.05, +0.05] |
| **INCONCLUSIVE** | otherwise |

**Context reported, not part of H2:** any-error higher-order − first-order, and
over-attribution, which is *premature recovery*, the opposite of persistence.
**Prior expectation, stated in advance:** the existing records show 0 stale
errors on the held-out set and first-order accuracy at ceiling. H2 is therefore
expected to be contradicted or inconclusive; the experiment tests this rather
than assuming it.

## Design constants (frozen)
- **Items:** N = 32 (ranks 0–31 of `configs/h1_h2_items.json`).
- **Replicates:** R = 3 replicates per primary probe per arm.
- **Arms:** A, B, C, D.
- **Order:** randomized, seed 20261105.
- **Invocations:** 1448 planned; hard cap 1593.
- **Model:** Claude Sonnet 5.5 via Claude Code headless (subscription), CLI
  2.1.317.
- **No seeds:** repeated invocations are unseeded and are labelled as such.

## What a result can and cannot mean
- **Can mean:** a SUPPORTED H1 means the model's answers to formally equivalent
  questions depend on correction timing beyond same-history noise. That is
  history dependence of the *model's behaviour*, measured against a stated
  normative model.
- **Cannot mean:**
  - that the model internally maintains or revises nested beliefs;
  - that the effect generalizes beyond this protocol family, model and prompt
    template;
  - that any distributional difference by itself is epistemic hysteresis.
