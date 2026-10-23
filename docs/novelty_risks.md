# Novelty and Risk Assessment

Per the research brief, we do **not** presume the phenomenon exists or that our
approach is novel. This document records the honest case for and against novelty
and the main scientific risks.

## 1. Are our terms original? (No — and we don't claim so)

- **"Hysteresis" for belief/memory** is *already used* in the multi-agent-LLM
  literature: Feng Chen (Preprints 202511.1370, §4.2 p.8) explicitly frames
  institutional memory as "engineered hysteresis" and proposes "energy barriers"
  against unjustified conclusion-flipping (§8 p.16). He et al.
  (arXiv:2605.19915, §2.4) empirically observe persistence/consolidation after
  intervention withdrawal. **We must cite these as prior use of the framing.**
- **Belief revision, provenance, non-commutativity** are mature in the
  DEL/KR/belief-base literature (Lorini et al. KR 2022; AGM). We claim no
  originality for the concepts.
- **Public lies / false-announcement recovery** is a named topic ("Public
  Announcements, Public Lies and Recoveries" — UNAVAILABLE locally). This is a
  **novelty risk we have not yet cleared**: obtain and compare before claiming
  the recovery formalism is new.

## 2. Where the defensible contribution sits

The gap left open by the six available papers (see `literature_matrix.md`):
a **formal + empirical treatment of higher-order belief recovery after
misinformation retraction/correction in a doxastic (K45, non-factive) two-agent
setting**, that (a) distinguishes *justified* higher-order lag from *unjustified*
hysteresis via an oracle, (b) makes update-order (non-)commutativity a *measured*
quantity grounded in formal equivalence, and (c) exposes a provenance-aware
repair interface.

- MindGames (S5, factive) **cannot express** hysteresis.
- Lorini et al. (K45) model **expansion only and prove it commutes** — the
  revision/retraction/order-sensitive regime is their explicit future work.
- SynchToM/LaBToM are Bayesian/monotone, ≤ 2nd order, no retraction; SynchToM's
  "belief bottleneck" is suggestive but not a formal recovery model.

So the *combination* is plausibly novel; **no single ingredient is**.

## 3. Primary scientific risks

| risk | description | mitigation |
|---|---|---|
| **R-phenomenon** | The effect may not exist: LLMs might recover higher-order beliefs fine, or fail even first-order. | Falsifiable design: matched C0 control; oracle defines the justified target; report null results. |
| **R-construct** | Elicited self-reports ≠ latent beliefs; prompt wording may drive answers. | Probe via copied/independent branches; HopToM-style depth validation; paraphrase robustness (Phase 4); never equate report with latent state. |
| **R-shortcut** | Models may exploit surface cues or "syntactic" belief depth rather than reasoning. | Shortcut filtering (MindGames-style); control items where surface form and correct answer dissociate; validate effective depth. |
| **R-oracle-adequacy** | The oracle's semantics (ranked revision, local retraction R2) may not match every intuition of "justified". | Semantics fully documented and hand-verified; restrictions R1–R4 stated; alternative revision policies are swappable and should be ablated. |
| **R-novelty** | Prior "lies and recoveries" / entrenchment work may pre-empt the formalism. | Obtain UNAVAILABLE references; direct comparison before any novelty claim. |
| **R-stat** | Higher-order metrics are noisy; LLM runs are stochastic. | Repeated seeds; paired tests; CIs; hierarchical models over scenario/model (planned). |
| **R-ecological** | Folder-style scenarios may be too artificial. | Phase 4 linguistic/structural diversification; but keep oracle-gradable structure. |

## 4. Explicit "do-not-claim" list

- Do not claim the phenomenon is established (H1–H5 are untested).
- Do not claim novelty of hysteresis/provenance/revision as concepts.
- Do not present any mock-agent or simulated number as a real-LLM finding.
- Do not describe code execution as scientific validation.
