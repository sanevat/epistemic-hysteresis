# H5 — PAER Evaluation — Stage B (Confirmatory) Results

**Model** Claude Sonnet 5.5 (`claude-sonnet-5-5`) via Claude Code headless
(CLI `2.1.317`), OAuth subscription, API keys stripped from the child.
**Scope** the 12 held-out TEST families of `configs/h5_split.json`; eight methods
(S0, U, C, PAER, A1–A4) in one randomized contemporaneous order.
**Frozen before the run:** PAER v1.0, prompts, schedule, metrics, tests and
thresholds (`results/h5_manifest.json`, preparation commit `0ab2f6d`; no revision
after Stage A). Pre-registration: `docs/h5_preregistration.md`.

- Pre-registered analysis: `results/h5_test_analysis.json`
  (`rich/h5_analysis.py`, unchanged since `0ab2f6d`).
- Supplementary and robustness analyses: `results/h5_test_supplement.json`
  (`rich/h5_supplement.py`, written after the run; blocks marked `post_hoc` were
  not pre-registered and change no decision).
- Deviations: `docs/h5_deviation_log.md`.

## Decisions (pre-registered)

| hypothesis | estimand (J_M, family mean) | estimate | 95% CI | p | decision |
|---|---|---|---|---|---|
| **H5a** (primary) | PAER − S0 | **+0.844** | [0.729, 0.948] | 0.00049 | **SUPPORTED** |
| **H5b** (gated key secondary) | PAER − U | **+0.781** | [0.625, 0.917] | 0.00049 | |
| | PAER − C | **+0.833** | [0.740, 0.917] | 0.00049 | **SUPPORTED** (both; intersection-union p = 0.00049) |

p = exact two-sided sign-flip over 12 families (0.00049 = 2/4096 is the smallest
attainable value: all 12 families have the same sign). CI = family bootstrap,
10,000 resamples, seed 0. Guardrails: **no HARM** on any monitored metric.

## Execution integrity
| property | value |
|---|---|
| scheduled / logged conversations | 2,304 / **2,304**, each exactly once, in the frozen order |
| valid responses | **2,301** (3 failed calls, D1; 0 unparseable) |
| attempts charged (ledger `h5-test`) | **2,311** of the **2,534** ceiling (2,309 actual + 2 crash-safe allowance) |
| model / CLI (all valid calls) | `claude-sonnet-5-5` / `2.1.317`, no drift |
| executed-prompt SHA-256 vs frozen manifest | **2,304 / 2,304** match |
| list-equivalent cost | **$144.54** (subscription; not metered API) |
| wall time | 20:58–00:55 and 03:21–04:48 CEST, 10–11 Nov 2026 |

Pre-execution verification (36 checks, 579/579 offline tests, no model call):
`results/h5_test_preexecution_verification.json`, commit `716a97a`. Raw data were
committed before analysis (`7225eea`).

**Deviation D1.** The subscription usage limit was reached at frozen index 1663.
Three consecutive calls failed and the watcher stopped the runner; the run
resumed from index 1666 after the reset. The three conversations (one PAER
value:Mm, one A4 value:Mp, one A1 value:Mp) are excluded and were not re-run, per
the fixed missing-data rule. Each affected family × method × cell keeps 7 of 8
responses. Worst-case imputation changes no decision (below).

## Method means (12 test families)

| method | J_M | J_D | J_K | ACC | FALSE_UNKNOWN | UNJUST_DEF |
|---|---|---|---|---|---|---|
| S0 — standard | 0.156 | 0.979 | 1.000 | 0.856 | 0.000 | 0.288 |
| U — uncertainty reminder | 0.219 | 0.896 | 0.979 | 0.849 | 0.007 | 0.295 |
| C — checklist | 0.167 | 0.792 | 0.979 | 0.823 | 0.000 | 0.354 |
| **PAER** | **1.000** | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| A1 — PAER − ledger (length control) | 0.760 | | | | | |
| A2 — PAER − histories | 0.917 | | | | | |
| A3 — PAER − flags | 0.792 | | | | | |
| A4 — ledger only | 0.479 | | | | | |

