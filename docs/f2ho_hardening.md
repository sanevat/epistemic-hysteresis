# F2-HO Construct-Validity Hardening

> **Classification (2026-11-03).** F2, F2-HO and hardened F2-HO measure
> **Witness-Aware Commitment Attribution**. They are not evidence of recursive
> Theory of Mind: §5 shows a non-recursive commitment store reproduces every
> nested target. The successor benchmark with recursive epistemic uncertainty is
> F2-HO-R (`docs/f2r_design.md`).

Reproduce:
- `eh f2ho-harden` writes `results/f2ho_hardening.json`, including every
  certificate.
- `eh f2ho-preflight` writes `results/f2hot_preflight_manifest.json`.
- `eh check` validates 135 scenarios.
- The tests are in `tests/test_f2ho_hardened.py`.

This is offline work: no model was called. The oracle, the acceptance policies,
the 69 earlier scenarios and all earlier results are unchanged. Binary F2-HO
(`scenarios/f2_ho.py`) stays as the diagnostic RED/BLUE baseline.

## 1. What was hardened, and why
| risk in binary F2-HO | hardening |
|---|---|
| A retraction of RED implies BLUE (binary elimination / pragmatic implicature) | ternary domains: retracting W leaves two live values, so no unique complement exists |
| A single target profile can be memorized (e.g. "UNKNOWN at depth 3") | two counterbalanced target profiles, U and D |
| Event-deletion foils are not a proof of depth | bounded-bisimulation depth certificates, machine-verified |
| The clean control retracts a true claim | natural clean control n, plus a witness-contrast control w |
| Tracking the other agent's last public stance solves every item | the witness-contrast items defeat it (§4) |

UNKNOWN is never a domain value; this is checked for all 135 scenarios. It is
offered only as "no justified belief". Answer options are listed alphabetically,
so their position does not reveal which value is the truth, the misinformation
or the third value.

## 2. Hardened family (`scenarios/f2_ho_ternary.py`): hand-derived targets
Notation: s = source, r = recipient. T = truth, W = the misinformation,
D = the third value. Domains (all ternary): t0/t1 = BLUE/RED/GREEN; t2 =
MAPLE/CEDAR/BIRCH, with equal-length tokens.

| profile | MIS block | COR block | targets with s = A: A, A·B, A·B·A ; B, B·A, B·A·B |
|---|---|---|---|
| **U** (uncertainty) | obs(s,W) claim(s→r,W) ack(r,W) | verify({s},T) claim(r→s,W) verify({r},T) retract(s,claim) | T, W, UNKNOWN ; T, UNKNOWN, W |
| **D** (definite) | obs(s,W) claim(s→r,W) ack(r,W) obs(r,D) claim(r→s,D) | verify({s},T) verify({r},T) | T, D, W ; T, W, D |

**Derivation for D (conservative policy).**
- **A·B = D:** B's GREEN claim is later than B's RED ack, at equal rank.
- **A·B·A = W:** only A's own claim reaches the paths that end in A.
- **B·A = W:** for the same reason.
- **B·A·B = D:** B's claim is latest.
- **First-order:** each agent's private verification (rank 50) gives both of them
  T.

**Derivation for U:** as in `docs/f2ho_validation.md` §2.

**Receipt vs acceptance:**
- In D, A *receives* B's GREEN claim without *accepting* it, because A's own
  observation (rank 30) outranks it.
- In U, the same happens with B's RED reminder.

**Conditions (11 events each):**
- a (MIS COR FILL), b (MIS FILL COR) and r (FILL MIS COR) are permutations of one
  multiset.
- **n** is the natural clean control: every misleading value is replaced by T,
  and in U the retraction is replaced by one neutral claim, so nothing true is
  retracted. All its targets are T.
- **c** is the structural clean control (U only), kept for comparability with
  binary HOc.
- **w** is the witness-contrast control: identical to a except that the source's
  verification is witnessed by both agents. All its targets are T.

