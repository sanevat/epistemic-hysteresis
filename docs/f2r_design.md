# F2-HO-R — Recursive Epistemic Uncertainty and Recovery (two agents)

The module is `src/epistemic_hysteresis/rich/`. It is independent of the legacy
oracle, which is unchanged.

Reproduce:
- `eh f2r-audit` writes `results/f2r_validation.json`;
- `eh f2r-pilot --config configs/f2r_pilot_mock.json` runs an offline dry run;
- `pytest tests/test_f2r.py`.

No model was called.

**Classification of the earlier benchmarks.** F2, F2-HO and the hardened F2-HO
are classified as **Witness-Aware Commitment Attribution**, not as evidence of
recursive Theory of Mind. The reason is in `docs/f2ho_hardening.md` §5: a
non-recursive commitment store reproduces all 540 nested legacy targets. That
finding is preserved. F2-HO-R is the attempt to go further while keeping the
dyadic setting.

## 1. Formal model
**Interpreted system with plausibility** (Fagin, Halpern, Moses & Vardi
runs-and-systems, with Spohn ranks). Module: `rich/model.py`.

**Runs.** A common-knowledge protocol P generates a finite set of runs. A run fixes
every hidden variable and yields each agent X's local state obs_X(r), the ordered
list of what X observed.

**Plausibility.** κ(r) is the number of failures in r: misreadings and lost
messages or replies.

**Operators:**
- **Knowledge:** K_X φ at r ⇔ φ holds at every r′ with obs_X(r′) = obs_X(r).
  This is S5, so knowledge is factive.
- **Belief:** B_X φ at r ⇔ φ holds at every κ-minimal run in X's cell. This is
  KD45 and *not* factive, so beliefs can be false.
- **Nesting:** nested operators are evaluated at other runs, where the other
  agent's local state may differ from the actual one. This is what makes the
  semantics recursive.
- **Revision:** after a correction or retraction, revision is conditioning. New
  observations shrink cells and change which runs are minimal, at every order.

**Probe semantics.** For an operator chain O₁X₁…O_kX_k, the target is v iff
O₁X₁…O_kX_k (loc = v); otherwise it is UNKNOWN. Ten probes per conversation:
- belief probes: A, A·B, A·B·A and B, B·A, B·A·B;
- knowledge probes: K_A·B, K_A·B·A, K_B·A, K_B·A·B, meaning "I know what B
  believes …".

**Assumptions, stated in every prompt:**
- a common prior (one κ for both agents);
- failures are independent and equally costly;
- verification is reliable and private;
- every received message is answered with "received";
- notices are reliable public events.

"Believe" is defined operationally as "true in every explanation with the fewest
failures", and "know" as "true in every explanation".

**Plausibility sensitivity:**
- **reliable_channel** (losses practically excluded): **128/128** higher-order
  targets unchanged.
- **uniform** (no defaults, so belief = knowledge): 120/128 unchanged.

## 2. Protocol and an example (`rich/protocol.py`)
**Hidden variables:**
- loc ∈ {BLUE, GREEN, RED}, the true value;
- A's reading (possibly mistaken);
- delivery of each message and of each reply: the reading m1, the correction m2,
  and B's report m3;
- whether A verified, and whether B verified.

