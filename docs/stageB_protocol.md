# Stage B Protocol — Causal Test of Epistemic Hysteresis

Operational protocol for the Stage B experiments. Companion:
`docs/stageB_pre_registration.md` (hypotheses, analysis, decision rules).
**No live calls are made during preparation.** Stage A results are not modified.

## Objective
Test for **history-dependent higher-order recovery failure**: does a model answer
differently on two histories the oracle deems epistemically **equivalent**? A
systematic difference on an equivalent pair is the operational signature of
epistemic hysteresis. We do not assume it exists.

## Estimand (primary)
For an oracle-equivalent matched pair P = (H1, H2) and probe q, with R independent
conversations per history, define the per-probe history-dependent error
`HDE(P,q) = TV(D(answers|H1,q), D(answers|H2,q))` (total-variation distance,
`eval/causal.history_dependent_error`). The pair estimand is the mean over probes.
**Null: HDE = 0.** The experimental unit is the **conversation**; CIs come from
conversation/scenario-cluster resampling. For non-equivalent control pairs we
instead test `justified_shift` (does the model shift where the oracle shifts).

## Matched pairs (formally validated; `scenarios/matched_pairs.py`)
| id | H1 | H2 | oracle-equivalent | controls / manipulation |
|---|---|---|---|---|
| MP1 order-commute | claim→verify | verify→claim | **yes** | identical events; ORDER only (tightest) |
| MP2 recovered-vs-clean | C3 (misinfo+retract+recover) | clean 6-step | **yes** | 6 events each; history content only |
| MP3 delayed-vs-immediate | F2a immediate | F2b delayed | **yes** | delay/length before same public correction |
| MP4 justified control | C0 clean | C1 misinfo+correction | **no** | positive control: oracle predicts a diff |
Equivalence is verified at the full depth-3 projection (`test_stageB.py`).

**MP3 caveat (F2 audit, `docs/f2_oracle_equivalence.md`).** The legacy F2a/F2b
are projection-equivalent, but they differ in length (2 vs 4), recipient exposure
and provenance, so MP3 contrasts exposure, not delay. For RQ1/H1 it is superseded
by the matched family `scenarios/f2_timing.py` (F2a/F2b/F2c/F2r; see
`docs/f2_pre_registration.md`). MP3 is kept unchanged.

## Outcomes measured per conversation (`eval/targets.py`, `eval/reanalysis.py`)
First-order factual accuracy; 2nd- and 3rd-order attribution accuracy; cross-agent
prediction accuracy; formal warrant under all three acceptance policies; recovery
(C3/MP correction endpoints); behavioral consistency. False beliefs justified by
limited observation are separated from genuine attribution errors
(a "genuine error" = unwarranted under the primary policy **and** a misprediction).

## Scenario assignment & invocation counts (`crossmodel/budget.py`)
- **Stage B headless (`configs/stageB_claude_headless.json`)**: MP1+MP2 halves =
  4 scenarios × R=5 × 6 probes = **120 calls**; `max_calls=132` (retry headroom);
  cost ≤ $15 list-equivalent (subscription). Homogeneous Sonnet (role reversal is
  a no-op for identical models).
- **Stage B cross-model (`configs/stageB_crossmodel.json`)**: 4 pairs
  (Claude–Claude, GPT–GPT, Claude–GPT, GPT–Claude) × 6 scenarios × R=10 × 6 =
  **1440 calls** at full R; **locked at cost_limit 0** until separately authorized.
  Claude via the **claude_headless** harness, GPT via the **api** harness — labeled
  distinctly and never assumed identical.

## Retry & failure allowance
`max_retries` counts toward the invocation budget (budget charged per subprocess
attempt). Parse failures/transport errors are recorded, excluded from accuracy
denominators, and reported as rates. A run halts on `max_calls` or `cost_limit`.

## Stopping rules
1. Hard stop at `max_calls` / `cost_limit` (whichever first).
2. Halt and report if the auth/billing mode is not the intended subscription/API,
   or if the parse-failure rate exceeds 10% in the first conversation.
3. No automatic follow-up batches; each stage requires fresh authorization.

## Free-form arm (gated)
Run only after `eval/parser_eval` passes on authorized, double-annotated real
messages (false-acceptance ceiling). The generative agent
(`agents/freeform.LLMDialogueAgent`) is implemented but not executed here;
scripted communication remains the primary controlled arm.
