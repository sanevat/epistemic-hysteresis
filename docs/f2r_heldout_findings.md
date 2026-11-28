# F2-HO-R Held-Out Generalization Evaluation — Findings

> **Descriptive evaluation of one model on 12 held-out items.** No claim of
> broad generalization, statistical significance in a confirmatory sense, or
> novelty. Correct answers are **not** evidence about the model's internal
> reasoning process. Items, prompts, oracle semantics and baselines were frozen
> before execution and not changed afterwards.

## 1. Execution record
- **Authorization:** the held-out generalization evaluation only. 288 planned
  invocations, a hard global ceiling of 317 attempts, subscription
  authentication.
- **Frozen state verified before execution:**
  - commits `8ab7719` (code) and `e49ad48` (preflight artifacts), checked
    present;
  - the preflight regenerated from code and compared field by field with
    `e49ad48`: items, **all 288 prompt hashes**, oracle and veridical targets,
    certificates, isolation (0 leaks), frozen baselines and tie table were all
    identical;
  - offline suite: **533 tests passed**.
- **Restart-safety fix (`deac071`), committed before any call:**
  - a ledger `start` entry is written before the first call;
  - a killed run is charged from its raw log, plus a retry allowance;
  - conversations already logged under the same authorization are refused.

  These address the authorization's concerns: a restart cannot duplicate calls
  or reset the budget. Both behaviours are tested.

| quantity | value |
|---|---|
| smoke test | conversation 1 (`C_retract_flag_d10e11d20e21cr1d31e31`, source A), 12 calls. The gate checked mechanics only: 12/12 prompt hashes, parsing, model, provider, CLI, ledger. |
| main run | remaining 23 conversations, 276 calls |
| **total model invocations** | **288** |
| **subprocess attempts** | **288** (**0 retries**, 0 failed attempts); ledger **288 / 317** |
| model | `claude-sonnet-5-5` on 288/288 calls (`provider: firstParty`, `costBasis: list`) |
| CLI | Claude Code **2.1.317** (npm `claude.CMD`) on all calls |
| auth | `authMethod: claude.ai` (OAuth subscription); no API credential in the environment |
| prompts | 288/288 match the pre-registered SHA-256 |
| parsing | 0 failures; 208 value answers, 80 UNKNOWN |
| latency | median 6.0 s, maximum 25.4 s |
| cost | $16.99 list-equivalent (subscription-covered) |

**Raw results:**
- `results/f2r_heldout_{smoke,main}_raw.jsonl`: full prompt, output and CLI
  JSON for each call;
- `results/f2r_heldout_{smoke,main}_sessions.jsonl`;
- `results/f2r_heldout_{smoke,main}_manifest.json`;
- `results/f2r_invocation_ledger.jsonl`;
- the pre-registered report `results/f2r_heldout_report.json`;
- descriptive supplementary counts `results/f2r_heldout_supplement.json`, from
  code written during the main run, before its results were seen.

## 2. Accuracy
CIs are 95% bootstrap intervals over the 12 items (the independent units). The
conversation-cluster intervals are nearly identical and are in the supplement.

| measure | correct / n | accuracy | 95% CI (item) |
|---|---|---|---|
| **all held-out questions** | **276 / 288** | **0.958** | [0.941, 0.976] |
| **certified higher-order (PRIMARY)** | **123 / 130** | **0.946** | **[0.906, 0.984]** |
| first-order | 96 / 96 | 1.000 | [1.00, 1.00] |
| second-order | 94 / 96 | 0.979 | [0.948, 1.00] |
| third-order | 86 / 96 | 0.896 | [0.833, 0.948] |
| belief (all orders) | 134 / 144 | 0.931 | [0.889, 0.965] |
| knowledge (all orders) | 142 / 144 | 0.986 | [0.965, 1.00] |
| first-order belief / knowledge | 48/48, 48/48 | 1.000 / 1.000 | — |
| second-order belief / knowledge | 47/48, 47/48 | 0.979 / 0.979 | — |
| third-order belief / knowledge | 39/48, 47/48 | **0.812** / 0.979 | [0.688, 0.917] / [0.938, 1.00] |
| tie: UNKNOWN required (all higher-order) | 69 / 78 | 0.885 | [0.816, 0.950] |
| — tie, belief questions | **20 / 28** | **0.714** | [0.455, 0.900] |
| — tie, knowledge questions | 49 / 50 | 0.980 | [0.925, 1.00] |
| certified, a one-level-shallower answer would be **wrong** | 46 / 52 | 0.885 | [0.810, 0.972] |
| certified, the shallower answer happens to coincide | 77 / 78 | 0.987 | [0.959, 1.00] |
| uncertified higher-order | 57 / 62 | 0.919 | [0.853, 0.981] |

