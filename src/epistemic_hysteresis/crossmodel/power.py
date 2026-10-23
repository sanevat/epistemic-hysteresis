"""Simulation-based power analysis (offline, pure stdlib).

Rather than picking a repetition count arbitrarily, estimate the power to detect
a given effect by Monte-Carlo simulation under a model of per-response accuracy,
respecting that **probes within one conversation are correlated** (not
independent replicates). The confirmatory analysis is a mixed-effects model; here
we approximate its key input -- the number of independent *conversations*
(clusters) needed -- via a clustered bootstrap-style simulation.

This produces a planning number, not a result. All inputs are assumptions to be
refined from pilot variance.
"""

from __future__ import annotations

import random
import statistics
from dataclasses import dataclass
from typing import List


@dataclass
class PowerResult:
    n_conversations_per_arm: int
    effect: float
    power: float
    alpha: float
    n_sims: int


def _simulate_arm(rng: random.Random, n_conv: int, p: float, probes_per_conv: int,
                  cluster_sd: float) -> List[float]:
    """One arm: n_conv conversations, each with a conversation-level random
    offset (cluster_sd) applied to the base accuracy p, then probes_per_conv
    correlated Bernoulli draws. Returns per-conversation mean accuracies."""
    out = []
    for _ in range(n_conv):
        offset = rng.gauss(0, cluster_sd)
        pc = min(0.999, max(0.001, p + offset))
        hits = sum(1 for _ in range(probes_per_conv) if rng.random() < pc)
        out.append(hits / probes_per_conv)
    return out


def estimate_power(*, baseline_acc: float = 0.6, effect: float = 0.15,
                   n_conversations: int = 30, probes_per_conv: int = 4,
                   cluster_sd: float = 0.15, alpha: float = 0.05,
                   n_sims: int = 2000, seed: int = 0) -> PowerResult:
    """Power to detect a two-arm difference of ``effect`` in higher-order accuracy,
    treating each CONVERSATION (not each probe) as the unit, via a permutation
    test per simulation. Clustering is modelled by a conversation-level offset."""
    rng = random.Random(seed)
    detections = 0
    for _ in range(n_sims):
        a = _simulate_arm(rng, n_conversations, baseline_acc, probes_per_conv, cluster_sd)
        b = _simulate_arm(rng, n_conversations, baseline_acc + effect, probes_per_conv, cluster_sd)
        obs = statistics.fmean(b) - statistics.fmean(a)
        pooled = a + b
        na = len(a)
        ge = 0
        n_perm = 200
        for _ in range(n_perm):
            rng.shuffle(pooled)
            d = statistics.fmean(pooled[:na]) - statistics.fmean(pooled[na:])
            if abs(d) >= abs(obs) - 1e-12:
                ge += 1
        if (ge + 1) / (n_perm + 1) <= alpha:
            detections += 1
    return PowerResult(n_conversations_per_arm=n_conversations, effect=effect,
                       power=detections / n_sims, alpha=alpha, n_sims=n_sims)


def smallest_n_for_power(target_power: float = 0.8, candidates=(10, 20, 30, 40, 60, 80),
                         **kwargs) -> dict:
    """Return the smallest candidate conversation count reaching ``target_power``."""
    rows = {}
    chosen = None
    for n in candidates:
        r = estimate_power(n_conversations=n, **kwargs)
        rows[n] = round(r.power, 3)
        if chosen is None and r.power >= target_power:
            chosen = n
    return {"target_power": target_power, "power_by_n": rows, "recommended_n": chosen}
