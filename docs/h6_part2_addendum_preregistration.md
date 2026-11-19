# H6 Part II — Addendum pre-registration (secondary measures, statistical units, H1–H5 in live sessions)

Registered 2026-11-19, **before any Stage II-B session**. No Stage II-B model
call has been made. The only live data that exist are the II-A compliance
pilots and the descriptive heterogeneous pilot on the 4 **pilot** families,
which are disjoint from the 12 confirmatory live families
(`docs/h6_deviation_log.md`).

This addendum **adds** secondary analyses. It changes nothing in the frozen
H6 design (`docs/h6_preregistration.md`, `configs/h6_live_design.json`,
`rich/live.py`, `rich/h6_analysis.py`), in PAER v1.0, or in the completed Part I
results. Code: `rich/h6_part2_addendum.py` (new file; tests
`tests/test_h6_part2.py`).

## 1. Fixed by the frozen design (restated, unchanged)

- **Pairs.** Part II runs every ordered pair of the models that passed the Part I
  gate (invalid rate ≤ 10%). Both did: Claude 0.17%, GPT 0.06%. With
  k = 2 this gives four ordered pairs (model at A, model at B):

  | pair | type |
  |---|---|
  | Claude–Claude | homogeneous |
  | GPT–GPT | homogeneous |
  | Claude–GPT | heterogeneous |
  | GPT–Claude | heterogeneous |

  Each ordered pair is run on 12 live families × 3 cells × 2 source roles,
  which gives 288 sessions.
- **Standard vs PAER.** Every compliant session is probed under S0 and under
  frozen PAER v1.0. These are stateless calls on the agent's own live
  transcript, so the two methods are compared on the same interaction.
- **Primary H6p** (homogeneous vs heterogeneous, standard prompting), for
  family f:

  δ_f = [BA(X,Y) + BA(Y,X)]/2 − [BA(X,X) + BA(Y,Y)]/2

  - BA = ½·S(Mp) + ¼·S(Mm) + ¼·S(Me).
  - Each S is averaged over the two source roles.
  - S is intention to treat: a noncompliant session scores 0, and a technical
    failure is excluded.

  With k = 2 there is one model pair, so D_f = δ_f. The test is the two-sided
  sign-flip over the 12 families, exact (4,096 sign vectors), with a family
  bootstrap CI.

  | outcome | condition |
  |---|---|
  | SUPPORTED | p < 0.05 and the CI excludes 0 |
  | CONTRADICTED | CI inside ±0.20 |
  | INCONCLUSIVE | otherwise |

- **Frozen secondaries:**
  - the same contrast under PAER;
  - live PAER − S0 on the recipient's J_M, per recipient model;
  - compliance by model, act and ordered pair;
  - cross-agent prediction;
  - the Mm/Me twin check.

## 2. Statistical units (fixed now)

- **Independent episodes.** Each session is one independent interaction
  episode: two fresh, stateless agents and a fresh designed run. No episode
  shares state with another, and every scheduled episode is run at most once.
  Each probe call is stateless and is used once.
- **Unit of inference: the family (12).** Within a family, the 24 episodes
  (4 ordered pairs × 3 cells × 2 roles) share the formal structure and surface,
  so they are not independent replications of the family. Every test below
  aggregates episodes to the family with equal weight per episode, then tests
  over families. This is the frozen rule, and it is kept.
- **Pre-registered episode-level sensitivity analysis.** The unit here is the
  episode, under stratified permutation.
  - Statistic: mean S(heterogeneous) − mean S(homogeneous) over episodes.
  - The pair-type label is permuted within strata of (family, cell, source
    role, recipient model), with 20,000 draws, seed 0.
  - It is run under S0 and under PAER.
  - It is reported beside H6p and never replaces it. A disagreement between
    the two is reported as such.
- **No pooling across Part I and Part II.** Probes, roles, cells and model pairs
  are never treated as independent samples.

## 3. Secondary measures (new; defined from the H4 definitions, unchanged)

Notation: X is the recipient model and Y the other model. attrib = 1 if the
answer is the true value (H4 definition). Unless stated otherwise, rates use
the recipient's certified depth-3 licM probe in compliant sessions with a valid
answer.

