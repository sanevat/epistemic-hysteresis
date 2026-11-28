# H4 / Protocol-Invariance Repair-Protocol Experiment — Protocol

**Naming:** "Protocol Invariance" (PI) is the epistemically-equivalent protocol
comparison. It is **not** the programme's original H3 (update-order
noncommutativity), which this experiment does not test. File names keep the
historical `h3_h4` prefix.

**Status: prepared and frozen; NOT executed.** No model call is made by this
milestone.
- Pre-registration: `docs/h3_h4_preregistration.md`.
- Taxonomy motivating the design: `docs/h3_h4_overattribution_taxonomy.md`.
- Code: `rich/h34_design.py`, `rich/h34_power.py`, `rich/h34_analysis.py`,
  `rich/h34_baselines.py`, `rich/h3_taxonomy.py`.
- Frozen artifacts:
  - `configs/h3_h4_items.json`
  - `configs/h3_h4_claude_headless.json`
  - `configs/h3_h4_feasibility_claude_headless.json`
  - `results/h3_h4_manifest.json`
  - `results/h3_h4_power.json`
  - `results/h3_h4_overattribution_taxonomy.json`

## 1. Question
Higher-order errors are almost entirely over-attribution under acknowledgment
silence (taxonomy). Repair protocols differ in which acknowledgments exist. That
raises three questions:
1. **Evidence use (H4).** When a repair protocol makes an attribution
   *legitimately* knowable or unknowable, do the model's attributions follow
   (genuine reasoning)?
2. **Composition (descriptive).** Or do protocol differences in error merely
   reflect changes in what can be known (target composition)?
3. **Invariance (Protocol Invariance, PI).** Where a protocol change leaves the epistemic state
   unchanged, do answers stay the same?

## 2. Oracle extension (frozen semantics preserved)
`Item.ack` sets the acknowledgment regime **of the correction only**:

| regime | rule |
|---|---|
| `delivery` (default) | the frozen protocol: the recipient answers the correction with "received" (e2) |
| `none` | the correction is not answered. The prompt states: *"Exception: a correction is NOT answered with "received", so its sender never learns whether it arrived."* |
| `mutual` | as delivery; then the sender confirms the reply with *"Got your 'received' for my correction."* (f2). The confirmation can be lost and is not answered. |

**What `none` and `mutual` change**
- The plausibility of losing f2 is κ + 1, like every loss.
- Under `none`, e2 does not exist.

**`Item.presume` (offline only).** It adds plausibility penalties; it is never
rendered and is used only by the taxonomy and the structured baselines.

**Preservation is verified**
- **Default behaviour is byte-identical to commit `1a555d1`:**
  - 1,908 item variants × 12 probes: runs, κ, both prompt variants, targets and
    all baseline answers give identical SHA-256 digests;
  - all 800 H1/H2 prompts and their targets are identical;
  - a pinned digest test covers both points.
- **The new regimes satisfy every semantic check:** KD45 belief, S5 knowledge,
  knowledge ⇒ belief, partition cells, target constant on cells, injective
  rendering.

## 3. Design
**Family.** A report variant (none / value / flag) × a background actual run of
the channel *outside* the correction chain (d1, e1, cr, d3, e3), with the source
having verified and the correction delivered. There are 30 distinct families.

**Cell.** Family × correction kind K × condition:

| condition | regime | actual run | named protocol |
|---|---|---|---|
| N | none | – | **ordinary correction** (K = value) / **explicit retraction** (K = retract) |
| Dp | delivery | reply arrived | **delivery acknowledgment** |
| Dm | delivery | reply lost | delivery acknowledgment, broken chain |
| Mp | mutual | confirmation arrived | **mutual acknowledgment** |
| Mm | mutual | confirmation lost | mutual acknowledgment, broken chain |

(value, Dp/Dm) is the frozen F2-HO-R protocol.

**Slot.** Family × role assignment × higher-order belief probe (AB, ABA, BA,
BAB).

