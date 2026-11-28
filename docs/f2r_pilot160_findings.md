# F2-HO-R Construct-Validity Pilot (160 invocations) — Findings

> **Descriptive feasibility pilot.** 16 conversations from one model. No
> statistical significance and no novelty claim. The frozen item set was
> **selected after inspecting shallow-baseline performance** (§5), so exceeding
> the shallow ceiling on it is **not** sufficient evidence of recursive
> reasoning. Oracle definitions and all earlier results are unchanged.

## 1. What was run
- **Authorization:** at most 160 planned invocations, a hard ceiling of 176
  subprocess attempts including retries, and Claude Code subscription
  authentication only.
- **Design:** the 8 frozen F2-HO-R items × early layout × both role assignments
  = 16 conversations × 10 questions (6 belief, 4 knowledge).
- **Not run:** timing comparisons, replicates, free-form communication, other
  model families.
- **Order:**
  1. offline gate (518 tests);
  2. pre-registration commit `57e5590`, which fixed the protocol, all 160 prompt
     hashes and the analysis;
  3. **smoke test**: conversation 1 (S1, source A), 10 calls, counted toward the
     budget;
  4. mechanics gate: parse, isolation, prompt hashes, model and billing;
  5. **main run**: the remaining 15 conversations, with the remaining
     166-attempt cap.

| quantity | value |
|---|---|
| invocations | **160** (10 smoke + 150 main) |
| subprocess attempts | **160** (0 retries; ceiling 176) |
| model | `claude-sonnet-5-5` on all 160 calls (`provider: firstParty`) |
| auth | `authMethod: claude.ai` (OAuth subscription); no API key in the parent environment, and the adapter strips one if present |
| executing CLI | Claude Code **2.1.317** (npm `claude.CMD`) |
| prompts | 160/160 match their pre-registered SHA-256; 0 isolation leaks (pre-flight) |
| parsing | 0 failures, 0 transport errors; an independent re-parse agrees 160/160 |
| latency | median 6.5 s, maximum 15.1 s; main run 1051 s |
| cost | $9.57 *list-equivalent* (`costBasis: list`), covered by the subscription |

**Raw logs:**
- `results/f2r_pilot160_{smoke,main}_raw.jsonl`: full prompt, full output and
  full CLI JSON for each call.
- Sessions: `results/f2r_pilot160_{smoke,main}_sessions.jsonl`.
- Manifests: `results/f2r_pilot160_{smoke,main}_manifest.json`.
- Corrections: `results/f2r_pilot160_manifest_correction.json`.
- Full report: `results/f2r_pilot160_report.json`.

**Two recording defects found and fixed after the run.** The data is
unaffected; the original files are preserved.
1. **Raw-log parse status.** In the raw log, the adapter record's default
   `parse_status: "value"` overwrote the runner's value. The `parsed` field and
   the sessions are correct, as confirmed by the independent re-parse. The field
   order is now fixed.
2. **Manifest CLI version.** The manifest recorded CLI `2.1.29` because its
   version probe called bare `claude`, which on Windows resolved to a different
   WinGet binary. The calls themselves were executed by 2.1.317. The probe now
   resolves the binary exactly as the adapter does. Earlier manifests, such as
   Stage A's "2.1.309", may have been probed the same way and are therefore not
   independently verified.

## 2. Metrics (conversation-cluster bootstrap 95% CIs)
The 10 questions of a conversation are correlated, so conversations are
resampled whole and probes are never treated as independent.

| measure | accuracy | n | 95% CI |
|---|---|---|---|
| first-order | 1.000 | 32 | [1.00, 1.00] |
| second-order | 0.938 | 64 | [0.88, 0.98] |
| third-order | 0.875 | 64 | [0.80, 0.94] |
| all higher-order | 0.906 | 128 | [0.86, 0.95] |
| **certified effective depth (PRIMARY)** | **0.917** | 84 | **[0.87, 0.96]** |
| certified depth 2 / depth 3 | 0.938 / 0.850 | 64 / 20 | [0.88, 0.98] / [0.68, 1.00] |
| uncertified higher-order | 0.886 | 44 | [0.78, 0.98] |
| belief / knowledge questions | 0.812 / 1.000 | 64 / 64 | [0.72, 0.89] / [1.00, 1.00] |

