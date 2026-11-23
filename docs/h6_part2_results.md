# H6 Part II — Stage II-B results (confirmatory live two-agent interaction)

- **Models:** Claude Sonnet 5.5 (`claude-sonnet-5-5`, Claude Code 2.1.317) and
  GPT-6 Astra (`gpt-6-astra`, Codex CLI 0.167.2, effort medium).
- **Run:** 2026-11-20 to 2026-11-23, authorized by the user.
- **Raw data:** commit `c4a3367`, made before any analysis.
- **Unchanged:** the frozen design (`docs/h6_preregistration.md`, Part II), the
  addendum (`docs/h6_part2_addendum_preregistration.md`, registered before the
  run), PAER v1.0 and all Part I results.

Every number below is produced by `scripts/h6_part2_analyze.py`
(`results/h6_part2_analysis.json`, `docs/h6_part2_tables.md`).

## 1. What was run

| | value |
|---|---|
| sessions | **288/288**: 12 families × 4 ordered pairs × 3 cells (Mp, Mm, Me) × 2 source roles, frozen seeded order |
| logged calls | 2,863: Claude 887 moves and 538 probes; GPT 884 moves and 554 probes |
| attempts charged | 2,934 of the authorized cap of 3,220. The 2,928 planned invocations were not exceeded: 2,863 calls were logged |
| compliant sessions | **273** |
| noncompliant sessions | **12**. Stop rule; kept in the ITT score as 0 |
| technical failures | **3**, all GPT timeouts. Excluded under the frozen rule and not re-run |
| integrity | ALL PASS (`results/h6_part2_integrity.txt`) |

**Integrity checks:**
- **Order:** the 288 sessions form a gap-free prefix of the frozen order, with
  no duplicates.
- **Prompts:** 1,771 action prompts and every probe prompt re-render exactly
  from the acting agent's own observation prefix. This shows private histories
  and information isolation.
- **Exchange:** there are 0 violations of genuine exchange. Every message
  received in a compliant session is the partner's own produced move.
- **Models:** every answered call came from the pinned model.

**Noncompliance:**
- All 12 deviations are the same act: Claude answered NOTHING where the rules
  required RECEIVED. Claude's compliance on RECEIVED decisions was 0.963
  (n = 322).
- By pair: Claude–Claude 6, Claude–GPT 3, GPT–Claude 3, GPT–GPT 0.
- GPT complied at every decision point.

**Operational events:** a regular Codex latency pattern, and one hung Codex
call that the assistant killed by hand. Both are in `docs/h6_deviation_log.md`.
They did not change any prompt, schedule, budget or call.

### What PAER means here

PAER is applied **only when evaluating** a completed, fixed transcript. It is
not applied **during** the interaction.
- Agents choose their moves under the neutral `ACT_SYSTEM` instruction, with no
  PAER.
- After a compliant session, the same transcript is probed twice, under S0 and
  under PAER.
- PAER − S0 is therefore the gain in *interpreting the same live history*. This
  experiment does not test PAER as an interaction policy.

## 2. Confirmatory: H6p (pre-registered primary)

δ_f = [BA(Claude,GPT) + BA(GPT,Claude)]/2 − [BA(Claude,Claude) +
BA(GPT,GPT)]/2, per family. Recipient depth-3 licM probe, S0, ITT, BA = ½S(Mp)
+ ¼S(Mm) + ¼S(Me). There are 12 families, tested with an exact sign-flip and a
family bootstrap.

| test | δ [95% CI] | p | decision |
|---|---|---|---|
| **H6p, S0 (primary)** | **+0.010 [−0.042, +0.068]** | 0.750 | **CONTRADICTED**: no pair-type effect within ±0.20 |
| pair type under PAER (frozen secondary) | +0.005 [−0.026, +0.047] | 1.000 | CONTRADICTED |

- **Mean BA by ordered pair (S0):**
  - Claude–Claude 0.510, Claude–GPT 0.625, GPT–Claude 0.667, GPT–GPT 0.760.
  - The differences between pairs come from which model is the recipient. These
    additive model effects cancel in δ.
