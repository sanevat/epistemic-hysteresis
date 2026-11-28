# Implementation Status and Next Steps

**H6 cross-model generalization (prepared and frozen; NOT executed, 2026-11-11):**
- **Question:** does frozen PAER v1.0 repair the depth-3 deficit in other models
  (GPT, Gemini, one open-weight model; Claude as anchor), and do model pairs
  behave differently from their members?
- **Families:** 24 new families: the 6 never-used formal structures (licM only)
  and the 18 certified structures on new vocabularies (t3–t6) and layouts (b, r).
  1,152 unique prompts, all certified, 0 leaks, none equal to an H4/H5 prompt.
- **Part I (single-model):** S0, U, C, PAER plus the strong simple baselines E
  (new one-paragraph hint) and A1; 3,456 calls per model, cap 3,801; feasibility
  1,728 / 1,900. Primary H6a per model with Holm over the new models.
- **Part II (two-agent, live):** `rich/live.py`; every ordered model pair × 12
  families × Mp/Mm/Me × 2 roles; diallel pair-type contrast H6p.
- **Access:** new-model ids and prices are unpinned (`configs/h6_models.json`);
  no API key is set on this machine; stdlib HTTP adapters with the same ledger
  accounting (`agents/http_api.py`).
- **Tests:** 605 offline tests pass. No model has been called.
- Docs: `docs/h6_preregistration.md`, `docs/h6_experiment_protocol.md`,
  `docs/h6_deviation_log.md`.

**H5 PAER evaluation: EXECUTED 2026-11-05 (Stage A) and 2026-11-10/11 (Stage B).**
H5a and H5b are SUPPORTED; see `docs/h5_results.md`. The entry below records the
preparation.

**H5 PAER evaluation (prepared and frozen; NOT executed, 2026-11-04):**
- **Method:** PAER v1.0 (`rich/paer.py`), a prompting method built only from the
  rules and the agent's own observations. Components:
  - L: provenance ledger;
  - F: expected-but-unobserved acknowledgment flags;
  - H: fewest-failure alternative histories;
  - N: nested attribution with the UNKNOWN rule.
- **Comparisons:** S0 standard, U uncertainty reminder, C structured checklist,
  ablations A1–A4; symbolic oracle and shallow heuristics as references.
- **Families:** a family-level split of the 18 H4 families, 6 dev / 12 test.
- **Stages:** Stage A dev, 288 calls (cap 317); Stage B confirmatory, 2304 calls
  (cap 2534); feasibility 1536 (cap 1690).
- **Prompts:** 984 unique, all certified, 0 leaks; PAER prompts are provably a
  function of the agent's information state.
- **Hypotheses:** primary H5a J_M(PAER − S0); H5b PAER beyond simple prompting
  (with a MATCHED outcome); Holm ablations; harm-detection guardrails; cost.
- Docs: `docs/h5_paer_method.md`, `docs/h5_experiment_protocol.md`,
  `docs/h5_preregistration.md`.

**H4 / Protocol-Invariance experiment: EXECUTED 2026-11-04.**
- H4a, H4b (weak) and H4c are SUPPORTED; PI holds (floor).
- See `docs/h3_h4_results.md`. The entry below records the preparation.

**H3/H4 repair-protocol experiment (prepared and frozen; NOT executed, 2026-11-04):**
- **Taxonomy of existing errors (offline):** 257 of 277 higher-order errors are
  over-attribution.
  - All 257 are rationalized by a single delivery or verification presumption
    (d2 = 1: 138, d3 = 1: 117, e1 = 1: 75, cr = 1: 25).
  - The structured baseline `presumptive_content_delivery` reproduces 255/257.
  - See `docs/h3_h4_overattribution_taxonomy.md`.
- **Oracle extension:** `Item.ack` (none / delivery / mutual acknowledgment of
  the correction) and `Item.presume` (offline only).
  - Defaults are byte-identical to `1a555d1` (digest test).
