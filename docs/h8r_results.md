# H8-R results — reduced exploratory Claude evaluation [H8-R exploratory]

**Status: EXPLORATORY.** H8-R is the reduced, pre-specified Claude subset of H8 (`docs/h8r_design.md`, frozen at `9e34334` before any H8-R call). Its decisions are labelled `[H8-R exploratory]`. They do **not** substitute for the confirmatory H8a–H8d, which need the full 4,680-call design.

**What was compared.** Claude Sonnet 5.5, run through Claude Code (`claude -p`), against GPT-6 Astra, from the H8 GPT run, on the **identical 840 conversations**:
- same prompts (sha256 identical);
- same oracle targets.

**Method.** Scoring, metrics and tests are the frozen ones from `rich/h8_analysis.py`:
- unit: the family (15);
- 95% family bootstrap;
- two-sided family sign-flip test;
- Holm correction over R1–R4 within each model.

## Execution and integrity

- **Raw data:** commit `f30afeb`, made before any analysis.
- **Integrity:** `scripts/h8r_integrity.py` reports **ALL PASS** (`results/h8r_claude_integrity.txt`).
- **Conversations:** 840 / 840, logged once each, in the frozen order. No duplicate call.
- **Prompts:** every executed prompt sha256 equals both the H8-R and the H8 manifest; every target equals the oracle.
- **Model and CLI:** `claude-sonnet-5-5` and CLI 2.1.317 throughout.
- **Calls:** 1,199 of 1,200 planned were made and 1,197 were answered. The CLI estimated $76.47 in nominal cost; usage was billed to the subscription.
- **Attempts:** 1,203 charged against the cap of 1,320.
- **Segment s1:** stopped at the usage limit after 512 conversations. Two technical failures (`exit 1:`) are excluded under the missing-data rule:
  - an A1 d3 main probe;
  - a PAER11 d5 foil.

  The main probe of that PAER11 conversation was **never executed**. The frozen runner stops at the third failure and does not re-run a partially answered conversation, so that probe is missing data. It was not re-run (`docs/h8_deviation_log.md`).
- **Segment s2:** resumed at index 512 after the author confirmed the limit had reset. It made 474 calls with 0 failures.
- **Parsing:** 0 invalid answers. The valid-only sensitivity analysis gives the same four decisions for both models.

## Reduced primary tests [H8-R exploratory]

| test | Claude Sonnet 5.5 | GPT-6 Astra (same 840 conversations) |
|---|---|---|
| **R1** PAER v1.1 − S0, J at d5 | +0.000 [−0.067, +0.067]; p(Holm) 1.00 → **CONTRADICTED (deficit not repaired)** | +0.367 [+0.167, +0.583]; p(Holm) 0.031 → **SUPPORTED** |
| **R2** S0, BA(d5) − BA(d3), role-matched | −0.042 [−0.075, −0.017]; p(Holm) 0.19 → **CONTRADICTED** (within ±0.10); floor effect, see below | −0.017 [−0.092, +0.067]; p(Holm) 1.00 → **CONTRADICTED** |
| **R3** PAER v1.1 − E, J, d3 and d5 pooled | +0.200 [+0.083, +0.325]; p(Holm) 0.062 → **INCONCLUSIVE** | 0.000 [0, 0] → **MATCHED** |
| **R4** PAER v1.1 − A1, J, d3 and d5 pooled | +0.050 [0.000, +0.108]; p(Holm) 0.50 → **MATCHED** (within ±0.20) | 0.000 [0, 0] → **MATCHED** |

Figure: `paper/figures/fig_h8r_results.{pdf,svg,png}`. Data: `paper/figure_data/h8r_results.csv`. Full tables: `docs/h8r_tables.md`.

## What Claude does (descriptive, secondary)

Mean J by arm and depth. Early correction. The asked agent is the recipient at both depths.

| arm | J at d3 | J at d5 | foil accuracy (d3 / d5) | GPT J at d3 / d5 |
|---|---|---|---|---|
| S0 standard | 0.117 | 0.033 | 1.00 / 1.00 | 0.667 / 0.633 |
| PAER v1.1 | **1.000** | **0.033** | 1.00 / 1.00 | 1.000 / 1.000 |
| E hint | 0.600 | 0.033 | 1.00 / 1.00 | 1.000 / 1.000 |
| A1 no ledger | 0.933 | 0.000 | 1.00 / 1.00 | 1.000 / 1.000 |

1. **Every method collapses at depth 5.**
   - At d3, PAER v1.1 repairs Claude's deficit completely. PAER v1.1 − S0 at d3 is +0.883 [+0.817, +0.950], close to the H6 anchor.
   - At d5, Claude answers the value instead of UNKNOWN in 57 of 59 PAER11 m-cell probes. It does the same in 29/30 under E, 30/30 under A1, and 58/60 under S0.
   - Accuracy in cell p and on the d−1 foils is 1.0 everywhere. So the failure is pure **over-attribution at depth 5**: Claude does not answer "value" indiscriminately, and it localizes depth 4 correctly in the same histories. **[Withdrawn: see Erratum E1.]**
   - Claude − GPT J at d5 is −0.967 [−1.000, −0.917] for PAER v1.1, −0.967 for E and −1.000 for A1. At d3 the PAER v1.1 difference is 0.000.