**Where the errors are:**

| subset | correct |
|---|---|
| belief, target a value | 28/30 = 0.93 |
| **belief, target UNKNOWN** | **24/34 = 0.71** |
| knowledge, target UNKNOWN | 42/42 |
| knowledge, target a value | 22/22 (not an "always UNKNOWN" artefact) |
| probes with an explanation tie | 0.86 |
| probes without a tie | 0.96 |
| **certified, and the one-level-shallower answer would be WRONG** (strongest within-item depth evidence) | **36/42 = 0.857** |
| certified, and truncation happens to coincide with the target | 41/42 |

**Accuracy by family** (higher-order / certified):

| correction / report | higher-order | certified |
|---|---|---|
| value / none | 1.00 | 1.00 |
| value / value | 0.83 | 0.885 |
| value / flag | 0.875 | 0.83 |
| retract / none | 1.00 | 1.00 |
| retract / value | 1.00 | 1.00 |
| retract / flag | 0.875 | 0.875 |

**Error taxonomy (12 higher-order errors):**
- **10 OVER_ATTRIBUTION**, every one on a belief question whose target is
  UNKNOWN because equally normal explanations disagree. The model answers BLUE,
  i.e. it assumes the correction (or the report) arrived. Example reasoning from
  the smoke test (S1, A·B·A): "the fewest-failure explanation is that it was
  delivered, since that needs no lost message". That overlooks that a missing
  reply needs a failure under *either* explanation.
- **2 AGNOSTIC**: UNKNOWN where a value is warranted.

This is the same optimistic or cooperative acceptance tendency that Stage A
found, now isolated in a semantics where it is a genuine error.

**Per-item certified accuracy:**
- S2, S3, S4, S5: 1.00
- S6, S8: 0.875
- S1: 0.83
- **S7 (three losses): 0.75**, the weakest item

Every failure is listed in the report JSON under `by_item`.

**Parsing and response instability:**
- Parse failures: 0.
- K ⇒ B coherence violations: **1/22**. In one case the model claimed to *know*
  a value it did not answer at the belief level.
- **Role-mirror divergence: 12.5%** (10/80 mapped answers differ between the
  isomorphic source-A and source-B versions). By item: S7 4/10; S3, S6, S8 2/10
  each; the rest 0/10.

These are proxies. The design has no same-history replicates, so sampling noise
is not separately estimated, and mirror divergence mixes sampling noise with
label sensitivity.

## 3. Comparison with baselines (same 84 certified probes)
| baseline | its accuracy | model − baseline | 95% CI (cluster) | only model right / only baseline right |
|---|---|---|---|---|
| world truth / first-order tracking | 0.500 | +0.417 | [0.28, 0.58] | 36 / 1 |
| always UNKNOWN | 0.476 | +0.440 | [0.24, 0.61] | 43 / 6 |
| skeptical composite | 0.476 | +0.440 | [0.35, 0.52] | 38 / 1 |
| flat commitment | 0.452 | +0.464 | [0.36, 0.55] | 41 / 2 |
| recursive perspective (optimistic) | 0.429 | +0.488 | [0.35, 0.63] | 42 / 1 |
| recursive perspective (pessimistic) | 0.429 | +0.488 | [0.34, 0.62] | 43 / 2 |
| latest message | 0.405 | +0.512 | [0.37, 0.64] | 44 / 1 |
| legacy bookkeeping solver | 0.405 | +0.512 | [0.43, 0.60] | 44 / 1 |
| legacy oracle | 0.405 | +0.512 | [0.43, 0.60] | 44 / 1 |
| **best combined shallow baseline** (post-hoc mixture by kind or kind × depth; position majorities) | **0.500** | **+0.417** | — | — |
| **recursive symbolic oracle** | **1.000** | **−0.083** | [−0.13, −0.04] | 0 / 7 |