Ablations were run on the licM cells only, as designed.

**The whole J_M effect is in the missing-confirmation cell.** Every method is at
1.000 on the licensed cell (value:Mp). They differ only in over-attribution when
the confirmation is missing (value:Mm, correct answer UNKNOWN):

| method | S0 | U | C | PAER | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|---|---|---|
| over-attribution on Mm | 81/96 (84%) | 75/96 (78%) | 80/96 (83%) | **0/95 (0%)** | 23/96 (24%) | 8/96 (8%) | 20/96 (21%) | 50/96 (52%) |

PAER answered all 383 valid probes correctly, in every family and every cell.
Every error in the whole experiment except one (U, one false UNKNOWN on value:N)
is an over-attribution.

## Primary and key secondary: effect sizes

| contrast (J_M) | mean | 95% CI | SD (families) | d_z | families +/0/− | range | p |
|---|---|---|---|---|---|---|---|
| H5a: PAER − S0 | +0.844 | [0.729, 0.948] | 0.200 | 4.21 | 12/0/0 | 0.50 – 1.00 | 0.00049 |
| H5b: PAER − U | +0.781 | [0.625, 0.917] | 0.278 | 2.81 | 12/0/0 | 0.25 – 1.00 | 0.00049 |
| H5b: PAER − C | +0.833 | [0.740, 0.917] | 0.163 | 5.12 | 12/0/0 | 0.50 – 1.00 | 0.00049 |

d_z is inflated by the ceiling (PAER has zero between-family variance); the raw
difference and its CI are the meaningful effect size.

**The simple methods do not repair J_M.** U − S0 = +0.063 (CI [−0.083, 0.198],
p = 0.53); C − S0 = +0.010 (CI [−0.073, 0.094], p = 1.0). Both CIs lie inside
±0.20.

## Ablations (Holm over A1–A4)

| removed component | PAER − A_k | 95% CI | p | p (Holm) | families +/0/− | decision |
|---|---|---|---|---|---|---|
| A4: all reasoning instructions (ledger + flags only) | **+0.521** | [0.354, 0.698] | 0.00049 | **0.0020** | 12/0/0 | **NECESSARY** |
| A1: deterministic ledger (self-bookkeeping, same length) | **+0.240** | [0.135, 0.354] | 0.0078 | **0.023** | 8/4/0 | **NECESSARY** |
| A3: negative-evidence flags | **+0.208** | [0.073, 0.365] | 0.0156 | **0.031** | 7/5/0 | **NECESSARY** |
| A2: alternative-histories instruction | +0.083 | [0.010, 0.177] | 0.125 | 0.125 | 4/8/0 | not detected |

- A stricter post-hoc Holm over all seven J_M contrasts leaves every decision
  unchanged (H5a, H5b-U, H5b-C, A4: 0.0034; A1: 0.023; A3: 0.031; A2: 0.125).
- **A2 must not be read as "unnecessary".** The pre-registration states these
  contrasts are under-powered below an effect of about 0.35. The estimate is
  positive in 4 families and zero in 8, never negative; the bootstrap CI excludes
  zero but the exact test cannot reach significance with four non-zero families.
- Every ablation still beats S0 (A4 +0.32, A1 +0.60, A3 +0.64, A2 +0.76; all
  p ≤ 0.002). Post hoc, A4 is worse than each of A1, A2 and A3 (all p ≤ 0.003).

## Guardrails (PAER − S0)

| metric | harm direction | mean | 95% CI | p | HARM | within 0.20 margin |
|---|---|---|---|---|---|---|
| J_D | decrease | +0.021 | [0.000, 0.063] | 1.0 | no | yes |
| J_K | decrease | 0.000 | [0.000, 0.000] | 1.0 | no | yes |
| ACC | decrease | **+0.144** | [0.123, 0.165] | 0.00049 | no (improves) | yes |
| FALSE_UNKNOWN | increase | 0.000 | [0.000, 0.000] | 1.0 | no | yes |
| UNJUST_DEF | increase | **−0.288** | [−0.330, −0.247] | 0.00049 | no (improves) | yes |

