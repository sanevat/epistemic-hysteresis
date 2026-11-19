# H6 Part I — Results for GPT-6 Astra and the Claude Sonnet 5.5 anchor

Status: **Part I complete for both slots.** GPT (`gpt_astra`) analysed
2026-11-18; Claude anchor (`claude`) run 2026-11-18/19 and analysed
2026-11-19. Part II (two-agent sessions) and H7 have **not** been run.

Sources: `results/h6_part1_analysis.json` (frozen `eh h6-analyze`, unchanged
code, both models; the GPT per-model block is identical to the GPT-only
version of `0b47beb`), raw data
`results/h6_single_{gpt_astra,claude}_s{1..4}_{raw,sessions}.jsonl`, integrity
`results/h6_part1_{gpt_astra,claude}_integrity.txt`, exploratory matched
comparison `results/h6_part1_compare.json` (`scripts/h6_part1_compare.py`),
execution record `docs/h6_deviation_log.md`. Design:
`docs/h6_preregistration.md`. Figures: `paper/figures/INDEX.md`.

Sections 1–5 are the GPT results (unchanged). Section 6 is the Claude anchor,
section 7 the matched Claude–GPT comparison.

## 1. What was run (GPT)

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

## 2. Pre-registered decisions (GPT)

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

## 3. Secondary results (GPT; descriptive, not decisive)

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

## 4. Guardrails (GPT; PAER − S0, 18 `new_surface` families)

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

## 5. Tokens, latency, cost (GPT)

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

## 6. Claude anchor (`claude`, Claude Sonnet 5.5 via Claude Code)

### 6.1 What was run

| item | value |
|---|---|
| model | `claude-sonnet-5-5` (alias `sonnet`), Claude Code CLI 2.1.317, `claude -p`, Claude subscription |
| design | the same 3,456 frozen prompts as GPT: identical bytes, oracle targets and order |
| conversations | 3,456 asked, in 4 resumed segments (3 stops on the subscription usage limit); none asked twice |
| excluded | 6 technical failures (`exit 1` at the usage limit, no answer): 2 PAER, 2 A1, 1 U, 1 C |
| invalid answers | 0 beyond the 6 failures |
| integrity | ALL PASS: every executed prompt's SHA-256 equals the frozen manifest; every answer from `claude-sonnet-5-5`; budget 3,469 of 3,801 attempts |

Role: Claude is the **anchor**. Its H6a test is a separate, unadjusted
replication test and is not part of the Holm family "over the new models".

### 6.2 Pre-registered decisions (Claude)

| test | estimate [95 % CI] | p | decision |
|---|---|---|---|
| **H6a** J_M(PAER) − J_M(S0) | **+0.891** [+0.839, +0.938] | < 0.0001 (unadjusted, anchor) | **SUPPORTED** (replication) |
| H6b PAER − U | +0.818 [+0.745, +0.885] | < 0.0001 | SUPPORTED (both) |
| H6b PAER − C | +0.891 [+0.839, +0.938] | < 0.0001 | |
| **H6c** PAER − E | **+0.505** [+0.411, +0.599] | 0.0001 (Holm) | **BEYOND** (PAER better) |
| **H6c** PAER − A1 | **+0.095** [+0.052, +0.141] | 0.0002 (Holm) | **BEYOND** (PAER better) |
| Guardrails (PAER − S0, 18 families) | no HARM | | see 6.4 |
| Compliance | invalid rate 0.17 % | | not LOW COMPLIANCE |

Here "< 0.0001" means the smallest p the 20,000-draw sign-flip test reports
(0.00005).

**Reading.**
- **Deficit:** Claude has a very large depth-3 deficit on the new families. Its
  S0 J_M is 0.099 [0.052, 0.156].
- **Repair:** PAER brings J_M to 0.990, close to the H5 result (S0 0.156 →
  PAER 1.000).
- **H6c:** for Claude the one-paragraph hint E repairs only about half the
  deficit (J_M 0.484). PAER's instructions without the ledger (A1) reach 0.894,
  and the ledger adds a further +0.095. That is smaller than in H5 (+0.240),
  but it is clearly positive. The H6c margin of ±0.20 is about the MATCHED
  decision; BEYOND only requires a Holm-significant positive difference, and
  the frozen rule is applied unchanged.

### 6.3 Secondary results (Claude; descriptive)

| contrast (J_M, 24 families) | estimate [95 % CI] | p |
|---|---|---|
| U − S0 | +0.073 [+0.005, +0.151] | 0.088 |
| C − S0 | 0.000 [−0.063, +0.057] | 1.00 |
| E − S0 | +0.385 [+0.292, +0.479] | < 0.0001 |
| A1 − S0 | +0.795 [+0.725, +0.859] | < 0.0001 |

**The six new formal structures, separately (H6a within block).**

