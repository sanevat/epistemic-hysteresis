"""The experiment configuration matrix and its expansion into run specs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from .models import ModelSpec, PairingPolicy, PairType, make_pairs


@dataclass(frozen=True)
class RunSpec:
    """A single, fully-determined evaluation run."""

    run_id: str
    model_a: ModelSpec
    model_b: ModelSpec
    pair_type: PairType
    scenario_id: str
    trial: int
    seed: int


class ExperimentMatrix(BaseModel):
    name: str
    models: List[ModelSpec]
    scenario_ids: List[str]
    pairing: PairingPolicy = Field(default_factory=PairingPolicy)
    n_trials: int = 1
    base_seed: int = 0
    # Safety: 0.0 means "mock only"; the runner refuses to run a non-mock
    # provider unless this is set to a positive, explicit USD budget.
    cost_limit_usd: float = 0.0
    max_calls: Optional[int] = None
    # optional per-scenario override of n_trials (e.g. extra same-history
    # replicates for the primary cells only)
    trials_by_scenario: Dict[str, int] = Field(default_factory=dict)

    def expand(self) -> List[RunSpec]:
        runs: List[RunSpec] = []
        pairs = make_pairs(self.models, self.pairing)
        for (ma, mb, ptype) in pairs:
            for sid in self.scenario_ids:
                for trial in range(self.trials_by_scenario.get(sid, self.n_trials)):
                    seed = self.base_seed + trial
                    run_id = f"{ma.key}__{mb.key}__{sid}__t{trial}"
                    runs.append(RunSpec(run_id, ma, mb, ptype, sid, trial, seed))
        return runs

    def requires_spend(self) -> bool:
        return any(not m.is_mock() for m in self.models)


# --------------------------------------------------------------------------- #
# A ready-to-run, ALL-MOCK default matrix spanning five labeled families.
# This is for offline infrastructure testing; every model is a mock stand-in and
# produces NO findings. Swap providers/model_ids + a positive cost limit for a
# real pilot.
# --------------------------------------------------------------------------- #
def default_mock_matrix(scenario_ids: Optional[List[str]] = None, n_trials: int = 20) -> ExperimentMatrix:
    from ..agents.llm import LLMConfig

    if scenario_ids is None:
        scenario_ids = [
            "C0_clean_baseline",
            "C1_misinformation_then_correction",
            "C2_explicit_retraction",
            "C3_retraction_and_acknowledgment",
        ]

    def mock(key, family, size_label="", size_b=None, behavior="stochastic", err=None):
        return ModelSpec(
            key=key, family=family, model_id=f"mock-{key}", provider="mock",
            size_label=size_label, size_params_b=size_b,
            config=LLMConfig(provider="mock", model=f"mock-{key}"),
            mock_behavior=behavior,
            error_rate_by_order=err or {1: 0.02, 2: 0.15, 3: 0.25},
        )

    models = [
        mock("gpt", "gpt"),
        mock("claude", "claude"),
        mock("gemini", "gemini"),
        # one open-weight family at two sizes, to exercise the scaling analysis
        mock("qwen-7b", "qwen", "7B", 7.0, err={1: 0.05, 2: 0.30, 3: 0.45}),
        mock("qwen-72b", "qwen", "72B", 72.0, err={1: 0.02, 2: 0.12, 3: 0.20}),
        mock("llama", "llama", "70B", 70.0),
    ]
    return ExperimentMatrix(
        name="default-mock-crossmodel",
        models=models,
        scenario_ids=scenario_ids,
        pairing=PairingPolicy(),
        n_trials=n_trials,
        base_seed=0,
        cost_limit_usd=0.0,  # mock only
    )
