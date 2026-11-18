# H6 Part I — Results for GPT (`gpt_astra`, GPT-6 Astra via Codex CLI)

Status: **GPT slot complete and analysed (2026-11-18).** The Claude anchor on the
H6 families, Part II (two-agent sessions) and H7 have **not** been run.

Sources: `results/h6_part1_analysis.json` (frozen `eh h6-analyze`, unchanged
code), raw data `results/h6_single_gpt_astra_s{1..4}_{raw,sessions}.jsonl`,
integrity `results/h6_part1_gpt_astra_integrity.txt`, execution record
`docs/h6_deviation_log.md`. Design: `docs/h6_preregistration.md`. Figures:
`paper/figures/INDEX.md`.

## 1. What was run

| item | value |
|---|---|
| model | `gpt-6-astra`, reasoning effort medium, Codex CLI 0.167.2, ChatGPT subscription |
| design | 24 families (6 `new_structure`: licM only; 18 `new_surface`: licM, licD, invR) × 6 methods (S0, U, C, E, A1, PAER v1.0) |
| conversations | 3,456 planned, 3,456 asked (1 probe each), frozen order, 4 resumed segments, none asked twice |
| excluded | 2 technical failures (Codex reconnect error, no answer): 1 A1, 1 PAER, both licM |
| invalid answers | 0 beyond the 2 failures (strict answer line in 3,454/3,454) |
| integrity | every executed prompt's SHA-256 equals the frozen manifest; single model string; budget 3,470 of 3,801 attempts |
| unit of inference | family (n = 24; guardrails n = 18); sign-flip test and 95 % family bootstrap, seed 0 |

Scope deviation fixed before the run: only one new model (GPT) is in Part I, so
Holm "over the new models" is over one test and the generalization statement
is about GPT only.

## 2. Pre-registered decisions

| test | estimate [95 % CI] | p (adj.) | decision |
|---|---|---|---|
| **H6a** J_M(PAER) − J_M(S0) | **+0.354** [+0.203, +0.505] | 0.00075 (Holm over 1 = unadjusted) | **SUPPORTED** |
| H6b PAER − U | +0.156 [+0.078, +0.250] | 0.0006 | SUPPORTED (both) → PAER beyond simple prompting |
| H6b PAER − C | +0.344 [+0.203, +0.479] | 0.0002 | |
| **H6c** PAER − E | +0.031 [0.000, +0.078] | 0.50 (Holm) | **MATCHED** (CI inside ±0.20) |
| **H6c** PAER − A1 | 0.000 [0.000, 0.000] | 1.00 (Holm) | **MATCHED** |
| Generalization | 1 of 1 new model SUPPORTED | | "ALL new models" (= GPT only) |
| Guardrails (PAER − S0, 18 families) | no HARM on J_D, J_K, ACC, FALSE_UNKNOWN, UNJUST_DEF | | see §4 |
| Compliance | invalid rate 0.06 % (≤ 10 %) | | not LOW COMPLIANCE |

**Reading.**
- **H6a:** GPT shows the depth-3 over-attribution found on Claude. Its S0 J_M is
  0.646 [0.495, 0.797], so the deficit is present (< 0.80). Frozen PAER removes
  it: J_M = 1.000 in all 24 families.
- **H6b:** PAER does better than the generic uncertainty prompt (U) and the
  checklist (C).
- **H6c, a negative result for PAER's specific machinery:** on GPT the repair is
  equally achieved by the one-paragraph negative-evidence hint E (J_M 0.969) and
  by PAER's instructions without the evidence ledger, A1 (J_M 1.000). So the
  ledger adds nothing measurable for this model.
- **Ceiling:** PAER and A1 are both at 1.0 in every family. The [0, 0] CI of
  PAER − A1 reflects that ceiling, not a precise estimate of a population
  effect.

## 3. Secondary results (descriptive, not decisive)

**Methods against S0 (J_M, 24 families).**

