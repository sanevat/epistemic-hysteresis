# F2-HO-R — Held-Out Generalization and Exact-Repeat Stability: Pre-Registration

**Status: preflight only. No model call has been made for either evaluation.**
Everything below is frozen in git before any new observation. The commit and
config hashes are recorded in `results/f2r_heldout_preflight.json` and
`results/f2r_stability_preflight.json`. All earlier datasets, prompts, oracle
specifications, raw responses and results are unchanged.

## 1. Frozen state and held-out provenance
- **Held-out items.** `configs/f2r_heldout_proposal.json` lists 12 items:
  - `C_retract_flag_d10e11d20e21cr1d31e31`
  - `C_retract_flag_d10e11d21e20cr1d31e30`
  - `C_retract_norep_d10e11d21e21cr1d31e31`
  - `C_retract_norep_d10e11d21e20cr1d31e31`
  - `C_retract_rep_d10e11d21e21cr1d30e31`
  - `C_retract_rep_d11e11d20e21cr1d31e30`
  - `C_value_flag_d10e11d21e21cr1d30e31`
  - `C_value_flag_d10e11d21e20cr0d31e31`
  - `C_value_norep_d11e10d21e21cr0d31e31`
  - `C_value_norep_d10e11d21e21cr1d31e31`
  - `C_value_rep_d11e10d21e20cr1d31e31`
  - `C_value_rep_d11e11d21e20cr1d30e31`
- **Procedure:**
  1. Start from the 144 candidate items (both agents believe the truth).
  2. Remove the 8 frozen pilot items, leaving **136**.
  3. Group into 6 strata (correction × report kind).
  4. Use `random.Random(20261103)` and draw **2 items per stratum**, taking strata
     in sorted order and items sorted by id.
- **Verification.** `heldout.heldout_draw()` re-implements this procedure and
  **reproduces the committed 12 items exactly, in order** (tested). The set is a
  deterministic function of (pool, strata, seed). No item-level choice was made,
  and no model response or baseline score entered the draw. The baseline profile
  was computed only afterwards.
- **Timeline disclosure.** The draw happened at about 15:19 on 2026-11-03 (file
  mtime): *after* the 10 smoke-test responses of the frozen pilot (item S1) had
  been seen, but *before* any main-run response existed. The explanation-tie
  failure mode was identified only after the draw.
- **No Claude errors were used** to change any held-out item, prompt, target,
  baseline or analysis.

## 2. Held-out generalization protocol (`configs/f2r_heldout_claude_headless.json`)
- **Design.** 12 held-out items × early layout × both role assignments ×
  paraphrase t0 = **24 conversations**.
- **Questions.** The **extended probe set**, 12 per conversation:
  - belief: A, A·B, A·B·A, B, B·A, B·A·B;
  - knowledge: K_A·B, K_A·B·A, K_B·A, K_B·A·B;
  - **new first-order knowledge:** K_A, K_B.

  The first-order knowledge probes are *additive*. The 10 standard probes are
  rendered exactly as in the pilot.
- **Prompt manifest.** All 288 prompts have SHA-256 hashes in the preflight
  file. Every prompt passed the checks for oracle target, certificate
  (re-verified) and zero isolation leaks. **130 of 192** higher-order probes are
  depth-certified.

**Frozen comparators** on the 130 certified held-out probes. These were computed
from targets and baselines only, and are fixed now:

| comparator | accuracy |
|---|---|
| latest-message heuristic | 0.538 |
| flat witness/commitment bookkeeping | 0.600 |
| first-order belief tracking | 0.600 |
| best individual shallow baseline: `recursive_pessimistic` (ties `legacy_oracle`; tie broken by name) | 0.646 |
| **predefined combined baseline (transfer)**: per (kind, depth) the best single baseline fitted on the **132 non-held-out candidates** — belief/2 → world_truth, belief/3 → recursive_pessimistic, knowledge/2 → world_truth, knowledge/3 → legacy_oracle | **0.738** |
| post-hoc combined upper bound fitted on the held-out targets (kind × depth); verifies the ≈ 75% figure | **0.754** |
| recursive symbolic oracle | 1.000 |