- **Design:** 18 formally eligible families × 2 roles × 8 cells (value/retract ×
  N/Dp/Dm/Mp/Mm). Slot classes licD/licM/invR are depth-certified.
  - Primary H4a/b/c: discrimination J (evidence use).
  - Primary Protocol Invariance (PI; NOT the original H3): invariance on
    oracle-equivalent protocols, with a placebo gate.
- **Budget:** 1224 planned, cap 1346; feasibility option 720 / 792.
- **Prompts:** 288 unique, all certified, 0 leaks.
- Docs: `docs/h3_h4_experiment_protocol.md`, `docs/h3_h4_preregistration.md`.

**H1/H2 correction-timing experiment: EXECUTED 2026-11-03/04.** Both H1 and H2
were CONTRADICTED; see `docs/h1_h2_results.md`. The entry below records the
preparation.

**H1/H2 correction-timing experiment (prepared and frozen; NOT executed, 2026-11-03):**
- items: 91 formally eligible (>= 2 certified tie-UNKNOWN belief probes;
  a == b == r globally); design uses the first 32 of a seeded
  stratum-interleaved order (t0/t2 balanced);
- arms: A early, B delayed, C contemporaneous same-history repeat, D recency;
  R = 3; fully randomized schedule;
- noise calibration from 608 existing responses (p0 0.337, tie disagreement
  15/32, i.i.d.-Bernoulli fit, sigma_item 0.26);
- power: N = 32, R = 3 gives 0.86 (central) / 0.81 (pessimistic) at
  delta 0.15; the test's type-I error is calibrated;
- budget: 1448 planned, cap 1593; feasibility option 728 / 801;
- 800 unique prompts verified; H1/H2 decision rules pre-registered.

Docs: `docs/h1_h2_experiment_protocol.md`, `docs/h1_h2_preregistration.md`.

**Exact-repeat stability evaluation (EXECUTED, authorized, 2026-11-03):**
- 160 byte-identical repeat prompts; 160 invocations, 161 attempts (1
  retry); ledger 161/176;
- exact-repeat disagreement 19/160 = 0.119 [0.050, 0.188];
- first-order 0/32; knowledge 1/64; tie-UNKNOWN belief 15/32 (behaves like
  Bernoulli p ~ 0.64);
- certified accuracy unchanged (77/84 in both runs);
- role-mirror vs exact repeat: 0 stable role differences, 0 stable run
  shifts, so the pilot's 12.5% mirror divergence is explained by sampling
  noise;
- smoke-prefix incident disclosed (no duplicate, no overrun).

See `docs/f2r_stability_findings.md`.

**Held-out generalization evaluation (EXECUTED, authorized, 2026-11-03):**
- 288 invocations, 288 attempts (0 retries; ledger 288/317); Claude Sonnet 5.5
  via headless 2.1.317 (subscription);
- certified accuracy 123/130 = 0.946 [0.906, 0.984] (item-cluster); the
  pre-registered criterion (lower bound > 0.754) is met;
- vs the predefined combined shallow baseline 0.738: +0.208 [0.109, 0.336]
  (sign-flip p = 0.008 over 12 items);
- overall accuracy 276/288;
- tie-UNKNOWN belief questions 20/28 (secondary analysis; replicates the
  pilot);
- 11 of 12 errors are over-attributions;
- scope: within-protocol-family generalization only.

See `docs/f2r_heldout_findings.md`.

**Held-out + exact-repeat preflight (offline, 2026-11-03):**
- held-out draw verified reproducible (seed 20261103; 12 of 136 items);
- frozen comparators on 130 certified probes: latest 0.538, flat 0.600,
  first-order 0.600, best individual 0.646, predefined combined (transfer)
  0.738, post-hoc upper bound 0.754;
- extended probe set (+ first-order knowledge);
- configs: held-out 288 planned (cap 317); stability 160 byte-identical repeat
  prompts (cap 176); optional t2 arm;
- runner guards for CLI and model drift, plus a persistent global attempt
  ledger;
- item-clustered held-out report, hash-paired stability report,
  explanation-tie analysis.

Doc: `docs/f2r_heldout_stability_prereg.md`. **531 tests pass. No live calls.**

