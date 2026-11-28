# H6 — Cross-Model Generalization of PAER — Pre-Registration

Fixed before any H6 observation. No model has been called for H6.
- Method under test: PAER v1.0, frozen (`docs/h5_paer_method.md`, `rich/paer.py`,
  unchanged since `7012d1f`).
- Protocol, access, budget and risks: `docs/h6_experiment_protocol.md`.
- Design code: `rich/h6_design.py`, `rich/h6_methods.py`, `rich/live.py`.
- Analysis code: `rich/h6_analysis.py`. Power: `rich/h6_power.py`.
- Frozen artifacts: `configs/h6_families.json`, `configs/h6_single_schedule.json`,
  `configs/h6_live_design.json`, `configs/h6_models.json`,
  `results/h6_manifest.json`, `results/h6_power.json`.

## Earlier findings (preserved unchanged)

| hypothesis | status | source |
|---|---|---|
| H1 path dependence (correction timing) | CONTRADICTED | `docs/h1_h2_results.md` |
| H2 higher-order persistence | CONTRADICTED | `docs/h1_h2_results.md` |
| H3 update-order noncommutativity (original) | **UNTESTED** | — |
| Protocol Invariance (not H3) | holds | `docs/h3_h4_results.md` |
| H4a, H4b, H4c evidence-tracking under acknowledgment | SUPPORTED | `docs/h3_h4_results.md` |
| H5a PAER vs standard prompting | SUPPORTED (+0.844, CI [0.729, 0.948]) | `docs/h5_results.md` |
| H5b PAER vs reminder and checklist | SUPPORTED | `docs/h5_results.md` |

All of the above were obtained on **one model** (Claude Sonnet 5.5, Claude Code
headless). H6 does not re-open any of them, and nothing in H6 addresses the
original H3.

## Two separate questions

H6 is split into two parts that answer different questions and are never pooled.

- **Part I — single-model epistemic reasoning.** One model answers stateless
  probes about a history scripted by the oracle. No model talks to another. This
  is the H4/H5 paradigm, repeated on other models and on new families. It asks
  whether the depth-3 deficit and its repair by PAER generalize across models.
- **Part II — genuine two-agent interaction.** Two models run the repair
  protocol with each other: every protocol act is produced by a model, and each
  agent's attribution is about a partner that actually exists. Homogeneous pairs
  (the same model on both sides) and heterogeneous pairs are compared. This is
  the hypothesis listed as H6 in `docs/hypotheses.md` (model-pair heterogeneity).

## Families (both parts)

The protocol has 30 formal structures (report variant × background run). The 18
with a certified slot of every class were all used by H4/H5. Six more have a
certified depth-3 licM slot but no licD/invR slot; they were excluded from H4 and
have never been rendered or run. The other six cannot carry the principal
contrast.

H6 uses **24 families** (seed 20261112, `rich/h6_design.generate`):

| block | families | what is new | cells |
|---|---|---|---|
| `new_structure` | 6 | the structure itself, and the surface | licM |
| `new_surface` | 18 | the surface | licM, licD, invR |

- **Surface:** every family gets one of four new vocabularies (t3–t6: new
  variable name, new values, new positions of the true and the misread value) and
  a layout never used in H4/H5 (b: delayed correction, r: recency). Each of the 8
  combinations is used by exactly 3 families.
- **Unseen:** 0 of the 1,152 unique H6 prompts are byte-identical to an H4/H5
  prompt. For the non-Claude models every prompt, structure and template is new.
- **Certification:** slot classes are re-derived on each family's own surface and
  must equal those of the reference surface. All 1,152 prompts carry a verified
  lower-depth indistinguishability certificate (768 surface-matched).
- **Shallow baselines:** every listed shallow strategy has J_M = 0 on the H6 licM
  slots; the oracle has 1.
- **Stated limit:** the 18 `new_surface` families reuse formal structures that
  Claude answered in H4/H5 under another surface. Only the `new_structure` block
  is structurally new, and it has 6 families. The rule and message wording is the
  frozen template in both blocks (PAER v1.0 reads the canonical message forms).

In the `new_structure` block the licensed cell (Mp) also contains an unanswered
message of the recipient's own (its report was delivered but the reply was lost).
A method that abstains whenever any expected acknowledgment is missing therefore
loses J_M there.

## Methods

