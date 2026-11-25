"""H3 runner: frozen-design guard + the H6 Part I runner (resume, 3-failure watcher).

    python scripts/h3_run.py --slot claude    --prefix results/h3_claude_s1    [--execute]
    python scripts/h3_run.py --slot gpt_astra --prefix results/h3_gpt_astra_s1 [--execute]
    python scripts/h3_run.py --slot mock      --prefix <scratch>/h3_mock       [--execute]   # offline

1. Refuses to start if any frozen H3 config or code file differs from the sha256
   recorded in results/h3_manifest.json.
2. Binds the frozen, unchanged run loop (``rich/runner.run`` through
   ``scripts/h6_part1_run.py``: crash-safe attempt ledger, resume from the first
   unlogged conversation, CLI and model drift guards) to the H3 protocol, IN THIS
   PROCESS ONLY: item resolution, the system builder, prompt rendering, the
   answer domain and the logged baselines come from ``rich/h3_*``. No frozen
   module file is modified.
Without --execute: dry run, no model is called. --execute for a real model is
allowed only after explicit authorization of the H3 stage.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

CONFIG = {"claude": "configs/h3_claude.json", "gpt_astra": "configs/h3_gpt_astra.json"}
MANIFEST = "results/h3_manifest.json"


def frozen_ok() -> list:
    man = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
    bad = []
    for p, h in {**man["config_sha256"], **man["code_sha256"]}.items():
        if hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != h:
            bad.append(p)
    return bad


def bind_h3(families_path: str = "configs/h3_families.json") -> None:
    """Point the frozen run loop at the H3 protocol (process-local)."""
    from epistemic_hysteresis.rich import h3_design as D
    from epistemic_hysteresis.rich import h3_protocol as H
    from epistemic_hysteresis.rich import runner

    def resolve(name, layout, source, para):
        return D.resolve_item(name, layout, source, para, families_path)

    def render(self, item, local, probe):
        return H.render_method(self.method or "S0", item, local, probe)

    runner.resolve_item = resolve
    runner.build_system = H.build_system
    runner.all_answers = D.baseline_answers
    runner.DOMAINS = H.DOMAINS
    runner.item_wrong = lambda item: H.WRONG[item.para]
    runner.item_distractor = lambda item: next(v for v in H.DOMAINS[item.para]
                                               if v not in (H.TRUTH[item.para], H.WRONG[item.para]))
    runner.Conversation.render = render


def mock_config(path_out: str) -> str:
    """The frozen Claude config with the mock provider (oracle policy): an offline end-to-end check."""
    cfg = json.loads((ROOT / CONFIG["claude"]).read_text(encoding="utf-8"))
    cfg.update({"name": "h3-mock", "model": {"provider": "mock", "model": "mock"}, "expected_model": None,
                "expected_cli_version": None, "authorization_id": None, "authorized_max_attempts": None,
                "cost_limit_usd": 0.0})
    Path(path_out).write_text(json.dumps(cfg), encoding="utf-8")
    return path_out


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
        print(f"REFUSED: frozen H3 files changed since the manifest: {bad}")
        return 1
    print("frozen H3 design verified against", MANIFEST)
    bind_h3()
    if slot == "mock":
        from epistemic_hysteresis.rich import runner
        p = rest[rest.index("--prefix") + 1]
        cfg = runner.load(mock_config(p + "_config.json"))
        if "--execute" not in rest:
            print(json.dumps({k: v for k, v in runner.plan(cfg).items() if k != "order"}, indent=1))
            return 0
        print(json.dumps(runner.run(cfg, p), indent=1))
        return 0
    import h6_part1_run
    sys.argv = [sys.argv[0], "--config", CONFIG[slot], *rest]
    return h6_part1_run.main()


if __name__ == "__main__":
    sys.exit(main())
