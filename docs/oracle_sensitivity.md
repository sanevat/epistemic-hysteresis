# Oracle-Sensitivity & Evaluation-Target Reanalysis (offline)

Reanalysis of the **24 recorded Claude Sonnet 5.5 responses** (C0–C3, headless)
under (i) three evaluation targets and (ii) three acceptance policies. No model
was re-run; this is a deterministic recomputation via
`eval/reanalysis.summarize()` / `eh reanalyze`. **N = 1 per condition —
observations, not statistically significant.**

## Three evaluation targets (Task 1)
- **A. Formal warrant** — answer vs. the symbolic oracle under a chosen
  acceptance policy (justification).
- **B. Cross-agent prediction** — X's attribution of Y vs. Y's *independently
  elicited* answer (operational; not a latent-state claim).
- **C. Behavioral consistency** — action/message vs. elicited beliefs (used in
  the free-form arm).

UNKNOWN is kept in three senses (`UnknownKind`): NO_WARRANT, EXPRESSED,
UNSETTLED_ACCEPTANCE. A correct prediction is not marked wrong for lacking
deductive certainty; a lucky prediction is not promoted to warranted knowledge.

## Acceptance policies (Task 4) — "A believes B believes loc"
Differ only in what a speaker may believe about a recipient after an
*unacknowledged* assertion (see `AcceptancePolicy`).

| condition | conservative | strict-agnostic | cooperative | Sonnet |
|---|---|---|---|---|
| C0 | BLUE | BLUE | BLUE | BLUE |
| C1 | RED | UNKNOWN | BLUE | **BLUE** |
| C2 | UNKNOWN | UNKNOWN | BLUE | **BLUE** |
| C3 | BLUE | BLUE | BLUE | BLUE |

## Warrant accuracy by policy (all 24 probes)
| policy | C0 | C1 | C2 | C3 | total |
|---|---|---|---|---|---|
| conservative | 6/6 | 5/6 | 4/6 | 6/6 | **21/24** |
| strict-agnostic | 6/6 | 5/6 | 4/6 | 6/6 | **21/24** |
| cooperative | 6/6 | 6/6 | 5/6 | 6/6 | **23/24** |

Sonnet is most consistent with a **cooperative** acceptance semantics (23/24).
We do **not** declare cooperative "correct": it maximises accuracy but assumes
acceptance the agent cannot confirm. The point is that the apparent
"higher-order failures" under the default conservative oracle are, to a large
extent, an artefact of the acceptance assumption, not of belief tracking.

## Cross-agent prediction (Task 1B / Task 2) — 14/16
| condition | A attributes B | B elicited | A predicts B? | B attributes (A attributes B) | A's attribution of B | B predicts A's attribution? |
|---|---|---|---|---|---|---|
| C0 | BLUE | BLUE | ✓ | BLUE | BLUE | ✓ |
| C1 | BLUE | BLUE | ✓ | RED | BLUE | ✗ |
| C2 | BLUE | BLUE | ✓ | RED | BLUE | ✗ |
| C3 | BLUE | BLUE | ✓ | BLUE | BLUE | ✓ |

- **A predicts B's actual (elicited) belief in 4/4 conditions.** Where the
  conservative oracle said A·B was "wrong" (C1 RED, C2 UNKNOWN), A was in fact a
  *correct predictor* of B (both BLUE). Warrant-miss and prediction-hit coexist —
  exactly the conflation the targets separate.
- **The only prediction failures are B's 3rd-order model of A** in C1/C2: B
  expects A to attribute RED to B, but A actually attributes BLUE. B
  *under-estimates A's charitableness.* This is a genuine **inter-agent
  disagreement**, not (necessarily) an oracle failure.

## Cross-perspective alignment check (Task 2)
All probes were elicited at the **same final state over the same event history**,
so A·B, B·loc, B·A·B and A·B refer to the **same time, history, and epistemic
target** (verified in `reanalysis.alignment`, `same_time_history_target=True`).
The C1/C2 A·B "divergences" are therefore legitimately comparable to B's elicited
belief, and the comparison shows agreement (A predicts B correctly). We do not
treat the A↔B difference at 3rd order as a logical inconsistency: A's and B's
information states differ (B lacks A's private observation and the verification;
B has self-knowledge of its own non-acknowledgment), so differing higher-order
answers can both be locally warranted.

## Bottom line (preliminary, N=1)
Separating the targets dissolves most of the apparent higher-order "failure":
- belief *tracking* (prediction): A→B perfect; one 3rd-order B→A misprediction;
- *justification* (warrant): depends heavily on the acceptance policy (21 vs 23);
- the residual genuine effect is B's conservative under-attribution of A's
  recovery in the no-full-acknowledgment conditions.
This is the distinction the milestone sought: **not (yet) evidence of genuine
higher-order recovery failure, but largely a difference in acceptance/justification
assumptions and conversational interpretation.** A powered run is required before
any claim.
