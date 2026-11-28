# H6 — Cross-Model Generalization — Experiment Protocol

**Status: prepared and frozen 2026-11-11. NOT executed. No model has been called.
No stage is authorized.**

Hypotheses, definitions and decision rules: `docs/h6_preregistration.md`.
This document covers execution: stages, model access, matched conditions,
budget, power and validity risks.

## 1. What is evaluated

Frozen PAER v1.0 against standard prompting (S0), the two frozen simple prompts
(U, C) and two strong simple baselines (E, A1), on 24 new families, in:
- **Part I:** single-model reasoning, per model (Claude anchor, GPT, Gemini, one
  open-weight model);
- **Part II:** live two-agent sessions over every ordered pair of those models.

## 2. Stages and gates

Each stage needs its own explicit authorization. Nothing runs automatically.

| stage | content | calls (planned / hard cap) |
|---|---|---|
| 0 | Pin model ids, snapshots, prices and cost limits in `configs/h6_models.json`; commit; build run configs with `eh h6-config`; smoke = the first conversation of the frozen order, per model | 1 per model, inside the Stage I caps |
| I | Part I, every model, the same frozen order | 3,456 / 3,801 per model |
| I-analysis | `eh h6-analyze`; raw data committed before analysis | 0 |
| II-A | Part II compliance pilot: homogeneous pairs, 4 non-confirmatory families | 240 per model (max) |
| II-B | Part II confirmatory live sessions | 2,928 per model (max, 4 models) |

**Gates**
- Stage I starts only if every pinned model passes its smoke call: the endpoint
  answers, the returned model string equals the pinned one, the answer parses.
- A model enters Part II only if its Part I invalid-response rate is ≤ 10%.
- The action prompt may be revised once after II-A, under the rule in the
  pre-registration. PAER, probes, families and scoring cannot change at any gate.

**Feasibility alternative for Stage I:** `configs/h6_single_schedule_feasibility.json`,
1,728 calls per model (cap 1,900), R_M = 2, R_o = 1. Its power is lower (section 6).

## 3. Model access requirements

| slot | role | access | credential | pinned now |
|---|---|---|---|---|
| `claude` | anchor | Claude Code headless, CLI 2.1.317, model `claude-sonnet-5-5` | subscription login (no API key; key variables are stripped) | yes |
| `gpt` | new | OpenAI Chat Completions over HTTPS | `OPENAI_API_KEY` | **no** |
| `gemini` | new | Gemini `generateContent` over HTTPS | `GEMINI_API_KEY` | **no** |
| `open` | new | one open-weight model on an OpenAI-compatible host | host key, e.g. `OPENROUTER_API_KEY` | **no** |

- **Not available on this machine today:** none of the three API keys is set;
  no local model server is installed; the GPU has 4 GB, so local inference of a
  competitive open-weight model is not feasible. The open-weight model must be
  hosted.
- **To pin per new model (experimenter's decision, from the provider's own
  documentation):** the exact model id, preferably a dated snapshot; the exact
  string the endpoint returns as its model version; the base URL; the list price
  per million input and output tokens; a cost limit in USD. For the open-weight
  model also the host and the weights revision or quantization.
- **No identifier is invented in this repository.** `eh h6-config` refuses a slot
  with a null id, price or cost limit.
- **No SDK is needed.** `agents/http_api.py` uses only the standard library.
- **Rate limits:** the runner is sequential, one call at a time per model. Models
  run as separate processes, each under its own authorization id
  (`h6-single-<slot>`), sharing the ledger file.

## 4. Matched evaluation conditions

| condition | setting |
|---|---|
| user prompt | byte-identical across models (SHA-256 in `results/h6_manifest.json`) |
| system text | the same sentence for every model (the H5 text) |
| order | one randomized order (seed 20261112), identical for every model |
| sampling | provider default; no temperature or seed is sent |
| output limit | 8,192 tokens for the API models (covers hidden reasoning) |
| tools, memory, history | none; one stateless call per probe |
| retries | at most one retry, for technical failures only; every attempt is charged |
| parser | the frozen H5 answer parser, the same for every model |

**Not matchable, stated openly:** the Claude anchor runs through the Claude Code
harness (its own system prompt, tools disabled), the others through raw APIs;
hidden-reasoning budgets and sampling defaults differ by provider. All
confirmatory contrasts are therefore within a model. Between-model differences
are descriptive.

