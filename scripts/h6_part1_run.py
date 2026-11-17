"""H6 Part I (single-model) runner with automatic resume and a failure watcher.

Usage:
  python scripts/h6_part1_run.py --config configs/h6_single_claude.json --prefix results/h6_single_claude_s1 [--execute]
  python scripts/h6_part1_run.py --config configs/h6_smoke_claude.json --prefix results/h6_smoke_claude [--execute]

* No change to prompts, schedule, PAER, parser or scoring: this only drives
  ``rich.runner.run`` on a frozen run config.
* Resume: conversations already logged under the config's authorization id
  (complete or partial) are never re-run. The run continues the frozen order
  from the first conversation not in the ledger, as the pre-registration fixes;
  the remaining attempt budget comes from the crash-safe ledger. Each segment
  needs a NEW prefix (the runner refuses to mix files).
* Watcher: 3 consecutive technical failures stop the run (the Claude usage limit
  shows only as ``exit 1``). The third failing conversation is left unlogged and
  runs on resume; the earlier failures stay logged and excluded (missing-data
  rule). A recognised usage limit (Codex) stops at once.
Without --execute it only prints the plan. No model is called.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from epistemic_hysteresis.agents.headless import QuotaExhausted
from epistemic_hysteresis.agents.llm import make_adapter
from epistemic_hysteresis.eval.manifest import CallAccount, build_manifest
from epistemic_hysteresis.rich import runner


class Watched:
    """Adapter wrapper: N consecutive technical failures -> QuotaExhausted."""

    def __init__(self, inner, limit: int):
        self.inner, self.limit, self.streak = inner, limit, 0

    def complete(self, *args, **kw):
        rec = self.inner.complete(*args, **kw)
        self.streak = self.streak + 1 if rec.error else 0
        if self.streak >= self.limit:
            raise QuotaExhausted(f"{self.streak} consecutive technical failures (watcher): {rec.error}")
        return rec

    def __getattr__(self, name):
        return getattr(self.inner, name)


def remaining(cfg: runner.RichConfig) -> tuple[int, list]:
    """Index of the first conversation not in the ledger, and the frozen suffix from there."""
    done = runner.ledger_conversations(cfg.ledger_path, cfg.authorization_id)
    ids = [c.conv_id for c in cfg.conversations]
    start = next((k for k, cid in enumerate(ids) if cid not in done), len(ids))
    later = [cid for cid in ids[start:] if cid in done]
    if later:
        raise RuntimeError(f"ledger is not a prefix of the frozen order: {later[:3]} ... already logged")
    return start, cfg.conversations[start:]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--max-consecutive-failures", type=int, default=3)
    a = ap.parse_args()

    cfg = runner.load(a.config)
    start, todo = remaining(cfg)
    used = runner.ledger_used(cfg.ledger_path, cfg.authorization_id, cfg.model.max_retries)
    left = cfg.authorized_max_attempts - used
    print(f"{cfg.name}: model {cfg.model.model} (expected {cfg.expected_model}, CLI {cfg.expected_cli_version})")
    print(f"authorization {cfg.authorization_id}: cap {cfg.authorized_max_attempts}, charged {used}, left {left}")
    print(f"frozen order: {len(cfg.conversations)} conversations; resume at index {start}; {len(todo)} to run")
    if not todo:
        print("nothing left to run.")
        return 0
    print(f"first: {todo[0].conv_id}")
    if not a.execute:
        print("DRY-RUN: no calls made. Re-run with --execute.")
        return 0

    run_cfg = cfg.model_copy(update={"conversations": todo})
    res = runner.run(run_cfg, a.prefix, approve_spend=True,
                     adapter_factory=lambda m: Watched(make_adapter(m), a.max_consecutive_failures))
    raw = [json.loads(l) for l in Path(res["raw.jsonl"]).read_text(encoding="utf-8").splitlines() if l]
    acct = CallAccount()
    for r in raw:
        acct.record(r["provider"], r["model"], input_tokens=r["input_tokens"], output_tokens=r["output_tokens"],
                    cost_usd=r["cost_usd"], error=bool(r["error"]))
    build_manifest(cfg.name, config_path=a.config, account=acct, include_cli_version=True,
                   seeds=sorted({c.replicate for c in todo}),
                   notes=f"H6 Part I segment from frozen index {start}: {res}").write(f"{a.prefix}_manifest.json")
    print(json.dumps({k: v for k, v in res.items()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
