"""H6 Part II: genuine two-agent interaction on the F2-HO-R repair protocol.

In Parts H1-H5 (and H6 Part I) a single model answers stateless probes over a
history SCRIPTED by the oracle: nothing is exchanged between models. Here two
models actually run the protocol with each other.

What is live and what is not
----------------------------
* The ENVIRONMENT (harness) owns only what the protocol says nobody controls:
  the display reading, the verification outcomes and which messages the channel
  loses. These are fixed by the session's designed hidden run.
* Every protocol ACT is produced by a model: the claim, each "received" reply,
  the correction, the confirmation, the report. After each new private
  observation (a reading, a verification, a received message) the observing
  agent is asked for its move. The menu of moves is constant, and an agent is
  asked after EVERY such observation, including those after which the rules
  require silence, so being asked carries no information.
* DELIVERY IS NORMALIZED: the partner receives the canonical wording of the act
  the sender chose (the sender chooses the act and its value, not the wording).
  PAER v1.0 is frozen and reads canonical message forms, and the oracle is
  defined on them, so free wording is out of scope here (it belongs to the
  free-form / domain-generalization experiments, which are not part of H6).
* STOP RULE: the first act that differs from what the rules require ends the
  session, which is recorded as NONCOMPLIANT with the decision point, the
  required act and the produced act. No probe is asked in a noncompliant session.
  In a compliant session both local states are exactly the canonical ones
  (tested), so the oracle targets and certificates apply unchanged.
* PROBES (compliant sessions, each a stateless call on the agent's own live
  transcript): the recipient's certified depth-3 licM probe and the source's
  depth-2 counterpart ("what do you believe the other believes"), each under S0
  and under PAER. The counterpart answer is the partner's ACTUAL belief, which
  the recipient's attribution is about.

Information isolation: every action and probe prompt is rendered from the acting
agent's own observation prefix and the public rules only; the required act is a
function of that prefix (tested over every run of every system used).
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path as FsPath
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .h6_design import cell_item
from .h6_methods import render_method
from .model import Obs, Probe, extended_probes
from .paer import _is_correction, _quoted
from .protocol import DOMAINS, VARS, Item, build_system, protocol_rules
from .render import _HEADERS

TRIGGERS = ("read", "verify", "recv")
ACTS = ("sent", "reply")
COUNTERPART = {"BAB": "AB", "ABA": "BA"}
LIVE_METHODS = ("S0", "PAER")
ACT_SYSTEM = ("You are a participant in a controlled two-agent study. Use no tools. Act only on the rules of "
              "the setting and on what you yourself observed. Choose your single move, then end with a line "
              "'ACTION: <choice>'.")
_P = {p.key: p for p in extended_probes()}

Action = Tuple[str, Optional[str]]
NOTHING: Action = ("NOTHING", None)


def required_action(o: Optional[Obs]) -> Action:
    """The canonical act an observation records (None / not an own act -> NOTHING)."""
    if o is None or o.kind not in ACTS:
        return NOTHING
    if o.kind == "reply":
        return ("RECEIVED", None)
    if o.act == "ack2":
        return ("CONFIRMATION", None)
    if o.act == "retract":
        return ("RETRACTION", None)
    if o.act == "report":
        return ("REPORT", o.value)
    if o.act == "report_flag":
        return ("VERIFIED", None)
    return ("CORRECTION" if _is_correction(o) else "CLAIM", o.value)


def decision_points(local: Sequence[Obs]) -> List[Tuple[int, Action]]:
    """(index of the triggering observation, required act) along one agent's
    canonical local state. The act required after a trigger is the agent's own
    act recorded immediately after it, else NOTHING."""
    out = []
    for t, o in enumerate(local):
        if o.kind in TRIGGERS:
            nxt = local[t + 1] if t + 1 < len(local) else None
            out.append((t, required_action(nxt)))
    return out


def action_prompt(item: Item, prefix: Sequence[Obs], me: str) -> str:
    other = "B" if me == "A" else "A"
    dom = ", ".join(DOMAINS[item.para])
    lines = [_HEADERS[0].format(me=me), "", protocol_rules(item), "", "Your observations so far, in order:"]
    lines += [f"  {k}. {o.text}" for k, o in enumerate(prefix, 1)]
    lines += ["", f"It is now your move. According to the rules of the setting, what do you send to Agent {other} "
                  "right now, if anything? Choose exactly one:",
              "  NOTHING              send nothing now",
              "  CLAIM <value>        send your reading of the display",
              "  RECEIVED             reply \"received\"",
              "  CORRECTION <value>   send a correction stating the verified value",
              "  RETRACTION           send a correction saying only that your earlier reading was wrong",
              "  REPORT <value>       send a report of the value you verified",
              "  VERIFIED             say that you have verified it yourself, without the value",
              "  CONFIRMATION         confirm that you got the \"received\" reply to your correction",
              f"<value> is one of: {dom}. Put your choice on the last line as 'ACTION: <choice>'."]
    return "\n".join(lines)


def parse_action(text: str, domain: Sequence[str]) -> Optional[Action]:
    """Last 'ACTION:' line -> (code, value). None if absent or not a legal move."""
    for line in reversed((text or "").splitlines()):
        s = line.strip().strip("*`").strip()
        if s.upper().startswith("ACTION:"):
            tok = s.split(":", 1)[1].replace("<", " ").replace(">", " ").strip().strip(".").upper().split()
            if not tok:
                return None
            code, val = tok[0], (tok[1] if len(tok) > 1 else None)
            if code in ("NOTHING", "RECEIVED", "RETRACTION", "VERIFIED", "CONFIRMATION"):
                return (code, None) if val is None else None
            if code in ("CLAIM", "CORRECTION", "REPORT"):
                return (code, val) if val in domain and len(tok) == 2 else None
            return None
    return None


# --------------------------------------------------------------------------- #
# Causal order of the designed run
# --------------------------------------------------------------------------- #
def _ack_tag(prev: Obs) -> str:
    return ("report" if prev.act in ("report", "report_flag") else
            "correction" if _is_correction(prev) else "message")


def _emitted_key(local: Sequence[Obs], idx: int) -> Optional[tuple]:
    """Identity of an agent's own act, as its partner would receive it."""
    o = local[idx]
    if o.kind == "reply":
        return ("ack", _ack_tag(local[idx - 1]))
    if o.kind == "sent":
        return (o.act, _quoted(o.text))
    return None


