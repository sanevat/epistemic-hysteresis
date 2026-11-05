# PAER — Provenance-Aware Epistemic Repair (method, v1.0)

- **Code:** `rich/paer.py`.
- **Tests:** `tests/test_h5.py`.
- **Evaluation:** `docs/h5_experiment_protocol.md`, `docs/h5_preregistration.md`.

## Target failure (from H4, `docs/h3_h4_results.md`)
All 109 H4 errors were over-attribution in broken acknowledgment chains.
- **Delivery acknowledgment** (depth 2): J_D = 0.83.
- **Mutual-acknowledgment confirmation** (depth 3): J_M = 0.157. The model still
  attributed the corrected value 84% of the time when the confirmation was
  missing.

**The model's own explanation:** *"a missing reply isn't evidence of anything
unusual, because I have no observation of a reply at all"*, and *"under the
fewest-failures explanation, no message was lost."*

**The failure:** the model neglects **negative evidence**, the absence of an
acknowledgment the rules make expected.

## Information constraint (hard)
PAER is a **prompting method for the evaluated agent itself.** Its only inputs
are:
1. **The public protocol rules already stated in every prompt:** correction kind,
   report kind and acknowledgment regime.
2. **The agent's own local observations** (the list it is shown).

**It never reads:**
- the actual hidden run;
- the other agent's observations;
- any oracle target, certificate, slot class or condition label;
- any other experimental state.

**Verified by tests:**
- the code contains no access to the system, runs or hidden variables;
- rendering works with the system builder patched to raise;
- for every run in the asked agent's information cell, rebuilding the item with
  that run as the actual run gives a byte-identical prompt. PAER prompts are a
  function of the agent's information state.

The preflight isolation audit also finds none of the other agent's observations
in any of the 984 prompts.

## Architecture
Each method adds one block between the observations and the question. Header,
rules, observations, question and answer line are byte-identical to the frozen
prompt (S0).

| component | what it does | derived from |
|---|---|---|
| **L — provenance ledger** | lists every content message the agent sent or received: sender → recipient, quoted content, and type (claim / correction stating a value / bare retraction / verification report / verification flag) | own observations |
| **F — delivery flags** | per entry: whether the rules make a reply or confirmation **expected**, and whether the agent **observed** it. Expected but unobserved is flagged explicitly ("EXPECTED BUT NOT OBSERVED"). When an observed reply proves delivery, it says so. | public rules + own observations |
| **H — alternative histories** | enumerate the communication histories consistent with the observations that have the fewest unusual failures. A lost message and a lost reply are equally unusual. **A missing expected acknowledgment means some failure occurred.** | rules (instruction only) |
| **N — nested attribution + UNKNOWN rule** | outside-in: in each kept history, use each named agent's own observations and its own fewest-failure explanations for the next level. A value is given only if it holds in every kept history at every level, otherwise UNKNOWN. | instruction only |

**How the requested tracking items map onto these components**

| tracking item | component(s) |
|---|---|
| sources and recipients | L |
| delivery uncertainty | F |
| acknowledgment and confirmation chains | F |
| retractions and corrections | L (types) |
| alternative communication histories | H |
| evidence for nested attribution | N |
| when UNKNOWN is required | N |

**PAER never states another agent's state or the answer.** Computing that is
left to the model. The flags state only facts about the agent's own observation
record under the public rules.

## Comparison methods (same model, same frozen prompt)

| method | block | extra prompt (chars / ≈ tokens vs S0) |
|---|---|---|
| **S0** standard prompting | none (byte-identical to H4) | 0 |
| **U** explicit uncertainty reminder | "messages and replies can be lost … consider whether the agent actually received … answer UNKNOWN when no single value is justified" | +208 / ≈ 52 |
| **C** structured-reasoning checklist | generic 5-step checklist (observations; what each agent saw; what might have gone wrong; check each level; value only if justified) | +422 / ≈ 106 |
| **PAER** | L + F + H + N | +1260 / ≈ 315 |
| **A1** PAER − ledger | H + N plus "first list every message, its sender … and whether a reply is expected" (self-bookkeeping) | +1304 / ≈ 326 (length control for the ledger) |
| **A2** PAER − histories | L + F + N | +951 / ≈ 238 |
| **A3** PAER − flags | L + H + N, ledger without expected/observed annotations | +1193 / ≈ 298 |
| **A4** ledger only | L + F, no reasoning instructions | +603 / ≈ 151 |

**Non-LLM references,** computed on the same slots (`results/h5_manifest.json`):
- **Oracle (upper bound):** J_D / J_M / J_K = 1 / 1 / 1.
- **Acknowledgment-aware shallow heuristic** `recursive_pessimistic`: 1 / 0 / 0.
- **Content-delivery presumer:** 0 / 0 / 1.
- **Credulous oracle, egocentric collapse, world_truth:** 0 / 0 / 0.

## What the ablations identify
| contrast | a positive PAER − A_k means |
|---|---|
| A1 | the deterministic ledger adds beyond asking the model to do its own bookkeeping, at equal length |
| A2 | explicit history enumeration matters |
| A3 | the negative-evidence flags are the active ingredient |
| A4 | the reasoning instructions add beyond making the evidence visible |

## Version and revision rule
- **v1.0** is frozen at the preparation commit. It was designed a priori from the
  H4 mechanism, with no model calls.
- **At most one revision (v1.1)** is allowed, using **development-family data
  only**, under the pre-registered rule.

### Stage A outcome (2026-11-05): v1.0 is FINAL — no revision
Stage A (development, 6 families, 288 subscription calls) was run and analysed
(`docs/h5_stageA_findings.md`, `results/h5_dev_analysis.json`,
`results/h5_dev_stageA_decision.json`). **No pre-registered revision condition
fired:** 0% invalid responses; 0 ledger-wording misreadings in 96 PAER outputs;
PAER J_M 0.958 ≫ max(U, C) 0.208. Under the fixed rule a revision is permitted
only if a condition holds, so **PAER v1.0 is the final, frozen specification and
carries into Stage B unchanged.** On dev it repaired the H4 depth-3
over-attribution (J_M 0.167 → 0.958; missing-confirmation over-attribution
83% → 4%) with no guardrail regression; the two simple baselines did not (U +0.04
n.s., C −0.08 n.s.). One residual failure remains (≈ 4% depth-3 over-attribution
on Mm: the ledger is read correctly but the final nested-UNKNOWN step is
under-applied) — a known residual, not a wording defect, carried into Stage B.