**F2-HO-R 160-call construct-validity pilot (EXECUTED, authorized, 2026-11-03):**
- Claude Sonnet 5.5 via Claude Code headless 2.1.317 (OAuth subscription);
  160 invocations, 160 attempts (cap 176), 0 parse failures;
- certified-depth accuracy 0.917 [0.87, 0.96] vs best shallow/mixture 0.50 on
  the SAME (adversarially selected) probes; oracle 1.00;
- errors: 10 over-attributions under explanation ties;
- role-mirror divergence 12.5%;
- NOT significant; selection effect disclosed; held-out set proposed.

See `docs/f2r_pilot160_findings.md`.

**F2-HO-R: recursive epistemic uncertainty (offline, 2026-11-03):** an
independent module `rich/` (the legacy oracle is untouched):
- interpreted-system semantics with Spohn plausibility (S5 knowledge, KD45
  belief);
- delivery and acceptance uncertainty, private verification, correction vs
  retraction;
- 10 probes (6 belief, 4 knowledge);
- partition-refinement bounded bisimulation; lower-depth certificates (84/128
  certified, 44 honestly uncertified);
- strong baselines, including the legacy bookkeeping solver and post-hoc
  mixtures: max 0.50 on certified probes of the frozen set, 0.70 on the
  unfiltered space;
- early/delayed/recency globally bisimilar;
- found and fixed: value reports collapse depth 3;
- pilot prepared: 320 calls, cap 352;
- the earlier F2 benchmarks are reclassified as Witness-Aware Commitment
  Attribution.

Doc: `docs/f2r_design.md`. **515 tests pass; 135 legacy scenarios validated. No
live calls.**

**Construct-validity hardening (offline, 2026-11-03):** ternary F2-HO
`scenarios/f2_ho_ternary.py` (profiles U and D x conditions a/b/r/n/w (+c) x 2
roles x 3 paraphrases = 66 cells):
- the natural clean control n retracts nothing; the witness-contrast control w
  is a minimal pair;
- bounded-bisimulation depth certificates (`eval/depth_certificates.py`):
  252/252 verified, 180 surface-matched;
- original-vs-hardened shortcut comparison (`eval/hardening.py`,
  `eh f2ho-harden`): no single heuristic > 0.50 on the hardened pool (binary
  had two perfect heuristics);
- construct finding (`eval/commitment_solver.py`): a non-recursive commitment
  store reproduces 540/540 nested oracle targets;
- hardened pilot: 168 calls, cap 190 (`eh f2ho-preflight`); locked replication.

Doc: `docs/f2ho_hardening.md`. **489 tests pass; 135 scenarios validated. No live
calls.**

**F2-HO higher-order recovery milestone (offline, 2026-11-03):** a private-correction
family `scenarios/f2_ho.py`:
- HOa early / HOb delayed / HOr recency / HOc clean structural control, 11 events
  each;
- 2 roles x 3 paraphrases = 24 cells;
- in one history: both agents factually recovered; A.B = RED, A.B.A = UNKNOWN,
  B.A = UNKNOWN, B.A.B = RED; receipt vs acceptance vs acknowledgment kept
  distinct;
- HOa == HOb == HOr ROBUSTLY_EQUIVALENT (9/9 continuations);
- effective depth = probe order;
- counterfactual depth foils for all higher-order probes;
- every depth shortcut scores 0/4 (`eval/f2ho_validation.py`, `eh f2ho-audit`);
- opt-in retraction-content rendering (legacy prompts unchanged);
- target-relative error types, excess divergence over test-retest, and a
  positive-control gate in `f2_analysis`;
- pilot config: 96 calls, cap 110 (R=2 per cell); locked replication.

Docs: `docs/f2ho_validation.md`, `docs/f2ho_pre_registration.md`. **309 tests
pass; 69 scenarios validated. No live calls.**

**F2 correction-timing milestone (offline, 2026-11-03):** audit of the legacy
F2a/F2b, which are projection-equivalent but confounded (2 vs 4 events, recipient
unexposed in F2a); kept unchanged. New matched family
`scenarios/f2_timing.py`:
- conditions F2a early / F2b delayed / F2c clean / F2r recency control, built as
  permutations of one 8-event multiset;
