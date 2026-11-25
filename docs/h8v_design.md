# H8-V: validation of PAER v2 on genuinely unseen families (FROZEN pre-registration; NOT RUN)

**Status**
- Frozen offline. No model has been called.
- **Running H8-V requires explicit authorization.**
- Manifest: `results/h8v_manifest.json`.
- Pre-execution verification: `results/h8v_preexecution_verification.txt`.
- Motivation: the H8-F failure analysis (`docs/h8f_failure_analysis.md`).

**What is preserved**
- PAER v1.0 (`rich/paer.py`) and v1.1 (`rich/paer_v11.py`) are frozen and unchanged.
- Every H8 and H8-R file is unchanged (sha256 checked).
- Every earlier result is unchanged.

## 1. Methods compared

| arm | prompt |
|---|---|
| **PAER2** | PAER v1.1 byte-identical, plus the recursive-propagation block (`rich/paer_v2.py`) |
| PAER11 | frozen PAER v1.1 |
| REC | the recursive-propagation block alone, with no ledger, histories or nested-attribution blocks |
| LVL | one generic sentence: "work level by level, using each agent's own observations and explanations" (no carry rule) |
| S0 | standard prompt (floor reference; not in a primary test) |

**The PAER2 block.** It contains:
- one line per level of the asked question, naming the agent of that level (read off the public question);
- an instruction to determine, inside EVERY history kept at one level, the next agent's own observations and fewest-failure histories;
- a general carry rule: in a history where a message or acknowledgment was lost, the agent who did not receive it has its own expected-but-unobserved acknowledgment, so doubt about a late confirmation can become, a few levels deeper, doubt about an earlier link;
- the instruction to answer a value only if it holds in every innermost history.

The block depends only on the question. It is identical in cells p and m, contains no value of the domain, and never says how far the doubt travels.

## 2. Unseen families

All are frozen in `configs/h8v_families.json`.

**Structures.** These are the 15 H3/H4 structures that never appeared in any H8 or H8-R prompt.

| group | structures | why they were not in H8 |
|---|---|---|
| **contrast** (9) | none\_d10e11cr0d31e31; value\_d11e11cr1d31e30; value\_d11e10cr1d31e30; value\_d10e11cr1d31e30; value\_d10e11cr0d31e31; flag\_d11e11cr1d31e30; flag\_d11e10cr1d31e30; flag\_d10e11cr1d31e30; flag\_d10e11cr0d31e31 | 6 because of depth 4 alone; 3 because equalising length with depth 4 needed 4 padding notices at depth 3 (limit 3) |
| **control** (6) | value / flag × d11e11, d11e10, d10e11 with cr1d31e31 | the recipient verified, reported, and received the reply to its report, so the value is justified at every level although the last confirmation is lost |

**Surfaces.** Four new vocabularies, registered additively at run time; `protocol.py` is not edited. None of their words occurs in any earlier config or result file.

| surface | variable | domain |
|---|---|---|
| t11 | bay | MAROON / OCHRE / TEAL |
| t12 | gate | ALDER / LARCH / SPRUCE |
| t13 | tier | BASALT / QUARTZ / SLATE |
| t14 | zone | CAIRO / DUBLIN / QUITO |

**Families.**
- 36 contrast families: every contrast structure on all four surfaces.
- 12 control families: every control structure on two surfaces, each surface used three times.

**Eligibility, re-verified on each family's assigned surface**, with both the frozen oracle and the independent oracle `rich/h8f_oracle.py`:
- **Contrast**, both roles, depths 3 and 5:
  - certified, depth-exact, with a tie in m;
  - early/late bisimilar, with inert padding;
  - p → value, m → UNKNOWN, foil → value.
- **Control:** the value in p, in m and on the foil.

**Limit of "unseen".** These background structures appeared in H3/H4 at depth ≤ 3, in the single-confirmation regime and on old vocabularies. None has appeared in a confirmation chain of length 2 or 3, or on t11–t14.

## 3. Schedule

`configs/h8v_claude.json`, seed 20261126. The order interleaves all arms. Early correction; both roles everywhere; replicate 0.