Variants: 2 roles × 3 paraphrases → **66 cells, all matching the hand
derivation**.

**Policy sensitivity.**
- U: strict-agnostic matches conservative; cooperative differs only at B·A
  (RED).
- D: B·A is RED under conservative, UNKNOWN under strict, and GREEN under
  cooperative.
- n: B·A is UNKNOWN under strict.

## 3. Formal depth validation
**The certified claim.** For a probe p of depth k asked of agent X, there is a
well-formed history H′ with the same number of events such that:
- X's depth-(k−1) theory about the query variable is identical in H and H′;
- the correct answer to p differs between them.

Hence **no answering rule that depends only on depth-(k−1) information can be
right on both**. This is the strongest claim the formalism licenses. §5 explains
what it does *not* license.

**The checker** (`eval/depth_certificates.py`):
- The oracle state is translated into a finite Kripke structure. Worlds are
  normalized agent paths plus a sink world. Each agent has one deterministic
  successor per world, with a self-loop for introspection.
- A generic bounded-bisimulation checker (forth and back conditions) decides
  depth-equivalence. Hennessy–Milner then equates (k−2)-bisimilarity at (X)
  with agreement on every Bel_X(ψ) of modal depth ≤ k−1.

**Proof obligations per certificate:**
- **C1:** H′ is well formed.
- **C2:** lower-depth equivalence, i.e. (k−2)-bisimilar at (X).
- **C3:** the target formula is true in H and false in H′ (for an UNKNOWN
  target: ∧ᵥ ¬Bel_p[q=v]), and the two are not (k−1)-bisimilar.
- **C4:** an independent check enumerates up to several hundred Bel_X(ψ)
  formulas and evaluates them through the project's own `SymbolicOracle`. All
  agree on H and H′, and the target formula disagrees.

**Validation of the checker itself.** The Kripke translation was tested on every
state pair across the hardened conditions, for both agents and depths 0–1:
bisimilarity equals formula agreement in every case. Two negative tests (a
tampered certificate, and a scenario with no certificate, S2) confirm that
nothing is certified when the obligations fail.

**Results** (searched on the source-A / first-paraphrase cell, transferred to
the mirrored and relabelled cells, and re-verified in each):

| | probes certified | of which surface-matched | failed | none |
|---|---|---|---|---|
| all causal cells (binary HOa/b/r/c; ternary U a/b/r/c, D a/b/r) | **252 / 252** | 180 | 0 | 0 |
| probes skipped as not depth-bearing (A·B in HOc and Uc) | 12 | — | — | — |

The minimal certificates are interpretable:
- **A·B and B·A:** H′ differs **only in who witnessed one private verification**.
- **B·A·B (U):** H′ neutralizes B's reminder.
- **A·B·A:** H′ removes the retraction (U) or changes A's earlier claim (D).

Robustness across policies:
- A·B, A·B·A and B·A hold under all three policies.
- B·A·B fails under cooperative (and also under strict, for D). This is reported
  per certificate.

**Surface matching.** A certificate is "surface-matched" when every listed
heuristic gives identical answers on H and H′ and X's view has the same length.
Each such heuristic then provably fails on one member of the pair. A·B·A is never
surface-matched: the only edits that flip it change A's own last assertion or the
retraction, which the stance heuristics read directly.

## 4. Original vs hardened: shortcut elimination
Each cell is the fraction of the 4 higher-order probes a heuristic answers
correctly (source A, first paraphrase). "Hardened pool" averages U, D, wU and wD.