## 5. Information isolation and certification (verified offline)

- 1,152 unique Part I prompts: 0 isolation leaks, every one with a verified
  lower-depth certificate (768 surface-matched, 384 plain).
- Every method prompt is a function of the asked agent's information cell
  (tested by re-rendering from every run in the cell).
- Part II action prompts contain only the acting agent's own observation prefix;
  the move menu is constant; the required act is a function of that prefix
  (checked over every run of the systems used, and against an independent rule
  follower).
- 0 of the H6 prompts equal an H4/H5 prompt.
- `rich/paer.py` is byte-identical to the Stage A commit `de51687`
  (SHA-256 `1650cbb3…ca48`, recorded in the manifest and tested).

## 6. Statistical power (`results/h6_power.json`, 400 simulations per cell)

**Part I, per model, 24 families, R_M = 4.** Power to reach SUPPORTED at
α = 0.05 and at α = 0.05/3 (the first Holm step with three new models), over the
three variance scenarios:

| true effect on J_M | α = 0.05 | α = 0.0167 |
|---|---|---|
| full repair of a Claude-like deficit (+0.84) | 1.00 | 1.00 |
| full repair of a mid deficit (+0.50) | 1.00 | 0.99–1.00 |
| strong partial (+0.51) | 1.00 | 1.00 |
| moderate partial (+0.31) | 0.94–0.99 | 0.86–0.97 |
| weak partial (+0.17) | 0.51–0.70 | 0.30–0.49 |
| none | 0.01–0.04 (false support) | ≤ 0.03 |

- With no effect, CONTRADICTED is reached with probability 0.66–0.95.
- A model with no deficit (S0 J_M ≈ 0.90) is classified CONTRADICTED with
  probability 0.70–0.85.
- **Feasibility schedule (R_M = 2):** moderate effect 0.79–0.93 at α = 0.05 and
  0.62–0.83 at α = 0.0167; CONTRADICTED under no effect only 0.35–0.76.
- **Blocks:** the 6 `new_structure` families alone give 0.71 for a full repair
  and 0.15 for a moderate one; the block analysis is descriptive.
- Effects below about +0.2 are under-powered. An undetected effect is not
  evidence of absence unless the CONTRADICTED bound is met.

**Part II, 12 families.** Pair-type effect δ on balanced accuracy:

| δ | 3 models | 4 models |
|---|---|---|
| 0 (false support) | 0.04–0.05 | 0.03–0.10 |
| −0.10 | 0.27–0.74 | 0.64–0.92 |
| −0.20 | 0.79–1.00 | 0.98–1.00 |
| −0.30 | 0.99–1.00 | 1.00 |

- The upper false-support figure (0.10) occurs when one model is a much less
  compliant actor: multiplicative compliance is not additive, so the contrast
  registers it. This is disclosed, not corrected.
- With δ = 0 the CONTRADICTED bound (±0.20) is met with probability ≈ 1.00.

## 7. Budget

**Invocations**

| item | per model | 4 models |
|---|---|---|
| Stage I main | 3,456 (cap 3,801) | 13,824 (cap 15,204) |
| Stage I feasibility alternative | 1,728 (cap 1,900) | 6,912 (cap 7,600) |
| Stage II-A pilot (max) | 240 | 960 (cap 1,056) |
| Stage II-B (max) | 2,928 | 11,712 (cap 12,883) |
| Stage II-B with 3 models (max) | 2,196 | 6,588 (cap 7,246) |

Part II counts are maxima: a deviation ends a session early.

**Cost estimate, USD.** Input ≈ 670 tokens per call (measured from the prompts).
Billed output per call, including hidden reasoning, is unknown before the run:
500 (low), 2,000 (central), 6,000 (high). Prices are **assumed** indicative list
prices per million tokens (GPT 5 / 30, Gemini 2 / 12, open-weight 0.6 / 2.5) and
must be replaced by the pinned ones.

| item | GPT | Gemini | open-weight | metered total (central; low–high) |
|---|---|---|---|---|
| Stage I main | 219 (63–634) | 88 (25–253) | 19 (6–53) | **325** (94–940) |
| Stage I feasibility | 109 (32–317) | 44 (13–127) | 9 (3–27) | 163 (47–470) |
| Stage II-B, 4 models | 185 (54–537) | 74 (21–215) | 16 (5–45) | **275** (80–797) |
| Stage II-B, 3 models | 139 (40–403) | 56 (16–161) | — | 195 (56–564) |

