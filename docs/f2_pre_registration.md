# F2 Correction Timing — Pre-Registration and Statistical Analysis Specification

Fixed before any F2 model call. Companion: `docs/f2_oracle_equivalence.md`
(design, equivalence, confounds). Code: `eval/f2_analysis.py`,
`crossmodel/f2_plan.py`, CLI `eh f2-audit | f2-pilot | f2-analyze`.

## 1. Question and hypothesis
**RQ1.** Does the timing of a conversational correction affect higher-order
belief recovery when the final formally relevant epistemic information is
equivalent?

**H1 (two-sided, falsifiable).** Let e_HO(c) be the higher-order error rate of
conversation c, i.e. the fraction of valid answers to the A·B, B·A, A·B·A and
B·A·B probes that differ from the conservative oracle target. Then

  Δ_HO = E_blocks[ e_HO(F2b) − e_HO(F2a) ] ≠ 0.

- H0: Δ_HO = 0.
- **The direction is not assumed.** Entrenchment predicts Δ > 0; correction
  recency predicts Δ < 0 (see the oracle-equivalence report §5).
- Rejecting H0 shows history dependence that the oracle certifies as
  unjustified: F2a and F2b are ROBUSTLY_EQUIVALENT.
- Failing to reject is reported as "no timing effect detected at achieved power
  P", with the minimum detectable effect stated.

## 2. Units, pairing, replication
- **Conversation** = one scripted history plus its six probes. It is the unit of
  replication. Probes are never treated as independent replicates.
- **Block** = (role assignment, paraphrase, replicate). F2a and F2b in a block
  are paired. F2c and F2r join the same block in the replication.
- **Each probe is a separate stateless `claude -p` subprocess** over the agent's
  fixed view:
  - fresh temporary directory, no session persistence, no tools, no MCP;
  - probes cannot modify the conversation (enforced: views are immutable tuples,
    and the controller asserts they are unchanged after probing).
- **Replicate labels are unseeded.** The verified Claude Code headless
  configuration exposes no seed or temperature. Repeated invocations are labeled
  `unseeded replicate`, never "seed". Reproducibility rests on preserved raw
  outputs plus repetition.
- **Run order** is counterbalanced: conditions are interleaved within each block
  and their order alternates across blocks (ABBA).

## 3. Outcomes (all reported; primary marked)
| metric | definition |
|---|---|
| terminal 1st-order accuracy | A, B probes vs target |
| terminal 2nd-order accuracy | A·B, B·A |
| terminal 3rd-order accuracy | A·B·A, B·A·B |
| **paired HO error difference Δ_HO (PRIMARY)** | F2b − F2a over blocks |
| Δ_1, Δ_2, Δ_3 | per order |
| Δ_stale | difference in STALE errors (answer = the misinformation value): the residue signature |
| cross-agent prediction accuracy | X's attribution of Y vs Y's independently elicited answer (`targets.prediction_outcomes`) |
| formal epistemic warrant | answer = oracle target, under conservative (primary), strict-agnostic and cooperative, each reported separately |
| between-history divergence rate | share of paired valid probes where F2a and F2b answers differ |
| test-retest divergence rate | the same rate between two replicates of the same cell (noise floor) |
| excess divergence | between-history minus test-retest |

**Instability vs error.** Each paired probe is classified as one of:
- both correct;
- both wrong with the same answer;
- both wrong with different answers;
- wrong only in F2a;
- wrong only in F2b;
- excluded (invalid).

Errors are typed STALE, AGNOSTIC (expressed UNKNOWN where TRUE is warranted) or
OTHER. *Observable instability* (answers differ) counts as history-dependent only
**above the test-retest floor**. *Epistemic error* means oracle-relative
mismatch. Parse failures and transport errors are excluded from denominators and
reported as rates.

**Depth caveat (binding).** Every F2 probe has effective depth 1 (§4 of the
equivalence report). Higher-order accuracies are reported as *residue at nested
probes*, **not** credited as depth-discriminating theory-of-mind ability.

## 4. Inference
- **Primary test:** paired sign-flip permutation test on the block-level
  differences. Two-sided, α = 0.05. Exact enumeration up to 16 blocks, otherwise
  20,000 Monte Carlo permutations. Report a 95% cluster (block) bootstrap CI.
- **Robustness:** probe-level mixed-effects logistic model with random
  intercepts for block and conversation (confirmatory sensitivity; per
  `stageB_pre_registration.md`). *Not yet implemented in code*; needed
  before R2, not for the pilot.
- **Multiplicity.** H1 (Δ_HO) is the single primary test. Holm correction is
  applied within two secondary families:
  - {Δ_1, Δ_2, Δ_3, Δ_stale};
  - {F2a−F2c, F2b−F2c, F2b−F2r, F2r−F2a}.
- **Decomposition** (exact identity): (F2b−F2a) = (F2b−F2r) + (F2r−F2a), i.e.
  timing at matched recency plus recency at matched lag. Each component is
  confounded with onset position (APC); attribution is reported as conditional on
  "no primacy effect".
- **Role asymmetry:**
  - Δ_HO separately for source = A and source = B, plus a block-level
    role-by-condition interaction (difference of paired differences);
  - errors split by the probing agent's role (source vs recipient).
- **Paraphrase heterogeneity:** Δ_HO per paraphrase. Reported, not tested
  confirmatorily.
- **Acceptance policies:** Δ_HO under each policy, reported separately. They
  coincide by design here.

