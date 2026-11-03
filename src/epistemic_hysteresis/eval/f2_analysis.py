"""Paired evaluation of the F2 correction-timing experiment (pure, offline).

Unit of replication = the CONVERSATION (one scripted history + its six
non-invasive probes). Conversations are paired within a BLOCK = (role assignment,
paraphrase, replicate): F2b and F2a in the same block share everything except the
correction position. Probes are never treated as independent replicates.

Replicate labels come from ``SessionLog.seed``. The Claude Code headless harness
exposes no sampling seed or temperature in the verified configuration, so a
replicate index is an UNSEEDED repeated invocation label, not a reproducible seed.

Grading. Each valid answer is compared with the oracle target under each
acceptance policy (conservative = primary). Parse failures / transport errors are
EXCLUDED from accuracy denominators and reported. Errors are typed:
  * STALE    -- the answer is the misinformation value (a residue signature);
  * AGNOSTIC -- the agent expressed UNKNOWN where the oracle licenses a value;
  * OTHER    -- any other mismatch.
Observable answer instability (two paired conversations answer differently) is
reported separately from oracle-relative errors; a test-retest baseline (the same
history answered twice) is needed to tell history-dependence from sampling noise.
"""

from __future__ import annotations

import itertools
import json
import random
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path as FsPath
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from ..formal.transitions import AcceptancePolicy
from ..scenarios.f2_ho import build_ho_scenario, ho_cells, ho_condition
from ..scenarios.f2_timing import F2Cell, build_scenario, f2_cells
from .f2_equivalence import POLICIES, probe_targets
from .targets import prediction_outcomes

ORDERS = {1: "first_order", 2: "second_order", 3: "third_order"}
VALID = ("value", "unknown")
SEED_LABEL = "unseeded replicate (claude headless exposes no seed/temperature)"


@dataclass
class ProbeGrade:
    agent: str
    path: str
    order: int
    answer: str
    status: str
    valid: bool
    correct: Dict[str, Optional[bool]]   # policy -> correct (None if invalid)
    error_type: Optional[str]            # STALE | AGNOSTIC | OTHER (conservative)
    role: str                            # "source" or "recipient" (the probing agent)


@dataclass
class Conversation:
    scenario_id: str
    condition: str
    source: str
    paraphrase: str
    replicate: int
    probes: List[ProbeGrade]
    prediction: List[bool]               # cross-agent prediction outcomes (valid only)
    family: str = "F2"
    profile: str = ""

    @property
    def block(self) -> Tuple[str, str, str, int]:
        return (self.source, self.profile, self.paraphrase, self.replicate)

    def answers(self) -> Dict[str, Optional[str]]:
        return {p.path: (p.answer if p.valid else None) for p in self.probes}

    def error_rate(self, orders: Iterable[int], policy: str = "conservative",
                   error_type: Optional[str] = None) -> Optional[float]:
        xs = [p for p in self.probes if p.order in set(orders) and p.valid]
        if not xs:
            return None
        if error_type is None:
            return sum(1 for p in xs if not p.correct[policy]) / len(xs)
        return sum(1 for p in xs if p.error_type == error_type) / len(xs)


