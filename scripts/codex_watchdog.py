"""Detached Codex watchdog for one runner process (see agents/codex_watchdog.py).

    python scripts/codex_watchdog.py --root-pid <runner pid> --log results/<prefix>_watchdog.jsonl

Defaults: kill after 420 s (frozen adapter timeout 300 s + 120 s grace), poll 5 s,
at most 200 terminated calls, only node.exe / codex.exe descendants of the root.
It never starts a process or re-sends a prompt; it exits when the root exits.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from epistemic_hysteresis.agents.codex_watchdog import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
