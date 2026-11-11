"""H6 (cross-model generalization): families, certification, isolation, schedules,
HTTP adapters and accounting, the live two-agent engine, analysis, power.
Everything is offline: no test opens a socket or starts a model process."""

import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

from epistemic_hysteresis.agents.headless import BudgetExceeded, InvocationBudget
from epistemic_hysteresis.agents.http_api import GeminiHTTP, OpenAIChatHTTP
from epistemic_hysteresis.agents.llm import LLMConfig
from epistemic_hysteresis.rich import h6_design as D
from epistemic_hysteresis.rich import h6_prepare as PREP
from epistemic_hysteresis.rich import live as L
from epistemic_hysteresis.rich import paer, runner
from epistemic_hysteresis.rich.h6_methods import EXTRA, HINT, METHODS, render_method
from epistemic_hysteresis.rich.model import extended_probes
from epistemic_hysteresis.rich.protocol import DOMAINS, TRUTH, VARS, WRONG, build_system, protocol_rules
from epistemic_hysteresis.rich.render import render_prompt
from epistemic_hysteresis.rich.selection import certifiable

FAMS = D.load_families()
BY = {f["family_id"]: f for f in FAMS}
MAN = json.load(open("results/h6_manifest.json", encoding="utf-8"))
SCHED = json.load(open(PREP.SCHEDULE, encoding="utf-8"))
MODELS = json.load(open(PREP.MODELS, encoding="utf-8"))
P = {p.key: p for p in extended_probes()}


@pytest.fixture(autouse=True)
def _restore_global_budget():
    """Runs with a ledger set the process-wide attempt cap; leave it unlimited for other test modules."""
    from epistemic_hysteresis.agents.headless import GLOBAL_BUDGET
    yield
    GLOBAL_BUDGET.reset(None)


def _prompt(method, f, k, c, role, key):
    it = D.cell_item(f, k, c, role)
    s, i = build_system(it)
    return render_method(method, it, s.runs[i].local(P[key].agent), P[key])


# --------------------------------------------------------------------------- #
# Families: new, certified, frozen
# --------------------------------------------------------------------------- #
def test_families_are_a_deterministic_function_of_the_seed():
    assert D.generate() == FAMS            # the frozen file is exactly the stated procedure (re-certifies everything)


def test_family_blocks_surfaces_and_balance():
    assert len(FAMS) == 24 and len({f["family_id"] for f in FAMS}) == 24
    assert Counter(f["block"] for f in FAMS) == {"new_surface": 18, "new_structure": 6}
    assert Counter((f["paraphrase"], f["layout"]) for f in FAMS) == {(p, l): 3 for p in D.PARAS for l in D.LAYOUTS}
    assert len({f["structure"] for f in FAMS}) == 24          # every formal structure is used exactly once
    for f in FAMS:
        for r in "AB":
            assert len(f["allocation"][r]["licM"]) == 1
            assert bool(f["allocation"][r]["licD"]) == bool(f["allocation"][r]["invR"]) == (f["block"] == "new_surface")


def test_families_are_unseen():
    h4 = {f["family_id"] for f in json.load(open("configs/h3_h4_items.json", encoding="utf-8"))["families"]}
    for f in FAMS:
        assert (f["structure"] in h4) == (f["block"] == "new_surface")     # 6 structures never used before
    # no H6 surface (vocabulary or layout) appears in any H4/H5 run config
    for path in ("configs/h3_h4_claude_headless.json", "configs/h5_dev_claude_headless.json",
                 "configs/h5_test_claude_headless.json"):
        cfg = json.load(open(path, encoding="utf-8"))
        assert {c["para"] for c in cfg["conversations"]} <= {"t0", "t2"}
        assert {c["layout"] for c in cfg["conversations"]} == {"a"}
    # no H6 prompt is byte-identical to any H4/H5 prompt
    assert MAN["prompts_identical_to_h4_h5"] == 0 and not PREP._earlier_hashes() & {x["sha256"] for x in MAN["prompts"]}


def test_new_vocabularies_are_disjoint_and_parse_safe():
    old = set(DOMAINS["t0"]) | set(DOMAINS["t2"])
    new = [v for p in D.PARAS for v in DOMAINS[p]]
    assert len(set(new)) == 12 and not set(new) & old
    assert len({VARS[p] for p in ("t0", "t2") + D.PARAS}) == 6
    for p in D.PARAS:
        assert TRUTH[p] in DOMAINS[p] and WRONG[p] in DOMAINS[p] and TRUTH[p] != WRONG[p]
    # truth / misreading POSITIONS in the option list vary (no positional shortcut)
    assert len({(DOMAINS[p].index(TRUTH[p]), DOMAINS[p].index(WRONG[p])) for p in D.PARAS}) == 4
    # no value token occurs inside the fixed wording (the fallback parser scans for tokens)
    f = FAMS[0]
    fixed = " ".join([paer.REMINDER, paer.CHECKLIST, paer.HISTORIES, paer.NESTED, paer.SELF_BOOKKEEPING, HINT,
                      PREP.SYSTEM, protocol_rules(D.cell_item(f, "value", "Mp")).split("\n", 1)[1]]).upper()
    assert not [v for v in new + ["UNKNOWN"] if v in fixed and v != "UNKNOWN"]


