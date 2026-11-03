"""Reproducible experiment manifests and exact call accounting.

An :class:`ExperimentManifest` captures everything needed to reproduce a run:
timestamps, git commit, Python/package/CLI versions, the config and its hash,
seeds, and the exact number of model invocations by provider/model. Serialize it
alongside the results JSONL.
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path as FsPath
from typing import Dict, List, Optional


def _git_commit() -> Optional[str]:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or None if out.returncode == 0 else None
    except Exception:
        return None


def _claude_cli_version() -> Optional[str]:
    """Version of the SAME binary the headless adapter executes. The adapter
    resolves ``claude`` with ``shutil.which`` (PATHEXT-aware, e.g. npm's
    claude.CMD); a bare ``subprocess.run(["claude", ...])`` on Windows can hit a
    different install (found before the F2-HO-R pilot: 2.1.29 vs 2.1.317)."""
    import shutil

    try:
        cli = shutil.which("claude") or "claude"
        out = subprocess.run([cli, "--version"], capture_output=True, text=True, timeout=10)
        v = out.stdout.strip()
        return f"{v} [{cli}]" if v else None
    except Exception:
        return None


def _sha256(path: str) -> Optional[str]:
    p = FsPath(path)
    if not p.exists():
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest()


@dataclass
class CallAccount:
    """Exact per-(provider, model) invocation counts and usage."""

    by_model: Dict[str, Dict[str, float]] = field(default_factory=dict)

    def record(self, provider: str, model: str, *, input_tokens: int = 0,
               output_tokens: int = 0, cost_usd: float = 0.0, error: bool = False) -> None:
        key = f"{provider}:{model}"
        d = self.by_model.setdefault(key, {"calls": 0, "input_tokens": 0,
                                           "output_tokens": 0, "cost_usd": 0.0, "errors": 0})
        d["calls"] += 1
        d["input_tokens"] += input_tokens
        d["output_tokens"] += output_tokens
        d["cost_usd"] += cost_usd
        d["errors"] += int(error)

    def total_calls(self) -> int:
        return int(sum(d["calls"] for d in self.by_model.values()))

    @classmethod
    def from_run_records(cls, records) -> "CallAccount":
        acc = cls()
        for r in records:
            acc.record(getattr(r, "provider", "?"), getattr(r, "model", "?"),
                       input_tokens=getattr(r, "input_tokens", 0),
                       output_tokens=getattr(r, "output_tokens", 0),
                       cost_usd=getattr(r, "cost_usd", 0.0), error=bool(getattr(r, "error", None)))
        return acc


@dataclass
class ExperimentManifest:
    config_name: str
    created_at: float = field(default_factory=time.time)
    git_commit: Optional[str] = field(default_factory=_git_commit)
    python_version: str = field(default_factory=lambda: sys.version.split()[0])
    platform: str = field(default_factory=platform.platform)
    package_version: str = ""
    claude_cli_version: Optional[str] = None
    config_path: Optional[str] = None
    config_sha256: Optional[str] = None
    seeds: List[int] = field(default_factory=list)
    accounting: Dict[str, Dict[str, float]] = field(default_factory=dict)
    notes: str = ""

    def to_json_dict(self) -> dict:
        return asdict(self)

    def write(self, path: str) -> None:
        FsPath(path).parent.mkdir(parents=True, exist_ok=True)
        FsPath(path).write_text(json.dumps(self.to_json_dict(), indent=2), encoding="utf-8")


def build_manifest(config_name: str, *, config_path: Optional[str] = None,
                   seeds: Optional[List[int]] = None, account: Optional[CallAccount] = None,
                   include_cli_version: bool = False, notes: str = "") -> ExperimentManifest:
    from .. import __version__

    return ExperimentManifest(
        config_name=config_name,
        package_version=__version__,
        claude_cli_version=_claude_cli_version() if include_cli_version else None,
        config_path=config_path,
        config_sha256=_sha256(config_path) if config_path else None,
        seeds=seeds or [],
        accounting=(account.by_model if account else {}),
        notes=notes,
    )