- **Claude anchor:** subscription, no metered cost. List-equivalent ≈ $218 for
  Stage I and ≈ $184 for Stage II-B. It is 3,456 + 240 + 2,928 = 6,624 calls,
  about three times H5 Stage B, so several usage-limit windows are expected.
- **Whole programme (main schedule, 4 models):** ≈ 26,500 calls; metered cost
  ≈ $620 central, ≈ $1,800 at the high output assumption.
- **Hard limits:** a per-model `cost_limit_usd` stops a run when reached; the
  attempt caps are enforced through the crash-safe ledger
  (`results/f2r_invocation_ledger.jsonl`), which refuses duplicate conversations
  after a restart.
- **Duration:** Claude ≈ 6.5 s per call (≈ 6 h for Stage I, plus waits). API
  latency with hidden reasoning is unknown; at 5–30 s per call Stage I takes
  5–29 h per model, run in parallel across models.

## 8. Validity risks

**Scope of "new"**
1. Only 6 families are structurally new. The other 18 reuse structures that
   Claude answered in H4/H5 under a different vocabulary and layout. The formal
   space of this protocol has no further certified structures.
2. The rule and message wording is the frozen template. PAER v1.0 reads the
   canonical message forms, so wording generalization is not tested.
3. PAER's text was written after H4 results on the 18 structures (it was not
   revised after Stage A). The `new_structure` block is the cleanest test, and it
   is small.

**Cross-model comparability**
4. Harness mismatch: the Claude anchor uses Claude Code, the others raw APIs.
5. Hidden reasoning and sampling defaults differ and cannot be equalized.
6. Hosted endpoints can change silently. Mitigation: dated snapshots, the drift
   guard on the returned model string, full payloads kept. An open-weight host
   may serve a quantized variant; the host is pinned and recorded.
7. The answer parser was written for Claude's output style. Mitigation: it is
   frozen; raw outputs are kept; a strict-format sensitivity analysis and an
   invalid-as-error analysis are pre-registered; a LOW COMPLIANCE label applies
   above 10% invalid responses.
8. Output truncation by reasoning models would produce empty answers; the output
   limit is set high and empty completions are counted as invalid.

**Interpretation**
9. Baselines of the new models are unknown. A model without the deficit yields
   "no deficit to repair", which says nothing about PAER.
10. PAER is at ceiling on Claude; the design cannot rank PAER against anything
    stronger there.
11. E was written with knowledge of the H5 results. It is deliberately the
    strongest simple prompt we could state; this is conservative for PAER.
12. 24 families resolve effects of about 0.3 and larger. Weak effects are
    under-powered, and so are the guardrails and the block analysis.
13. The results are behavioural. They do not show internal provenance tracking.

**Part II specifically**
14. Delivery is normalized and moves come from a menu. This is genuine
    interaction (the acts and the partner's beliefs are produced by models) but
    not free-form dialogue.
15. In a compliant session the recipient sees the Part I prompt, so a pair-type
    effect on oracle accuracy can only come from protocol deviations. The
    expected outcome is CONTRADICTED.
16. The intention-to-treat score mixes acting and reasoning; compliance is
    reported separately so the two can be told apart.
17. The contrast removes additive individual effects only; non-additive
    compliance appears as a small pair effect.
18. The partner's "actual belief" is measured by a stateless probe, with its own
    response noise.
19. Subscription limits can split the Claude share of the sessions across days,
    so pairs involving Claude may not be contemporaneous with the others.

**Process**
20. No H6 call has been made, so API request formats are verified only against
    fake transports. The Stage 0 smoke call is the first real check; a format
    fix there is an engineering change, logged, and cannot touch prompts.
21. Model identifiers and prices are not yet pinned; the cost table is an
    estimate under assumed prices and an assumed output length.

## 9. Offline verification (2026-11-11)

- 605 of 605 offline tests pass (579 earlier + 26 for H6), including every
  earlier manifest-hash test: no H4/H5 prompt changed.
- `eh h6-prepare` regenerates the frozen families, schedules and manifest
  deterministically (tested).

## 10. Not part of H6

The original H3, free-form agent experiments and domain generalization are not
included and are not prepared here.
