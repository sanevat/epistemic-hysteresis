# H3-R: Reduced Confirmatory Execution of H3 (Proposed, Not Authorized)

**Status.** Proposed 2026-11-26. **No H3-R model call has been made.** Execution requires explicit authorization of the ids `h3r-gpt_astra` and `h3r-claude`. H7 is not started.

**Relation to the frozen design.** The full H3 design frozen in `daaf248` (`docs/h3_preregistration.md`, `configs/h3_*.json`, `results/h3_manifest.json`) is **unchanged**, and its hashes are re-verified by `scripts/h3r_verify.py`. H3-R is a separately labelled execution plan with its own configs, manifest and authorization ids.

## 1. Why a confirmatory stage is needed

The feasibility stage (`docs/h3f_results.md`: 12 families, R = 1, no PAER) left the following open:

| | Claude Sonnet 5.5 | GPT-6 Astra |
|---|---|---|
| H3a (original H3) | CONTRADICTED, U +0.007, feasibility label only | **INCONCLUSIVE**, U +0.063 [−0.007, +0.139] |
| H3b | **INCONCLUSIVE**, T 0.875 | **INCONCLUSIVE**, T 0.50, p_Holm 0.13 |
| H3c | **not tested** | **not tested** |

**The feasibility observations are not confirmatory data.**
- They enter H3-R only as **planning input** to the power analysis (§4).
- Every H3-R estimate comes from new calls.
- H3-R replicate ids are 10, 11, 110 and 111. Feasibility used 0 and 100.
- `scripts/h3r_analyze.py` reads only `results/h3r_*` sessions and refuses any session with a non-H3-R replicate id. This is checked offline.

## 2. What H3-R keeps, unchanged

- **Families.** All **24 frozen families**:
  - oracle-commutative pairs: E1 same evidence; E2 bisimilar, identical targets at depths 1–5;
  - oracle-noncommutative pairs with a certified contrast at d\* ∈ {1, 2} (E3);
  - E4 depth certification recorded;
  - E5 heuristic temptation.
- **Matching.** Both name assignments (counterbalanced roles).
- **Prompts.** All 672 distinct H3-R prompts are **byte-identical** (sha256) to frozen H3 manifest prompts.
- **Arms.**
  - S0: o0, oc, on;
  - **S0rep, the exact repeat of o0 and oc**;
  - frozen PAER v1.0: o0, oc, on.
- **Probes.** On o0 and oc, the asked agent's chain at **depths 1–3**.
- **Analysis.** The frozen `rich/h3_analysis.py` with the family as the unit:
  - **cluster-aware inference**: a family sign-flip test and a 95% family bootstrap;
  - Holm over H3a–H3c per model;
  - unchanged margins: ±0.10 for H3a, 0.80 for H3b, ±0.20 for H3c;
  - unchanged decision rules: SUPPORTED, CONTRADICTED, ANOMALY or HARM, and INCONCLUSIVE.
- **Run harness.** The frozen harness unchanged:
  - `scripts/h3r_run.py` → `scripts/h3_run.py` → `h6_part1_run.py`;
  - crash-safe ledger, resume, model and CLI drift guards;
  - the Codex watchdog for GPT.

## 3. The only reduction

In the noncommutative member `on`, only the **contrast probe** at depth d\* is asked, in both S0 and PAER. The two shallower `on` probes are not asked.

This is the only `on` probe that any primary estimand uses:
- H3b: T at d\*;
- H3c: Q_nc at d\*.

The shallower `on` probes fed only the secondary depth-localization check, which was 0.00 [0, 0] for both models in feasibility. That check, and the `on` accuracy at non-contrast depths, are therefore **not estimable** in H3-R. Every other secondary analysis remains.

## 4. Power (pilot-calibrated plasmode; `results/h3r_power.json`, `rich/h3r_power.py`)

**Simulation model.**
- Each simulation draws F families with replacement from the 12 pilot families.
- Each call draws from that family's smoothed pilot answer distribution for its (member, depth) cell. Smoothing is Dirichlet, with α = 1 toward the model's pooled accuracy.
- The effects are set by scenario:
  - **H3a:** a clustered, systematic order effect. A share δ of (family, depth) cells prefer the runner-up answer in oc. The pilot scenario uses the observed o0/oc cells.
  - **H3b:** a target T. The contrast cells are mixed toward the oracle, or toward order-blindness.
  - **H3c:** a logit shift g of PAER correctness.
- The simulation uses the frozen estimands, decision rules and Holm. Each point has 400 simulations; the Monte Carlo SE is ≤ 0.025.

