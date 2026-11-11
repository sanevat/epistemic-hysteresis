"""Pre-registered H6 analysis, frozen before any H6 observation.

Unit of inference everywhere: the FAMILY (24 in Part I; the live subset in Part
II). Roles, cells, replicates, sessions and model pairs are never treated as
independent. Tests: two-sided family-level sign-flip (exact up to 16 families,
otherwise 20,000 seeded draws -- ``h1_analysis._signflip``) and a 95% family
bootstrap (10,000, seed 0). Metric definitions are the H5 ones
(``h5_analysis.family_metric``), unchanged.

PART I -- per model m (every contrast is WITHIN the model, so it is matched on
harness, system text and sampling by construction)
  H6a(m)  d = J_M(PAER) - J_M(S0)                      primary
          SUPPORTED / REVERSED need p_adj < .05 and the CI excluding 0;
          CONTRADICTED: CI inside [-0.20, +0.20]; INCONCLUSIVE otherwise.
          p_adj = Holm over the NEW models (the Claude anchor is a separate,
          single replication test and is not adjusted).
          A CONTRADICTED model is labelled "no deficit to repair" if its S0 J_M
          is >= 0.80 and "deficit not repaired" otherwise.
  H6b(m)  PAER beyond the frozen simple prompts: PAER - U and PAER - C
          (intersection-union; tested only if H6a(m) is SUPPORTED; MATCHED if
          either CI lies inside +-0.20).
  H6c(m)  PAER beyond the STRONG simple baselines: PAER - E and PAER - A1,
          Holm over the two; per baseline BEYOND / MATCHED / REVERSED /
          INCONCLUSIVE. MATCHED is a substantive result.
  Guardrails (PAER - S0; the 18 new_surface families): J_D, J_K, ACC,
          FALSE_UNKNOWN, UNJUST_DEF; HARM as in H5.
  Blocks  H6a restricted to new_structure (6) and to new_surface (18).
ACROSS MODELS (descriptive unless stated)
  GENERALIZATION  number of new models with H6a SUPPORTED (Holm); "ALL" is the
          conjunction claim.
  Heterogeneity   d_m - d_m' per family (same families), Holm over model pairs.
  Pooled          family mean of d over the new models.

PART II -- live two-agent sessions (see ``rich/live.py``)
  S(session, method) = 1 if the session is compliant and the recipient's answer
          equals the oracle target, 0 if noncompliant or wrong (intention to
          treat); sessions with a technical failure are excluded.
  BA(pair, f, method) = 1/2 S(Mp) + 1/4 S(Mm) + 1/4 S(Me), each averaged over
          the two source roles (always-UNKNOWN and always-TRUE both score 0.5).
  H6p     pair-type effect, standard prompting. For each unordered pair {X, Y}
          and family f:  delta = [BA(X,Y) + BA(Y,X)]/2 - [BA(X,X) + BA(Y,Y)]/2,
          which cancels every additive effect of the individual models (as
          actor and as partner), the role and the family. D_f = mean over
          pairs. SUPPORTED (heterogeneity effect): p < .05 and CI excludes 0;
          CONTRADICTED: CI inside [-0.20, +0.20]; INCONCLUSIVE otherwise.
  Secondary: the same under PAER; live PAER - S0 on the recipient's
          discrimination; compliance by model and act; cross-agent prediction
          (the recipient's depth-3 answer vs the source's actual depth-2
          answer) by pair type; the Mm / Me twin check.
"""

from __future__ import annotations

import copy
import itertools
import re
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Sequence

from .h1_analysis import _boot, _summary
from .h34_analysis import holm
from .h5_analysis import EQUIV, diff, family_metric, tidy
from .protocol import TRUTH

DEFICIT = 0.80
LOW_COMPLIANCE = 0.10      # invalid-response rate above which a model's decisions are labelled, not hidden
SIMPLE = ("U", "C")
STRONG = ("E", "A1")
GUARDS = (("J_D", "decrease"), ("J_K", "decrease"), ("ACC", "decrease"),
          ("FALSE_UNKNOWN", "increase"), ("UNJUST_DEF", "increase"))


