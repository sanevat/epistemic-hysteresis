# H4 / Protocol-Invariance Repair-Protocol Experiment — Results

**Status:** complete, analyzed with the frozen pre-registered code.
- Pre-registration: `docs/h3_h4_preregistration.md` (frozen at `9bd49b3`).
- Verification: `results/h3_h4_preexecution_verification.json`.
- Model: Claude Sonnet 5.5 (`claude-sonnet-5-5`) via Claude Code headless 2.1.317,
  subscription auth (claude.ai, firstParty).

Behavioural results against a stated normative model. They say nothing about
internal representations.

"Protocol Invariance" (PI) is **not** the programme's H3 (update-order
noncommutativity). H3 remains untested by this experiment.

## 1. Execution
| quantity | value |
|---|---|
| conversations / invocations | **1224 / 1224**: smoke 1, main 1223, in exact frozen schedule order |
| subprocess attempts | 1224 (0 retries, 0 failed calls); ledger 1224 / cap 1346 |
| valid responses | **1224** (0 invalid); 18 / 18 families in every contrast |
| model / CLI | `claude-sonnet-5-5` on all 1224; 2.1.317 throughout (binary hash unchanged) |
| deviations | none (`docs/h3_h4_deviation_log.md`) |

## 2. H4: are acknowledgments and retractions used as higher-order evidence?
Family-level J, N = 18. The p-values are two-sided sign-flip (Monte Carlo,
20,000), Holm-adjusted over {H4a, H4b, H4c}. The CIs are 95% family bootstrap.

**Discrimination J**

| contrast | J | 95% CI | p | p (Holm) | decision |
|---|---|---|---|---|---|
| **H4a** delivery acknowledgment (licD, depth 2) | **0.833** | [0.741, 0.917] | 5.0e-5 | **1.5e-4** | **SUPPORTED** |
| **H4b** mutual-acknowledgment confirmation (licM, depth 3) | **0.157** | [0.083, 0.241] | 1.8e-3 | **1.8e-3** | **SUPPORTED** (weak) |
| **H4c** explicit retraction vs value correction (invR) | **1.000** | [1.000, 1.000] | 5.0e-5 | **1.5e-4** | **SUPPORTED** |

**The gap to the oracle (1 − J), split into its components**

| contrast | misses (licensed cell) | over-attribution (unlicensed cell) |
|---|---|---|
| H4a | 0.000 | 0.167 |
| H4b | 0.000 | **0.843** |
| H4c | 0.000 | 0.000 |

**Secondary H4d (not decisive):** J_D − J_M = **0.676** [0.593, 0.759],
p = 5e-5. Acknowledgment reasoning collapses from depth 2 to depth 3.

**Reading**
- **The model uses acknowledgments as evidence (all three SUPPORTED):**
  - **delivery acknowledgment:** a missing "received" reply mostly does stop it
    attributing the corrected value (83% correct);
  - **explicit retraction:** a bare retraction never leads it to attribute the
    corrected value (100% correct);
  - **mutual-acknowledgment confirmation:** it barely uses the confirmation. When
    the confirmation that its own "received" arrived is missing, it still
    attributes the corrected value **84%** of the time.
- **The normative gap is entirely over-attribution:** misses = 0 in every
  contrast. It never withholds an attribution the evidence licenses.

## 3. Protocol Invariance

| quantity | estimate | 95% CI | p | decision |
|---|---|---|---|---|
| **PI: err(retract:Mp) − err(retract:N)** on invR | **0.000** | [0, 0] | 1.0 | **CONTRADICTED** (invariant within ±0.10) |
| placebo (replicates 4–7 vs 0–3, retract:N) | 0.000 | [0, 0] | 1.0 | null-consistent |
| secondary: retract:Dp − retract:N | 0.000 | [0, 0] | 1.0 | – |
| secondary: value-target invariance, value:Dp − value:N (licD) | 0.000 | [0, 0] | 1.0 | – |

**At floor.** All 684 retraction responses and all 216 value-target responses in
these cells were correct, so invariance holds trivially. The design excluded
protocol effects of ±0.10 or more on these slots; it cannot show invariance on
slots where the model errs. The observed placebo is exactly 0. That is
consistent with, but not proof of, zero noise.