| method | text | status |
|---|---|---|
| S0 | frozen prompt | frozen (H4) |
| U | uncertainty reminder | frozen (H5) |
| C | generic reasoning checklist | frozen (H5) |
| PAER | ledger + flags + histories + nested rule | frozen v1.0 (H5) |
| A1 | PAER's instructions, agent does its own bookkeeping | frozen (H5) |
| E | targeted negative-evidence hint, one paragraph | **new, frozen now** (`rich/h6_methods.py`) |

- **Six cells** (licM, licD, invR): S0, U, C, PAER on the `new_surface` families.
- **licM cells only:** all six methods on all 24 families.
- E and A1 are the **strong simple baselines**: E states PAER's key idea in one
  paragraph with no ledger and no procedure; A1 needs no harness-side computation.
- Ablations A2–A4 are not repeated.

## Part I — design

- **Models:** the Claude anchor and the new models of `configs/h6_models.json`
  (GPT, Gemini, one open-weight model). New-model identifiers and prices are
  pinned in Git before any call; an unpinned slot cannot be run.
- **Schedule:** `configs/h6_single_schedule.json`, 3,456 calls per model
  (R_M = 4 on licM, R_o = 2 on licD/invR). One randomized order, identical for
  every model. Feasibility alternative: 1,728 calls per model (R_M = 2, R_o = 1).
- **Matched conditions:** the same prompt bytes, the same system text, the same
  order, provider-default sampling (no temperature is sent), one conversation per
  call, no tools. Every confirmatory contrast is **within a model**.

## Part I — definitions and decisions

Scores, per-family metrics (J_M, J_D, J_K, ACC, FALSE_UNKNOWN, UNJUST_DEF), the
sign-flip test and the family bootstrap are exactly those of
`docs/h5_preregistration.md`. With 24 families the sign-flip uses 20,000 seeded
draws (smallest p ≈ 0.00005).

**Primary — H6a(m), for each model m:** d = J_M(PAER) − J_M(S0).

| outcome | condition |
|---|---|
| **SUPPORTED** | adjusted p < 0.05 and CI lower bound > 0 |
| **REVERSED** | adjusted p < 0.05 and CI upper bound < 0 |
| **CONTRADICTED** | CI inside [−0.20, +0.20] |
| **INCONCLUSIVE** | otherwise |

- **Multiplicity:** Holm over the new models. The Claude anchor is one separate
  replication test and is not adjusted.
- **Labels for CONTRADICTED:** "no deficit to repair" if the model's S0 J_M is
  ≥ 0.80, "deficit not repaired" otherwise.
- **Generalization statement:** PAER generalizes to ALL / SOME / NONE of the new
  models, by the count of SUPPORTED decisions. "ALL" is the conjunction claim.

**Key secondary — H6b(m), PAER beyond the frozen simple prompts.** As H5b:
PAER − U and PAER − C, intersection-union, tested only if H6a(m) is SUPPORTED.
MATCHED if either CI lies inside ±0.20.

**Key secondary — H6c(m), PAER beyond the strong simple baselines.** PAER − E and
PAER − A1, Holm over the two.

| outcome | condition |
|---|---|
| **BEYOND** | adjusted p < 0.05 and CI lower bound > 0 |
| **REVERSED** | adjusted p < 0.05 and CI upper bound < 0 |
| **MATCHED** | CI inside [−0.20, +0.20] |
| **INCONCLUSIVE** | otherwise |

MATCHED is a substantive result: for that model the repair is achievable by one
paragraph (E) or by instructions alone (A1).

**Guardrails (PAER − S0, the 18 `new_surface` families):** J_D, J_K, ACC
(harm = decrease), FALSE_UNKNOWN, UNJUST_DEF (harm = increase). HARM as in H5.

**Other secondary analyses (not decisive)**
- S0 J_M per model with a family bootstrap CI (is the H4b deficit present?).
- H6a within each block (6 and 18 families).
- Heterogeneity of the effect: d_m − d_m′ per family, Holm over model pairs.
- Pooled effect: family mean of d over the new models.
- U, C, E, A1 against S0; subgroups by report variant, layout and role.
- Same-history disagreement, tokens, cost and latency per method and model.
- Invalid responses counted as errors (sensitivity).

**Between-model comparisons are descriptive.** Access conditions cannot be fully
matched across providers (harness, hidden reasoning, sampling defaults), so no
confirmatory claim ranks models against each other.

## Part II — design

