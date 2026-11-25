# H8-F: offline failure analysis of the H8-R depth-5 collapse [exploratory]

**Status.** This is an offline analysis.
- No model was called and no frozen result was changed.
- PAER v1.0 and v1.1 and the H8/H8-R manifests are untouched (checked by `tests/test_h8f.py`).
- Everything here is **exploratory**. It explains the H8-R result; it does not re-test it.
- No claim is made about the models' internal states. Every "mechanism" below is a behavioural or textual description.

**Inputs.**
- Committed H8-R Claude data (`9e76792`).
- The same 840 conversations from the committed GPT-6 Astra H8 run (`02f0486`).

**Code and outputs.**

| file | role |
|---|---|
| `src/epistemic_hysteresis/rich/h8f_oracle.py` | independent oracle |
| `scripts/h8f_verify_oracle.py` | → `results/h8f_oracle_verification.{txt,json}` |
| `src/epistemic_hysteresis/rich/h8f_coding.py` | codebook |
| `results/h8f_handcoding.json` | coder validation |
| `scripts/h8f_failure_analysis.py` | → `results/h8f_failure_analysis.json`, `results/h8f_coded_responses.csv` |
| `fig_h8f_failure`, `fig_h8f_ladder` | figures (`paper/figure_scripts/figs_h8f.py`) |

## 1. The oracle, the semantics, the certificates and the PAER v1.1 ledger are correct (point 2)

The protocol was re-implemented **from the rules as stated in the prompts**, without reusing `protocol.py` or `model.py`:
- worlds come from forward simulation of the messages actually sent;
- local states are abstract event tuples, not rendered text;
- belief = every fewest-failure world among those with the same local state.

`scripts/h8f_verify_oracle.py` reports **ALL PASS**:

| check | result |
|---|---|
| targets of **every** belief chain of length 1–5 starting with either agent, for 15 families × 2 roles × depths 3–5 × cells p/m × layouts a/b | 22,320 (item, chain) pairs; **0 differ** from the frozen oracle |
| semantics in every actual world | belief sets non-empty (D); kept histories share the agent's local state (introspection); 0 violations |
| effective depth, recomputed independently (90 family-role-depth cases) | the asked agent's p and m histories differ by exactly **one** event, the last link; the target is the value in p and UNKNOWN in m; **every** shorter chain starting with the asked agent (all 2^(k−1), not only the alternating one) has identical targets in p and m; the depth-(d−1) foil target is the value |
| PAER v1.1 ledger, as rendered in the 359 executed PAER11 prompts of H8-R | 538 factual sentences re-checked against the independent information cell: **0 false**; every confirmation link the agent sent is described (0 incomplete) |

**So the depth-5 target UNKNOWN is right.** The certificates hold, and the PAER v1.1 ledger is true and complete. The failure is not an artefact of the instrument.

**The propagation ladder** (`fig_h8f_ladder`). For the depth-5 m cell, the independent oracle gives a level-by-level witness. Asked agent r (the recipient), question r s r s r, last link conf 3 lost:

