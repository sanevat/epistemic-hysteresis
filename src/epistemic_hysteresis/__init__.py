"""Epistemic Hysteresis in Language Model Agents -- research framework.

A reproducible research instrument for studying higher-order belief dynamics,
misinformation retraction/correction, and epistemic recovery in two interacting
LLM agents, grounded in a deterministic symbolic reference model.

Package layout:
    formal/     deterministic reference model (language, events, belief state,
                transitions, symbolic oracle, provenance / repair interface)
    scenarios/  typed scenario schema, C0-C3 protocols, hand-verified library
    agents/     agent interface + deterministic mock (Phase 2)
    eval/       evaluation metrics (Phase 3+)
"""

__version__ = "0.1.0"
