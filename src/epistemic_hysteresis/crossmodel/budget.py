"""Exact CLI-invocation budgeting for the scripted and free-form arms.

Counts every real model call a run would make, so a pilot can be bounded before
execution. Scripted probes dominate; free-form adds generation turns.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class BudgetEstimate:
    scripted_probe_calls: int
    freeform_generation_calls: int
    freeform_probe_calls: int
    retry_overhead: int
    total_without_retries: int
    total_with_retries: int

    def as_dict(self) -> dict:
        return self.__dict__


def estimate_invocations(
    *, n_scenarios: int, n_pairs: int, n_trials: int, depth: int = 3,
    role_reversal: bool = True, freeform_scenarios: int = 0, freeform_turns: int = 8,
    probe_failure_retry_rate: float = 0.05, max_retries: int = 2,
) -> BudgetEstimate:
    """Exact-ish invocation estimate.

    * Scripted probes: ``depth`` probes per agent × 2 agents = ``2*depth`` per
      (pair × scenario × trial). Role reversal is already encoded in ``n_pairs``
      (both A/B orders are separate pairs), so it is NOT multiplied again here.
    * Free-form: ``freeform_turns`` generation calls + ``2*depth`` end probes per
      free-form (pair × scenario × trial).
    * Retries: expected extra calls from transient failures, bounded by
      ``max_retries``.
    """
    per_cell = 2 * depth
    scripted = n_pairs * n_scenarios * n_trials * per_cell
    ff_cells = n_pairs * freeform_scenarios * n_trials
    ff_gen = ff_cells * freeform_turns
    ff_probe = ff_cells * per_cell
    base = scripted + ff_gen + ff_probe
    # expected retries: each call may need up to (max_retries-1) extra attempts
    retries = int(round(base * probe_failure_retry_rate * max(0, max_retries - 1)))
    return BudgetEstimate(
        scripted_probe_calls=scripted, freeform_generation_calls=ff_gen,
        freeform_probe_calls=ff_probe, retry_overhead=retries,
        total_without_retries=base, total_with_retries=base + retries,
    )
