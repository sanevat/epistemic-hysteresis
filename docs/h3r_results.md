# H3 — Noncommutativity of Epistemic Updates — H3-R Confirmatory Results

**Stage.** This is **H3-R**, the reduced confirmatory execution of the frozen H3 design (plan `docs/h3r_execution_plan.md`, commit `62e6afa`). The author authorized it on 2026-11-26.

| what H3-R keeps from the frozen design | what H3-R changes |
|---|---|
| the 24 frozen families | in the noncommutative member `on`, only the contrast probe is asked (the only `on` probe a primary test uses) |
| both name assignments | |
| arms S0, S0rep (exact repeat) and PAER v1.0 | |
| R = 2 | |
| prompts byte-identical to the frozen manifest | |
| the frozen estimands, decision rules, margins and Holm correction (`rich/h3_analysis.py`) | |

- The frozen full design is unchanged.
- **No feasibility observation enters any estimate.** H3-R uses replicate ids 10/11/110/111, and the analysis refuses any other id.

**Data.** Raw data were committed before analysis.

| model | commit | conversations | valid calls / planned | technical failures (excluded, not re-run) | segments |
|---|---|---|---|---|---|
| GPT-6 Astra (Codex CLI 0.167.2) | `0b9d688` | 768/768 | 1,918 / 1,920 | 2 (Codex connectivity) | s1–s2 |
| Claude Sonnet 5.5 (Claude Code 2.1.317) | `1653b6e` | 768/768 | 1,909 / 1,920 | 6 (claude.ai usage limit, CLI timeouts); 5 later probes of 3 interrupted conversations not asked | s1–s4 |

- Every segment stop and resume is recorded in `docs/h3_deviation_log.md`.
- There were 0 invalid answers.
- Analysis: `scripts/h3r_analyze.py` → `results/h3r_analysis.json` (analysis commit `3562aeb`).
- The valid-only analysis gives identical decisions.

## Primary results (family = unit; 24 families; 95% family-bootstrap CI; sign-flip p; Holm over H3a–H3c per model)

| | Claude Sonnet 5.5 | GPT-6 Astra |
|---|---|---|
| **H3a**: U = order discordance − exact-repeat discordance on commutative pairs (oracle 0; margin ±0.10) | **+0.014** [−0.009, +0.043], p_Holm = 0.51 → **CONTRADICTED** (order-invariant) | **+0.036** [−0.005, +0.082], p_Holm = 0.28 → **CONTRADICTED** (order-invariant) |
| **H3b**: T = legitimate order tracking at the contrast probe (oracle 1; criterion 0.80) | **0.93** (T − 0.80 = +0.13 [+0.06, +0.18]), p_Holm = 0.002 → **CONTRADICTED** (tracked) | **0.51** (T − 0.80 = −0.29 [−0.46, −0.12]), p_Holm = 0.009 → **SUPPORTED** (under-tracked) |
| **H3c**: G = Q(PAER) − Q(S0) (margin ±0.20; "no deficit" if Q_S0 ≥ 0.80) | Q_S0 = 0.90 → **CONTRADICTED (no deficit to repair)**; G = +0.05 [+0.01, +0.09] | Q_S0 = 0.61, Q_PAER = 0.66; G = **+0.055** [−0.007, +0.125], p_Holm = 0.28 → **CONTRADICTED** (no repair beyond the margin) |

**Model differences** (Claude − GPT, matched families; secondary):

| metric | difference [CI] |
|---|---|
| U | −0.023 [−0.076, +0.033] |
| T | **+0.42** [+0.26, +0.57] |
| Q | **+0.29** [+0.17, +0.43] |

## Secondary (labelled; no confirmatory claim)

- **Answers do not follow recency.** The recency index is 0 for both models: no discordant commutative pair follows the latest value of its own history.
- **U by depth (S0).**

  | model | d1 | d2 | d3 | depth-certified d2 |
  |---|---|---|---|---|
  | Claude | 0.00 | +0.02 | +0.02 | +0.05 [+0.01, +0.11] (14 families) |
  | GPT | 0.00 | +0.08 [−0.01, +0.19] | +0.03 | +0.14 [−0.01, +0.30] (14 families) |

  Any residual order sensitivity is concentrated at depth 2. All values are inside or close to the ±0.10 band.