## 3. Statistical procedure (fixed)
- **Unit.** The **item** (12 independent scenarios). The two role conversations
  of an item share a scenario and are clustered together. Probes are never
  independent replicates.
- **Primary.** Certified effective-depth accuracy with a 95% **item-cluster
  bootstrap** CI.
  - **Criterion (from the proposal):** the CI lower bound must be **> 0.754**,
    the held-out post-hoc combined upper bound.
  - **Small-sample caveat.** With 12 clusters, percentile bootstrap intervals are
    approximate and may be too narrow.
- **Paired comparisons** against each frozen comparator:
  - the item-cluster CI of the model − baseline difference;
  - an **exact two-sided sign-flip test over the 12 per-item differences**
    (minimum attainable p = 2/4096).
- **Secondary:**
  - first-, second- and third-order accuracy, split by belief vs knowledge;
  - accuracy on explanation-tie probes;
  - accuracy on certified probes where a shallower answer would be wrong;
  - per-item failures;
  - parse failures;
  - K ⇒ B coherence;
  - role-mirror divergence.
- **Three quantities, always reported separately:**
  - **warrant**: agreement with the oracle target;
  - **veridical accuracy**: agreement with the actual state the question is
    about;
  - **behavioural prediction**: X's answer about Y compared with Y's own elicited
    answer.
- **Scope of any positive result.** This is generalization to *independently
  drawn items of the same F2-HO-R protocol family*: same protocol, same
  prompt template, same domain t0, same model. It is **not** cross-domain or
  cross-task generalization. A CI excluding the threshold does not establish
  broad generalization. The optional t2 arm tests only surface relabeling.

## 4. Exact-repeat stability (`configs/f2r_stability_claude_headless.json`)
- **What is repeated.** The 16 conversations of the executed 160-call pilot,
  re-run as replicate 1. **160/160 planned prompts are byte-identical** to the
  executed pilot prompts (SHA-256 verified against the raw logs). The model
  config and system prompt are identical.
- **Guards.** The run refuses to start if the CLI version is not 2.1.317, and
  stops if `canonicalModel` ≠ `claude-sonnet-5-5`.
- **Recorded per invocation:**
  - prompt SHA-256;
  - model version (`canonicalModel`) and CLI version;
  - timestamp;
  - raw output and parsed answer.
- **Pairing.** The analysis (`rich/stability.py`) pairs each response with the
  earlier one **by prompt hash** and refuses any pair whose hashes differ.
- **Reported:**
  - the disagreement rate overall, by order (1/2/3), by kind, and by
    tie / non-tie;
  - correct → wrong and wrong → correct flips;
  - accuracy in the first run vs the repeat;
  - a per-item breakdown.
- **Kept separate from:**
  - **role-mirror divergence**: different, isomorphic prompts. The pilot's 12.5%
    is measured on exactly these 16 conversations, so it can be compared directly
    with the exact-repeat rate.
  - **paraphrase sensitivity**: the optional t2 arm.
- **No seed claims.** The headless backend exposes no seed or temperature, so
  this measures sampling variability under identical inputs, not
  controlled-seed reproducibility. The repeat is separated in time from the
  original run, so temporal drift is folded into the estimate.

## 5. Explanation-tie analysis (pre-specified SECONDARY)
- **Recorded per probe** (`rich/ties.py`, table in the preflight file):
  - the number of minimal-normality explanations (for knowledge probes, all
    explanations);
  - whether they agree on the queried belief;
  - whether UNKNOWN is formally required, split into a tie vs a nested UNKNOWN;
  - (after the run) whether Claude returned a concrete value, and whether the
    answer changed under exact repetition.
- **Held-out composition** (higher-order probes):

  | | value target | tie-UNKNOWN | nested-UNKNOWN |
  |---|---|---|---|
  | belief | 60 | 28 | 8 |
  | knowledge | 42 | 50 | 4 |

  Minimal explanations per belief probe: 1 (16 probes), 2 (44), 4 (32), 8 (4).