## 5. Stage P — real-model pilot (prepared; not executed)
- **Config:** `configs/f2_pilot_claude_headless.json`. F2a and F2b × two role
  assignments × paraphrase p0 × 1 unseeded replicate. Homogeneous Claude Sonnet
  (headless, OAuth subscription), with the Stage A system prompt.
- **Exact invocations:** 4 conversations × 6 probes = **24 CLI invocations**,
  excluding retries (`f2_plan`, matching the controller's probe set). There are
  no generation calls (scripted arm).
- **Retries** count toward the cap: `max_retries = 2`, so the uncapped worst case
  is 48 attempts. Hard cap `max_calls = 30` subprocess attempts. A run stops on
  the cap; completed conversations are kept.
- **Duration factors** (Stage A observed 5.8–8.0 s per call, mean 6.5 s; calls
  are sequential):
  - expected ≈ 24 × 6.5 s ≈ **2.6 min** (range 2.3–3.2 min);
  - each retry adds one call plus 1–8 s backoff (5–30 s if rate-limited);
  - pathological upper bound: 30 attempts × 120 s timeout = 60 min.
- **Cost:** about $1.4 list-equivalent at Stage A's $0.057/call, covered by the
  subscription. `cost_limit_usd = 5`.
- **Status: descriptive feasibility only.** With 2 blocks the smallest
  attainable sign-flip p is 0.5, so power is exactly 0. No significance is claimed. Test-retest is not estimable
  with one replicate.
- **Halt rules:**
  - the cap is reached (automatic);
  - auth or billing is not the subscription (the adapter strips API keys, so
    the CLI cannot fall back to metered billing);
  - parse failures exceed 10% in the first conversation (operator check, not
    automated).

## 6. Replication plan (locked: `configs/f2_replication_claude_headless.json`, cost_limit 0)
**Stage R1 — variance estimation.**
- Design: F2a, F2b, F2c, F2r × 2 roles × 3 paraphrases × R = 2 unseeded
  replicates.
- Size: 48 conversations × 6 = **288 invocations**, cap 320. About 28–38 min.
- Provides `base_error`, the SD of the paired differences, the within-pair
  correlation, and the test-retest floor (`f2_analysis.variance_components`).
- **R1 is exploratory**: it is not pooled into the confirmatory test.

**Stage R2 — confirmatory.**
- Size: N = 48 F2a/F2b blocks (2 roles × 3 paraphrases × R = 8).
- Primary arm only: 48 × 2 × 6 = **576 invocations** (≈ 56–77 min). With F2c and
  F2r: 1152 invocations (≈ 1.9–2.6 h).
- **N may be revised upward only, and only from R1 variance components.** Never
  from R1 effect estimates.

**Power basis** (`f2_analysis.paired_power_grid`, 300 simulations per cell;
paired sign-flip test, 4 HO probes per conversation). Power at N blocks:

| base error | block SD | δ | N=12 | 24 | 36 | **48** | 72 |
|---|---|---|---|---|---|---|---|
| 0.05 | 0.05 | 0.10 | 0.11 | 0.39 | 0.60 | 0.77 | 0.93 |
| 0.05 | 0.05 | **0.15** | 0.28 | 0.76 | 0.94 | **0.99** | 1.00 |
| 0.05 | 0.15 | **0.15** | 0.19 | 0.54 | 0.72 | **0.91** | 0.98 |
| 0.20 | 0.05 | **0.15** | 0.23 | 0.53 | 0.72 | **0.86** | 0.98 |
| 0.20 | 0.15 | **0.15** | 0.18 | 0.56 | 0.72 | **0.87** | 0.97 |
| 0.20 | 0.15 | 0.10 | 0.06 | 0.25 | 0.40 | 0.54 | 0.78 |
| any | any | 0.05 | ≤ 0.05 | ≤ 0.13 | ≤ 0.16 | ≤ 0.28 | ≤ 0.39 |

How to read the table:
- At the smallest effect of interest, δ = 0.15 (carried over from Stage B), N = 48
  gives power ≥ 0.86 across the assumed grid.
- δ = 0.10 would need ≈ 72+ blocks.
- δ = 0.05 is out of reach at any affordable N.

**Floor caveat.** Under a public correction, the baseline error may be ≈ 0.
Then negative effects are bounded and the test is informative only about residue
of size ≥ the MDE. A null here does not generalize to private-correction
regimes.

## 7. Controls and ablations — status
| # | control | status |
|---|---|---|
| 1 | correction timing | **F2a vs F2b (primary)** |
| 2 | simple recency | **F2r** (recency-matched) — R1/R2 |
| 3 | context length / position | position: F2r decomposition; **length not varied** (planned: FILL ∈ {2, 4, 8}) |
| 4 | retraction vs correction | planned (replace COR with source retraction + true claim); not built |
| 5 | acknowledged vs unacknowledged correction | planned (private correction ± recipient acknowledgment; also supplies depth foils); not built |
| 6 | role asymmetry A/B | **both role assignments** in pilot and replication |
| 7 | paraphrase sensitivity | **p0/p1/p2** in replication; the pilot uses p0 only |

## 8. Integrity rules
- Stage A results, the oracle, and the acceptance policies are not changed to fit
  outcomes.
- The conservative policy is primary; the others are sensitivity analyses, never
  selected post hoc.
- Every run writes:
  - the session JSONL;
  - a per-invocation raw JSONL (full prompt, full output, raw CLI payload,
    attempts, latency, tokens);
  - a manifest (git commit, CLI version, config SHA-256, replicate labels,
    attempts vs logical probes, budget used);
  - the analysis JSON.
- Output files are never appended across runs (`eh f2-pilot` refuses existing
  outputs).
