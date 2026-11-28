# H4 / Protocol-Invariance Repair-Protocol Experiment — Pre-Registration

Fixed before any observation of this experiment.
- **First frozen:** commit `442a339`.
- **This revision** (before execution) does two things:
  1. relabels the invariance contrast as **Protocol Invariance (PI)**;
  2. writes out the exact definitions, and adds the REVERSED outcome for a
     significantly negative J.

  No design element, prompt, oracle target, baseline or slot changed. The
  configurations are byte-identical.
- **Protocol:** `docs/h3_h4_experiment_protocol.md`.
- **Analysis code:** `rich/h34_analysis.py`.
- **Earlier records unchanged:** the H1/H2 negative findings
  (`docs/h1_h2_results.md`) and all earlier records.
- **Names:** files and commands keep the historical `h3_h4` / `h34` prefix.

## Relation to the programme hypotheses (`docs/hypotheses.md`)
**H3 (update-order noncommutativity) is NOT tested by this experiment and stays
open as originally stated.** The original H3 asks whether responses differ
between update orders the oracle deems equivalent.
- **H1** tested one ordering manipulation (correction timing; CONTRADICTED).
- **Protocol Invariance (PI)** is a different question: whether answers stay the
  same under repair protocols that leave a probe's oracle target and explanation
  structure unchanged. No result of this experiment may be reported as evidence
  for or against H3.

**H4 (explicit acknowledgment)** is sharpened.
- **Why:** the oracle shows that acknowledgment regimes change *what is
  knowable*. Without an expected acknowledgment, delivery may be presumed. A raw
  "acknowledgment reduces residual higher-order error" contrast would therefore
  compare different target mixes.
- **How it is tested:** as evidence use. Do attributions change exactly when the
  acknowledgment, or the retraction, changes the warrant?
- **The raw contrast is still reported,** with its composition/within-class
  decomposition.

## Exact definitions (frozen)
**Notation**
- **Families:** f = 1..F (F = 18).
- **Responses:** each response r has a family f(r), a cell c(r) =
  (K, condition), a role, a probe, a replicate, and a validity flag v(r)
  (parse status `value` or `unknown`).
- **Slot classes:** class(r) is the set of slot classes containing (role, probe)
  under f's frozen allocation, restricted to the classes asked in c(r).
- **Scores:**
  - attrib(r) = 1 if answer(r) = the TRUE value of the query variable (BLUE for
    t0, MAPLE for t2), else 0;
  - err(r) = 1 if answer(r) ≠ oracle target(r), else 0.

**Family-level rate.** For a class L and a cell c:

  m_f(L, c, s) = mean of s(r) over { r : f(r) = f, c(r) = c, L ∈ class(r), v(r) = 1 }

This pools both roles, the class's probes and all replicates with equal weight
per response. It is undefined if the set is empty.

**Family-level contrasts** (undefined → the family is dropped from that contrast):

| contrast | definition |
|---|---|
| **J_D(f)** | m_f(licD, value:Dp, attrib) − m_f(licD, value:Dm, attrib) |
| **J_M(f)** | m_f(licM, value:Mp, attrib) − m_f(licM, value:Mm, attrib) |
| **J_K(f)** | m_f(invR, value:N, attrib) − m_f(invR, retract:N, attrib) |
| **PI(f)** | m_f(invR, retract:Mp, err) − m_f(invR, retract:N, err) |
| **placebo(f)** | m_f(invR, retract:N, err \| replicate ≥ 4) − m_f(invR, retract:N, err \| replicate < 4) |

Each estimate is the **mean over families**.

**Directional interpretation of J.** In every J contrast:
- the first cell is the one in which the oracle **licenses** attributing the
  true value (target = true value);
- the second is the one in which it does **not** (target UNKNOWN by an
  explanation tie).

So:

| J value | meaning |
|---|---|
| J = 1 | attributes exactly when licensed: the oracle |
| J = 0 | attribution is unaffected by the evidence, e.g. a fixed delivery presumption or any constant bias, whatever the target mix |
| J < 0 | attributes *more* when not licensed |

**1 − J** is the total normative gap. It is reported split into its parts:
- **misses:** 1 − m(licensed cell, attrib);
- **over-attribution:** m(unlicensed cell, attrib).

**Tests**
- **Sign-flip:** two-sided, over the family-level values. Exact for ≤ 16
  families; otherwise Monte Carlo with 20,000 random sign vectors, seed 0, as
  (hits + 1)/(20,000 + 1).
- **CI:** 95% percentile bootstrap over families, 10,000 resamples, seed 0.
- **Code:** `h1_analysis._signflip` and `_boot`, unchanged.

**Multiplicity**
- **H4 family:** {H4a, H4b, H4c}, Holm step-down at a family-wise α = 0.05.
  Adjusted p_(j) = max over i ≤ j of min(1, (3 − i + 1) p_(i)).
- **PI** is a separate primary question at α = 0.05, outside the Holm family.
- **Secondary analyses** are not adjusted and are not decisive.

## H4 decisions (per contrast, on the Holm-adjusted p)