- **Mean BA by ordered pair (PAER):** 0.917, 0.958, 0.969 and 1.000.
- **Result:**
  - Whether the partner is the same model or the other model does not change
    the recipient's epistemic accuracy.
  - The whole 95% CI lies inside ±0.20, the pre-registered equivalence margin.
  - The design had power ≈ 0.84–0.92 to detect |δ| = 0.20.
- **Expected outcome:** this is the outcome pre-registered as expected when both
  models follow the protocol. Delivery is normalized, so a partner can affect
  the recipient's local state only through compliance.

## 3. Secondary: pre-registered addendum (Holm within each family of tests)

All estimates are family-level, with 95% family-bootstrap CIs.

| test | S0 | label | PAER | label |
|---|---|---|---|---|
| A: partner effect on Claude as recipient, DBA(GPT→Claude) − DBA(Claude→Claude) | +0.021 [−0.042, +0.115] | NO EFFECT ±0.20 | +0.083 [+0.010, +0.198] | NO EFFECT ±0.20 |
| A: partner effect on GPT as recipient, DBA(Claude→GPT) − DBA(GPT→GPT) | +0.000 [−0.083, +0.062] | NO EFFECT ±0.20 | −0.073 [−0.135, −0.021] | NO EFFECT ±0.20 |
| B: over-attribution (Mm and Me), hetero − homo, Claude recipient | +0.049 [+0.000, +0.118] | NO EFFECT ±0.20 | 0.000 | NO EFFECT ±0.20 |
| B: over-attribution, hetero − homo, GPT recipient | −0.056 [−0.139, +0.028] | NO EFFECT ±0.20 | 0.000 | NO EFFECT ±0.20 |
| C: recovery (Mp), hetero − homo, both recipients | 0.000 | NO EFFECT ±0.20 | 0.000 | NO EFFECT ±0.20 |

- No Holm-adjusted test is significant. The smallest is p = 0.125, for A under
  PAER.
- **PAER partner effects (A):** under PAER every valid answer of a compliant
  session is correct (see the next table). So the PAER partner effects reflect
  only which sessions ended noncompliant, and every one of those deviations was
  by Claude as source. They lower DBA(Claude→Claude), which gives the positive
  effect on Claude, and DBA(Claude→GPT), which gives the negative effect on GPT.
  They do not reflect attribution.
- **Episode-level sensitivity** (stratified permutation, 20,000 draws):
  - S0: hetero − homo +0.014, p = 0.80, 282 sessions;
  - PAER: +0.007, p = 1.00.

  This agrees with the family-level result.
- **Direction asymmetry, descriptive only:**
  - DBA(Claude→GPT) − DBA(GPT→Claude) = +0.229 [+0.104, +0.344] under S0.
  - It is confounded with the recipient model: GPT as recipient over-attributes
    less than Claude. It is not a direction effect.

### Epistemic accuracy, recovery and over-attribution (recipient depth-3, compliant sessions, pooled rates)

| recipient, pair type | recovery Mp (S0) | over-attrib. Mm (S0) | over-attrib. Me (S0) | live J_M (S0) | all under PAER | source depth-2 acc. (S0) |
|---|---|---|---|---|---|---|
| Claude, homogeneous | 1.000 | 0.850 | 0.917 | 0.150 | recovery 1, over-attrib. 0, J_M 1 | 0.970 |
| Claude, heterogeneous | 1.000 | 0.957 | 0.917 | 0.043 | recovery 1, over-attrib. 0, J_M 1 | 0.972 |
| GPT, homogeneous | 1.000 | 0.478 | 0.500 | 0.522 | recovery 1, over-attrib. 0, J_M 1 | 1.000 |
| GPT, heterogeneous | 1.000 | 0.316 | 0.417 | 0.684 | recovery 1, over-attrib. 0, J_M 1 | 0.985 |

