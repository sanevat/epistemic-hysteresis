# H8-R — reduced, exploratory Claude evaluation of H8 (frozen 2026-11-25; NOT RUN)

- **Status: EXPLORATORY.** H8-R is not the confirmatory H8 evaluation. That remains the full 4,680-call design in `docs/h8_preregistration.md`, frozen at `d0afd5e` (manifest `results/h8_manifest.json`, unchanged).
- **Labelling:** every H8-R result carries the label `[H8-R exploratory]` and never substitutes for H8a–H8d.
- **No model call** has been made for H8-R.

**Why a reduced design.** The author judged the 4,680-call Claude H8 too expensive in time and subscription use (2026-11-25), and asked for a smaller design of about 1,000–1,500 calls, if statistically defensible, with these priorities:
1. genuine depth 5;
2. PAER v1.1 vs S0, E and A1;
3. depth 3 vs depth 5 with matched roles;
4. certified-depth and foil accuracy;
5. direct comparison with GPT H8 on the same families.

## Design: a frozen subset, with no new prompt

`rich/h8r_design.py` selects conversations from the frozen `configs/h8_claude.json`:
- every selected conversation dict is byte-identical to the frozen one;
- the frozen randomized order is preserved;
- every prompt, certificate and oracle target is therefore the H8 one;
- the preflight re-render reproduces all 1,200 prompt sha256 values of the H8 manifest, with 0 isolation leaks;
- PAER v1.0 and v1.1 are unchanged.

| arm | depths | replicates (frozen ids) | foil in the m cells | calls |
|---|---|---|---|---|
| S0\|a (standard, early correction) | 3, 5 | r0, r1 | yes | 360 |
| PAER11\|a (PAER v1.1) | 3, 5 | r0, r1 | yes | 360 |
| E\|a | 3, 5 | r0 | yes | 180 |
| A1\|a | 3, 5 | r0 | yes | 180 |
| S0\|b (delayed correction), secondary | 5 | r0 | no | 60 |
| S0\|a_repeat (exact-repeat placebo), secondary | 5 | r100 | no | 60 |
| **total** | | | | **1,200** (840 main probes + 360 foils) |

**Scope and budget**
- The design covers all 15 families, 3 report variants × 2 role assignments (balanced), and cells p and m.
- **Hard cap: 1,320 attempts.** Ledger `h8r-claude`; Claude Code subscription only.
- **Expected duration:** about 8 s per call, so about 2.7 h. Expect 1–2 usage-limit stops (H6: a stop after about 770–1,070 calls).

**What is left out, and why**
- **Depth 4.** The asked agent is the *source* of the correction there, which confounds depth with role (`docs/h8_depth_role_confound.md`). At d3 and d5 it is the recipient, so the depth contrast is role-matched.
- **PAER v1.0.** For GPT it equalled v1.1 at every depth. It is not among the author's priorities.
- **PAER11\|b and hysteresis at d3.**
- **Replicate r2.**

## Reduced primary tests [H8-R exploratory]

The functions are in `rich/h8r_analysis.py`. Scoring, metrics, the family sign-flip, the 95% family bootstrap and the decision functions are imported unchanged from the frozen `rich/h8_analysis.py`. Holm is applied over R1–R4.

| test | quantity (family level, 15 families) | decision |
|---|---|---|
| **R1** PAER v1.1 vs S0 at genuine depth 5 | J(PAER11, d5) − J(S0, d5) | SUPPORTED / HARM / CONTRADICTED (±0.20) / INCONCLUSIVE |
| **R2** role-matched depth | BA(S0, d5) − BA(S0, d3) | SUPPORTED (deeper is harder) / REVERSED / CONTRADICTED (±0.10) / INCONCLUSIVE |
| **R3** PAER v1.1 vs E | mean over d3 and d5 of J(PAER11) − J(E) | BEYOND / MATCHED (±0.20) / REVERSED / INCONCLUSIVE |
| **R4** PAER v1.1 vs A1 | mean over d3 and d5 of J(PAER11) − J(A1) | as R3 |

R3 and R4 pool d3 and d5 (both role-matched) because power is limited by the number of *distinct prompts*, not by replicates (next section). Their d5-only versions are secondary.

**Secondary analyses** (labelled; descriptive or unadjusted)
- per-depth acc_p, acc_m, BA and J by arm;
- PAER contrasts at d3 and pooled over d3 and d5;
- certified main-probe accuracy, foil accuracy and joint localization, by arm and depth;
- d5 hysteresis, BA(S0\|b) − BA(S0\|a), with the exact-repeat placebo (`decide_hyst`, unadjusted; power-limited);
- error composition and the formal rationalizers;
- valid-only sensitivity;
- **Claude − GPT per family on the identical 840 conversations**, which GPT-6 Astra answered in H8 (descriptive, with CIs).

**Validation on GPT.** Applied to the GPT-6 Astra H8 data restricted to the same 1,200 calls, the reduced analysis reproduces the full GPT conclusions:

| test | GPT-6 Astra on the H8-R subset |
|---|---|
| R1 | +0.367, SUPPORTED |
| R2 | −0.017, CONTRADICTED |
| R3 | MATCHED |
| R4 | MATCHED |

## Simulation-based power (`rich/h8r_power.py`, `results/h8r_power.json`)