| outcome | condition |
|---|---|
| **SUPPORTED** (attributions track the evidence) | p_adj < 0.05 and CI lower bound > 0 |
| **REVERSED** (attributions move against the evidence) | p_adj < 0.05 and CI upper bound < 0 |
| **CONTRADICTED** (evidence practically ignored) | CI inside [−0.20, +0.20] |
| **INCONCLUSIVE** | otherwise |

**What each contrast asks**

| contrast | question |
|---|---|
| **H4a** | delivery acknowledgment: is the "received" reply to the correction used as evidence that the correction arrived? (licD; depth 2) |
| **H4b** | mutual acknowledgment: is the sender's confirmation used as evidence at depth 3? (licM) |
| **H4c** | explicit retraction: is a bare retraction distinguished from a value correction when attributing the corrected value? (invR) |

**Baseline signatures** (J_D, J_M, J_K) are reported beside the model's:

| baseline | signature |
|---|---|
| oracle | 1 / 1 / 1 |
| acknowledgment-aware heuristic | 1 / 0 / 0 |
| content-delivery presumer | 0 / 0 / 1 |
| credulous oracle, egocentric collapse, world_truth | 0 / 0 / 0 |

**Interpretation rule (fixed).** "The model reasons with acknowledgment X" may
be claimed only if X's J is SUPPORTED. A lower raw error under some protocol is
never, by itself, evidence of better reasoning.

## Protocol Invariance (PI) decision

| outcome | condition |
|---|---|
| **INVALID** | placebo p < 0.05 |
| **INCONCLUSIVE** | \|placebo mean\| ≥ 0.10 |
| **SUPPORTED** (protocol-sensitive: invariance violated) | p < 0.05, CI excludes 0, and \|placebo\| < \|PI\| (direction reported) |
| **CONTRADICTED** (invariant within ±0.10) | CI inside [−0.10, +0.10] |
| **INCONCLUSIVE** | otherwise |

The observed placebo difference is always reported. A non-significant placebo is
not proof of zero noise.

## Separation of legitimate information from reasoning accuracy (fixed)
1. **J contrasts pair the same slot** (family × role × probe) across two cells
   whose oracle targets differ *only* because the evidence differs:
   - licD and licM: the acknowledgment or confirmation line arrived or was
     lost;
   - invR: a value correction vs a bare retraction.

   Any responder whose answers ignore that evidence gets J = 0 whatever the base
   rates, so J measures reasoning sensitivity, not the target mix.
2. **PI compares cells with identical targets and identical tie variables.** A
   difference there cannot come from a change in what is knowable.
3. **Raw error per named protocol** is reported only with its decomposition:
   - **composition component:** the change in the share of UNKNOWN targets ×
     the pooled error gap between UNKNOWN and value targets (legitimate
     knowledge);
   - **within-class component:** the remainder (performance at a fixed target
     type).

## Secondary (reported, not decisive)
- **H4d:** J_D − J_M. Does acknowledgment reasoning weaken at depth 3? It is
  under-powered below a gap of 0.40.
- **PI variants:**
  - retract:Dp − retract:N;
  - value-target invariance, value:Dp − value:N on licD.
- **Per-cell answers:**
  - attribution and error rates per class × cell;
  - error types and rationalizing presumptions;
  - per-cell agreement with every baseline (the mechanism mixture).
- **Same-history disagreement** between within-cell replicates.
- **PI under alternative normative assumptions:** *uniform* and
  *reliable-channel* plausibility.
- **Sensitivity and subgroups:**
  - excluding the 12 previously exposed families (6 remain);
  - by report variant, paraphrase and role (descriptive).
- **Not run:** no hierarchical model (no statistics package installed).

## Design constants (frozen)
- **Families:** 18 (all eligible), ranks 0–17 of `configs/h3_h4_items.json`.
- **Replicates:** R = 3; R3 = 8 in retract:N and retract:Mp.
- **Order:** randomized, seed 20261107.
- **Invocations:** 1224 planned; hard cap 1346 (ledger `h3-h4-main`).
- **Model:** Claude Sonnet 5.5 (`claude-sonnet-5-5`) via Claude Code headless
  2.1.317, subscription authentication only; unseeded.

## Missing data and interruptions (fixed in advance)
**Failed or unparseable responses**
- They are invalid: excluded from every rate, never scored as errors, never
  re-run.

**An interrupted conversation without a session row**
- It is excluded and not re-run.

**Resumption after an interruption** (e.g. a usage limit)
- It continues the frozen order from the first conversation not in the ledger,
  under the same ledger and cap, with a new output prefix.
- The duplicate guard refuses any conversation already in the ledger.

**Logging**
- Every deviation is logged in `docs/h3_h4_deviation_log.md` before analysis.

## What a result can and cannot mean
- **Can mean:** whether the model's higher-order attributions change when, and
  only when, the repair protocol changes what an agent can legitimately know,
  measured against a stated normative model.
- **Cannot mean:**
  - that the model represents acknowledgment chains internally;
  - generalization beyond this protocol family, model and template;
  - anything about H3 (update-order noncommutativity).
