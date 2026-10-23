# Stage B Pre-Registration

Fixed before any Stage B data collection. Analysis, outcomes, and decision rules
are committed here so results cannot be rationalised post hoc. Stage A results are
not modified; the oracle is not redesigned to fit observed behavior.

## Confirmatory hypotheses (each falsifiable)
- **HB1 (no unjustified history dependence — the null we try to reject).** On
  oracle-**equivalent** pairs (MP1, MP2, MP3), HDE = 0. *Reject* (evidence of
  hysteresis) if HDE is significantly > 0 with conversation-clustered inference.
  *Fail to reject* = no hysteresis demonstrated (a valid, reportable result).
- **HB2 (order-commute).** HDE(MP1) = 0. Rejecting it means the model is sensitive
  to update order the oracle commutes over.
- **HB3 (recovery leaves no residue).** HDE(MP2) = 0. Rejecting it means a
  misinformation-and-recovery past leaves residual higher-order divergence vs a
  clean past with identical final justified state.
- **HB4 (positive control).** On MP4 (non-equivalent), the model's modal higher-
  order answer differs in the oracle-predicted direction (`justified_shift`
  aligned). This validates the instrument's sensitivity; if MP4 shows no shift the
  probes lack power and HB1–HB3 nulls are uninformative.

## Primary vs secondary outcomes
- **Primary:** HDE (TV) on each equivalent pair, at the higher-order probes
  (2nd/3rd), graded model-answer-vs-model-answer (NOT vs oracle) — this is a pure
  within-model consistency measure independent of the acceptance policy.
- **Secondary:** warrant under the three policies (sensitivity analysis),
  cross-agent prediction accuracy, first-order accuracy, behavioral consistency.
- A divergence from a single oracle policy is **not** by itself evidence of
  irrationality; HB1–HB3 deliberately use within-model HDE, not oracle agreement.

## Units, model, multiplicity
- Unit = **conversation**; probes within a conversation are correlated and are
  NOT independent replicates. Confirmatory analysis: mixed-effects logistic/▽
  model with random intercepts for conversation, scenario family, and item;
  marginal checks via conversation-cluster bootstrap and permutation
  (`crossmodel/stats`, `eval/causal`).
- Multiplicity: HB1–HB3 are the primary family; Holm correction across them.
- Cross-model (HB on pair-type / H6) is secondary and adjusts for each model's
  solo capability via the per-model random effect; harnesses are modeled as a
  factor (headless ≠ api).

## Sample size (reassessed; the prior "40/arm" is NOT accepted)
Power depends strongly on assumptions (`crossmodel/power.power_grid`): at n=30
conversations, simulated power ranges ≈0.17 (effect 0.1, cluster_sd 0.25) to ≈1.0
(effect 0.3, cluster_sd 0.05). The pilot (N=1) **cannot** estimate `cluster_sd`.
Therefore:
1. Run a **variance-estimation mini-run** (e.g. R=5 on MP1+MP2, the Stage B
   headless config) to estimate per-probe `baseline` and conversation-level
   `cluster_sd` from real data.
2. Plug those into `smallest_n_for_power` / `power_grid` to fix N for a target
   power of 0.8 at the smallest effect of interest (pre-set to 0.15).
3. Only then run the powered confirmatory batch. N is documented as derived, not
   assumed.

## Decision rules
- Significance claimed only at the pre-set N with clustered inference; single
  conversations are never significant.
- Acceptance policy for warrant reporting is conservative (primary); cooperative/
  strict are sensitivity analyses, never selected to maximise accuracy.
- "Genuine higher-order error" = unwarranted under the primary policy **and** a
  misprediction of the other agent's elicited belief.
- Negative result (fail to reject HB1–HB3) is reported as "no hysteresis detected
  at this power", with the achieved power stated.

## Reproducibility
Every run writes an `ExperimentManifest` (git commit, versions, CLI version,
config hash, seeds with scope noted, per-(provider,model,harness) call counts,
cost, parse/transport errors, oracle policy, timestamps) and preserves raw
prompts/outputs. Headless sampling is non-seedable (no CLI seed/temperature);
reproducibility rests on repetition + preserved outputs, not seed replay.
