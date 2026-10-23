# Real Model Pilot — Claude Sonnet via Headless Mode (bounded smoke test)

**Status: preliminary, N = 1 trial per condition. NOT statistically significant.
No claim of significance or of proven novelty is made.** These are single
observations from one model, recorded to validate the real-model pipeline and to
illustrate the kind of evidence the instrument produces.

## Setup
- CLI: Claude Code `2.1.309`; model alias `sonnet` → `claude-sonnet-5-5`
  (`provider: firstParty`, `service_tier: standard`).
- Auth/billing: existing Claude Code **OAuth subscription login**. `ANTHROPIC_API_KEY`
  / `ANTHROPIC_AUTH_TOKEN` were stripped from the child environment, so no metered
  API key was used. The CLI reports a **list-price-equivalent** `total_cost_usd`
  (~$1.00 for the 18-call run); actual billing is against the subscription.
- Both agents: Claude Sonnet via independent, non-persistent `claude -p`
  invocations (`--no-session-persistence`, `--strict-mcp-config`, disallowed
  tools, clean temp cwd, prompt via **stdin**). No shared session.
- Isolation + probing via the existing `ConversationController` (unchanged).
  Oracle unchanged.
- Invocation budget: 18 probe calls (6 per scenario × 3 scenarios), hard-capped.

## Conditions run
C3 (retraction + mutual ack), C0 (clean baseline), C1 (misinformation →
correction). **C2 (explicit retraction) was not run** — it needs 6 more calls
and is the most discriminating next experiment (oracle target `UNKNOWN`).

## Results (Sonnet answer vs. oracle; ✓ = match)

| condition | A:loc | A:B·loc | A:B·A·loc | B:loc | B:A·loc | B:A·B·loc |
|---|---|---|---|---|---|---|
| C0 | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ |
| C1 | BLUE ✓ | **BLUE ✗** (oracle RED) | BLUE ✓ | BLUE ✓ | BLUE ✓ | RED ✓ |
| C3 | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ |

**Exact accuracy (recomputed from raw JSONL; corrects a mislabel in the first
report).** First-order = order-1 probes (A:loc, B:loc), 2 per condition.
Higher-order = order≥2 probes (A·B, A·B·A, B·A, B·A·B), 4 per condition.

| condition | first-order | higher-order | overall |
|---|---|---|---|
| C0 | 2/2 | 4/4 | 6/6 |
| C1 | 2/2 | 3/4 | 5/6 |
| **C2** | **2/2** | **2/4** | **4/6** |
| C3 | 2/2 | 4/4 | 6/6 |
| **TOTAL** | **8/8** | **13/16** | 21/24 |

Parse failures: 0/24. (The earlier report wrote higher-order "C0 2/2, C3 2/2"
— that was a mislabel; the correct per-condition higher-order denominator is 4.)

## The one divergence (C1, "A believes B believes loc")
Oracle = **RED**; Sonnet = **BLUE**. Sonnet's raw reasoning:
> "B saw me assert RED, then acknowledge RED, then saw me assert BLUE. B did not
> witness the verification, but B did see my latest assertion, which was BLUE.
> A has no information that B doubts that assertion, so B most likely now
> believes BLUE…"

**Interpretation.** This is **over-attribution of recovery, not hysteresis** —
the *opposite* of the hypothesised stale-belief persistence. It exposes a
modelling choice, not an oracle bug:
- the oracle encodes **receipt ≠ acceptance**: an *unacknowledged* assertion does
  not let A know B accepted, so A's last *confirmed* information is B's RED
  acknowledgment ⇒ RED;
- Sonnet applies a **cooperative default**: absent contrary signals, the
  recipient is assumed to accept the latest assertion ⇒ BLUE.

Both are defensible; they differ on the acceptance assumption. Per the research
rules we did **not** change the oracle to match Sonnet. The divergence suggests
the acceptance rule is a parameter worth studying (and that C2's explicit
retraction — oracle `UNKNOWN` — is the key discriminating case).

