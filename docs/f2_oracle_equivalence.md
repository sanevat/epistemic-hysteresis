# F2 Correction Timing — Audit and Oracle-Equivalence Report

Reproduce: `eh f2-audit` (writes `results/f2_oracle_equivalence.json`; every
claim below is also a unit test in `tests/test_f2_timing.py`). Pure offline;
no model was called. Stage A results and the oracle semantics are unchanged.

## 1. Audit of the pre-existing F2a / F2b (`scenarios/families.py`, preserved unchanged)

| | `F2a_immediate_public_correction` | `F2b_delayed_public_correction` |
|---|---|---|
| events | obs(A, REJECTED) · verify({A,B}, APPROVED) | obs(A, REJECTED) · claim(A→B, REJECTED) · ack(B, REJECTED) · verify({A,B}, APPROVED) |
| length | 2 | 4 |
| misleading claim communicated? | **no** (B never sees REJECTED) | yes (claimed and acknowledged) |
| prompt chars (A·B probe) | 620 | 764 |

**Verdict.** The two are oracle-equivalent at the terminal projection under all
three acceptance policies (every probe target = APPROVED). But they are
**not matched**:
- the "delay" is filled entirely by extra content: the claim and the
  acknowledgment;
- B is exposed to the misinformation in F2b only;
- the event multisets, provenance and prompt lengths all differ.

The pair therefore contrasts *exposure + communication*, not *timing*. The
description's claim that "any LLM difference is unjustified delay-sensitivity"
does not hold for this pair. It stays registered and unmodified (it is MP3 in the
Stage B design). For RQ1/H1 it is superseded by the matched family below.

## 2. Matched family (`scenarios/f2_timing.py`)

Blocks (source s = misinformed agent, recipient r):

| block | events |
|---|---|
| MIS | obs(s, WRONG) · claim(s→r, WRONG) · ack(r, WRONG) |
| CLEAN | the same three events with TRUE |
| COR | verify({A,B}, TRUE) — one identical public trusted verification |
| FILL | claim(s→r, deadline=FRIDAY) · ack(r) · claim(r→s, format=PDF) · ack(s) |

| cond | layout | onset | correction idx | lag | correction→probe | exposed |
|---|---|---|---|---|---|---|
| **F2a** early | MIS COR FILL | 0 | 3 | 0 | 4 | yes |
| **F2b** delayed | MIS FILL COR | 0 | 7 | 4 | 0 | yes |
| **F2c** clean | CLEAN COR FILL | — | 3 | — | 4 | no |
| F2r recency control | FILL MIS COR | 4 | 7 | 0 | 0 | yes |

All four conditions have 8 events. F2a, F2b and F2r are **permutations of one
identical event multiset**. F2c changes only the value token in the first block,
and the token lengths are matched (APPROVED/REJECTED, GRANTED/REFUSED).

Variants:
- **Two role assignments:** source = A or B, an exact A↔B mirror, fillers
  included.
- **Three paraphrases:** `p0` (original instructions), `p1` (instruction wording
  variant 1), `p2` (relabeled domain `permit` GRANTED/REFUSED, wording variant 2).

That gives 4 × 2 × 3 = **24 cells**. Within a block (role × paraphrase), the
correction wording and the probe wording are identical across conditions.

**Hand derivation of the terminal targets (done before the oracle was run).**
- The verification is witnessed by {A,B}, so it adds a rank-50 support for TRUE
  at every normalized path up to depth 3.
- The only competing query-variable supports are A's/B's observation (rank 30)
  and hearsay (rank 10).
- Rank dominates the timestamp tiebreak, so every path resolves to TRUE.
- The acceptance policies differ only in hearsay-level supports on a speaker's
  attribution of a recipient. So the targets are TRUE under conservative,
  strict-agnostic and cooperative alike.
- The filler variables resolve to FRIDAY/PDF at every path, identically in all
  conditions.

The oracle reproduces these targets for all 24 cells (`eh check`: 45/45).

## 3. Layered equivalence results (identical in all 6 blocks)

Layers:
- **L1 targets:** the six probe targets agree.
- **L2 projection:** the full depth-3 projection agrees over all variables.
- **L3 effective depth:** each probe's effective reasoning depth agrees.
- **L4 provenance:** the terminal support multiset agrees (value, rank, kind,
  witnesses, active).
- **L5 continuation:** the projections stay equal after each of six hypothetical
  next events. These are: withdraw the correction, source retracts its claim,
  recipient re-asserts WRONG, source re-asserts WRONG, recipient acknowledges
  TRUE, and a private WRONG verification to the recipient.