## 4. H1–H5 evaluated live (unchanged definitions, secondary, per recipient model)

- **H4b estimand (live J_M = m(Mp, attrib) − m(Mm, attrib), S0):**
  - Claude recipient: 0.150 (homogeneous) and 0.043 (heterogeneous). Claude
    over-attributes after a lost confirmation in about 85–96% of sessions.
  - GPT recipient: 0.522 and 0.684.
  - The same ordering as in Part I: Claude S0 J_M 0.099, GPT attrib(Mm) 0.354.
    This is descriptive and not pooled with Part I.
- **H5a estimand (live PAER − S0 on J_M, frozen secondary, family sign-flip):**
  - Claude recipient: **+0.915 [+0.821, +0.988]**, p < 0.001.
  - GPT recipient: **+0.454 [+0.226, +0.690]**, p = 0.016.
  - PAER evaluation of the live transcript removes over-attribution entirely
    (0/0) and keeps recovery at 1.
- **Not evaluable live:** H1, H2, H3, Protocol Invariance, H4a and H4c (see the
  addendum). H5b needs the separate, unauthorized live probe extension.

## 5. Frozen secondaries: cross-agent prediction and the Mm/Me twin

- **Cross-agent prediction** is how often the recipient's attribution matches
  the source's actual depth-2 answer. Under S0: Mp 1.00, Mm 0.65–0.67,
  Me 0.75–0.77. Under PAER: Mp 1.00, Mm 0.00, Me 0.50–0.51.
  - In Mm the source received the reply and answers TRUE, while the recipient
    correctly answers UNKNOWN under PAER. So "match" is not accuracy: a correct
    recipient mismatches there.
- **Twin check** (the source's depth-2 answer is the true value): Mp 1.00 and
  Mm 1.00 under both methods; Me 0.55 (S0) and 0.50 (PAER).
  - In Me the recipient's reply is lost, so the source cannot know whether the
    correction arrived.

## 6. Exploratory observations (not pre-registered; no inferential claim)

- **Compliance:**
  - Claude's only deviation type is skipping a required RECEIVED.
  - In all 12 sessions the deviating agent is Claude **as the source**: 9 in
    Mm and 3 in Mp.
  - No recipient ever deviated.
  - The probed recipient answers are therefore never conditioned on the
    recipient's own deviation. Noncompliance enters H6p only through the ITT
    zeros.
- **Codex latency:** about one GPT call in 10 minutes stalled for about 5
  minutes. This affected wall-clock time only, plus 3 timeouts that were
  excluded.

## 7. Figures and data

- **Figures** (PDF, SVG, 400-dpi PNG; captions in `paper/figures/CAPTIONS.md`,
  figures 29–31):
  - `fig_h6p2_main_pairs`: BA by ordered pair, H6p and partner effects;
  - `fig_h6p2_main_recovery`: recovery and over-attribution by recipient and
    pair type;
  - `fig_h6p2_main_compliance`: compliance by act and by pair.
- **Figure data:** `paper/figure_data/h6p2_main_*.csv`.
- **Statistical tables:** `docs/h6_part2_tables.md`.
- **Raw-data exports** (CSV, `results/h6_part2_export/`): sessions, steps (every
  move), probes and calls (without prompt text).
- **Raw logs:** `results/h6_live_k2_s1_raw.jsonl` and
  `results/h6_live_k2_s1_sessions.jsonl`.
- **Reproduce:**
  ```
  python scripts/h6_part2_integrity.py --segments s1
  python scripts/h6_part2_analyze.py
  python paper/figure_scripts/make_all.py
  ```

## 8. Limits

- There are two models (k = 2), so the result is about this one pair of models.
- Delivery is normalized to canonical wording. Free-form language is out of
  scope.
- PAER is tested as an evaluation of fixed transcripts, not as an interaction
  policy.
- Twelve families give an exact sign-flip test whose smallest two-sided p is
  2/4,096. Effects below about 0.10 cannot be detected.
- Not run: the live probe extension (H5b live), H7 and the original H3.