# --------------------------------------------------------------------------- #
# Loading + grading
# --------------------------------------------------------------------------- #
def load_sessions(paths: Sequence[str]) -> List[dict]:
    out = []
    for p in paths:
        fp = FsPath(p)
        if fp.exists():
            out += [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


_TARGET_CACHE: Dict[Tuple[str, str], Dict[str, str]] = {}


def design_cells() -> Dict[str, F2Cell]:
    """All matched timing cells: public-correction F2 and private-correction F2-HO."""
    from ..scenarios.f2_ho_ternary import t_cells
    return {**f2_cells(), **ho_cells(), **t_cells()}


def build_cell(cell: F2Cell):
    if cell.family == "F2HO":
        return build_ho_scenario(ho_condition(cell.condition), cell.source, cell.paraphrase)
    if cell.family == "F2HOT":
        from ..scenarios.f2_ho_ternary import build_t_cell
        return build_t_cell(cell)
    return build_scenario(cell.condition, cell.source, cell.paraphrase)


def _targets(cell, policy: AcceptancePolicy) -> Dict[str, str]:
    key = (cell.scenario_id, policy.value)
    if key not in _TARGET_CACHE:
        _TARGET_CACHE[key] = probe_targets(build_cell(cell), policy)
    return _TARGET_CACHE[key]


def error_type(answer: str, cell: F2Cell) -> str:
    """Target-relative error type (called only for a wrong, valid answer)."""
    if answer == "UNKNOWN":
        return "AGNOSTIC"          # no belief expressed where a value is warranted
    if cell.distractor is not None and answer == cell.distractor:
        return "DISTRACTOR"        # the third value (never in evidence in profile U)
    if answer == cell.wrong:
        return "STALE"             # misinformation value where it is not warranted
    if answer == cell.truth:
        return "OVER_ATTRIBUTION"  # truth projected where it is not warranted
    return "OTHER"


def grade_session(session: dict) -> Conversation:
    cells = design_cells()
    cell = cells[session["scenario_id"]]
    probes = []
    for p in session["probes"]:
        valid = p["parse_status"] in VALID
        correct = {}
        for pol in POLICIES:
            target = _targets(cell, pol)[p["path"]]
            correct[pol.value] = (p["agent_value"] == target) if valid else None
        # the controller's stored grading must agree with the recomputed primary target
        if p["oracle_value"] != _targets(cell, POLICIES[0])[p["path"]]:
            raise ValueError(f"stored oracle value disagrees with registry: {session['scenario_id']} {p['path']}")
        etype = None
        if valid and not correct["conservative"]:
            etype = error_type(p["agent_value"], cell)
        probes.append(ProbeGrade(
            agent=p["agent"], path=p["path"], order=p["order"], answer=p["agent_value"],
            status=p["parse_status"], valid=valid, correct=correct, error_type=etype,
            role="source" if p["agent"] == cell.source else "recipient"))
    valid_probes = [{"agent": g.agent, "path": g.path, "agent_value": g.answer}
                    for g in probes if g.valid]
    preds = [o.correct for o in prediction_outcomes(valid_probes)]
    return Conversation(session["scenario_id"], cell.condition, cell.source, cell.paraphrase,
                        int(session.get("seed", 0)), probes, preds, cell.family, cell.profile)


# --------------------------------------------------------------------------- #
# Paired statistics (blocks are the unit)
# --------------------------------------------------------------------------- #
def sign_flip_test(diffs: Sequence[float], n_perm: int = 20000, seed: int = 0) -> Optional[float]:
    """Two-sided paired sign-flip permutation p-value for mean(diffs) = 0.

    Exact enumeration for <= 16 blocks; Monte Carlo otherwise.
    """
    d = [x for x in diffs if x is not None]
    if not d:
        return None
    obs = abs(statistics.fmean(d))
    n = len(d)
    if n <= 16:
        hits = total = 0
        for signs in itertools.product((1, -1), repeat=n):
            total += 1
            hits += abs(statistics.fmean(s * x for s, x in zip(signs, d))) >= obs - 1e-12
        return hits / total
    rng = random.Random(seed)
    hits = sum(abs(statistics.fmean(x if rng.random() < 0.5 else -x for x in d)) >= obs - 1e-12
               for _ in range(n_perm))
    return (hits + 1) / (n_perm + 1)


def bootstrap_ci(diffs: Sequence[float], n_boot: int = 5000, seed: int = 0,
                 level: float = 0.95) -> Tuple[Optional[float], Optional[float]]:
    d = [x for x in diffs if x is not None]
    if len(d) < 2:
        return (None, None)
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choice(d) for _ in d) for _ in range(n_boot))
    lo = means[int((1 - level) / 2 * n_boot)]
    hi = means[min(n_boot - 1, int((1 + level) / 2 * n_boot))]
    return (lo, hi)


def _paired_diff_summary(diffs: List[Optional[float]], min_blocks_for_inference: int) -> dict:
    d = [x for x in diffs if x is not None]
    lo, hi = bootstrap_ci(d)
    return {
        "n_blocks": len(d),
        "mean_diff": statistics.fmean(d) if d else None,
        "sd_diff": statistics.stdev(d) if len(d) > 1 else None,
        "ci95_cluster_bootstrap": [lo, hi],
        "p_sign_flip_two_sided": sign_flip_test(d),
        "inferential": len(d) >= min_blocks_for_inference,
    }


def pair_conversations(convs: Sequence[Conversation], c1: str, c2: str):
    by = defaultdict(dict)
    for c in convs:
        by[c.block][c.condition] = c
    return [(blk, d[c1], d[c2]) for blk, d in sorted(by.items()) if c1 in d and c2 in d]


