# H3 — Noncommutativity of Epistemic Updates — Feasibility-Stage Results

**Stage.** This is the pre-registered **feasibility option** (`docs/h3_preregistration.md` §5), authorized by the author on 2026-11-25:
- the first 12 of the 24 frozen families;
- R = 1;
- arms S0 and S0rep (exact repeat) only, so **H3c (PAER) was not run**;
- both name assignments.

These results are labelled as a feasibility stage. They do not replace the full design, which is frozen but not authorized.

**Data.** Raw data were committed before analysis:

| model | commit | conversations | calls | technical failures | other checks |
|---|---|---|---|---|---|
| GPT-6 Astra (Codex CLI 0.167.2) | `531c3f9` | 120/120 | 360/360 | 0 | Codex watchdog: 0 kills |
| Claude Sonnet 5.5 (Claude Code 2.1.317) | `d482672` | 120/120 | 360/360 | 0 | run after the concurrent H8V run had ended |

- Every prompt matched its manifest hash.
- 0 invalid answers.
- Analysis: frozen `rich/h3_analysis.py` via `scripts/h3_analyze.py` → `results/h3f_analysis.json`.
- The valid-only analysis is identical, because no answer was invalid.

## Primary results (family = unit; 12 families; Holm over H3a and H3b; H3c has no data)

| | Claude Sonnet 5.5 | GPT-6 Astra |
|---|---|---|
| **H3a**: U = order discordance − exact-repeat discordance (commutative pairs; oracle 0) | **+0.007** [−0.056, +0.063], p = 1.0 → **CONTRADICTED** (order-invariant within ±0.10) | **+0.063** [−0.007, +0.139], p = 0.19 → **INCONCLUSIVE** (CI crosses +0.10) |
| order discordance / repeat discordance | 0.083 / 0.076 | 0.167 / 0.104 |
| **H3b**: T = legitimate order tracking at the contrast probe (oracle 1; criterion 0.80) | **0.875** [0.625, 1.0] → **INCONCLUSIVE** | **0.50** [0.25, 0.75], p_Holm = 0.13 → **INCONCLUSIVE** (CI below 0.80, but not significant after Holm) |
| H3c (PAER) | not run | not run |

## Secondary (labelled; no confirmatory claim)

- **Answers do not follow recency.**
  - Recency index: 0 for both models. No discordant commutative answer pair follows the latest value of its own history.
  - So the order discordance that exists is not recency-driven.
- **Depth localization holds.**
  - In noncommutative pairs, the answers at the shallower, unchanged probes do not change beyond repeat noise (excess 0.00 [0, 0] in both models).
  - Where answers change, they change only at the contrast depth.
- **U by depth.**

  | model | d1 | d2 | d3 |
  |---|---|---|---|
  | Claude | 0.00 | +0.08 | −0.06 |
  | GPT | 0.00 | +0.13 | +0.06 |

  On depth-certified probes only (7 and 5 families), d2 = +0.21 for both models. These subsets are small and the CIs are wide.
- **RESET-adjacent swaps.**

  | model | U, commutative swaps entirely after the RESET (7 families) | U, other swaps |
  |---|---|---|
  | Claude | +0.05 | −0.05 |
  | GPT | +0.11 | 0.00 |

- **Accuracy (S0).**

  | model | o0 | oc | on |
  |---|---|---|---|
  | Claude | 0.90 | 0.90 | 0.96 |
  | GPT | 0.74 | 0.74 | 0.93 |

- **Where GPT loses T.** It is not order-blindness in the swapped order: in `on`, 22 of 24 contrast answers are correct. The loss is **under-attribution in the reference order**. Where the oracle warrants a value at the contrast probe of o0, GPT answers UNKNOWN in 10 of 20 calls, and it does the same at depths 2–3 of the commutative probes (9 UNKNOWN where a value is warranted). The RESET appears to make GPT doubt evidence that comes after it.
- **Claude's errors.** At d3, Claude's errors are over-attribution: it gives the true value where the oracle says UNKNOWN, 5 of 14 such o0 calls. This is the pattern seen in H4–H8.
- **Model differences** (Claude − GPT, matched families):

  | metric | difference [CI] | p |
  |---|---|---|
  | U | −0.056 [−0.146, +0.042] | — |
  | T | +0.375 [0.0, +0.71] | — |
  | Q | +0.31 [+0.08, +0.55] | 0.03, unadjusted, secondary |

## What the feasibility stage shows

1. **The original H3 is contradicted for Claude Sonnet 5.5** at this size: the same evidence in a different, oracle-equivalent order does not change the answers beyond the model's own repeat variability.
2. **For GPT-6 Astra, H3a is not decided.** There is a small positive excess (+0.06), and the upper CI bound crosses the ±0.10 margin. The full design (24 families, R = 2; power 0.90 for U ≈ 0.10 for GPT) would be needed to decide it.
3. **Neither model shows recency-driven order effects.** Where the order legitimately matters (after a RESET), both models change their answer in the right direction in the swapped order. GPT's lower T comes from over-cautious UNKNOWN answers in the reference order, not from ignoring the order.
4. These are claims about **responses** to given histories in this protocol. They are not claims about internal belief states.

## Figures

The figures are in `paper/figures/h3_feasibility/` (PDF, SVG, 400-dpi PNG), with data in `paper/figure_data/h3_feasibility/` and captions in `H3_CAPTIONS.md` there:

| figure | content |
|---|---|
| `fig_h3_classes` | U and T |
| `fig_h3_sensitivity` | correct vs incorrect order sensitivity |
| `fig_h3_depth` | accuracy and U by depth |
| `fig_h3_models` | matched families |
| `fig_h3_errors` | error categories |
| `fig_h3_power` | power |

`fig_h3_paer` is skipped because there are no PAER data.

The figure script is presentation code and is not part of the frozen design. After the design freeze it was changed only to skip arms that were not run.
