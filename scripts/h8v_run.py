"""H8-V runner"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

CONFIG = "configs/h8v_claude.json"


def _sha(p: str) -> str:
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def frozen_ok() -> list:
    man = json.loads((ROOT / "results/h8v_manifest.json").read_text(encoding="utf-8"))
    bad = [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if _sha(p) != h]
    for p, k in (("results/h8_manifest.json", "h8_manifest_sha256"), ("results/h8r_manifest.json", "h8r_manifest_sha256")):
        if _sha(p) != man[k]:
            bad.append(p)
    return bad


def main() -> int:
    bad = frozen_ok()
    if bad:
        print(f"REFUSED: frozen H8-V files changed since the manifest: {bad}")
        return 1
    print("frozen H8-V design verified against results/h8v_manifest.json")
    from epistemic_hysteresis.rich import h8v_runner
    h8v_runner.install(str(ROOT / "configs/h8v_families.json"))
    import h6_part1_run
    sys.argv = [sys.argv[0], "--config", CONFIG, *sys.argv[1:]]
    return h6_part1_run.main()


if __name__ == "__main__":
    sys.exit(main())
