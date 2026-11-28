# F2-HO-R Exact-Repeat Stability Evaluation — Findings

> **Descriptive.** One model, byte-identical prompts, and two runs separated by
> about 1.7 hours. Ordinary response instability is **not** epistemic hysteresis.
> Identical prompts do **not** guarantee identical behaviour: Claude Code
> headless exposes no seed or temperature control, so nothing here is a
> controlled-seed reproducibility claim.

## 1. Execution record
- **Authorization:** the exact-repeat stability experiment only. 160 planned
  invocations, a hard global ceiling of 176 attempts, subscription only.
- **Pre-execution checks:**
  - repository clean at `22d8a84`;
  - the original pilot raw logs and sessions byte-identical to their committed
    blobs;
  - **535 offline tests passed**;
  - all **160/160 repeat prompts** identical to the frozen preflight
    (`9a31892`) and **byte-identical to the executed pilot prompts** (SHA-256);
  - 160/160 original oracle targets reproduced;
  - CLI 2.1.317 and `authMethod: claude.ai`, with no API credential in the
    environment;
  - stability ledger empty;
  - the full analysis committed **before** any repeat call (`c997802`).
- **Execution incident (my error; no rule effectively violated):**
  - I issued the smoke test piped through `Select-Object -First 3`, chained with
    a second command that was meant only to demonstrate duplicate refusal.
  - PowerShell terminated the first process **before its ledger start entry**,
    so it made **zero model calls** and wrote no files.
  - The second command then executed the smoke test (conversation 1, 10 calls)
    under the prefix `results/f2r_stability_smoke_GUARDCHECK`.
  - The ledger and raw logs confirm **exactly one** execution of conversation 1
    and no duplicate. The files keep that prefix because the ledger references
    it. All later live commands were run unpiped.
- **Smoke-test gate** (mechanics only) passed:
  - 10/10 prompts byte-identical to the originals;
  - parsing, model, provider and CLI all correct.

| quantity | value |
|---|---|
| model invocations | **160** (10 smoke + 150 main) |
| subprocess attempts | **161**: one transient retry (S6, source A, probe B·A; first attempt failed, second succeeded, final error none); ledger **161/176** |
| model | `claude-sonnet-5-5` on 160/160 calls (`provider: firstParty`, `costBasis: list`) |
| CLI | 2.1.317 (npm `claude.CMD`), the same binary that executed the original pilot (see the correction addendum) |
| parsing | 0 failures; 97 value answers, 63 UNKNOWN |
| timing | original pilot 2026-11-03 15:16–15:36; repeat 16:57–17:16 |
| latency / cost | median 6.1 s / $9.54 list-equivalent (subscription) |

**Raw results:**
- `results/f2r_stability_smoke_GUARDCHECK_{raw,sessions}.jsonl` (the smoke
  test);
- `results/f2r_stability_main_{raw,sessions}.jsonl`;
- `results/f2r_stability_*_manifest.json`;
- `results/f2r_invocation_ledger.jsonl`;
- the report `results/f2r_stability_report.json`.

## 2. Primary outcome: exact-repeat disagreement
Each repeated probe is paired with its original answer by prompt hash. CIs are
95% bootstrap intervals over the 8 items; conversation-cluster CIs are in the
report.

| subset | changed / n | disagreement | 95% CI (item) |
|---|---|---|---|
| **overall** | **19 / 160** | **0.119** (agreement 0.881) | [0.050, 0.188] |
| first-order | 0 / 32 | 0.000 | [0.000, 0.000] |
| second-order | 8 / 64 | 0.125 | [0.031, 0.234] |
| third-order | 11 / 64 | 0.172 | [0.078, 0.250] |
| certified depth | 10 / 84 | 0.119 | [0.045, 0.202] |
| uncertified higher-order | 9 / 44 | 0.205 | [0.094, 0.310] |
| belief | 18 / 96 | 0.188 | [0.083, 0.312] |
| knowledge | 1 / 64 | 0.016 | [0.000, 0.047] |
| explanation-tie (UNKNOWN required) | 16 / 72 | 0.222 | [0.121, 0.309] |
| non-tie | 3 / 88 | 0.034 | [0.000, 0.079] |
| **tie-UNKNOWN belief** | **15 / 32** | **0.469** | **[0.250, 0.633]** |
| non-tie higher-order belief | 3 / 32 | 0.094 | [0.000, 0.231] |

**Transitions:**
- Correctness: correct → incorrect **11**; incorrect → correct **8**;
  incorrect → a different incorrect answer 0.
- Definiteness: UNKNOWN → definite **12**; definite → UNKNOWN **7**;
  definite → a different definite value 0.