**Candidate executions** (invocations per model):

| design | families | R | on probes | calls/model |
|---|---|---|---|---|
| FULL (frozen) | 24 | 2 | all | 2,304 |
| **R2C (proposed)** | 24 | 2 | contrast only | **1,920** |
| R1 | 24 | 1 | all | 1,152 |
| R1C | 24 | 1 | contrast only | 960 |
| U12R2 | 12 unseen only | 2 | all | 1,152 |

**Probability of the decision** (rows marked † are the pilot-calibrated scenarios):

| model | test | scenario | FULL | **R2C** | R1 | R1C | U12R2 |
|---|---|---|---|---|---|---|---|
| GPT | H3a | † pilot order effect (E[U] 0.06): decisive (S or C) | 0.79 | **0.77** | 0.49 | 0.45 | 0.39 |
| GPT | H3a | no order effect: CONTRADICTED | 0.94 | **0.96** | 0.86 | 0.88 | 0.85 |
| GPT | H3a | δ 0.15 (E[U] 0.10): SUPPORTED | 0.57 | **0.58** | 0.38 | 0.43 | 0.13 |
| GPT | H3b | † pilot (E[T] 0.51): SUPPORTED | 0.87 | **0.85** | 0.75 | 0.71 | 0.38 |
| GPT | H3b | pilot pooled (E[T] 0.59): SUPPORTED | 0.60 | **0.59** | 0.40 | 0.40 | 0.18 |
| GPT | H3b | T 0.95: CONTRADICTED | 1.00 | **1.00** | 0.94 | 0.94 | 0.93 |
| GPT | H3c | g 1.0 (E[G] 0.12): SUPPORTED | 0.84 | **0.79** | 0.44 | 0.47 | 0.40 |
| GPT | H3c | g −1.0 (E[G] −0.14): HARM | 0.92 | **0.92** | 0.62 | 0.59 | 0.44 |
| GPT | H3c | g 0: CONTRADICTED | 0.98 | **0.96** | 0.95 | 0.96 | 0.94 |
| Claude | H3a | † pilot (E[U] 0.02): CONTRADICTED | 0.93 | **0.92** | 0.84 | 0.81 | 0.79 |
| Claude | H3a | δ 0.15 (E[U] 0.12): SUPPORTED | 0.72 | **0.70** | 0.57 | 0.57 | 0.20 |
| Claude | H3b | † pilot (E[T] 0.91): CONTRADICTED | 0.63 | **0.62** | 0.54 | 0.54 | 0.49 |
| Claude | H3b | T 0.875: CONTRADICTED | 0.43 | **0.42** | 0.34 | 0.33 | 0.33 |
| Claude | H3b | T 0.65: SUPPORTED | 0.52 | **0.51** | 0.21 | 0.22 | 0.18 |
| Claude | H3c | g 0 (Q_S0 0.88): CONTRADICTED, "no deficit" | 0.99 | **0.99** | 0.97 | 0.99 | 0.99 |
| Claude | H3c | g 1.0 (E[G] 0.05, ceiling): SUPPORTED | 0.39 | **0.44** | 0.16 | 0.19 | 0.10 |
| Claude | H3c | g −1.0: HARM | 0.57 | **0.58** | 0.29 | 0.33 | 0.20 |

### Reading the table

1. **R2C matches FULL.** Every primary probability differs from FULL by no more than the Monte Carlo error, at 83% of the calls.
2. **Every R = 1 design is clearly weaker** on the priorities:
   - GPT H3a decisive: 0.49 vs 0.77;
   - GPT H3b: 0.75 vs 0.85;
   - GPT H3c at g 1.0: 0.44 vs 0.79.
   - The frozen pre-registration already stated that R = 1 or F ≤ 16 is not defensible (§5).
3. **Confirming only on the 12 unseen families (U12R2)** is the weakest option. It is not proposed. Instead it is a labelled **secondary** analysis on the new H3-R data, together with the 12 feasibility families, all from new calls.
4. **There is no defensible design smaller than R2C.** Only removing the `on` shallow probes costs nothing on the primary tests.

### Disclosed limits (they hold for FULL as well)

- **Claude H3b.** If T is near the pilot value, the 0.80 criterion can be confirmed with probability of only about 0.6, and about 0.4 if T ≈ 0.875. The limit is between-family heterogeneity: one family alone contributed T_f = −0.5. With 24 families, more replicates do not remove it.
- **Claude H3c.** Claude is near the ceiling (Q_S0 ≈ 0.88), so a real PAER gain is small (≤ 0.05) and rarely SUPPORTED. The likely decisive outcome is CONTRADICTED, labelled "no deficit to repair".
- **The power model resamples the 12 pilot families.** It assumes the 12 unseen families are exchangeable with them.