**Generative model.**
- Random effects: family (SD 0.5), family × depth (0.3) and family × method (0.3).
- A prompt-level effect, **shared by the exact replicates of a prompt**. This makes repeated questions non-independent and models clustering.
- Each call is a Bernoulli draw, which models the model's instability.
- **Instability calibration** from committed runs, not from any H8 Claude data:
  - Claude Sonnet 5.5 in H6 Part I: identical prompts disagree in 8.9% of pairs; the replicate ICC within (method, target) strata is 0.478.
  - The prompt SD is fitted to ICC 0.48: SD = 3.0, the "calibrated" setting.
  - Sensitivity: ICC 0.20, the lowest Claude stratum: SD = 1.5, "high instability".
  - In H6 Claude data, prompt difficulty is only weakly correlated across S0, E, A1 and PAER (r = 0.04–0.31), so the prompt effect is taken as method-specific.
- **Anchors** (H6 Part I Claude, d3): acc_p 0.99 for every method; acc_m 0.10 (S0), 0.99 (PAER), 0.49 (E), 0.895 (A1).
- **Tests:** the frozen rules at Holm-first α = 0.05/4, with 600 simulations per point.

**Results for the chosen design (1,200 calls).** Each entry is the probability of a decision in the true direction, given as calibrated / high instability.

| test | effect | power | median 95% CI half-width at the H6 anchor |
|---|---|---|---|
| R1 PAER − S0, d5 | H6 anchor (+0.89) | **0.98 / 1.00** | ±0.19 / ±0.13 |
| | +0.30 | 0.38 / 0.84 | |
| | +0.20 | 0.26 / 0.56 | |
| R2 depth d5 − d3 | −0.20 | **0.88 / 0.97** | ±0.11 / ±0.08 |
| | −0.15 | **0.83 / 0.94** | |
| | −0.10 | 0.73 / 0.83 | |
| | 0: P(CONTRADICTED within ±0.10) | 0.25 / 0.93 | |
| R3 PAER − E, d3 and d5 | H6 anchor (+0.50) | **0.95 / 1.00** | ±0.16 / ±0.14 |
| | +0.30 | 0.68 / 0.95 | |
| | +0.20 | 0.47 / 0.81 | |
| R4 PAER − A1, d3 and d5 | H6 anchor (+0.095) | 0.23 / 0.33 | ±0.15 / ±0.11 |
| | +0.30 | 0.71 / 0.96 | |
| | +0.20 | 0.48 / 0.77 | |
| hysteresis d5 (secondary) | −0.20 | 0.79 / 0.91 | ±0.12 / ±0.09 |
| | −0.15 | 0.76 / 0.81 | |

**False-positive rate under the null:** at most 0.013 for every test, design and instability level.

**Why 1,200 and not more.** The alternatives were simulated with the same model (`fig_h8r_design`).
- 1,440 + 120 calls, i.e. R2 for every arm, improves only R3 and R4 at +0.20–0.30, by about +0.1, and leaves R1 and R2 unchanged.
- 1,800 + 120 calls, the full H8 replicates at d3 and d5, adds about +0.1–0.2 at 50% more cost.
- 720 + 120 calls, i.e. R1 everywhere, loses about 0.2 of power on R1 and R2.
- None of these designs can resolve the small effect of A1 at the H6 anchor (+0.095); even the 1,920-call design gives 0.32 / 0.59.
- The limit is the 30 distinct prompts per arm and depth (15 families × 2 roles), not the number of calls.

**Honest power statement.** H8-R can answer the following:
- Is PAER v1.1's large depth-5 effect on Claude present (R1 at the H6-like size)?
- Does depth 3 → 5 cost ≥ 0.15 BA with roles matched (R2)?
- Is PAER v1.1 better than E by a large margin (R3)?
- Does Claude over-attribute at d5, and does it pass the foils?

It **cannot** reliably resolve:
- PAER vs A1 at the H6 gap;
- PAER effects of +0.10–0.20;
- equivalence (CONTRADICTED) of depth under the calibrated instability;
- hysteresis smaller than 0.15–0.20.

Those questions remain for the confirmatory H8.

## Pre-execution verification

`scripts/h8r_verify.py` gives **22 PASS, 0 FAIL** (`results/h8r_preexecution_verification.txt`). The checks include:
- frozen hashes, for H8-R and for the H8 design, which is untouched;
- byte-identical conversations in the frozen order, and pins identical to the frozen Claude config;
- the exact budget;
- only d3 and d5, with the recipient asked;
- balance across families, variants and roles;
- a preflight re-render of all 1,200 prompts: sha256 and targets equal the H8 manifest, 0 isolation leaks, and 840/840 main probes depth-certified;
- GPT answered the same 840 conversations;
- the analysis runs end to end;
- simulated false positives ≤ 0.05;
- 0 attempts charged to the ledger;
- the dry run.

Tests: `tests/test_h8r.py`, 7 passed.

## Run (only after explicit authorization)

```
Start-Process .venv\Scripts\python.exe 'scripts/h8r_run.py','--prefix','results/h8r_claude_s1','--execute' -WindowStyle Hidden -RedirectStandardOutput results\h8r_claude_s1_stdout.log -RedirectStandardError results\h8r_claude_s1_stderr.log -PassThru
```

**Runner behaviour.** `h8r_run.py` first re-checks the H8-R manifest and the H8 manifest. It then runs the unchanged H6 Part I runner, with:
- the crash-safe ledger `h8r-claude`;
- resume after a usage limit with a new prefix `_s2`, `_s3`, …;
- the 3-failure watcher;
- CLI and model drift guards.

**After the run**
1. integrity check;
2. commit of the raw data;
3. `python scripts/h8r_analyze.py`, which writes `results/h8r_analysis.json`, `docs/h8r_tables.md` and the export CSV;
4. figures;
5. report.