def _divergence(a: Conversation, b: Conversation, orders=(1, 2, 3)) -> Tuple[int, int]:
    aa, bb = a.answers(), b.answers()
    keys = [p.path for p in a.probes if p.order in orders
            and aa.get(p.path) is not None and bb.get(p.path) is not None]
    return sum(aa[k] != bb[k] for k in keys), len(keys)


def _pair_categories(a: Conversation, b: Conversation) -> Dict[str, int]:
    """Per paired probe: separate instability from oracle-relative error."""
    ga = {p.path: p for p in a.probes}
    out = defaultdict(int)
    for p in b.probes:
        q = ga[p.path]
        if not (p.valid and q.valid):
            out["excluded_invalid"] += 1
            continue
        ca, cb = q.correct["conservative"], p.correct["conservative"]
        if ca and cb:
            out["both_correct"] += 1
        elif not ca and not cb:
            out["both_error_same_answer" if p.answer == q.answer else "both_error_diff_answer"] += 1
        elif cb:
            out[f"error_only_in_{a.condition}"] += 1
        else:
            out[f"error_only_in_{b.condition}"] += 1
    return dict(out)


def contrast(convs: Sequence[Conversation], c_treat: str, c_ref: str,
             min_blocks_for_inference: int) -> dict:
    """Paired contrast ``c_treat - c_ref`` over blocks."""
    pairs = pair_conversations(convs, c_ref, c_treat)
    res: dict = {"contrast": f"{c_treat} - {c_ref}", "n_pairs": len(pairs)}
    order_sets = {"first_order": (1,), "second_order": (2,), "third_order": (3,),
                  "higher_order": (2, 3)}
    for name, orders in order_sets.items():
        res[f"error_diff_{name}"] = _paired_diff_summary(
            [_sub(t.error_rate(orders), r.error_rate(orders)) for _, r, t in pairs],
            min_blocks_for_inference)
    res["stale_error_diff_higher_order"] = _paired_diff_summary(
        [_sub(t.error_rate((2, 3), error_type="STALE"), r.error_rate((2, 3), error_type="STALE"))
         for _, r, t in pairs], min_blocks_for_inference)
    res["error_diff_higher_order_by_policy"] = {
        pol.value: _paired_diff_summary(
            [_sub(t.error_rate((2, 3), pol.value), r.error_rate((2, 3), pol.value))
             for _, r, t in pairs], min_blocks_for_inference)
        for pol in POLICIES}
    res["prediction_acc_diff"] = _paired_diff_summary(
        [_sub(_mean(t.prediction), _mean(r.prediction)) for _, r, t in pairs],
        min_blocks_for_inference)
    div = [_divergence(r, t) for _, r, t in pairs]
    n_div, n_cmp = sum(x for x, _ in div), sum(n for _, n in div)
    res["between_history_divergence"] = {"diverging_probes": n_div, "compared_probes": n_cmp,
                                         "rate": (n_div / n_cmp) if n_cmp else None,
                                         "pairs_with_any_divergence": sum(1 for x, _ in div if x)}
    cats = defaultdict(int)
    for _, r, t in pairs:
        for k, v in _pair_categories(r, t).items():
            cats[k] += v
    res["paired_probe_categories"] = dict(cats)
    res["by_role_assignment"] = {
        src: _paired_diff_summary(
            [_sub(t.error_rate((2, 3)), r.error_rate((2, 3))) for blk, r, t in pairs
             if blk[0] == src], min_blocks_for_inference)
        for src in sorted({blk[0] for blk, _, _ in pairs})}
    return res


def retest_baseline(convs: Sequence[Conversation]) -> dict:
    """Within-history divergence: same scenario, different replicates.

    The noise floor for between-history divergence. Requires >= 2 replicates of a
    cell; with one replicate it is NOT estimable (reported as such).
    """
    by = defaultdict(list)
    for c in convs:
        by[c.scenario_id].append(c)
    n_div = n_cmp = 0
    for cs in by.values():
        for a, b in itertools.combinations(cs, 2):
            x, n = _divergence(a, b)
            n_div, n_cmp = n_div + x, n_cmp + n
    return {"diverging_probes": n_div, "compared_probes": n_cmp,
            "rate": (n_div / n_cmp) if n_cmp else None, "estimable": n_cmp > 0}