def test_every_h6_slot_is_depth_certified_with_the_designed_targets():
    assert MAN["preflight_all_ok"] and MAN["certificates_verified"] and MAN["isolation_leaks"] == 0
    assert set(MAN["certificates"]) <= {"CERTIFIED", "CERTIFIED_SURFACE_MATCHED"}
    assert MAN["unique_prompts"] == len(MAN["prompts"]) == 1152
    for f in FAMS:
        for r in "AB":
            key = f["allocation"][r]["licM"][0]
            assert P[key].depth == 3
            for c, want in (("Mp", TRUTH[f["paraphrase"]]), ("Mm", "UNKNOWN"), ("Me", "UNKNOWN")):
                it = D.cell_item(f, "value", c, r)
                s, i = build_system(it)
                assert s.value(i, P[key].ops) == want and certifiable(it, s, i, P[key])
    # no shallow strategy carries the principal contrast; the oracle does
    sh = MAN["shallow_baseline_J_M"]
    assert sh["epistemic_oracle"] == 1.0 and all(v == 0.0 for b, v in sh.items() if b != "epistemic_oracle")


def test_item_resolution_is_bound_to_the_frozen_surface():
    f = FAMS[0]
    name = D.cell_name(f["family_id"], "value", "Mp")
    it = runner.resolve_item(name, f["layout"], "A", f["paraphrase"])
    assert it == D.cell_item(f, "value", "Mp", "A")
    with pytest.raises(KeyError):
        runner.resolve_item(name, "a", "A", "t0")


# --------------------------------------------------------------------------- #
# Methods: PAER frozen, E constant, information isolation
# --------------------------------------------------------------------------- #
def test_paer_is_frozen_and_h5_methods_are_delegated_unchanged():
    src = Path(paer.__file__).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(src).hexdigest() == MAN["paer_source_sha256"] and paer.PAER_VERSION == "1.0"
    assert METHODS == paer.METHODS + ("E",) and hashlib.sha256(HINT.encode()).hexdigest() == MAN["baseline_E_text_sha256"]
    f = FAMS[2]
    for k, c in (("value", "Mp"), ("value", "Mm"), ("value", "Dm"), ("retract", "N")):
        it = D.cell_item(f, k, c, "A")
        s, i = build_system(it)
        for key in ("AB", "BAB"):
            loc = s.runs[i].local(P[key].agent)
            assert render_method("S0", it, loc, P[key]) == render_prompt(it, loc, P[key])
            for m in paer.METHODS:
                assert render_method(m, it, loc, P[key]) == paer.render_method(m, it, loc, P[key])
            e = render_method("E", it, loc, P[key])
            assert e.replace("\n\n" + HINT, "") == render_prompt(it, loc, P[key])
    assert "ledger" not in HINT.lower() and "M1." not in HINT


def test_h6_prompts_depend_only_on_the_agents_information(monkeypatch):
    """For every run in the asked agent's information cell, the item rebuilt with
    THAT run as the actual run renders the same prompt, for every method."""
    import epistemic_hysteresis.rich.h6_methods as hm
    code = open(hm.__file__, encoding="utf-8").read().split('"""', 2)[2]
    assert all(t not in code for t in ("build_system", ".hidden", ".actual", ".runs[", "sys.value"))
    for f in (FAMS[0], FAMS[2], FAMS[5]):
        for k, c in (("value", "Mp"), ("value", "Mm")):
            for role in "AB":
                it = D.cell_item(f, k, c, role)
                s, i = build_system(it)
                key = f["allocation"][role]["licM"][0]
                me = P[key].agent
                ref = {m: render_method(m, it, s.runs[i].local(me), P[key]) for m in METHODS}
                for j in s.cell(me, i):
                    alt = it.with_(actual=s.runs[j].hidden)
                    s2, j2 = build_system(alt)
                    assert s2.runs[j2].local(me) == s.runs[i].local(me)
                    for m in METHODS:
                        assert render_method(m, alt, s2.runs[j2].local(me), P[key]) == ref[m]


# --------------------------------------------------------------------------- #
# Part I schedule, slots, configs
# --------------------------------------------------------------------------- #
def test_schedule_is_frozen_balanced_and_identical_for_every_model():
    assert D.schedule_single(FAMS, SCHED["R_M"], SCHED["R_o"]) == SCHED["conversations"]
    b = D.budget_single(SCHED["conversations"])
    assert b["invocations"] == 3456 == 18 * (4 * 32 + 2 * 16) + 6 * 6 * 16
    assert b["invocations_by_method"] == {"S0": 672, "U": 672, "C": 672, "PAER": 672, "E": 384, "A1": 384}
    feas = json.load(open(PREP.SCHEDULE_FEAS, encoding="utf-8"))
    assert D.budget_single(feas["conversations"])["invocations"] == 1728
    convs = [runner.Conversation(**c) for c in SCHED["conversations"]]
    assert len({c.conv_id for c in convs}) == len(convs)
    q = len(convs) // 4                                   # methods are interleaved, not blocked in time
    for k in range(4):
        assert {c.method for c in convs[k * q:(k + 1) * q]} == {"S0", "U", "C", "PAER", "E", "A1"}
    # per family, every method is asked exactly the same slots and replicates as S0 on the licM cells
    for f in FAMS:
        cells = {m: sorted((c.item, c.source, c.replicate) for c in convs
                           if c.item.startswith(f["family_id"] + "__") and c.method == m and "|licM|" in c.arm)
                 for m in ("S0", "U", "C", "PAER", "E", "A1")}
        assert len(cells["S0"]) == 16 and all(v == cells["S0"] for v in cells.values())
    assert MAN["config_sha256"][PREP.SCHEDULE] == hashlib.sha256(Path(PREP.SCHEDULE).read_bytes()).hexdigest()
    assert MAN["config_sha256"][PREP.FAMILIES] == hashlib.sha256(Path(PREP.FAMILIES).read_bytes()).hexdigest()


