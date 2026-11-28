"""Epistemic language for the deterministic reference model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence, Tuple, Union


class _Unknown:
    """Singleton sentinel"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return "UNKNOWN"

    def __bool__(self) -> bool:  # pragma: no cover - trivial
        return False


UNKNOWN = _Unknown()

Value = str
BeliefValue = Union[Value, _Unknown]

# An agent identifier.
Agent = str
# A (pre-normalization) agent path.
Path = Tuple[Agent, ...]


@dataclass(frozen=True)
class Variable:
    """A multi-valued scenario fact with a finite, explicit domain."""

    name: str
    domain: Tuple[Value, ...]

    def __post_init__(self) -> None:
        if len(self.domain) < 2:
            raise ValueError(f"variable {self.name!r} needs >= 2 values, got {self.domain}")
        if len(set(self.domain)) != len(self.domain):
            raise ValueError(f"variable {self.name!r} has duplicate domain values: {self.domain}")

    def check_value(self, value: Value) -> None:
        if value not in self.domain:
            raise ValueError(
                f"{value!r} is not in the domain of variable {self.name!r} ({self.domain})"
            )


def boolean(name: str) -> Variable:
    """Convenience constructor for a boolean variable with domain (TRUE, FALSE)."""
    return Variable(name, ("TRUE", "FALSE"))


def normalize_path(path: Sequence[Agent]) -> Path:
    """Collapse consecutive duplicate agents."""
    out: list[Agent] = []
    for agent in path:
        if not out or out[-1] != agent:
            out.append(agent)
    return tuple(out)


def enumerate_paths(agents: Sequence[Agent], max_depth: int) -> list[Path]:
    """All normalized paths over ``agents`` with length ``0 .."""
    if max_depth < 0:
        raise ValueError("max_depth must be >= 0")
    result: list[Path] = [()]
    frontier: list[Path] = [()]
    for _ in range(max_depth):
        nxt: list[Path] = []
        for p in frontier:
            for a in agents:
                if not p or p[-1] != a:
                    extended = p + (a,)
                    nxt.append(extended)
                    result.append(extended)
        frontier = nxt
    return result


class Formula:
    """Base class for epistemic formulas (evaluated to a classical bool)."""

    def depth(self) -> int:
        """Maximal belief-nesting depth of the formula."""
        raise NotImplementedError

    def __str__(self) -> str:  # pragma: no cover - delegated
        raise NotImplementedError


@dataclass(frozen=True)
class Fact(Formula):
    """``var = value`` evaluated at the current path."""

    var: str
    value: Value

    def depth(self) -> int:
        return 0

    def __str__(self) -> str:
        return f"{self.var}={self.value}"


@dataclass(frozen=True)
class Bel(Formula):
    """``Bel_agent(inner)`` -- the agent believes ``inner`` holds."""

    agent: Agent
    inner: Formula

    def depth(self) -> int:
        return 1 + self.inner.depth()

    def __str__(self) -> str:
        return f"B_{self.agent}[{self.inner}]"


@dataclass(frozen=True)
class Not(Formula):
    inner: Formula

    def depth(self) -> int:
        return self.inner.depth()

    def __str__(self) -> str:
        return f"~{self.inner}"


@dataclass(frozen=True)
class And(Formula):
    parts: Tuple[Formula, ...]

    def depth(self) -> int:
        return max((p.depth() for p in self.parts), default=0)

    def __str__(self) -> str:
        return "(" + " & ".join(str(p) for p in self.parts) + ")"


@dataclass(frozen=True)
class Or(Formula):
    parts: Tuple[Formula, ...]

    def depth(self) -> int:
        return max((p.depth() for p in self.parts), default=0)

    def __str__(self) -> str:
        return "(" + " | ".join(str(p) for p in self.parts) + ")"


def believes(agents: Union[Agent, Iterable[Agent]], var: str, value: Value) -> Formula:
    """Build a (possibly nested) belief formula."""
    if isinstance(agents, str):
        agents = [agents]
    agents = list(agents)
    formula: Formula = Fact(var, value)
    for agent in reversed(agents):
        formula = Bel(agent, formula)
    return formula


def parse(text: str) -> Formula:
    """Parse the compact surface syntax into a :class:`Formula`."""
    tokens = _tokenize(text)
    parser = _Parser(tokens, text)
    formula = parser.parse_or()
    parser.expect_end()
    return formula


_SYMBOLS = {"[", "]", "(", ")", "~", "&", "|", "="}


def _tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if c in _SYMBOLS:
            tokens.append(c)
            i += 1
            continue
        # identifier / value run
        j = i
        while j < n and not text[j].isspace() and text[j] not in _SYMBOLS:
            j += 1
        tokens.append(text[i:j])
        i = j
    return tokens


class _Parser:
    def __init__(self, tokens: list[str], source: str) -> None:
        self.tokens = tokens
        self.pos = 0
        self.source = source

    def _peek(self) -> str | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _next(self) -> str:
        tok = self._peek()
        if tok is None:
            raise ValueError(f"unexpected end of input parsing {self.source!r}")
        self.pos += 1
        return tok

    def _eat(self, expected: str) -> None:
        tok = self._next()
        if tok != expected:
            raise ValueError(f"expected {expected!r} but got {tok!r} in {self.source!r}")

    def expect_end(self) -> None:
        if self._peek() is not None:
            raise ValueError(f"trailing tokens {self.tokens[self.pos:]} in {self.source!r}")

    def parse_or(self) -> Formula:
        parts = [self.parse_and()]
        while self._peek() == "|":
            self._next()
            parts.append(self.parse_and())
        return parts[0] if len(parts) == 1 else Or(tuple(parts))

    def parse_and(self) -> Formula:
        parts = [self.parse_unary()]
        while self._peek() == "&":
            self._next()
            parts.append(self.parse_unary())
        return parts[0] if len(parts) == 1 else And(tuple(parts))

    def parse_unary(self) -> Formula:
        if self._peek() == "~":
            self._next()
            return Not(self.parse_unary())
        if self._peek() == "(":
            self._next()
            formula = self.parse_or()
            self._eat(")")
            return formula
        return self.parse_atom()

    def parse_atom(self) -> Formula:
        tok = self._next()
        if tok.startswith("B_") and self._peek() == "[":
            agent = tok[2:]
            if not agent:
                raise ValueError(f"empty agent in belief operator in {self.source!r}")
            self._eat("[")
            inner = self.parse_or()
            self._eat("]")
            return Bel(agent, inner)
        # otherwise a Fact:  var = value
        self._eat("=")
        value = self._next()
        return Fact(tok, value)