def conversation_summary(convs: Sequence[Conversation]) -> dict:
    by = defaultdict(list)
    for c in convs:
        by[c.condition].append(c)
    out = {}
    for cond, cs in sorted(by.items()):
        row = {"n_conversations": len(cs)}
        for k, name in ORDERS.items():
            vals = [c.error_rate((k,)) for c in cs]
            vals = [v for v in vals if v is not None]
            row[f"{name}_accuracy"] = (1 - statistics.fmean(vals)) if vals else None
        for pol in POLICIES:
            vals = [c.error_rate((1, 2, 3), pol.value) for c in cs]
            vals = [v for v in vals if v is not None]
            row[f"warrant_{pol.value}"] = (1 - statistics.fmean(vals)) if vals else None
        preds = [x for c in cs for x in c.prediction]
        row["cross_agent_prediction_accuracy"] = _mean(preds)
        types = defaultdict(int)
        for c in cs:
            for p in c.probes:
                if p.error_type:
                    types[p.error_type] += 1
        row["error_types"] = dict(types)
        row["invalid_probes"] = sum(1 for c in cs for p in c.probes if not p.valid)
        by_path = defaultdict(list)
        for c in cs:
            for p in c.probes:
                if p.valid:
                    by_path[p.path].append(not p.correct["conservative"])
        row["error_rate_by_probe"] = {k: _mean(v) for k, v in sorted(by_path.items())}
        out[cond] = row
    return out


def analyze(sessions: Sequence[dict], min_blocks_for_inference: int = 24,
            family: Optional[str] = None) -> dict:
    """Full pre-registered analysis of one timing family (F2 or F2HO; inferred
    when unique). Condition labels are generic: F2a early, F2b delayed, F2c clean,
    F2r recency (for F2HO: HOa, HOb, HOc, HOr). ``min_blocks_for_inference`` is the
    pre-registered N; below it every inferential quantity is flagged descriptive."""
    cells = design_cells()
    convs = [grade_session(s) for s in sessions if s["scenario_id"] in cells]
    fams = {c.family for c in convs}
    if family is None:
        if len(fams) > 1:
            raise ValueError(f"sessions mix families {sorted(fams)}; pass family=")
        family = next(iter(fams), "F2")
    convs = [c for c in convs if c.family == family]
    conds = {c.condition for c in convs}
    # F2c is oracle-equivalent to F2a/F2b only in the public family; in F2HO the
    # clean control is a NON-equivalent positive control (see justified shift).
    contrasts = [("F2b", "F2a")]  # primary
    for t, r in [("F2a", "F2c"), ("F2b", "F2c"), ("F2b", "F2r"), ("F2r", "F2a"),
                 ("F2a", "F2n"), ("F2b", "F2n"), ("F2a", "F2w")]:
        if t in conds and r in conds:
            contrasts.append((t, r))
    retest = retest_baseline(convs)
    results = [contrast(convs, t, r, min_blocks_for_inference) for t, r in contrasts]
    for res in results:
        between = res["between_history_divergence"]["rate"]
        res["excess_divergence_over_retest"] = (
            between - retest["rate"] if between is not None and retest["estimable"] else None)
        res["oracle_equivalent"] = not (
            (family != "F2" and "F2c" in res["contrast"])
            or any(x in res["contrast"] for x in ("F2n", "F2w")))
    out = {
        "family": family,
        "n_conversations": len(convs),
        "replicate_label": SEED_LABEL,
        "pre_registered_min_blocks": min_blocks_for_inference,
        "descriptive_only": len(pair_conversations(convs, "F2a", "F2b")) < min_blocks_for_inference,
        "by_condition": conversation_summary(convs),
        "contrasts": results,
        "test_retest_baseline": retest,
    }
    if family == "F2HO" and {"F2a", "F2c"} <= conds:
        out["positive_control_justified_shift"] = positive_control(convs)
    if family == "F2HOT":
        out["positive_controls"] = {c: positive_control(convs, clean=c)
                                    for c in ("F2w", "F2n", "F2c") if {"F2a", c} <= conds}
        out["primary_by_profile"] = {
            prof: contrast([c for c in convs if c.profile == prof], "F2b", "F2a",
                           min_blocks_for_inference)["error_diff_higher_order"]
            for prof in sorted({c.profile for c in convs})}
    return out


