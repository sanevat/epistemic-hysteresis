# H5 — Stage B Recommendation (from Stage A development evidence)

**Recommendation: Stage B (confirmatory) is scientifically justified.**
Proceed — but only under separate, explicit authorization (not given here).

This recommendation uses **development-family evidence only**
(`docs/h5_stageA_findings.md`). No TEST-family data have been inspected, and no
confirmatory analysis has been run.

## Why it is justified
1. **Large, clean effect in the pre-registered direction.** PAER − S0 on the
   principal target J_M is **+0.79** on dev (CI [0.71, 0.89]), driven entirely by
   collapsing missing-confirmation over-attribution from **83% → 4%**.
2. **Specific to the mechanism, not to verbosity.** The uncertainty reminder (U)
   does not move J_M (+0.04, p = 0.875) and the generic checklist (C) is slightly
   *worse* than plain prompting (−0.08). A length-matched "more instructions"
   explanation is already undercut on dev; the ablations A1–A4 in Stage B are
   designed to localize the active ingredient (A1 length control, A3 the
   negative-evidence flags) and are worth running.
3. **No guardrail regression.** PAER improves J_D and accuracy, leaves J_K and
   FALSE_UNKNOWN unchanged, and sharply reduces unjustified definite answers. No
   HARM on any monitored metric; in particular PAER does not buy J_M by
   over-abstaining (FALSE_UNKNOWN = 0).
4. **Method frozen a priori and not revised.** PAER v1.0 was designed from the H4
   mechanism with no model calls, and **no revision condition fired** on dev, so
   Stage B tests exactly the pre-registered v1.0 — the strongest form of a
   confirmatory test. Dev and TEST families are disjoint at the family level.
5. **Adequate power.** The pre-registered power simulations (`results/h5_power.json`,
   main design, 12 families, R_M = 4; p_superior across central / pessimistic /
   near-deterministic scenarios). The observed dev effect (J_M 0.958, i.e.
   attrib(Mm) ≈ 0.04) is **stronger** than the table's "strong" row (J_M 0.70,
   attrib(Mm) 0.25), so the strong-row power applies:
   - H5a P(SUPPORTED) ≈ **0.97–1.00** (0.999 / 0.977 / 0.973);
   - H5b (PAER beyond simple prompting), simple methods giving no help (what dev
     shows) ≈ **0.97–1.00** (0.998 / 0.978 / 0.974);
   - false-positive rate if PAER = S0 ≈ 0.01–0.02.
   As a conservative hedge, even if the TEST-family effect shrinks to the
   **moderate** scenario (J_M 0.51), power is still ≈ 0.75–0.92 (H5a) and
   ≈ 0.73–0.91 (H5b vs no-help). Stage B is not at risk of being under-powered for
   the primary and key-secondary questions.

## What Stage B adds that Stage A could not
- **Held-out confirmation** on the 12 TEST families (dev excluded from inference).
- **Contemporaneous S0** (Stage A's S0 came from H4, non-contemporaneous).
- **Ablations A1–A4** on the licM cells → which PAER component is necessary.
- **Multiplicity control** (intersection-union for H5b; Holm over ablations).
- **Replication** (R_M = 4, R_o = 2) for exact sign-flip + bootstrap on 12
  families.

## Caveats carried into Stage B (none blocking)
- **One residual failure mode.** Depth-3 nested over-attribution still occurs at
  ≈ 4% on Mm (ledger read correctly; final UNKNOWN step under-applied). Stage B
  PAER J_M may land near 0.90–0.96 rather than 1.0 — still a very large effect vs
  S0 (≈ 0.16), and well within power. It is a known residual, **not** grounds for
  a wording revision under the fixed rule.
- **Prior exposure.** 9 of 12 TEST families saw delivery-protocol cells in earlier
  runs. The pre-registered exposure sensitivity analysis (3 unexposed families)
  handles this descriptively; the evaluated model is stateless across calls.
- **Checklist-worse-than-S0** is a dev curiosity (small, n.s.); report it, do not
  over-read it.
- **Scope of claim is unchanged.** A Stage B result speaks only to this protocol
  family, this model and this template; it says nothing about internal provenance
  tracking, H3, or generalization.

## Budget / safety for Stage B (for the authorization decision)
- Main design: **2,304** invocations, hard cap **2,534**, separate ledger
  `h5-test`; feasibility variant 1,536 (cap 1,690), ledger `h5-test-feasibility`.
- Same subscription-only headless harness, crash-safe caps, per-call model-drift
  guard, duplicate-conversation refusal, CLI-version guard.
- Expected list-equivalent cost ≈ **$140–210** (Stage A ran at $0.063/call avg).
- Expect a usage-limit interruption; the frozen order resumes from the first
  conversation not in the ledger.

## Bottom line
The development stage did its job: it validated compliance and parsing (0 invalid
of 288), showed PAER works as designed and the simple baselines do not, found no
regressions, and surfaced exactly one rare residual failure that the fixed rule
does not treat as a wording defect. PAER v1.0 is frozen. **Running Stage B is
warranted; it requires your explicit go-ahead before any further model calls.**
