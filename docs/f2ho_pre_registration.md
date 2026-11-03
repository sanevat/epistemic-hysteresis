# F2-HO — Pre-Registration and Analysis Specification

Fixed before any F2-HO model call. Design and validation:
`docs/f2ho_validation.md`. The analysis machinery is shared with F2
(`eval/f2_analysis.py`, `docs/f2_pre_registration.md`). Only the differences and
the F2-HO-specific rules are stated here.

## 1. Question and hypothesis
**RQ1-HO.** When both agents are privately corrected, does the timing of the
correction change *higher-order* recovery, given oracle-equivalent final
epistemic states?

**H1-HO (two-sided).** Let e_HO(c) be the higher-order error rate of
conversation c, i.e. the fraction of valid A·B, B·A, A·B·A and B·A·B answers
that differ from the conservative target. Then

  Δ_HO = E_blocks[ e_HO(HOb) − e_HO(HOa) ] ≠ 0.

H0: Δ_HO = 0. **No direction is assumed.**

## 2. Observed history sensitivity vs statistically supported hysteresis
The following quantities are kept strictly apart in reporting:

| level | quantity | licensed claim |
|---|---|---|
| observed sensitivity | between-history divergence rate, HOa vs HOb | "answers differed" |
| beyond noise | **excess divergence** = between-history rate − **same-history test-retest rate** | "differed more than sampling noise" |
| oracle-relative | Δ_HO (paired error difference) | "timing changed *errors*" |
| statistically supported hysteresis | Δ_HO ≠ 0 at the pre-registered N (sign-flip p < .05, block-bootstrap CI excluding 0) on a ROBUSTLY_EQUIVALENT pair, with the positive control passing | "unjustified history dependence" |

**The positive control is a gate.** On HOc vs HOa the model's modal answer must
shift exactly at the probes where the oracle predicts a shift (A·B and B·A·B,
role-labelled), and not elsewhere. If the aligned rate is below 0.75, the probes
are judged insensitive and a null Δ_HO is reported as uninformative.

## 3. Units and replication
- **Unit:** the conversation (one history + 6 stateless probes).
- **Block:** (role, paraphrase, replicate).
- **Replicates** are labelled `unseeded`: the headless CLI exposes no seed or
  temperature.
- **Noise calibration:** R ≥ 2 same-history replicates **in every cell**, giving
  the test-retest floor per condition.
- **Order:** ABBA-counterbalanced within and across blocks.

## 4. Outcomes
- **Primary:** Δ_HO (conservative).
- **Secondary** (Holm within each family):
  - per-order Δ_2 and Δ_3;
  - per-probe error differences (A·B, B·A, A·B·A, B·A·B);
  - error types per condition. Errors are classified relative to the target, so
    the same answer can be correct in one probe and an error in another:
    - STALE: the misinformation value where it isn't warranted;
    - OVER_ATTRIBUTION: the truth projected where it isn't warranted, e.g.
      "B surely got corrected";
    - AGNOSTIC: UNKNOWN where a value is warranted.
- **Policy sensitivity:** Δ_HO under strict-agnostic and under cooperative,
  reported separately. Cooperative differs only at B·A.
- **Cross-agent prediction accuracy:** reported, but it is **not a correctness
  measure** here. A warranted lag is a misprediction by design.
- **Heuristic-profile diagnostic:** the per-probe error pattern is compared with
  the shortcut profiles listed in the validation doc (§4).
- **Decomposition** (conditional on no primacy effect):
  (HOb−HOa) = (HOb−HOr) + (HOr−HOa).

## 5. Bounded real-model pilot (prepared; not executed)
- **Config:** `configs/f2ho_pilot_claude_headless.json`. Homogeneous Claude
  Sonnet via OAuth subscription, Stage A system prompt.
- **Design:** HOa, HOb, HOc, HOr × 2 role assignments × p0 × R = 2 unseeded
  replicates = 16 conversations.
- **Invocations:** 16 × 6 = **96 CLI invocations**, excluding retries. The
  scripted arm makes no generation calls.
- **Cap:** `max_retries = 2`, so the uncapped worst case is 192 attempts. The
  hard cap is **110 attempts**, retries included.
- **Duration:** about 9.3–12.8 min (5.8–8.0 s per call, from Stage A). Each retry
  adds one call plus 1–30 s of backoff. Pathological upper bound: 110 × 120 s.
- **Cost:** ≈ $5.5–7 list-equivalent, covered by the subscription;
  `cost_limit_usd = 12`.
- **Status: descriptive only.** There are 4 HOa/HOb blocks, so the smallest
  attainable sign-flip p is 0.125 and the power is 0. The pilot estimates
  baseline error, test-retest noise and parse-failure rates.
- **Halt rules:** stop automatically at the cap or the cost limit. The operator
  checks after the first conversation: parse failures must be ≤ 10% and billing
  must be the subscription.

## 6. Replication
**R1 — variance estimation** (`configs/f2ho_replication_claude_headless.json`,
**locked** with cost_limit 0).
- Design: 4 conditions × 2 roles × 3 paraphrases × R = 2.
- Size: 48 conversations = **288 invocations**, cap 320, ≈ 28–38 min.

**R2 — confirmatory.**
- Size: N = 48 HOa/HOb blocks (R = 8) = 576 invocations; 1152 with HOc and HOr.
- Basis: the paired power grid in `docs/f2_pre_registration.md` §6. At a baseline
  error of 0.20 and δ = 0.15, power is ≈ 0.86–0.87.
- F2-HO's baseline error is expected to be higher than F2's (Stage A C1/C2:
  4 of 12 higher-order answers diverged), so the base = 0.20 rows apply.
- N may be revised **upward only**, and only from R1 variance components. R1 is
  not pooled into R2.

## 7. Integrity rules
- The conservative policy is primary.
- Prior results, the oracle and the policies are not changed.
- No post hoc choice of policy, probe subset or heuristic.
- Outputs are never appended across runs.
- Every run writes the session log, per-invocation raw logs (full prompt, output
  and CLI payload), a manifest and an analysis JSON.