| block | arms | families | probes | calls |
|---|---|---|---|---|
| d5 contrast | PAER2, PAER11, REC, LVL | 36 | p: main; m: main + foil (depth 4) | 4 × 216 = 864 |
| d5 contrast | S0 | 18 (2 seeded surfaces per structure) | same | 108 |
| d3 guardrail | PAER2 | 36 | p: main; m: main + foil (depth 2) | 216 |
| d5 controls | all 5 arms | 12 | m: main + foil | 5 × 48 = 240 |

**Exact invocation limits** (ledger `h8v-claude`; Claude Code subscription only):

| quantity | value |
|---|---|
| conversations | 912 |
| planned invocations | **1,428** (912 main + 516 foil) |
| authorized attempt cap (= `max_calls`) | **1,571** = ⌈1.10 × 1,428⌉, enforced by the crash-safe ledger across segments |
| worst case without the cap | 2,856 (2 attempts per call), never reachable because the cap binds first |
| pins (identical to H8-R) | `claude-sonnet-5-5`, CLI 2.1.317, same system text |
| expected duration | about 8 s per call, so about 3.2 h. Expect 1–2 usage-limit stops; resume with a new segment prefix |

## 4. Pre-registered analysis

The analysis is in `rich/h8v_analysis.py`, run by `scripts/h8v_analyze.py`, and was frozen before any call.
- **Unit:** the structure (9 contrast structures; 6 for the controls). All surfaces and both roles are averaged within a structure.
- **Statistics:** two-sided sign-flip test and 95% bootstrap (10,000 resamples, seed 0). Holm correction over V1–V3.
- **Missing data:** technical failures are missing; any other non-parsable answer counts as wrong.
- **Metrics:**
  - J = attrib(p, main) − attrib(m, main);
  - joint = main UNKNOWN and foil value, in the same m conversation;
  - control accuracy = correct on the control families' main and foil probes.

| test | contrast (J at depth 5) | decision |
|---|---|---|
| **V1** | PAER2 − PAER11 | SUPPORTED / HARM / CONTRADICTED (CI inside ±0.20) / INCONCLUSIVE |
| **V2** | PAER2 − LVL | BEYOND / REVERSED / MATCHED (±0.20) / INCONCLUSIVE |
| **V3** | PAER2 − REC | same as V2 (does the ledger still matter?) |

**Guardrails.** All three must pass before the headline "PAER v2 repairs depth 5 [H8-V]" can be stated.

| guardrail | condition | protects against |
|---|---|---|
| **G1** | joint localization of PAER2 at d5 ≥ 0.70 | blanket UNKNOWN; the always-value pattern H8-F found |
| **G2** | control accuracy of PAER2 ≥ 0.80, and ≥ that of S0 − 0.10 | a counting shortcut |
| **G3** | PAER2 at d3: acc_p ≥ 0.95 and acc_m ≥ 0.90 | regression where v1.1 works |

The headline holds iff V1 = SUPPORTED and G1, G2 and G3 all pass. Otherwise every result is reported as it is.

**Secondary analyses** (descriptive):
- every arm's acc_p, acc_m, J, joint, control accuracy and UNKNOWN rates;
- per-surface J;
- the H8-F text coding of every answer, with the codebook frozen in `rich/h8f_coding.py`;
- the share of answers that carry doubt to the other agent.

**Controls against trivial strategies.** They are verified offline by feeding synthetic answer sets through the frozen analysis (`rich/h8v_strategies.py`). PAER2 follows the strategy; the other arms stay at the H8-R floor.

| PAER2 strategy | V1 | G1 | G2 | G3 | headline |
|---|---|---|---|---|---|
| oracle (correct everywhere) | SUPPORTED | pass | pass | pass | **repair** |
| always the value | CONTRADICTED | fail | pass | fail | no claim |
| always UNKNOWN | CONTRADICTED | fail | fail | fail | no claim |
| UNKNOWN whenever a confirmation is missing | SUPPORTED | **fail** | fail | pass | no claim |
| UNKNOWN for the depth-d probe of every m cell (counting shortcut) | SUPPORTED | pass | **fail** | pass | no claim |

Two shortcuts reach V1 = SUPPORTED. Only the guardrails stop them, so the guardrails are part of the decision, not decoration.

## 5. Power

`results/h8v_power.json`, 1,000 simulations per point.

