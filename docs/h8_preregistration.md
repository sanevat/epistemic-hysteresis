# H8 — Higher-Order Epistemic Hysteresis and PAER Beyond Depth 3 — Pre-Registration

**Status.** Frozen 2026-11-23, before any H8 model call.

**Freeze record.** The design consists of these files:
- `configs/h8_families.json` (families);
- `configs/h8_schedule.json` (schedule);
- `configs/h8_claude.json` and `configs/h8_gpt_astra.json` (run configs);
- `results/h8_manifest.json`, which records prompt hashes, targets, certificates, formal checks, budgets and the sha256 of every frozen code file;
- `results/h8_power.json` (power analysis).

The runner (`scripts/h8_run.py`) refuses to start if any hash differs.

**Scope.** H8 is requested by the author and limited to *scripted* epistemic reasoning:
- stateless probes on oracle-scripted histories;
- no persistent memory (H7) and no live agents (H6 Part II).

**Previous results.** Every H1–H7 datum and finding is preserved unchanged.
- No earlier result file is modified.
- Every earlier frozen prompt re-renders byte-identically with its oracle target after the additive protocol extension. This covers 25,958 prompts in 27 run configs (`results/h8_prior_prompt_hashes_before.json`, checked by `scripts/h8_verify.py`).
- PAER v1.0 (`rich/paer.py`) is not modified.

## 1. Questions

| | question | test |
|---|---|---|
| Q1 | Does higher epistemic depth increase reasoning errors? | H8a |
| Q2 | Does early vs delayed correction produce hysteresis at depths 4–5? | H8b |
| Q3 | Does PAER improve reasoning at these depths? | H8c, with PAER v1.1 primary and v1.0 secondary (author decision, §4) |
| Q4 | Do the improvements generalize across Claude and GPT? | H8d |
| Q5 | Do higher-order errors reflect stale beliefs, over-attribution or other mechanisms? | H8e |

## 2. The formal oracle at depths 4 and 5

### What the existing protocol can and cannot do

The possible-worlds oracle (`rich/model.py`: interpreted systems with Spohn plausibility, K = information cells, B = κ-minimal runs, nested operators evaluated at other runs) is already depth-general. The limit is in the protocol: over all 30 H3/H4 structures × 2 corrections × 5 conditions × 2 roles, the existing protocol has:

| depth | certified belief probes |
|---|---|
| 3 | 432 |
| 4 | 42, and a TRUE/UNKNOWN contrast exists only for flag reports, recipient |
| 5 | none |

### The confirmation chain

A genuine depth-d contrast needs a confirmation chain of length C = d − 2 after the reply to the correction: each confirmation is confirmed by the next, and the last is not answered. This is the coordinated-attack structure.

| depth | ack regime | links after the correction m2 and its reply e2 | asked agent |
|---|---|---|---|
| 3 | `mutual` (frozen, = C 1) | f2 s→r "Got your 'received' for my correction." | recipient |
| 4 | `mutual2` (new) | f2; f3 r→s "Got your confirmation." | source |
| 5 | `mutual3` (new) | f2; f3; f4 s→r "Got your confirmation of my confirmation." | recipient |

The extension (`rich/protocol.py`) is additive:
- new ack values;
- padded layouts `a<k>` / `b<k>`;
- new surfaces t7–t10.

C = 1 reproduces the frozen `mutual` regime exactly (0 target mismatches, and every earlier prompt is identical).

**The asked agent is always the receiver of the last link.** Its epistemic position is the same at every depth; only its protocol role alternates. Depth and role are therefore not separable within this protocol, and this is reported as a limitation.

### Cells

| cell | what happens | target of the depth-d chain |
|---|---|---|
| **p** | every link delivered | the true value |
| **m** | the last link lost | UNKNOWN, by an explanation tie |

The cells differ in one hidden variable. The asked agent's local state differs by exactly one observation: the missing last confirmation.

### Probes

| probe | chain | when asked |
|---|---|---|
| main | the alternating belief chain of depth d from the asked agent (d3 r s r, d4 s r s r, d5 r s r s r) | every conversation |
| foil | the asked agent's depth d − 1 chain | m cells only |

The foil's target is the **true value** even though the last confirmation is missing. It defeats the shallow rule "a missing confirmation means UNKNOWN" and measures whether the model locates the depth at which the missing link matters.

## 3. Families, certification and equivalence (all formal; no model data)