| block | families | S0 J_M | PAER − S0 [95 % CI] | p |
|---|---|---|---|---|
| `new_structure` | 6 | 0.02 | +0.958 [+0.917, +1.000] | 0.031 (floor for 6 families) |
| `new_surface` | 18 | 0.13 | +0.868 [+0.806, +0.924] | < 0.0001 |

- On the six never-used structures Claude's S0 is almost always wrong
  (J_M 0.02).
- PAER repairs both blocks.
- Within the new structures the ledger contribution, PAER − A1, is +0.19
  (A1 0.79), against +0.06 on the new surfaces (descriptive; section 7).

**Report variant (PAER − S0).**

| variant | estimate [95 % CI] |
|---|---|
| no report (6 families) | +0.854 [0.750, 0.958] |
| value report (9) | +0.917 [0.833, 0.986] |
| flag report (9) | +0.889 [0.806, 0.958] |

Unlike GPT, Claude over-attributes even without any report. Layout (b +0.92,
r +0.86) and role (A +0.90, B +0.89) matter little.

**Error type (licM).**
- In the licensed cell (Mp) every method attributes the true value in 100 % of
  answers.
- All errors are **over-attribution** in Mm:

  | method | over-attribution in Mm |
  |---|---|
  | S0 | 90 % |
  | C | 90 % |
  | U | 83 % |
  | E | 52 % |
  | A1 | 11 % |
  | PAER | 1 % |

- There is no false UNKNOWN anywhere.

**Depth (S0, accuracy on UNKNOWN targets).**

| depth | families | accuracy |
|---|---|---|
| 2 | 18 | 0.93 |
| 3 | 24 | 0.10 |

Definite targets are 1.0 at both depths. Under PAER, UNKNOWN accuracy is 1.00
at depth 2 and 0.99 at depth 3.

**Same-history disagreement:**

| method | disagreement |
|---|---|
| PAER | 0.8 % |
| S0 | 7 % |
| C | 8 % |
| A1 | 8 % |
| U | 11 % |
| E | 20 % |

**Sensitivity:** with invalid responses counted as errors, H6a = +0.885
[+0.833, +0.932]; the decision is unchanged.

### 6.4 Guardrails (Claude; PAER − S0, 18 `new_surface` families)

| metric | harm if | estimate [95 % CI] | HARM |
|---|---|---|---|
| J_D (depth 2) | decrease | +0.139 [+0.069, +0.222] | no |
| J_K (retraction) | decrease | 0.000 [0, 0] | no |
| ACC | decrease | +0.168 [+0.149, +0.186] | no |
| FALSE_UNKNOWN | increase | 0.000 [0, 0] | no |
| UNJUST_DEF | increase | −0.336 [−0.373, −0.299] | no |

The same caveat about the 160 shared-prompt guardrail pairs applies as for GPT.

### 6.5 Tokens, latency, cost (Claude)

| method | calls | output tok./call (mean, median) | latency median [IQR] s |
|---|---|---|---|
| S0 | 672 | 435, 402 | 6.4 [5.6, 7.7] |
| U | 671 | 430, 400 | 6.3 [5.4, 7.5] |
| C | 671 | 636, 621 | 7.8 [6.9, 9.1] |
| E | 384 | 618, 495 | 7.2 [6.2, 10.3] |
| A1 | 382 | 1,022, 968 | 10.8 [8.8, 13.1] |
| PAER | 670 | 754, 672 | 8.4 [7.0, 10.6] |

- **Input tokens:** about 21 k per call, counting cache creation and cache
  reads. This is mostly the Claude Code harness prompt; the method text adds
  ≤ 370 tokens.
- **Output tokens:** Claude writes 4–9 times more output than GPT through
  Codex, whose reasoning is hidden and not counted. PAER produces about
  1.7 × S0's output, and A1 the longest answers.
- **Cost:** Claude Code reports a notional 216.73 USD (sum of `cost_usd`).
  Nothing was billed beyond the subscription.
- **Comparability:** these token counts are not comparable across the two
  harnesses.

## 7. Matched Claude–GPT comparison on the same 24 families

Both models answered **the same 3,456 prompts**: identical bytes, oracle
targets and order. The models differ in the model itself and in the access
path:

| | Claude | GPT |
|---|---|---|
| harness | Claude Code `claude -p` (≈21 k-token harness prompt) | Codex CLI `codex exec` (≈10 k-token harness prompt) |
| reasoning | visible answer only | hidden reasoning at effort medium |
| sampling | the CLI's own settings | the CLI's own settings |

Every difference below therefore describes **these access conditions**, not
the models in isolation. It is not a ranking. The unit is the family, paired
across models.

### 7.1 Pre-registered: heterogeneity of the H6a effect

The H6a effect is **larger for Claude**:

d_claude − d_gpt = **+0.536** [+0.401, +0.667], p < 0.0001 (Holm over model
pairs; one pair).

