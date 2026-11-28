"""H8 runner"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

CONFIG = {"claude": "configs/h8_claude.json", "gpt_astra": "configs/h8_gpt_astra.json"}


def frozen_ok() -> list:
    man = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
    bad = []
    for p, h in {**man["config_sha256"], **man["code_sha256"]}.items():
        if hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != h:
            bad.append(p)
    return bad


def main() -> int:
    args = sys.argv[1:]
    if "--slot" not in args:
        print(__doc__)
        return 2
    k = args.index("--slot")
    slot = args[k + 1]
    rest = args[:k] + args[k + 2:]
    bad = frozen_ok()
    if bad:
        print(f"REFUSED: frozen H8 files changed since the manifest: {bad}")
        return 1
    print("frozen H8 design verified against results/h8_manifest.json")
    import h6_part1_run
    sys.argv = [sys.argv[0], "--config", CONFIG[slot], *rest]
    return h6_part1_run.main()


if __name__ == "__main__":
    sys.exit(main())
