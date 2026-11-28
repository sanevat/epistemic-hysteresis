# H8 addendum: depth and the asked agent's protocol role are confounded

**Written 2026-11-24, before any H8 model call.** This is a documentation-only addendum. It changes no preregistered hypothesis, outcome, metric, margin, decision rule, schedule, prompt, analysis code or manifest hash. The frozen design is still commit `d0afd5e`, verified by `results/h8_manifest.json`.

## The confound

Depth is manipulated by the length C = d − 2 of the confirmation chain that follows the correction and its reply. Two facts hold by construction:
- every link reverses direction;
- the asked agent is always the receiver of the last link.

As a result, the protocol role of the asked agent alternates with depth (`h8_design.asked_agent`).

| depth | chain (after m2, e2) | asked agent | what it did in the correction |
|---|---|---|---|
| 3 | f2 | **recipient** | received the corrected value |
| 4 | f2, f3 | **source** | sent the corrected value |
| 5 | f2, f3, f4 | **recipient** | received the corrected value |

The asked agent's *epistemic position relative to the chain* is identical at every depth. In each case:
- it saw every link up to its own last confirmation;
- it cannot observe whether the last link it is told about arrived;
- in the m cell, that last link is lost.

What differs at depth 4 alone is the agent's role in the correction itself.
- **At depth 4**, the asked agent is the one who issued the correction. It holds the corrected value first-hand, and the earlier report history is the other agent's.
- **At depths 3 and 5**, the asked agent is the one whose belief was corrected.

The role therefore changes things a model may be sensitive to:
- whose belief can be "stale";
- which messages read as "mine" and which as "theirs";
- the wording of the ledger (for E, A1, PAER v1.0 and PAER v1.1 alike).

The role-assignment factor of the design (letter A or B as the source, counterbalanced within family) does **not** remove this. It swaps the agents' names, not the protocol role at a given depth.

## Why it cannot be removed inside the frozen design

There are only two ways to make the depth-4 asked agent a recipient, and neither works:
- **Add a link.** This makes the chain C = 3, which is depth 5.
- **Reverse the direction of the correction.** This *is* the role swap.

A role-balanced design would need protocol role as a separate crossed factor. That means a second correction direction at every depth, which would double the calls. It is not part of the authorized H8 and was not added.

## Consequences for each preregistered outcome (outcomes unchanged)

| outcome | role status | reading |
|---|---|---|
| **H8a** depth, BA(d5) − BA(d3), S0 | **role-matched**: recipient vs recipient | The confirmatory depth test is not confounded by role. It is still confounded by chain length and prompt length, which were already disclosed in the preregistration §Limitations. |
| **H8b** hysteresis, mean over d = 4, 5 | **role-mixed**: source (d4) and recipient (d5), equal weights | A verdict concerns the pooled d4–5 average. It cannot be attributed to depth 4, or to depth as such, rather than to role. |
| **H8c** PAER v1.1, mean over d = 4, 5 | **role-mixed**, as H8b | As H8b. The ledger text differs by role as well as by depth. |
| **H8d** generalization | inherits H8c | — |
| per-depth secondaries, depth slope, d4 − d3 and d5 − d4 increments | **confounded at d4** | A non-monotone profile, with d4 off the d3–d5 line, is what a role effect would look like, but it is not identifiable. The slope is reported as preregistered and labelled role-confounded. |
| foils (depth d − 1 probe in the m cell) | foil role = role at d | At d4 the foil is a depth-3 question to the source. At d5 it is a depth-4 question to the recipient. |
| H8e mechanism (error composition, rationalizers) | role enters the presumptions | Which earlier link an over-attributing answer must presume differs by role. Composition is reported per depth, so d4 is visibly separate. |

## Reporting rule

- Every H8 report states this confound next to any d4 result and next to the pooled d4–5 tests.
- The only role-clean depth comparison is d3 vs d5, which is the H8a contrast.
- No new test is added. Any role-separated description is labelled exploratory and descriptive.