Families are the H3/H4 structures (report variant × background run of the channel outside the correction chain), with value corrections only. A structure is eligible only if, at all three depths and in both role assignments, it meets E1–E4:

| | requirement |
|---|---|
| **E1 certified contrast** | target(p) = true value; target(m) = UNKNOWN with an explanation tie; both depth-certified. The target is not determined by the asked agent's depth-(d−1) information (`selection.certifiable`), and an explicit certificate run r′ is found and verified by bisimulation and by formula enumeration (`validation.certificate` / `verify_certificate`). |
| **E2 depth-exact** | every shallower alternating chain of the asked agent (depth 1…d−1) has the same target in p and m, so the contrast lives *exactly* at depth d |
| **E3 matched early/delayed histories** | layout a (correction before the public notices) and layout b (after) give (d+1)-bisimilar actual runs and identical targets on every H8 probe |
| **E4 length control** | prompt length is equalized across depths within each family and role by adding 0–3 public notices ("seen by both"). The padding is epistemically inert (full bisimilarity, identical targets). |

**Result.** 15 of 30 structures are eligible, 5 per report variant (none / value / flag). The seeded (20261123) report-stratified order assigns the new surfaces t7–t10 cyclically, and certification is re-verified on the assigned surface. There are 15 families in total, and all are used.

**Certificates.** Every unique prompt has a verified certificate (manifest `certificates`).

**Isolation.**
- Every prompt is a function of the asked agent's own observations and the public rules. In the tests, the renderer runs with `build_system` disabled.
- No partner-private text appears in any prompt (0 leaks in preflight).
- Every run of the agent's information cell has the same local state, hence the same prompt.

**Contamination.**
- The surfaces t7–t10 and the chain texts were never shown before.
- No H8 prompt is identical to any earlier prompt (compared with every earlier manifest).

**Strong shallow baselines.** These are latest message, flat commitment, first-order tracking, recursive perspective (optimistic and pessimistic), skeptical composite, the legacy solvers, always-UNKNOWN and world truth.
- Every one has J = 0 and balanced accuracy ≤ 0.5 at every depth.
- The targets are balanced (p TRUE = m UNKNOWN in number), so every answer-pattern rule scores 0.5.
- **Disclosed limitation.** A protocol-specific rule ("UNKNOWN iff an expected confirmation is missing") would solve the main probe. The foil probes exist to defeat exactly this rule, and the E prompt (§4) tests it in the models.

## 4. Methods (one block inserted between the observations and the question)

| method | text | role in H8 |
|---|---|---|
| S0 | the frozen prompt (byte-identical structure) | reference |
| **PAER v1.1** | PAER v1.0 with the ledger generalized to confirmation chains (`rich/paer_v11.py`) | **primary PAER test** |
| PAER v1.0 | the frozen method, rendered **verbatim** (`rich/paer.py`, unchanged) | secondary |
| E | the H6 targeted negative-evidence hint (frozen text) | strong simple baseline |
| A1 | PAER's H + N instructions without the ledger (frozen H5) | strong simple baseline; valid on any protocol |

**Why there is a PAER v1.1.** This was the author's decision on 2026-11-23, before freezing. The frozen PAER v1.0 ledger was written for the none / delivery / mutual regimes. Each factual claim of the ledger was checked against the asked agent's information cell (`h8_design.ledger_validity`; 15 families × 2 roles × 2 cells × 2 layouts = 120 prompts per depth):

| | depth 3 | depth 4 | depth 5 |
|---|---|---|---|
| PAER v1.0 verbatim | valid, complete | valid, **incomplete** in 120/120 prompts (later confirmations not listed) | **one false sentence** in 120/120 prompts: it tells the recipient that whether its reply arrived "is not directly observable", although a received confirmation shows it |
| PAER v1.1 | valid, complete | valid, complete | valid, complete |

What v1.1 changes and does not change:
- It changes **only** the ledger line of the correction under `mutual2` / `mutual3`, using v1.0's own flag vocabulary.
- On every v1.0 regime it renders the v1.0 prompt byte-identically (checked on all 24 H6 families × 5 conditions × 2 roles × 4 probes).
- The H (histories) and N (nested attribution) blocks are unchanged.
- PAER v1.0 stays frozen, and its verbatim result is reported as the transfer test of the frozen artifact.

## 5. Design

**Models.**
- Claude Sonnet 5.5: `claude-sonnet-5-5` via Claude Code 2.1.317 `claude -p`.
- GPT-6 Astra: `gpt-6-astra` via Codex CLI 0.167.2, effort medium.