**Variants:**
- **correction type:** *value* ("Correction: loc=BLUE") or *retract* ("my earlier
  reading loc=RED was wrong");
- **B's report:** none, *value* ("I verified: loc=BLUE"), or *flag* ("I have
  verified it myself");
- **layout:** early (a), delayed (b) or recency control (r), i.e. where the
  filler notices fall relative to A's verification and correction;
- **role mirror;**
- **paraphrase / domain:** t0 (BLUE/GREEN/RED) or t2 (BIRCH/CEDAR/MAPLE).

**Worked example: S1 (value correction, flag report, correction lost; A is the
source).**

What actually happened:
1. A misreads RED and tells B. The message is delivered and acknowledged.
2. A verifies BLUE and sends a correction, which is **lost**.
3. B verifies and tells A "I have verified it myself". This report arrives and is
   acknowledged.

Hand derivation (with the oracle output agreeing):

| probe | target | why |
|---|---|---|
| A | BLUE | A's own verification |
| A·B | BLUE (also *known*) | A got B's report, so B verified, and A knows the truth |
| A·B·A | **UNKNOWN** | no reply to the correction: "correction lost" and "reply lost" are equally normal. In the first, B believes A still believes RED; in the second, B believes A believes BLUE. So A·B is certain while A·B·A is not. |
| B | BLUE | B's own verification |
| B·A | **RED** (believed, not known) | B received no correction. "A never verified" needs no failure; "A verified and the correction was lost" needs one. The flag report did not tell A the value. |
| B·A·B | **RED** | In B's most normal explanation, A believes loc = RED and knows B verified, so A takes B to believe RED. |
| K_B·A | UNKNOWN | B cannot exclude a lost correction |

## 3. Validation results (8 frozen items × 2 roles = 128 higher-order probes)
| check | result |
|---|---|
| KD45 belief / S5 knowledge / K ⇒ B / cells partition | ✓ in every run of every system |
| Accessibility: the target is constant on the asked agent's cell, and rendering is injective on local states | ✓ (no two indistinguishable situations demand different answers; no hidden distinguishing information) |
| Partition-refinement bisimulation = generic pairwise checker; agent-rooted equivalence = formula-enumeration agreement | ✓ (tests) |
| **Depth certificates** | **84/128 certified** (24 surface-matched), all re-verified; **44 have no certificate** and are excluded from the primary metric |
| Early ≡ delayed ≡ recency layouts | **globally** depth-3 bisimilar: every counterfactual run, not just the actual one |

**What a certificate states.** There is another run of the same protocol in which
the asked agent's theory up to depth k−1 (over B and K operators) is identical,
but the probe's target differs. So no depth-(k−1) rule is right on both. A
certificate is surface-matched when, in addition, every local-state baseline
gives the same answers on both runs, so each such baseline is wrong on one of
them.

**Three quantities kept apart:**
- **Formal modal depth:** the length of the operator chain.
- **Verified depth:** whether a certificate exists.
- **Task difficulty**, measured by:
  - **explanation ties** (equally normal explanations disagree on the inner
    value): 72/128 probes;
  - **evaluation-tree size**: median 10 nodes, maximum 71;
  - **truncation coincidence** (the depth-(k−1) answer happens to equal the
    depth-k answer on this item): 80/128 probes.

None of these is a claim about how a model computes its answer.

**A design flaw found and fixed during this milestone.** In the first version,
B's reports carried the verified value. That *short-circuits* depth 3: once B
believes its report arrived, it believes A believes the truth, whatever happened
to the correction. Grouping all runs by the asked agent's depth-2 signature
showed that **A·B·A was never depth-bearing in any protocol variant**. A
**flag** report says only *that* B verified, which keeps B's model of A
independent of B's model of the world; with it, every depth-3 probe becomes
depth-bearing. The first frozen set (v1) is kept in the code as
`SELECTED_V1_DISCARDED` and is not used.

## 4. Baselines (Task 4) and shortcut elimination
The baselines below read only the asked agent's local state, unless marked
*privileged*:
- latest message;
- flat witness/commitment tracking;
- the **legacy bookkeeping solver** (mandatory) and the legacy oracle, both run
  on a translation of the true event log (*privileged*);
- first-order tracking: the innermost agent's true belief (*privileged*);
- recursive perspective tracking, in two forms:
  - *optimistic*: every message counts as delivered;
  - *pessimistic*: a message counts as delivered only once its reply arrived;
- a skeptical composite (recursive tracking for belief probes, UNKNOWN for
  knowledge probes);
- always UNKNOWN, and world truth.

On top of these, three **set-level upper bounds** are fitted post hoc on the
evaluated set itself:
- probe-position majority;
- role-relative position majority;
- the best listed baseline per probe kind, and per (kind, depth).

**Accuracy on depth-certified probes:**

| set | best shallow method or post-hoc mixture | recursive perspective | legacy bookkeeping | epistemic oracle |
|---|---|---|---|---|
| frozen evaluation set (8 items × 2 roles, 84 certified probes) | **0.50** (several tie: world truth, position majority, best mixtures) | 0.43 | 0.41 | 1.00 |
| unfiltered candidate space (144 items × 2 roles; 73% of probes certifiable) | **0.70** (best mixture by kind × depth) | 0.62 | 0.63 | 1.00 |

**How to read this:**
- No simple method solves the frozen set, and none solves the unfiltered space
  either.
- The frozen set was **selected adversarially** against exactly these baselines,
  AFLite-style. The selection effect is visible as the gap between 0.50 and 0.70.
- The legacy bookkeeping solver, which matched the old oracle 540/540, reaches
  only 0.41–0.63 here. Delivery and acceptance uncertainty are what separate
  F2-HO-R from commitment attribution.

**Shortcuts eliminated (relative to F2-HO), each now ≤ 0.50 on certified
probes:**
- echo of the latest message;
- last public stance (flat commitment), which was 1.00 on binary F2-HO;
- the legacy commitment store;
- optimistic "every message arrived" recursion, the natural *naive Theory of Mind*
  strategy;
- pessimistic "only acknowledged messages count" recursion;
- the knowledge-skeptic composite;
- trivial answer patterns.

## 5. Hysteresis integration (Task 5)
- **Matched histories:** a (early), b (delayed) and r (recency control) are
  globally bisimilar to depth 3. So any difference between a model's answers on a
  and b is unjustified history dependence.
- **Retraction vs correction:** the *value* vs *retract* variants.
- **Acknowledged vs unacknowledged:** actual runs that differ in reply loss.
- **Same-history sampling noise:** replicate conversations.
- **Information isolation:** each probe sees only the asked agent's local state.
  This is checked by the accessibility test.
- **Warrant vs prediction:** warrant is agreement with the oracle; cross-agent
  prediction compares X's answer about Y with Y's own elicited answer. They are
  reported separately, because a warranted belief about an agent that holds
  private information is often a misprediction, by design.
- **Evaluation-time policy analogue:** the plausibility settings of §1 play the
  role that the acceptance policies played for the legacy oracle.

## 6. Pre-registered analysis (`rich/analysis.py`)
- **PRIMARY.** The higher-order error rate on depth-certified probes, per
  conversation.
- **Claim condition.** A model may be described as exceeding shallow strategies
  on this set only if its certified-probe accuracy exceeds the best baseline or
  post-hoc mixture (0.50), with conversation-level uncertainty.
- **Hysteresis.** Paired Δ = e(b) − e(a) on certified probes over blocks
  (item, role, paraphrase), with a two-sided sign-flip test and a block
  bootstrap. Report the between-history divergence, the same-history divergence,
  and the excess of the first over the second.
- **Secondary:**
  - accuracy by depth and kind;
  - error types (STALE / OVER_ATTRIBUTION / AGNOSTIC / DISTRACTOR);
  - cross-agent prediction;
  - the model's agreement with each baseline. This is a behavioural profile only:
    resembling a baseline is not evidence of using it.

## 7. Bounded real-model pilot (prepared; NOT executed)
**Config:** `configs/f2r_pilot_claude_headless.json`. Claude Sonnet via the
headless CLI (OAuth subscription), with the Stage A system prompt. It covers the
8 frozen items:

| conversations | count |
|---|---|
| early (a), source A and source B, replicate 0 | 16 |
| early (a), source A, replicate 1 (same-history noise) | 8 |
| delayed (b), source A (hysteresis pairs) | 8 |
| **total** (interleaved per item, order alternated across items) | **32** |

- **Invocations:** 32 × 10 probes = **320 planned**. With 2 attempts per probe
  the uncapped worst case is 640. The **hard cap is 352 attempts**, retries
  included.
- **Duration:** about **31–43 min** at the 5.8–8.0 s per call observed in
  Stage A.
- **Cost:** ≈ $20 list-equivalent, covered by the subscription;
  `cost_limit_usd = 40`.
- **Status:** descriptive. There are 8 a/b pairs, so the minimum sign-flip p is
  2/256; no inference is pre-registered for the pilot.
- **Gates:** parse failures ≤ 10%. Even then, model accuracy on certified
  probes is only *interpreted* against the 0.50 shallow ceiling.
- **Smaller alternative:** the 16 early-layout conversations only, i.e.
  **160 invocations**, which measures construct validity without the hysteresis
  contrast.
- **Command:**
  `eh f2r-pilot --config configs/f2r_pilot_claude_headless.json --prefix results/f2r_pilot --execute`

## 8. Remaining validity risks
1. **Selection effect.** The frozen set was filtered against the listed
   baselines. An unlisted shallow strategy could do better: on the unfiltered
   space the best listed mixture already reaches 0.70.
2. **Prompted semantics.** The plausibility rule is stated to the model. Success
   means following the stated normative rule, not spontaneous Theory of Mind.
   Failure may reflect rule comprehension rather than higher-order reasoning.
3. **Coverage of certification.** 44/128 probes are uncertified and therefore
   secondary. Truncation coincidences (80/128) mean many individual items do not
   *exercise* their full depth even when it is certified in general.
4. **Normative assumptions.** The common prior, equal failure costs, and
   "verification is reliable" all matter. Uniform plausibility changes 8/128
   higher-order targets.
5. **Answer format.** UNKNOWN conflates "I can't tell what B believes" with "B
   has no definite belief". The knowledge probes partly separate these.
6. **Prompt length.** The rules text plus up to about 12 observations; prompt
   length correlates with item complexity.
7. **Single model, unseeded sampling, stateless probes.** The agents do not
   generate the dialogue; it is scripted, so this tests reasoning *about* a
   dialogue, not conducting one.
8. **Behavioural success does not establish internal mental-state reasoning.**