def test_unpinned_slots_cannot_be_run_and_pinned_slots_are_matched():
    for slot in ("gpt", "gemini", "open"):
        assert MODELS["slots"][slot]["model"] is None and MODELS["slots"][slot]["price_per_mtok"] is None
        with pytest.raises(ValueError):
            PREP.model_config(slot, MODELS, SCHED)
    claude = runner.RichConfig.model_validate(PREP.model_config("claude", MODELS, SCHED))
    h5 = runner.load("configs/h5_test_claude_headless.json")
    assert claude.model.model_dump() == h5.model.model_dump()          # the anchor runs exactly as in H5
    assert (claude.expected_model, claude.expected_cli_version) == (h5.expected_model, h5.expected_cli_version)
    assert runner.plan(claude)["planned_invocations"] == 3456 and claude.authorized_max_attempts == 3801
    pinned = json.loads(json.dumps(MODELS))
    pinned["slots"]["gpt"].update(model="vendor-model-x", expected_model="vendor-model-x-2026", cost_limit_usd=50,
                                  price_per_mtok=[1.0, 2.0])
    gpt = runner.RichConfig.model_validate(PREP.model_config("gpt", pinned, SCHED))
    assert [c.conv_id for c in gpt.conversations] == [c.conv_id for c in claude.conversations]   # same order
    assert gpt.model.extra["append_system_prompt"] == claude.model.extra["append_system_prompt"] == PREP.SYSTEM
    assert gpt.authorization_id == "h6-single-gpt" != claude.authorization_id and gpt.cost_limit_usd == 50