Both use exactly the H6 Part I harness, system text, retries and timeouts.

**Arms.** All arms are in one seeded random order, identical for both models.

| arm | method | layout | replicates per cell | foil in m |
|---|---|---|---|---|
| S0\|a | S0 | early | 3 | yes |
| S0\|b | S0 | delayed | 3 | — |
| S0\|a_repeat | S0 | early, **exact repeat** (same prompt, independent calls; replicate ids 100+) | 3 | — |
| PAER11\|a | PAER v1.1 | early | 3 | yes |
| PAER11\|b | PAER v1.1 | delayed | 2 | — |
| PAER10\|a | PAER v1.0 verbatim | early | 2 | yes |
| E\|a | E | early | 2 | yes |
| A1\|a | A1 | early | 2 | yes |

Cells: 15 families × 2 roles × 3 depths × 2 cells (p, m).

**Budget (exact).**
- Per model: **4,680 invocations**, made of 3,600 main-probe calls and 1,080 foil calls, with 1,560 per depth.
- By arm: S0\|a 810, S0\|b 540, S0\|a_repeat 540, PAER11\|a 810, PAER11\|b 360, PAER10\|a 540, E\|a 540, A1\|a 540.
- Total **9,360** for the two models.
- Hard cap 5,148 attempts per model (1.10 ×), enforced by the crash-safe ledger under authorization ids `h8-claude` and `h8-gpt_astra`.

## 6. Hypotheses, estimands and decisions (primary; per model)

**Scoring.**
- *correct* means the answer equals the oracle target; *attrib* means the answer is the true value.
- Technical failures are excluded as missing data, and are not re-run.
- Any other non-parsable answer counts as wrong.

**Per family f, arm, depth d:**
- BA = ½ acc(p) + ½ acc(m). Constant answers score 0.5.
- J = attrib(p) − attrib(m). This is the H4 J_M definition applied at depth d.

**Inference.**
- The unit of inference is the **family** (15).
- Roles, replicates, cells, depths and probes are aggregated within family and never treated as independent.
- Tests are a two-sided family sign-flip (exact) and a 95% family bootstrap (10,000, seed 0).
- Holm correction is applied over H8a–H8c within each model.

| test | estimand | decision |
|---|---|---|
| **H8a depth** | D_f = BA(S0\|a, d5) − BA(S0\|a, d3) | SUPPORTED (deeper is harder): p_Holm < .05 and CI < 0; REVERSED: CI > 0; CONTRADICTED: CI inside ±0.10; otherwise INCONCLUSIVE |
| **H8b hysteresis** | H_f = mean over d = 4, 5 of BA(S0\|b, d) − BA(S0\|a, d), with placebo P_f = mean over d = 4, 5 of BA(S0\|a_repeat, d) − BA(S0\|a, d) | SUPPORTED (sign reported): p_Holm < .05, CI excludes 0, and the placebo CI includes 0; NOISE if the placebo is significant too; CONTRADICTED: CI inside ±0.10 (the H1 margin); otherwise INCONCLUSIVE |
| **H8c PAER v1.1** | G_f = mean over d = 4, 5 of J(PAER11\|a, d) − J(S0\|a, d) | SUPPORTED: p_Holm < .05 and CI > 0; HARM: CI < 0; CONTRADICTED: CI inside ±0.20 (the H6 margin), labelled "no deficit to repair" if S0 J ≥ 0.80 at d4–5; otherwise INCONCLUSIVE |
| **H8d generalization** | H8c in both models | GENERALIZES if H8c is SUPPORTED in both models; DOES NOT GENERALIZE if either is CONTRADICTED or HARM; otherwise INCONCLUSIVE. The model difference G(Claude) − G(GPT) is reported per family with its CI. |

**H8e mechanism (secondary, descriptive).** This addresses Q5.

The composition of answers is reported by arm × depth × cell (p, m, foil):

| category | meaning |
|---|---|
| over-attribution | the true value where the target is UNKNOWN |
| stale | the misread value |
| under-attribution | UNKNOWN where a value is warranted |
| other definite | another definite value |
| invalid | not parsable |

For every distinct error, the **formal rationalizing presumptions** are also computed. These are the minimal default presumptions under which the oracle target would equal the answer (`h8_design.rationalizers`):
- An over-attribution in m is correct only if an **earlier link of the chain** is presumed to have arrived. At depth 3 this is d2 or e2; at depth 5 it is d2, e2, f2 or f3.
- A stale answer has no rationalizer of size ≤ 2.