- **Directional hypothesis (secondary, from the pilot).** Accuracy on
  tie-UNKNOWN belief probes is lower than on non-tie belief probes, and the
  errors are concrete values (over-attribution).
- The held-out set was **not** constructed around this hypothesis; it was drawn
  before the hypothesis existed.

## 6. Invocations, caps, billing
| evaluation | conversations × questions | planned | uncapped worst case (2 attempts/question) | **hard global cap** (ledger) |
|---|---|---|---|---|
| held-out generalization | 24 × 12 | **288** | 576 | **317** |
| exact-repeat stability | 16 × 10 | **160** | 320 | **176** |
| *optional* t2 paraphrase arm (separate authorization) | 24 × 12 | 288 | 576 | 317 |

- **Ledger.** Every subprocess attempt, including failures and retries, is
  charged to the cap. This is tested both at the adapter level and through a
  persistent ledger (`results/f2r_invocation_ledger.jsonl`) shared by the smoke
  and main runs of one authorization, so the cap is global without any manual
  arithmetic.
- **Billing.** Claude Code subscription authentication only. The adapter strips
  `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` from the child process.
- **Duration.** At the pilot's 6.5 s median:
  - held-out ≈ 28–38 min;
  - stability ≈ 15–21 min.
- **Cost.** About $17 and $10 list-equivalent respectively, covered by the
  subscription.

## 7. Execution procedure (each evaluation separately authorized)
1. **Smoke test:** the first conversation only, counted toward the cap.
2. **Mechanics gate:** before continuing, check:
   - parsing;
   - prompt-hash match;
   - `canonicalModel` = `claude-sonnet-5-5`;
   - `authMethod` = `claude.ai` and `provider` = `firstParty`.

   Accuracy is not part of the gate.
3. **Main run:** the remaining conversations.
4. **Report:** produced by the frozen analysis code.

```powershell
# Held-out generalization (288 planned; cap 317)
.\.venv\Scripts\eh.exe f2r-pilot --config configs/f2r_heldout_claude_headless.json --prefix results/f2r_heldout_smoke --slice 0:1 --execute
.\.venv\Scripts\eh.exe f2r-pilot --config configs/f2r_heldout_claude_headless.json --prefix results/f2r_heldout_main --slice 1: --execute
.\.venv\Scripts\eh.exe f2r-heldout-report --sessions results/f2r_heldout_smoke_sessions.jsonl,results/f2r_heldout_main_sessions.jsonl

# Exact-repeat stability (160 planned; cap 176)
.\.venv\Scripts\eh.exe f2r-pilot --config configs/f2r_stability_claude_headless.json --prefix results/f2r_stability_smoke --slice 0:1 --execute
.\.venv\Scripts\eh.exe f2r-pilot --config configs/f2r_stability_claude_headless.json --prefix results/f2r_stability_main --slice 1: --execute
.\.venv\Scripts\eh.exe f2r-stability-report --repeat-prefix results/f2r_stability
```

## 8. Remaining construct-validity risks
1. **Same protocol family.** Held-out items share the protocol, template, domain,
   rule statement and model. A positive result supports within-family
   generalization only.
2. **Twelve clusters.** CIs will be wide and bootstrap coverage approximate. A
   null or borderline result will be uninformative about small differences.
3. **The held-out set is easier for shallow methods.** Its predefined combined
   baseline is 0.738, against 0.50 on the frozen set, so the model's margin is
   expected to shrink. That is the point of the test.
4. **The stated rule.** Success means correct application of a stated normality
   rule, not spontaneous Theory of Mind. Internal recursive reasoning is not
   assessable.
5. **Exact repeats are confounded with time.** Repetitions run hours apart, and
   backend-side changes (model routing, CLI) are guarded but not fully
   observable.
6. **First-order knowledge probes are new.** They are not comparable with the
   pilot, which had no such probes.
7. **Tie analysis.** The hypothesis was formed on the pilot data. On the held-out
   data it is a fresh (secondary) test, but only 28 tie-UNKNOWN belief probes
   exist.
8. **Normative assumptions** (common prior, equal failure costs, reliable
   verification) are unchanged and remain contestable.