**Every change was between UNKNOWN and a definite value.** The model never
switched between two concrete colours, apart from one UNKNOWN → RED.

**Disagreement is not the same as a change in correctness:**

| | original | repeat |
|---|---|---|
| accuracy, all questions | 148 / 160 | 145 / 160 |
| accuracy, certified questions | 77 / 84 | 77 / 84 (5 flips each way) |

Aggregate accuracy is stable while individual answers move.

**Per item** (changed / 20):
- S7 (three losses): 6
- S6: 4
- S3, S8: 3 each
- S1: 2
- S2: 1
- S4, S5 (both *retract, full delivery*): 0

18 of the 19 changes are on tie or uncertain-target probes. The full list is in
the report (`changed_pairs`).

**Tie-UNKNOWN belief probes look like independent coin flips.** Over the two runs:
- correct both times: 13/32;
- wrong both times: 4/32;
- split: 15/32.

Independent Bernoulli responses with p(correct) ≈ 0.64 per response predict
13.1 / 4.2 / 14.7, a near-exact fit. So on this subset there is little stable
per-probe signal beyond a ≈ 0.64 propensity to answer UNKNOWN correctly.

## 3. Secondary: role reversal vs exact repeat
- **Role-mirror divergence:**
  - original run 10/80 (12.5%, the figure previously reported);
  - repeat run 9/80 (11.3%);
  - exact-repeat divergence on the same items 19/160 (11.9%).
- **Paired 2 × 2 (role × run) analysis** over the 80 mirrored probe positions:
  - all four answers equal: 66;
  - **stable role difference: 0**;
  - **stable run shift: 0**;
  - isolated, noise-like flips: 14.

  The per-item mirror-minus-repeat difference is 0.000 for all 8 items (exact
  sign-flip p = 1.0).
- **Conclusion:** there is **no evidence of agent-role sensitivity beyond
  same-prompt variability.** The earlier 12.5% "role-reversal difference" is
  fully accounted for by sampling instability.
- The held-out 4.2% mirror rate is on different items (fewer tie probes) and
  remains a descriptive reference only.

## 4. Drift
- **Same:** model id (`claude-sonnet-5-5` / `firstParty`), CLI binary and
  version (2.1.317), prompts (byte-identical), system prompt and config.
- **Different:** the date and time of execution (same day, about 1.7 h apart).
- **Not observable:** backend serving changes, so temporal drift cannot be
  excluded and is folded into the 11.9%.
- **The aggregate shows no systematic shift:**
  - 0 stable run shifts across positions;
  - certified accuracy unchanged;
  - changes go in both directions (11 vs 8).

## 5. Implications for the timing-based hysteresis study
1. **Apparent history dependence without any history change is large where it
   matters.** On tie-UNKNOWN belief probes, which the held-out findings
   recommended as the primary subset, two runs of the *same* history disagree
   47% of the time. A single early-vs-delayed comparison would show about that
   much "history dependence" from noise alone. Any timing effect must be
   estimated as a **difference in response proportions over many
   repetitions**, never from single-answer contrasts.
2. **Non-tie probes are near the floor** (3.4% disagreement, high accuracy).
   Timing effects there would be hard to detect and are unlikely to show up.
3. **Planning approximation.** The data fit an i.i.d. Bernoulli model on tie
   probes (p ≈ 0.64). Under that model, a two-proportion comparison of P(correct
   UNKNOWN) between early and delayed histories, at α = 0.05 two-sided and 80%
   power, needs about:

   | detectable effect Δ | responses per history arm |
   |---|---|
   | 0.20 | ~92 |
   | 0.15 | ~167 |
   | 0.10 | ~375 |

   Probes are stateless, so a timing study can query only the pre-registered tie
   subset, with many repetitions per probe position. These figures assume
   independence: within-item clustering would add a design effect, and the
   paired-power simulation should be rerun with these variance components
   before fixing N.
4. **The design must include its own same-history arm.** Repeats of each
   history inside the timing study give the noise floor in the same time window,
   because drift between runs cannot be excluded.
5. **Role assignment** can be pooled, or used as a blocking factor, without
   modelling a role effect. No role effect beyond noise was detected.

**Recommendation.** The evidence supports proceeding to *design* the timing-based
hysteresis study, with:
- a tie-belief primary subset;
- repeated sampling per history;
- a built-in same-history noise arm;
- power from these variance components (roughly 170 or more responses per arm
  for Δ = 0.15).

It does **not** support running a small timing comparison like the 320-call
design. That design has only 8 a/b pairs and would be dominated by sampling
noise. No further live experiment has been run.