**Model.** The H8-R generative model: random effects for structure, depth and method, a prompt-level effect and Bernoulli calls. It has 9 structures and 8 distinct prompts per arm and cell (4 surfaces × 2 roles), with one call per prompt.

**Calibration.**
- Calibrated: Claude's replicate ICC 0.48 (prompt SD 3.0).
- High instability: ICC 0.20 (prompt SD 1.5).
- Comparators sit at the H8-R depth-5 floor (acc_m 0.033) unless stated otherwise; acc_p is 0.99.

**P(significant positive at Holm-first α = 0.05/3, CI above 0)**, given as calibrated / high instability:

| scenario | V1 vs PAER11 | V2 vs LVL | V3 vs REC |
|---|---|---|---|
| null: no arm repairs (false positive) | 0.000 / 0.002 | 0.001 / 0.003 | 0.001 / 0.003 |
| PAER2 +0.3 | 0.29 / 0.65 | 0.33 / 0.64 | 0.30 / 0.65 |
| PAER2 +0.5 | 0.61 / 0.93 | 0.59 / 0.94 | 0.61 / 0.93 |
| PAER2 +0.7 | 0.84 / 0.99 | 0.85 / 1.00 | 0.86 / 0.99 |
| **PAER2 full repair (+0.9, the depth-3 size)** | **0.99 / 1.00** | **0.99 / 1.00** | **0.99 / 1.00** |
| PAER2 full, LVL +0.5 | 0.99 / 1.00 | 0.28 / 0.72 | 0.98 / 1.00 |
| PAER2 and REC both full | 1.00 / 1.00 | 0.99 / 1.00 | P(MATCHED) 0.41 / 0.77 |

**Honest power statement.**
- H8-V will detect a repair of the size PAER v1.1 achieves at depth 3, and a +0.5 partial repair under high instability.
- It cannot reliably detect gains of about +0.3 under the calibrated instability.
- Equivalence (MATCHED) between two successful arms is only 0.41–0.77 likely. A non-MATCHED result there is therefore weak evidence of a difference.
- The structure-level CI uses 9 units, so it is wide. Distinct prompts (surfaces × roles) carry the power, as in H8-R.

## 6. Pre-execution verification

`scripts/h8v_verify.py` writes `results/h8v_preexecution_verification.txt`. It covers:
1. **Frozen files.** Frozen hashes for H8-V; H8 and H8-R files unchanged, including PAER v1.0 and v1.1.
2. **Unseen material.** The families are unseen, and no word of the new vocabularies occurs anywhere earlier.
3. **Eligibility.** It is re-verified on every family's assigned surface, by the frozen and the independent oracle.
4. **Prompts.** The preflight re-render gives 1,428 prompts whose sha256 and targets equal the manifest, with 0 isolation leaks and every certificate verified.
5. **Targets.** The independent oracle equals the frozen target on all 1,428 probes.
6. **The hook is additive.** All 1,200 H8-R prompts re-render unchanged with the H8-V hook installed.
7. **PAER2, REC and LVL blocks.**
   - no domain value;
   - identical in p and m;
   - PAER v1.1 is byte-identical inside PAER2.
8. **Budget, ledger and pins.** The budget is exact, the ledger is at 0 and the pins equal H8-R.
9. **Strategies.** The trivial-strategy table above is reproduced.
10. **Power.** The simulated false-positive rate is ≤ 0.05.
11. **Dry run.** The dry run completes without a model call.

Tests: `tests/test_h8f.py`.

## 7. Run (only after explicit authorization)

```
Start-Process .venv\Scripts\python.exe 'scripts/h8v_run.py','--prefix','results/h8v_claude_s1','--execute' -WindowStyle Hidden -RedirectStandardOutput results\h8v_claude_s1_stdout.log -RedirectStandardError results\h8v_claude_s1_stderr.log -PassThru
```

**Runner behaviour.** `h8v_run.py` refuses to start if any frozen file changed. It then installs the additive hook and runs the unchanged H6 Part I runner, with:
- the ledger and its cap;
- resume after a usage limit with `_s2`, `_s3`, …;
- the 3-failure watcher;
- the drift guards.

**After the run**
1. integrity check;
2. commit of the raw data;
3. `python scripts/h8v_analyze.py --segments s1,...`;
4. report.

**Not run, not started:** H8-V, the full Claude H8, H7 and H3.
