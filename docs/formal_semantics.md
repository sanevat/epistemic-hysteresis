# Formal Semantics of the Deterministic Reference Model

This document specifies the symbolic reference model implemented in
`src/epistemic_hysteresis/formal/`. It is the normative oracle against which LLM
agents are graded. Everything here is deterministic and closed-form; nothing is
learned or probabilistic.

> **Scope claim.** We do **not** claim to implement full Dynamic Epistemic Logic
> (DEL). We implement a *propositionally grounded, finite-depth projection* of a
> doxastic (K45) belief model, adequate for the scenario class studied here
> (facts with small finite domains). The correspondence to standard semantics
> and the restrictions are stated explicitly in §7.

## 1. Why not factive S5

Standard public-announcement logic (as used by MindGames, Sileo & Lernould 2023,
which builds on the SMCDEL S5 model checker, p.3) is **factive**: `K_i φ → φ`,
and only *true* statements can be announced. Misinformation, lying, and belief
*recovery after correction* cannot even be expressed, because an agent cannot
knowingly hold a false proposition and a false announcement is not a legal update.

We therefore work in a **doxastic (belief), non-factive** setting, in the belief
tradition of Lorini, Perrotin & Schwarzentruber (KR 2022, §5 p.7, "the
underlying epistemic logic is K45 ... transitive and Euclidean"). We drop the
truth axiom (T), so an agent may believe `p` while `p` is objectively false —
the substrate in which *false belief* and *hysteresis* are definable.

**Audit correction (see `docs/formal_audit.md §A1`).** Unlike Lorini et al.'s
belief *bases* (which admit inconsistency, hence K45), our `believed_value`
resolves each variable to a single value or `UNKNOWN`, so beliefs are
**consistent** by construction — axiom **D** holds. The implemented fragment is
therefore **KD45-style** (the standard logic of consistent, introspective,
non-factive belief), restricted to a propositional/functional projection. We do
*not* implement Lorini's explicit-vs-implicit belief distinction (no deductive
closure / no logical omniscience).

## 2. Objects

* **Variables** (`language.Variable`): a scenario fact with a finite domain, e.g.
  `loc ∈ {RED, BLUE}`. Boolean propositions are the special case domain
  `{TRUE, FALSE}`. Using multi-valued variables (rather than an atom `p` and its
  negation) keeps three epistemic situations distinct without ambiguity:
  * believes `loc = RED` (a definite, possibly false belief),
  * believes `loc = BLUE` (a different definite belief),
  * has *no* belief about `loc` — the sentinel `UNKNOWN`.
  A boolean-atom encoding collapses the last two into `¬Bel(p)`. The required
  scientific distinction *knowledge vs. possibly-false belief* and *receipt vs.
  acceptance* depends on keeping them apart.

* **Agent paths** (tuples): `()` is the objective world; `(A,)` is "A believes";
  `(A, B)` is "A believes B believes"; `(A, B, A)` is third order. Paths are
  **normalized** by collapsing consecutive duplicate agents (`normalize_path`).
  This *encodes K45 introspection* (axioms 4 and 5): `(A, A) ≡ (A)`. For two
  agents the normalized paths of length ≥ 1 are exactly the alternating chains,
  i.e. the theory-of-mind nesting. We track depth `D` (default 3).

## 3. Belief state and value resolution

A `BeliefState` stores:
* `world[var]` — objective truth (fixed by the scenario; belief updates never
  change it);
* `supports[(path, var)]` — a list of provenance-tagged `Support` records, each
  with `(value, reliability, timestamp, event_id, witnesses, depends_on, active)`.

**Believed value** at a non-empty path = the value of the **highest-reliability
active support**, ties broken by **latest timestamp**; `UNKNOWN` if there is no
active support. At path `()` it is `world[var]`.

This is *provenance-ranked belief revision*. Reliability defaults
(`events.Reliability`, configurable):

| source | rank |
|---|---|
| prior / default | 0 |
| hearsay (claim, announcement, acknowledgment) | 10 |
| direct observation | 30 |
| verified correction | 40 |
| trusted verification | 50 |

Acknowledgments carry hearsay rank *as evidence about the world* — their role is
the higher-order effect (§4), not to out-rank a correction.

## 4. Events and their transition semantics

Every event establishes its content as **common belief within its audience** `G`
(the witnessing agents). Two primitives (`transitions.py`):

**FACT update** `_fact_update(G, var, value, rank)` — the fact becomes common
belief in `G`: every normalized path over `G` of length `1..D` receives a
support. Used by `PRIVATE_OBSERVATION` (G = the observer), `VERIFICATION`,
`CORRECTION`.

**ATTRIBUTED update** `_attributed_update(G, speaker, var, value, rank)` — it
becomes common belief in `G` that *the speaker believes* `var = value`: every
normalized path over `G` ending in `speaker` receives a support (the empty
prefix gives `(speaker,)`, i.e. sincerity). Additionally each other recipient
`r` makes a **private adoption attempt** at `(r,)`. Used by `CLAIM`,
`PRIVATE_MESSAGE`, `PUBLIC_ANNOUNCEMENT`, `ACKNOWLEDGMENT` (the last with
`adopt=False`: it confirms, it does not re-assert).