## 4. Shallow and structured baselines (frozen slots)

| responder | J_D | J_M | J_K |
|---|---|---|---|
| **model** | **0.83** | **0.16** | **1.00** |
| epistemic_oracle | 1 | 1 | 1 |
| recursive_pessimistic (acknowledgment-aware shallow) | 1 | 0 | 0 |
| presumptive_content_delivery (structured) | 0 | 0 | 1 |
| recursive_perspective / latest_message (shallow) | 0 | 0 | 1 |
| credulous_oracle / egocentric_collapse (structured) | 0 | 0 | 0 |
| world_truth / flat_commitment / always_unknown (shallow) | 0 | 0 | 0 |

**No single baseline reproduces the model's signature.**

Per-cell agreement with the model's answers:

| cell | oracle agrees with | delivery presumers¹ agree with | `recursive_pessimistic` agrees with |
|---|---|---|---|
| value:Dm (broken delivery chain) | **83%** | 17% | 52% |
| value:Mm (broken confirmation chain) | 16% | **84%** | **84%** |
| every other cell | 100% | (n/a) | (n/a) |

¹ `presumptive_content_delivery`, `credulous_oracle` and `world_truth`.

In every other cell the model matches the oracle exactly. The model therefore
behaves like:
- the oracle at depth 2 and for retraction;
- a delivery presumer at depth 3.

It is not a shallow acknowledgment heuristic: that heuristic would fail J_K
(it predicts 0, the model scores 1.0).

## 5. Separating legitimate information from reasoning
Raw higher-order error per named protocol, and its decomposition relative to
ordinary correction. This is descriptive; the reference class errors are pooled
(value targets 0.000, UNKNOWN targets 0.121).

| protocol | raw error | share UNKNOWN targets | composition (knowledge) | within-class (performance) |
|---|---|---|---|---|
| ordinary correction | 0.000 | 0.00 | – | – |
| explicit retraction | 0.000 | 1.00 | +0.121 | −0.121 |
| delivery acknowledgment | 0.083 | 0.50 | +0.061 | +0.023 |
| mutual acknowledgment | **0.421** | 0.50 | +0.061 | **+0.361** |

**A naive reading would say acknowledgments *increase* higher-order error**
(0 → 0.08 → 0.42).
- **What actually happens:** acknowledgment regimes create legitimately
  unknowable states when an acknowledgment is missing. Under ordinary correction
  the agent may presume delivery, so there is nothing to get wrong.
- **What the decomposition shows:** the mutual-acknowledgment excess is almost
  all *performance* (+0.36), not knowledge. The J contrasts locate it at depth-3
  confirmation reasoning.

## 6. Error mechanisms
**Error counts:** 109 errors in 1224 responses, **all over-attribution**: 0 stale,
0 under-attribution. They sit only in value:Dm (18 of 108) and value:Mm (91 of
108).

**Rationalizers (frozen taxonomy).** Every error is rationalized by a single
presumption:
- **value:Dm:** d2 = 1, the correction arrived (all 18; 11 also by cr = 1).
- **value:Mm:** d2 = 1 or e2 = 1, the correction or its "received" reply arrived
  (all 91; with cr = 1 or d3 = 1 as alternatives).

Adding the confirmation presumption f2 = 1 (post-hoc, exploratory) changes
nothing.

**Tie variables**
- value:Dm: the correction-chain ties d1+d2+e1+e2 / cr+….
- value:Mm: e2+f2 (57) and d3+e2+e3+f2 (34).

**Failure examples** (complete prompts and outputs in
`results/h3_h4_error_mechanisms.json`):
- **Dm, A asked "what does B believe":** *"I never saw a 'received' reply … a
  missing reply isn't evidence of anything unusual, because I have no
  observation of a reply at all. The simplest account is that B got both
  messages."*
- **Mm, B asked "what does A believe that I believe":** *"A may or may not have
  received my reply and sent the confirmation. Under the fewest-failures
  explanation, no message was lost."* The expected confirmation never arrived,
  so *some* failure has happened.

