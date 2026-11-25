"""H8-R runner (reduced exploratory Claude evaluation): frozen-design guard + the H6 Part I runner.

    python scripts/h8r_run.py --prefix results/h8r_claude_s1 [--execute]

It refuses to run if any file recorded in results/h8r_manifest.json (run config,
power file, code) or the H8 manifest itself changed. Execution is
scripts/h6_part1_run.py unchanged: crash-safe ledger (authorization h8r-claude,
cap in the config), resume from the first unlogged conversation, a new prefix per
segment, a 3-failure watcher, and CLI/model drift guards. Without --execute it is
a dry run and no model is called.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

CONFIG = "configs/h8r_claude.json"


def _sha(p: str) -> str:
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def frozen_ok() -> list:
    man = json.loads((ROOT / "results/h8r_manifest.json").read_text(encoding="utf-8"))
    bad = [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if _sha(p) != h]
    if _sha("results/h8_manifest.json") != man["h8_manifest_sha256"]:
        bad.append("results/h8_manifest.json")
    return bad


def main() -> int:
    bad = frozen_ok()
    if bad:
        print(f"REFUSED: frozen H8-R files changed since the manifest: {bad}")
        return 1
    print("frozen H8-R design verified against results/h8r_manifest.json")
    import h6_part1_run
    sys.argv = [sys.argv[0], "--config", CONFIG, *sys.argv[1:]]
    return h6_part1_run.main()


if __name__ == "__main__":
    sys.exit(main())
