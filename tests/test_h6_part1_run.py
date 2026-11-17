"""scripts/h6_part1_run.py: resume point and failure watcher (offline)."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from epistemic_hysteresis.agents.headless import QuotaExhausted
from epistemic_hysteresis.rich import runner

_spec = importlib.util.spec_from_file_location("h6_part1_run", Path(__file__).parents[1] / "scripts" / "h6_part1_run.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def _cfg(tmp_path, n=5):
    c = json.loads(Path("configs/h6_single_claude.json").read_text(encoding="utf-8"))
    c["conversations"] = c["conversations"][:n]
    c["ledger_path"] = str(tmp_path / "ledger.jsonl")
    return runner.RichConfig(**c)


def _log(tmp_path, cfg, ids, prefix="seg1"):
    p = str(tmp_path / prefix)
    Path(cfg.ledger_path).open("a").write(json.dumps({"event": "start", "authorization_id": cfg.authorization_id,
                                                      "prefix": p}) + "\n")
    Path(p + "_sessions.jsonl").write_text("".join(json.dumps({"conversation": i, "complete": True}) + "\n"
                                                   for i in ids))


def test_resume_starts_after_logged_prefix(tmp_path):
    cfg = _cfg(tmp_path)
    assert M.remaining(cfg)[0] == 0
    _log(tmp_path, cfg, [c.conv_id for c in cfg.conversations[:2]])
    start, todo = M.remaining(cfg)
    assert start == 2 and [c.conv_id for c in todo] == [c.conv_id for c in cfg.conversations[2:]]


def test_resume_refuses_a_gap(tmp_path):
    cfg = _cfg(tmp_path)
    _log(tmp_path, cfg, [cfg.conversations[0].conv_id, cfg.conversations[3].conv_id])
    with pytest.raises(RuntimeError):
        M.remaining(cfg)


def test_watcher_stops_on_third_consecutive_failure():
    outs = iter(["exit 1", None, "exit 1", "exit 1", "exit 1"])
    inner = SimpleNamespace(complete=lambda *a, **k: SimpleNamespace(error=next(outs)))
    w = M.Watched(inner, 3)
    for _ in range(4):
        w.complete("p")
    with pytest.raises(QuotaExhausted):
        w.complete("p")
