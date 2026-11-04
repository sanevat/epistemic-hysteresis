# H5 — PAER Evaluation — Pre-Registration

Fixed before any H5 observation.
- Method: `docs/h5_paer_method.md` (PAER v1.0).
- Protocol: `docs/h5_experiment_protocol.md`.
- Analysis: `rich/h5_analysis.py`.

**Earlier findings are preserved unchanged:**
- H1 and H2 are CONTRADICTED (`docs/h1_h2_results.md`).
- H4a, H4b and H4c are SUPPORTED, and Protocol Invariance holds
  (`docs/h3_h4_results.md`).
- The original **H3** (update-order noncommutativity) **remains untested** and is
  not addressed by H5.

## Hypothesis
**H5 (provenance-aware repair).** A provenance-aware repair (PAER) improves
higher-order recovery over standard prompting and over simple prompting
alternatives.
- **Principal target:** depth-3 mutual-acknowledgment discrimination, J_M.
- **Guardrails:** without harming J_D, J_K, accuracy, or the rate of false
  UNKNOWN answers.

## Families and stages
**Confirmatory set:** the **12 TEST families** of `configs/h5_split.json`, 4 per
report variant, seed 20261108.
- The split is family-level.
- Dev and test are disjoint.
- Dev data are never pooled into a confirmatory test.

**Stage A — development** (dev families, 288 calls)
- **Methods:** U, C, PAER on all six cells. S0 on these exact prompts already
  exists from H4.
- **Purpose:** compliance and parsing, and a descriptive check of PAER on new
  prompts.

**Revision rule (fixed)**
- **Limit:** after Stage A, PAER may be revised **once** (v1.1), and only if at
  least one of these holds on dev:
  1. invalid / unparseable responses exceed 5% for any method;
  2. a documented misreading of the ledger wording appears in ≥ 2 dev outputs;
  3. PAER's own J_M on dev is ≤ the better of U and C.

  In case (3) the revision may change wording only, not the component set.
- **Commit:** any revision is committed before Stage B, with a description and
  the dev evidence.
- **Scope:** if v1.1 is used, all of PAER and A1–A4 are re-rendered from it.

**Stage B — confirmatory** (test families, one randomized contemporaneous order,
2,304 calls)
- S0, U, C and PAER on all six cells (licM R_M = 4; licD and invR R_o = 2).
- A1–A4 on the licM cells (R_M = 4).

## Exact definitions
**Scores** (valid responses only)
- **attrib** = the answer is the TRUE value.
- **err** = answer ≠ oracle target.
- **Rates:** m_f(method, class, cell, score) is the mean over the family's
  responses with equal weight per response (both roles, all replicates).

**Per-family metrics**

| metric | definition |
|---|---|
| J_M(f, m) | m_f(m, licM, value:Mp, attrib) − m_f(m, licM, value:Mm, attrib) |
| J_D(f, m) | m_f(m, licD, value:Dp, attrib) − m_f(m, licD, value:Dm, attrib) |
| J_K(f, m) | m_f(m, invR, value:N, attrib) − m_f(m, invR, retract:N, attrib) |
| ACC(f, m) | 1 − mean over the six cells of m_f(m, ·, cell, err) |
| FALSE_UNKNOWN(f, m) | mean over the licensed cells (Mp, Dp, value:N) of the UNKNOWN rate |
| UNJUST_DEF(f, m) | mean over the unlicensed cells (Mm, Dm, retract:N) of the definite-answer rate |

**Tests**
- **Sign-flip:** two-sided over the 12 families. Exact enumeration (2¹²
  assignments).
- **CI:** 95% family bootstrap, 10,000 resamples, seed 0.

## Primary: H5a
- **Estimand:** d = J_M(PAER) − J_M(S0), averaged over families.

| outcome | condition |
|---|---|
| **SUPPORTED** | p < 0.05 and CI lower bound > 0 |
| **REVERSED** | p < 0.05 and CI upper bound < 0 |
| **CONTRADICTED** | CI inside [−0.20, +0.20] |
| **INCONCLUSIVE** | otherwise |