PAER does not buy J_M by abstaining: it gave zero false UNKNOWN answers on the
licensed cells.

Post hoc, the checklist is slightly *worse* than standard prompting: ACC −0.033
(CI [−0.056, −0.010], p = 0.031), UNJUST_DEF +0.066 (p = 0.031), J_D −0.19
(p = 0.063). These are unadjusted exploratory contrasts; Stage A showed the same
direction.

## Per-family J_M

| family | exposed | S0 | U | C | PAER | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|---|---|---|---|
| flag_d10e11cr1d30e31 | yes | 0.000 | 0.000 | 0.000 | 1.000 | 0.375 | 0.500 | 0.750 | 0.125 |
| flag_d11e10cr0d31e31 | no | 0.250 | 0.625 | 0.375 | 1.000 | 0.750 | 1.000 | 0.875 | 0.625 |
| flag_d11e10cr1d30e31 | yes | 0.000 | 0.000 | 0.000 | 1.000 | 0.750 | 0.875 | 0.250 | 0.250 |
| flag_d11e11cr0d31e31 | no | 0.375 | 0.500 | 0.250 | 1.000 | 1.000 | 1.000 | 1.000 | 0.875 |
| none_d10e11cr0d31e31 | yes | 0.500 | 0.125 | 0.250 | 1.000 | 1.000 | 1.000 | 1.000 | 0.750 |
| none_d11e10cr1d31e31 | yes | 0.000 | 0.000 | 0.000 | 1.000 | 0.625 | 1.000 | 1.000 | 0.500 |
| none_d11e11cr0d31e31 | yes | 0.375 | 0.000 | 0.125 | 1.000 | 1.000 | 1.000 | 0.875 | 0.750 |
| none_d11e11cr1d31e31 | yes | 0.000 | 0.250 | 0.125 | 1.000 | 0.750 | 1.000 | 1.000 | 0.625 |
| value_d10e11cr0d31e31 | yes | 0.000 | 0.375 | 0.250 | 1.000 | 0.625 | 0.875 | 0.875 | 0.750 |
| value_d10e11cr1d30e31 | yes | 0.000 | 0.000 | 0.000 | 1.000 | 0.625 | 0.750 | 0.375 | 0.000 |
| value_d11e11cr0d31e31 | no | 0.375 | 0.750 | 0.500 | 1.000 | 1.000 | 1.000 | 1.000 | 0.500 |
| value_d11e11cr1d30e31 | yes | 0.000 | 0.000 | 0.125 | 1.000 | 0.625 | 1.000 | 0.500 | 0.000 |
| **mean** | | 0.156 | 0.219 | 0.167 | 1.000 | 0.760 | 0.917 | 0.792 | 0.479 |
| SD | | 0.200 | 0.278 | 0.163 | 0.000 | 0.203 | 0.154 | 0.268 | 0.310 |

Full per-family J_D, J_K, ACC, FALSE_UNKNOWN and UNJUST_DEF are in
`results/h5_test_supplement.json` (`per_family`).

## Cost (list-equivalent, per call)

| method | input tokens | output tokens | thinking tokens | cost | vs S0 |
|---|---|---|---|---|---|
| S0 | 20,919 | 441 | 225 | $0.0602 | |
| U | 21,091 | 404 | 179 | $0.0600 | −0.4% |
| C | 21,283 | 581 | 216 | $0.0623 | +3.4% |
| **PAER** | 21,453 | 701 | 370 | **$0.0647** | **+7.4%** |
| A1 (licM only) | 21,513 | 835 | 391 | $0.0660 | +10.1% vs S0 on licM |
| A2 (licM only) | 21,564 | 756 | 446 | $0.0649 | +8.4% |
| A3 (licM only) | 21,507 | 804 | 445 | $0.0653 | +9.0% |
| A4 (licM only) | 21,354 | 557 | 328 | $0.0631 | +5.2% |

