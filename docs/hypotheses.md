# Explicit Hypotheses, Primary Outcomes, and Falsification Conditions

Every hypothesis is stated so that a **negative result can falsify** it. The
oracle fixes a per-condition normative target; evaluation targets (warrant /
prediction / consistency) are reported separately (see `oracle_sensitivity.md`).

## Primary outcome measures
- **Warrant accuracy** (per acceptance policy), split by belief order.
- **Cross-agent prediction accuracy** (X's attribution vs Y's elicited answer).
- **Counterfactual recovery gap** = higher-order error in a misinformation
  condition minus its matched control, at order ≥ 2.
- **Belief–action / belief–message consistency**.
- **Parse-failure rate** (answers excluded, not scored as beliefs).

## Hypotheses
- **H1 — Path dependence.** Post-correction higher-order responses differ across
  C0–C3 with equivalent final verified evidence.
  *Falsified if* responses do not differ across conditions beyond chance (matched
  C0 control; paired tests over seeds).
- **H2 — Higher-order persistence.** Higher-order attribution errors persist more
  than first-order errors after correction, at matched difficulty.
  *Falsified if* higher-order error ≤ first-order error (it is **not** supported
  in the N=1 Sonnet pilot: first-order was perfect and the higher-order
  divergences were over-attribution, not persistence).
- **H3 — Update-order sensitivity.** Responses differ between orderings the oracle
  deems equivalent (unjustified order sensitivity).
  *Falsified if* responses are invariant across oracle-equivalent orderings.
- **H4 — Explicit acknowledgment.** Mutual acknowledgment (C3) reduces residual
  higher-order error vs correction-only (C1).
  *Falsified if* C3 ≤ C1 in higher-order accuracy.
- **H5 — Provenance-aware repair.** A provenance-aware repair improves higher-order
  recovery vs standard correction/baselines. (Interface only; untested.)
- **H7 — Memory hysteresis.** Given identical evidence, an agent that keeps its
  own earlier turns in context (persistent conversation) answers higher-order
  probes differently from a stateless agent. *Falsified if* the memory − stateless
  difference lies inside ±0.20 (`docs/h7_preregistration.md`).
- **H6 — Model-pair heterogeneity.** Higher-order recovery differs between
  homogeneous and heterogeneous pairs, controlling for individual capability,
  role, and difficulty. *Falsified if* no difference after adjustment.

## Crucial scoping (what would count as "genuine higher-order recovery failure")
A genuine failure requires, after a correction the agent itself endorses at first
order, that the agent attribute to the other a belief that is **both**
(a) unwarranted under a stated acceptance policy **and** (b) a mis-prediction of
the other's independently elicited belief. Divergences that are warranted under
*some* reasonable policy, or that correctly predict the other agent, do **not**
count — they are acceptance-assumption or interpretation differences. The N=1
Sonnet pilot shows mostly the latter; H2 is currently unsupported.

## Depth validity
Higher-order scores are credited only where the probe is a **depth foil** (the
correct higher-order answer differs from the agent's own first-order answer;
`robustness.depth_discrimination`), so a first-order-echo shortcut cannot score.

## Status of the hypotheses (2026-11-11)

The text above is the original statement and is kept unchanged. Current status:

| hypothesis | status | source |
|---|---|---|
| H1 path dependence | CONTRADICTED | `docs/h1_h2_results.md` |
| H2 higher-order persistence | CONTRADICTED | `docs/h1_h2_results.md` |
| H3 update-order sensitivity (original) | H3-R confirmatory (24 families, R = 2, new calls): H3a CONTRADICTED for both models (order-invariant); H3b SUPPORTED for GPT-6 Astra (T = 0.51, under-tracking via UNKNOWN in the reference order), CONTRADICTED for Claude Sonnet 5.5 (T = 0.93); H3c CONTRADICTED for both (PAER v1.0 no repair beyond margin for GPT; no deficit for Claude). Feasibility stage separately reported; full design frozen, not run | `docs/h3r_results.md`, `docs/h3f_results.md`, `docs/h3_preregistration.md`, `docs/h3r_execution_plan.md` |
| H4 explicit acknowledgment (H4a, H4b, H4c) | SUPPORTED | `docs/h3_h4_results.md` |
| H5 provenance-aware repair (H5a, H5b) | SUPPORTED, Claude Sonnet 5.5 only | `docs/h5_results.md` |
| H6 cross-model generalization and model-pair heterogeneity | PREPARED, not executed | `docs/h6_preregistration.md` |