## 5. Exact invocation counts and hard caps (`results/h3r_manifest.json`)

**Per model.**

| | value |
|---|---|
| conversations | **768** |
| invocations | **1,920** |
| hard cap (1.10 ×, crash-safe ledger) | **2,112** attempts |

**Invocations per model, by breakdown.**

| by arm | S0 | S0rep | PAER |
|---|---|---|---|
| calls | 672 | 576 | 672 |

| by member | o0 | oc | on |
|---|---|---|---|
| calls | 864 | 864 | 192 |

| by depth | d1 | d2 | d3 |
|---|---|---|---|
| calls | 672 | 672 | 576 |

**Per family.** 80 calls: S0 7 + S0rep 6 + PAER 7, × 2 names × R 2.

**Both models.** **3,840 invocations, cap 4,224.** The frozen full design would be 4,608.

**Authorization ids and caps.**

| id | model | cap |
|---|---|---|
| `h3r-gpt_astra` | GPT-6 Astra (`gpt-6-astra`, Codex CLI 0.167.2, effort medium, watchdog) | 2,112 |
| `h3r-claude` | Claude Sonnet 5.5 (`claude-sonnet-5-5`, Claude Code 2.1.317) | 2,112 |

One seeded order (seed 20261128) is identical for both models.

**Proposed order.**
1. GPT first.
2. Then Claude, but **not concurrently** with another Claude run in this repository, because they share a usage limit.
3. Raw data are committed per model before any analysis.

## 6. Decision rules (pre-registered, unchanged from `docs/h3_preregistration.md` §4)

| test | estimand per family | SUPPORTED | CONTRADICTED | other |
|---|---|---|---|---|
| H3a (primary, the original H3) | U_f = Disc(o0, oc) − Rep_f | p_Holm < .05 and CI lower > 0 | CI ⊂ (−0.10, +0.10) | ANOMALY if CI upper < 0; else INCONCLUSIVE |
| H3b | T_f − 0.80 at d\* | p_Holm < .05 and CI upper < 0.80 | CI lower ≥ 0.80 | INCONCLUSIVE |
| H3c | G_f = Q_f(PAER) − Q_f(S0) | p_Holm < .05 and CI lower > 0 | CI ⊂ ±0.20 ("no deficit" if Q_S0 ≥ 0.80) | HARM if p_Holm < .05 and CI upper < 0; else INCONCLUSIVE |

**Statistics.**
- CI: a 95% bootstrap over families (10,000 resamples, seed 0).
- p: a two-sided family sign-flip test (20,000 flips).
- Holm over H3a, H3b and H3c within a model.
- A valid-only sensitivity analysis.

**Labelled secondary analyses.** Everything in the pre-registration §4, except depth localization (§3 above), plus:
- the same tests on the 12 unseen families;
- the same tests on the 12 feasibility families (new calls).

The H3-R results **replace the feasibility labels only as confirmatory results**. The feasibility report stays as it is.

## 7. Missing data and deviations

These follow the pre-registration §6:
- Technical failures are excluded and not re-run.
- Three consecutive failures stop a segment, and the run resumes under the same id with a new prefix.
- Drift stops the run.
- Every deviation is logged in `docs/h3_deviation_log.md` before the analysis.

## 8. Offline verification (`results/h3r_preexecution_verification.txt`: OVERALL PASS)

**Frozen design and files.**
- The frozen H3 manifest hashes are unchanged.
- The H3-R configs and code match the H3-R manifest.

**Schedule.**
- Both slots have the identical schedule.
- All 24 families, all arms and members, both names, and depths 1–3 are covered.
- All 672 prompts are byte-identical to frozen prompts.

**Separation from the feasibility stage.**
- No conversation or replicate id is shared with the feasibility stage.

**Mock and dry runs.**
- A mock oracle run end-to-end gives H3a, H3b and H3c CONTRADICTED, with U = 0, T = 1 and G = 0.
- The H3-R analysis refuses feasibility sessions.
- Dry runs of both slots plan 1,920 calls with cap 2,112.

**Tests.** `tests/test_h3r.py` (7 tests) and the full offline suite.

## 9. What a result can mean

These are claims about **responses** to given histories. They do not show changes in internal belief states. The models are not ranked.