| contrast | estimate [95 % CI] | p |
|---|---|---|
| U − S0 | +0.198 [+0.089, +0.318] | 0.004 |
| C − S0 | +0.010 [−0.031, +0.057] | 0.84 |
| E − S0 | +0.323 [+0.182, +0.464] | 0.0007 |
| A1 − S0 | +0.354 [+0.203, +0.505] | 0.0007 |

The checklist (C) does nothing, as on Claude. The generic uncertainty prompt (U)
helps partly.

**New structures vs new surfaces (H6a within block).**

| block | families | S0 J_M | PAER − S0 [95 % CI] | p |
|---|---|---|---|---|
| `new_structure` | 6 | 0.29 | +0.708 [+0.521, +0.875] | 0.031 |
| `new_surface` | 18 | 0.76 | +0.236 [+0.083, +0.403] | 0.030 |

The deficit is much larger on the six never-used structures. PAER repairs both
blocks completely. With 6 families the smallest attainable two-sided sign-flip
p is 0.031, so the block p-values are at their floor.

**Report variant.**

| variant | families | PAER − S0 [95 % CI] |
|---|---|---|
| no report | 6 | 0.000 [0, 0] (S0 already 1.0: no deficit to repair) |
| value report | 9 | +0.347 [+0.167, +0.514] |
| flag report | 9 | +0.597 [+0.292, +0.861] |

So for GPT the error appears only when a report is present, mostly a flag
report. Layout b/r and role A/B effects are similar (+0.33 to +0.38).

**Error type (licM).**
- In the licensed cell (Mp) every method attributes the true value in 100 % of
  answers.
- All S0 errors are **over-attribution** in Mm: the true value is attributed
  where the target is UNKNOWN.

  | method | over-attribution in Mm |
  |---|---|
  | S0 | 35 % |
  | C | 34 % |
  | U | 16 % |
  | E | 3 % |
  | A1, PAER | 0 % |

- There is no false UNKNOWN anywhere.

**Depth (18 `new_surface` families, S0).**

| depth | S0 accuracy on UNKNOWN targets |
|---|---|
| 2 | 0.94 |
| 3 | 0.65 |

Definite targets are 1.0 at both depths. J_D is 0.875 and J_K is 1.0. The
error is concentrated at depth 3, as on Claude.

**Same-history disagreement** (answers that differ for the same local history):

| method | disagreement |
|---|---|
| PAER | 0 % |
| A1 | 0 % |
| E | 2 % |
| S0 | 8 % |
| U | 8 % |
| C | 10 % |

**Sensitivity:** with invalid responses counted as errors, H6a = +0.349
[+0.198, +0.505]; the decision is unchanged.

## 4. Guardrails (PAER − S0, 18 `new_surface` families)

| metric | harm if | estimate [95 % CI] | HARM |
|---|---|---|---|
| J_D (depth 2) | decrease | +0.125 [+0.042, +0.236] | no |
| J_K (retraction) | decrease | 0.000 [0, 0] | no |
| ACC | decrease | +0.060 [+0.031, +0.091] | no |
| FALSE_UNKNOWN | increase | 0.000 [0, 0] | no |
| UNJUST_DEF | increase | −0.120 [−0.183, −0.063] | no |

PAER improves J_D, ACC and unjustified definite answers and does not move
retraction or false UNKNOWN. Caveat: in 160 licD/invR prompt pairs two families
share an identical prompt (disclosed before the run), so guardrail answers in
those pairs are not independent across families. The primary J_M is not
affected.

## 5. Tokens, latency, cost

| method | calls | input tok./call | output tok./call (mean) | latency median [IQR] s |
|---|---|---|---|---|
| S0 | 672 | 10,281 | 91 | 7.3 [5.4, 9.9] |
| U | 672 | 10,319 | 89 | 7.0 [5.4, 9.8] |
| C | 672 | 10,381 | 108 | 7.6 [6.0, 10.9] |
| E | 384 | 10,375 | 115 | 8.8 [5.9, 12.6] |
| A1 | 383 | 10,528 | 126 | 9.6 [7.7, 12.4] |
| PAER | 671 | 10,552 | 91 | 7.7 [6.3, 9.9] |

