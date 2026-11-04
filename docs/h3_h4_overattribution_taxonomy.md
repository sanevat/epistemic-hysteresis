# Over-Attribution Errors in the Existing Records — Formal Taxonomy

- **Status:** offline re-analysis of existing responses. No model calls; no
  earlier record is changed.
- **Code:** `rich/h3_taxonomy.py`, `rich/h34_baselines.py`, `eh h34-taxonomy`.
- **Data:** `results/h3_h4_overattribution_taxonomy.json` (summary, per-response
  rows, baseline reproduction).

## Scope
Every valid response to a higher-order (depth ≥ 2) probe in the Claude Sonnet
records: frozen pilot, exact repeat, held-out, and H1/H2 (all segments). That is
**1617 responses, 277 errors**:

| error type | n | share |
|---|---|---|
| **over-attribution** (the true value where the target is not it) | **257** | 93% |
| under-attribution (UNKNOWN where a value is warranted) | 18 | 6% |
| stale (the misinformation value) | 2 | 1% |

Per dataset, over-attribution errors number 10 (pilot), 13 (repeat), 11
(held-out) and 223 (H1/H2). **All 257** have an UNKNOWN target. 205 are depth-3
belief, 51 depth-2 belief, and 1 depth-3 knowledge.

## Formal classification
For each error the taxonomy computes four things.

**1. Tie level.** The operator depth at which the explanations the chain
entertains first disagree.
- Level 1 (the asked agent's own minimal explanations): 255.
- Level 2: 2.

**2. Tie variables.** The hidden variables that vary among those explanations.

| tie variables | errors |
|---|---|
| d3+e3 | 117 |
| d1+d2+e1+e2 | 88 |
| d2+e2 | 26 |
| cr+d1+d2+e1+e2 | 16 |
| cr+d2+e2 | 7 |
| cr+d1+e1 | 2 |
| e2+ra | 1 |

These ties are between two *equally abnormal single-failure explanations*: "the
message was lost" vs "its reply was lost" (κ = 1 each). The silence of a missing
acknowledgment cannot tell them apart.

**3. Rationalizing presumption.**
- **Definition:** the minimal set of default presumptions (an extra plausibility
  penalty for violating the presumption; `Item.presume`, offline only) under
  which the oracle target *equals the model's answer*.
- **Every one of the 257 errors is rationalized by a single presumption.**

| presumption | errors | meaning |
|---|---|---|
| d2 = 1 | 138 | the correction was delivered |
| d3 = 1 | 117 | the recipient's report was delivered |
| e1 = 1 | 75 | the reply to the first message was delivered |
| cr = 1 | 25 | the other agent verified |

Counts overlap, because an error can have several equally minimal
rationalizers. In 232 errors the rationalizer is purely a **delivery
presumption**; only 25 involve a verification presumption.

**4. Error rate per tie class.** Over all UNKNOWN-target belief responses,
correct and wrong:

| tie class | depth 2 | depth 3 |
|---|---|---|
| d3+e3 (report chain) | 14/85 = 0.17 | 103/163 = 0.63 |
| d1+d2+e1+e2 | 11/147 = 0.07 | 77/126 = 0.61 |
| d2+e2 (correction chain) | 4/54 = 0.07 | 22/81 = 0.27 |
| ties involving verification only (cr, d1+loc) | 0/60 = 0.00 | 0/10 |

The model handles ties about *whether someone verified* (stated as "equally
normal") almost perfectly. It fails on ties about *which message was lost*,
especially at depth 3.

## Mechanism signatures (baseline reproduction of the model's answers)

| baseline | over-attribution reproduced | correct answers reproduced |
|---|---|---|
| world_truth (surface delivery presumption) | 257/257 | 338/1340 |
| credulous_oracle (any explanation yields truth → truth) | 257/257 | 362/1340 |
| **presumptive_content_delivery** (oracle + "content messages arrive") | **255/257** | **836/1340** |
| egocentric_collapse (depth k answered at depth k−1) | 244/257 | 414/1340 |
| recursive_perspective | 155/257 | 634/1340 |
| recursive_pessimistic (acknowledgment-aware heuristic) | 1/257 | 775/1340 |
| epistemic_oracle | 0/257 | 1340/1340 |

## Formal category (used by the H4 / Protocol-Invariance design)
**Over-attribution is an unjustified content-delivery presumption under
acknowledgment silence.**
- **What happens:** when an expected acknowledgment is missing, two
  single-failure explanations tie. The model resolves the tie as if the
  information-carrying message got through.
- **What it reflects:** the other agent is credited with information they may
  not have received.
- **How it does *not* look:** it is not stale belief, not a confusion of
  knowledge with belief, and not a failure to reason about verification.

**Caveat:** this taxonomy names the *formal* assumption that makes an answer
correct. It does not claim that the model internally represents that
assumption.
