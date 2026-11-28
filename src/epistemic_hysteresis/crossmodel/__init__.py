"""Cross-Model Family Evaluation Protocol."""

from .models import ModelSpec, PairType, PairingPolicy, make_pairs
from .matrix import ExperimentMatrix, RunSpec, default_mock_matrix
from .backends import MockBackend, LLMBackend, make_backend
from .runner import BatchRunner, BatchResults, TrialRecord
from .pilot import PilotSummary, plan_pilot, run_pilot
from .budget import BudgetEstimate, estimate_invocations
from .power import estimate_power, smallest_n_for_power, power_grid
from . import stats

__all__ = [
    "ModelSpec", "PairType", "PairingPolicy", "make_pairs",
    "ExperimentMatrix", "RunSpec", "default_mock_matrix",
    "MockBackend", "LLMBackend", "make_backend",
    "BatchRunner", "BatchResults", "TrialRecord",
    "PilotSummary", "plan_pilot", "run_pilot",
    "stats",
]
