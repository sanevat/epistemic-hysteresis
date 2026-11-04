# H3/H4 Repair-Protocol Experiment — Pre-Registration

Fixed before any H3/H4 observation.
- Protocol: `docs/h3_h4_experiment_protocol.md`.
- Analysis code: `rich/h34_analysis.py`, frozen at the preparation commit.
- The H1/H2 negative findings (`docs/h1_h2_results.md`) and all earlier records
  are unchanged.

## Relation to the programme hypotheses (`docs/hypotheses.md`)
**H4 (explicit acknowledgment)** is sharpened. The oracle shows that
acknowledgment regimes change *what is knowable*: without an expected
acknowledgment, delivery may be presumed. A raw "acknowledgment reduces residual
higher-order error" contrast would therefore compare different target mixes.
- **H4 is tested as evidence use:** do attributions change exactly when the
  acknowledgment changes the warrant?
- **The raw contrast is still reported,** with its composition/within-class
  decomposition.

**H3 (unjustified sensitivity).** The original wording targets orderings the
oracle deems equivalent.
- **The ordering manipulation was tested by H1** (correction timing,
  CONTRADICTED).
- **H3 is tested here on the next oracle-equivalent manipulation:** repair
  protocols that leave a probe's target *and* explanation structure unchanged.
  This generalizes "update order" to "irrelevant protocol evidence". It is
  recorded as an operationalization, not a re-definition after data.

## Outcome definitions
- `attrib` = the answer is the TRUE value.
- `err` = the answer differs from the oracle target (default plausibility).
- **Unit = family** (N = 18). Roles, probes and replicates are aggregated within
  family; they are never independent units.
- **Tests:** two-sided sign-flip over families (exact enumeration for ≤ 16
  families, otherwise Monte Carlo with 20,000 flips; 18 families → Monte Carlo)
  and a 95% family-bootstrap CI (10,000 resamples).

## H4: acknowledgment and retraction are used as higher-order evidence
**Co-primary contrasts** (Holm over the three):

| contrast | estimand (family mean) | slots |
|---|---|---|
| **H4a** delivery acknowledgment | J_D = attrib(value:Dp) − attrib(value:Dm) | licD (depth 2) |
| **H4b** mutual acknowledgment | J_M = attrib(value:Mp) − attrib(value:Mm) | licM (depth 3) |
| **H4c** explicit retraction | J_K = attrib(value:N) − attrib(retract:N) | invR (depth 2) |

**Reference points.** The oracle scores J = 1. A fixed (delivery) presumption,
or any responder whose attribution ignores the evidence, scores J = 0.

**Decision per contrast**

| outcome | condition |
|---|---|
| **SUPPORTED** (attributions track the evidence) | Holm-adjusted p < 0.05 and CI lower bound > 0 |
| **CONTRADICTED** (evidence practically ignored) | CI inside [−0.20, +0.20] |
| **INCONCLUSIVE** | otherwise |

**Reported with each J**
- the normative gap 1 − J;
- the baseline signatures (oracle 1/1/1; acknowledgment heuristic 1/0/0;
  content-delivery presumer 0/0/1; credulous 0/0/0).

**Interpretation rule (fixed).** "Acknowledgment helps the model reason" may be
claimed only for an acknowledgment level whose J is SUPPORTED. A lower raw error
under some protocol is never, by itself, evidence of better reasoning.

## H3: invariance where the protocol changes nothing knowable
- **Estimand:** Δ_H3 = err(retract:Mp) − err(retract:N) on invR slots. These
  slots have the same target and the same tie variables in both cells.
- **Placebo / validity gate:** err(retract:N, replicates 4–7) − err(retract:N,
  replicates 0–3). Same history.

| outcome | condition |
|---|---|
| **INVALID** | placebo p < 0.05 |
| **INCONCLUSIVE** | \|placebo mean\| ≥ 0.10 |
| **SUPPORTED** | p < 0.05, CI excludes 0, and \|placebo\| < \|Δ_H3\| (direction reported) |
| **CONTRADICTED** | CI inside [−0.10, +0.10] |
| **INCONCLUSIVE** | otherwise |

The observed placebo difference is reported even if it is non-significant.

## Secondary (reported, not decisive)
- **H4d:** J_D − J_M. Does acknowledgment reasoning weaken at depth 3? This is
  under-powered below a gap of 0.40.
- **H3 variants:**
  - retract:Dp − retract:N;
  - value-target invariance, value:Dp − value:N on licD slots.
- **Raw error of the four named protocols:**
  - ordinary correction (value:N);
  - explicit retraction (retract:N);
  - delivery acknowledgment (value:Dp ∪ Dm);
  - mutual acknowledgment (value:Mp ∪ Mm).

  Each is reported with its **composition** (share of UNKNOWN targets × pooled
  class error gap; legitimate knowledge) and **within-class** (performance)
  components, relative to ordinary correction.
- **Per-cell answers:**
  - error types and rationalizing presumptions (`h3_taxonomy`);
  - per-cell agreement with every baseline (the mechanism mixture).
- **Same-history disagreement** between within-cell replicates.
- **Alternative normative assumptions:** H3 re-graded under *uniform* and
  *reliable-channel* plausibility, with the number of invR targets each changes.
- **Sensitivity:** excluding the 12 previously exposed families (6 remain;
  descriptive); by report variant; by paraphrase; by role.
- **Not run:** no hierarchical model (no statistics package installed).

## Design constants (frozen)
- **Families:** 18 (all eligible), ranks 0–17 of `configs/h3_h4_items.json`.
- **Replicates:** R = 3; R3 = 8 in retract:N and retract:Mp.
- **Order:** randomized, seed 20261107.
- **Invocations:** 1224 planned; hard cap 1346.
- **Feasibility alternative:** R = 2, R3 = 4: 720 planned; cap 792.
- **Model:** Claude Sonnet 5.5 via Claude Code headless 2.1.317 (subscription);
  unseeded.

## Missing data (fixed in advance)
- Failed or unparseable responses are excluded (invalid). They are never scored
  as errors and never re-run.
- An interrupted conversation without a session row is excluded.
- Every deviation is logged before analysis.

## What a result can and cannot mean
- **Can mean:** whether the model's higher-order attributions change when, and
  only when, the repair protocol changes what an agent can legitimately know,
  measured against a stated normative model.
- **Cannot mean:**
  - that the model represents acknowledgment chains internally;
  - generalization beyond this protocol family, model and template;
  - that a lower raw error under a protocol reflects better reasoning.
