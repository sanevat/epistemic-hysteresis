# Literature Matrix

All six primary references were read from the PDFs in
`C:\Users\User\Desktop\diplomska\related_work\` (the project's `papers/` corpus;
not copied into the repo to avoid redistributing copyrighted PDFs — see
`papers/README.md`). Page numbers are PDF page indices and match the printed
page numbers unless noted. Claims not supported by the text are marked
"not stated". Papers listed in the prompt's "closely related" set that are **not
present** in the local corpus are marked **UNAVAILABLE** and were not summarized
from memory.

Source → prompt reference mapping (confirmed from the PDFs):
| file | paper |
|---|---|
| `2023.findings-emnlp.303.pdf` | MindGames (ref 1) |
| `2602.13832v1.pdf` | Beyond Words / SynchToM (ref 2) |
| `2605.19915v1.pdf` | LLM Agents Make Collective Belief Dynamics Programmable (ref 3) |
| `kr2022-0024-lorini-et-al.pdf` | Epistemic Actions, Lorini et al. (ref 4) |
| `preprints202511.1370.v1.pdf` | Multi-Agent LLM Systems (ref 5) |
| `tacl_a_00752.pdf` | Language-augmented Bayesian ToM / LaBToM (ref 6) |

---

## 1. MindGames — Sileo & Lernould, Findings of EMNLP 2023 (pp. 4570–4577)

- **Problem.** Existing ToM tests for LLMs are simplistic/templated and risk data
  leakage; generate controlled, leakage-free higher-order belief problems (p.1).
- **Methodology.** Procedurally generate Dynamic Epistemic Logic problems
  (agents, predicates, an N×N observability matrix, sequential public
  announcements, a hypothesis), verbalize to NLI `(premise, hypothesis, label)`,
  verify labels with the **SMCDEL** model checker (§3, pp.2–3).
- **Formal assumptions.** DEL with **public announcements over S5** (knowledge =
  truth) (p.3, col.2). Announcements are public and truthful; **no belief
  revision, no lying/misinformation**; contradictory premises are *discarded*
  (p.3 fn.4). Order/repetition of announcements can matter (p.2).
- **Experimental design.** N ∈ {2,3,4} agents, epistemic depth **K = 2**;
  shortcut filtering with a small DeBERTa; **400 balanced test cases per setup**;
  evaluated Pythia (70M–6.9B) and GPT-3 (ada–davinci), qualitatively GPT-3.5/4
  (§4, pp.3–4).
- **Main findings.** Scaling does not reliably beat chance; GPT-3.5 60% / GPT-4
  70% on 20 sampled problems; most errors confuse "know whether" vs "know that";
  human accuracy 94% (pp.3–4).
- **Limitations.** English-only, rigid templates, depth capped at K=2, S5-only,
  no belief/false-belief-via-revision, no private announcements (§6, pp.4–5).
- **Future work.** More agents/depth; fine-tuning; other languages; richer
  prompting (§§4.4,6).
- **Overlap.** Procedurally generated, model-checker-verified higher-order belief
  NLI; verbalization pipeline; sequential-update ordering.
- **Distinct opportunity for us.** No false information, retraction, correction,
  recovery, or doxastic belief. We extend the generate-and-verify methodology to
  a **K45 belief + revision/retraction** setting and measure recovery/hysteresis.

## 2. Beyond Words / SynchToM — Ruan, Wang et al., Tsinghua, arXiv:2602.13832v1 (14 Feb 2026)

- **Problem.** LLM agents miss a user's true needs when intent is imprecise;
  formalize and evaluate ToM by its *utility* in resolving an **epistemic
  divergence** between subjective user belief and true state (Abstract, pp.1–2).
- **Methodology.** Bayesian ToM over a POMDP; benchmark via generate-and-validate;
  improve with GRPO RL and a training-free multi-agent collaboration (§§3,5).
- **Formal assumptions.** True latent state `s*`; user state `Ψ=⟨g,b⟩` with a
  belief distribution `b` that may diverge (`KL(b‖δ_{s*})>ε`, Def. 3.1 p.3);
  agent infers `b̂` by Bayesian posterior over trajectories (Eqs. 3–4 p.3).
  **Second-order** (agent about user); no nested multi-agent chains.
- **Experimental design.** 390 ten-turn instances across Preference/SWE/Culture/
  Education; LLM-as-judge on Belief/Profile/Solution; 11 models (GPT-5,
  Gemini-3-Pro, Claude Sonnet 4.5, …) (§4, Tables 1–3).
- **Main findings.** Scores rise with revealed turns; proprietary models don't
  always lead; the **Belief score is the "stubborn" bottleneck**, lagging
  Solution — internal belief resists overwriting (§4.3, p.6); ground-truth belief
  injection boosts solutions, random shuffling degrades them (Fig. 3, p.7).
- **Limitations.** Synthetic, LLM-generated-and-LLM-judged data (possible
  circularity); ~second-order only; 10-turn cap (p.4). Future work: not stated
  as a section.
- **Overlap.** Belief–world divergence, correction of a wrong belief, stepwise
  recovery dynamics; the "belief bottleneck" is an epistemic-hysteresis-like
  observation.
- **Distinct opportunity.** One-directional (agent infers *human* belief), no
  two-symmetric-LLM higher-order beliefs, **no assert-then-retract / update-order
  manipulation**, single static `s*`. We add formal higher-order recovery,
  controlled non-commutativity, and provenance-aware repair.

## 3. LLM Agents Make Collective Belief Dynamics Programmable — He, Shen et al., arXiv:2605.19915v1 (20 May 2026, position paper)

- **Problem.** LLM agents make population-scale belief control "programmable";
  names the problem of programmable collective belief control (§1).
- **Methodology.** Position paper + proof-of-concept multi-round discussion
  simulations; stance auto-labeled Favor/Against/Not-Inferrable; 3-layer agenda.
- **Formal assumptions.** Belief = discrete stance + "stance entropy"
  (persuadability); stance-transition matrices; DeGroot/Friedkin–Johnsen lineage;
  **first-order population distributions only**; higher-order only proposed as
  future game-theoretic work (§4.1 p.7).
- **Experimental design.** SPINOS Reddit data; 4 topics, T=50 rounds, 200
  human-like + 80 AI agents; parameter sweeps (§§2.3–2.4).
- **Main findings.** Coordinated agents shift stance +12.5%–33.2%; **persistence
  after withdrawal** — removing agents at t=30 leaves a self-sustaining ≈+5.5%
  shift ("consolidation threshold", §2.4 p.4). This is an empirical instance of
  path-dependent, non-reverting belief.
- **Limitations.** Illustrative, 4 topics, 3 discrete stances, first-order,
  no formal epistemic model.
- **Overlap.** "Persistence / consolidation" ≈ **epistemic hysteresis** at the
  population level; the "attribution problem" ≈ provenance.
- **Distinct opportunity.** No higher-order/common-belief formalism, no
  non-commutativity, no provenance repair. We formalize hysteresis in a two-agent
  higher-order setting and characterize the recovery boundary.

## 4. Epistemic Actions — Lorini, Perrotin & Schwarzentruber, KR 2022 (pp. 236–246, DOI 10.24963/kr.2022/24)

- **Problem.** Relate syntactic **belief bases** (compact; explicit vs implicit
  belief, no logical omniscience) to **DEL action models** (general, not
  compact); which dynamics do both capture? (Abstract, §1).
- **Methodology.** Pure logic: faithful translations both ways, proofs
  (Theorems 1–5), tree-model descriptions up to bisimulation. **No experiments.**
- **Formal assumptions.** Belief base `B_i ⊆ L_0`; explicit belief = membership;
  implicit = closure (§2). Introspective variant is **K45** (§5 p.7) → **false
  beliefs are representable**. Core translatable class = **"ruby action models"**
  = concurrent *private* expansion (§4.2 p.6). Operation is **expansion only**;
  ruby updates **commute** (p.9). Belief *revision* flagged as future work.
- **Main findings.** Belief-base private expansion ⇔ ruby action models
  (Theorems 1–2); re-established for K45 with fresh propositions (Theorems 3–5).
- **Limitations/future work.** Boolean-only ruby formulas; multi-agent belief
  *revision* and public/semi-private announcement left open (§7 p.10).
- **Overlap.** The right **doxastic (K45), higher-order, private-update**
  substrate; belief-base-as-provenance idea; action-model machinery for
  correction events.
- **Distinct opportunity.** They give **expansion only and prove it commutes** —
  **revision/contraction/retraction with order-sensitivity and recovery is
  exactly what they do not model.** Our ranked revision + retraction occupies
  that complement. (We borrow the K45 + provenance-like-base intuition.)

## 5. Multi-Agent LLM Systems — Feng Chen, Preprints.org 202511.1370.v1 (18 Nov 2025, concept paper, not peer-reviewed)

- **Problem.** Argues the frontier is "societies of models" and "collective
  scaling laws" over population/organization/institution (Abstract, §2).
- **Methodology.** Perspective paper; analogy to interfacial physics; synthesis
  of multi-agent-LLM literature. **No experiments.**
- **Formal assumptions.** No formal epistemic model. Beliefs informal;
  hidden-profile paradigm for distributed info; failure modes (herding,
  overconfident consensus).
- **Key claims.** Explicitly invokes **"hysteresis"**: interfaces/institutional
  memory "encode a memory of past conditions" and "do not reset between tasks"
  (§4.2 p.8); proposes "energy barriers" to stop agents "flipping conclusions
  without sufficient new evidence" (§8 p.16); cites HiddenBench collective-failure
  findings (§5.1).
- **Overlap.** Names the vocabulary ("hysteresis", "energy barriers",
  path-dependence) and asks for memory-revision/retraction policies and
  provenance ("tamper-evident logs").
- **Distinct opportunity.** Pure metaphor, zero formalization or measurement — we
  provide the **formal model + measurement** it calls for. Strong framing citation.

## 6. LaBToM — Ying, Zhi-Xuan et al., TACL 2025, vol. 13, pp. 613–637

- **Problem.** Model how people evaluate natural-language claims about others'
  beliefs/knowledge, including false beliefs, grounded in behavior (Abstract).
- **Methodology.** Epistemic Language of Thought (ELoT) + Bayesian ToM; parse NL
  to ELoT via grammar-constrained SMC decoding of an LLM; evaluate formulas
  against inverted-planning belief inferences (§3, Fig. 1).
- **Formal assumptions.** POMDP generative model (Eqs. 2–8 p.617); belief = prob.
  weighted state hypotheses; **belief update = Bayesian filtering** (§3.2.1) —
  monotone, so it cannot represent residual influence of retracted info;
  graded/threshold epistemic operators (Table 1). Primarily first/second order;
  **no agent-about-agent nesting, no retraction/correction**.
- **Experimental design.** Doors-Keys-Gems gridworld, 20 scenarios; 464 human
  epistemic sentences; LaBToM vs ablations, GPT-4o, Gemini 1.5 Pro (§4).
- **Main findings.** ELoT parsing 0.91 equivalence accuracy; LaBToM r=0.76 with
  humans vs GPT-4o r=0.52; beliefs about *past/initial* states are harder
  (Tables 3,5,6).
- **Limitations/future work.** No justification modeling; doesn't scale to large
  belief spaces; interpretation not production (§6). Future: generate NL from
  beliefs; occurrent-belief scaling.
- **Overlap.** Principled belief representation + native false-belief handling;
  past-vs-current belief difficulty relates to recovery.
- **Distinct opportunity.** Single-agent-observed, interpretation-only, **monotone
  filtering** (cannot model hysteresis), no higher-order agent-about-agent, no
  retraction. We add two interacting agents, non-monotone revision, and repair.

---

## Closely-related works requested but NOT in the local corpus (UNAVAILABLE)

The prompt also lists these; **no PDF for them exists in `related_work/`**, so
they are not summarized here to avoid fabrication. They should be retrieved and
added before submission:

- **DToM-Track** — UNAVAILABLE.
- **HopToM** — UNAVAILABLE. (Only cited indirectly: we adopt its *motivation* —
  validating effective reasoning depth against syntactic belief-depth shortcuts —
  in `docs/experimental_design.md`.)
- **DEL-ToM** — UNAVAILABLE.
- **"Belief entrenchment in multi-agent reasoning"** — UNAVAILABLE.
- **"Reset Is Not Recovery"** — UNAVAILABLE.
- **"Public Announcements, Public Lies and Recoveries"** — UNAVAILABLE. (Directly
  relevant to false-announcement semantics; obtain before finalizing §1 of the
  formal model's related work.)

## Cross-cutting synthesis

Across the six available papers, **none** formalizes *all* of: higher-order
belief, misinformation **retraction/correction**, **recovery (hysteresis)**,
**update-order non-commutativity**, and **provenance-aware repair**, in a
**doxastic two-agent** setting. MindGames is S5 (cannot express hysteresis);
Lorini et al. is K45 but **expansion-only and commuting**; SynchToM and LaBToM
are Bayesian/monotone and ≤ second-order with no retraction; refs 3 and 5 observe
hysteresis-like persistence but only at population scale / as metaphor with no
formal higher-order model. See `docs/novelty_risks.md` for the honest risk
assessment of this gap.
