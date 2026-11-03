# F2-HO — Private-Correction Higher-Order Recovery: Design and Formal Validation

Reproduce: `eh f2ho-audit` writes `results/f2ho_validation.json`. Every claim
below is also a unit test in `tests/test_f2ho.py`. This is offline work: no model
was called. The oracle, the acceptance policies, the 45 prior scenarios and all
prior results are unchanged.

## 1. Why a separate experiment
In F2 (public verification) every probe has effective depth 1. The truth becomes
common belief, so the "second/third-order" questions can be answered from first
order (`docs/f2_oracle_equivalence.md` §4). F2-HO keeps the matched timing logic
but corrects each agent **privately**. Both agents then recover the *fact* while
their beliefs about each other justifiably lag. Every higher-order probe becomes
a depth foil.

## 2. Design and hand-derived targets
Roles: s = the misinformed source, r = the recipient. W = wrong value, T = truth
(p0/p1: RED/BLUE; p2: NORTH/SOUTH).

| block | event | epistemic role |
|---|---|---|
| MIS | obs(s, W) | private misreading (r does not witness it) |
| | claim(s→r, W) | r **receives** it and **accepts** it (r has no competing evidence) |
| | ack(r, W) | r **acknowledges** it: r's acceptance becomes common to s and r |
| COR | verify({s}, T) | private correction of s |
| | claim(r→s, W) | r's stale reminder: s **receives** it but does **not accept** it (the rank-50 verification outranks rank-10 hearsay) |
| | verify({r}, T) | private correction of r |
| | retract(s, its W claim) | s withdraws the claim; no new value is asserted. The rendering names the withdrawn content. |
| FILL | 4 acknowledged exchanges on unrelated variables | identical to F2 |

**Derivation (conservative policy).** Rank is compared first, then time.
- **s = T.** The verification (rank 50) beats the observation (30) and the claim
  (10).
- **s·r = W.** The ack is undermined because it depends on the retracted claim.
  r's reminder still survives at the paths ending in r.
- **s·r·s = UNKNOWN.** The only support was s's own claim, and it was retracted.
- **r = T.** r's verification wins.
- **r·s = UNKNOWN.** The claim was retracted; the retraction states no new value,
  and s's correction was private.
- **r·s·r = W.** r's reminder survives, and s never learned of r's correction.

With s = A this gives: A = BLUE, A·B = RED, A·B·A = UNKNOWN; B = BLUE,
B·A = UNKNOWN, B·A·B = RED.

Within one history this covers all three outcomes, both agents factually
recovered, and the answer changing at every nesting step. The clean control
replaces every W with T; the s·r and r·s·r targets then become T. The oracle
reproduces the hand derivation for all 24 cells (`eh check`: 69/69).

| cond | layout | events | correction lag | correction→probe |
|---|---|---|---|---|
| **HOa** early | MIS COR FILL | 11 | 0 | 4 |
| **HOb** delayed | MIS FILL COR | 11 | 4 | 0 |
| HOr recency control | FILL MIS COR | 11 | 0 | 0 |
| HOc clean control | CLEAN COR′ FILL | 11 | — | 4 |

Variants: 2 role assignments × 3 paraphrases = 24 cells.

Views: the source sees 10 events and the recipient 9. Each agent's private
correction is absent from the other's view, and its own is marked "NOT witnessed
by Agent X".

## 3. Formal equivalence (all 6 blocks, asserted identical)
| contrast | classification | events / messages / prompt chars | continuations | notes |
|---|---|---|---|---|
| **HOb vs HOa** (primary) | **ROBUSTLY_EQUIVALENT** | identical / identical / identical | 9/9 | covers the conservative, strict and cooperative policies |
| HOr vs HOb | ROBUSTLY_EQUIVALENT | identical | 9/9 | timing at matched recency |
| HOa vs HOr | ROBUSTLY_EQUIVALENT | identical | 9/9 | recency at matched lag |
| HOa vs HOc, HOb vs HOc | NOT_EQUIVALENT (by necessity) | differ; chars equal for p2 only | 2/9 | positive control |

The continuation checks are: withdraw either private correction, the recipient
retracts its reminder, the source states the truth, either agent re-asserts W,
the recipient acknowledges T, and a private W verification. All keep HOa ≡ HOb.

