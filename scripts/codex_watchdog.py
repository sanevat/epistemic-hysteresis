"""Detached Codex watchdog for one runner process (see agents/codex_watchdog.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from epistemic_hysteresis.agents.codex_watchdog import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