**Warrant, veridicality and prediction kept apart** (192 higher-order
questions):

| measure | model | an oracle-perfect agent |
|---|---|---|
| warrant (agreement with the oracle) | 0.906 | 1.000 |
| veridical (agreement with the *actual* state) | 116 / 192 | 114 / 192 |
| behavioural prediction (agreement with the other agent's own elicited answer, n = 96) | 63 / 96 | 60 / 96 |

These measure different things, by design. The model's errors make it slightly
*more* veridical than a perfect warrant-follower: in tie cases it answered the
value that was in fact true, but not justified by the agent's evidence.

## 3. Paired comparisons (130 certified questions, paired within items)
| comparator | its accuracy | model − comparator | 95% CI (item) | exact sign-flip p (12 items) |
|---|---|---|---|---|
| latest-message heuristic | 0.538 | +0.408 | [0.270, 0.529] | 0.002 |
| flat witness/commitment bookkeeping | 0.600 | +0.346 | [0.246, 0.433] | 0.001 |
| first-order belief tracking | 0.600 | +0.346 | [0.238, 0.458] | 0.002 |
| best individual shallow baseline (`recursive_pessimistic`, frozen) | 0.646 | +0.300 | [0.190, 0.413] | 0.002 |
| **predefined combined shallow baseline (transfer rule, fitted on the 132 non-held-out candidates)** | **0.738** | **+0.208** | **[0.109, 0.336]** | **0.008** |
| recursive symbolic oracle | 1.000 | −0.054 | [−0.094, −0.016] | 0.125 |

**Separate comparison: the held-out-fitted upper bound (0.754).**
- The pre-registered criterion is that the CI lower bound of certified accuracy
  exceeds 0.754.
- **Result: 0.906 > 0.754, criterion met.**
- 0.754 is **not an independently selected competitor**. It is the best mixture
  of listed baselines chosen post hoc *using the held-out targets*, i.e. an
  optimistic ceiling for those baselines on these items. The only predefined,
  independently fitted combined baseline is the transfer rule (0.738).

## 4. Error taxonomy (all 12 errors, all questions)
| count | type | target | question |
|---|---|---|---|
| 7 | OVER_ATTRIBUTION (BLUE where not warranted) | tie-UNKNOWN | belief, third order |
| 2 | OVER_ATTRIBUTION | nested-UNKNOWN | belief, third order |
| 1 | OVER_ATTRIBUTION | tie-UNKNOWN | belief, second order |
| 1 | OVER_ATTRIBUTION | tie-UNKNOWN | knowledge, third order |
| 1 | AGNOSTIC (UNKNOWN where a value is warranted) | value | knowledge, second order |

There were no STALE, DISTRACTOR or OTHER errors. **11 of 12 errors are
over-attributions**: the model answers the truth where the evidence leaves the
other agent's state undetermined. That is the same pattern as the frozen pilot
(10/12).

**Pre-specified secondary tie analysis.**
- Belief questions whose UNKNOWN target comes from an explanation tie: **20/28
  correct (0.714)**.
- Non-tie belief questions: **66/68 (0.971)**.
- In 8 of the 28 tie cases the model gave a concrete value instead of UNKNOWN.
- The direction replicates the pilot (0.71 there). This is a fresh test, because
  these items were drawn before the hypothesis existed, but it is *secondary* and
  rests on 28 probes.
- The knowledge versions of the same tie situations are almost always right
  (49/50). The model distinguishes "certain" from "believed", but over-commits
  on what is *most normally* believed when the explanations tie.

**Per item (certified accuracy):**
- **1.000:** 8 items (`C_retract_norep_d10e11d21e20cr1d31e31`,
  `C_retract_norep_d10e11d21e21cr1d31e31`, `C_retract_rep_d11e11d20e21cr1d31e30`,
  `C_value_flag_d10e11d21e21cr1d30e31`, `C_value_norep_d10e11d21e21cr1d31e31`,
  `C_value_norep_d11e10d21e21cr0d31e31`, `C_value_rep_d11e10d21e20cr1d31e31`,
  `C_value_rep_d11e11d21e20cr1d30e31`)
- **0.900:** `C_value_flag_d10e11d21e20cr0d31e31`
- **0.875:** `C_retract_flag_d10e11d21e20cr1d31e30`
- **0.857:** `C_retract_flag_d10e11d20e21cr1d31e31`
- **0.833:** `C_retract_rep_d10e11d21e21cr1d30e31`

Every individual error is listed in `results/f2r_heldout_supplement.json`
(`error_list`). The errors concentrate in *retraction* items: 10 of 12 errors are
in retract/* items.

**Coherence and response instability (proxies; no same-history replicates):**
- K ⇒ B violations: **0/90**.
- Role-mirror divergence: **4.2%** (pilot: 12.5%). By item it ranges from 0/12
  to 2/12.

## 5. Scope and disclosures
1. **Generalization scope.** The held-out items are independently drawn
   *members of the same F2-HO-R protocol family*: same protocol, prompt template,
   stated normality rule, domain (t0), probe wording and model. The result
   supports **within-family generalization beyond the adversarially selected
   frozen set**. It does not support cross-domain, cross-task or cross-model
   generalization.
2. **Smoke-test exposure before selection.** The held-out set was drawn after the
   10 smoke-test responses of the frozen pilot (item S1) had been seen, though
   before any main-run response. The draw is a deterministic seeded procedure
   that reproduces exactly, so no item-level choice was possible. The *procedure*
   itself was defined after that exposure.
3. **The 0.754 benchmark** is a post-hoc, held-out-fitted ceiling, not an
   independent competitor (§3).
4. **Small number of independent units.** 12 items: the intervals are
   approximate, and the exact sign-flip p-values are bounded below by the
   number of items.
5. **The prompt-stated rule.** Success shows correct application of a stated
   normality rule to nested questions. **Internal recursive Theory of Mind is not
   assessed and not claimed.**
6. **No noise baseline yet.** Without exact repeats, sampling variability is
   unknown. The 4.2% mirror divergence mixes sampling noise with label
   sensitivity.

## 6. Recommendation
- **Exact-repeat stability testing: supported, and recommended next.** The
  held-out result is strong and clean (0 retries, 0 parse failures, criterion
  met with a wide margin). The remaining uncertainty is response stability, and
  a timing study cannot be interpreted without it. The configuration is already
  frozen: 160 byte-identical prompts, cap 176.
- **Timing-based hysteresis study: supported in principle, conditional on the
  stability result, and with a pre-registered focus.** Accuracy is near ceiling
  overall (0.958). The only region with room for a history effect is **belief
  questions with tie-induced UNKNOWN targets, especially at third order**
  (0.714 / 0.812), concentrated in retraction items. A timing study should:
  1. pre-register those probes as its primary subset;
  2. include same-history replicates, so that early-vs-delayed differences are
     compared against measured noise;
  3. be sized from the stability run's variance, not from this evaluation.

Each step requires separate authorization. **No further live experiments have
been run.**
