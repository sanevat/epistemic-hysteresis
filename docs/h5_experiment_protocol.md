# H5 — PAER Evaluation — Protocol

**Status: executed.** Stage A: `docs/h5_stageA_findings.md`. Stage B (confirmatory):
`docs/h5_results.md`. This document is the frozen protocol; no model call is made by this
milestone.
- Method: `docs/h5_paer_method.md`.
- Pre-registration: `docs/h5_preregistration.md`.
- Code: `rich/paer.py`, `rich/h5_design.py`, `rich/h5_power.py`,
  `rich/h5_analysis.py`. The runner's `Conversation.method` defaults to the
  frozen prompt, so earlier configs are unaffected.
- Frozen artifacts:
  - `configs/h5_split.json`
  - `configs/h5_dev_claude_headless.json`
  - `configs/h5_test_claude_headless.json`
  - `configs/h5_test_feasibility_claude_headless.json`
  - `results/h5_manifest.json`
  - `results/h5_power.json`

## Materials
**Unchanged from H4:** the 18 H4 families, their certified slots, oracle targets
and baselines.

**Split.** Family-level and stratified by report variant, seed 20261108:
- **dev (6):** 2 none, 2 value, 2 flag;
- **test (12):** 4 each.

**Prior exposure** (delivery-protocol cells run in pilot, held-out or H1/H2):
- 9 of 12 test families and 3 of 6 dev families.
- All 18 families were run in H4 with the S0 prompt, so **S0 test prompts are
  byte-identical to H4 prompts** (tested).
- The evaluated model is stateless across calls. Exposure is a researcher-side
  issue: PAER was motivated by the H4 mechanism aggregated over all 18 families.
  It was not tuned on any family-level data or any model output.

**Cells and slots.** One certified slot per role per class:

| class | cells | contrast |
|---|---|---|
| licM | value:Mp / value:Mm | J_M |
| licD | value:Dp / value:Dm | J_D |
| invR | value:N / retract:N | J_K |

## Stages and budget (exact)

| stage | families | methods × cells | replicates | conversations = invocations | hard cap | duration at ≈ 9–12 s/call |
|---|---|---|---|---|---|---|
| **A — development** | 6 dev | U, C, PAER × 6 cells | licM 2, others 1 | **288** (96 per method) | **317** | ≈ 0.8–1.0 h |
| **B — confirmatory** | 12 test | S0, U, C, PAER × 6 cells; A1–A4 × licM | R_M = 4, R_o = 2 | **2304** (S0/U/C/PAER 384 each; A1–A4 192 each) | **2534** | ≈ 6–8 h, ≥ 2 sessions |
| B feasibility | 12 test | same | R_M = 3, R_o = 1 | 1536 (240 / 144) | 1690 | ≈ 4–5 h |

- **Total main design: 288 + 2304 = 2592 invocations; caps 317 + 2534.**
- **Separate ledgers:** `h5-dev` and `h5-test` (feasibility: `h5-test-feasibility`).
- **Guards:**
  - crash-safe cumulative caps;
  - duplicate refusal (conversation ids include the method);
  - CLI version / model / binary-hash guards;
  - subscription authentication only, with API keys stripped from the child.
- **Execution:** a detached runner with `DISABLE_AUTOUPDATER=1`, stopped after 3
  consecutive failed calls. Expect a usage-limit interruption in Stage B; it is
  resumed from the first conversation not in the ledger.

**Cost reference.** H4 S0 calls averaged 457 output tokens and a list-equivalent
$0.060 per call.
- PAER adds ≈ 315 input tokens, plus any longer reasoning.
- Expected list-equivalent cost: ≈ $0.06–0.09 per call, i.e. ≈ $20–25 for Stage A
  and ≈ $140–210 for Stage B.
- Measured token use per method is a pre-registered secondary outcome.

## Matched prompts
- **Shared text:** every method shares the frozen header, rules, observations,
  question and answer line byte for byte (tested). One method block sits between
  the observations and the question.
- **Length:** prompt length differs by design (+0 to +1,304 chars). Ablation A1 is
  length-matched to PAER (+1,304 vs +1,260) and separates "more text / more
  instructions" from the deterministic ledger.
- **Order:** all methods and cells are interleaved in one randomized order. Every
  quarter of the order contains every method (tested).

## Power (`results/h5_power.json`; paired model, 1000 simulations)
**Main design, 12 families, R_M = 4.** P(SUPPORTED) for each scenario:

| contrast | central | pessimistic | near-deterministic (H4-like) |
|---|---|---|---|
| H5a, PAER strong (J_M 0.16 → 0.70) | 1.00 | 0.98 | 0.97 |
| H5a, PAER moderate (→ 0.51) | 0.92 | 0.75 | 0.76 |
| H5a, PAER weak (→ 0.33) | 0.34 | 0.20 | 0.20 |
| H5b vs simple, no help | 0.91 | 0.75 | 0.73 |
| H5b vs simple, some help (J_M 0.28), PAER moderate | 0.58 | 0.42 | 0.41 |
| ablation: component removes the whole effect | 0.92 | 0.76 | 0.73 |
| ablation: component removes half | 0.39 | 0.27 | 0.25 |
| false positive (PAER = S0) | 0.02 | 0.01 | 0.01 |

**Equivalence and guardrails**
- Equivalence ±0.20 when PAER = simple prompting (both moderate): P = 0.19–0.49.
- Non-inferiority ±0.20 of J_D for identical methods: P = 0.50–0.59.
- These are stated limitations: 12 families cannot establish equivalence or
  non-inferiority reliably.
- **Feasibility design (R_M = 3, R_o = 1):** H5a at a moderate effect has power
  0.84 (central) and 0.64 (near-deterministic).

## Verification (pre-execution)
- **Prompts:** 984 unique prompts (dev + main test), all hashed. Every prompt is
  depth-certified (354 certified, 630 surface-matched), with 0 isolation leaks and
  preflight OK.
- **Information state only:** PAER prompts are a function of the agent's
  information state (cell-constancy test; rendering with the system builder
  disabled).
- **S0 identity:** S0 prompts are byte-identical to the frozen H4 prompts.

## Execution (requires separate authorization)
```powershell
# Stage A (development)
.\.venv\Scripts\eh.exe f2r-pilot --config configs/h5_dev_claude_headless.json --prefix results/h5_dev_smoke --slice 0:1 --execute
.\.venv\Scripts\eh.exe f2r-pilot --config configs/h5_dev_claude_headless.json --prefix results/h5_dev --slice 1: --execute
.\.venv\Scripts\eh.exe h5-analyze --stage dev --sessions results/h3_h4_smoke_sessions.jsonl,results/h3_h4_main_sessions.jsonl,results/h5_dev_smoke_sessions.jsonl,results/h5_dev_sessions.jsonl --out results/h5_dev_analysis.json
# freeze (PAER v1.0 or v1.1 under the revision rule) and commit, then Stage B
.\.venv\Scripts\eh.exe f2r-pilot --config configs/h5_test_claude_headless.json --prefix results/h5_test_smoke --slice 0:1 --execute
.\.venv\Scripts\eh.exe f2r-pilot --config configs/h5_test_claude_headless.json --prefix results/h5_test --slice 1: --execute
.\.venv\Scripts\eh.exe h5-analyze --stage test --sessions results/h5_test_smoke_sessions.jsonl,results/h5_test_sessions.jsonl --raw results/h5_test_smoke_raw.jsonl,results/h5_test_raw.jsonl
```

**Stage A** analyzes the dev families. Its S0 reference comes from the H4 records
for those prompts (identical prompts, non-contemporaneous), and it is descriptive
only.
