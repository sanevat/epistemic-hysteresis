# H5 Stage A (Development) — Findings

**Model** Claude Sonnet 5.5 (`claude-sonnet-5-5`) via Claude Code headless
(`2.1.317`, npm shim), OAuth **subscription** (`provider: claude_headless`,
`requires_key=false`, API keys stripped from the child). **Scope** the 6
development families of `configs/h5_split.json`; methods **U** (uncertainty
reminder), **C** (structured checklist) and **PAER** on all six cells, with the
**S0** reference taken from the byte-identical H4 prompts (non-contemporaneous).
**Billing** subscription; list-equivalent **$18.13** total (not metered API).

> **Stage A is the development stage. It is DESCRIPTIVE only.** N = 6 non-held-out
> families; the S0 reference is non-contemporaneous (from H4); no multiplicity
> control; the confirmatory decision is reserved for Stage B on the 12 disjoint
> TEST families. Nothing here confirms or refutes H5. The split, method (PAER
> v1.0), prompts, metrics and revision rule were frozen before this run
> (`results/h5_manifest.json`, commit `0ab2f6d`).

## Execution integrity
| property | value |
|---|---|
| planned / executed invocations | 288 / **288** (1 smoke + 287 main) |
| attempts charged (ledger `h5-dev`) | **288** of a **317** hard cap |
| errors / retries / invalid parses | **0 / 0 / 0** |
| model version (all calls) | `claude-sonnet-5-5` (no drift) |
| CLI version (all calls) | `2.1.317` |
| executed-prompt SHA-256 vs frozen manifest | **288/288 match** |
| sessions complete | 288/288 |

Pre-execution verification (579/579 offline tests, config hashes, isolation,
model/auth/caps) is recorded in
`results/h5_dev_preexecution_verification.json` (commit `c8c8728`).

## Headline (family means over the 6 dev families)
| method | J_M | J_D | J_K | ACC | FALSE_UNKNOWN | UNJUST_DEF |
|---|---|---|---|---|---|---|
| S0 (H4 ref) | 0.167 | 0.861 | 1.000 | 0.838 | 0.000 | 0.324 |
| U — reminder | 0.208 | 0.667 | 1.000 | 0.812 | 0.000 | 0.375 |
| C — checklist | **0.083** | 0.833 | 1.000 | 0.819 | 0.000 | 0.361 |
| **PAER** | **0.958** | 1.000 | 1.000 | 0.993 | 0.000 | 0.014 |

**J_M is the principal target** (depth-3 mutual-acknowledgment discrimination).
S0 ≈ 0.167 reproduces the H4 failure (≈ 0.157). PAER lifts it to **0.958**.

### The whole effect is in the Mm cell (missing confirmation)
`attrib(Mm)` is the rate of **over-attributing** the content value when the
nested attribution is *not* licensed (correct answer UNKNOWN). Every method is at
ceiling (1.000) on the licensed Mp cell; they differ only in over-attribution:

| method | attrib(Mp) | attrib(Mm) ↓ | J_M |
|---|---|---|---|
| S0 | 1.000 | 0.833 | 0.167 |
| U | 1.000 | 0.792 | 0.208 |
| C | 1.000 | 0.917 | 0.083 |
| **PAER** | 1.000 | **0.042** | 0.958 |

PAER cuts missing-confirmation over-attribution from **83% → 4%**.

## Does PAER beat both simpler methods? — Yes, decisively (descriptive)
Family-level contrasts (exact sign-flip over 6 families; p-floor = 2/64 = 0.031;
95 % family bootstrap):

| contrast | mean | CI95 | p | descriptive decision |
|---|---|---|---|---|
| PAER − S0 (H5a) | **+0.792** | [0.708, 0.889] | 0.031 | SUPPORTED |
| PAER − U (H5b) | **+0.750** | [0.542, 0.917] | 0.031 | — |
| PAER − C (H5b) | **+0.875** | [0.792, 0.958] | 0.031 | — |
| U − S0 | +0.042 | [−0.153, 0.292] | 0.875 | no effect |
| C − S0 | −0.083 | [−0.194, 0.014] | 0.375 | no help (if anything worse) |

