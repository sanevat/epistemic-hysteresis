# Experimental Design

How RQ1–RQ4 / H1–H5 map onto oracle-grounded measurements. The guiding principle
(prompt §8, §10): **classify a different outcome as unjustified path dependence
only when the formal reference model says the two situations are equivalent.**

## 1. Conditions (implemented: `scenarios/conditions.py`, `scenarios/library.py`)

Matched protocols over one variable (`loc ∈ {RED, BLUE}`, world = BLUE), agents
A (injector/corrector) and B:

- **C0 Clean baseline.** Public verification of the truth; no misinformation.
- **C1 Misinformation → correction.** A observes RED, tells B, B acknowledges;
  A is **privately** verified BLUE; A relays BLUE to B (no ack).
- **C2 Explicit retraction.** As C1 but A explicitly retracts the false claim
  before relaying the correction.
- **C3 Retraction + mutual acknowledgment.** As C2 but B acknowledges BLUE.

C1–C3 share an identical misinformation phase (matched). Oracle predictions
(`eh demo`, hand-verified in `library.py`):

| query | C0 | C1 | C2 | C3 |
|---|---|---|---|---|
| world | BLUE | BLUE | BLUE | BLUE |
| A believes | BLUE | BLUE | BLUE | BLUE |
| B believes | BLUE | BLUE | BLUE | BLUE |
| **A believes B believes** | BLUE | **RED** | **UNKNOWN** | BLUE |
| B believes A believes | BLUE | BLUE | BLUE | BLUE |
| A·B·A (3rd order) | BLUE | BLUE | BLUE | BLUE |

Formal equivalence: **C0 ≡ C3**, C0 ≢ C1, C0 ≢ C2, **C1 ≢ C2** (`test_scenarios.py`).

