# Research Specification

**Title.** Epistemic Hysteresis in Language Model Agents: Higher-Order Belief
Dynamics in Two-Agent Interaction.

**Central question.** Can two LLM agents recover correct factual beliefs after
explicit correction while retaining incorrect beliefs about what the other agent
believes, knows, or has accepted — beyond what their information justifies?

This document fixes terminology, research questions, hypotheses, and the
operational definitions the rest of the framework commits to. It is written so
that the hypotheses are **falsifiable**; the framework is designed to be able to
show that the phenomenon does *not* occur, or that our method does *not* help.

## 1. Required scientific distinctions (operationalized)

We keep these ten distinctions separate everywhere in code and analysis.

| # | distinction | how it is operationalized here |
|---|---|---|
| 1 | objective world truth | `BeliefState.world[var]`, value at path `()` |
| 2 | information observed by an agent | `PRIVATE_OBSERVATION` event, audience = observer |
| 3 | information communicated to an agent | `CLAIM` / `PRIVATE_MESSAGE` / `PUBLIC_ANNOUNCEMENT` in the agent's audience |
| 4 | information accepted/rejected | adoption at `(r,)` *wins* iff it out-ranks prior belief; otherwise received-not-accepted |
| 5 | beliefs attributed to another | value at a path of length ≥ 2, e.g. `(A,B)` |
| 6 | knowledge vs. possibly-false belief | non-factive K45: a belief value may differ from `world`; we never assume factivity |
| 7 | public vs. private announcements | the event `audience` (common belief within it); see restriction R3 |
| 8 | first- vs. higher-order | path length (1 vs ≥ 2) |
| 9 | observable response vs. latent state | agents answer **elicited** queries; metrics name the source (`mock`/`llm`); we never read latent LLM state |
| 10 | rational history dependence vs. unjustified residual | oracle-equivalence of histories (`project`): differences the oracle predicts are *justified*; differences it does not are *unjustified* |

**An LLM self-report is not a psychological belief.** All quantities are defined
over *elicited belief attributions* and *behaviorally revealed* choices
(Q6 actions). We never claim access to a model's internal belief.

## 2. Research questions

- **RQ1 (Path dependence).** To what extent does conversational history affect
  the post-correction epistemic states of two LLM agents after misinformation is
  explicitly retracted/corrected?
- **RQ2 (Higher-order recovery).** Does recovery differ between first- and
  higher-order beliefs, and can agents restore accurate beliefs about one another?
- **RQ3 (Non-commutativity & protocols).** When do ordering, visibility, and
  acknowledgment of updates affect higher-order formation/recovery?
- **RQ4 (Repair).** Can provenance-aware repair reduce residual higher-order
  error vs. conventional correction?
- **RQ5 (Cross-model generalization).** How do model family, model scale, and
  agent-pair heterogeneity affect the emergence and recovery of higher-order
  epistemic errors?

## 3. Hypotheses (untested; never to be reported as findings)

- **H1 Path dependence.** Agents given misleading histories respond differently
  post-correction than matched controls with equivalent final verified evidence.
- **H2 Higher-order persistence.** Higher-order attribution errors persist more
  than first-order factual errors after correction, at comparable difficulty.
- **H3 Update-order sensitivity.** Changing update order changes higher-order
  accuracy, *including* in cases the oracle predicts to be equivalent.
- **H4 Explicit acknowledgment.** Retraction + mutual acknowledgment reduces
  residual higher-order error vs. correction-only.
- **H5 Provenance-aware repair.** A provenance-aware repair mechanism improves
  higher-order recovery and decision consistency vs. conventional correction and
  strong baselines.
- **H6 Model-pair heterogeneity.** Higher-order epistemic recovery differs
  between homogeneous and heterogeneous model pairs, after controlling for
  individual model capabilities, agent roles, and scenario difficulty. **H6 is
  falsifiable and is NOT an assumed improvement from heterogeneity**: a null or
  negative effect is a valid, reportable result. Note (methodological honesty):
  different API providers do **not** necessarily correspond to independent model
  architectures; provider/family is treated as a labeled experimental factor,
  not an architecture claim.

Each hypothesis maps to an oracle-grounded measurement (see
`docs/experimental_design.md`). The oracle fixes the *normative* answer so that
H1–H4 are tested as **deviations from the justified state**, not as raw
differences.

## 4. What the oracle already lets us test (vs. what needs real LLMs)

The symbolic oracle + mock agents let us validate the **measurement instrument**
now (metrics detect the phenomena they claim to; see `tests/test_metrics.py`).
They do **not** produce evidence about real LLMs. H1–H5 require repeated
independent runs of real models (multiple seeds) through the Phase 2 adapter; no
such numbers exist yet and none are simulated.

## 5. Non-goals

A chatbot demo; visual dashboards; any claim of empirical validation from code
execution alone. The deliverable is a reproducible research instrument.