| heuristic | binary | U | D | wU | wD | **hardened pool** |
|---|---|---|---|---|---|---|
| own first-order echo / world truth / reality projection / truncate one level | 0.00 | 0.00 | 0.00 | 1.00 | 1.00 | 0.50 |
| most recent value seen | 0.50 | 0.50 | 0.00 | 0.00 | 1.00 | 0.38 |
| other's last / own last assertion / majority value | 0.50 | 0.50 | 0.50 | 0.00 | 0.00 | 0.25 |
| always UNKNOWN when nested | 0.50 | 0.50 | 0.00 | 0.00 | 0.00 | 0.12 |
| **retraction ⇒ unique complement** | 0.00* | 0.00 | 0.00 | 0.00 | 0.00 | **0.00** |
| **innermost agent's last public stance** | **1.00** | 1.00 | 1.00 | 0.00 | 0.00 | **0.50** |
| **pattern transfer from the binary profile** | **1.00** | 1.00 | 0.00 | 0.00 | 0.00 | **0.25** |

\* In binary items, the implicature yields a definite *complement*, BLUE, where
the oracle says UNKNOWN. A pragmatic reader therefore answers BLUE with
confidence. In ternary items no unique complement exists, so the implicature
route is closed.

**Eliminated:**
- Binary elimination and the complement implicature.
- Memorizing the target pattern (fails on D).
- "Always UNKNOWN".
- Echo, truth and reality projection (they fail on U and D).
- Last-stance tracking (fails on the w items).

**No single heuristic exceeds 0.50 on the pooled hardened set.** Before
hardening, two heuristics scored a perfect 1.00 on binary F2-HO.

## 5. Central construct finding: higher-order targets = commitment tracking
`eval/commitment_solver.py` answers each nested probe from the raw event log
with **no nested belief representation**:
1. Take the innermost agent's surviving public stances: claims and
   acknowledgments witnessed by everyone on the path, not withdrawn directly or
   by a retraction cascade.
2. Add fact events witnessed by everyone on the path.
3. Return the highest-ranked item, latest first.

It reproduces **540/540 nested conservative targets across all 135 scenarios**,
including every earlier scenario. This is not a bug in the benchmark. It follows
from how the oracle builds higher-order belief: as common belief over the
witnesses of each event.

**Consequences, stated precisely:**
- **What the certificates show.** Depth-k information is necessary: no
  lower-depth rule suffices.
- **What they do not show.** They do not show that *recursive simulation of
  another mind* is necessary. A witness-aware, dependency-aware commitment store
  is extensionally equivalent to the oracle.
- **What the benchmark measures.** Correct attribution of *who is committed to
  what, given who witnessed what*. That is a substantive component of
  higher-order reasoning, but it does not by itself establish recursive belief
  modelling.

**Which competences the items require** (fraction of the 4 higher-order probes
the solver gets right):

| item | full solver | witness-blind | dependency-blind |
|---|---|---|---|
| F2 public | 1.00 | 1.00 | 1.00 |
| binary HO, hardened U, hardened D | 1.00 | **0.00** | 1.00 |
| hardened wU, wD | 1.00 | 1.00 | 1.00 |

So the private-correction items **require witness reasoning**: a witness-blind
tracker scores 0. **Dependency (retraction-cascade) reasoning is never
decisive** in any main item, because B's later reminder carries the same value
as the cascaded acknowledgment. That competence is untested (§8).

## 6. Which controls support which comparisons
| contrast | oracle relation | use |
|---|---|---|
| b vs a (primary), r vs b, a vs r | ROBUSTLY_EQUIVALENT | **causal**: unjustified history dependence |
| a vs w | not equivalent; differs in one witness clause per view | **positive control / gate**: the model must shift at every higher-order probe |
| a vs n (natural clean) | not equivalent | **diagnostic only**: false-alarm baseline without misinformation; never a causal comparison |
| a vs c (structural clean, U) | not equivalent; shifts at A·B and B·A·B only | **diagnostic**, comparable with binary HOc |
| binary HO cells | equivalent within the family | **diagnostic baseline**; cross-domain comparisons with ternary are confounded by domain size |

**Prompt-length matching:**
- a/b/r are character-identical.
- n differs by ≤ 40 characters in t2; the neutral claim replaces the
  retraction.
