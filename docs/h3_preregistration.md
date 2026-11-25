# H3 — Noncommutativity of Epistemic Updates — Pre-Registration

**Status.** Frozen 2026-11-25, before any H3 model call. **No live LLM call has been made.** Execution of either model stage requires a separate, explicit authorization.

**Freeze record.** The design consists of:
- `configs/h3_families.json` (families);
- `configs/h3_schedule.json` (schedule);
- `configs/h3_claude.json` and `configs/h3_gpt_astra.json` (full design);
- `configs/h3f_claude.json` and `configs/h3f_gpt_astra.json` (feasibility option);
- `results/h3_power.json` (power);
- `results/h3_manifest.json`, which records prompt hashes, targets, certificates, formal checks, budgets, shallow baselines, PAER ledger validity and the sha256 of every frozen code file.

`scripts/h3_run.py` refuses to start if any hash differs. The offline verification record is `results/h3_preexecution_verification.txt`.

**Scope.** Scripted, stateless epistemic reasoning over oracle-scripted histories. There are no live agents (H6 Part II) and no persistent memory (H7).

**Previous results.** Every H1–H8 datum, result and raw log is preserved unchanged:
- No earlier file is modified.
- The frozen protocol, oracle, renderer, runner and baselines keep their H8-manifest hashes.
- PAER v1.0, v1.1 and v2 are not modified. v1.0 keeps its H6-freeze hash.

## 1. Hypotheses