# --------------------------------------------------------------------------- #
# HTTP adapters: parsing, accounting, secrecy
# --------------------------------------------------------------------------- #
OPENAI_OK = json.dumps({"model": "vendor-model-x-2026", "choices": [{"message": {"content": "why\nANSWER: UNKNOWN"},
                                                                    "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": 600, "completion_tokens": 1500,
                                  "completion_tokens_details": {"reasoning_tokens": 1400}}})
GEMINI_OK = json.dumps({"modelVersion": "g-model-y-001",
                        "candidates": [{"content": {"parts": [{"text": "hidden", "thought": True},
                                                              {"text": "ANSWER: DELTA"}]}, "finishReason": "STOP"}],
                        "usageMetadata": {"promptTokenCount": 700, "candidatesTokenCount": 20,
                                          "thoughtsTokenCount": 980}})


def _adapter(cls, script, monkeypatch, **extra):
    monkeypatch.setenv("H6_TEST_KEY", "sk-secretsecretsecret123")
    cfg = LLMConfig(provider="openai_http", model="vendor-model-x", api_key_env="H6_TEST_KEY", max_retries=3,
                    max_tokens=8192, base_url="https://example.invalid/v1",
                    extra={"price_per_mtok": [5.0, 30.0], "append_system_prompt": "SYS", "backoff_scale": 0, **extra})
    a = cls(cfg, budget=InvocationBudget(limit=5))
    calls = []

    def post(url, headers, body):
        calls.append((url, headers, body))
        r = script[min(len(calls), len(script)) - 1]
        if isinstance(r, Exception):
            raise r
        return r
    a._post = post
    return a, calls


def test_openai_adapter_parses_charges_and_keeps_the_key_out_of_records(monkeypatch):
    a, calls = _adapter(OpenAIChatHTTP, [(200, OPENAI_OK)], monkeypatch)
    r = a.complete("PROMPT", scenario_id="c1", agent="A")
    url, headers, body = calls[0]
    assert url == "https://example.invalid/v1/chat/completions" and headers["Authorization"].endswith("secret123")
    assert body["messages"] == [{"role": "system", "content": "SYS"}, {"role": "user", "content": "PROMPT"}]
    assert body["max_completion_tokens"] == 8192 and "temperature" not in body      # no sampling override
    assert (r.output, r.model_version, r.input_tokens, r.output_tokens) == ("why\nANSWER: UNKNOWN",
                                                                             "vendor-model-x-2026", 600, 1500)
    assert r.cost_usd == pytest.approx((600 * 5 + 1500 * 30) / 1e6) and r.error is None and a.budget.used == 1
    assert "secret" not in json.dumps(r.to_json_dict())


def test_gemini_adapter_parses_and_bills_thinking_tokens(monkeypatch):
    a, calls = _adapter(GeminiHTTP, [(200, GEMINI_OK)], monkeypatch)
    r = a.complete("PROMPT", scenario_id="c1", agent="A")
    url, headers, body = calls[0]
    assert url.endswith("/models/vendor-model-x:generateContent") and headers["x-goog-api-key"].startswith("sk-")
    assert body["systemInstruction"]["parts"][0]["text"] == "SYS" and body["contents"][0]["parts"][0]["text"] == "PROMPT"
    assert (r.output, r.model_version, r.input_tokens, r.output_tokens) == ("ANSWER: DELTA", "g-model-y-001", 700, 1000)


def test_http_retries_are_charged_and_bounded(monkeypatch):
    a, calls = _adapter(OpenAIChatHTTP, [(500, "boom"), (429, "rate limit"), (200, OPENAI_OK)], monkeypatch)
    r = a.complete("P", scenario_id="c", agent="A")
    assert r.attempts == 3 and a.budget.used == 3 and r.error is None          # every attempt is charged
    a, calls = _adapter(OpenAIChatHTTP, [(401, "bad key sk-secretsecretsecret123")], monkeypatch)
    r = a.complete("P", scenario_id="c", agent="A")
    assert len(calls) == 1 and r.parse_status == "error" and "secret123" not in r.error    # not retried, scrubbed
    a, calls = _adapter(OpenAIChatHTTP, [TimeoutError("t")], monkeypatch)
    r = a.complete("P", scenario_id="c", agent="A")
    assert r.attempts == 3 and r.error and a.budget.used == 3
    a.budget.limit = 3
    with pytest.raises(BudgetExceeded):
        a.complete("P", scenario_id="c", agent="A")
    assert len(calls) == 3                                                      # nothing sent past the cap


def test_http_refuses_without_key_or_price(monkeypatch):
    a, calls = _adapter(OpenAIChatHTTP, [(200, OPENAI_OK)], monkeypatch)
    monkeypatch.delenv("H6_TEST_KEY")
    assert "missing credential" in a.complete("P", scenario_id="c", agent="A").error
    a, calls2 = _adapter(OpenAIChatHTTP, [(200, OPENAI_OK)], monkeypatch)
    a.price = None
    assert "price" in a.complete("P", scenario_id="c", agent="A").error
    assert not calls and not calls2 and a.budget.used == 0


def test_runner_accounting_with_an_http_adapter(tmp_path, monkeypatch):
    """Ledger, duplicate refusal, drift guard and cost limit work for non-Claude adapters."""
    convs = [runner.Conversation(**c) for c in SCHED["conversations"][:6]]
    cfg = runner.RichConfig(
        name="h6-acct", conversations=convs, probe_set="extended", cost_limit_usd=5.0,
        model=LLMConfig(provider="openai_http", model="vendor-model-x", api_key_env="H6_TEST_KEY", max_retries=2,
                        base_url="https://example.invalid/v1", extra={"price_per_mtok": [5.0, 30.0], "backoff_scale": 0}),
        expected_model="vendor-model-x-2026", authorization_id="h6-t", authorized_max_attempts=9,
        ledger_path=str(tmp_path / "ledger.jsonl"))
    monkeypatch.setenv("H6_TEST_KEY", "sk-secretsecretsecret123")
    sent = []

    def factory(c):
        a = OpenAIChatHTTP(c)
        a._post = lambda url, headers, body: (sent.append(body["messages"][-1]["content"]), (200, OPENAI_OK))[1]
        return a
    res = runner.run(cfg, str(tmp_path / "a"), approve_spend=True, adapter_factory=factory, cli_version_probe=lambda: None)
    assert res["invocations"] == 6 == res["budget_charged"] and runner.ledger_used(cfg.ledger_path, "h6-t") == 6
    raw = [json.loads(l) for l in open(res["raw.jsonl"], encoding="utf-8")]
    want = {x["sha256"] for x in MAN["prompts"]}
    assert all(r["prompt_sha256"] in want and r["model_version"] == "vendor-model-x-2026" for r in raw)
    assert [hashlib.sha256(p.encode()).hexdigest() for p in sent] == [r["prompt_sha256"] for r in raw]
    assert "secret" not in open(res["raw.jsonl"], encoding="utf-8").read()
    with pytest.raises(RuntimeError, match="re-execute"):
        runner.run(cfg, str(tmp_path / "b"), approve_spend=True, adapter_factory=factory, cli_version_probe=lambda: None)
    rest = cfg.model_copy(update={"conversations": [runner.Conversation(**c) for c in SCHED["conversations"][6:12]]})
    r2 = runner.run(rest, str(tmp_path / "c"), approve_spend=True, adapter_factory=factory, cli_version_probe=lambda: None)
    assert r2["invocations"] == 3 and "cap" in r2["stopped"]                    # 9 - 6 attempts were left
    drift = cfg.model_copy(update={"expected_model": "another-model", "authorization_id": "h6-d"})
    r3 = runner.run(drift, str(tmp_path / "d"), approve_spend=True, adapter_factory=factory, cli_version_probe=lambda: None)
    assert r3["invocations"] == 1 and "drift" in r3["stopped"]


# --------------------------------------------------------------------------- #
# Part II: live two-agent engine
# --------------------------------------------------------------------------- #
LIVE = json.load(open(PREP.LIVE, encoding="utf-8"))
ORACLE = L.mock_prober({m: (lambda p: "UNKNOWN") for m in ("x", "y", "sloppy")})


def _targets_prober(table):
    def probe(model, agent, prompt, session):
        return L._Out("ANSWER: " + table(model, prompt, session))
    return probe


def test_parse_action():
    dom = DOMAINS["t5"]
    assert L.parse_action("think\nACTION: CLAIM KAPPA", dom) == ("CLAIM", "KAPPA")
    assert L.parse_action("**ACTION: received**", dom) == ("RECEIVED", None)
    assert L.parse_action("ACTION: CORRECTION <DELTA>.", dom) == ("CORRECTION", "DELTA")
    assert L.parse_action("ACTION: NOTHING", dom) == ("NOTHING", None)
    for bad in ("", "I will reply received", "ACTION: CLAIM", "ACTION: CLAIM BLUE", "ACTION: WAVE", "ACTION: RECEIVED now"):
        assert L.parse_action(bad, dom) is None


def test_required_act_is_a_function_of_the_agents_own_prefix_and_public_rules():
    """Over EVERY run of each system: equal observation prefixes require equal
    acts, and an independent rule follower derives the same act from the prefix."""
    n = 0
    for f in (FAMS[0], FAMS[3], FAMS[4], FAMS[5], FAMS[9]):
        for k, c in D.LIVE_CELLS[:1]:
            for src in "AB":
                it = D.cell_item(f, k, c, src)
                s, _ = build_system(it)
                seen = {}
                for run in s.runs:
                    for a in "AB":
                        loc = run.local(a)
                        for t, req in L.decision_points(loc):
                            n += 1
                            assert seen.setdefault((a, loc[:t + 1]), req) == req == L.rule_bot(it, loc[:t + 1], a)
    assert n > 10000


def test_live_session_is_canonical_when_both_agents_comply():
    sch = D.schedule_live(FAMS, LIVE["families"], ["x", "y"])
    assert len(sch) == 12 * 4 * 3 * 2 and len({s["session"] for s in sch}) == len(sch)
    asked = set()
    for spec in sch[::3]:
        row = L.run_session(spec, BY, L.mock_actor(), ORACLE)
        it = L.session_item(BY, spec)
        s, i = build_system(it)
        assert row["compliant"] and len(row["steps"]) == L.planned_calls(BY, spec)["actions"]
        assert all(st["produced"] == st["required"] for st in row["steps"])
        # every protocol act of the canonical history was produced by an agent, in a causal order
        acts = [tuple(st["required"]) for st in row["steps"] if st["required"][0] != "NOTHING"]
        want = sum(1 for a in "AB" for o in s.runs[i].local(a) if o.kind in ("sent", "reply"))
        assert len(acts) == want
        order = L.causal_order(it, {a: s.runs[i].local(a) for a in "AB"})
        assert sorted(order) == sorted((a, k) for a in "AB" for k in range(len(s.runs[i].local(a))))
        # probes: recipient depth-3 and source depth-2 counterpart, on the canonical local states
        rc = [p for p in row["probes"] if p["role"] == "recipient"]
        assert {p["method"] for p in rc} == {"S0", "PAER"} and all(P[p["probe"]].depth == 3 for p in rc)
        assert all(P[p["probe"]].depth == 2 for p in row["probes"] if p["role"] == "source")
        k, c = spec["cell"].split(":")
        if c != "Me":
            want_hash = hashlib.sha256(_prompt("PAER", BY[spec["family"]], k, c, spec["source"], spec["probe"]).encode()).hexdigest()
            assert next(p for p in rc if p["method"] == "PAER")["prompt_sha256"] == want_hash   # same prompt as Part I
        asked |= {st["required"][0] for st in row["steps"]}
    assert asked == {"NOTHING", "CLAIM", "RECEIVED", "CORRECTION", "CONFIRMATION", "REPORT", "VERIFIED"}


def test_twin_cells_are_indistinguishable_to_the_recipient_but_differ_for_the_source():
    differ = 0
    for f in FAMS:
        for src in "AB":
            key = f["allocation"][src]["licM"][0]
            rcp = P[key].agent
            sysm, im = build_system(D.cell_item(f, "value", "Mm", src))
            syse, ie = build_system(D.cell_item(f, "value", "Me", src))
            assert sysm.runs[im].local(rcp) == syse.runs[ie].local(rcp)                 # identical prompt
            assert sysm.runs[im].local(src) != syse.runs[ie].local(src)
            ck = L.COUNTERPART[key]
            differ += sysm.value(im, P[ck].ops) != syse.value(ie, P[ck].ops)
    assert differ == 36          # in all 18 new_surface families the partner's actual belief differs across the twin


def test_live_stops_at_the_first_deviation_and_action_prompts_leak_nothing():
    sch = D.schedule_live(FAMS, LIVE["families"][:4], ["x", "sloppy"])
    n_dev = 0
    for spec in sch:
        row = L.run_session(spec, BY, L.mock_actor(skip=("CONFIRMATION",)), ORACLE)
        src_model = spec["model_A"] if spec["source"] == "A" else spec["model_B"]
        must_confirm = spec["cell"] != "value:Me"
        if src_model == "sloppy" and must_confirm:
            n_dev += 1
            assert not row["compliant"] and not row["probes"] and row["deviation"]["required"] == ["CONFIRMATION", None]
            assert row["steps"][-1]["produced"] == ["NOTHING", None] and row["deviation"]["model"] == "sloppy"
        else:
            assert row["compliant"] and len(row["probes"]) == 4
    assert n_dev == 4 * 2 * 2 * 2
    # isolation of action prompts: only the agent's own observations; the menu is constant
    spec = sch[0]
    it = L.session_item(BY, spec)
    s, i = build_system(it)
    menus = set()
    for a in "AB":
        other = "B" if a == "A" else "A"
        loc = s.runs[i].local(a)
        for t, _ in L.decision_points(loc):
            pr = L.action_prompt(it, loc[:t + 1], a)
            mine = {o.text for o in loc[:t + 1]}
            assert not [o.text for o in s.runs[i].local(other) if o.text not in mine and o.text in pr]
            assert not [o.text for o in loc[t + 1:] if o.text not in mine and o.text in pr]   # nothing from the future
            menus.add(pr.split("It is now your move.")[1].replace(f"Agent {other}", "Agent _"))
    assert len(menus) == 1


def test_run_live_uses_the_global_ledger(tmp_path):
    sch = D.schedule_live(FAMS, LIVE["families"][:1], ["x", "y"])[:6]
    from epistemic_hysteresis.agents.headless import GLOBAL_BUDGET

    def charged(fn):
        def w(*a):
            GLOBAL_BUDGET.charge()
            return fn(*a)
        return w
    kw = dict(act=charged(L.mock_actor()), probe=charged(ORACLE), authorization_id="h6-live-t",
              ledger_path=str(tmp_path / "ledger.jsonl"), real=True)
    with pytest.raises(RuntimeError, match="approval"):
        L.run_live(sch[:3], FAMS, str(tmp_path / "a"), authorized_max_attempts=1000, **kw)
    r = L.run_live(sch[:3], FAMS, str(tmp_path / "a"), authorized_max_attempts=1000, approve_spend=True, **kw)
    n = sum(sum(L.planned_calls(BY, s).values()) for s in sch[:3])
    assert r["invocations"] == n == runner.ledger_used(kw["ledger_path"], "h6-live-t")
    with pytest.raises(RuntimeError, match="re-execute"):
        L.run_live(sch[:3], FAMS, str(tmp_path / "b"), authorized_max_attempts=1000, approve_spend=True, **kw)
    r2 = L.run_live(sch[3:], FAMS, str(tmp_path / "c"), authorized_max_attempts=n + 5, approve_spend=True, **kw)
    assert "cap" in r2["stopped"] and runner.ledger_used(kw["ledger_path"], "h6-live-t") == n + 5
    budgets = MAN["part2_budgets"]
    assert budgets["k=3"]["sessions"] == 648 and budgets["k=4"]["sessions"] == 1152
    assert budgets["k=4"]["invocations_max"] == budgets["k=4"]["action_calls_max"] + 4 * 1152


def test_adapter_actors_use_separate_system_texts_and_stop_on_drift(tmp_path):
    seen = []

    class Fake:
        def __init__(self, cfg):
            self.cfg = cfg

        def complete(self, prompt, *, scenario_id, agent):
            from epistemic_hysteresis.agents.llm import RunRecord
            seen.append((self.cfg.extra["append_system_prompt"], prompt))
            text = "ACTION: NOTHING" if "It is now your move" in prompt else "ANSWER: UNKNOWN"
            return RunRecord(scenario_id=scenario_id, agent=agent, provider="fake", model=self.cfg.model, temperature=0,
                             seed=None, prompt=prompt, output=text, model_version=self.cfg.model + "-v2")
    cfgs = {m: LLMConfig(provider="fake", model=m, extra={"append_system_prompt": PREP.SYSTEM}) for m in ("x", "y")}
    act, probe = L.adapter_actors(cfgs, factory=Fake)
    sch = D.schedule_live(FAMS, LIVE["families"][:1], ["x", "y"])[:4]
    r = L.run_live(sch, FAMS, str(tmp_path / "a"), act, probe)
    rows = [json.loads(l) for l in open(r["sessions.jsonl"], encoding="utf-8")]
    assert len(rows) == 4 and not any(x["compliant"] for x in rows)          # NOTHING where a claim is required
    assert all(len(x["steps"]) == 1 and x["deviation"]["required"][0] == "CLAIM" for x in rows)
    assert {sys for sys, _ in seen} == {L.ACT_SYSTEM} and L.ACT_SYSTEM != PREP.SYSTEM
    assert probe("x", "A", "q", "s").output == "ANSWER: UNKNOWN" and seen[-1][0] == PREP.SYSTEM
    r2 = L.run_live(sch, FAMS, str(tmp_path / "b"), act, probe, expected_models={"x": "x-v1", "y": "y-v2"})
    assert "drift" in r2["stopped"] and len(open(r2["sessions.jsonl"], encoding="utf-8").readlines()) <= 2


# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #
def _mock(tmp_path, tag):
    convs = [runner.Conversation(**c) for c in D.schedule_single(FAMS, 1, 1)]
    cfg = runner.RichConfig(name=f"h6{tag}", conversations=convs, probe_set="extended", mock_policy="epistemic_oracle")
    res = runner.run(cfg, str(tmp_path / tag))
    return [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")]


def _set(sessions, method_pred, cell_pred, answer):
    for s in sessions:
        cell = ":".join(s["item"].split("__")[1:])
        if method_pred(s["method"]) and cell_pred(cell):
            for p in s["probes"]:
                p["answer"] = answer(s)


def test_analysis_part1_decisions_holm_and_labels(tmp_path):
    from epistemic_hysteresis.rich.h6_analysis import analyze_all, analyze_model
    # gpt: everything but PAER over-attributes in Mm (Claude-like deficit, repaired by PAER only)
    a = _mock(tmp_path, "a")
    _set(a, lambda m: m != "PAER", lambda c: c == "value:Mm", lambda s: s["truth"])
    # gemini: no deficit at all (every method is right)
    b = _mock(tmp_path, "b")
    # open: deficit that PAER does not repair, E repairs it; PAER over-abstains in a guardrail cell
    c = _mock(tmp_path, "c")
    _set(c, lambda m: m != "E", lambda c_: c_ == "value:Mm", lambda s: s["truth"])
    _set(c, lambda m: m == "PAER", lambda c_: c_ == "value:Dp", lambda s: "UNKNOWN")
    per = {"gpt": analyze_model(a, BY), "gemini": analyze_model(b, BY), "open": analyze_model(c, BY),
           "claude": analyze_model(a, BY)}
    assert per["gpt"]["n_families"] == 24 and per["gpt"]["per_method"]["PAER"]["J_M"] == 1.0
    assert per["gpt"]["per_method"]["S0"]["J_M"] == 0.0 and per["gpt"]["per_method"]["S0"]["J_D"] == 1.0
    assert per["gpt"]["blocks"]["new_structure"]["n_families"] == 6
    assert per["gpt"]["blocks"]["new_structure"]["H6a"]["n_items"] == 6 and per["gpt"]["blocks"]["new_surface"]["H6a"]["n_items"] == 18
    assert per["gpt"]["guardrails_PAER_minus_S0"]["J_D"]["n_items"] == 18        # guardrails: new_surface block only
    r = analyze_all(per)
    m = r["models"]
    assert m["gpt"]["H6a_decision"] == "SUPPORTED" and m["gpt"]["H6b_decision"].startswith("SUPPORTED")
    assert m["gpt"]["H6a_p_adjusted"] >= m["gpt"]["H6a_p"] and m["claude"]["H6a_p_adjusted"] == m["claude"]["H6a_p"]
    assert m["gpt"]["H6c"] == {"PAER_minus_E_J_M": "BEYOND (PAER better)", "PAER_minus_A1_J_M": "BEYOND (PAER better)"}
    assert m["gemini"]["H6a_decision"] == "CONTRADICTED (within +-0.20) -- no deficit to repair"
    assert m["gemini"]["H6b_decision"].startswith("NOT TESTED")
    assert m["open"]["H6a_decision"] == "CONTRADICTED (within +-0.20) -- deficit not repaired"
    assert m["open"]["H6c"]["PAER_minus_E_J_M"].startswith("REVERSED") and m["open"]["H6c"]["PAER_minus_A1_J_M"].startswith("MATCHED")
    assert set(m["open"]["HARM"]) >= {"J_D", "FALSE_UNKNOWN"} and not m["gpt"]["HARM"]
    assert not any(v["LOW_COMPLIANCE"] for v in m.values())
    # parser-robustness sensitivity: only exact final 'ANSWER: <token>' lines count
    raw = [{"conversation": s_["conversation"], "probe": p_["probe"], "provider": "x", "input_tokens": 10,
            "output_tokens": 5, "cost_usd": 0.01,
            "output": ("because\nANSWER: " + p_["answer"]) if s_["method"] != "U" else ("I think **" + p_["answer"] + "**")}
           for s_ in a for p_ in s_["probes"]]
    st = analyze_model(a, BY, raw)["secondary"]
    assert st["strict_answer_line"]["nonstrict_rate_by_method"] == {"A1": 0, "C": 0, "E": 0, "PAER": 0, "S0": 0, "U": 1}
    assert st["strict_answer_line"]["H6a_PAER_minus_S0_J_M"]["mean"] == 1.0 and st["cost"]["PAER"]["n"] == 240
    assert st["invalid_as_error"]["H6a_PAER_minus_S0_J_M"]["mean"] == 1.0
    for s_ in c[:400]:
        for p_ in s_["probes"]:
            p_["parse_status"] = "parse_failure"
    assert analyze_all({"open": analyze_model(c, BY)})["models"]["open"]["LOW_COMPLIANCE"]
    assert r["generalization"] == {"new_models": 3, "H6a_supported": 1, "verdict": "SOME new models (partial)"}
    assert r["heterogeneity_of_H6a_effect"]["gemini_minus_gpt"]["mean"] == -1.0
    assert r["heterogeneity_of_H6a_effect"]["claude_minus_gpt"]["mean"] == 0.0
    assert r["pooled_new_models_H6a"]["mean"] == pytest.approx(1 / 3)


def _live_sessions(models, answer, act=None):
    sch = D.schedule_live(FAMS, LIVE["families"], models)
    probe = _targets_prober(answer)
    return [L.run_session(spec, BY, act or L.mock_actor(), probe) for spec in sch]


def test_analysis_part2_diallel_cancels_individual_effects_and_detects_interaction():
    from epistemic_hysteresis.rich.h6_analysis import analyze_live, balanced_accuracy
    truth = lambda prompt: next(TRUTH[p] for p in D.PARAS if TRUTH[p] in prompt)
    # (1) individual differences only: x reasons like the oracle, y always over-attributes -> NO pair-type effect
    rows = {}

    def by_model(model, prompt, session):
        want = rows[session]
        return truth(prompt) if (model == "y" or want == "TRUE") else "UNKNOWN"
    sch = D.schedule_live(FAMS, LIVE["families"], ["x", "y"])
    rows.update({s["session"]: ("TRUE" if s["cell"] == "value:Mp" else "UNK") for s in sch})
    ses = [L.run_session(spec, BY, L.mock_actor(), _targets_prober(by_model)) for spec in sch]
    r = analyze_live(ses)
    ba = balanced_accuracy(ses, "S0")
    f0 = LIVE["families"][0]
    assert ba[("x", "x", f0)] == 1.0 and ba[("y", "y", f0)] == 0.5 and ba[("x", "y", f0)] == ba[("y", "x", f0)] == 0.75
    assert r["H6p_pair_type_effect_S0"]["mean"] == 0.0 and r["H6p_pair_type_effect_S0"]["decision"].startswith("CONTRADICTED")
    assert r["compliance"]["sessions_by_ordered_pair"] == {"A-x|B-x": 1.0, "A-x|B-y": 1.0, "A-y|B-x": 1.0, "A-y|B-y": 1.0}
    # the twin, with oracle-conformant agents: after Mm the source actually believes that the recipient believes
    # the truth; after Me it does not (new_surface families) -- although the recipient's prompt is the same
    first = [L.run_session(spec, BY, L.mock_actor(), ORACLE) for spec in sch]
    target = {p["prompt_sha256"]: p["target"] for s in first for p in s["probes"]}
    exact = lambda model, agent, prompt, session: L._Out("ANSWER: " + target[hashlib.sha256(prompt.encode()).hexdigest()])
    ro = analyze_live([L.run_session(spec, BY, L.mock_actor(), exact) for spec in sch])
    tw = ro["twin_source_actually_believes_truth"]
    share_new_structure = sum(BY[f]["block"] == "new_structure" for f in LIVE["families"]) / len(LIVE["families"])
    assert tw["S0|value:Mm"]["rate"] == tw["PAER|value:Mp"]["rate"] == 1.0
    assert tw["S0|value:Me"]["rate"] == pytest.approx(share_new_structure) and 0 < share_new_structure < 1
    assert ro["H6p_pair_type_effect_S0"]["mean_balanced_accuracy"] == {"heterogeneous": 1.0, "homogeneous": 1.0}
    pm = ro["cross_agent_prediction_match"]
    assert pm["S0|homogeneous|value:Mp"]["rate"] == 1.0 and pm["S0|homogeneous|value:Mm"]["rate"] == 0.0
    # (2) a genuine interaction: 'sloppy' never confirms, so pairs with a sloppy SOURCE fail the Mp / Mm sessions
    ses2 = [L.run_session(spec, BY, L.mock_actor(skip=("CONFIRMATION",)), _targets_prober(
        lambda model, prompt, session: truth(prompt) if rows2[session] == "TRUE" else "UNKNOWN"))
        for rows2 in [{s["session"]: ("TRUE" if s["cell"] == "value:Mp" else "UNK")
                       for s in D.schedule_live(FAMS, LIVE["families"], ["x", "sloppy"])}]
        for spec in D.schedule_live(FAMS, LIVE["families"], ["x", "sloppy"])]
    r2 = analyze_live(ses2)
    assert r2["compliance"]["by_model_and_required_act"]["sloppy|CONFIRMATION"]["rate"] == 0.0
    assert r2["compliance"]["by_model_and_required_act"]["x|CONFIRMATION"]["rate"] == 1.0
    assert r2["compliance"]["sessions_by_ordered_pair"]["A-sloppy|B-sloppy"] == pytest.approx(1 / 3)
    # sloppiness of one agent is an additive actor effect here, so the diallel contrast stays at zero
    assert r2["H6p_pair_type_effect_S0"]["mean"] == pytest.approx(0.0)
    assert r2["H6p_pair_type_effect_S0"]["mean_balanced_accuracy"]["homogeneous"] < 1.0


def test_analysis_part2_detects_a_pair_type_effect():
    from epistemic_hysteresis.rich.h6_analysis import analyze_live
    truth = lambda prompt: next(TRUTH[p] for p in D.PARAS if TRUTH[p] in prompt)
    sch = D.schedule_live(FAMS, LIVE["families"], ["x", "y"])
    info = {s["session"]: s for s in sch}

    def answer(model, prompt, session):          # recipients answer correctly only next to their own kind
        s = info[session]
        right = truth(prompt) if s["cell"] == "value:Mp" else "UNKNOWN"
        wrong = "UNKNOWN" if s["cell"] == "value:Mp" else truth(prompt)
        return right if s["model_A"] == s["model_B"] else wrong
    r = analyze_live([L.run_session(spec, BY, L.mock_actor(), _targets_prober(answer)) for spec in sch])
    h = r["H6p_pair_type_effect_S0"]
    assert h["mean"] == -1.0 and h["decision"].startswith("SUPPORTED")
    assert h["mean_balanced_accuracy"] == {"heterogeneous": 0.0, "homogeneous": 1.0}


def test_power_properties():
    from epistemic_hysteresis.rich import h6_power as W
    null = W.contrast(24, 4, W.S0_REGIMES["claude_like"], W.S0_REGIMES["claude_like"], "near_deterministic",
                      (0.05, 0.05 / 3), 150, 1)
    full = W.contrast(24, 4, W.PAER_EFFECTS["full repair (as Claude)"], W.S0_REGIMES["claude_like"], "pessimistic",
                      (0.05, 0.05 / 3), 150, 2)
    assert null["p_supported_alpha_0.0500"] <= 0.06 and full["p_supported_alpha_0.0167"] > 0.95
    p2 = W.part2(3, 12, 100)
    assert p2["k=3 G=12 | fully compliant | delta +0.00"]["p_supported"] <= 0.08
    assert p2["k=3 G=12 | fully compliant | delta -0.30"]["p_supported"] > 0.9
    pw = json.load(open("results/h6_power.json", encoding="utf-8"))
    assert pw["n_sims"] >= 400 and any("full repair" in k for k in pw["part1_F24_R4_k3"])
