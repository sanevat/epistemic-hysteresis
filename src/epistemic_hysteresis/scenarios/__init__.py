"""Typed scenarios: schema, C0-C3 protocol builders, hand-verified library."""

from .schema import EventSpec, ScenarioSpec, VariableSpec
from .library import all_scenarios, by_id
from . import conditions

__all__ = ["EventSpec", "ScenarioSpec", "VariableSpec", "all_scenarios", "by_id", "conditions"]