- Input tokens include cache creation and cache read; about 21k of them are the
  CLI's own system prompt, common to every method. Means are over valid calls.
  In absolute terms PAER adds about 530 input and 260 output tokens per call
  (output +59%).
- PAER costs about $0.0044 more per call than S0 for a J_M gain of 0.844, i.e.
  about **$0.005 per call per unit of J_M**. On the licM cells alone PAER costs
  +9.7% over S0.
- The percentage is specific to this harness: with a 21k-token fixed overhead
  the relative cost of a longer prompt is understated. Against a bare API prompt
  of about 500 tokens, PAER would roughly double the input and add about 60% to
  the output.
- A1 is the length control: it is as long and as costly as PAER and reaches
  J_M 0.76, not 1.00.

## Robustness and sensitivity

| analysis | result |
|---|---|
| Leave-one-family-out (post hoc) | H5a mean 0.83–0.88, CI lower ≥ 0.70; H5b-U 0.76–0.83; H5b-C 0.82–0.86; all at the exact p-floor for 11 families (0.001). A4, A1, A3 keep CI lower > 0 (max p 0.001 / 0.016 / 0.031). |
| Worst-case imputation of the 3 failed calls (post hoc) | PAER J_M 0.990; H5a +0.833 [0.708, 0.948]; H5b +0.771 / +0.823, all still p = 0.00049. A4 and A1 keep their decision (Holm p 0.0020 / 0.023). **A3 does not** (Holm p 0.063). |
| Split-half by replicate label (post hoc) | H5a +0.90 (reps 0–1) and +0.79 (reps 2–3); H5b ≥ +0.75 in both; A4 +0.56 / +0.48; A1 +0.25 / +0.23. |
| Before / after the interruption (post hoc) | Over-attribution on Mm: S0 86% / 81%, PAER 0% / 0%, A4 52% / 51%, A1 24% / 25%. No shift. |
| Schedule quarters (post hoc) | PAER 0% over-attribution in every quarter; S0 100%, 89%, 72%, 82%. No trend toward PAER. |
| Bootstrap seed 0–9 (post hoc) | CI lower bounds move by at most 0.011; no decision changes. |
| Roles (pre-registered subgroup) | H5a +0.875 (role A) and +0.813 (role B), both p = 0.00049. |
| Report variant (pre-registered subgroup) | H5a +0.78 (none), +0.91 (value), +0.84 (flag); 4 families each, descriptive. |
| S0 replication vs H4 (post hoc) | Same prompts in H4: J_M 0.153; here 0.156 (difference +0.003, CI [−0.10, 0.13]). The baseline failure replicates. |
| Dev vs test | Stage A (6 dev families): PAER 0.958, S0 0.167. Stage B: 1.000 and 0.156. |

**A3 is the one fragile decision.** If the single missing PAER response is
imputed as an error, PAER − A3 becomes zero in one more family, its unadjusted p
rises from 0.016 to 0.031 and its Holm p from 0.031 to 0.063. Leaving out one
family can do the same. The pre-registered analysis labels the flags NECESSARY;
that label depends on one response. A1 and A4 are stable under every check.

**Prior exposure (pre-registered, descriptive).** In the 3 families with no
prior delivery-cell exposure, PAER is still 1.000 in every family, but S0 is
higher (0.25, 0.375, 0.375), so PAER − S0 is +0.667 (range 0.625–0.75). With
three families the exact test cannot go below p = 0.25. In those three families
the ablation gaps are also smaller (A1 +0.08, A3 +0.04, A2 0.00, A4 +0.33). The
evaluated model is stateless, so exposure cannot act through the model. Exposure
is confounded with family structure: all three unexposed families are `cr0`
families, and (post hoc) S0 J_M is above zero in 5 of the 6 `cr0` test families
and exactly zero in all 6 `cr1` families. The smaller gap is therefore more
plausibly a family-difficulty effect than an exposure effect, but this design
cannot separate the two.

## Interpretation

