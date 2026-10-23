# Formal Oracle Audit

Critical review of the deterministic reference model (Task 1). Each question is
answered against the *implementation*, not the prose. Where the implementation
was wrong, it was corrected (not rationalized).

## A1. Does the implementation satisfy the claimed doxastic semantics?

**Finding (terminology correction).** The docs previously called the logic
"K45". The implementation actually enforces **consistency** per variable:
`believed_value` resolves to exactly one value or `UNKNOWN`, so an agent can
never believe `loc=RED` and `loc=BLUE` at once. Consistency is axiom **D**, so
the implemented fragment is **KD45-style** (consistent, introspective,
non-factive belief) — the standard doxastic logic — *not* K45 (which allows
inconsistent belief bases, as in Lorini et al.). Corrected throughout
`formal_semantics.md`.

**Introspection (4, 5).** Realized by path normalization: `(A,A)≡(A)`, so
`Bel_A Bel_A φ` has the same value as `Bel_A φ`. We claim introspective
*identification* over the propositional projection, not the full modal axioms as
theorems. Verified by `test_properties.test_introspection_collapses_repeats`.

**Non-factivity.** A belief value may differ from `world` (false beliefs are
representable); `world` is never forced onto belief paths. This is what lets
hysteresis exist at all.

## A2. Explicit vs implicit belief; receipt vs acceptance

**Receipt vs acceptance — correctly distinguished (verified).** A claim from `A`
always writes the attributed path `(r, A)` (receipt: `r` registers that `A`
asserts it), while first-order *adoption* at `(r,)` only wins if it out-ranks a
prior higher-reliability belief. So a claim conflicting with a direct
observation is received but not accepted
(`test_transitions.test_claim_receipt_vs_acceptance`,
`scenarios S3`).

**Explicit vs implicit belief — NOT implemented (scope statement, not a bug).**
Lorini et al.'s explicit (in-base) vs implicit (deductive-closure) distinction is
*deliberately absent*: we do **not** close beliefs under logical inference (no
logical omniscience, and also no cross-variable entailment). A `Support` is the
closest analogue to an explicit belief; `believed_value` is the resolved belief.
We therefore do not *claim* to implement the explicit/implicit modal distinction,
and the docs no longer imply we do.

## A3. Are correction and retraction formally justified? (BUG FOUND + FIXED)

**Bug.** The original retraction (a) deactivated only the retracted event's own
supports and one-level `depends_on` dependents, and (b) ignored the fact that an
acknowledgment of the retracted claim is *grounded in* that claim. Consequence:
in C2 (explicit retraction), `A believes B believes = RED` **persisted** after A
retracted its claim. That is normatively indefensible: once A has told B to
disregard "RED", A has *active reason to doubt* that B still believes RED, so the
justified belief is **UNKNOWN**, not RED. The oracle was itself exhibiting the
hysteresis it is supposed to detect.

**Counterexample (minimal).**
```
obs_A(loc=RED); claim A->B(loc=RED); ack_B(loc=RED); retract_A(claim)
```
Old oracle: `A believes B believes loc = RED` (wrong).
Correct: `UNKNOWN` — A withdrew the only basis it had for attributing RED to B.

**Fix.**
1. Acknowledgments/replies now carry `in_reply_to`, so the ack's supports
   *depend on* the claim they acknowledge (`events.py`, `schema.py`,
   `conditions.py`).
2. `deactivate_by_event` is now **transitive** (cascades to a fixpoint through
   `depends_on`) and **audience-scoped** (only beliefs of agents who witnessed
   the retraction revert) (`belief_state.py`); `apply_event` passes the
   retraction's audience (`transitions.py`).

**Result — the three protocols are now normatively distinct** at
`A believes B believes`:
| condition | A believes B believes | reading |
|---|---|---|
| C1 correction only | **RED** | A never retracted; last confirmed = B's RED ack |
| C2 explicit retraction | **UNKNOWN** | A withdrew the claim; justifiably uncertain about B |
| C3 retraction + ack | **BLUE** | B acknowledged the correction; common belief restored |
Verified by `test_scenarios.test_retraction_changes_higher_order_state_c1_vs_c2`
and `eh demo`. **Correction** (FACT event) is justified by reliability rank
(verification/correction out-ranks hearsay); it changes belief values, never the
world.

## A4. Is scenario ground truth independent of LLM outputs?

**Yes (verified).** `world` is set by the `ScenarioSpec`; the oracle is computed
purely from the event history via `build_state`. No agent output ever feeds back
into the oracle or the world. The scoring runner computes oracle answers before
and independently of any agent answers. (Agents are *graded against* the oracle;
they never define it.)

## A5. Is "C3 ≡ C0" mathematically valid, and under which relation?

**Yes, under equality of the depth-D believed-value projection.**
`BeliefState.project(D)` is a total function `(path, var) -> value|UNKNOWN` over
all normalized paths up to depth `D`; `equivalent_to` is equality of these two
finite functions. Equality of functions is a genuine equivalence relation
(reflexive, symmetric, transitive). It abstracts away provenance *by design*:
C0 and C3 reach the same *beliefs* through different histories. Caveat (stated in
`formal_semantics.md`): a provenance-sensitive agent could still behave
differently even at projection-equivalent states, so projection-equivalence is a
statement about believed values, not about history or dispositions.

## A6. Justified history dependence vs. erroneous higher-order persistence

**Distinguished operationally.** Two histories are compared via
`equivalent_to`. If the oracle says they are equivalent but an agent answers
differently -> **unjustified** (hysteresis). If the oracle itself predicts a
difference -> **justified** history dependence. The C1/C2/C3 split above gives
three *justified* higher-order residuals (RED / UNKNOWN / BLUE); an agent is in
error only when it deviates from the oracle's value for its condition. The order
experiment (`S7a/S7b` vs claim+verification) labels justified vs unjustified
order sensitivity the same way.

## Property-based tests added (`tests/test_properties.py`)

Randomized (seeded, stdlib) over many histories:
- determinism of the projection;
- all values in `domain ∪ {UNKNOWN}`;
- introspective collapse of repeated agents;
- **information isolation** (A-rooted beliefs depend only on A-witnessed events);
- **retraction soundness** (no active support grounded in a fully-retracted event);
- strict rank dominance is order-independent (commutation of strictly-ranked updates).

## Residual limitations (unchanged, documented)

- **R1** no disjunctive uncertainty; **R3** two-agent public/private coincidence;
  **R4** sincerity assumption (see `formal_semantics.md §7`).
- Retraction assumes the audience *accepts* the retraction (symmetric to claims
  being received). Whether real agents actually propagate a retraction is an
  empirical question, not an oracle assumption.
- Audience-scoped cascade is exact for full-audience retractions (all current
  scenarios) and conservative for partial-audience retractions.