H5b descriptive decision: **SUPPORTED (PAER beyond simple prompting)** — both
PAER−U and PAER−C clear zero. **The repair is specific to PAER's deterministic
provenance ledger + negative-evidence flags, not to "more instructions": the
uncertainty reminder does nothing and the generic checklist is slightly worse
than plain prompting.**

## Regressions / guardrails (PAER − S0) — none
| metric | mean | harm? |
|---|---|---|
| J_D | +0.139 | No (improves) |
| J_K | 0.000 | No (both at ceiling) |
| ACC | +0.155 | No (improves) |
| FALSE_UNKNOWN | 0.000 | No (PAER does **not** over-abstain on licensed cells) |
| UNJUST_DEF | −0.310 | No (far fewer unjustified definite answers) |

No guardrail shows HARM. PAER improves depth-2 (J_D) and accuracy, dramatically
reduces unjustified definite answers, and — importantly — raises its abstention
**only where abstention is correct** (FALSE_UNKNOWN stays 0).

## Stability
Same-history repeat disagreement: PAER **4.2%** (24 pairs), S0 2.5% (888 pairs),
U 12.5%, C 8.3%. PAER is near-deterministic; no sampling-instability concern.

## Remaining failure modes
**One** residual error in 96 PAER responses (ACC 0.993):
- **Cell** licM `value:Mm`, role B, probe `ABA` (depth-3). Answered BLUE; correct
  answer UNKNOWN.
- **Mechanism** The model **read the ledger correctly** — it listed the three
  missing acknowledgments ("EXPECTED BUT NOT OBSERVED") — but at the final nested
  step it collapsed the unlicensed depth-3 attribution to the content value,
  reasoning *"in no kept history does [the other] have evidence that I believe
  RED or GREEN"* instead of applying *"a value only if it holds at every level,
  otherwise UNKNOWN."* This is the **same failure family** as the H4
  over-attribution (treating absence-of-contrary-evidence as license), now rare
  (~4% of Mm) rather than dominant (~83%).
- **Not a wording defect.** It does not satisfy revision condition (2); see below.

## Revision rule — NO REVISION
The pre-registered rule (`docs/h5_preregistration.md`) permits one revision (v1.1)
**only if** at least one condition holds on dev. None does:

1. **Invalid > 5% for any method** — **NO.** 0/96 for U, C, PAER (0/408 S0).
2. **Ledger-wording misreading in ≥ 2 outputs** — **NO.** 0 genuine misreadings
   across 96 PAER outputs; the single PAER error read the ledger correctly, and
   the one heuristic flag was a correct reading of an *observed* acknowledgment in
   a licensed Mp cell.
3. **PAER J_M ≤ better of U and C** — **NO.** 0.958 ≫ 0.208.

**Decision: PAER v1.0 remains frozen and carries into Stage B unchanged**
(`results/h5_dev_stageA_decision.json`). There is no second version to preserve;
the original method and results stand as the only version.

## Cost (secondary outcome)
| method | n | input tok | output tok | thinking tok | $/call | total |
|---|---|---|---|---|---|---|
| S0 (H4) | 408 | 20,818 | 475 | 254 | 0.0606 | 24.74 |
| U | 96 | 24,585 | 443 | 204 | 0.0608 | 5.83 |
| C | 96 | 24,657 | 595 | 227 | 0.0630 | 6.05 |
| PAER | 96 | 24,943 | 725 | 374 | 0.0650 | 6.24 |

PAER costs ≈ **$0.0044/call more than S0** (+≈ 4,100 input tokens from the ledger
block, +≈ 250 output, +≈ 120 thinking) — a ≈ 7 % premium for a 0.79 J_M gain.
Efficiency ≈ $0.0056 of extra cost per unit of J_M.

## Recommendation on Stage B — **scientifically justified**
See `docs/h5_stageB_recommendation.md`. In brief: a large (+0.79), clean,
guardrail-safe effect that is specific to the PAER mechanism, achieved with a
method frozen a priori and **not** revised on dev; the pre-registered Stage B
design is well-powered (P(SUPPORTED) ≈ 0.97–1.00 for both H5a and H5b at this
effect size, ≥ 0.73 even if the held-out effect shrinks to "moderate"). The held-out TEST families, contemporaneous S0, ablations
A1–A4 and multiplicity control remain to be run. Proceeding to Stage B is
warranted — **pending explicit authorization, which has not been given.**