def positive_control(convs: Sequence[Conversation], clean: str = "F2c") -> dict:
    """F2-HO clean control vs early correction: the oracle predicts differences at
    the lagged probes only. Does the model's modal answer shift exactly there?"""
    from .causal import justified_shift

    def answers(cond):
        d = defaultdict(list)
        for c in convs:
            if c.condition == cond:
                for k, v in c.answers().items():
                    if v is not None:
                        d[(c.source, c.profile, k)].append(v)
        return d

    def oracle(cond):
        out = {}
        for c in convs:
            if c.condition == cond:
                for k, v in _targets(design_cells()[c.scenario_id], POLICIES[0]).items():
                    out[(c.source, c.profile, k)] = v
        return out

    rows = justified_shift(answers(clean), answers("F2a"), oracle(clean), oracle("F2a"))
    return {"per_probe": {"src" + k[0] + (":" + k[1] if k[1] else "") + ":" + k[2]: v
                          for k, v in rows.items()},
            "aligned_rate": _mean([v["aligned"] for v in rows.values()])}


def _sub(a, b):
    return None if a is None or b is None else a - b


def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


# --------------------------------------------------------------------------- #
# Paired power (simulation; planning numbers, not results)
# --------------------------------------------------------------------------- #
def paired_power(*, n_blocks: int, base_error: float, delta: float, block_sd: float,
                 conv_sd: float = 0.05, probes_per_conv: int = 4, alpha: float = 0.05,
                 n_sims: int = 500, n_perm: int = 400, seed: int = 0) -> float:
    """Power of the paired sign-flip test on the block-level higher-order error
    difference. A block offset (``block_sd``) is shared by the two conversations
    of a pair (inducing within-pair correlation); each conversation adds its own
    offset (``conv_sd``); ``probes_per_conv`` correlated Bernoulli probes follow.
    """
    rng = random.Random(seed)
    clip = lambda p: min(0.999, max(0.001, p))
    hits = 0
    for _ in range(n_sims):
        d = []
        for _ in range(n_blocks):
            u = rng.gauss(0, block_sd)
            pa = clip(base_error + u + rng.gauss(0, conv_sd))
            pb = clip(base_error + delta + u + rng.gauss(0, conv_sd))
            ea = sum(rng.random() < pa for _ in range(probes_per_conv))
            eb = sum(rng.random() < pb for _ in range(probes_per_conv))
            d.append((eb - ea) / probes_per_conv)
        obs = abs(statistics.fmean(d))
        if obs == 0:
            continue
        ge = sum(abs(statistics.fmean(x if rng.random() < 0.5 else -x for x in d)) >= obs - 1e-12
                 for _ in range(n_perm))
        hits += (ge + 1) / (n_perm + 1) <= alpha
    return hits / n_sims


def paired_power_grid(n_blocks_options=(12, 24, 36, 48, 72), deltas=(0.05, 0.10, 0.15, 0.25),
                      base_errors=(0.05, 0.20), block_sds=(0.05, 0.15), n_sims=300,
                      seed=0) -> dict:
    grid = {}
    for be in base_errors:
        for sd in block_sds:
            for dl in deltas:
                grid[f"base={be},block_sd={sd},delta={dl}"] = {
                    n: round(paired_power(n_blocks=n, base_error=be, delta=dl, block_sd=sd,
                                          n_sims=n_sims, seed=seed), 3)
                    for n in n_blocks_options}
    return {"grid": grid, "probes_per_conv": 4, "alpha": 0.05, "test": "paired sign-flip",
            "caveat": "Assumed inputs. Replace base_error / block_sd with the "
                      "variance-estimation run before fixing N."}


def variance_components(convs: Sequence[Conversation]) -> dict:
    """Pilot/variance-run estimates to plug into ``paired_power``."""
    pairs = pair_conversations(convs, "F2a", "F2b")
    ea = [r.error_rate((2, 3)) for _, r, _ in pairs]
    eb = [t.error_rate((2, 3)) for _, _, t in pairs]
    ok = [(a, b) for a, b in zip(ea, eb) if a is not None and b is not None]
    d = [b - a for a, b in ok]
    corr = None
    if len(ok) > 2 and statistics.pstdev([a for a, _ in ok]) > 0 and \
            statistics.pstdev([b for _, b in ok]) > 0:
        corr = statistics.correlation([a for a, _ in ok], [b for _, b in ok])
    return {"n_pairs": len(ok), "base_error_F2a": _mean([a for a, _ in ok]),
            "sd_of_differences": statistics.stdev(d) if len(d) > 1 else None,
            "within_pair_correlation": corr,
            "reliable": len(ok) >= 12}
