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

## Power / stopping
- No claim of significance below the pre-set per-cell seed count. Single
  interactions are never characterised as significant. A pilot may re-estimate
  variance to set the final N, documented as such.