| measure | definition | H4 counterpart |
|---|---|---|
| **Epistemic recovery accuracy** | m(Mp, attrib): attributing the corrected value where the oracle licenses it | 1 − misses |
| **Over-attribution** | m(Mm, attrib) and m(Me, attrib): attributing it where the target is UNKNOWN. Mm = the confirmation is lost; Me = the recipient's own reply is lost (same local state as Mm) | over-attribution |
| **Live J_M** | m(Mp, attrib) − m(Mm, attrib) | J_M |
| **Directional BA** DBA(Y → X) | frozen BA weights over episodes with source model Y and recipient model X, both seat positions pooled | — |
| **Source recovery** | the source's depth-2 counterpart answer vs its oracle target (descriptive) | — |

**Tests.** Each estimate is a per-family difference, then a sign-flip over
families and a family bootstrap. Holm is applied within each family of tests.

| test family | contrasts | method |
|---|---|---|
| **A, directional partner effects** | P_X = DBA(Y → X) − DBA(X → X), for X = Claude and X = GPT (2 tests) | ITT |
| **B, pair type on over-attribution** | OA_hetero − OA_homo per recipient model, Mm and Me pooled (2 tests) | compliant sessions |
| **C, pair type on recovery** | REC_hetero − REC_homo per recipient model (2 tests) | compliant sessions |

- Each test family is run separately under S0 and under PAER.
- **Descriptive only:** the direction asymmetry DBA(Claude → GPT) −
  DBA(GPT → Claude). It is confounded with the recipient model and is not
  tested as a decision.

**Decision labels** (as H6p, for each A–C contrast on the Holm-adjusted p):

| label | condition |
|---|---|
| EFFECT | p_holm < 0.05 and the CI excludes 0 |
| NO EFFECT WITHIN ±0.20 | CI inside ±0.20 |
| INCONCLUSIVE | otherwise |

These are secondary and never override H6p.

**Stated in advance.** Delivery is normalized, so a compliant session gives the
recipient a prompt that is byte-identical to the Part I prompt. This was
verified: 384 of 384 Mp/Mm recipient probe prompts match. Therefore B and C,
which use compliant sessions only, can differ between pair types only through
sampling noise, unless the model's answer depends on something outside the
prompt. The expected result is NO EFFECT, and B and C are a
**consistency check** of that design property. Partner effects (A) can arise
through the partner's compliance, since a deviation scores 0.

## 4. Which H1–H5 hypotheses can be evaluated in live sessions without changing their definitions

| hypothesis | live evaluation possible? | why |
|---|---|---|
| H1 path dependence (correction timing C0–C3) | **No** | The live cells do not vary correction timing at matched final evidence, and the H1 estimand is over H1 items. A live test would need a new design: **separate pre-registration, not prepared, not authorized**. |
| H2 higher-order persistence | **No** | It needs the first-order vs higher-order stale-answer contrast on H1/H2 items; the live probes are depth-3 and depth-2 licM attributions. |
| H3 update-order noncommutativity (original) | **No** | Untested, and excluded by instruction. Nothing in Part II addresses it. |
| Protocol Invariance | **No** | It needs invR cells, which are not live. |
| H4a delivery acknowledgment (licD) | **No** | licD cells are not in the live design. |
| **H4b mutual acknowledgment (licM, J_M)** | **Yes, descriptively per recipient model** | Live J_M = m(Mp) − m(Mm) of the recipient's certified depth-3 licM probe under S0 is the H4b estimand on live transcripts. It is a frozen secondary and is reported as "H4b estimand in live sessions", not as a new H4 test. Its family set (12) and models differ from H4. |
| H4c explicit retraction (invR) | **No** | invR cells are not live. |
| **H5a PAER vs S0** | **Yes** (frozen secondary) | Live PAER − S0 on J_M per recipient model; same estimand and decision rule as H5a, on live transcripts. Reported as a replication estimate, not a new confirmatory test. |
| H5b PAER vs U and C | **No** in Part II | U and C are not live probe methods. They can be added only as a separate experiment that re-probes the Part II transcripts: see `docs/h6_part2_live_probe_extension_preregistration.md` (prepared, **not authorized, not budgeted**). |

## 5. Interruptions (Stage II-B, fixed)

- **Resume:** the frozen order continues from the first session not in the
  ledger. Each segment uses a new prefix.
- **Technical failures:** a failing call ends its session, which is excluded
  and not re-run.
- **Watcher:** 3 consecutive failures, counted across both models and across
  moves and probes, stop the run. The third failing call is not logged, so its
  session runs on resume.
- **Killed process:** a session in progress when the process is killed keeps
  its logged calls and is excluded.
- **Imbalance:** excluded sessions make some BA cells empty. Then that
  (pair, family) BA is undefined and the family drops from that contrast, as
  in the frozen `diallel`. The number of families entering every contrast is
  reported.
