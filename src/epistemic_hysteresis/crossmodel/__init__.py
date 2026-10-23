"""Cross-Model Family Evaluation Protocol.

Systematic experiments across independent LLM model families (GPT, Claude,
Gemini, Qwen, Llama/DeepSeek, ...), with homogeneous and heterogeneous agent
pairs, both role assignments, repeated trials, uncertainty estimation, cost
tracking, and reproducibility metadata.

IMPORTANT FRAMING (do not drop): provider / model-family diversity is an
*experimental factor*. Different API providers do **not** necessarily correspond
to independent model architectures (shared base models, distillation, and
training-data overlap are possible). We therefore never treat "different
provider" as "independent architecture"; it is a labeled factor whose effect is
measured, not assumed.

Build-and-test order (enforced by the design): the whole pipeline runs with
deterministic MOCK backends and no credentials. Real API runs require an
explicit positive ``cost_limit_usd`` and available keys; with a zero cost limit
the runner refuses to execute any non-mock provider.
"""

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
