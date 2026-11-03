# H1/H2 Correction-Timing Experiment — Protocol

**Status: prepared and frozen; NOT executed.** No model call is made by this
milestone.
- Pre-registration: `docs/h1_h2_preregistration.md`.
- Manifest: `results/h1_h2_manifest.json`.
- Code: `rich/h1_design.py`, `rich/h1_power.py`, `rich/h1_calibration.py`,
  `rich/h1_analysis.py`.

The oracle, its semantics and the plausibility settings are frozen and
unchanged. Earlier records (pilot, held-out, stability) are unchanged.

## 1. Question
Does changing the **correction history** affect higher-order epistemic recovery
**beyond what the model's ordinary instability under identical prompts
produces**?

## 2. Materials
**Reference model.** F2-HO-R (interpreted system with plausibility; default
"failures are rare"). Early (a), delayed (b) and recency-control (r) histories
are **globally depth-3 bisimilar**: every counterfactual run of one layout is
depth-3 equivalent to its counterpart. So the agents in compared arms have
**identical information under the reference model**, and every probe has the
same target in every arm. This was verified for all 91 eligible items, and for
all 32 design items *in their assigned paraphrase*.

**Item eligibility (formal only; no model data consulted):**
1. A candidate item (both agents believe the truth).
2. At least 2 **certified** tie-UNKNOWN belief probes across the two roles.
3. a ≡ b ≡ r (globally).

This yields **91 of 144** candidates.

**Frozen order.**
- The six strata (correction × report kind) are each shuffled with seed
  20261104 and interleaved round-robin. The design uses the **first N**, so every
  prefix is balanced.
- Paraphrase alternates along the order (t0 / t2) and varies *between* items.

**Frozen design items** (`configs/h1_h2_items.json`, ranks 0–31):
- 32 items, 5–6 per stratum, 16 in t0 and 16 in t2.
- **Prior exposure:** 24 never run before, 5 from the held-out set, 3 from the
  frozen pilot set. A sensitivity analysis excludes the 8 exposed items.

**Probe allocation per (item, role):**
- **PRIMARY:** certified tie-UNKNOWN higher-order *belief* probes, 2.25 per item
  on average. These are the questions that require resolving equally normal
  explanations.
- **SECONDARY** (asked once per arm, in A and B only):
  - first-order belief (A, B);
  - certified non-tie higher-order belief;
  - the knowledge counterparts of the primary probes.

**Primary probe selection** was by formal class, never by past error rates.
Probes are stateless, single invocations, so asking a subset does not change any
history.

## 3. Arms (one schedule, executed contemporaneously)
| arm | history | primary probes | secondary probes |
|---|---|---|---|
| **A** early correction | layout a | R replicates | once |
| **B** delayed correction | layout b | R replicates | once |
| **C** exact same-history repeat | layout a, independent invocations (replicate ids ≥ 100) | R replicates | — |
| **D** recency control | layout r (fillers first; correction last, as in B; lag as in A) | R replicates | — |
| **E** non-tie and knowledge questions | (as secondary probes in A and B) | — | once |

- **Execution order:** the entire conversation list is **randomly permuted**
  (seed 20261105). All four arms are interleaved throughout the run (tested: every
  quarter of the order contains every arm), which balances time-of-day and
  backend drift.
- **The same-history control is contemporaneous:** C runs in the same window as
  A and B.
- **Remaining physical differences between arms:**
  - prompt **length is identical** across a/b/r for all 64 item-role pairs (the
    same message multiset);
  - only **order** differs. In a, the first correction/verification line is at
    position 3–4; in b and r it is at position 5–6, after the two filler
    notices;
  - contextual salience therefore differs only through position and recency.

  The A-vs-D and D-vs-B contrasts split the B−A contrast into "recency at matched
  lag" and "timing at matched recency". They remain confounded with the position
  of the misinformation onset (an age–period–cohort constraint).

## 4. Sampling-noise calibration (`results/h1_h2_noise_calibration.json`)
Calibrated from all existing Claude Sonnet records: 608 responses from the
pilot, the exact repeat and the held-out evaluation.

| quantity | value |
|---|---|
| tie-UNKNOWN belief error rate p₀ | **31/92 = 0.337** |
| same-history disagreement on that class | **15/32 = 0.469** |
| disagreement expected under i.i.d. Bernoulli | 0.460 (both correct 13 vs 13.1; both wrong 4 vs 4.1): a close fit |
| between-position heterogeneity (within item) | ≈ 0 |
| between-item heterogeneity (probability scale) | **σ ≈ 0.26**, partly the adversarially selected pilot items vs held-out items |
| first-order / non-tie belief / knowledge error | 0/160 · 5/132 · 3/224 |
| exact-repeat disagreement, all questions | 19/160 |

Repeated calls are **not** treated as independent units. The item is the unit
of inference. Item, role, position, paraphrase and effect heterogeneity all enter
the power model (§5).