**Slot classes.** Formal, fixed by the oracle, and depth-certified in every cell
used:

| class | definition | what it isolates |
|---|---|---|
| **licD** | value correction: target(Dp) = true value, target(Dm) = UNKNOWN by a tie | the delivery acknowledgment *licenses* the attribution |
| **licM** | value correction: target(Mp) = true value, target(Mm) = UNKNOWN by a tie (depth 3) | the *confirmation* licenses it |
| **invR** | retraction: UNKNOWN by a tie on the **same** tie variables in N, Dp and Mp; and target(value, N) = true value | the protocol changes nothing knowable; only the bare retraction removes the warrant |

**Separating reasoning from legitimate knowledge**
- **Value corrections:** under N, Dp and Mp *every* higher-order belief target
  is the true value. With no acknowledgment expected, the agent may presume
  delivery. UNKNOWN targets appear **only when an expected acknowledgment is
  missing** (Dm, Mm).
- **Consequence:** acknowledgment regimes *create* legitimate doubt. A raw "error
  under protocol X vs Y" therefore mixes the target mix with performance.
- **The design neutralizes this in three ways:**
  1. **Discrimination J:** the same slot is paired across a complete vs a broken
     chain. A fixed delivery presumption scores J = 0, the oracle J = 1, and a
     responder with constant bias scores J = 0 whatever the target mix.
  2. **Invariance:** PI is measured on slots whose target and explanation
     structure are identical across protocols.
  3. **Composition/within-class decomposition:** each raw protocol difference is
     split into the two parts, reported descriptively.

**Eligibility (formal only).** A family must have at least one certified slot of
every class over both roles, with identical classes in both paraphrases.
- **18 of 30** families qualify: 6 per report variant.
- **Each family has exactly 2 slots per class:**
  - licD: AB / BA, at depth 2;
  - licM: BAB / ABA, at depth 3;
  - invR: AB / BA.
- **All 18 are used.** They are ordered by a seeded, stratified round-robin
  (seed 20261106); the wording (paraphrase) alternates t0 / t2 along the order.

**Prior exposure.** 12 of 18 families had a delivery-protocol cell run before
(pilot, held-out or H1/H2); no `none` or `mutual` cell has ever been run. A
sensitivity analysis excludes the exposed families.

**Cells asked, with replicates per slot**

| cell | classes asked | replicates |
|---|---|---|
| value:N | licD, invR | R = 3 |
| value:Dp, value:Dm | licD | R = 3 |
| value:Mp, value:Mm | licM | R = 3 |
| retract:N, retract:Mp | invR | **R3 = 8** (decisive PI cells) |
| retract:Dp | invR | R = 3 |

**Order.** All 1,224 conversations are in one randomized, contemporaneous order
(seed 20261107). Every quarter of the order contains all 8 cells.

**Noise control.** Same-history variability comes from the within-cell
replicates. The PI validity gate is a replicate-split placebo inside retract:N.

## 4. Baselines (computed on the frozen slots; `results/h3_h4_manifest.json`)

| baseline | type | J_D | J_M | J_K | PI Δ |
|---|---|---|---|---|---|
| epistemic_oracle | reference | 1 | 1 | 1 | 0 |
| recursive_pessimistic | shallow, acknowledgment-aware | 1 | 0 | 0 | −0.33 |
| presumptive_content_delivery | structured: oracle + content-delivery presumption (fits 255/257 existing errors) | 0 | 0 | 1 | 0 |
| credulous_oracle | structured: ∃ instead of ∀ over explanations | 0 | 0 | 0 | 0 |
| egocentric_collapse | structured: bounded depth | 0 | 0 | 0 | 0 |
| recursive_perspective / latest_message | shallow | 0 | 0 | 1 | 0 |
| world_truth / flat_commitment / always_unknown | shallow | 0 | 0 | 0 | 0 |

**Each mechanism has a distinct signature.** So the model's (J_D, J_M, J_K)
profile, and its per-cell agreement with each baseline, locate it between them.
It is a mixture of mechanisms, not a single label.