| | statement | role |
|---|---|---|
| **H3a** | Responses to probes differ between orders the oracle deems **commutative** (same evidence, bisimilar histories, identical targets), beyond exact-repeat variability. | **Primary. This is the original H3** of `docs/hypotheses.md`, unchanged. |
| **H3b** | On **noncommutative** pairs (the oracle's target changes at a certified depth), models fail to track the legitimate order dependence (tracking T < 0.80). | Separately specified extension. It is not a replacement for H3. |
| **H3c** | The frozen PAER v1.0 block improves joint order-correct reasoning over S0. | Separately specified extension. |

How H3 differs from H1 (correction timing against inert fillers) and from Protocol Invariance (acknowledgment regimes, no reordering) is set out in `docs/h3_experiment_protocol.md` §2. No H1 or PI datum bears on H3.

## 2. Formal design

See protocol §3.

- **Families:** one protocol variant × asked role, with three orders of the same blocks:

  | member | definition |
  |---|---|
  | o0 | reference order |
  | oc | commutative swap of two evidence blocks |
  | on | noncommutative swap of the RESET with an evidence block |

- **Eligibility:** E1–E5 hold in both name assignments on the assigned surface.
- **Probes:** the asked agent's alternating belief chains at depths 1–3, each a separate stateless call.
- **Contrast:** in on, the contrast probe at depth *d\** has a different target, and all shallower probes have the same one.

## 3. Arms

| arm | method | members | replicates |
|---|---|---|---|
| S0 | standard prompt | o0, oc, on | R |
| S0rep | exact repeat of S0 (independent calls; replicate ids 100+) | o0, oc | R |
| PAER | frozen PAER v1.0 block, verbatim | o0, oc, on | R |

**Run conditions.**
- Both name assignments.
- One seeded random order over all calls, identical for both models.

**Models.**
- Claude Sonnet 5.5: `claude-sonnet-5-5`, via Claude Code 2.1.317 `claude -p`.
- GPT-6 Astra: `gpt-6-astra`, via Codex CLI 0.167.2, effort medium.

Both use the H6 Part I / H8 harness, system text, retries and timeouts unchanged.

## 4. Estimands and decisions (per model; Holm over H3a–H3c)

**Scoring.**
- Technical failures are missing data and are not re-run.
- Any other unparsable answer is wrong and counts as a distinct answer.

**Inference.**
- The unit is the **family**.
- Tests: two-sided family sign-flip (exact ≤ 16 families, else 20,000 flips) and a 95% family bootstrap (10,000, seed 0).

| test | estimand (per family f) | decision |
|---|---|---|
| **H3a** | U_f = Disc_f(o0 vs oc, S0) − Rep_f. Disc is the mean over depth-1–3 probes, both names and replicate-matched calls of 1{answer differs}. Rep_f is the same quantity for exact repeats, averaged over o0 and oc. | SUPPORTED: p_Holm < .05 and CI lower > 0. CONTRADICTED: CI inside (−0.10, +0.10), the H1 margin. ANOMALY: CI upper < 0. Otherwise INCONCLUSIVE. |
| **H3b** | T_f = ½[P(a_o0 = t_o0) − P(a_on = t_o0)] + ½[P(a_on = t_on) − P(a_o0 = t_on)] at the contrast probe. The oracle scores 1 and an order-blind model 0. The test is on T_f − 0.80. | SUPPORTED (under-tracking): p_Holm < .05 and CI upper < 0.80. CONTRADICTED: CI lower ≥ 0.80. Otherwise INCONCLUSIVE. |
| **H3c** | G_f = Q_f(PAER) − Q_f(S0), with Q = ½ Q_cm + ½ Q_nc. Q_cm and Q_nc are the joint correctness of a replicate-matched pair: o0 with oc over all probes, and o0 with on at the contrast probe. | SUPPORTED: p_Holm < .05 and CI lower > 0. HARM: p_Holm < .05 and CI upper < 0. CONTRADICTED: CI inside ±0.20, the H6 margin, labelled "no deficit to repair" if Q(S0) ≥ 0.80. Otherwise INCONCLUSIVE. |
| **across models** | H3a in both models | GENERALIZES if SUPPORTED in both. Per-family model differences in U, T and Q (matched families) are reported with CIs. |

**Secondary (labelled; no confirmatory claim).**
- Accuracy by member, depth and arm.
- U by depth, both all probes and depth-certified probes only. This is the syntactic vs genuine depth distinction.
- U for commutative swaps entirely after the RESET vs not.
- U and T under PAER.
- Depth localization: order discordance in noncommutative pairs at the shallower, unchanged probes, minus repeat discordance.
- Recency index: the share of discordant commutative answer pairs in which each answer equals the latest value of its own history.
- Error categories: over-attribution, under-attribution, stale, other definite, invalid.
- Invalid rate.
- A valid-only sensitivity analysis of every primary test.

Code: `rich/h3_analysis.py` (frozen), driven by `scripts/h3_analyze.py`.

## 5. Size, power and budget

**Families (frozen).**
- **24 independent families**, at most one per structure × correction × acknowledgment variant.
- They were selected from 666 candidates that pass the necessary conditions, out of 111 distinct variants. 24 candidates were rejected by the full E1–E5 check during selection.
- Stratification over contrast depth × asked role:

  | contrast depth | asked source | asked recipient |
  |---|---|---|
  | d\* = 1 | 6 | 6 |
  | d\* = 2 | 6 | 6 |

- **No certified depth-3 order contrast exists in the H3 game** (screen: 0 candidates). The contrast depths are therefore {1, 2}. Commutative probes are still asked at depths 1–3.
- Depth 4 is not used (protocol §3.4).

**Genuine vs syntactic depth of the commutative probes (E4, recorded).**
- Depth 2: certified in 14 of 24 families.
- Depth 3: certified in 9 of 24 families.
- H3a is additionally reported on certified probes only.

**Replicates.** R = 2 per prompt and arm, in both name assignments.

**Power** (`results/h3_power.json`; 200 simulations per point; the first two H3a rows of the preliminary 100-simulation run are superseded by the frozen grid).

| test | quantity | model | F = 24, R = 2 |
|---|---|---|---|
| H3a | P(CONTRADICTED) when there is no order effect | Claude | 0.91 |
| H3a | P(CONTRADICTED) when there is no order effect | GPT | 0.97 |
| H3a | P(CONTRADICTED) when there is no order effect (frozen grid) | Claude / GPT | 0.90 / 0.97 |
| H3a | P(SUPPORTED) at δ = 0.2 (expected U 0.085 / 0.106) | Claude / GPT | 0.77 / 0.90 |
| H3a | P(SUPPORTED) at δ = 0.3 (expected U 0.15 / 0.16) | Claude / GPT | 0.99 / 1.00 |
| H3b | P(SUPPORTED) at true T ≈ 0.57 (τ = 0.65) | Claude / GPT | 0.92 / 0.89 |
| H3c | P(SUPPORTED) at a logit gain of 1.0 (Q gain 0.16 / 0.13) | Claude / GPT | 0.995 / 0.985 |
| H3c | false positive at no gain | Claude / GPT | 0.005 / 0.005 |

- With F ≤ 16 or R = 1, the probability of a decisive H3a equivalence decision falls below 0.7.
- 24 families with R = 2 is therefore the minimum defensible size. Extra families are preferred over extra repeats.

**Budget (exact; per model).**
- **2,304 invocations** (768 conversations), split by arm:

  | arm | calls |
  |---|---|
  | S0 | 864 |
  | S0rep | 576 |
  | PAER | 864 |

- Split by depth: 768 calls each at d1, d2 and d3.
- Hard cap: 2,534 attempts (1.10 ×), enforced by the crash-safe ledger under the authorization ids `h3-claude` and `h3-gpt_astra`.
- **Total for both models: 4,608.**

**Feasibility option** (`configs/h3f_*.json`; separate ids `h3f-claude` / `h3f-gpt_astra`).
- The first 12 families, R = 1, arms S0 and S0rep only.
- 360 invocations per model (cap 396), 720 in total.
- It allows H3a and H3b to be estimated with lower power. H3c is not run.
- Its results are labelled as a feasibility stage. They do not replace the full design.

**Shallow baselines (manifest `shallow_baselines`; formal, no model data).**

| baseline | U-type discordance on Cm (oracle 0) | T on Nc (oracle 1) | Q (oracle 1) |
|---|---|---|---|
| recency (latest value) | 0.417 | 0 | 0.084 |
| primacy (first value) | 0.667 | 0 | 0 |
| post-RESET recency | 0.292 | 0.375 | 0.354 |
| order-blind (oracle on o0 for every order) | 0 | 0 | 0.5 |
| best other local-state baseline | — | — | ≤ 0.341 |
| first-order tracking (**privileged**: reads the partner's TRUE first-order belief, which the asked agent does not see) | 0 | 0.833 | 0.854 |

No rule that reads only the asked agent's observations reaches Q 0.75.

**Disclosed limitation.** The privileged first-order-tracking rule solves most noncommutative contrasts. At d\* = 2 the contrast concerns the partner's belief, so a perfect model of the partner's first-order state, without any higher-order reasoning, answers it. This is the expected property of a depth-2 contrast, and it is why the analysis reports the depth-1 and depth-2 families separately as secondary.

## 6. Missing data, interruptions, deviations

These follow H8 §8 unchanged:
- Technical failures are excluded and not re-run.
- Three consecutive failures stop a segment. The run resumes from the first unlogged conversation under the same authorization, with a new prefix per segment.
- A model or CLI drift stops the run.
- Raw data are committed before any analysis.
- Every deviation is logged in `docs/h3_deviation_log.md` before analysis.

## 7. What a result can and cannot mean

- H3 measures the **responses** to given histories. A difference between orders is order sensitivity of the answers, **not** evidence about internal belief states.
- **H3a.**
  - A SUPPORTED H3a shows that answers depend on the order of evidence where no order dependence is justified.
  - A CONTRADICTED H3a shows invariance within ±0.10 beyond noise. It allows systematic errors that are the same in both orders, which are reported through accuracy and Q.
- **H3b and H3c** are about the RESET protocol specifically (protocol §8, threat 1).
- Two models are tested, and the results do not rank them.

## 8. Threats to validity

See `docs/h3_experiment_protocol.md` §8.

## 9. Offline verification before freezing

`scripts/h3_verify.py` checks:
- frozen hashes;
- the conservative extension against the frozen protocol;
- eligibility of every family;
- certificates, isolation and prompt-length equality;
- PAER ledger validity;
- shallow baselines;
- a mock end-to-end run (oracle policy → H3a and H3b CONTRADICTED with U = 0 and T = 1);
- dry runs of both slots.

`tests/test_h3.py` holds the unit tests, including synthetic recency-driven and order-blind policies, which the analysis must classify correctly. The full offline test suite is run before the freeze commit.