**Secondary (labelled; no confirmatory claim).**
- Per-depth acc / BA / J for every arm.
- Depth slope, and the d4 − d3 and d5 − d4 increments.
- PAER v1.1 vs E and vs A1 at d4–5: BEYOND / MATCHED (±0.20) / REVERSED, with Holm over the two.
- PAER v1.0 − S0 and PAER v1.1 − v1.0 per depth. At d5 the v1.0 ledger contains the false sentence.
- PAER v1.1 − S0 at d3. This replicates H6a on new surfaces, and there v1.0 = v1.1.
- Hysteresis under PAER v1.1, and the depth effect under PAER v1.1.
- Foil accuracy and **joint depth localization** (main UNKNOWN *and* foil TRUE in the same m history) by arm, plus PAER v1.1 − E on foils.
- Invalid rate.
- Valid-only sensitivity for the primary tests.

## 7. Power (simulation; `rich/h8_power.py`, `results/h8_power.json`)

**Generative model.**
- logit P(correct) = logit(anchor) + u_f + v_{f,d}, with u ~ N(0, 0.5) and v ~ N(0, 0.3).
- Binomial over 2 roles × R.
- Anchors from H6 Part I at depth 3: Claude acc(p) 0.99, acc(m) 0.10; GPT acc(p) 0.99, acc(m) 0.65.
- Decisions as in §6, with Holm approximated by α = 0.05/3. 400 simulations per point.

15 families. Cells: probability of the correct directional decision.

| model | R (primary arms) | false positive at 0 (H8a / H8b / H8c) | H8a −0.10 | −0.15 | −0.20 | H8b −0.10 | −0.15 | −0.20 | H8c +0.10 | +0.20 | +0.30 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Claude | 2 | 0.00 / 0.01 / 0.00 | 0.78 | 0.93 | 0.98 | 1.00 | 1.00 | 1.00 | 0.25 | 0.81 | 0.98 |
| Claude | 3 | 0.01 / 0.01 / 0.01 | 0.96 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.39 | 0.94 | 1.00 |
| GPT | 2 | 0.00 / 0.02 / 0.01 | 0.23 | 0.51 | 0.73 | 0.52 | 0.88 | 0.99 | 0.12 | 0.70 | 0.98 |
| GPT | 3 | 0.01 / 0.01 / 0.01 | 0.37 | 0.65 | 0.90 | 0.73 | 0.96 | 1.00 | 0.23 | 0.87 | 1.00 |

The frozen design uses R = 3 on the primary arms.

**Reading.**
- GPT is the limiting model, because its over-attribution rate lies mid-range, where binomial variance is largest.
- With all 15 families and R = 3 on the primary arms, the design detects these effects for GPT with the power shown in the table:
  - a depth effect of −0.20 on BA;
  - a hysteresis effect of −0.15;
  - a PAER gain of +0.20 on J.
- Effects of about 0.10 are not reliably detected.
- Claude's S0 balanced accuracy at depth 3 is near its floor (≈ 0.55), which bounds the size of a further depth effect: it can come only from misses in p.

## 8. Missing data, interruptions, deviations

**Missing data and interruptions.**
- Technical failures (timeouts, CLI errors) are excluded and not re-run.
- Three consecutive failures stop a segment (watcher); the third failing conversation stays unlogged and runs on resume.
- Resume continues the frozen order from the first unlogged conversation under the same authorization, with a new prefix per segment.
- A model or CLI drift stops the run.
- The Claude usage limit (`exit 1`) means waiting for the reset.

**Deviations.** Every deviation is logged in `docs/h8_deviation_log.md` before analysis. The raw data are committed before any analysis.

## 9. What a result can and cannot mean

- H8 measures reasoning about **given** histories. It is not a test of live interaction (H6 Part II) or of memory (H7).
- Depth is manipulated through the length of the confirmation chain. The number of observation lines is equalized by padding, but characters still grow with depth (S0: 2,045 / 2,222 / 2,336 at d3 / d4 / d5), because chain lines and the chain rule are longer. The number of chain messages necessarily grows with depth, and the asked agent's role alternates (recipient, source, recipient).
- The PAER v1.1 result tests the PAER method with a correct ledger. The PAER v1.0 result tests the frozen artifact outside the domain it was written for.
- Two models, 15 families. Results do not rank models.
- H3 (the original hypothesis) and H7 are not run here. The H5b live-probe extension is not run.