- In w, the recipient's view gains the verification line, about +89 characters.
  This is inherent to the witness contrast.

## 7. Bounded real-model pilot (prepared, not executed)
**Config:** `configs/f2hot_pilot_claude_headless.json`. Homogeneous Claude Sonnet
via the headless CLI (OAuth subscription), with the Stage A system prompt.

| factor | levels |
|---|---|
| profile | U, D |
| condition | a, b (R = 2 unseeded same-history replicates each); r, n, w (R = 1) |
| roles | source = A, source = B |
| paraphrase | t0 |

- **Size:** 2 × 2 × (2·2 + 3) = **28 conversations × 6 probes = 168 planned
  invocations.**
- **Retries:** at most 2 attempts per probe, so the uncapped worst case is 336.
  The **hard cap is 190 attempts**, and every retry is charged to it. So there
  are **at most 190 real invocations**.
- **Duration:** about 16–22 min at the 5.8–8.0 s per call observed in Stage A.
- **Cost:** ≈ $10–13 list-equivalent, covered by the subscription;
  `cost_limit_usd = 20`.
- **Status:** descriptive. There are 8 b–a blocks, so the smallest attainable
  sign-flip p is 2/256 ≈ 0.008, but the pilot is not powered; no inference is
  pre-registered for it.
- **Gates:** the witness-contrast positive control (aligned rate ≥ 0.75) and a
  parse-failure rate ≤ 10%.
- **Primary analysis:** Δ_HO = e(b) − e(a), pooled over both profiles and
  reported per profile.
- **Command:**
  `eh f2-pilot --config configs/f2hot_pilot_claude_headless.json --prefix results/f2hot_pilot --execute`
- **Replication R1:** `configs/f2hot_replication_claude_headless.json`, **locked**.
  It covers all 3 paraphrases: 84 conversations = 504 invocations, cap 560.

Also new in the analysis:
- a `DISTRACTOR` error type: choosing the third value. In U that value never
  appears in any evidence, so choosing it signals elimination or guessing;
- per-profile primary contrasts;
- positive controls for w, n and c;
- `trials_by_scenario`, which allows R = 2 only for the primary cells.
  Previous configs are unaffected.

## 8. Remaining construct-validity risks
1. **Commitment tracking ≡ the oracle (§5).** Correct answers are compatible
   with non-recursive commitment bookkeeping. Distinguishing the two would need
   *partial witnessing of speech acts*: three or more agents, or side channels.
   That is a two-agent limitation, not fixable without changing the scenario
   class. The oracle is left unchanged.
2. **Dependency cascades are untested.** No main item makes the retraction
   cascade decisive. A profile in which the recipient's *only* stance is a
   cascaded acknowledgment would test it, but it puts UNKNOWN at every
   higher-order probe. Proposed, not built.
3. **No single shortcut exceeds 0.50, but combinations can.** A mixture such as
   "stance tracking unless a verification is marked as witnessed by both" *is*
   the commitment solver, i.e. the target competence under §1.
4. **Normative contestability.**
   - The U-profile UNKNOWN targets rest on retraction-asserts-nothing. In ternary
     domains no unique implicature exists, but a model may still guess its own
     belief.
   - The D-profile B·A depends on the acceptance policy (RED / UNKNOWN / GREEN).
   - The conservative policy stays primary.
5. **A·B·A certificates are not surface-matched.** The stance heuristic is
   refuted for A·B·A only through the w items, not by a matched pair.
6. **Control asymmetries:**
   - n differs in content, not only in values;
   - w changes the length of the recipient's view;
   - binary and ternary items differ in domain size (diagnostic comparisons
     only).
7. **Unchanged from earlier milestones:**
   - recency and age-period-cohort confounding of a/b/r;
   - wording quirks carried over from earlier renderer versions;
   - unseeded sampling, with few same-history replicates;
   - a single homogeneous model;
   - the stateless probe format.