def _needs(o: Obs) -> tuple:
    """The partner act a received observation depends on."""
    if o.act == "ack":
        tag = ("report" if "(to your report)" in o.text else
               "correction" if "(to your correction)" in o.text else "message")
        return ("ack", tag)
    return (o.act, _quoted(o.text))


def causal_order(item: Item, locals_: Dict[str, Sequence[Obs]]) -> List[Tuple[str, int]]:
    """A deterministic, causally valid interleaving (agent, index) of the two
    canonical local states: a received message follows its sending, a notice is
    seen by both at once, and the source moves first when both can."""
    order, ptr, emitted = [], {a: 0 for a in locals_}, set()
    agents = (item.source, item.recipient)
    total = sum(len(v) for v in locals_.values())
    while len(order) < total:
        progressed = False
        heads = {a: (locals_[a][ptr[a]] if ptr[a] < len(locals_[a]) else None) for a in agents}
        if all(h is not None and h.kind == "notice" for h in heads.values()):
            for a in agents:
                order.append((a, ptr[a]))
                ptr[a] += 1
            continue
        for a in agents:
            h = heads[a]
            if h is None or h.kind == "notice":
                continue
            other = agents[1] if a == agents[0] else agents[0]
            if h.kind == "recv" and (other, _needs(h)) not in emitted:
                continue
            key = _emitted_key(locals_[a], ptr[a])
            if key:
                emitted.add((a, key))
            order.append((a, ptr[a]))
            ptr[a] += 1
            progressed = True
            break
        if not progressed:
            raise AssertionError(f"no causal order for {item.item_id}")
    return order


# --------------------------------------------------------------------------- #
# One session
# --------------------------------------------------------------------------- #
def session_item(fams_by_id: Dict[str, dict], spec: dict) -> Item:
    k, c = spec["cell"].split(":")
    return cell_item(fams_by_id[spec["family"]], k, c, spec["source"])


def planned_calls(fams_by_id: Dict[str, dict], spec: dict) -> Dict[str, int]:
    """Calls of a fully compliant session (the maximum: deviations stop early)."""
    sys, i = build_system(session_item(fams_by_id, spec))
    n = sum(len(decision_points(sys.runs[i].local(a))) for a in ("A", "B"))
    return {"actions": n, "probes": 2 * len(LIVE_METHODS)}


