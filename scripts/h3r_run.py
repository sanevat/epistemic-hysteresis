"""H3-R runner: H3-R guard + the frozen H3 runner (no frozen file is modified).

    python scripts/h3r_run.py --slot gpt_astra --prefix results/h3r_gpt_astra_s1 [--execute]
    python scripts/h3r_run.py --slot claude    --prefix results/h3r_claude_s1    [--execute]

1. Refuses to start if any file hashed in results/h3r_manifest.json (H3-R configs,
   all frozen H3 code, the H3-R modules) differs.
2. Delegates to scripts/h3_run.py (which re-checks the frozen H3 manifest and
   binds the frozen run loop) with ``--config configs/h3r_<slot>.json``; the
   authorization id of that config is ``h3r-<slot>``.
Without --execute: dry run. --execute requires explicit authorization of H3-R.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

MANIFEST = "results/h3r_manifest.json"
CONFIG = {"claude": "configs/h3r_claude.json", "gpt_astra": "configs/h3r_gpt_astra.json"}


def h3r_ok() -> list:
    man = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
    return [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items()
            if hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != h]


def main() -> int:
    args = sys.argv[1:]
    if "--slot" not in args or args[args.index("--slot") + 1] not in CONFIG:
        print(__doc__)
        return 2
    slot = args[args.index("--slot") + 1]
    bad = h3r_ok()
    if bad:
        print(f"REFUSED: H3-R files changed since {MANIFEST}: {bad}")
        return 1
    print("H3-R design verified against", MANIFEST)
    import h3_run
    sys.argv = [sys.argv[0], *args, "--config", CONFIG[slot]]
    return h3_run.main()


if __name__ == "__main__":
    sys.exit(main())