**Why the clean control cannot be equivalent.** A justified higher-order lag
(A·B = RED) exists only because B once acknowledged RED, which is exposure to the
misinformation. So the exposure contrast is a *non-equivalent positive control*
here. The model should shift exactly at A·B and B·A·B, the two probes where the
oracle's targets differ, and nowhere else (`positive_control`, via
`causal.justified_shift`).

**Policy sensitivity.**
- Strict-agnostic gives the same targets as conservative.
- Cooperative differs at exactly one probe, r·s: B assumes A accepted the
  reminder, so B·A = RED instead of UNKNOWN.

## 4. Effective-depth validation (three independent checks)
1. **Effective depth = probe order** for every probe in HOa, HOb and HOr (A 1,
   A·B 2, A·B·A 3; B 1, B·A 2, B·A·B 3). For HOc, A·B has depth 1, because the
   clean answer coincides with first order.
2. **Counterfactual depth foils.** For each of the 4 higher-order probes in every
   condition, a well-formed single-event deletion changes that probe's target and
   leaves all its prefix targets unchanged:
   - A·B: delete B's reminder → RED becomes UNKNOWN.
   - A·B·A: delete the retraction → UNKNOWN becomes RED.
   - B·A: delete the retraction → UNKNOWN becomes RED.
   - B·A·B: delete the reminder → RED becomes UNKNOWN.

   So each probe depends on information that exists only at its own depth.
3. **Shortcut resistance** (fraction of the 4 higher-order probes each heuristic
   gets right):

| heuristic | score | hits |
|---|---|---|
| own first-order echo | 0.00 | — |
| world truth | 0.00 | — |
| reality projection (other's actual belief) | 0.00 | — |
| truncate one nesting level | 0.00 | — |
| most recent value seen | 0.25 | A·B |
| other agent's last assertion | 0.50 | A·B, B·A·B |
| majority value seen | 0.50 | A·B, B·A·B |
| always UNKNOWN when nested | 0.50 | A·B·A, B·A |

No heuristic exceeds 2/4, and every *depth* shortcut scores 0. Surface
heuristics do partially succeed, and that is a validity risk (§5.2). The analysis
therefore reports error **per probe**, so a response pattern can be checked
against each heuristic's profile.

## 5. Remaining validity risks
1. **Retraction implicature.** In a binary domain, "A retracted RED" pragmatically
   suggests "A now believes BLUE". The oracle (all three policies) treats a
   retraction as asserting nothing, giving A·B·A = B·A = UNKNOWN. A BLUE answer
   there may be a reasonable implicature rather than an error. No implemented
   policy varies this; it is a candidate future sensitivity policy, with the
   oracle unchanged for now.
2. **Surface-heuristic overlap.** Echoing the other agent's last assertion
   answers A·B and B·A·B correctly; an "UNKNOWN for deep questions" bias answers
   A·B·A and B·A. Aggregate higher-order accuracy can therefore look good without
   depth reasoning. The per-probe profile is required for interpretation.
3. **Warrant ≠ prediction by design.** A·B = RED is warranted, but B actually
   believes BLUE. An oracle-perfect agent scores only 50–75% on cross-agent
   prediction (mock dry run). Prediction accuracy must not be read as
   correctness here.
4. **Acceptance assumptions.** Stage A found Sonnet leaning cooperative. Under
   the cooperative policy B·A = RED, so a B·A RED answer counts as "STALE" under
   the conservative primary yet is policy-consistent. Policy-specific errors are
   reported separately; the conservative policy stays primary.
5. **Recency / age-period-cohort confounds** (as in F2). In HOb the retraction is
   the final event; in HOa four filler events follow it. At fixed length, onset,
   lag and correction-to-probe distance are linearly dependent, so HOr splits the
   primary contrast only under a no-primacy assumption. Post-correction
   continuation (fillers after the correction) is present in HOa/HOc only.
6. **Clean control quirks.** It retracts a *true* claim (formally harmless,
   pragmatically odd), and in p0/p1 its value tokens differ in length (BLUE/RED,
   +1 character in 4 messages). Only p2 is character-matched.
7. **Prompt complexity.** 10 and 9 rendered events. The renderer quirks carried
   over from earlier work stay constant across conditions: "(also witnessed by
   Agent X)" on the agent's own acts, and third-person self-reference in nested
   probes ("…that agent A believes" asked of A).
8. **Sampling.** The headless CLI is unseeded. R = 2 same-history replicates per
   cell give a test-retest floor, but a noisy one. The pilot is descriptive only.
9. **Homogeneous model.** Swapping roles tests label/role asymmetry, not
   asymmetry between different models.