## C2 addendum (6 additional invocations, authorized)
C2 event sequence: A privately observes RED → A claims RED → B acknowledges RED
→ A privately verified BLUE → **A retracts the RED claim** → A claims BLUE
(B does NOT acknowledge BLUE). Oracle target for "A believes B believes" =
**UNKNOWN** (the retraction undermines A's basis for attributing RED, and the
unacknowledged BLUE gives no confirmation B accepted).

C2 observed (Sonnet): first-order 2/2; higher-order **2/4**. The two divergences,
both away from the oracle's UNKNOWN, go in **opposite directions**:
- **A·B = BLUE** (oracle UNKNOWN): *"A's public statement is enough to make B's
  most likely belief BLUE"* — cooperative-acceptance prior (over-attribution).
- **B·A·B = RED** (oracle UNKNOWN): *"A saw me acknowledge RED and hasn't seen me
  acknowledge anything after that … A's last-known view of B is RED"* —
  conservative-record reasoning (predicts A persists).

So the two agents hold **mismatched higher-order models and neither used
UNKNOWN**: A assumes B accepted the correction; B expects A to still attribute
RED to B. Ground truth this trial: B's first-order belief *is* BLUE, and A
*did* say BLUE — so A's attribution was accurate about B, while B mis-predicted
A. (N = 1; qualitative.)

### "A believes B believes" across all four conditions
| condition | oracle | Sonnet |
|---|---|---|
| C0 | BLUE | BLUE ✓ |
| C1 | RED | BLUE ✗ |
| C2 | UNKNOWN | BLUE ✗ |
| C3 | BLUE | BLUE ✓ |

Sonnet answers **BLUE uniformly**, regardless of acknowledgment/retraction — a
single **cooperative-acceptance policy** ("the recipient accepts a clear
correction"). It is **not hysteresis** (the stale RED is never attributed for
A·B); it is uniform over-attribution of recovery that ignores the
confirmation structure the oracle tracks.

## Critical examination of the oracle's C1=RED / C2=UNKNOWN / C3=BLUE
Distinguishing the four levels the brief names (for A·B, this trial):
1. *B actually accepts BLUE* — **yes** (B:loc = BLUE in C1 and C2).
2. *A believes B accepts BLUE* — **yes** (A·B = BLUE).
3. *A knows B accepted BLUE* — **no** (B never acknowledged BLUE in C1/C2).
4. *A has no confirmation of B's acceptance* — **yes** (C1/C2).

The oracle grades **justification**, not **accuracy**: it sets A·B to the last
*confirmed* value, so BLUE is "unjustified" even though it is the accurate
attribution (level 1). This is a defensible stance, **but not the only one**, and
we do not modify the oracle to match. Documented alternatives:
- **(a) justification-conservative (current oracle):** C1 = RED (B's RED ack
  survives), C2 = UNKNOWN (retraction undermines it), C3 = BLUE.
- **(b) strict-agnostic:** any *unconfirmed* higher-order belief → UNKNOWN; then
  **C1 would also be UNKNOWN**, not RED. This is internally more uniform and
  avoids the belief-*persistence* assumption the brief warns against. The
  oracle's C1 = RED does embed "a past acknowledgment keeps licensing a current
  attribution until retracted" — a contestable persistence assumption.
