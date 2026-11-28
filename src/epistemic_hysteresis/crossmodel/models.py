"""Model specifications and agent-pair generation."""

from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from ..agents.llm import LLMConfig


class PairType(str, Enum):
    HOMOGENEOUS = "homogeneous"
    HETEROGENEOUS = "heterogeneous"


class ModelSpec(BaseModel):
    """One model as an experimental unit."""

    key: str
    family: str
    model_id: str                         # provider model identifier
    provider: str = "mock"
    size_label: str = ""                  # e.g. "8B", "70B"
    size_params_b: Optional[float] = None
    harness: str = "api"
    config: LLMConfig = Field(default_factory=LLMConfig)
    # offline mock behavior (infrastructure testing only):
    mock_behavior: str = "rational"
    error_rate_by_order: Dict[int, float] = Field(default_factory=dict)
    mock_latency_ms: float = 1.0

    def is_mock(self) -> bool:
        return self.provider in {"mock", "echo"}


class PairingPolicy(BaseModel):
    include_homogeneous: bool = True
    include_heterogeneous: bool = True
    both_role_orders: bool = True
    cross_family_only_for_hetero: bool = True  # hetero requires different family


def make_pairs(models: List[ModelSpec], policy: PairingPolicy) -> List[Tuple[ModelSpec, ModelSpec, PairType]]:
    """Generate ordered (model_A, model_B, pair_type) assignments."""
    pairs: List[Tuple[ModelSpec, ModelSpec, PairType]] = []

    if policy.include_homogeneous:
        for m in models:
            pairs.append((m, m, PairType.HOMOGENEOUS))

    if policy.include_heterogeneous:
        n = len(models)
        for i in range(n):
            for j in range(i + 1, n):
                mi, mj = models[i], models[j]
                if policy.cross_family_only_for_hetero and mi.family == mj.family:
                    continue
                pairs.append((mi, mj, PairType.HETEROGENEOUS))
                if policy.both_role_orders:
                    pairs.append((mj, mi, PairType.HETEROGENEOUS))
    return pairs