- **RESET-adjacent swaps.**

  | model | U, commutative swaps entirely after the RESET (13 families) | U, other swaps |
  |---|---|---|
  | GPT | +0.08 [+0.02, +0.15] | −0.02 |
  | Claude | +0.03 | 0.00 |

  GPT's small residual order effect lies where the swap follows the RESET.
- **Where GPT loses T (contrast probe, S0).**

  | order | GPT | Claude |
  |---|---|---|
  | swapped order `on` | 90 of 96 calls correct | 94 of 95 correct |
  | reference order `o0` | 41 of 96 are UNKNOWN where the oracle warrants a value | 6 of 95 |

  - The loss is **under-attribution in the reference order**, not order-blindness.
  - This repeats the feasibility observation, now on new calls and twice as many families.
- **PAER v1.0.**
  - GPT: PAER raises T to 0.60 [0.44, 0.77] and Q by +0.055. Both changes are inside the pre-registered margin, and T stays below 0.80. Under PAER, GPT still answers UNKNOWN in 34 of 96 reference-order contrast calls.
  - Claude: PAER slightly raises Q (0.90 → 0.95) and keeps U within the band (−0.02).
- **Claude's errors.** At d3 of the reference order, Claude's errors are over-attribution (17 of 95 calls), as in H4–H8.
- **Replication split.**

  | family subset | GPT U | GPT T − 0.80 | H3a | H3b |
  |---|---|---|---|---|
  | 12 families never run in the feasibility stage | −0.02 | −0.15 (T = 0.65) | CONTRADICTED | INCONCLUSIVE |
  | 12 feasibility families, new calls | +0.09 [+0.03, +0.16] | −0.43 (T = 0.38) | INCONCLUSIVE | SUPPORTED |

  - These splits are secondary and have half the families. The direction of GPT's T deficit is the same in both; it is larger in the feasibility families.
  - In both splits Claude is order-invariant and T ≥ 0.80.

## What H3-R shows

1. **Unjustified order sensitivity is absent in both models.** When the same evidence arrives in an oracle-equivalent order, answers change no more than under exact repetition (U within ±0.10 for both). H3a is contradicted for Claude Sonnet 5.5 and GPT-6 Astra. This resolves the feasibility stage's INCONCLUSIVE H3a for GPT.
2. **Legitimate order dependence is tracked by Claude and under-tracked by GPT.**
   - Where the order changes the correct answer (around a RESET), Claude follows the oracle in 93% of family-level comparisons. GPT does so in 51%.
   - GPT's deficit is not ignoring order. In the swapped order it is mostly correct. It answers UNKNOWN in the reference order, where the evidence after the RESET warrants a value.
3. **The frozen PAER v1.0 block does not repair GPT's deficit** beyond the pre-registered margin. Claude has no deficit to repair.
4. These are claims about **responses** to given histories in this protocol. They are not claims about internal belief states.

## Figures

The figures are in `paper/figures/h3r/` (PDF, SVG, 400-dpi PNG), with data in `paper/figure_data/h3r/` and captions in `H3R_CAPTIONS.md` there. They were generated by `paper/figure_scripts/figs_h3r.py`, which reuses the figure functions of `figs_h3.py` unchanged.

| figure | content |
|---|---|
| `fig_h3_classes` | U and T, S0 and PAER |
| `fig_h3_sensitivity` | correct vs incorrect order sensitivity |
| `fig_h3_depth` | accuracy and U by depth (in `on`, only the contrast depth is asked) |
| `fig_h3_models` | per-family scatter on matched families |
| `fig_h3_paer` | Q, U and T under S0 vs PAER |
| `fig_h3_errors` | error categories |

Power for H3-R is in `results/h3r_power.json` and `docs/h3r_execution_plan.md`.