## 5. Power (`results/h3_h4_power.json`, `rich/h34_power.py`)
**Simulation setup**
- Responses are Bernoulli with family, family×cell and slot random effects, at
  1000 simulations per cell.
- The test is the pre-registered family-level sign-flip.
- **Rates are calibrated from the taxonomy:**
  - value-target miss rate 0.06;
  - depth-2 correction-chain over-attribution 0.09;
  - retraction / verification ties 0.03;
  - confirmation ties have no data, so central 0.45 with a range.

**Main design (F = 18, R = 3, R3 = 8).** Values are P(SUPPORTED) / P(CONTRADICTED)
for central · optimistic · pessimistic:

| hypothesis | central | optimistic | pessimistic |
|---|---|---|---|
| H4a J_D (true ≈ 0.85) | 1.00 | 1.00 | 1.00 |
| H4b J_M (true ≈ 0.49) | 1.00 | 1.00 | 0.97 |
| H4b J_M (true 0.25) | 0.75 | 0.97 | 0.51 |
| H4b null: confirmation ignored, P(CONTRADICTED) | 0.74 | 0.70 | 0.72 |
| H4c J_K (true ≈ 0.91) | 1.00 | 1.00 | 1.00 |
| PI at Δ = 0.15 (base 0.03) | 0.78 | 0.99 | 0.47 |
| PI at Δ = 0.20 | 0.95 | 1.00 | 0.74 |
| PI at Δ = 0, P(CONTRADICTED) | 0.89 | 0.99 | 0.56 |
| PI at Δ = 0.15, base 0.30 | 0.86 | 0.92 | 0.62 |
| H4d at J_D − J_M = 0.40 | 0.94 | 1.00 | 0.68 |

**Error rates under the null.** Type-I ≤ 0.04 throughout. The placebo gate fires
falsely 0.02–0.03.

**Resolution limit.** SUPPORTED needs at least 7 families: Holm over three tests
with exact sign-flip p (tested).

## 6. Budget (exact; `results/h3_h4_manifest.json`)

| design | conversations | invocations | by cell | hard cap | uncapped worst case | duration at ≈ 8 s/call |
|---|---|---|---|---|---|---|
| **main** (F = 18, R = 3, R3 = 8) | 1224 | **1224** | retract:N 288 · retract:Mp 288 · retract:Dp 108 · value:N/Dp/Dm/Mp/Mm 108 each | **1346** | 2448 | ≈ 2.7 h |
| feasibility (F = 18, R = 2, R3 = 4) | 720 | **720** | 144 · 144 · 72 · 72 each | **792** | 1440 | ≈ 1.6 h |

**Ledgers.** `authorization_id` h3-h4-main / h3-h4-feasibility, with a crash-safe
cumulative cap, duplicate refusal, and CLI/model drift guards (2.1.317,
claude-sonnet-5-5).
- **Auth:** subscription only; API keys are stripped from the child.
- **Execution safeguards** (from the H1/H2 deviations):
  - a detached runner with `DISABLE_AUTOUPDATER=1`;
  - a watcher that stops after 3 consecutive failed calls;
  - a CLI binary hash check.

## 7. Verification (pre-execution)
- **Prompts:** 288 unique prompts, all rendered and hashed, with 0 isolation
  leaks.
- **Certificates:** **every** prompt is depth-certified (144 certified, 144
  surface-matched).
- **Cells:** semantic checks and accessibility pass for every cell.

## 8. Execution (requires separate authorization)
```powershell
.\.venv\Scripts\eh.exe f2r-pilot --config configs/h3_h4_claude_headless.json --prefix results/h3_h4_smoke --slice 0:1 --execute
.\.venv\Scripts\eh.exe f2r-pilot --config configs/h3_h4_claude_headless.json --prefix results/h3_h4_main --slice 1: --execute
.\.venv\Scripts\eh.exe h34-analyze --sessions results/h3_h4_smoke_sessions.jsonl,results/h3_h4_main_sessions.jsonl
```