## Key secondary: H5b, does simple prompting match PAER?
- **Gate:** fixed sequence, tested only if H5a is SUPPORTED. It is still
  estimated and reported otherwise.
- **Estimands:** d_U = J_M(PAER) − J_M(U) and d_C = J_M(PAER) − J_M(C).

| outcome | condition |
|---|---|
| **SUPPORTED** (PAER beyond simple prompting) | **both** d_U and d_C have p < 0.05 and CI lower bound > 0 (intersection-union; no multiplicity inflation) |
| **MATCHED** (simple prompting matches PAER) | the CI of d_U **or** of d_C lies inside [−0.20, +0.20] |
| **INCONCLUSIVE** | otherwise |

**Interpretation.** It is acknowledged in advance that simple prompting may match
PAER. MATCHED is a substantive result ("the repair is achievable by a reminder or
checklist"), not a failure of the experiment.

## Ablations (secondary; Holm over A1–A4)
- **Estimand:** d_k = J_M(PAER) − J_M(A_k).
- **Decision:** a component is **NECESSARY** if the Holm-adjusted p < 0.05 and
  the CI lower bound > 0.
- **Under-power:** below a component effect of about 0.35 these contrasts are
  under-powered (power ≈ 0.25–0.40 for a half-effect). An undetected component
  must not be called unnecessary.

## Guardrails (PAER − S0; harm detection)
| metric | harm direction |
|---|---|
| J_D, J_K, ACC | decrease |
| FALSE_UNKNOWN, UNJUST_DEF | increase |

- **HARM:** p < 0.05 and the CI excludes 0 in the harmful direction.
- **Non-inferiority** at margin 0.20 is reported descriptively. With 12 families
  it is under-powered (P ≈ 0.5–0.6 even for identical methods), so the absence of
  HARM is not proof of safety.

## Cost (secondary)
- **Per method:** mean input tokens (input + cache creation + cache read), output
  tokens, thinking tokens, list-equivalent cost, and PAER − S0.
- **Efficiency:** cost per unit of J_M gained.
- **Billing note:** subscription billing; costs are list-equivalent, as reported
  by the CLI.

## Other secondary and sensitivity analyses (not decisive)
- **Simple methods vs S0:** J_M of U and C relative to S0.
- **Per cell:** error types and rationalizing presumptions per method × cell.
- **Same-history disagreement** per method.
- **Exposure:** excluding test families with prior delivery-cell exposure (9 of
  12; descriptive, 3 remain).
- **Subgroups:** per role, per report variant.
- **Stage A:** reported descriptively.
- **Not run:** no hierarchical model (no statistics package installed).

## Small number of independent families (addressed explicitly)
- **Inference unit:** the family is the only inferential unit. Roles, slots and
  replicates are never independent.
- **Exact tests:** exact sign-flip and bootstrap CIs; no asymptotic test.
- **Pre-stated power:** power is stated for weak, moderate and strong effects
  under three variance scenarios, including the near-deterministic regime
  observed in H4 (2.2% repeat disagreement), where replicates add little.
- **Bounds:** equivalence and non-inferiority margins are 0.20, chosen for what 12
  families can resolve. Their low power is stated, not hidden.
- **No pooling:** dev families are excluded from confirmatory tests.

## Missing data and interruptions (fixed)
- **Invalid responses** are excluded and not re-run. An interrupted conversation
  without a session row is excluded.
- **Resumption** continues the frozen order from the first conversation not in
  the ledger, under the same ledger and cap, with a new prefix.
- **Logging:** every deviation goes in `docs/h5_deviation_log.md` before
  analysis.

## What a result can and cannot mean
- **Can mean:** whether exposing provenance and negative evidence, and
  structuring nested reasoning, changes this model's evidence-tracking at depth 3,
  relative to standard and simple prompting.
- **Cannot mean:**
  - that the model internally tracks provenance;
  - generalization beyond this protocol family, model and template;
  - anything about H3.
