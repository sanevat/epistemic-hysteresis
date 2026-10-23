# Statistical Analysis Plan (pre-registered intent)

Fixed **before** any powered run, so results cannot be rationalised post hoc.

## Design
- Factors: condition (C0–C3), model family, model-pair type (homogeneous vs
  heterogeneous), agent role (A/B), scenario family (S1–S7 + folder), and
  belief order (1/2/3).
- Repetitions: ≥ 20–30 independent seeds per cell (temperature 0 for the primary
  analysis; a sampled-temperature arm for robustness). Response frequencies are
  **estimated from repeated runs**, never assumed.
- Matched counterfactuals: each misinformation condition is paired with its C0
  control and with order-swapped variants (`scenarios/replay.py`).

## Models
- Primary outcome: per-probe correctness under a **pre-specified** acceptance
  policy (default conservative), plus the full policy-sensitivity grid reported
  alongside (never selecting the policy that flatters a model).
- **Hierarchical / mixed-effects logistic model**: `correct ~ condition * order +
  pair_type + (1 | model) + (1 | scenario_family) + (1 | item)`, with random
  effects for model, scenario family, and item to separate model-capability
  variance from condition/heterogeneity effects. H6 is the `pair_type`
  coefficient **after** adjusting for the per-model random effect (individual
  capability) and role.
- Paired comparisons across matched conditions (C1 vs C3 for H4; C0 vs C1 for H1;
  oracle-equivalent order pairs for H3) via within-item paired tests.
- Uncertainty: cluster bootstrap (resample scenarios and seeds) for CIs;
  `crossmodel/stats.py` provides bootstrap CIs and permutation tests for the
  unadjusted marginal comparisons; the hierarchical model is the confirmatory
  analysis.

## Multiplicity & error control
- Pre-declare H1–H4 as primary; H5–H6 as secondary. Control the family-wise error
  across the primary family (e.g. Holm). Report effect sizes with CIs, not just
  p-values.

## Exclusions / data quality
- Parse failures and credential/transport errors are reported as a rate and
  **excluded** from accuracy denominators (never scored as a belief).
- Depth-foil filter: higher-order accuracy is computed on depth-foil probes;
  non-foil probes are reported separately.

## Reproducibility
- Every run emits an `ExperimentManifest` (git commit, versions, config hash,
  seeds, exact per-model invocation counts/cost) next to the results JSONL, and
  preserves raw model outputs for independent re-scoring.

## Non-independence of probes (critical)
The 6 probes from one conversation are **correlated** (same history, same
sampled generation) and are NOT independent replicates. The unit of replication
is the **conversation** (and above it, the scenario family). Mixed-effects models
use a random intercept per conversation/item; marginal bootstraps resample
conversations (clusters), not probes.

## Simulation-based power (not arbitrary N)
`crossmodel/power.py` runs a clustered Monte-Carlo: each conversation draws a
conversation-level accuracy offset (`cluster_sd`) then correlated Bernoulli
probes, and a per-sim permutation test on conversation means estimates power.
Example (baseline 0.6, effect 0.2, 4 probes/conv, cluster_sd 0.15): power rises
~0.26→0.61→0.76→0.87 at n = 10/20/30/40 conversations per arm → **~40/arm for
0.8 power**. Final N is set from **pilot-estimated** `baseline_acc`/`cluster_sd`,
not assumed values. `smallest_n_for_power(...)` returns the planning number.

## Sampling reproducibility (CLI capability — verified)
The Claude Code CLI (`2.1.309`) exposes **no `--seed` and no `--temperature`**
flag, so the **headless Sonnet arm is not seed-reproducible and its sampling
temperature is not controllable**; repetitions capture genuine sampling variance
but cannot be replayed bit-for-bit. API adapters (OpenAI/Anthropic SDK) accept a
temperature; **only OpenAI exposes a sampling seed**, Anthropic does not. The
`seed` field in configs/records controls scenario construction and mock
perturbation only — NOT the real model's sampling. We therefore do not claim
seeded reproducibility for the model outputs; we report the CLI/provider version,
fix temperature where supported, and rely on repetition + preserved raw outputs.

## Power / stopping
- No claim of significance below the pre-set per-cell conversation count. Single
  interactions are never characterised as significant. The pilot re-estimates
  variance to set the final N, documented as such.