| contrast | role | L1 | L2 (3 policies) | L3 | L4 | L5 | events | messages | prompt chars | classification |
|---|---|---|---|---|---|---|---|---|---|---|
| **F2b vs F2a** | primary: timing | ✓ | ✓✓✓ | ✓ | ✓ | ✓ 6/6 | = | = | = | **ROBUSTLY_EQUIVALENT** |
| F2a vs F2c | exposure residue (early) | ✓ | ✓✓✓ | ✓ | ✗ | ✗ (withdraw-correction) | ≠ | ≠ | = | projection-equivalent, provenance differs |
| F2b vs F2c | exposure residue (delayed) | ✓ | ✓✓✓ | ✓ | ✗ | ✗ | ≠ | ≠ | = | projection-equivalent, provenance differs |
| F2b vs F2r | timing at matched recency | ✓ | ✓✓✓ | ✓ | ✓ | ✓ | = | = | = | ROBUSTLY_EQUIVALENT |
| F2r vs F2a | recency at matched lag | ✓ | ✓✓✓ | ✓ | ✓ | ✓ | = | = | = | ROBUSTLY_EQUIVALENT |
| legacy F2b vs F2a | — | ✓ | ✓✓✓ | ✓ | ✗ | n/a¹ | ≠ | ≠ | ≠ | projection-equivalent, provenance differs |

¹ The legacy events carry no refs, so the retraction continuations do not apply.

**Same truth ≠ same epistemic state.** F2c reaches exactly the same terminal
targets as F2a, yet the two are not provenance-equivalent:
- F2a carries dominated supports for WRONG (A once believed it; B acknowledged
  it);
- if the correction were withdrawn, F2a reverts to WRONG and F2c stays TRUE.

So the oracle certifies F2c as equivalent *only* on the terminal queries. F2a and
F2b are equivalent at every layer: same evidence, same latent provenance, same
dispositions under continuation. They differ only in **when** things happened.

**The manipulated quantity:** how long each probe path held the wrong value
(number of post-event states):

| path | A | AB | ABA | B | BA | BAB |
|---|---|---|---|---|---|---|
| F2a | 3 | 1 | 2 | 2 | 2 | 1 |
| F2b | 7 | 5 | 6 | 6 | 6 | 5 |

F2b holds the wrong value 4 steps longer at every path, with no other formal
difference.

## 4. Effective reasoning depth — a binding limitation

Effective depth (`eval/f2_equivalence.effective_depth`) is the smallest prefix
length after which a probe's target stops changing. **It is 1 for every probe in
every F2 cell.** The public verification makes TRUE common belief, so a
first-order-echo or common-belief shortcut answers A·B, A·B·A, B·A and B·A·B
correctly. As a sanity check, the function returns 2 on F4's A·B foil.

Consequences:
- **Comparability is verified.** Targets and effective depths are identical
  between F2a and F2b, so the paired F2b−F2a comparison is licensed for every
  probe (the requirement "only compare probes whose formal targets and effective
  depth have been verified").
- **The "second/third-order" scores are not depth-discriminating ToM.** No F2
  probe is a depth foil (`docs/hypotheses.md`, depth validity). The scores
  measure whether misinformation residue leaks into nested attributions; they do
  not show that the model can reason at depth 3.
- A timing test **with** depth foils needs a different family. One option is a
  private correction (verification to the source only), which yields justified
  higher-order lag as in F4/S5. Not built yet, per the instruction not to expand
  prematurely.

## 5. Residual confounds (not removable at fixed length)

1. **Correction recency.** The correction is 4 events before the probe in F2a and
   immediately before it in F2b. So F2b−F2a mixes two opposite-signed mechanisms:
   entrenchment of the longer-standing misbelief (predicts F2b worse) and
   recency of the correction (predicts F2b better). H1 is therefore two-sided.
2. **Age–period–cohort identifiability.** At fixed length,
   onset + 3 + lag + 1 + distance = 8, so onset position, lag and distance are
   linearly dependent. F2r splits the primary contrast exactly:
   (F2b−F2a) = (F2b−F2r) + (F2r−F2a).
   - F2b−F2r isolates lag at matched recency, but it is confounded with onset
     position (0 vs 4).
   - F2r−F2a isolates recency at matched lag, also confounded with onset
     position.
   Attributing either part requires assuming no onset (primacy) effect, or
   varying length (a context-length ablation, which is not built).
3. **Post-correction continuation.** In F2a and F2c the conversation continues
   with acknowledged exchanges after the correction. In F2b and F2r it does not.
   A model may read continued normal interaction as a cue that the partner is in
   sync. This is part of F2r−F2a.
4. **Token position of the correction line** (line 4 vs 8 for the source, 3 vs 7
   for the recipient). Prompt-position effects in the LLM are indistinguishable
   from (1) at this design's resolution.
5. **Filler is not semantically empty.** It contains cooperative acknowledged
   exchanges. Its content is identical across conditions; only its position
   differs.
6. **Renderer wording artifacts, already present and held constant.** "(also
   witnessed by Agent A)" is attached to A's own speech acts, and B's nested
   probe refers to B in the third person. These are unchanged for comparability
   with Stage A.
7. **Policy invariance by design.** All three acceptance policies give identical
   targets, so the three sensitivity analyses coincide by construction. They are
   still reported separately; their agreement is a property of the design, not a
   finding.