**Mechanism.** The model does not treat the **absence of an expected
acknowledgment as evidence** that some failure occurred. Its "fewest-failures
explanation" is therefore "nothing was lost", which is not available once an
expected message is missing. At depth 2 it mostly avoids this (83%); at depth 3,
reasoning about one's *own* acknowledgment from the other's perspective, it
mostly does not (16%).

This is the same delivery-presumption pattern found in the existing records
(`docs/h3_h4_overattribution_taxonomy.md`), now confirmed with a controlled
manipulation.

## 7. Sensitivity and robustness
**Excluding the 12 previously exposed families** (6 remain; exact sign-flip,
minimum p = 0.031; unadjusted):

| contrast | J | 95% CI | p |
|---|---|---|---|
| J_D | 0.944 | [0.833, 1.0] | 0.031 |
| J_M | 0.333 | [0.194, 0.444] | 0.063 |
| J_K | 1.000 | [1, 1] | 0.031 |

PI = 0. The pattern is the same, and J_M is not lower in unexposed families.

**Subgroups (descriptive)**

| subgroup | J_D | J_M |
|---|---|---|
| reports none / value / flag | 0.69 / 0.83 / 0.97 | 0.08 / 0.17 / 0.22 |
| paraphrase t0 / t2 | 0.72 / 0.94 | 0.07 / 0.24 |
| role A / B | 0.80 / 0.87 | 0.11 / 0.20 |

J_K = 1.0 and PI = 0 in every subgroup.

**Alternative normative assumptions**
- *Uniform* plausibility changes 108 invR targets; *reliable-channel* changes 0.
- PI re-graded under each: 0.000.

**Same-history disagreement** (within-cell replicates): 58 of 2664 pairs =
**2.2%**. Far lower than on the H1/H2 tie questions (23%). Here the model answers
the same slot consistently, mostly correctly and at depth 3 mostly wrongly.

**Not run:** no hierarchical model (no statistics package; pre-registered).

## 8. Limitations
- **Scope:** one model and one prompt template; 18 families (fixed by depth
  certification) with 2 slots per class.
- **PI is a floor result:** it cannot speak to slots where the model errs.
- **Depth confound:** licM is depth 3 and licD depth 2, so H4d confounds
  acknowledgment level with depth. "Confirmation reasoning" and "depth-3
  reasoning about one's own acknowledgment" cannot be separated here.
- **Surface cues:** the rule text and one observation line differ between
  regimes. PI and the 100% retraction accuracy show that the extra lines are not
  disruptive by themselves, but a salience account of J_M cannot be fully
  excluded.
- **Normative dependence:** the targets follow the stated plausibility model.
  "Fewest unusual failures" is stated in every prompt, so the depth-3 errors
  contradict the model's own stated criterion.
- **Exploratory step:** the f2 rationalizer extension is post-hoc.

## 9. Implications
**H4 in its sharpened form is supported, but asymmetrically.**
- Explicit retraction and depth-2 delivery acknowledgments work as repair
  signals the model actually reasons with.
- Mutual acknowledgment, the classic grounding repair, adds almost nothing to
  the model's higher-order attributions. The model reads a *missing*
  confirmation as nothing having gone wrong.
- Repair protocols that rely on silence being informative therefore fail
  exactly at the level where they are supposed to help.

**Methodological.** Comparing raw error across repair protocols would have
reached the opposite, wrong conclusion that acknowledgments hurt. Only the
target-matched J contrasts and the decomposition separate legitimate knowledge
from reasoning.

## 10. Files
- **Raw data:**
  - `results/h3_h4_smoke_{raw,sessions}.jsonl`
  - `results/h3_h4_main_{raw,sessions}.jsonl`
  - `results/f2r_invocation_ledger.jsonl`
- **Analysis:**
  - `results/h3_h4_analysis.json` (pre-registered)
  - `results/h3_h4_error_mechanisms.json` (error taxonomy and failure examples)
- **Verification:** `results/h3_h4_preexecution_verification.json`.