This is the only pre-registered between-model test. It follows almost
mechanically from the different S0 levels: both models end near J_M = 1 under
PAER, so the effect equals the deficit.

### 7.2 Exploratory contrasts (Claude − GPT, all 24 families; Holm over these six)

| contrast | Claude | GPT | Claude − GPT [95 % CI] | p (Holm) |
|---|---|---|---|---|
| S0 level, J_M(S0) | 0.099 | 0.646 | −0.547 [−0.672, −0.417] | 0.0003 |
| H6a effect, PAER − S0 | +0.891 | +0.354 | +0.536 [+0.401, +0.667] | 0.0003 |
| **ledger, PAER − A1** | **+0.095** | **0.000** | **+0.095** [+0.052, +0.141] | **0.0005** |
| hint gap, PAER − E | +0.505 | +0.031 | +0.474 [+0.375, +0.573] | 0.0003 |
| instructions, A1 − S0 | +0.795 | +0.354 | +0.441 [+0.281, +0.596] | 0.0003 |
| hint, E − S0 | +0.385 | +0.323 | +0.062 [−0.120, +0.250] | 0.56 |

**Within the six new formal structures** (descriptive):

| contrast | Claude | GPT | Claude − GPT [95 % CI] |
|---|---|---|---|
| S0 level | 0.02 | 0.29 | −0.27 [−0.46, −0.06] |
| H6a effect | +0.96 | +0.71 | +0.25 [+0.04, +0.42] |
| ledger, PAER − A1 | +0.19 | 0.00 | +0.19 [+0.08, +0.29] |
| hint gap, PAER − E | +0.67 | +0.02 | +0.65 [+0.48, +0.79] |
| instructions, A1 − S0 | +0.77 | +0.71 | +0.06 [−0.21, +0.27] |
| hint, E − S0 | +0.29 | +0.69 | −0.40 [−0.69, −0.15] |

The 18 new surfaces are in `results/h6_part1_compare.json` (ledger +0.06
against 0.00).

### 7.3 Does the provenance ledger contribute differently? (exploratory)

PAER is unchanged and no new baseline is introduced: the ledger contribution is
PAER − A1, as frozen in H5/H6.

- **Claude:** the ledger adds +0.095 J_M, which is 11 % of its H6a effect, and
  +0.19 on the new structures. A1 is below PAER in 12 of 24 families and never
  above it. In 11 families A1 and PAER are both at J_M = 1.
- **GPT:** the ledger adds exactly 0. A1 and PAER are both at J_M = 1 in all 24
  families, so GPT is at **ceiling**.
- **Between models:** the difference (+0.095, Holm p 0.0005) is real on these
  families. But it reflects where **Claude's A1 still falls short**, not a
  negative or zero ledger effect measured on GPT below ceiling. The design
  cannot say whether the ledger would help GPT on items that GPT's A1 fails,
  because there are none here.
- **Hint vs instructions:** for GPT a one-paragraph negative-evidence hint (E)
  is almost as good as PAER. For Claude it is not (PAER − E +0.47 more). The
  hint's own gain over S0 is similar for both (+0.06, n.s.). Claude simply
  starts from a much larger deficit and needs the explicit instructions; the
  ledger then adds a smaller remaining step.

### 7.4 What holds for both models on the same families

- The depth-3 over-attribution deficit is present (S0 J_M < 0.80 in both).
- Frozen PAER v1.0 repairs it: J_M 0.990 for Claude, 1.000 for GPT.
- No guardrail harm for either model.
- The checklist C has no effect for either model.
- All errors are over-attribution of the true value where the target is
  UNKNOWN. Neither model gives a false UNKNOWN.

## 8. Cross-study context: Claude H5 test vs GPT H6 Part I — descriptive only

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

These two columns come from different datasets. The within-family comparison
on the same 24 H6 families is in section 7. On the H6 families Claude
reproduces its H5 pattern: S0 J_M 0.099, PAER 0.990, PAER − A1 +0.095
(section 6).

## 9. What these results cannot mean

- They are not a ranking of models.
- They do not show that either model, or PAER, tracks provenance internally.
- Between-model differences mix model, harness, hidden reasoning and sampling.
- They do not generalize beyond this protocol, these families and fixed
  wording.
- "ALL new models" refers to exactly one model (GPT); Claude is the anchor.
- GPT's zero ledger contribution is measured at ceiling; it is not evidence
  that the ledger cannot help GPT.

## 10. Not done (requires separate authorization)

- H6 Part II (two-agent sessions).
- H7.

## 11. Figures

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
| `fig_h6_claude_*` (7 figures) | the same seven panels for the Claude anchor |
| `fig_h6_matched_claude_gpt` | matched comparison: J_M per method, ledger contribution, between-model differences |
| `fig_jm_claude_h5_vs_h6` | Claude H5, Claude H6 and GPT H6 side by side |
| eight H1–H5 figures | listed in `paper/figures/INDEX.md` |