- 2 role assignments × 3 paraphrases = 24 cells;
- layered equivalence audit `eval/f2_equivalence.py`: F2a≡F2b at the
  target, projection, provenance and continuation layers, under all 3 policies;
- paired block analysis + paired power `eval/f2_analysis.py`;
- counterbalanced plan `crossmodel/f2_plan.py`; complete per-invocation raw
  logging; `eh f2-audit | f2-pilot | f2-analyze`;
- configs: pilot (24 calls, cap 30), mock dry run, locked replication (R1 288
  calls).

Docs: `docs/f2_oracle_equivalence.md`, `docs/f2_pre_registration.md`. Limitation:
every F2 probe has effective depth 1 (no depth foils). **206 tests pass; 45
scenarios validated. No live calls.**

Session date: 2026-10-23. Python 3.14 venv. `pytest`: **81 passed**.
`eh check`: all 13 scenarios match hand-verified expectations.
`eh crossmodel` / `eh pilot` / `eh session`: run end-to-end on mock backends at zero cost.
Formal oracle audited (`docs/formal_audit.md`); retraction semantics corrected.
**Real-model pilot executed** via Claude Code headless mode (OAuth subscription,
no API key): C0–C3, 24 Sonnet probe calls, 0 parse failures — see
`docs/real_pilot_claude_headless.md`. Results are preliminary (N=1), not significant.
**Validity milestone (offline):** three evaluation targets, swappable acceptance
policies + oracle-sensitivity reanalysis (`docs/oracle_sensitivity.md`), free-form
arm, cross-model manifests, paraphrase/depth harness, hypotheses + analysis plan.
**Stage A real-model pilot EXECUTED** (authorized): Claude Sonnet 5.5 headless,
6 scenarios × 6 probes = 36 calls (0 retries/parse failures, OAuth subscription,
≤42 cap). First-order factual 10/12; higher-order depth-2 9/12, depth-3 11/12;
warrant 32/36 (conservative) → 35/36 (cooperative); cross-agent prediction 20/24;
**1/36 genuine higher-order errors** (egocentric projection, not hysteresis).
See `docs/stageA_findings.md`, `results/stageA_raw.jsonl`, `results/stageA_metrics.json`.
N=1, not significant.
**Stage B preparation (offline):** causal matched-counterfactual design
(`scenarios/matched_pairs.py`: MP1 order-commute, MP2 recovered-vs-clean, MP3
delayed-vs-immediate — all formally oracle-equivalent — + MP4 positive control),
history-dependent-error estimand (`eval/causal.py`, TV distance), free-form
parser validation on an annotated fixture (`eval/parser_eval.py`;
false-acceptance 0/15), a prepared real generative agent
(`agents/freeform.LLMDialogueAgent`), harness labeling (headless≠api), power
reassessment grid (`crossmodel/power.power_grid`), Stage B configs + protocol +
pre-registration. **125 tests pass; 21 scenarios validated.**
**Experiment-prep milestone (offline):** 5 non-folder scenario families
(`scenarios/families.py`; conflicting sources, delayed=immediate, dependent-claim
cascade, depth-3 foil), domain relabeling, Stage A/B configs, exact invocation
budgeting (`crossmodel/budget.py`), simulation-based power (`crossmodel/power.py`),
primary-outcomes + readiness docs, and the verified CLI-sampling capability
(no seed/temperature in headless). **110 tests pass; 18 scenarios validated.**

## Phase completion

