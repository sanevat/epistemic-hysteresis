"""Model specifications and agent-pair generation."""

from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from ..agents.llm import LLMConfig


class PairType(str, Enum):
    HOMOGENEOUS = "homogeneous"      # both agents from the same model family
    HETEROGENEOUS = "heterogeneous"  # agents from different model families


class ModelSpec(BaseModel):
    """One model as an experimental unit.

    ``family`` is the labeled factor (gpt/claude/gemini/qwen/llama/deepseek/mock).
    ``size_params_b`` (billions of parameters) is optional and only meaningful for
    open-weight families where it is known; it drives the scaling analysis.
    ``mock_behavior`` / ``error_rate_by_order`` are used ONLY by the mock backend
    for offline infrastructure testing and are ignored by real providers.
    """

    key: str                              # short unique handle used in the matrix
    family: str                           # labeled factor, NOT an architecture claim
    model_id: str                         # provider model identifier
    provider: str = "mock"                # mock | anthropic | openai | google | ...
    size_label: str = ""                  # e.g. "8B", "70B"
    size_params_b: Optional[float] = None
    # Inference HARNESS, kept distinct from the raw provider API: a CLI harness
    # (Claude Code headless, Codex CLI) may differ from the direct API in system
    # prompt, tools, sampling defaults and billing. Never treated as identical.
    harness: str = "api"                   # api | claude_headless | codex_cli | local
    config: LLMConfig = Field(default_factory=LLMConfig)
    # offline mock behavior (infrastructure testing only):
    mock_behavior: str = "rational"       # rational | naive_first_order | stochastic
    error_rate_by_order: Dict[int, float] = Field(default_factory=dict)
    mock_latency_ms: float = 1.0

    def is_mock(self) -> bool:
        return self.provider in {"mock", "echo"}


class PairingPolicy(BaseModel):
    include_homogeneous: bool = True
    include_heterogeneous: bool = True
    both_role_orders: bool = True            # evaluate A/B and B/A (directional)
    cross_family_only_for_hetero: bool = True  # hetero requires different family


def make_pairs(models: List[ModelSpec], policy: PairingPolicy) -> List[Tuple[ModelSpec, ModelSpec, PairType]]:
    """Generate ordered (model_A, model_B, pair_type) assignments.

    Role order matters (model_A plays scenario role 'A'), so directional effects
    are captured by emitting both orders for heterogeneous pairs when
    ``both_role_orders`` is set. Homogeneous same-model pairs are emitted once.
    """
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