## 5. Power (`results/h1_h2_power.json`, `rich/h1_power.py`)
- **Model:** response-level Bernoulli with
  - item difficulty σ_item;
  - paraphrase σ_para (between items);
  - role σ_role;
  - probe position σ_pos;
  - effect heterogeneity τ.

  The primary-probe counts are the **actual** counts of the frozen allocation.
- **Test:** the pre-registered item-level two-sided sign-flip (1000 simulations
  × 499 permutations).
- **Scenarios:**
  - central: σ_item 0.26 (calibrated), σ_para 0.05, σ_role 0.03, σ_pos 0.05,
    τ 0.05;
  - optimistic: σ_item 0.15, all other terms 0;
  - pessimistic: σ_item 0.30, σ_para 0.10, σ_role 0.05, σ_pos 0.10, τ 0.10.
- **Type-I error** of the test under clustering (central): 0.029–0.050 at Δ = 0;
  the same-history placebo C − A gives 0.034–0.039. It is calibrated, slightly
  conservative.

Power at Δ = 0.10 / 0.15 / 0.20 (central scenario, pessimistic in brackets);
invocations are for the whole design:

| N items | R = 2 | R = 3 | R = 4 | R = 6 |
|---|---|---|---|---|
| 16 | .16/.34/.57 (584) | .26/.51/.80 (728) | .31/.61/.87 (872) | .48/.82/.97 (1160) |
| 24 | .27/.55/.79 (872) | .40/.73/.92 (1088) | .49/.83 [.77]/.97 (1304) | .68/.95/1.0 (1736) |
| **32** | .36/.68/.91 (1160) | **.53/.86 [.81]/.98 (1448)** | .60/.94/1.0 (1736) | .81/.99/1.0 (2312) |
| 48 | .53/.87/.99 (1732) | .71/.96/1.0 (2164) | .82/.99/1.0 (2596) | .94/1.0/1.0 (3460) |
| 64 | .68/.95/1.0 (2336) | .84/.99/1.0 (2928) | .93/1.0/1.0 (3520) | .99/1.0/1.0 (4704) |

**Chosen:** N = 32, R = 3. It is the cheapest design with power ≥ 0.80 at the
smallest effect of interest (Δ = 0.15) under **both** the central (0.86) and the
pessimistic (0.81) scenarios. It is under-powered for Δ = 0.10 (0.53); detecting
that would need N = 48, R = 4 (2596 invocations). No fixed "N per arm" from
earlier milestones was reused.

## 6. Invocation budget (exact; `results/h1_h2_manifest.json`)
| design | conversations | A | B | C | D | **total planned** | uncapped worst case | **hard global cap** | duration at 6.5 s |
|---|---|---|---|---|---|---|---|---|---|
| **main (N = 32, R = 3)** | 768 | 508 | 508 | 216 | 216 | **1448** | 2896 | **1593** | ≈ 2.6 h |
| feasibility (N = 16, R = 3) | 384 | 256 | 256 | 108 | 108 | **728** | 1456 | **801** | ≈ 1.3 h |

- **Caps:** every subprocess attempt (including failures and retries) is charged
  to a persistent, crash-safe ledger (`authorization_id` h1-h2-main /
  h1-h2-feasibility).
- **Guards:** restarts cannot duplicate logged conversations. CLI-version and
  model-drift guards apply (2.1.317, claude-sonnet-5-5).
- **Billing:** subscription authentication only.
- **Cost:** about $87 / $44 list-equivalent at the observed ≈ $0.06/call.

## 7. Verification (pre-execution)
- All **800 unique prompts** of the main design are rendered and hashed (SHA-256
  in the manifest).
- 0 isolation leaks.
- Every higher-order prompt is depth-certified (544 certified, 148 of them
  surface-matched; the 256 without a certificate are first-order probes).
- Oracle targets are recorded per prompt.
- a ≡ b ≡ r is verified per item.

## 8. Execution procedure (requires separate authorization)
1. Offline tests.
2. Re-verify the manifest hashes.
3. Smoke test (the first conversation of the randomized schedule), checking
   mechanics only.
4. The remaining schedule within the same ledger cap.
5. `eh h1-analyze` with the frozen analysis.

```powershell
.\.venv\Scripts\eh.exe f2r-pilot --config configs/h1_h2_claude_headless.json --prefix results/h1_h2_smoke --slice 0:1 --execute
.\.venv\Scripts\eh.exe f2r-pilot --config configs/h1_h2_claude_headless.json --prefix results/h1_h2_main --slice 1: --execute
.\.venv\Scripts\eh.exe h1-analyze --sessions results/h1_h2_smoke_sessions.jsonl,results/h1_h2_main_sessions.jsonl
```

(The feasibility option is identical with `configs/h1_h2_feasibility_claude_headless.json`.)