On all 128 higher-order probes, certified or not, the best post-hoc mixture
reaches 0.609 and the model 0.906.

## 4. The three claims, kept apart
1. **Correctly answering formally nested questions — assessable. Supported
   here:** 0.917 on certified probes and 0.857 where the shallower answer would
   be wrong. The model also falls short of the oracle in a specific,
   interpretable way: over-attribution under explanation ties.
2. **Performance beyond the evaluated shallow strategies — assessable, and only
   provisionally supported.** On *this* set the model beats every listed
   baseline and post-hoc mixture, and the cluster CIs for every paired
   difference exclude 0. **But the set was chosen to minimize those baselines
   (§5), so this does not establish the claim.**
3. **Internal use of recursive Theory of Mind — not assessable in this
   experiment** and not claimed. In particular, the rule for answering ("fewest
   failures") is stated in the prompt. Success shows correct application of a
   stated normative rule to nested questions, not spontaneous mental-state
   modelling.

## 5. Selection effect (disclosure) and the held-out proposal
- The 8 items were selected by adversarial search to minimize the best listed
  baseline. The 0.50 ceiling is therefore partly a product of selection.
- On the unfiltered candidate pool (144 items), the best combined shallow
  baseline reaches about **0.70** on certified probes. That remains the relevant
  reference for how hard F2-HO-R items are *in general*.
- **The model's 0.917 was measured on the selected items only.** It cannot be
  compared directly with a ceiling measured on different items.
- **Proposed held-out confirmation** (`configs/f2r_heldout_proposal.json`, not
  run):
  - 12 items drawn by **seeded random stratified sampling** (seed 20261103; 2 per
    correction × report stratum) from the 136 non-frozen candidates;
  - no baseline or model score consulted during the draw. Its baseline profile
    was computed only afterwards, for transparency: 130/192 probes certifiable,
    best post-hoc shallow mixture **0.75**;
  - to be evaluated on t0 *and* the relabeled domain t2;
  - success criterion, fixed in advance: certified accuracy above that set's own
    best shallow mixture (0.75), with a cluster-CI lower bound above it.

## 6. Methodological limitations
- **Scale:** one model (Sonnet via Claude Code headless) and 16 conversations.
- **No noise baseline:** there are no same-history replicates, and the CLI has
  no seed or temperature control.
- **Selected items:** the frozen set was selected adversarially, the uncertified
  probes (44) are secondary, and depth 3 has only 20 certified probes, so its CI
  is wide ([0.68, 1.00]).
- **Prompt-stated semantics:** the normality and acceptance assumptions (common
  prior, equal failure costs, reliable verification) are given to the model.
  Answers are graded against one normative model, conservative in this
  milestone's sense.
- **Scripted dialogue:** probes are stateless questions about a scripted
  dialogue, not communication between agents.
- **Instability:** the role-mirror divergence of 12.5% points to
  label-sensitivity or sampling instability. Its size is unknown without
  replicates.
- **Recording defects** (§1): corrected without affecting the data.

## 7. Recommendation: ready for a timing-based hysteresis study?
**Not yet for a confirmatory one; conditionally yes for a small, noise-calibrated
timing pilot, after two steps.** Mechanically the benchmark is ready:
- 0 parse failures and 0 retries;
- isolation and caps verified;
- pre-registered prompts;
- early, delayed and recency layouts formally equivalent (global depth-3
  bisimilarity).

Scientifically, three things argue for waiting:
1. **Generalization first.** Run the held-out set (§5) to separate model
   competence from the selection effect.
2. **Measure noise.** The 12.5% mirror divergence must be compared with
   same-history replicates before any between-history difference (early vs
   delayed) can be interpreted. The prepared 320-call design already includes
   replicates.
3. **Headroom.** Overall accuracy is high (0.92). Errors concentrate on belief
   questions with UNKNOWN targets under explanation ties (0.71). A timing effect
   is most likely to show up there, so a timing study should make those probes
   its pre-registered primary subset, or add more tie items.

Each of these steps needs separate authorization. No further live experiments
have been run.