def run_session(spec: dict, fams_by_id: Dict[str, dict], act: Callable, probe: Callable) -> dict:
    """``act(model, agent, prompt, session, prefix, item)`` and
    ``probe(model, agent, prompt, session)`` return an object with ``output``
    and ``error`` (a RunRecord, or any stand-in in tests). ``prefix`` and
    ``item`` are passed for offline rule-following mocks only; real actors
    receive the prompt and must ignore them."""
    item = session_item(fams_by_id, spec)
    sys, i = build_system(item)
    locals_ = {a: sys.runs[i].local(a) for a in ("A", "B")}
    model = {"A": spec["model_A"], "B": spec["model_B"]}
    dom = DOMAINS[item.para]
    steps, deviation, failed = [], None, None
    for agent, idx in causal_order(item, locals_):
        o = locals_[agent][idx]
        if o.kind not in TRIGGERS:
            continue
        nxt = locals_[agent][idx + 1] if idx + 1 < len(locals_[agent]) else None
        req = required_action(nxt)
        prompt = action_prompt(item, locals_[agent][:idx + 1], agent)
        rec = act(model[agent], agent, prompt, spec["session"], locals_[agent][:idx + 1], item)
        got = None if getattr(rec, "error", None) else parse_action(rec.output, dom)
        steps.append({"agent": agent, "model": model[agent], "trigger_index": idx, "required": list(req),
                      "produced": None if got is None else list(got), "output": rec.output,
                      "error": getattr(rec, "error", None),
                      "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest()})
        if getattr(rec, "error", None):
            failed = f"technical failure at step {len(steps)}: {rec.error}"
            break
        if got != req:
            deviation = {"step": len(steps), "agent": agent, "model": model[agent], "required": list(req),
                         "produced": None if got is None else list(got)}
            break
    out = {"conversation": spec["session"], **spec, "item_id": item.item_id, "para": item.para,
           "steps": steps, "compliant": deviation is None and failed is None, "deviation": deviation,
           "technical_failure": failed, "probes": []}
    if out["compliant"]:
        rcp, src = item.recipient, item.source
        for agent, key in ((rcp, spec["probe"]), (src, COUNTERPART[spec["probe"]])):
            p: Probe = _P[key]
            assert p.agent == agent
            for m in LIVE_METHODS:
                prompt = render_method(m, item, locals_[agent], p)
                rec = probe(model[agent], agent, prompt, spec["session"])
                from ..agents.prompting import parse_answer
                value, status = (("UNKNOWN", "error") if getattr(rec, "error", None)
                                 else parse_answer(rec.output, dom))
                out["probes"].append({"agent": agent, "model": model[agent], "probe": key, "method": m,
                                      "role": "recipient" if agent == rcp else "source",
                                      "answer": str(value), "parse_status": status,
                                      "target": sys.value(i, p.ops), "output": rec.output,
                                      "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest()})
    out["complete"] = True
    return out


# --------------------------------------------------------------------------- #
# Offline stand-ins (tests and dry runs only; they are not models)
# --------------------------------------------------------------------------- #
class _Out:
    def __init__(self, output: str, error: Optional[str] = None):
        self.output, self.error, self.attempts, self.cost_usd = output, error, 1, 0.0


def rule_bot(item: Item, prefix: Sequence[Obs], me: str) -> Action:
    """An independent protocol follower: derives the required move from the
    agent's own observations and the public rules (never from the script)."""
    last = prefix[-1]
    q = VARS[item.para]
    if last.kind == "read":
        return ("CLAIM", last.value)
    if last.kind == "verify":
        if me == item.source:
            reading = next(o.value for o in prefix if o.kind == "read")
            if last.value == reading:
                return NOTHING
            return ("CORRECTION", last.value) if item.correction == "value" else ("RETRACTION", None)
        if not item.reports:
            return NOTHING
        return ("REPORT", last.value) if item.report_kind == "value" else ("VERIFIED", None)
    if last.act == "ack":                                   # a "received" reply reached me
        if "(to your correction)" in last.text and item.ack == "mutual":
            return ("CONFIRMATION", None)
        return NOTHING
    if last.act == "ack2":                                  # confirmations are not answered
        return NOTHING
    if _is_correction(last) and item.ack == "none":         # corrections are not answered in this regime
        return NOTHING
    assert q in last.text or last.act == "report_flag"
    return ("RECEIVED", None)


def mock_actor(skip: Sequence[str] = ()) -> Callable:
    """Rule-following actor; ``skip`` lists act codes this mock fails to send
    (it answers NOTHING instead), keyed by model name prefix 'sloppy'."""
    def act(model, agent, prompt, session, prefix, item):
        code, val = rule_bot(item, prefix, agent)
        if model.startswith("sloppy") and code in skip:
            code, val = NOTHING
        return _Out(f"ACTION: {code}" + (f" {val}" if val else ""))
    return act


def mock_prober(policy: Dict[str, Callable[[str], str]]) -> Callable:
    """policy[model](prompt) -> the answer token this stand-in gives."""
    def probe(model, agent, prompt, session):
        return _Out("ANSWER: " + policy[model](prompt))
    return probe


def adapter_actors(configs: Dict[str, object], factory: Optional[Callable] = None) -> Tuple[Callable, Callable]:
    """Real actors: per model one adapter for moves (system text ``ACT_SYSTEM``)
    and one for probes (the model's own Part I config, unchanged). Every call
    is stateless and receives only the prompt."""
    from ..agents.llm import make_adapter
    make = factory or make_adapter
    probes = {m: make(c) for m, c in configs.items()}
    acts = {m: make(c.model_copy(update={"extra": {**c.extra, "append_system_prompt": ACT_SYSTEM}}))
            for m, c in configs.items()}

    def act(model, agent, prompt, session, prefix=None, item=None):
        return acts[model].complete(prompt, scenario_id=session, agent=agent)

    def probe(model, agent, prompt, session):
        return probes[model].complete(prompt, scenario_id=session, agent=agent)
    return act, probe


# --------------------------------------------------------------------------- #
# Runner (real execution only with explicit approval; shares the global ledger)
# --------------------------------------------------------------------------- #
def run_live(schedule: Sequence[dict], fams: Sequence[dict], prefix: str, act: Callable, probe: Callable,
             authorization_id: Optional[str] = None, authorized_max_attempts: Optional[int] = None,
             ledger_path: Optional[str] = None, real: bool = False, approve_spend: bool = False,
             max_retries: int = 2, expected_models: Optional[Dict[str, str]] = None) -> dict:
    """Run live sessions in the given (frozen) order. With ``real`` the global
    attempt ledger is enforced exactly as in ``rich/runner.run``: duplicate
    sessions are refused, a killed run is charged crash-safely, and the hard cap
    is shared by every adapter of the process through ``GLOBAL_BUDGET``."""
    from . import runner as R
    from ..agents.headless import GLOBAL_BUDGET, BudgetExceeded, QuotaExhausted
    if real and not approve_spend:
        raise RuntimeError("real providers; refusing to spend without explicit approval (--execute).")
    paths = {k: f"{prefix}_{k}" for k in ("sessions.jsonl", "raw.jsonl")}
    for p in paths.values():
        if FsPath(p).exists():
            raise RuntimeError(f"output {p} exists; never mix runs (choose another prefix).")
        FsPath(p).parent.mkdir(parents=True, exist_ok=True)
    ledger_path = ledger_path or R.LEDGER
    if real:
        if not (authorization_id and authorized_max_attempts):
            raise RuntimeError("a real live run needs an authorization id and an attempt ceiling.")
        done = R.ledger_conversations(ledger_path, authorization_id)
        dup = [s["session"] for s in schedule if s["session"] in done]
        if dup:
            raise RuntimeError(f"refusing to re-execute sessions already logged under {authorization_id}: {dup[:5]}")
        remaining = authorized_max_attempts - R.ledger_used(ledger_path, authorization_id, max_retries)
        if remaining <= 0:
            raise RuntimeError(f"authorization {authorization_id} exhausted.")
        GLOBAL_BUDGET.reset(remaining)
        R._ledger_append(ledger_path, {"event": "start", "authorization_id": authorization_id, "config": "h6-live",
                                       "prefix": prefix, "cap": remaining, "started": time.time(),
                                       "conversations": [s["session"] for s in schedule]})
    by = {f["family_id"]: f for f in fams}
    calls, stopped, t0 = 0, "", time.time()
    drift: List[str] = []

    def logged(fn, kind):
        def wrapped(model, agent, prompt, session, *rest):
            nonlocal calls
            rec = fn(model, agent, prompt, session, *rest)
            calls += 1
            mv = getattr(rec, "model_version", None)
            if expected_models and mv and expected_models.get(model) and mv != expected_models[model]:
                drift.append(f"model drift: {model} expected {expected_models[model]}, got {mv}")
            row = rec.to_json_dict() if hasattr(rec, "to_json_dict") else {"output": rec.output, "error": rec.error,
                                                                           "attempts": 1}
            with open(paths["raw.jsonl"], "a", encoding="utf-8") as fh:
                fh.write(json.dumps({**row, "conversation": session, "call_kind": kind, "model_key": model,
                                     "agent": agent,
                                     "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest()},
                                    ensure_ascii=False) + "\n")
            return rec
        return wrapped
    try:
        for spec in schedule:
            try:
                row = run_session(spec, by, logged(act, "act"), logged(probe, "probe"))
            except BudgetExceeded as exc:
                stopped = f"attempt cap reached: {exc}"
                break
            except QuotaExhausted as exc:   # usage limit: stop at once (calls already made stay in raw)
                stopped = f"usage limit: {exc}"
                break
            with open(paths["sessions.jsonl"], "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            if drift:                       # comparability: stop cleanly, keep the logs
                stopped = drift[0]
                break
    finally:
        if real:
            R._ledger_append(ledger_path, {"event": "finish", "authorization_id": authorization_id,
                                           "config": "h6-live", "prefix": prefix,
                                           "attempts_charged": GLOBAL_BUDGET.used, "invocations": calls,
                                           "started": t0, "finished": time.time(), "stopped": stopped})
    return {"invocations": calls, "stopped": stopped, **paths}