This is where **receipt ≠ acceptance** lives: a claim from `A` always writes
`(r, A)` (so `r` registers that `A` asserts the value — *receipt*), but whether
the adoption attempt at `(r,)` *wins* is decided by rank resolution, so a claim
that conflicts with a higher-ranked prior belief is received but **not accepted**
(test `test_claim_receipt_vs_acceptance`).

**RETRACTION** deactivates — **transitively** (to a fixpoint) and **scoped to the
agents who witnessed it** — every support grounded in the target event: its own
supports and any whose `depends_on` chain reaches it (e.g. an acknowledgment of
the retracted claim, linked via `in_reply_to`). Values recompute from survivors.
This makes retraction normatively meaningful: withdrawing a claim also withdraws
the sender's basis for believing the recipient still holds it (audit §A3).

### The justified-lag mechanism (the scientific crux)
FACT events make a fact common belief in their audience, so a **public**
verification `G = {A,B}` restores *all* nested beliefs (full recovery). A
**private** verification `G = {A}` updates only `(A,)` — `A` now believes the
truth but has *no justified basis* to update what it believes `B` believes. The
three correction protocols then give three **distinct, justified** values for
`A believes B believes`:
* **C1** (correct `B`, no retraction, no ack): `RED` — A never withdrew its
  claim, so A's last *confirmed* information is B's RED acknowledgment;
* **C2** (explicit retraction, no ack): `UNKNOWN` — A withdrew the claim, so A
  is justifiably *uncertain* whether B still holds RED;
* **C3** (retraction + B acknowledges BLUE): `BLUE` — B communicated its updated
  belief back, restoring common belief.

All three are what the oracle says A *should* believe; an LLM is in error only
when it deviates from its condition's value. Verified in `eh demo`,
`test_retraction_changes_higher_order_state_c1_vs_c2`, and
`test_mutual_ack_recovers_but_correction_only_does_not`.

## 5. Non-commutativity

Application order is carried by `timestamp`. Resolution by `(reliability,
timestamp)` means:
* **equal-rank** conflicting updates are **order-sensitive** (recency wins):
  `[claim RED, claim BLUE] ≠ [claim BLUE, claim RED]`
  (`test_order_sensitivity_is_justified_for_equal_rank_claims`);
* **strictly-ranked** updates **commute**: a rank-50 verification dominates a
  rank-10 claim regardless of order
  (`test_claim_then_verification_commutes`).
This mirrors Lorini et al.'s result that their *private expansion* fragment
commutes (KR 2022, §4.2 p.6): commutativity is a property of monotone, equal-status
updates; our *revision* (ranked, non-monotone, with retraction) is where order
matters — exactly the regime they leave open.

## 6. Formal equivalence of histories

`BeliefState.project(D)` returns the believed value at **every** path up to `D`.
Two histories are **epistemically equivalent at depth D** iff their projections
are equal. Crucially this compares the *whole nested assignment*, so two
histories are **not** equivalent merely because they end with the same objective
fact (addresses §6 of the research prompt). This is what licenses the
justified/unjustified distinction: if two histories are oracle-equivalent but an
LLM answers differently, the difference is *unjustified* (hysteresis); if the
oracle itself predicts a difference, LLM divergence is *justified*.

## 7. Correspondence and explicit restrictions

* **Correspondence.** The nested value assignment is the projection of a pointed
  K45 plausibility/Kripke model onto "what definite value does each finite
  agent-stack assign". Path normalization realizes positive/negative
  introspection; `UNKNOWN` is the projection of a belief set that does not settle
  the variable.
* **R1 — no disjunctive uncertainty.** We cannot represent "A believes `p ∨ q`
  but neither disjunct". Our variables are settled or `UNKNOWN`. Adequate for the
  folder-style scenario class; not general DEL.
* **R2 — retraction dependency scope (revised after audit §A3).** Retraction now
  cascades **transitively** through `depends_on` and is **audience-scoped**, so an
  acknowledgment of the retracted claim (linked via `in_reply_to`) is undermined
  and the sender's higher-order belief reverts to `UNKNOWN`. The remaining
  limitation is that dependency links must be *declared* (`acknowledges` /
  `in_reply_to`); the oracle does not *infer* undeclared cross-claim
  dependencies. Automatically discovering such dependencies from content is the
  job of the future Provenance-Aware Repair mechanism (H5), not the baseline
  oracle.
* **R3 — two-agent public/private coincidence.** With exactly two agents, a
  "private message A→B" and a "public announcement" share the witness set
  `{A, B}` and thus the same higher-order footprint. A substantive public/private
  split requires ≥ 3 agents or a sender-only channel. The implementation is
  written for `n ≥ 2`; the operative privacy lever here is *which single agent
  receives a correction*.
* **R4 — sincerity assumption.** Claims are modeled as sincere assertions (the
  speaker believes what it asserts, writing `(speaker,)`). Deliberate lying with
  a speaker who disbelieves its own claim is representable by decoupling the
  speaker's `(speaker,)` support from the asserted content, but is not exercised
  in the current library.

These restrictions are testable boundaries, not hidden assumptions; every
hand-verified scenario in §`scenarios/library.py` was derived by hand under this
semantics and is re-checked by `tests/test_scenarios.py` and `eh check`.
