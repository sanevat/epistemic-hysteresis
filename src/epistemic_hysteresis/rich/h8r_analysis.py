"""H8-R analysis: reduced, EXPLORATORY Claude evaluation (frozen before any H8-R call).

The status of H8-R is *exploratory*. It is not the confirmatory H8 test:
- The confirmatory H8 (H8a–H8d, ``h8_analysis``) needs the full 4,680-call
  design.
- H8-R is a smaller, pre-specified subset (``h8r_design``) with its own
  decision rules, fixed here before any H8-R observation.
- Its verdicts are labelled ``[H8-R exploratory]`` and never substitute for
  H8a–H8d.

Scoring, metrics, CIs, tests and decision functions are imported unchanged from
the frozen ``h8_analysis``:
- unit = family (15);
- two-sided family sign-flip;
- 95% family bootstrap (10,000 resamples, seed 0);
- BA = (acc_p + acc_m) / 2, J = attrib_p − attrib_m;
- technical failures are excluded, and any other non-parsable answer counts
  as wrong.

**REDUCED PRIMARY** (Holm over the four p-values)

| test | quantity | decision function and margin |
|---|---|---|
| R1 PAER v1.1 vs S0 at genuine depth 5 | J(PAER11\\|a, d5) − J(S0\\|a, d5) | ``decide_paer``, margin ±0.20 |
| R2 role-matched depth | BA(S0\\|a, d5) − BA(S0\\|a, d3) | ``decide_depth``, margin ±0.10 |
| R3 PAER v1.1 vs E, pooled over the role-matched depths | mean over d = 3, 5 of J(PAER11\\|a, d) − J(E\\|a, d) | ``beyond``: BEYOND / MATCHED (±0.20) / REVERSED |
| R4 PAER v1.1 vs A1, pooled the same way | mean over d = 3, 5 of J(PAER11\\|a, d) − J(A1\\|a, d) | ``beyond`` |

R3 and R4 are pooled over d3 and d5 because pooling doubles the number of
distinct prompts, and power is limited by prompts, not replicates
(``h8r_power``). The d5-only versions are secondary.

**SECONDARY** (descriptive or unadjusted, labelled as such)
- per-depth acc_p, acc_m, BA and J by arm;
- PAER11 − S0 pooled over d3 and d5, and at d3; PAER11 − E and − A1 at d5 alone and at d3;
- certified main-probe accuracy and foil accuracy by arm and depth;
- joint depth localization (main UNKNOWN and foil TRUE in the same history);
- d5 hysteresis: BA(S0\\|b) − BA(S0\\|a), with the exact-repeat placebo
  BA(S0\\|a_repeat) − BA(S0\\|a), using ``decide_hyst`` unadjusted;
- error composition;
- valid-only sensitivity;
- **Claude − GPT** per family on the identical conversations, already answered by
  GPT-6 Astra in H8. This is descriptive, with CIs; GPT is near ceiling in
  most arms.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, Optional, Sequence

from .h8_analysis import (_m, _summary, beyond, cell_means, decide_depth, decide_hyst, decide_paer,
                          error_type, metric, tidy)
from .h8r_design import selected
from .h34_analysis import holm

DEPTHS = (3, 5)
LABEL = "[H8-R exploratory]"


def restrict(sessions: Sequence[dict]) -> list:
    """The H8-R subset of any H8 session list (same selection as the Claude run config)."""
    return [s for s in sessions if selected(s)]


def _foils(rows, fams):
    foil, joint, by_conv = defaultdict(list), defaultdict(list), defaultdict(dict)
    for r in rows:
        if r["cell"] == "m":
            by_conv[r["conversation"]]["foil" if r["foil"] else "main"] = r
    for conv in by_conv.values():
        if "foil" in conv:
            f = conv["foil"]
            foil[(f["family"], f["arm"], f["depth"])].append(f["correct"])
            if "main" in conv:
                joint[(f["family"], f["arm"], f["depth"])].append(int(f["correct"] and conv["main"]["correct"]))
    return foil, joint


def family_values(rows: Sequence[dict], valid_only: bool = False) -> Dict[str, Dict[str, Optional[float]]]:
    """Per family: every quantity used by H8-R, so that models can be compared family by family."""
    cm = cell_means(rows, valid_only)
    fams = sorted({r["family"] for r in rows})
    M = lambda f, a, d, w: metric(cm, f, a, d, w)
    foil, joint = _foils(rows, fams)

    def sub(x, y):
        return None if x is None or y is None else x - y

    def pooled(f, a, b):
        xs = [sub(M(f, a, d, "J"), M(f, b, d, "J")) for d in DEPTHS]
        return None if None in xs else sum(xs) / len(xs)
    out = {}
    for f in fams:
        v = {
            "R1_PAER11_minus_S0_J_d5": sub(M(f, "PAER11|a", 5, "J"), M(f, "S0|a", 5, "J")),
            "R2_depth_BA_d5_minus_d3_S0": sub(M(f, "S0|a", 5, "BA"), M(f, "S0|a", 3, "BA")),
            "R3_PAER11_minus_E_J_pooled_d3_d5": pooled(f, "PAER11|a", "E|a"),
            "R4_PAER11_minus_A1_J_pooled_d3_d5": pooled(f, "PAER11|a", "A1|a"),
            "PAER11_minus_E_J_d5": sub(M(f, "PAER11|a", 5, "J"), M(f, "E|a", 5, "J")),
            "PAER11_minus_A1_J_d5": sub(M(f, "PAER11|a", 5, "J"), M(f, "A1|a", 5, "J")),
            "PAER11_minus_S0_J_d3": sub(M(f, "PAER11|a", 3, "J"), M(f, "S0|a", 3, "J")),
            "PAER11_minus_E_J_d3": sub(M(f, "PAER11|a", 3, "J"), M(f, "E|a", 3, "J")),
            "PAER11_minus_A1_J_d3": sub(M(f, "PAER11|a", 3, "J"), M(f, "A1|a", 3, "J")),
            "PAER11_minus_S0_J_pooled_d3_d5": pooled(f, "PAER11|a", "S0|a"),
            "hysteresis_BA_delayed_minus_early_S0_d5": sub(M(f, "S0|b", 5, "BA"), M(f, "S0|a", 5, "BA")),
            "placebo_BA_repeat_minus_early_S0_d5": sub(M(f, "S0|a_repeat", 5, "BA"), M(f, "S0|a", 5, "BA")),
        }
        for a in ("S0|a", "PAER11|a", "E|a", "A1|a", "S0|b", "S0|a_repeat"):
            for d in DEPTHS:
                for w in ("acc_p", "acc_m", "BA", "J"):
                    v[f"{a}|d{d}|{w}"] = M(f, a, d, w)
                v[f"{a}|d{d}|foil_acc"] = _m(foil.get((f, a, d), []))
                v[f"{a}|d{d}|joint"] = _m(joint.get((f, a, d), []))
        out[f] = v
    return out


def _s(fv, key):
    return _summary([fv[f][key] for f in sorted(fv)])


def analyze_model(rows: Sequence[dict], valid_only: bool = False) -> dict:
    fv = family_values(rows, valid_only)
    R = {k: _s(fv, k) for k in ("R1_PAER11_minus_S0_J_d5", "R2_depth_BA_d5_minus_d3_S0",
                                "R3_PAER11_minus_E_J_pooled_d3_d5", "R4_PAER11_minus_A1_J_pooled_d3_d5")}
    adj = holm({k: v["p_signflip_two_sided"] for k, v in R.items()})
    s0J5 = _m([fv[f]["S0|a|d5|J"] for f in fv])
    prim = {
        "R1_PAER11_minus_S0_J_d5": {**R["R1_PAER11_minus_S0_J_d5"], "p_holm": adj["R1_PAER11_minus_S0_J_d5"],
                                    "S0_J_d5": s0J5, "decision": decide_paer(R["R1_PAER11_minus_S0_J_d5"],
                                                                             adj["R1_PAER11_minus_S0_J_d5"], s0J5)},
        "R2_depth_BA_d5_minus_d3_S0": {**R["R2_depth_BA_d5_minus_d3_S0"], "p_holm": adj["R2_depth_BA_d5_minus_d3_S0"],
                                       "decision": decide_depth(R["R2_depth_BA_d5_minus_d3_S0"],
                                                                adj["R2_depth_BA_d5_minus_d3_S0"])},
        "R3_PAER11_minus_E_J_pooled_d3_d5": {**R["R3_PAER11_minus_E_J_pooled_d3_d5"], "p_holm": adj["R3_PAER11_minus_E_J_pooled_d3_d5"],
                                   "decision": beyond(R["R3_PAER11_minus_E_J_pooled_d3_d5"], adj["R3_PAER11_minus_E_J_pooled_d3_d5"])},
        "R4_PAER11_minus_A1_J_pooled_d3_d5": {**R["R4_PAER11_minus_A1_J_pooled_d3_d5"], "p_holm": adj["R4_PAER11_minus_A1_J_pooled_d3_d5"],
                                    "decision": beyond(R["R4_PAER11_minus_A1_J_pooled_d3_d5"], adj["R4_PAER11_minus_A1_J_pooled_d3_d5"])},
    }
    for v in prim.values():
        v["label"] = LABEL
    sec = {}
    keys = sorted(next(iter(fv.values())).keys()) if fv else []
    sec["per_family_summaries"] = {k: _s(fv, k) for k in keys if not k.startswith(("R1_", "R2_", "R3_", "R4_"))}
    H, P = sec["per_family_summaries"]["hysteresis_BA_delayed_minus_early_S0_d5"], \
        sec["per_family_summaries"]["placebo_BA_repeat_minus_early_S0_d5"]
    sec["hysteresis_d5"] = {**H, "placebo_exact_repeat": P,
                            "decision_unadjusted": decide_hyst(H, H["p_signflip_two_sided"], P),
                            "label": LABEL + " secondary (power-limited, see h8r_power)"}
    comp = defaultdict(Counter)
    for r in rows:
        comp[f"{r['arm']}|d{r['depth']}|{'foil' if r['foil'] else r['cell']}"][error_type(r)] += 1
    sec["error_composition"] = {k: {**dict(v), "n": sum(v.values())} for k, v in sorted(comp.items())}
    return {"label": LABEL, "n_families": len(fv), "n_calls": len(rows),
            "invalid_rate": _m([1 - int(r["valid"]) for r in rows]), "primary": prim, "secondary": sec}


def compare(fv_a: dict, fv_b: dict) -> dict:
    """Per-family difference a - b on the families both have (descriptive, with CIs)."""
    fams = sorted(set(fv_a) & set(fv_b))
    keys = sorted(set(next(iter(fv_a.values()))) & set(next(iter(fv_b.values())))) if fams else []
    out = {}
    for k in keys:
        xs = [None if fv_a[f][k] is None or fv_b[f][k] is None else fv_a[f][k] - fv_b[f][k] for f in fams]
        if any(x is not None for x in xs):
            out[k] = _summary(xs)
    return out


def analyze(claude_sessions: Sequence[dict], gpt_sessions: Sequence[dict]) -> dict:
    c_rows = tidy(restrict(claude_sessions), "claude") if claude_sessions else []
    g_rows = tidy(restrict(gpt_sessions), "gpt_astra")
    res = {"status": "EXPLORATORY reduced evaluation (H8-R); not the confirmatory H8 test",
           "per_model": {}, "sensitivity_valid_only": {}}
    fvs = {}
    for m, rows in (("claude", c_rows), ("gpt_astra", g_rows)):
        if rows:
            res["per_model"][m] = analyze_model(rows)
            res["sensitivity_valid_only"][m] = analyze_model(rows, valid_only=True)["primary"]
            fvs[m] = family_values(rows)
    if len(fvs) == 2:
        res["claude_minus_gpt"] = {"label": LABEL + " descriptive; identical prompts", **compare(fvs["claude"],
                                                                                                fvs["gpt_astra"])}
    return res