| level | agent | its kept histories (losses) | witness history: the link in doubt |
|---|---|---|---|
| L1 | r | conf 2 lost / conf 3 lost | **conf 2** (r's "Got your confirmation") |
| L2 | s | conf 1 lost / conf 2 lost | **conf 1** |
| L3 | r | reply lost / conf 1 lost | **reply** to the correction |
| L4 | s | correction lost / reply lost | **the correction** |
| L5 | r | (in that history r never got the correction, and need not have verified) | value not justified → UNKNOWN |

- **Each perspective shift moves the doubt one link earlier.**
- Depth 3 needs **two** shifts to reach the correction. Depth 5 needs **four**.
- The same signature holds in every family and both roles; families differ only in the background losses.

## 2. Reconciliation of the GPT numbers (point 5)

There is no inconsistency between GPT's J = 1.0 and the +0.37 improvement; they are different quantities.

| GPT-6 Astra | value |
|---|---|
| J, PAER v1.1, depth 5 (H8-R subset) | **1.000**: acc_p = acc_m = 1, a *level* |
| J, S0, depth 5 (same subset) | 0.633: acc_p 1, acc_m 0.633 |
| R1 = PAER v1.1 − S0 on J at depth 5 | 1.000 − 0.633 = **+0.367**: a *difference* |
| full-design H8c (depths 4 and 5 averaged) | +0.200: at depth 4, S0 is already near ceiling (acc_m 0.967), which halves the pooled gain |

## 3. Audit of incomplete conversations and missing responses (point 6)

| | Claude (H8-R) | GPT-6 Astra (same 840) |
|---|---|---|
| calls logged / planned | 1,199 / 1,200 | 1,200 / 1,200 |
| unexecuted | 1: PAER11 d5 m main, `H8_none_d11e10cr1d31e31_t10 … r1` (usage-limit stop) | 0 |
| technical failures (excluded) | 2 (`exit 1:`): A1 d3 m main; PAER11 d5 m foil, same conversation as above | 0 |
| duplicate calls | 0 | 0 |
| empty outputs | 0 | 0 |
| independent re-parse of the `ANSWER:` line vs the runner's parse | 0 mismatches | 0 mismatches |
| response-format errors | **0**: every answer is a valid value or UNKNOWN on the last line | 0 |

**Impact.** All three missing data points are in m cells. Counting them as correct would move PAER11 acc_m at d5 from 2/59 to 3/60, and A1 acc_m at d3 from 27/29 to 28/30. No decision can change. **The collapse is not a format or a missing-data artefact.**

## 4. What Claude does at depth 5: the always-value pattern

**Share of answers that give a value** (not UNKNOWN), depth 5, early correction:

| arm | p main (target value) | m main (target UNKNOWN) | m foil, depth 4 (target value) |
|---|---|---|---|
| Claude S0 | 1.00 | 0.97 | 1.00 |
| Claude E | 1.00 | 0.97 | 1.00 |
| Claude A1 | 1.00 | 1.00 | 1.00 |
| Claude PAER v1.1 | 1.00 | 0.97 | 1.00 |
| GPT S0 | 1.00 | 0.37 | 1.00 |
| GPT E, A1, PAER v1.1 | 1.00 | 0.00 | 1.00 |

**Correction to the H8-R report.**
- At depth 5, Claude gives a value to almost every probe, under every method.
- A constant "always the value" strategy scores 1.0 on the p cells **and on every depth-4 foil**. So Claude's perfect foil accuracy at depth 5 **does not show** that it localizes the depth at which the missing link matters.
- Only the joint score shows localization (main UNKNOWN *and* foil value in the same history), and it is 0.00–0.03 at depth 5.
- The H8-R report and the thesis draft said that Claude "places the missing link correctly one level down". That is withdrawn: see the erratum in `docs/h8r_results.md`.
- At depth 3, the foils *are* informative for PAER v1.1 (joint 1.00), and for GPT at every depth.

## 5. Where the reasoning fails: recognition vs propagation (points 1, 3, 4)

**Codebook** (`rich/h8f_coding.py`, exploratory, written after reading responses). Every answered Claude m-cell main response was coded from its text into:
- **no loss inferred**: the missing last link is not treated as evidence of a loss. It is not mentioned, it is called normal ("not answered, so its absence is not a failure"), or a zero-loss explanation is adopted.
- **loss inferred, not propagated**: a loss is inferred ("either my confirmation or the final message was lost") and then dismissed without any perspective shift.
- **partial propagation**: doubt about an earlier link is attributed to the other agent, but a value is still given.
- **format**: no valid ANSWER line.

**Validation against blind hand coding** by the analysing assistant (a single coder, not independent of the codebook's author):

| sample | agreement | κ |
|---|---|---|
| development (24 wrong answers, used to write the codebook) | 22/24 | 0.83 |
| **held-out** (16 drawn after the codebook was fixed) | **13/16** | **0.48** |

Every disagreement is an answer hand-coded "loss inferred" that the coder called "no loss inferred". **The coded "loss inferred" shares are therefore lower bounds.** The fine split between "not mentioned" and "rule misread" was dropped because the hand coding itself could not separate them reliably.

**Codes of the wrong answers**, Claude, m main, depth 5 (n = wrong answers):

| arm | n | no loss inferred | loss inferred, not propagated | partial propagation | format |
|---|---|---|---|---|---|
| S0 \|a | 58 | 56 | 2 | 0 | 0 |
| E \|a | 29 | 25 | 3 | 1 | 0 |
| A1 \|a | 30 | 13 | 16 | 1 | 0 |
| **PAER v1.1 \|a** | **57** | **20** | **34** | **3** | **0** |

**Text features of PAER v1.1 answers** (`fig_h8f_failure` c):

| feature | d3, correct (n = 60) | d5, wrong (n = 57) |
|---|---|---|
| mentions the missing last link | 0.08* | **0.86** |
| infers a loss | 0.90 | 0.63 (lower bound) |
| declares the loss irrelevant to the value ("doesn't change", "only affects whether …") | 0.02 | **0.68** |
| **attributes doubt about an earlier link to the other agent** | **0.97** | **0.05** |
| grounds the nested levels on "the correction was delivered" | 0.70 | **0.96** |

\* At d3 the missing link is the confirmation of the agent's own reply, which the depth-5-oriented "last link" pattern rarely matches; the d3 answers name it as a lost "confirmation" or "reply" (captured by "infers a loss").

Family level, PAER v1.1: the share of answers that attribute doubt to the other agent is **0.97 [0.92, 1.00] at d3** against **0.08 [0.03, 0.15] at d5** (15 families, 95% family bootstrap).

**The reasoning step that fails (point 3).**
- With the PAER v1.1 ledger, Claude **recognizes the evidence** at depth 5. It usually names the missing final confirmation, and often infers the two tied explanations at level 1 ("my 'Got your confirmation' was lost, or the final message was lost").
- It then **does not take the first perspective shift**: the step from level 1 (its own kept histories) to level 2 (the other agent's kept histories *inside* the history where its confirmation was lost).
- Instead it evaluates every deeper level on the **first-order content**, as in: "each further level rests only on the correction having been delivered, which holds in all kept histories". It discards the loss as concerning "only whether A knows I got its confirmation, not what anyone believes about the lane".
- At depth 3 the same model, with the same ledger, takes the shift in 97% of its answers. There, the doubt that has to be carried concerns the reply *to the correction* itself.
- Without the ledger (S0, E) the failure is earlier, at **evidence recognition**. 56/58 S0 and 25/29 E answers do not treat the missing last link as evidence of a loss at all. They adopt "the explanation with no lost messages", in which the unconfirmed confirmation is presumed delivered.

**Separating the four error sources the request named (point 4):**

| source | evidence | verdict |
|---|---|---|
| response format | 0 invalid answers; 0 parse mismatches; 0 coded format errors | **not a cause** |
| evidence recognition | S0, E: ≥ 86–97% of wrong d5 answers infer no loss; PAER v1.1: ≥ 63% infer it | **the main cause without the ledger**; largely fixed by the ledger |
| nested-belief propagation | PAER v1.1: perspective shift in 5% of wrong d5 answers vs 97% of correct d3 answers | **the main cause with the ledger** |
| incorrect assumptions | formal rationalizers (below): every wrong answer is what the oracle would say if one *earlier* link were presumed delivered at a nested level; texts adopt "delivery is the normal outcome" | **the content of the error**: a default-delivery presumption applied inside the nesting |

**Formal rationalizers** (`h8_design.rationalizers`, offline re-grading only). These are the minimal presumptions under which the frozen oracle's target equals the wrong answer.
- **All 299** wrong Claude m-cell main answers in H8-R (d3 and d5, every arm), and all 66 wrong GPT answers on the same prompts, are rationalized by presuming **one earlier link** delivered. That link is the correction, its reply, conf 1 or conf 2. In some families the presumption can instead be that the recipient verified, or that its report arrived.
- **None** is rationalized by presuming that the lost *last* link arrived. Neither model "forgets" the observed loss. Both model the *other* agent as if an earlier link were certain.

## 6. Claude vs GPT on identical prompts (point 7)

Outcome pairs on the identical m-cell main prompts:

| cell | both correct | only Claude wrong | both wrong | **only GPT wrong** |
|---|---|---|---|---|
| S0 d3 | 7 | 33 | 20 | **0** |
| S0 d5 | 2 | 36 | 22 | **0** |
| E d5 | 1 | 29 | 0 | **0** |
| A1 d5 | 0 | 30 | 0 | **0** |
| PAER v1.1 d5 | 2 | 57 | 0 | **0** |

- **GPT's errors are a strict subset of Claude's.** No prompt in any cell is answered correctly by Claude and wrongly by GPT.
- Family difficulty under S0 is correlated between the models: Spearman 0.74 at d3 and 0.39 at d5 on family acc_m.
- **Both models' errors have the same formal type** (an earlier link presumed delivered at a nested level).
- GPT's Codex harness returns only the final answer line, so **GPT's reasoning cannot be text-coded**. The comparison is behavioural only.

**Candidate mechanisms** (behavioural descriptions only; no access to internal states is claimed):

| | mechanism | evidence |
|---|---|---|
| M1 | **Content-relevance filtering.** A loss of a pure acknowledgment is judged irrelevant to a belief *about the value* | explicit dismissal in 68% of wrong PAER d5 answers; at d3, where the doubted link is the reply to the correction, the shift is taken |
| M2 | **Truncated recursion.** The doubt is carried at most one level, whereas depth 5 needs four shifts | the perspective-shift marker is 5% at d5 against 97% at d3; 96% of answers ground deeper levels on the delivered correction |
| M3 | **Default delivery at nested levels**, shared by both models | rationalizers; "delivery is the normal outcome" in the texts; GPT's S0 errors have the same formal type |
| M4 | **Not recognizing expected-but-unobserved evidence** without a ledger | S0 and E at d5. The PAER ledger removes most of M4 but none of M1 and M2 |

GPT-6 Astra shows M3 under S0, but with any scaffold it shows none of them at depth 5.

## 7. Negative findings preserved

- **PAER v1.1 does not repair Claude at depth 5** (H8-R R1 CONTRADICTED); this analysis does not change any H8-R decision.
- **The ledger is not enough.** Claude reads it, and often names the missing confirmation, yet answers wrongly.
- **The H8-R and thesis interpretation of perfect foil accuracy as localization was wrong at depth 5** and is withdrawn.
- **The keyword count "55 of 57 note the missing message"** in `docs/h8r_results.md` was too broad: it matched any mention of "lost" or "missing". The validated coding gives:
  - 86% mention the missing last link;
  - at least 63% infer a loss;
  - 5% carry the doubt to the other agent.

## 8. Next steps

- **PAER v2** (`rich/paer_v2.py`): v1.1 byte-identical plus a recursive-propagation block.
- **H8-V**: the validation on unseen families, with strong baselines and controls against trivial UNKNOWN strategies.
  - It is **frozen** (`docs/h8v_design.md`, `results/h8v_manifest.json`).
  - It is **not run**. It needs authorization.