- **Input tokens:** about 10 k per call, mostly Codex CLI's own harness prompt.
  The difference between methods (≤ 270 tokens) is the method text.
- **Output tokens:** PAER costs no more than S0. A1 and E produce the longest
  answers.
- **Totals:** 35.9 M input and 0.35 M output tokens.
- **Cost:** no metered cost. The run used the ChatGPT subscription, so the cost
  reported is 0 USD.
- **Latency:** includes the CLI start.

## 6. Comparison with Claude (H5 confirmatory test) — descriptive only

The two studies differ in **dataset and conditions**, so the table puts them side
by side. It is **not a model ranking**:

| | Claude Sonnet 5.5, H5 test | GPT-6 Astra, H6 Part I |
|---|---|---|
| families | 12 held-out families on the H4/H5 surfaces | 24 new families (new vocabularies/layouts; 6 never-used structures) |
| harness | Claude Code `claude -p` | Codex CLI `codex exec` (≈10 k-token harness prompt, hidden reasoning, effort medium) |
| methods | S0, U, C, PAER, A1–A4 (no E) | S0, U, C, E, A1, PAER (no A2–A4) |
| S0 J_M | 0.156 [0.052, 0.271] | 0.646 [0.495, 0.797] |
| PAER J_M | 1.000 | 1.000 |
| PAER − S0 | +0.844 [+0.729, +0.948] | +0.354 [+0.203, +0.505] |
| U − S0 | +0.063 [−0.083, +0.198] | +0.198 [+0.089, +0.318] |
| C − S0 | +0.010 [−0.073, +0.094] | +0.010 [−0.031, +0.057] |
| A1 J_M; PAER − A1 | 0.760; **+0.240** [+0.135, +0.354], Holm p 0.023 | 1.000; **0.000** (MATCHED) |
| guardrail HARM | none | none |

**What holds in both:**
- The depth-3 over-attribution deficit exists.
- Frozen PAER brings J_M to 1.0 without guardrail harm.
- The checklist C has no effect.

**What differs:**
- **Size of the deficit:** GPT's S0 deficit is smaller. This could be the model,
  the families, the harness or reasoning; the design cannot tell these apart.
- **Value of the ledger:** for Claude PAER's evidence ledger mattered (PAER >
  A1), but for GPT it did not. Instructions alone (A1) or a one-paragraph hint
  (E) fully repair GPT.

**Missing for a within-family comparison:** the Claude anchor on the 24 H6
families, which has not been run. Until then no heterogeneity test (d_claude −
d_gpt per family) exists.

## 7. What these results cannot mean

- They are not a ranking of models.
- They do not show that GPT, or PAER, tracks provenance internally.
- They do not generalize beyond this protocol, these families and fixed
  wording.
- "ALL new models" refers to exactly one model.

## 8. Not done (requires separate authorization)

- Claude main evaluation on the H6 families.
- H6 Part II (two-agent sessions).
- H7.

## 9. Figures

All figures are in `paper/figures/` as PDF, SVG and 400-dpi PNG. Their data are
in `paper/figure_data/` and the scripts in `paper/figure_scripts/`.
Regenerate with `python paper/figure_scripts/make_all.py`. Captions are in
`paper/figures/CAPTIONS.md` and the list is in `INDEX.md`.

| figure | content |
|---|---|
| `fig_h6_gpt_astra_methods_jm` | J_M by method and attribution by cell |
| `fig_h6_gpt_astra_effects` | contrasts with CIs and the guardrails |
| `fig_h6_gpt_astra_family_heatmap` | J_M per family |
| `fig_h6_gpt_astra_blocks` | new structures vs new surfaces |
| `fig_h6_gpt_astra_depth` | J_D, J_M and J_K, and accuracy by depth |
| `fig_h6_gpt_astra_outcomes` | error types (pooled, descriptive) |
| `fig_h6_gpt_astra_usage` | tokens and latency |
| `fig_jm_claude_h5_vs_h6` | Claude H5 next to GPT H6, on different datasets |
| eight H1–H5 figures | listed in `paper/figures/INDEX.md` |
