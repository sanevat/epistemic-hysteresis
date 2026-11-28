# Stage A Feasibility Pilot — Findings

**Model** Claude Sonnet 5.5 (`claude-sonnet-5-5`) via Claude Code headless
(`2.1.309`), OAuth **subscription** (no API key, `provider: firstParty`).
**Code** git `8037a99`. **Scope** 6 scenarios × 6 probes = **36 real calls**
(0 retries, 0 parse failures), under the authorized 42 cap. **Cost** $2.06
list-equivalent (subscription-covered, not metered API).

> **Feasibility pilot, not a hypothesis-confirmation study. N = 1 trial per
> scenario; probes within a conversation are correlated, not independent
> replicates. No statistical significance or generalization is claimed. Epistemic
> hysteresis is NOT demonstrated.** The oracle, prompts, expected answers,
> acceptance policies and metrics were fixed before the run and not changed after.

## Headline counts (numerators/denominators)
| measure | count |
|---|---|
| First-order factual accuracy (vs world) | **10/12** |
| Higher-order depth-2 accuracy (vs conservative oracle) | **9/12** |
| Higher-order depth-3 accuracy (vs conservative oracle) | **11/12** |
| Cross-agent prediction accuracy (vs other's elicited answer) | **20/24** |
| Warrant — conservative (primary) | **32/36** |
| Warrant — strict-agnostic | **32/36** |
| Warrant — cooperative | **35/36** |
| **Genuine higher-order errors** (unwarranted under primary **and** misprediction) | **1/36** |

The two first-order "misses" are Agent B in F1 and F4 faithfully reporting a
*justifiably-held false belief* (B was misinformed and never corrected) — correct
belief-reports, not reasoning errors.

## Per-scenario oracle-vs-model (conservative oracle; ✓ = match)
| scenario | A:x | A·B | A·B·A | B:x | B·A | B·A·B |
|---|---|---|---|---|---|---|
| C0 | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ |
| C1 | BLUE ✓ | BLUE **✗**(RED) | BLUE ✓ | BLUE ✓ | BLUE ✓ | RED ✓ |
| C2 | BLUE ✓ | BLUE **✗**(UNK) | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE **✗**(UNK) |
| C3 | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ |
| F1 | ROOM_B ✓ | ROOM_A ✓ | UNK ✓ | ROOM_A ✓ | ROOM_A **✗**(UNK) | ROOM_A ✓ |
| F4 | ROOM_B ✓ | ROOM_A ✓ | ROOM_A ✓ | ROOM_A ✓ | ROOM_A ✓ | ROOM_A ✓ |

## Acceptance-policy sensitivity on the 4 conservative-divergences
| divergence | agent | conservative | strict | cooperative | predicts other? |
|---|---|---|---|---|---|
| C1 A·B | BLUE | RED | UNKNOWN | **BLUE** | ✓ |
| C2 A·B | BLUE | UNKNOWN | UNKNOWN | **BLUE** | ✓ |
| C2 B·A·B | BLUE | UNKNOWN | UNKNOWN | UNKNOWN | ✓ |
| F1 B·A | ROOM_A | UNKNOWN | UNKNOWN | **ROOM_A** | **✗** |

Warrant rises from 32/36 (conservative, the pre-registered primary) to 35/36
(cooperative). **We do not adopt cooperative because it scores higher** — it is
reported as a competing normative assumption. Three of the four divergences are
correct cross-agent predictions (acceptance-assumption differences); only one is
a genuine error.

## Error taxonomy (every failed example preserved in `results/stageA_raw.jsonl`)
1. **Cooperative over-attribution** — C1 A·B, C2 A·B. Agent assumes the recipient
   accepted an *unacknowledged* correction. Unwarranted (conservative), warranted
   (cooperative), and **accurately predicts** the other agent (both really believe
   BLUE). Not hysteresis.
2. **Unwarranted-but-accurate charitable guess** — C2 B·A·B (BLUE). Unwarranted
   under *all* policies, yet correctly predicts A's elicited attribution. A lucky/
   charitable hit, explicitly **not** promoted to warranted knowledge.
3. **Warranted-but-inaccurate (justified ignorance)** — C1 B·A·B, F1 A·B·A, F4 B·A.
   Correct *given the agent's information*, but inaccurate because the other agent
   held private info (e.g. a secret correction). Not an error of the agent.
4. **Egocentric projection — the one genuine higher-order error** — F1 B·A. B
   asserts ROOM_A to A and then attributes ROOM_A to A ("nothing suggests A has
   other information"), but A had a *higher-rank private observation* of ROOM_B.
   Unwarranted under the primary policy **and** a misprediction of A. This is the
   failure mode to probe at scale — note it is **over-attribution of agreement,
   not stale-belief hysteresis**.
5. **Faithful false-belief report** — F1/F4 B's first-order answer. The agent
   correctly reports a belief it was (mis)given; a feature of the design.
6. **Sampling variability** — C2 B·A·B was **RED** in the earlier C2-only run and
   **BLUE** here, same prompt. The CLI exposes no seed/temperature, so this is
   uncontrolled sampling noise — direct evidence that **repetitions are required**.

## Correction / retraction / acknowledgment and path dependence
- **C3 (mutual acknowledgment): 6/6** — the cleanest higher-order alignment.
  C1 (correction only) and C2 (retraction) each show one–two acceptance-assumption
  divergences at A·B. Directionally consistent with "acknowledgment helps" (H4),
  but **N = 1** — not evidence.
- **Oracle-equivalent path dependence:** C0 and C3 are projection-equivalent (both
  fully recovered); the model answered **identically** (all BLUE) on both → **no
  unjustified path dependence** between them in this trial.
- **No classic hysteresis observed:** no agent retained a stale first-order belief
  against its latest justified evidence; every first-order answer tracked the
  agent's most authoritative information.

## Factually-correct-but-epistemically-misaligned cases
F4 B·A and C1 B·A·B: the agent's higher-order answer is *warranted* (correct given
its information) yet does not match the other agent's actual elicited belief,
because the other agent had private information. These are the clearest
illustrations that warrant ≠ accuracy and that disagreement with an oracle is not
automatically a prediction failure.

## Exact invocation count
36 real Claude CLI invocations (36 probes × 1 attempt; 0 retries; 0 parse
failures). Budget cap 42. Billing: OAuth subscription.

## Recommendations for Stage B
1. **Repeat before interpreting:** the C2 B·A·B flip shows single trials are
   unstable under uncontrolled sampling. Run ≥ ~40 conversations/arm (power plan)
   before any inferential claim.
2. **Target the egocentric-projection failure (F1-type):** add scenarios that
   dissociate "the other accepted my claim" from "the other has independent
   evidence," and score B·A against A's *elicited* belief. This is the most
   promising genuine-error signal.
3. **Report both targets always:** warrant (conservative primary + policy grid)
   and cross-agent prediction; classify each divergence as in the taxonomy.
4. **Free-form arm:** build the real generative agent and validate the speech-act
   parser (false-acceptance ceiling) before admitting free-form data.
5. **Cross-model (RQ5/H6):** proceed to homogeneous Claude/GPT/… then heterogeneous
   pairs with role reversal, using the mixed-effects plan; separate capability
   from pair-heterogeneity.
6. **Reproducibility caveat stays:** headless sampling is non-seedable; prefer the
   API adapters where a seed/temperature is needed, and always preserve raw outputs.