| Phase | Status |
|---|---|
| **0 Repository inspection + research spec** | **Done.** `docs/{research_specification, literature_matrix, novelty_risks, formal_semantics, experimental_design}.md`; all 6 PDFs read and cited by page. |
| **1 Symbolic oracle + core environment** | **Done (core).** Typed language, events, belief state, transitions, oracle, provenance; 9 hand-verified scenario families + matched C0–C3; unit tests. |
| **2 Two-agent interaction engine** | **Done.** `ConversationController` (message delivery with isolation, non-invasive probing, SessionLog→JSONL), prompt renderer + answer parser with **parse-status** (value/unknown/parse_failure/error — never a fabricated belief), `RemoteAdapter` (retry/cost/latency/credential-gate) + concrete provider adapters, counterfactual replay (`scenarios/replay.py`), per-agent views, mock agents. |
| **Cross-Model Family Evaluation (RQ5/H6)** | **Done (mock), real-pilot-ready.** `crossmodel/`: `ModelSpec`, pairing (homo/hetero, both roles, size scaling), `ExperimentMatrix` + `BatchRunner` + `run_pilot` (cost/call gates, spend-approval, JSONL), `stats` (bootstrap CI, permutation, H6, family/scaling, recovery gap). Default all-mock matrix spans 6 models / 5 families. **Not done:** live API pilot (needs keys + budget + approval). |
| **3 Pilot experiments** | **Not started** (needs 20–40 families + LLM runs). |
| **4 Benchmark expansion** | Not started. |
| **5 Recovery method** | Interface only (`provenance.RepairMechanism`, `BaselineRepair`). |
| **6 Statistics + paper artifacts** | Not started. |

## What is implemented (files)

- `formal/language.py` — variables, multi-valued values + `UNKNOWN`, agent paths
  with K45-introspection normalization, formula AST + parser.
- `formal/events.py` — `EventKind`, `Reliability`, `Event`, `EventFactory`;
  FACT vs ATTRIBUTED classification.
- `formal/belief_state.py` — provenance-ranked `Support`, value resolution,
  retraction/dependency deactivation, projection, formal equivalence.
- `formal/transitions.py` — fact/attributed update primitives; per-event semantics.
- `formal/oracle.py` — formula/value queries; `StandardQueries` (Q1–Q5/Q2b).
- `formal/provenance.py` — provenance graph + repair interface (`BaselineRepair`).
- `scenarios/schema.py` — Pydantic `VariableSpec`/`EventSpec`/`ScenarioSpec`,
  deterministic build.
- `scenarios/conditions.py` — C0–C3 protocol builders.
- `scenarios/library.py` — 9 hand-verified families + matched C0–C3, with
  expected answers.
- `agents/{base,mock,llm}.py` — Agent protocol, views + isolation, mock agents,
  LLM adapter/config/run-record.
- `eval/{metrics,runner}.py` — the metric suite + scenario/agent scoring.
- `agents/prompting.py` — view→prompt renderer and answer parser (parse-status).
- `agents/controller.py` — `ConversationController`, `SessionLog` (Phase 2 engine).
- `agents/providers.py` — Anthropic / OpenAI-compatible / Gemini adapters.
- `agents/headless.py` — `ClaudeHeadlessAdapter` (claude -p via subprocess,
  OAuth subscription, stdin prompt, budget cap, credential scrubbing).
- `scenarios/replay.py` — counterfactual replay (reorder / ablate / equivalence).
- `formal/transitions.py::AcceptancePolicy` — conservative / strict-agnostic /
  cooperative belief-attribution semantics (swappable; conservative default).
- `agents/speech_acts.py`, `agents/freeform.py` — free-form two-agent arm
  (generated messages → typed events with confidence/validation status).
- `eval/targets.py` — warrant / prediction / consistency targets + UNKNOWN taxonomy.
- `eval/reanalysis.py` — offline reanalysis of recorded sessions by policy/target.
- `eval/robustness.py` — paraphrase harness + depth-foil validation.
- `eval/manifest.py` — reproducible manifests + exact per-model call accounting.
- `crossmodel/` — `models.py` (ModelSpec/pairing), `matrix.py` (ExperimentMatrix,
  default all-mock matrix), `backends.py` (mock + LLM bound models),
  `runner.py` (BatchRunner), `pilot.py` (plan/run pilot, spend gate),
  `stats.py` (bootstrap CI, permutation, H6, family/scaling, recovery gap).
- `cli.py` — `list-scenarios`, `oracle`, `check`, `demo`, `score`, `export`,
  `crossmodel-config`, `crossmodel`, `session`, `pilot`, `reanalyze`, `freeform`.
