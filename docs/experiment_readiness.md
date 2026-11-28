# Real-Model Experiment Readiness Report

Preparation milestone (from `4ec181e`). **No live model calls were made.** Scope:
validate the instrument, strengthen the dataset, and pre-register the campaign.

## 1. Instrument audit (all exercised by the 110-test offline suite)
| component | status |
|---|---|
| Formal oracle (KD45, non-factive) | audited (`docs/formal_audit.md`); property + hand-verified tests |
| Acceptance policies (conservative/strict/cooperative) | competing **normative** assumptions; conservative is the pre-declared primary; never selected to flatter a model |
| Cross-agent prediction | implemented + tested; operational (not latent) |
| Behavioral consistency | implemented + tested |
| Counterfactual replay | reorder/ablate/equivalence + relabel; tested |
| Information isolation | structural + prompt-level + tested (incl. headless) |
| Free-form speech-act parsing | ambiguous/hedged/question → not acceptance (tested) |
| Effective higher-order depth | depth-foil detection + foil scenarios (F4) |
Previous results (`results/*.jsonl`) are preserved unmodified.

## 2. Validated scenario dataset
18 hand-verified scenarios (`eh check`): folder S1–S7, matched C0–C3, and **5
non-folder families** (`scenarios/families.py`): F1 conflicting sources, F2a/F2b
immediate-vs-delayed correction (oracle-equivalent), F3 multiple **dependent
claims with cascade retraction** (two variables), F4 **depth-3 foil**. Matched
counterfactuals (reorder/ablate), formal-equivalence checks, domain **relabeling**
(semantics-preserving paraphrase), and most-recent-message shortcut defeat are all
tested.

## 3. Cross-model manifest
`configs/crossmodel_pairs_template.json`: Claude–Claude, GPT–GPT, Claude↔GPT (both
directions), +Gemini/Qwen/DeepSeek; homogeneous + heterogeneous + role reversal;
`n_trials` repetitions; `cost_limit_usd=0` until authorized.

## 4. Free-form validation plan
`docs/free_form_validation.md`: engine works with mock agents; a **real
generative agent is not yet built**; before any real free-form data is counted,
the parser must pass a labeled-fixture validation (precision/recall, a
pre-registered **false-acceptance ceiling**, inter-rater κ, adversarial items).
Scripted communication is the primary controlled arm meanwhile.

## 5. Exact pilot call budget (`crossmodel/budget.py`)
**Stage A (homogeneous Sonnet, `configs/pilot_stageA.json`)**: 6 scenarios ×
6 probes = **36 scripted calls**; `max_calls=42` (retry headroom). The free-form
validation arm adds ~**14** (8 generation + 6 probes) once the generative agent
exists. **Total ≤ 52**, within the authorized **60-call** smoke cap. (Role
reversal is a no-op for identical models; it becomes substantive in Stage B.)

## 6. Statistical analysis plan (`docs/analysis_plan.md`, `docs/hypotheses.md`,
`docs/primary_outcomes.md`)
Primary/secondary outcomes per RQ; **probes are not independent** (unit =
conversation); mixed-effects model with random effects for model/scenario/item;
paired comparisons; cluster bootstrap CIs; Holm multiplicity control; negative
results interpretable. **Simulation-based power** (`crossmodel/power.py`):
~40 conversations/arm for 0.8 power at a 0.2 effect (4 probes/conv, cluster_sd
0.15); final N from pilot variance.

## 7. Sampling reproducibility (verified capability)
Claude Code CLI `2.1.309` has **no `--seed`/`--temperature`** → headless Sonnet
is **not seed-reproducible**, temperature not CLI-controllable. OpenAI SDK
supports a seed; Anthropic SDK does not. We do not claim seeded sampling for the
headless arm; we fix temperature where supported, repeat, record the
CLI/provider version, and preserve raw outputs.

## 8. Reproducibility record (`eval/manifest.py`)
Per run: git commit, Python/package/CLI versions, config + SHA-256, seeds (scope
noted), per-(provider,model) call counts, token usage, cost, parse/transport
errors, oracle policy, timestamps; raw outputs preserved for re-scoring.

## Commands to run the first real experiment (requires explicit authorization)
```powershell
cd C:\Users\User\Desktop\epistemic_hysteris; .\.venv\Scripts\Activate.ps1
eh pilot --config configs\pilot_stageA.json                 # dry-run (no calls)
eh pilot --config configs\pilot_stageA.json --execute --out results\stageA.jsonl   # ~36 calls
eh reanalyze --paths results\stageA.jsonl                   # 3 targets x 3 policies, offline
```

## Unresolved threats to validity
1. **N still tiny** until Stage A/B run; no hysteresis demonstrated or claimed.
2. **Acceptance rule is a modeling choice** — results reported under all three; no
   single rule declared true.
3. **Headless non-reproducibility** — sampling variance cannot be replayed; rely
   on repetition + preserved outputs.
4. **Free-form parser unvalidated on real output** — real free-form data not yet
   admissible; false-acceptance risk until (4) passes.
5. **Construct validity** — self-reports ≠ latent beliefs; prediction target and
   depth foils mitigate but do not eliminate.
6. **Depth validity at scale** — foils defined; must hold across paraphrases on
   real models.
7. **H6 confound** — only the adjusted mixed model separates capability from
   pair-heterogeneity.
8. **Domain generalization** — 3 domains so far; broader coverage needed.