def load_jsonl(paths: Sequence[str]) -> List[dict]:
    out = []
    for p in paths:
        out += [json.loads(l) for l in FsPath(p).read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def _sig(s, p=None):
    p = s["p_signflip_two_sided"] if p is None else p
    lo, hi = s["ci95_item_bootstrap"]
    return p is not None and p < 0.05 and lo is not None, lo, hi


def decide(s: dict, p_adj: Optional[float] = None, eq: float = EQUIV) -> str:
    ok, lo, hi = _sig(s, p_adj)
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if ok and lo > 0:
        return "SUPPORTED"
    if ok and hi < 0:
        return "REVERSED"
    if -eq < lo and hi < eq:
        return "CONTRADICTED (within +-0.20)"
    return "INCONCLUSIVE"


def _beyond(s: dict, p_adj: Optional[float]) -> str:
    ok, lo, hi = _sig(s, p_adj)
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if ok and lo > 0:
        return "BEYOND (PAER better)"
    if ok and hi < 0:
        return "REVERSED (baseline better)"
    if -EQUIV < lo and hi < EQUIV:
        return "MATCHED (within +-0.20)"
    return "INCONCLUSIVE"


def usage(raw: Sequence[dict]) -> Dict[tuple, dict]:
    """Billed tokens and cost per invocation. Claude headless: the CLI payload
    (input + cache creation + cache read); HTTP adapters: the record fields
    (output already includes hidden reasoning tokens)."""
    out = {}
    for r in raw:
        if r.get("provider") == "claude_headless":
            try:
                rr = json.loads(r.get("raw_response") or "{}")
            except Exception:
                rr = {}
            u = rr.get("usage", {}) if isinstance(rr, dict) else {}
            itok = (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) \
                + (u.get("cache_read_input_tokens") or 0)
            otok = u.get("output_tokens") or r.get("output_tokens") or 0
        else:
            itok, otok = r.get("input_tokens") or 0, r.get("output_tokens") or 0
        out[(r["conversation"], r.get("probe"))] = {"input_tokens": itok, "output_tokens": otok,
                                                    "cost_usd": float(r.get("cost_usd") or 0.0),
                                                    "latency_ms": float(r.get("latency_ms") or 0.0)}
    return out


_STRICT = re.compile(r"^ANSWER:\s*([A-Za-z]+)\.?$")


def strict_sessions(sessions: Sequence[dict], raw: Sequence[dict]) -> List[dict]:
    """Copy of the sessions in which a response counts as valid only if its last
    non-empty line is exactly 'ANSWER: <token>' and the token is the parsed
    answer (no fallback parsing). Parser-robustness sensitivity across models."""
    last = {}
    for r in raw:
        lines = [l.strip() for l in (r.get("output") or "").splitlines() if l.strip()]
        m = _STRICT.match(lines[-1]) if lines else None
        last[(r["conversation"], r.get("probe"))] = m.group(1).upper() if m else None
    out = copy.deepcopy(list(sessions))
    for s in out:
        for p in s["probes"]:
            if last.get((s["conversation"], p["probe"])) != str(p["answer"]).upper():
                p["parse_status"] = "nonstrict"
    return out


def analyze_model(sessions: Sequence[dict], fams: Dict[str, dict], raw: Optional[Sequence[dict]] = None) -> dict:
    """Part I, one model. Holm across models is applied in ``analyze_all``."""
    rows = [r for r in tidy(sessions, fams) if r["family"] in fams]
    ids = sorted({r["family"] for r in rows})
    methods = sorted({r["method"] for r in rows})
    out = {"n_families": len(ids), "n_responses": len(rows), "n_invalid": sum(not r["valid"] for r in rows),
           "invalid_rate_by_method": {m: statistics.fmean([not r["valid"] for r in rows if r["method"] == m])
                                      for m in methods}, "methods": methods}
    per = {}
    for m in methods:
        per[m] = {}
        for name in ("J_M", "J_D", "J_K", "ACC", "FALSE_UNKNOWN", "UNJUST_DEF"):
            vals = [v for v in (family_metric(rows, f, m, name) for f in ids) if v is not None]
            per[m][name] = statistics.fmean(vals) if vals else None
        for cell in ("value:Mp", "value:Mm"):
            xs = [r["attrib"] for r in rows if r["method"] == m and r["valid"] and r["cell"] == cell
                  and "licM" in r["classes"]]
            per[m][f"attrib_{cell}"] = statistics.fmean(xs) if xs else None
    out["per_method"] = per
    s0 = [v for v in (family_metric(rows, f, "S0", "J_M") for f in ids) if v is not None]
    out["S0_J_M"] = {"mean": statistics.fmean(s0) if s0 else None, "ci95_family_bootstrap": _boot(s0),
                     "deficit_present": bool(s0) and statistics.fmean(s0) < DEFICIT}
    out["H6a_PAER_minus_S0_J_M"] = _summary(diff(rows, ids, "J_M", "PAER", "S0"))
    out["H6b"] = {f"PAER_minus_{m}_J_M": _summary(diff(rows, ids, "J_M", "PAER", m)) for m in SIMPLE if m in methods}
    strong = {m: _summary(diff(rows, ids, "J_M", "PAER", m)) for m in STRONG if m in methods}
    adj = holm({m: s["p_signflip_two_sided"] for m, s in strong.items()})
    out["H6c"] = {f"PAER_minus_{m}_J_M": {**s, "p_holm": adj[m], "decision": _beyond(s, adj[m])}
                  for m, s in strong.items()}
    guards = {}
    for name, harm in GUARDS:
        s = _summary(diff(rows, ids, name, "PAER", "S0"))
        ok, lo, hi = _sig(s)
        guards[name] = {**s, "harm_direction": harm,
                        "HARM": bool(ok and ((harm == "decrease" and hi < 0) or (harm == "increase" and lo > 0))),
                        "noninferior_margin_0.20": None if lo is None else ((lo > -EQUIV) if harm == "decrease"
                                                                           else (hi < EQUIV))}
    out["guardrails_PAER_minus_S0"] = guards
    out["blocks"] = {b: {"n_families": len(bi), "H6a": _summary(diff(rows, bi, "J_M", "PAER", "S0"))}
                     for b in ("new_structure", "new_surface")
                     for bi in [[f for f in ids if fams[f]["block"] == b]]}
    out["secondary"] = {
        **{f"{m}_minus_S0_J_M": _summary(diff(rows, ids, "J_M", m, "S0")) for m in methods if m != "S0"},
        "subgroups": {
            **{f"reports={rv}": _summary(diff(rows, [f for f in ids if fams[f]["reports"] == rv], "J_M", "PAER", "S0"))
               for rv in ("none", "value", "flag")},
            **{f"layout={l}": _summary(diff(rows, [f for f in ids if fams[f]["layout"] == l], "J_M", "PAER", "S0"))
               for l in ("b", "r")},
            **{f"role={ro}": _summary(diff([r for r in rows if r["role"] == ro], ids, "J_M", "PAER", "S0"))
               for ro in ("A", "B")}, "note": "descriptive; few families per subgroup"},
        "same_history_disagreement": _same_history(rows)}
    if raw:
        u = usage(raw)
        cost = {}
        for s in sessions:
            for p in s["probes"]:
                x = u.get((s["conversation"], p["probe"]))
                if x:
                    cost.setdefault(s.get("method") or "S0", []).append(x)
        out["secondary"]["cost"] = {m: {k: statistics.fmean(x[k] for x in xs) for k in xs[0]} | {
            "n": len(xs), "total_cost_usd": sum(x["cost_usd"] for x in xs)} for m, xs in sorted(cost.items())}
        srows = [r for r in tidy(strict_sessions(sessions, raw), fams) if r["family"] in fams]
        out["secondary"]["strict_answer_line"] = {
            "nonstrict_rate_by_method": {m: statistics.fmean([not r["valid"] for r in srows if r["method"] == m])
                                         for m in methods},
            "H6a_PAER_minus_S0_J_M": _summary(diff(srows, ids, "J_M", "PAER", "S0"))}
    out["secondary"]["invalid_as_error"] = {"H6a_PAER_minus_S0_J_M": _summary(diff(_worst(rows), ids, "J_M", "PAER", "S0"))}
    out["_family_d"] = dict(zip(ids, diff(rows, ids, "J_M", "PAER", "S0")))
    return out


def _worst(rows: Sequence[dict]) -> List[dict]:
    """Invalid responses scored as errors for J: not the true value in a
    licensed cell, the true value in an unlicensed cell."""
    lic = ("value:Mp", "value:Dp", "value:N")
    return [r if r["valid"] else dict(r, valid=True, attrib=0 if r["cell"] in lic else 1, err=1) for r in rows]


def _same_history(rows) -> dict:
    g = defaultdict(list)
    for r in rows:
        if r["valid"]:
            g[(r["method"], r["family"], r["cell"], r["role"], r["probe"])].append(r["answer"])
    out = {}
    for m in sorted({k[0] for k in g}):
        pairs = [(a, b) for k, v in g.items() if k[0] == m for a, b in itertools.combinations(v, 2)]
        out[m] = {"pairs": len(pairs), "disagreement": statistics.fmean(a != b for a, b in pairs) if pairs else None}
    return out


def analyze_all(per_model: Dict[str, dict], anchor: str = "claude") -> dict:
    """Cross-model layer: Holm over the new models, decisions, heterogeneity."""
    new = [m for m in per_model if m != anchor]
    adj = holm({m: per_model[m]["H6a_PAER_minus_S0_J_M"]["p_signflip_two_sided"] for m in new})
    out = {"models": {}}
    for m, r in per_model.items():
        s = r["H6a_PAER_minus_S0_J_M"]
        p_adj = adj.get(m) if m in new else s["p_signflip_two_sided"]
        dec = decide(s, p_adj)
        if dec.startswith("CONTRADICTED"):
            dec += " -- no deficit to repair" if not r["S0_J_M"]["deficit_present"] else " -- deficit not repaired"
        b = list(r["H6b"].values())
        sup = bool(b) and all(_sig(x)[0] and x["ci95_item_bootstrap"][0] > 0 for x in b)
        matched = any(x["ci95_item_bootstrap"][0] is not None and -EQUIV < x["ci95_item_bootstrap"][0]
                      and x["ci95_item_bootstrap"][1] < EQUIV for x in b)
        vb = "SUPPORTED (PAER beyond simple prompting)" if sup else (
            "MATCHED (simple prompting matches PAER within 0.20)" if matched else "INCONCLUSIVE")
        out["models"][m] = {"role": "anchor (replication)" if m == anchor else "new model",
                            "S0_J_M": r["S0_J_M"]["mean"], "PAER_J_M": r["per_method"].get("PAER", {}).get("J_M"),
                            "H6a_estimate": s["mean"], "H6a_ci95": s["ci95_item_bootstrap"],
                            "H6a_p": s["p_signflip_two_sided"], "H6a_p_adjusted": p_adj, "H6a_decision": dec,
                            "H6b_decision": vb if dec == "SUPPORTED" else f"NOT TESTED (H6a gate); would be: {vb}",
                            "H6c": {k: v["decision"] for k, v in r["H6c"].items()},
                            "HARM": [k for k, v in r["guardrails_PAER_minus_S0"].items() if v["HARM"]],
                            "invalid_rate": r["n_invalid"] / max(1, r["n_responses"]),
                            "LOW_COMPLIANCE": r["n_invalid"] / max(1, r["n_responses"]) > LOW_COMPLIANCE}
    n_sup = sum(out["models"][m]["H6a_decision"] == "SUPPORTED" for m in new)
    out["generalization"] = {"new_models": len(new), "H6a_supported": n_sup,
                             "verdict": ("ALL new models" if new and n_sup == len(new) else
                                         "NONE of the new models" if n_sup == 0 else "SOME new models (partial)")}
    fam_ids = sorted(set().union(*[set(per_model[m]["_family_d"]) for m in per_model])) if per_model else []
    het = {}
    for a, b in itertools.combinations(sorted(per_model), 2):
        da, db = per_model[a]["_family_d"], per_model[b]["_family_d"]
        het[f"{a}_minus_{b}"] = _summary([None if da.get(f) is None or db.get(f) is None else da[f] - db[f]
                                          for f in fam_ids])
    hadj = holm({k: v["p_signflip_two_sided"] for k, v in het.items()})
    out["heterogeneity_of_H6a_effect"] = {k: {**v, "p_holm": hadj[k]} for k, v in het.items()}
    pooled = []
    for f in fam_ids:
        xs = [per_model[m]["_family_d"].get(f) for m in new]
        pooled.append(statistics.fmean(xs) if xs and all(x is not None for x in xs) else None)
    out["pooled_new_models_H6a"] = _summary(pooled)
    return out


# --------------------------------------------------------------------------- #
# Part II
# --------------------------------------------------------------------------- #
def _recipient_probe(s: dict, method: str) -> Optional[dict]:
    return next((p for p in s["probes"] if p["role"] == "recipient" and p["method"] == method), None)


def session_score(s: dict, method: str) -> Optional[int]:
    """Intention-to-treat success of one live session (None = excluded)."""
    if s.get("technical_failure"):
        return None
    if not s["compliant"]:
        return 0
    p = _recipient_probe(s, method)
    if p is None or p["parse_status"] == "error":
        return None
    return int(p["parse_status"] in ("value", "unknown") and p["answer"] == p["target"])


def balanced_accuracy(sessions: Sequence[dict], method: str) -> Dict[tuple, Optional[float]]:
    """BA per (model at A, model at B, family)."""
    g = defaultdict(lambda: defaultdict(list))
    for s in sessions:
        g[(s["model_A"], s["model_B"], s["family"])][s["cell"]].append(session_score(s, method))
    out = {}
    for key, cells in g.items():
        parts = []
        for cell, w in (("value:Mp", 0.5), ("value:Mm", 0.25), ("value:Me", 0.25)):
            xs = [x for x in cells.get(cell, []) if x is not None]
            parts.append(None if not xs else w * statistics.fmean(xs))
        out[key] = None if any(p is None for p in parts) else sum(parts)
    return out


def diallel(ba: Dict[tuple, Optional[float]], models: Sequence[str], families: Sequence[str]) -> List[Optional[float]]:
    out = []
    for f in families:
        ds = []
        for x, y in itertools.combinations(sorted(models), 2):
            v = [ba.get((x, y, f)), ba.get((y, x, f)), ba.get((x, x, f)), ba.get((y, y, f))]
            if all(u is not None for u in v):
                ds.append((v[0] + v[1]) / 2 - (v[2] + v[3]) / 2)
        out.append(statistics.fmean(ds) if ds else None)
    return out


def analyze_live(sessions: Sequence[dict]) -> dict:
    models = sorted({s["model_A"] for s in sessions} | {s["model_B"] for s in sessions})
    fams = sorted({s["family"] for s in sessions})
    out = {"n_sessions": len(sessions), "models": models, "n_families": len(fams),
           "technical_failures": sum(bool(s.get("technical_failure")) for s in sessions)}
    ok = [s for s in sessions if not s.get("technical_failure")]
    # compliance
    n_steps, ok_steps = Counter(), Counter()
    for s in ok:
        for st in s["steps"]:
            k = f"{st['model']}|{st['required'][0]}"
            n_steps[k] += 1
            ok_steps[k] += st["produced"] == st["required"]
    out["compliance"] = {
        "by_model_and_required_act": {k: {"n": n_steps[k], "rate": ok_steps[k] / n_steps[k]}
                                      for k in sorted(n_steps)},
        "sessions_by_ordered_pair": {
            f"A-{a}|B-{b}": statistics.fmean([s["compliant"] for s in ok if (s["model_A"], s["model_B"]) == (a, b)])
            for a in models for b in models if any((s["model_A"], s["model_B"]) == (a, b) for s in ok)}}
    for method, name in (("S0", "H6p_pair_type_effect_S0"), ("PAER", "secondary_pair_type_effect_PAER")):
        ba = balanced_accuracy(ok, method)
        s = _summary(diallel(ba, models, fams))
        lo, hi = s["ci95_item_bootstrap"]
        dec = ("INCONCLUSIVE (no data)" if lo is None else
               "SUPPORTED (heterogeneity effect)" if s["p_signflip_two_sided"] < 0.05 and (lo > 0 or hi < 0) else
               "CONTRADICTED (no pair-type effect within +-0.20)" if -EQUIV < lo and hi < EQUIV else "INCONCLUSIVE")
        pt = defaultdict(list)
        for (a, b, f), v in ba.items():
            if v is not None:
                pt["homogeneous" if a == b else "heterogeneous"].append(v)
        out[name] = {**s, "decision": dec,
                     "mean_balanced_accuracy": {k: statistics.fmean(v) for k, v in sorted(pt.items())},
                     "by_ordered_pair": {f"A-{a}|B-{b}": statistics.fmean(
                         [v for (x, y, f), v in ba.items() if (x, y) == (a, b) and v is not None] or [float("nan")])
                         for a in models for b in models}}
    # live PAER - S0 on the recipient's discrimination (compliant sessions), per recipient model
    live = {}
    for m in models:
        d = []
        for f in fams:
            j = {}
            for method in ("S0", "PAER"):
                att = defaultdict(list)
                for s in ok:
                    rcp = s["model_B"] if s["source"] == "A" else s["model_A"]
                    p = _recipient_probe(s, method) if s["compliant"] else None
                    if rcp == m and s["family"] == f and p and p["parse_status"] in ("value", "unknown"):
                        att["lic" if s["cell"] == "value:Mp" else "unl"].append(int(p["answer"] == TRUTH[s["para"]]))
                j[method] = (statistics.fmean(att["lic"]) - statistics.fmean(att["unl"])) if att["lic"] and att["unl"] \
                    else None
            d.append(None if None in j.values() else j["PAER"] - j["S0"])
        live[m] = _summary(d)
    out["live_PAER_minus_S0_J_M_by_recipient_model"] = live
    # cross-agent prediction and the Mm / Me twin
    pred, twin = defaultdict(list), defaultdict(list)
    for s in ok:
        if not s["compliant"]:
            continue
        for method in ("S0", "PAER"):
            r = _recipient_probe(s, method)
            c = next((p for p in s["probes"] if p["role"] == "source" and p["method"] == method), None)
            if r and c and r["parse_status"] in ("value", "unknown") and c["parse_status"] in ("value", "unknown"):
                pred[(method, s["pair_type"], s["cell"])].append(int(r["answer"] == c["answer"]))
                twin[(method, s["cell"])].append(int(c["answer"] == TRUTH[s["para"]]))
    out["cross_agent_prediction_match"] = {"|".join(k): {"n": len(v), "rate": statistics.fmean(v)}
                                           for k, v in sorted(pred.items())}
    out["twin_source_actually_believes_truth"] = {"|".join(k): {"n": len(v), "rate": statistics.fmean(v)}
                                                  for k, v in sorted(twin.items())}
    return out