- `configs/` — `crossmodel_default.json`, `pilot_real_template.json`,
  `pilot_claude_headless.json`, `pilot_claude_headless_c2.json`,
  `crossmodel_pairs_template.json`.
- `docs/` — `formal_audit.md`, `real_pilot_claude_headless.md`,
  `oracle_sensitivity.md`, `hypotheses.md`, `analysis_plan.md`.
- `tests/` — 13 files, 91 tests (incl. `test_validity.py`).

## Formal semantics adopted

Doxastic, **non-factive K45** (false beliefs representable); multi-valued
variables with three-way believed value; **provenance-ranked belief revision**
(rank then recency); FACT (common-belief-in-audience) vs ATTRIBUTED (speaker's
belief) updates; local retraction via support/dependency deactivation; history
equivalence by full nested projection. Restrictions R1–R4 in
`docs/formal_semantics.md §7`.

## Which hypotheses can be exercised now vs. later

- **Instrument validated now (not evidence about LLMs):** the metrics detect
  first- vs higher-order errors, justified vs unjustified lag, and order
  (non-)commutativity (`tests/test_metrics.py`, `eh demo`).
- **H1/H2/H4** become testable as soon as the real LLM adapter + prompt renderer
  are wired (Phase 2 finish): the matched C0–C3 set and the oracle targets are
  ready.
- **H3** has its order-pair scenarios and the justified/unjustified classifier
  ready.
- **H5** has only an interface; needs a concrete provenance-aware repair operator
  and baselines (Phase 5).
- **RQ5/H6** have the full analysis pipeline (matrix, pairing, roles, scaling,
  bootstrap CIs, permutation H6 test) validated on mock backends; they become
  *evidence* once a live provider `_invoke` is added and a budgeted pilot runs.
  The H6 output already behaves falsifiably (mock yields a null, p≈0.87).

## Known methodological limitations

- Two-agent public/private coincidence (R3); baseline retraction is local (R2) —
  by design, motivating H5.
- Mock agents validate plumbing only; **no real-LLM numbers exist and none are
  simulated.**
- Scenario class is folder-style (small finite domains); linguistic/structural
  diversity is Phase 4.
- UNAVAILABLE references (HopToM, DEL-ToM, "Public Lies and Recoveries", …) must
  be obtained before novelty/related-work claims are finalized.

## Model families: implemented vs. interface-only

| family | adapter | status |
|---|---|---|
| Anthropic Claude | `AnthropicAdapter` (SDK `anthropic`) | **implemented** (untested without key/SDK) |
| OpenAI GPT | `OpenAICompatibleAdapter` (SDK `openai`) | **implemented** |
| Google Gemini | `GeminiAdapter` (SDK `google-generativeai`) | **implemented** |
| DeepSeek | `OpenAICompatibleAdapter` (OpenAI-compatible endpoint) | **implemented** |
| Qwen / Llama | `OpenAICompatibleAdapter` via Ollama/vLLM/DashScope-compat `base_url` | **implemented** (local or hosted) |
| Claude via Claude Code login | `ClaudeHeadlessAdapter` (`claude -p`, OAuth) | **implemented + run live** (Sonnet) |

All call their SDK lazily and read the key from the environment; none has been
run against a live endpoint in this session (no keys, offline). Model
identifiers are **user-supplied** — none are invented or defaulted.

## Ready for real experiments?

Yes, pending credentials and approval. The renderer, parser (with parse-failure
reporting), adapters, controller (non-invasive probing), matrix, pilot runner,
cost/call gates, and stats are implemented and mock-tested. What remains is
operational: supply real model ids + keys in a pilot config and run with
`--execute`.

## Next recommended task (single, concrete)

**Run the budgeted real pilot.** Provider adapters now exist. Remaining:
fill `configs/pilot_real_template.json` with real model ids + set the key env
vars (or point Qwen/Llama at a local Ollama/vLLM `base_url`), confirm
`cost_limit_usd`/`max_calls`, then `eh pilot --config ... --execute` with user
approval. Validate parse-failure rates on each model before trusting its
answers, label all numbers as model output, and add the Phase-6 hierarchical
model for the capability/role/difficulty-adjusted H6 test.