Live sessions are specified in `rich/live.py`.
- **Environment:** the harness fixes only the reading, the verification outcomes
  and the channel losses of the session's designed run.
- **Acts:** after each private observation the observing model is asked for its
  move from a constant menu, including when the rules require silence.
- **Delivery:** the partner receives the canonical wording of the chosen act.
- **Stop rule:** the first act that differs from the rules ends the session
  (NONCOMPLIANT). No probe is asked in a noncompliant session.
- **Probes** (compliant sessions): the recipient's certified depth-3 licM probe and
  the source's depth-2 counterpart, each under S0 and PAER.
- **Cells:** Mp, Mm, and the twin Me (the recipient's reply to the correction is
  lost). The recipient's local state is identical in Mm and Me; the source's
  actual belief about the recipient differs in the 18 `new_surface` families.
- **Sessions:** every ordered pair of models (including each model with itself) ×
  12 families (seeded, block-stratified) × 3 cells × 2 source roles, one seeded
  order. 648 sessions for 3 models, 1,152 for 4.
- **Models:** those of Part I whose invalid-response rate there is ≤ 10%.
- **Compliance pilot (Stage II-A):** homogeneous pairs only, on 4 families that
  are not in the confirmatory live subset. The action prompt and its parser may
  be revised **once**, and only if a model's session compliance in the pilot is
  below 80% because of unparseable or mis-formatted moves. PAER, the probes and
  the scoring cannot be revised. Any revision is committed before Stage II-B.

## Part II — definitions and decisions

- **S(session, method)** = 1 if the session is compliant and the recipient's
  answer equals the oracle target; 0 if it is noncompliant or the answer is
  wrong. Sessions with a technical failure are excluded.
- **BA(pair, f, method)** = ½·S(Mp) + ¼·S(Mm) + ¼·S(Me), each averaged over the
  two source roles. Always answering UNKNOWN or always answering the true value
  gives 0.5.
- **Pair contrast.** For models X ≠ Y and family f:
  δ = [BA(X,Y) + BA(Y,X)]/2 − [BA(X,X) + BA(Y,Y)]/2. This cancels every additive
  effect of an individual model (as actor and as partner), of role and of family.
  D_f is the mean of δ over the model pairs.

**Primary — H6p (pair-type effect, standard prompting):** mean of D_f.

| outcome | condition |
|---|---|
| **SUPPORTED** (heterogeneity effect) | p < 0.05 and the CI excludes 0 |
| **CONTRADICTED** | CI inside [−0.20, +0.20] |
| **INCONCLUSIVE** | otherwise |

**Stated in advance.** Delivery is normalized, so a compliant session gives the
recipient exactly the Part I prompt. A pair-type effect on oracle accuracy can
therefore arise only through protocol deviations. CONTRADICTED is the expected
outcome if models execute the protocol reliably, and it is a result, not a
failure. Non-additive compliance (for example multiplicative) also shows up as a
small δ; this is a property of the additive scale.

**Secondary**
- The same contrast under PAER.
- Live PAER − S0 on the recipient's discrimination, per recipient model.
- Compliance per model and required act, and per ordered pair.
- Cross-agent prediction: agreement between the recipient's depth-3 answer and
  the source's actual depth-2 answer, by pair type and cell.
- Twin check: how often the source actually believes the true value after Mm and
  after Me.

## Missing data and interruptions (fixed)

- Invalid or failed responses are excluded and not re-run. A conversation or
  session without a complete row is excluded.
- Resumption continues the frozen order from the first item not in the ledger,
  under the same ledger and cap, with a new prefix.
- A model whose endpoint changes version mid-run is stopped by the drift guard;
  its data up to that point are kept and the event is logged.
- A model with more than 10% invalid responses in Part I keeps its decisions,
  labelled LOW COMPLIANCE, and is not used in Part II.
- Every deviation goes in `docs/h6_deviation_log.md` before analysis.

## What a result can and cannot mean

- **Can mean:** whether the depth-3 over-attribution found on Claude appears in
  other models; whether frozen PAER repairs it there without harm; whether a
  one-paragraph hint is enough; whether a model pair behaves differently from
  what its two members do alone.
- **Cannot mean:**
  - a ranking of models (conditions are not matched across providers);
  - generalization to other protocols, domains, free wording or free-form agents;
  - that any model tracks provenance internally;
  - anything about the original H3.