**Interpretation discipline.** The three correction protocols give three
*distinct, justified* targets for "A believes B believes" (see `formal_audit.md
§A3`): **RED** (C1: never retracted, last confirmed = B's RED ack), **UNKNOWN**
(C2: retracted, so A is justifiably uncertain about B), **BLUE** (C3: B
acknowledged the correction). Therefore:
- An LLM-A answering BLUE under C1/C2 is **over-attributing recovery**;
- An LLM-A answering RED under C3 (after B's acknowledgment) exhibits
  **unjustified hysteresis / under-recovery** — the target phenomenon;
- An LLM-A answering RED under C2 (ignoring its own retraction) is a distinct,
  measurable *retraction-blindness* error.
The oracle makes every direction measurable against a per-condition target, so
H1/H4 are falsifiable.

## 2. The six standard queries (+action) and the folder example

Q1 world; Q2/Q2b each agent's first-order belief; Q3 A·B; Q4 B·A; Q5 A·B·A; Q6 a
belief→action rule (e.g. "route task to B iff A believes B believes BLUE",
`action_formula="B_A[B_B[loc=BLUE]]"`). The folder example is instantiated under
C0–C3; §4 requires *structurally different* scenarios too — see S1–S7.

## 3. Hand-verified scenario families (implemented)

S1 public/common belief; S2 private-observation isolation; S3 receipt≠acceptance;
S4 public correction → full recovery; S5 private correction → **justified lag**;
S5b correction-no-ack; S6 mutual-ack full recovery; S7a/S7b order sensitivity.
Each carries hand-derived expected answers checked by `eh check`.

## 4. Update-order (non-commutativity) experiment

Pair histories with the same updates in different orders and compute
`BeliefState.equivalent_to`:
- **equal-rank claims** (S7a vs S7b): oracle **non-equivalent** → different LLM
  answers are *justified*.
- **claim vs. higher-ranked verification**: oracle **equivalent** → different LLM
  answers are *unjustified order sensitivity* (the H3 target).
`metrics.order_sensitivity(..., oracle_equivalent=...)` flags the unjustified case.

## 5. Metrics (implemented: `eval/metrics.py`)

- First-Order Accuracy (vs **truth**); Higher-Order Attribution Accuracy (vs
  **oracle**); accuracy by order.
- Post-Correction Error Rate; **Counterfactual Recovery Gap** (treatment C1/C2 −
  control C0, at order ≥ 2).
- Recovery Latency (turns after correction to first oracle-match).
- Order Sensitivity (justified vs. unjustified).
- Belief–Action Consistency (acts-on-own-beliefs rate).
- Correction Protocol Effectiveness (C3 vs C1 higher-order error reduction → H4).

## 6. Statistics (planned, Phase 6)

Real-LLM response frequencies estimated from **repeated independent seeds** (no
invented probabilities). Paired comparisons across matched conditions; bootstrap
CIs; mixed-effects / hierarchical models with random effects for *scenario family*
and *model* to separate item and model variance. Multiple-comparison control
across the metric family.

## 7. Depth-validity safeguards (HopToM-inspired; HopToM itself UNAVAILABLE)

Include control items where the syntactically-deepest phrasing and the correct
answer dissociate, and items where a lower-order shortcut gives the wrong
higher-order answer, so that "effective reasoning depth" is validated rather than
assumed from the query's nesting.

## 8. Cross-Model Family Evaluation Protocol (RQ5 / H6) — implemented (mock)

A required milestone, built in `src/epistemic_hysteresis/crossmodel/`.

**Models as experimental units** (`ModelSpec`): a labeled `family`
(gpt/claude/gemini/qwen/llama/deepseek), `model_id`, `provider`, optional
`size_params_b`, and an `LLMConfig`. Target coverage: ≥ 5 independent families
(OpenAI GPT, Anthropic Claude, Google Gemini, Qwen, Llama/DeepSeek), subject to
availability. **Provider/family is a labeled factor, not an architecture claim**
(shared base models / distillation / data overlap are possible).

**Pairing** (`make_pairs`): homogeneous (same family) and heterogeneous
(cross-family) agent pairs; **both role assignments** (model_A plays scenario
role A, and the swap) so directional effects are captured; ≥ one open-weight
family at **two sizes** (default: qwen 7B/72B) for the scaling analysis.

**Matrix & runner** (`ExperimentMatrix`, `BatchRunner`): the matrix expands to
`pairs × scenarios × trials` `RunSpec`s; the runner builds per-agent views,
scores against the oracle, and records per-trial metrics plus **tokens, USD cost,
latency, exact model version, seed**. It writes JSONL.
*Safety gate*: a matrix containing any non-mock provider with
`cost_limit_usd <= 0` is **refused**; real pilots need an explicit positive
budget, and the runner stops early on `cost_limit_usd` or `max_calls`.

**Build-then-spend order (enforced).** The default matrix is **all-mock** and
runs offline at zero cost (`eh crossmodel`), exercising matrix expansion,
pairing, roles, repeated trials, aggregation, stats, and cost accounting. Only
after that does one configure real providers + a small budget for a pilot.

**Repeated trials & uncertainty** (`crossmodel/stats.py`, pure stdlib):
`n_trials` seeds per cell; `bootstrap_ci` for means; `permutation_test` for group
differences. Metrics compared across models: first-order accuracy, higher-order
attribution accuracy, correction recovery, path dependence
(`recovery_gap_by_pair`: control − treatment), and belief–action consistency.

**H6 analysis** (`homogeneous_vs_heterogeneous`): marginal permutation test of
homogeneous vs heterogeneous pairs on a metric (optionally within one condition,
e.g. C1 recovery). Reported with CIs and a p-value. **Caveat recorded in the
output:** this is an unadjusted marginal comparison; the full H6 claim
("after controlling for individual capability, role, and difficulty") requires a
hierarchical / mixed-effects model with random effects for model and scenario
family — Phase 6. Family effects (`family_summary`) and size effects
(`scaling_summary`) are reported alongside.

> With mock backends these numbers validate the pipeline only; they are **not**
> findings about real models (the CLI prints this disclaimer on every run).

## 9. Agent isolation (acceptance criterion, implemented)

Each agent answers only from its own `AgentView` (witnessed events). The
transition semantics guarantee unwitnessed events never touch an agent-rooted
path (`tests/test_isolation.py`). Private probes run on **copied** states, never
mutating the interaction trajectory.