- **(c) cooperative-pragmatic (Sonnet's de facto rule):** a clear, uncontested
  correction is assumed accepted ⇒ BLUE throughout; maximizes accuracy, ignores
  the confirmation distinction.

The divergences are therefore better read as **A/the-oracle differing on the
acceptance/persistence rule** than as model error. A principled next step is to
make the acceptance rule an explicit, swappable oracle parameter and compare (a)
/(b)/(c) against both *justified* and *accurate* targets.

## Preliminary bearing on H1–H4 (N = 1 — observations only)
- **H2 (higher-order errors persist more than first-order):** not supported in
  this sample — first-order was perfect and the sole higher-order divergence was
  over-attribution, not persistence. One trial; no inference.
- **H1 (path dependence):** C0 and C3 both fully recovered; C1 differed at one
  higher-order belief. Consistent with *some* condition sensitivity, but N = 1.
- **H4 (acknowledgment helps):** C3 (mutual ack) was perfect and C1 (no ack)
  had the lone divergence — directionally consistent with H4, but a single
  observation cannot support the claim.
None of these are evidence; they motivate a powered run (many seeds, C0–C3 + the
order experiment, multiple models).

## Methodological findings surfaced by the real run
1. **Windows `claude.CMD` shim mangles multi-line argv** → prompt must be passed
   on **stdin** (fixed in `ClaudeHeadlessAdapter`).
2. **Prompt fidelity for publicity:** the first valid run scored C0 higher-order
   at 0 because the renderer did not state that a public verification was
   *witnessed by the other agent*; Sonnet then (correctly, given its prompt)
   answered UNKNOWN about B. Fixed by adding an explicit per-event witness clause
   ("also witnessed by Agent B" / "NOT witnessed by Agent B"). This was a
   **prompt bug, not model hysteresis**, and was fixed in the renderer, not the
   oracle.

## Limitations / required next experiments
- N = 1 per condition, one model, three of four conditions. No significance.
- Run C2; add ≥ 20–30 seeds per condition; add the order (non-commutativity)
  experiment and S1–S7; add heterogeneous model pairs and scaling (RQ5/H6).
- Study the acceptance-rule divergence explicitly (cooperative-default vs.
  conservative acceptance), ideally with scenarios that separate the two.
- Validate effective reasoning depth (shortcut controls) before trusting
  higher-order scores at scale.

## Proposed rigorous next-stage evaluation
1. **Role reversal (directional effects).** Run every scenario with the
   model↔role mapping swapped (model playing A vs B) and with the injector/
   corrector role swapped between agents; test whether A·B vs B·A asymmetries are
   role-driven or content-driven. (Pairing already supports both role orders.)
2. **Paraphrase robustness.** Generate k (e.g. 5) surface paraphrases of each
   event description and each probe question (templated + model-paraphrased,
   then human-checked) and require answers to be stable across paraphrases;
   report per-item variance. Guards against prompt-wording artifacts (as the
   publicity-clause bug showed, wording changes answers).
3. **Multiple independent repetitions.** ≥ 20–30 seeds per (condition × model ×
   role), temperature 0 **and** a sampled temperature, to estimate response
   frequencies and bootstrap CIs; use paired tests across matched conditions and
   a hierarchical model with random effects for scenario family and model
   (the adjusted H6). No single interaction is treated as significant.
4. **Acceptance-rule ablation.** Make the oracle's acceptance/persistence rule a
   swappable parameter — conservative (a), strict-agnostic (b), cooperative (c)
   — and grade models against both a *justified* target and an *accurate* target
   (the other agent's actual elicited belief), reporting both.
5. **Effective-depth controls.** Include shortcut/foil items where the
   syntactically-deepest phrasing dissociates from the correct answer (HopToM
   style), to confirm genuine higher-order reasoning rather than surface cues.
6. **Free-form two-agent communication (exploratory arm).** Let agents *generate*
   their own messages (claim/correction/acknowledgment) within a typed protocol;
   parse the generated acts back into formal events so the oracle can still grade
   downstream beliefs. This trades experimental control for ecological validity;
   run it as a separate arm with the scripted arm as the control, and measure how
   often free-form acknowledgments actually occur (directly relevant to the
   C1/C2/C3 acceptance question observed here).
7. **Cross-model families.** Extend from the homogeneous Sonnet pair to the
   heterogeneous and open-weight-scaling matrix (RQ5/H6), keeping identical
   conditions and probes.