**1. H5 is confirmed on held-out families.** PAER raises depth-3
mutual-acknowledgment discrimination from 0.16 to 1.00. The mechanism is exactly
the one targeted: under standard prompting the model attributes the corrected
value 84% of the time when the confirmation it should expect is missing; under
PAER it did so 0 times in 95. The effect is present in all 12 families, in both
roles, in all three report variants, in both halves of the replicates, and
before and after the interruption. The baseline failure itself replicates the H4
estimate to the third decimal.

**2. The repair is not "more instructions" in general.** A reminder that
messages can be lost (U) and a generic reasoning checklist (C) leave J_M where
it was, and their CIs lie inside ±0.20 of S0. The checklist is, if anything,
slightly harmful to delivery-acknowledgment discrimination.

**3. No single component carries the effect; they are complementary.** This
refines the Stage A reading, which attributed the repair to the ledger and the
flags.
- The **reasoning instructions** matter most. Showing the ledger and flags
  without telling the model how to reason from them (A4) recovers only about
  38% of the PAER − S0 gain (J_M 0.48). Making the evidence visible is not
  enough.
- The **deterministic ledger** adds +0.24 over asking the model to do its own
  bookkeeping at equal prompt length (A1). So the gain is not a length effect,
  and the model's self-made ledger is less reliable than one computed for it.
- The **negative-evidence flags** add +0.21 (A3). Of the three NECESSARY
  labels this is the least secure: it holds under the pre-registered analysis
  (Holm p = 0.031), but the gap is zero in 5 of 12 families and the label does
  not survive worst-case imputation of the one missing PAER response.
- The **alternative-histories instruction** (A2) shows +0.08, undetected. The
  design could not detect an effect this small, so it is "not shown necessary",
  not "shown unnecessary".
- Instructions alone (A1: histories + nested rule + self-bookkeeping, no
  supplied ledger) already reach 0.76. So roughly three quarters of the repair
  is available from the reasoning instructions plus self-bookkeeping, and the
  supplied ledger and flags close the remaining gap to ceiling.

**4. No trade-off was observed.** Accuracy rises by 0.14, unjustified definite
answers fall from 29% to 0%, and false UNKNOWN stays at 0. PAER also removed
the single residual failure seen in Stage A (none in 95 Mm responses). The
pre-registration is explicit that 12 families cannot establish
non-inferiority in general; here the point is moot only because PAER is at
ceiling on every guardrail.

**5. Cost is small in this harness.** About +7% list-equivalent cost per call
and +59% output tokens; see the caveat on the fixed overhead above.

## Limits of the claim
- **One model, one protocol family, one template.** The result says nothing
  about other models, other tasks, free-form agent interaction, or other
  domains.
- **Ceiling.** PAER is at 1.000 with zero variance, so this experiment cannot
  rank PAER against any stronger method, cannot measure a residual error rate
  below about 1%, and overstates standardized effect sizes. An upper 95% bound
  on PAER's Mm over-attribution rate from 0/95 is about 3% at the response
  level (responses are not independent, so this is indicative only).
- **Twelve families.** The exact test has a floor of 0.00049, which the three
  main contrasts hit. The ablation contrasts are under-powered for effects
  below about 0.35, which is where A1, A3 and A2 sit.
- **Behavioural, not mechanistic.** PAER supplies a ledger computed from the
  agent's own observations and the public rules. The result shows the model
  *uses* provenance and negative evidence when they are laid out and it is told
  how to reason over them. It does not show the model tracks provenance
  internally, and the A1 result suggests it does so imperfectly on its own.
- **Prior exposure.** 9 of 12 test families had appeared in earlier runs with
  other cells. PAER was designed from the aggregate H4 mechanism, not from
  family-level outputs, and the 3 unexposed families show the same ceiling.
- **Replicates are unseeded.** The headless CLI exposes no seed or temperature
  control; replicates are repeated calls, and same-prompt disagreement was 0%
  for PAER and 7% for S0.
- **H3 remains untested.** Nothing here bears on update-order
  noncommutativity. H6, free-form agent experiments and domain generalization
  were not run.