2. **R2 "CONTRADICTED" is a floor effect, not evidence that depth is free.**
   - Unscaffolded Claude (S0) already fails at d3: acc_m is 0.117. So BA can fall by at most about 0.06 when depth rises.
   - The role-matched depth effect shows clearly in the scaffolded arms. PAER v1.1 BA falls from 1.000 at d3 to 0.517 [0.500, 0.542] at d5.
   - That contrast was not a pre-specified primary, so it is reported as secondary and descriptive.
3. **R3 and R4 are driven by d3 alone.**
   - At d3, PAER v1.1 − E is +0.400 [+0.167, +0.633] and PAER v1.1 − A1 is +0.067 [0.000, +0.167].
   - At d5, all scaffolds are equal at the floor: both differences are 0.000 / +0.033.
4. **How the failure reads in the answers** (descriptive keyword count, not pre-specified).
   - In 55 of the 57 wrong PAER11 d5 answers, Claude *explicitly notes* the missing last message **[overstated: see Erratum E2]**. It then dismisses it as affecting only "whether each of us knows the other got the last message", not "what anyone believes about the value".
   - Typical ending: "Two acknowledgments are missing … neither changes the value at any level."
   - So Claude sees the loss but flattens the nested belief to the first-order fact. The scaffold's ledger is followed, but its consequence for the outermost belief level is not applied.
5. **Hysteresis at d5** (secondary, unadjusted).
   - BA(S0\|b) − BA(S0\|a) = −0.017 [−0.042, 0.000], CONTRADICTED within ±0.10.
   - The placebo is +0.017.
   - This is uninformative: S0 is at the floor in both layouts.

## Answers to the H8-R questions (exploratory)

| question | Claude Sonnet 5.5 | GPT-6 Astra |
|---|---|---|
| Does PAER v1.1 help at genuine depth 5? | **No.** Not at all (R1 = 0.000), although it is perfect at d3. | **Yes** (R1 +0.37). All scaffolds reach the ceiling. |
| Does depth 3 → 5 hurt with roles matched? | **Yes, under every scaffold** (PAER v1.1 BA 1.00 → 0.52). For S0 the test is uninformative because of the floor (R2). | **No** (R2 −0.02). |
| PAER v1.1 vs E and A1? | Better than E at d3 (+0.40); about equal to A1 at d3. All are equal at the d5 floor. | All equal at the ceiling. |
| Certified-depth and foil accuracy | Foils 1.00, cell p 1.00. The error is depth-specific over-attribution. At d5 the foils are uninformative because Claude answers a value almost everywhere (Erratum E1). | Foils 1.00. |

**Conclusion [H8-R exploratory].** The PAER v1.1 repair that works for Claude at depth 3 (H6, and here) **does not transfer to depth 5**: Claude falls back to the unscaffolded floor. GPT-6 Astra is at the ceiling with any scaffold.

## Limitations

- **Exploratory status.** This is a reduced design with its own frozen rules. It is not the confirmatory H8a–H8d. Depth 4 (role-confounded), PAER v1.0, layout b at d3 and replicate r2 are absent.
- **Power.** The design was powered for H6-sized effects (`docs/h8r_design.md`). The observed effects are far larger, or exactly at the floor or ceiling. With 15 families, the CIs remain family-level.
- **The keyword count in point 4** is a heuristic, not pre-specified, and is reported only descriptively.
- **Missing data.** One main probe (a PAER11 d5 m cell) is missing, and two calls failed. These cannot change any decision: 57 of the 59 answered PAER11 d5 m-cell probes were wrong.
- **Stateless calls on oracle-scripted histories.** The results are for one CLI version and one model snapshot.

## Files

- **Raw data:**
  - `results/h8r_claude_s{1,2}_{raw,sessions}.jsonl`;
  - the per-segment manifests and logs;
  - `results/f2r_invocation_ledger.jsonl`.
- **Integrity:** `scripts/h8r_integrity.py`, `results/h8r_claude_integrity.txt`.
- **Analysis:** `scripts/h8r_analyze.py` → `results/h8r_analysis.json`, `docs/h8r_tables.md`, `results/h8r_export/h8r_calls.csv`.
- **Figure:** `fig_h8r_results`, generated by `paper/figure_scripts/figs_h8.py`.

## Erratum (2026-11-25, offline failure analysis H8-F, `docs/h8f_failure_analysis.md`)

No number or decision above changes. Two interpretations are corrected, and the original text is kept above for the record.

**E1. Foil accuracy at depth 5 does not show localization.**
- At depth 5, Claude answers a value in 97–100% of m-cell main probes under every method.
- A constant "always the value" strategy is correct on every p cell and every depth-4 foil. So perfect foil accuracy at d5 is what that strategy would produce, and is no evidence that Claude places the missing link one level down.
- The joint score (main UNKNOWN and foil value in the same history) is 0.00–0.03 at d5.
- The claim "it localizes depth 4 correctly in the same histories" is withdrawn. At d3 the foils remain informative: PAER v1.1 joint 1.00.

**E2. "55 of 57 explicitly note the missing last message" was too broad.**
- The quick keyword count matched any "lost", "missing" or "not observed" anywhere in the text.
- The validated coding (held-out agreement with blind hand coding 13/16, κ 0.48) gives, for the 57 wrong PAER v1.1 d5 answers:
  - 86% mention the missing last link;
  - at least 63% infer a loss;
  - 68% declare it irrelevant to the value;
  - **5% carry the doubt into the other agent's perspective**, against 97% of correct depth-3 answers.
- The qualitative reading ("seen, then dismissed") stands for most answers. A minority, at most 35%, do not infer a loss at all.

