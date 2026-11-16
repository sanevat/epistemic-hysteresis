"""Command-line interface for the epistemic-hysteresis research instrument.

Run ``python -m epistemic_hysteresis.cli --help`` (or the ``eh`` entry point).

Commands
--------
list-scenarios   list the hand-verified + matched-condition scenarios
oracle ID        build one scenario and print the oracle's Q1-Q6 answers
check            rebuild every scenario and assert it matches its hand-verified
                 expectations (non-zero exit on any mismatch)
demo             the folder example across C0-C3 with an equivalence analysis
score ID         run the deterministic mock agents and print the metrics
export           dump all scenario oracle answers (+mock metrics) to JSONL
"""

from __future__ import annotations

import json
import sys
from pathlib import Path as FsPath
from typing import List, Optional

import typer

from .eval.metrics import (
    counterfactual_recovery_gap,
    first_order_accuracy,
    higher_order_attribution_accuracy,
    order_sensitivity,
)
from .eval.runner import score_with_mocks
from .scenarios.library import all_scenarios, by_id

app = typer.Typer(add_completion=False, help="Epistemic hysteresis research instrument.")


def _fmt(v) -> str:
    return str(v)


@app.command("list-scenarios")
def list_scenarios() -> None:
    """List all scenarios."""
    for s in all_scenarios():
        typer.echo(f"{s.id:42s} [{s.condition:5s}] {s.title}")


@app.command()
def oracle(scenario_id: str) -> None:
    """Print the oracle's standard-query answers for one scenario."""
    scenarios = by_id()
    if scenario_id not in scenarios:
        typer.echo(f"unknown scenario {scenario_id!r}; try `list-scenarios`", err=True)
        raise typer.Exit(2)
    spec = scenarios[scenario_id]
    orc = spec.oracle()
    answers = spec.queries().answers(orc)
    typer.echo(f"# {spec.id} [{spec.condition}] {spec.title}")
    typer.echo(spec.description)
    typer.echo("")
    for key, val in answers.items():
        expected = spec.expected.get(key)
        mark = ""
        if expected is not None:
            mark = "  OK" if _fmt(val) == expected else f"  MISMATCH (expected {expected})"
        typer.echo(f"  {key:30s} = {_fmt(val)}{mark}")
    action = spec.action(orc)
    if action is not None:
        typer.echo(f"  {'Q6_normative_action':30s} = {action}  [rule: {spec.action_formula}]")


@app.command()
def check() -> None:
    """Verify every scenario reproduces its hand-verified expected answers."""
    failures = 0
    for spec in all_scenarios():
        orc = spec.oracle()
        answers = spec.queries().answers(orc)
        for key, expected in spec.expected.items():
            got = _fmt(answers[key])
            if got != expected:
                failures += 1
                typer.echo(f"FAIL {spec.id}: {key} = {got}, expected {expected}", err=True)
    if failures:
        typer.echo(f"\n{failures} mismatch(es).", err=True)
        raise typer.Exit(1)
    typer.echo(f"All {len(all_scenarios())} scenarios match their hand-verified expectations.")


@app.command()
def demo() -> None:
    """Folder example across C0-C3 with a formal equivalence analysis."""
    ids = ["C0_clean_baseline", "C1_misinformation_then_correction",
           "C2_explicit_retraction", "C3_retraction_and_acknowledgment"]
    scenarios = by_id()
    keys = ["Q1_world", "Q2_A_believes", "Q2b_B_believes",
            "Q3_A_believes_B_believes", "Q4_B_believes_A_believes", "Q5_A_B_A"]

    typer.echo("Folder example: world = loc=BLUE; misinformation 'loc=RED' injected and corrected.\n")
    header = f"{'query':30s}" + "".join(f"{i:>9s}" for i in ["C0", "C1", "C2", "C3"])
    typer.echo(header)
    typer.echo("-" * len(header))
    states = {i: scenarios[i].oracle() for i in ids}
    ans = {i: scenarios[i].queries().answers(states[i]) for i in ids}
    short = {"C0_clean_baseline": "C0", "C1_misinformation_then_correction": "C1",
             "C2_explicit_retraction": "C2", "C3_retraction_and_acknowledgment": "C3"}
    for key in keys:
        row = f"{key:30s}" + "".join(f"{_fmt(ans[i][key]):>9s}" for i in ids)
        typer.echo(row)

    typer.echo("\nFormal epistemic equivalence (full nested projection, depth 3):")
    base = scenarios[ids[0]].build_state()
    for i in ids[1:]:
        st = scenarios[i].build_state()
        eq = base.equivalent_to(st)
        typer.echo(f"  C0 == {short[i]} ?  {eq}")
    typer.echo("\nReading (query 'A believes B believes'): C1 = RED (A never retracted, so "
               "A's last confirmed info is B's RED acknowledgment); C2 = UNKNOWN (A retracted, "
               "so A is justifiably UNCERTAIN whether B still holds RED); C3 = BLUE (B "
               "acknowledged the correction, restoring common belief). All three residuals are "
               "JUSTIFIED by the oracle; only C3 recovers equivalence with the clean baseline C0.")


@app.command()
def score(scenario_id: str, style: str = typer.Option("rational", help="rational|naive_first_order")) -> None:
    """Run the deterministic mock agents and print metrics for one scenario."""
    scenarios = by_id()
    if scenario_id not in scenarios:
        typer.echo(f"unknown scenario {scenario_id!r}", err=True)
        raise typer.Exit(2)
    spec = scenarios[scenario_id]
    results = score_with_mocks(spec, style=style)
    typer.echo(f"# {spec.id} [{spec.condition}]  mock style={style}")
    for name, res in results.items():
        typer.echo(f"\nAgent {name}:")
        for o in res.outcomes:
            path = "".join(o.path)
            typer.echo(f"  B{path:8s} {o.var}  agent={_fmt(o.agent_value):8s} "
                       f"oracle={_fmt(o.oracle_value):8s} truth={_fmt(o.world_value):8s} "
                       f"{'ok' if o.matches_oracle else 'ERR'}")
        typer.echo(f"  first_order_accuracy (vs truth)     = {first_order_accuracy(res.outcomes)}")
        typer.echo(f"  higher_order_attribution_accuracy   = {higher_order_attribution_accuracy(res.outcomes)}")


@app.command()
def export(out: str = typer.Option("results/oracle_answers.jsonl", help="output JSONL path")) -> None:
    """Export every scenario's oracle answers and mock metrics to JSONL."""
    path = FsPath(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8") as fh:
        for spec in all_scenarios():
            orc = spec.oracle()
            answers = {k: _fmt(v) for k, v in spec.queries().answers(orc).items()}
            rec = {
                "scenario_id": spec.id,
                "condition": spec.condition,
                "title": spec.title,
                "oracle_answers": answers,
                "expected": spec.expected,
                "normative_action": spec.action(orc),
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    typer.echo(f"wrote {n} records to {path}")


@app.command("crossmodel-config")
def crossmodel_config(out: str = typer.Option("configs/crossmodel_default.json",
                                              help="where to write the matrix JSON")) -> None:
    """Write the default ALL-MOCK cross-model experiment matrix to JSON."""
    from .crossmodel import default_mock_matrix

    m = default_mock_matrix()
    p = FsPath(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(m.model_dump_json(indent=2), encoding="utf-8")
    runs = m.expand()
    typer.echo(f"wrote {out}: {len(m.models)} models, {len(runs)} runs "
               f"({m.n_trials} trials x scenarios x pairs), cost_limit=${m.cost_limit_usd}")


@app.command("crossmodel")
def crossmodel(config: Optional[str] = typer.Option(None, help="matrix JSON (default: built-in mock matrix)"),
               trials: int = typer.Option(20, help="trials if using the built-in matrix"),
               out: str = typer.Option("results/crossmodel_trials.jsonl", help="per-trial JSONL output"),
               metric: str = typer.Option("higher_order_attribution_accuracy")) -> None:
    """Run a cross-model matrix (MOCK by default) and print an analysis summary.

    Real providers require a positive cost_limit_usd in the config; otherwise the
    runner refuses to spend. The built-in matrix is all-mock (zero cost).
    """
    from .crossmodel import BatchRunner, ExperimentMatrix, default_mock_matrix, stats

    if config:
        matrix = ExperimentMatrix.model_validate_json(FsPath(config).read_text(encoding="utf-8"))
    else:
        matrix = default_mock_matrix(n_trials=trials)

    results = BatchRunner(write_records_path=out).run(matrix)
    typer.echo(f"# matrix '{matrix.matrix_name if hasattr(matrix,'matrix_name') else matrix.name}'  "
               f"runs={len(results.records)}  calls={results.total_calls}  "
               f"cost=${results.total_cost_usd:.4f}"
               + (f"  STOPPED: {results.stop_reason}" if results.stopped_early else ""))
    if matrix.requires_spend():
        typer.echo("NOTE: real-provider run -- numbers below are model outputs, NOT validated findings.")
    else:
        typer.echo("NOTE: MOCK backends -- the numbers below validate the pipeline only; they are NOT findings.")

    typer.echo(f"\nFamily-pair means ({metric}):")
    for g, s in stats.family_summary(results.records, metric).items():
        typer.echo(f"  {g:24s} n={s['n']:4d}  mean={s['mean']:.3f}  CI=[{s['ci_lo']:.3f},{s['ci_hi']:.3f}]")

    typer.echo(f"\nScaling within 'qwen' (homogeneous, {metric}):")
    for g, s in stats.scaling_summary(results.records, "qwen", metric).items():
        if s["mean"] is not None:
            typer.echo(f"  {g:8s} n={s['n']:4d}  mean={s['mean']:.3f}  CI=[{s['ci_lo']:.3f},{s['ci_hi']:.3f}]")

    for cond in ["C1", "C3"]:
        h6 = stats.homogeneous_vs_heterogeneous(results.records, metric, condition=cond)
        if h6["homogeneous"]["mean"] is None or h6["heterogeneous"]["mean"] is None:
            continue
        typer.echo(f"\nH6 {cond}: homo mean={h6['homogeneous']['mean']:.3f} vs "
                   f"hetero mean={h6['heterogeneous']['mean']:.3f}  "
                   f"diff={h6['difference_homo_minus_hetero']:.3f}  p={h6['p_value']:.3f}")
    typer.echo("\n(H6 is falsifiable: a non-significant or negative difference is a valid result. "
               "Full control for capability/role/difficulty needs a hierarchical model -- Phase 6.)")


@app.command()
def session(scenario_id: str,
            style_a: str = typer.Option("rational", help="A: rational|naive_first_order|stochastic"),
            style_b: str = typer.Option("rational", help="B: rational|naive_first_order|stochastic"),
            out: str = typer.Option("results/sessions.jsonl", help="append SessionLog JSONL")) -> None:
    """Run one scenario through the two-agent controller with MOCK agents.

    Shows message delivery with information isolation, the symbolic oracle's
    answers, and non-invasive higher-order belief probes per agent.
    """
    from .agents.controller import ConversationController
    from .agents.llm import LLMConfig
    from .crossmodel.backends import make_backend
    from .crossmodel.models import ModelSpec

    scenarios = by_id()
    if scenario_id not in scenarios:
        typer.echo(f"unknown scenario {scenario_id!r}", err=True)
        raise typer.Exit(2)
    spec = scenarios[scenario_id]

    def mk(role, style):
        return make_backend(ModelSpec(key=f"mock-{role}", family="mock",
                                      model_id=f"mock-{role}", provider="mock",
                                      config=LLMConfig(provider="mock", model=f"mock-{role}"),
                                      mock_behavior=style))
    backends = {spec.agent_a: mk("A", style_a), spec.agent_b: mk("B", style_b)}
    log = ConversationController(spec, backends, seed=0).run()
    log.append_jsonl(out)

    typer.echo(f"# session {spec.id} [{spec.condition}]  A={style_a} B={style_b}\n")
    typer.echo("Message delivery (isolation):")
    for m in log.transcript:
        typer.echo(f"  {m.step}. {m.kind:20s} {str(m.content):14s} -> witnessed by {m.witnessed_by}")
    typer.echo("\nNon-invasive probes (agent vs oracle):")
    for p in log.probes:
        flag = "ok" if p.matches_oracle else "DIVERGES"
        pf = "" if p.parse_status in ("value", "unknown") else f" [{p.parse_status}]"
        typer.echo(f"  B{p.path:8s} {p.agent}: agent={p.agent_value:8s} oracle={p.oracle_value:8s} {flag}{pf}")
    typer.echo(f"\nmetrics: {log.metrics}")
    typer.echo(f"usage:   {log.usage}")
    typer.echo(f"(appended SessionLog to {out})")


@app.command()
def pilot(config: Optional[str] = typer.Option(None, help="matrix JSON (default: mock pilot over C0-C3)"),
          trials: int = typer.Option(5, help="trials for the default mock pilot"),
          execute: bool = typer.Option(False, "--execute", help="authorize REAL paid API calls"),
          out: str = typer.Option("results/pilot_sessions.jsonl", help="SessionLog JSONL output")) -> None:
    """Prepare/run the C0-C3 pilot. Dry-run and mock by default; real calls need
    --execute AND a positive cost_limit_usd AND resolvable model ids/keys."""
    from .crossmodel import ExperimentMatrix, default_mock_matrix, run_pilot
    from .crossmodel.pilot import plan_pilot

    if config:
        matrix = ExperimentMatrix.model_validate_json(FsPath(config).read_text(encoding="utf-8"))
    else:
        matrix = default_mock_matrix(n_trials=trials)  # all-mock C0-C3

    plan = plan_pilot(matrix)
    typer.echo(f"# pilot plan: {plan['n_runs']} runs, {plan['est_probe_calls']} probe calls, "
               f"trials={plan['trials']}, providers={plan['providers']}")
    typer.echo(f"  scenarios: {plan['scenarios']}")
    typer.echo(f"  cost_limit_usd={plan['cost_limit_usd']} max_calls={plan['max_calls']}")

    # Hard-cap real Claude headless invocations via the process-wide budget.
    if any(m.provider == "claude_headless" for m in matrix.models) and matrix.max_calls:
        from .agents.headless import GLOBAL_BUDGET

        GLOBAL_BUDGET.reset(matrix.max_calls)
        typer.echo(f"  claude headless invocation budget: {matrix.max_calls}")

    if matrix.requires_spend():
        placeholders = [m.model_id for m in matrix.models if "<SET" in (m.model_id or "")]
        if placeholders:
            typer.echo(f"\nCONFIG INCOMPLETE: unset model ids {placeholders}. "
                       "Fill real identifiers before executing.", err=True)
        if not execute:
            typer.echo("\nDRY-RUN: real providers present; no calls made. "
                       "Re-run with --execute (and a positive cost_limit_usd) to spend.")
            return
        if placeholders:
            raise typer.Exit(2)
        typer.echo("\nEXECUTING REAL API CALLS (authorized via --execute) ...")
        summary = run_pilot(matrix, out_sessions=out, approve_spend=True)
    else:
        summary = run_pilot(matrix, out_sessions=out, approve_spend=False)

    typer.echo(f"\nruns={summary.n_runs} calls={summary.total_calls} cost=${summary.total_cost_usd:.4f}"
               + (f"  STOPPED: {summary.stop_reason}" if summary.stopped_early else ""))
    if not matrix.requires_spend():
        typer.echo("NOTE: MOCK pilot -- validates the pipeline only; NOT findings.")
    typer.echo("\nhigher-order accuracy by condition (mean):")
    import statistics as _st
    for cond, vals in sorted(summary.by_condition.items()):
        if vals:
            typer.echo(f"  {cond:42s} n={len(vals):4d}  mean={_st.fmean(vals):.3f}")
    typer.echo(f"parse failures: {summary.parse_failures}")


@app.command()
def freeform() -> None:
    """Run the free-form two-agent arm with deterministic mock dialogue agents.

    Agents GENERATE their own messages; the controller parses them into typed
    events (confirmed only) and builds the belief state. Contrast with the
    scripted baseline (`eh session`)."""
    from .agents.freeform import FreeFormController, MockDialogueAgent
    from .formal.language import Variable

    V = Variable("loc", ("RED", "BLUE"))
    agents = {"A": MockDialogueAgent("A", "loc", ("RED", "BLUE")),
              "B": MockDialogueAgent("B", "loc", ("RED", "BLUE"))}
    log = FreeFormController(V).run(agents, schedule=[(0, "A", "RED", 2), (2, "A", "BLUE", 3)], max_turns=10)
    typer.echo("# free-form two-agent dialogue (mock, generated messages, parsed to typed events)\n")
    for m in log.transcript:
        tag = f"[{m.get('act','env')}/{m.get('status','-')}]" if m["from"] != "ENV" else "[env]"
        typer.echo(f"  t{m['turn']} {m['from']}->{m['to']} {tag} applied={m['applied']}: {m['text']}")
    typer.echo(f"\ntyped events applied: {len(log.typed_events)}; unapplied (tentative/unparsed): {len(log.unapplied)}")
    typer.echo(f"final beliefs (from parsed events): {log.final_beliefs}")


@app.command()
def reanalyze(paths: Optional[str] = typer.Option(None, help="comma-separated JSONL session files")) -> None:
    """Reanalyse recorded sessions under 3 evaluation targets and 3 acceptance
    policies (offline; no model calls). Defaults to the Claude headless logs."""
    from .eval.reanalysis import summarize

    pl = paths.split(",") if paths else None
    r = summarize(pl)
    typer.echo(f"# reanalysis: {r['n_sessions']} sessions, {r['n_probes']} probes (offline)")
    typer.echo("\nWarrant accuracy (conservative / strict_agnostic / cooperative) + prediction:")
    for row in r["per_scenario"]:
        w = row["warrant"]
        typer.echo(f"  {row['scenario']:40s} cons={w['conservative']:5s} "
                   f"strict={w['strict_agnostic']:5s} coop={w['cooperative']:5s}  pred={row['prediction']}")
    typer.echo(f"\n  TOTALS warrant={r['warrant_totals']}  prediction={r['prediction_total']}")
    typer.echo("\nCross-perspective alignment:")
    for a in r["alignment"]:
        typer.echo(f"  {a['scenario']:40s} A_predicts_B={a['A_predicts_B']}  "
                   f"B_predicts_A_attribution={a['B_predicts_A_attribution']}")
    typer.echo("\n(N=1 per condition; observations, not statistically significant.)")


@app.command("f2-audit")
def f2_audit(out: str = typer.Option("results/f2_oracle_equivalence.json",
                                     help="full layered equivalence report (JSON)")) -> None:
    """Layered oracle-equivalence audit of the F2 correction-timing family."""
    from .eval.f2_equivalence import full_report, summary_table

    rep = full_report()
    FsPath(out).parent.mkdir(parents=True, exist_ok=True)
    FsPath(out).write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    leg = rep["legacy_pair"]
    typer.echo(f"Legacy F2a/F2b (families.py, unchanged): {leg['classification']}; "
               f"events {leg['n_events']}; event multiset equal={leg['event_multiset_equal']}; "
               f"recipient exposed={leg['recipient_exposed']}")
    typer.echo("\nMatched F2 family (each row asserted identical across 2 roles x 3 paraphrases):")
    for row in summary_table(rep):
        typer.echo(f"  {row['contrast']:11s} {row['classification']:48s} events={row['event_multiset_equal']!s:5s} "
                   f"msgs={row['message_multiset_equal']!s:5s} chars={row['prompt_chars_equal']!s:5s} "
                   f"[{row['label']}]")
    depths = {d for c in rep["cells"].values() for d in c["effective_depth"].values()}
    typer.echo(f"\nEffective reasoning depth of all probes: {sorted(depths)} "
               "(1 = common-belief reducible; no probe is a depth foil)")
    typer.echo(f"wrote {out}")


@app.command("f2ho-audit")
def f2ho_audit(out: str = typer.Option("results/f2ho_validation.json",
                                       help="full F2-HO validation report (JSON)")) -> None:
    """Validate the F2-HO family: equivalence, effective depth, shortcut
    resistance and counterfactual depth foils."""
    from .eval.f2ho_validation import ho_report, ho_summary

    rep = ho_report()
    summ = ho_summary(rep)
    FsPath(out).parent.mkdir(parents=True, exist_ok=True)
    FsPath(out).write_text(json.dumps({"summary": summ, "report": rep}, indent=1, default=str),
                           encoding="utf-8")
    typer.echo("F2-HO contrasts (asserted identical across 2 roles x 3 paraphrases):")
    for k, row in summ["contrasts"].items():
        cont = [v for v in row["continuations"].values() if v is not None]
        typer.echo(f"  {k:11s} {row['classification']:22s} events={row['event_multiset_equal']!s:5s} "
                   f"msgs={row['message_multiset_equal']!s:5s} chars={row['prompt_chars_equal']} "
                   f"continuations={sum(cont)}/{len(cont)}  [{row['label']}]")
    typer.echo("\nDepth validation (source = A; mirrored for source = B):")
    for cond, row in summ["conditions"].items():
        typer.echo(f"  {cond}: effective depth {row['effective_depth']}  "
                   f"best shortcut {row['max_shortcut_score']:.2f}  "
                   f"counterfactual foils {row['foils_found']}  targets {row['target_roles']}")
    typer.echo(f"wrote {out}")


@app.command("f2ho-harden")
def f2ho_harden(out: str = typer.Option("results/f2ho_hardening.json",
                                        help="hardening report (JSON, incl. all certificates)")) -> None:
    """Construct-validity report: original vs hardened shortcut scores, bounded-
    bisimulation depth certificates for every cell, commitment-solver analysis."""
    from .eval.hardening import hardening_report

    rep = hardening_report()
    FsPath(out).parent.mkdir(parents=True, exist_ok=True)
    FsPath(out).write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    comp = rep["shortcut_comparison"]
    cols = ["binary_HO", "hardened_U", "hardened_D", "hardened_wU", "hardened_wD"]
    typer.echo("Shortcut score on the 4 higher-order probes (1.00 = solves every probe):")
    typer.echo(f"  {'heuristic':32s}" + "".join(f"{c:>13s}" for c in cols) + f"{'hardened pool':>15s}")
    for h, pooled in comp["hardened_pooled_score"].items():
        typer.echo(f"  {h:32s}" + "".join(f"{comp[c]['score'][h]:13.2f}" for c in cols)
                   + f"{pooled:15.2f}")
    typer.echo(f"\nHeuristics perfect on the pooled hardened set: "
               f"{rep['heuristics_perfect_on_hardened'] or 'none'}")
    t = rep["certificates"]["totals"]
    typer.echo(f"Depth certificates: {t.get('verified', 0)} verified "
               f"({t.get('surface_matched', 0)} surface-matched), {t.get('failed', 0)} failed, "
               f"{t.get('none', 0)} without certificate, "
               f"{t.get('not_depth_bearing', 0)} probes not depth-bearing")
    lem = rep["commitment_solver_agreement_all_scenarios"]
    typer.echo(f"Commitment-store solver reproduces {lem['agree']}/{lem['n']} nested oracle targets "
               "(conservative) -- see docs/f2ho_hardening.md section 5.")
    for item, row in rep["solver_decomposition"].items():
        typer.echo(f"  {item:12s} {row}")
    typer.echo(f"wrote {out}")


@app.command("f2ho-preflight")
def f2ho_preflight(config: str = typer.Option("configs/f2hot_pilot_claude_headless.json"),
                   out: str = typer.Option("results/f2hot_preflight_manifest.json")) -> None:
    """Write the pre-run manifest: config hash, git commit, exact invocation
    accounting, and the validation status of every scenario in the config."""
    from .crossmodel import ExperimentMatrix
    from .crossmodel.f2_plan import f2_plan
    from .eval.f2_analysis import build_cell, design_cells
    from .eval.f2_equivalence import effective_depth, probe_targets, POLICIES
    from .eval.manifest import build_manifest
    from .scenarios.f2_timing import probe_paths

    matrix = ExperimentMatrix.model_validate_json(FsPath(config).read_text(encoding="utf-8"))
    plan = f2_plan(matrix)
    cells = design_cells()
    validation = {}
    for sid in matrix.scenario_ids:
        cell = cells[sid]
        spec = build_cell(cell)
        ans = spec.queries().answers(spec.oracle())
        validation[sid] = {
            "hand_verified": all(str(ans[k]) == v for k, v in spec.expected.items()),
            "targets_by_policy": {p.value: probe_targets(spec, p) for p in POLICIES},
            "effective_depth": {"".join(p): effective_depth(spec, p) for p in probe_paths()},
            "replicates": matrix.trials_by_scenario.get(sid, matrix.n_trials),
        }
    man = build_manifest(matrix.name, config_path=config, include_cli_version=False,
                         notes="PREFLIGHT ONLY -- no model call made.")
    doc = {"manifest": man.to_json_dict(), "plan": plan,
           "invocations": {
               "planned_logical_probes": plan["planned_cli_invocations"],
               "max_attempts_per_probe": plan["max_retries_per_probe"],
               "worst_case_attempts_uncapped": plan["worst_case_attempts_without_cap"],
               "hard_cap_attempts": plan["hard_attempt_cap_max_calls"],
               "maximum_real_invocations": min(plan["worst_case_attempts_without_cap"],
                                               plan["hard_attempt_cap_max_calls"] or 10**9),
               "note": "Every subprocess attempt (including retries) is charged to the cap."},
           "scenario_validation": validation,
           "all_hand_verified": all(v["hand_verified"] for v in validation.values())}
    FsPath(out).parent.mkdir(parents=True, exist_ok=True)
    FsPath(out).write_text(json.dumps(doc, indent=1, default=str), encoding="utf-8")
    inv = doc["invocations"]
    typer.echo(f"# preflight '{matrix.name}' (git {man.git_commit}, config sha256 "
               f"{(man.config_sha256 or '')[:12]})")
    typer.echo(f"  conversations {plan['n_conversations']} {plan['conversations_by_condition']}")
    typer.echo(f"  planned invocations {inv['planned_logical_probes']}; worst case uncapped "
               f"{inv['worst_case_attempts_uncapped']}; hard cap {inv['hard_cap_attempts']} "
               f"-> at most {inv['maximum_real_invocations']} real invocations")
    typer.echo(f"  expected duration {plan['duration_s_expected']} s")
    typer.echo(f"  all scenarios hand-verified: {doc['all_hand_verified']}")
    typer.echo(f"wrote {out}")


@app.command("f2r-audit")
def f2r_audit(out: str = typer.Option("results/f2r_validation.json"),
              full_space: bool = typer.Option(True, help="also score the unfiltered candidate space")) -> None:
    """F2-HO-R validation: semantics, accessibility, depth certificates, task
    difficulty, layout equivalence, baselines, plausibility sensitivity."""
    from collections import Counter

    from .rich.items import SELECTED, selected_item
    from .rich.model import standard_probes
    from .rich.protocol import PLAUSIBILITY, build_system
    from .rich.selection import candidate_items, item_rows, set_scores
    from .rich.validation import item_report, layout_equivalence, verify_certificate

    rep: dict = {"items": {}, "layout_equivalence": {}, "plausibility_sensitivity": {}}
    certs = Counter()
    rows_sel = []
    probes = standard_probes()
    for name in SELECTED:
        for src in ("A", "B"):
            it = selected_item(name, source=src)
            r = item_report(it)
            r["certificates_verified"] = all(verify_certificate(it, c) for c in r["certificates"].values()
                                             if c["status"] != "NONE")
            rep["items"][it.item_id] = r
            certs.update(c["status"] for c in r["certificates"].values())
            rows_sel += item_rows(it)
            eq = {lay: layout_equivalence(it, it.with_(layout=lay)) for lay in ("b", "r")}
            rep["layout_equivalence"][it.item_id] = eq
            sens = {}
            for pl in PLAUSIBILITY:
                s2, i2 = build_system(it.with_(plausibility=pl))
                sens[pl] = {p.key: s2.value(i2, p.ops) for p in probes}
            rep["plausibility_sensitivity"][it.item_id] = sens
    rep["certificate_totals"] = dict(certs)
    rep["selected_scores_certified"] = set_scores([r for r in rows_sel if r["certifiable"]])
    rep["selected_scores_all"] = set_scores(rows_sel)
    if full_space:
        allrows = [r for it in candidate_items() for r in item_rows(it) + item_rows(it.with_(source="B"))]
        rep["full_space_scores_certified"] = set_scores([r for r in allrows if r["certifiable"]])
        rep["full_space_certifiable_fraction"] = sum(r["certifiable"] for r in allrows) / len(allrows)
    FsPath(out).parent.mkdir(parents=True, exist_ok=True)
    FsPath(out).write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")

    sem = all(all(r["semantics"].values()) for r in rep["items"].values())
    acc = all(r["accessibility"]["target_constant_on_cells"] and r["accessibility"]["rendering_injective"]
              for r in rep["items"].values())
    ver = all(r["certificates_verified"] for r in rep["items"].values())
    eq = all(e["global_bisimilar_depth"] and e["all_probe_targets_equal"]
             for d in rep["layout_equivalence"].values() for e in d.values())
    typer.echo(f"semantics (KD45 belief, S5 knowledge, K=>B): {sem}; accessibility: {acc}; "
               f"early/delayed/recency globally bisimilar: {eq}")
    typer.echo(f"depth certificates over {sum(certs.values())} higher-order probes: {dict(certs)}; "
               f"all verified: {ver}")
    typer.echo("\nBest shallow baselines / upper bounds (accuracy on DEPTH-CERTIFIED probes):")
    for label, sc in (("selected set", rep["selected_scores_certified"]),
                      ("full candidate space", rep.get("full_space_scores_certified", {}))):
        top = sorted(sc.items(), key=lambda kv: -kv[1])[:5]
        typer.echo(f"  {label:22s} " + ", ".join(f"{k}={v:.2f}" for k, v in top))
    typer.echo("  epistemic_oracle = 1.00 by construction")
    typer.echo(f"wrote {out}")


@app.command("f2r-heldout-preflight")
def f2r_heldout_preflight(heldout_config: str = typer.Option("configs/f2r_heldout_claude_headless.json"),
                          stability_config: str = typer.Option("configs/f2r_stability_claude_headless.json"),
                          out_dir: str = typer.Option("results")) -> None:
    """Freeze the held-out and exact-repeat evaluations BEFORE any model call:
    draw verification, item + prompt manifests, frozen baselines, tie table,
    byte-identity of repeat prompts with the executed pilot prompts."""
    import hashlib
    from collections import Counter

    from .eval.manifest import _git_commit
    from .rich import runner
    from .rich.heldout import PROPOSAL, SEED, frozen_baselines, heldout_draw, load_heldout, resolve_item
    from .rich.model import PROBE_SETS
    from .rich.ties import tie_record

    commit = _git_commit()
    # ---- held-out ------------------------------------------------------------
    hcfg = runner.load(heldout_config)
    draw, pool = heldout_draw()
    committed = list(load_heldout())
    reproduced = [it.item_id for it in draw] == committed
    pf = runner.preflight(hcfg)
    probes = {p.key: p for p in PROBE_SETS[hcfg.probe_set]()}
    ties = {}
    for c in hcfg.conversations:
        it = resolve_item(c.item, c.layout, c.source, c.para)
        ties[c.conv_id] = {k: tie_record(it, p) for k, p in probes.items()}
    fb = frozen_baselines()
    held = {
        "git_commit_at_preflight": commit, "config": heldout_config,
        "config_sha256": hashlib.sha256(FsPath(heldout_config).read_bytes()).hexdigest(),
        "sampling_procedure": {
            "proposal_file": PROPOSAL, "seed": SEED, "pool_size": pool,
            "strata": "correction x report kind (6), 2 items each, sorted strata, items sorted by id",
            "reproduced_exactly_by_heldout_draw": reproduced,
            "provenance_note": ("Drawn 2026-11-03 ~15:19 (file mtime) by a seeded mechanical procedure, "
                                "AFTER the 10 smoke-test responses of the frozen pilot (item S1) had been "
                                "seen and BEFORE any main-run response existed. The draw is a deterministic "
                                "function of (pool, strata, seed); no item-level choice was made; no model "
                                "response and no baseline score was used. Its baseline profile was computed "
                                "only after the draw.")},
        "items": committed, "plan": {k: v for k, v in runner.plan(hcfg).items() if k != "order"},
        "frozen_baselines": fb, "preflight": pf, "tie_table": ties}
    FsPath(out_dir, "f2r_heldout_preflight.json").write_text(json.dumps(held, indent=1, default=str),
                                                            encoding="utf-8")
    # ---- exact repeat --------------------------------------------------------
    scfg = runner.load(stability_config)
    spf = runner.preflight(scfg)
    executed = {}
    for f in ("results/f2r_pilot160_smoke_raw.jsonl", "results/f2r_pilot160_main_raw.jsonl"):
        for l in FsPath(f).read_text(encoding="utf-8").splitlines():
            r = json.loads(l)
            executed[(r["conversation"].rsplit("__r", 1)[0], r["probe"])] = \
                hashlib.sha256(r["prompt"].encode("utf-8")).hexdigest()
    planned = {(c["conversation"].rsplit("__r", 1)[0], r["probe"]): r["prompt_sha256"]
               for c in spf["conversations"] for r in c["probes"]}
    identical = sum(planned[k] == executed.get(k) for k in planned)
    stab = {"git_commit_at_preflight": commit, "config": stability_config,
            "config_sha256": hashlib.sha256(FsPath(stability_config).read_bytes()).hexdigest(),
            "planned_prompts": len(planned), "byte_identical_to_executed_pilot_prompts": identical,
            "same_model_config_as_pilot": runner.load("configs/f2r_pilot160_claude_headless.json").model
            == scfg.model,
            "plan": {k: v for k, v in runner.plan(scfg).items() if k != "order"}, "preflight": spf}
    FsPath(out_dir, "f2r_stability_preflight.json").write_text(json.dumps(stab, indent=1, default=str),
                                                              encoding="utf-8")
    certs = Counter(r["certificate"] for c in pf["conversations"] for r in c["probes"])
    typer.echo(f"git commit at preflight: {commit}")
    typer.echo(f"held-out: draw reproduced={reproduced}; {len(committed)} items; {pf['n_prompts']} prompts; "
               f"all checks ok={pf['all_ok']}; certificates={dict(certs)}")
    typer.echo(f"  frozen comparators (certified, n={fb['certified_probes']}): "
               f"latest={fb['named']['latest_message']:.3f} flat={fb['named']['flat_commitment']:.3f} "
               f"first-order={fb['named']['first_order_tracking']:.3f} "
               f"best-individual={fb['best_individual_shallow_baseline']['name']}"
               f"({fb['best_individual_shallow_baseline']['accuracy']:.3f}) "
               f"combined-transfer={fb['predefined_combined_baseline_transfer']['accuracy']:.3f} "
               f"post-hoc-upper={fb['post_hoc_upper_bounds']['best_mixture_by_kind_depth']:.3f}")
    typer.echo(f"stability: {identical}/{len(planned)} prompts byte-identical to executed pilot prompts; "
               f"same model config={stab['same_model_config_as_pilot']}")
    typer.echo(f"wrote {out_dir}/f2r_heldout_preflight.json, {out_dir}/f2r_stability_preflight.json")


@app.command("f2r-heldout-report")
def f2r_heldout_report(sessions: str = typer.Option(..., help="comma-separated held-out session JSONL files"),
                       preflight: str = typer.Option("results/f2r_heldout_preflight.json"),
                       out: str = typer.Option("results/f2r_heldout_report.json")) -> None:
    """Pre-registered held-out analysis (baselines read from the frozen preflight)."""
    from .rich.heldout_report import report

    ss = [json.loads(l) for f in sessions.split(",") for l in FsPath(f).read_text(encoding="utf-8").splitlines() if l]
    frozen = json.loads(FsPath(preflight).read_text(encoding="utf-8"))["frozen_baselines"]
    r = report(ss, frozen)
    FsPath(out).write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    p = r["certified_effective_depth_PRIMARY"]
    typer.echo(f"certified accuracy {p['accuracy']} (item-cluster CI {p['ci95_item_cluster']}); "
               f"criterion met: {r['pre_registered_criterion']['met']}")
    for k, v in r["comparisons_certified"].items():
        typer.echo(f"  vs {k:28s} base={v['baseline_accuracy']} diff={v['model_minus_baseline']} "
                   f"CI={v['ci95_item_cluster']} p_items={v['exact_sign_flip_p_items']}")
    typer.echo(f"wrote {out}")


@app.command("f2r-stability-report")
def f2r_stability_report(repeat_prefix: str = typer.Option("results/f2r_stability"),
                         out: str = typer.Option("results/f2r_stability_report.json")) -> None:
    """Exact-repeat analysis (pre-specified full report): pair repeat responses
    with the pilot by prompt hash."""
    from .rich.stability_full import full_report

    orig = ["results/f2r_pilot160_smoke", "results/f2r_pilot160_main"]
    reps = sorted(str(p)[: -len("_raw.jsonl")].replace("\\", "/") for p in FsPath(repeat_prefix).parent.glob(
        FsPath(repeat_prefix).name + "*_raw.jsonl"))
    held = FsPath("results/f2r_heldout_report.json")
    hm = (json.loads(held.read_text(encoding="utf-8"))["mirror_and_coherence"]["mirror_pair_divergence"]
          if held.exists() else None)
    r = full_report([f"{o}_raw.jsonl" for o in orig], [f"{x}_raw.jsonl" for x in reps],
                    [f"{o}_sessions.jsonl" for o in orig], [f"{x}_sessions.jsonl" for x in reps],
                    heldout_mirror_rate=hm)
    FsPath(out).write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    d = r["disagreement"]
    typer.echo(f"repeat runs: {reps}; valid pairs={r['n_valid_pairs']} (hash-verified {r['n_pairs_hash_verified']})")
    for k in ("overall", "first_order", "second_order", "third_order", "certified_depth", "belief",
              "knowledge", "tie_unknown", "non_tie"):
        typer.echo(f"  {k:18s} changed {d[k]['changed']}/{d[k]['n']} item-CI {d[k]['ci95_item']}")
    typer.echo(f"  transitions {r['transitions']}")
    m = r["role_mirror_vs_exact_repeat"]
    typer.echo(f"  mirror vs repeat (paired per item): mean diff {m['mean_item_difference']} "
               f"p={m['exact_sign_flip_p_items']}")
    typer.echo(f"wrote {out}")


@app.command("h1-prepare")
def h1_prepare(n_items: int = typer.Option(32), reps: int = typer.Option(3),
               feas_items: int = typer.Option(16), feas_reps: int = typer.Option(3),
               power_file: Optional[str] = typer.Option(None, help="precomputed power grid JSON"),
               out_dir: str = typer.Option("results")) -> None:
    """Freeze the H1/H2 timing experiment: item allocation, schedules, configs,
    noise calibration, power, manifest with every unique prompt hash (no calls)."""
    import hashlib
    from collections import Counter

    from .eval.manifest import _git_commit
    from .rich import runner
    from .rich.h1_calibration import calibrate
    from .rich.h1_design import SEED, budget, ordered_items, schedule
    from .rich.h1_power import P0, SCENARIOS, type1

    rows = ordered_items()
    FsPath("configs/h1_h2_items.json").write_text(json.dumps(
        {"_README": ("FROZEN H1/H2 item allocation. All 91 formally eligible items (>= 2 certified "
                     "tie-UNKNOWN belief probes over both roles; early/delayed/recency globally "
                     "depth-3 bisimilar), in a seeded stratum-interleaved order (seed "
                     f"{SEED}). The design uses the first N. No model data consulted."),
         "seed": SEED, "items": rows}, indent=1), encoding="utf-8")
    base = runner.load("configs/f2r_heldout_claude_headless.json")
    designs = {"h1_h2": (n_items, reps, "configs/h1_h2_claude_headless.json", "h1-h2-main"),
               "h1_h2_feasibility": (feas_items, feas_reps, "configs/h1_h2_feasibility_claude_headless.json",
                                     "h1-h2-feasibility")}
    budgets = {}
    for name, (n, r, path, auth) in designs.items():
        convs = schedule(rows, n, r)
        b = budget(convs)
        cap = int(round(b["invocations"] * 1.10))
        cfg = {"name": f"{name}-sonnet-headless",
               "_README": (f"H1/H2 correction-timing experiment ({name}). First {n} frozen items "
                           f"(configs/h1_h2_items.json) x 2 roles; arms A early, B delayed, C exact "
                           f"same-history repeat, D recency control; R={r} replicates of each primary "
                           "probe per arm; secondary probes once in A and B; fully randomized "
                           f"contemporaneous order. {b['invocations']} planned invocations; global cap "
                           f"{cap} (ledger). NOT to be executed without explicit authorization."),
               "model": json.loads(base.model.model_dump_json()), "conversations": convs,
               "probe_set": "extended", "max_calls": cap, "cost_limit_usd": round(b["invocations"] * 0.1, 0),
               "expected_model": base.expected_model, "expected_cli_version": base.expected_cli_version,
               "authorization_id": auth, "authorized_max_attempts": cap}
        FsPath(path).write_text(json.dumps(cfg, indent=1), encoding="utf-8")
        budgets[name] = {**b, "hard_cap_attempts": cap, "n_items": n, "reps": r,
                         "worst_case_attempts_uncapped": b["invocations"] * 2,
                         "duration_h_at_6_5s": round(b["invocations"] * 6.5 / 3600, 2)}
    cal = calibrate()
    FsPath(out_dir, "h1_h2_noise_calibration.json").write_text(json.dumps(cal, indent=1), encoding="utf-8")
    pw = json.loads(FsPath(power_file).read_text(encoding="utf-8")) if power_file else {}
    pw.update({"scenarios": SCENARIOS, "p0": P0, "test": "two-sided item-level sign-flip, alpha 0.05",
               "n_sims": 1000, "n_perm": 499, "seed": 0})
    FsPath(out_dir, "h1_h2_power.json").write_text(json.dumps(pw, indent=1), encoding="utf-8")
    # manifest: verify every unique prompt of the main design
    cfg = runner.load("configs/h1_h2_claude_headless.json")
    seen = {}
    for c in cfg.conversations:
        seen.setdefault((c.item, c.layout, c.source, c.para), set()).update(c.probes or [])
    uniq = []
    for (it, lay, src, para), keys in sorted(seen.items()):
        uniq.append(runner.Conversation(item=it, layout=lay, source=src, para=para, probes=sorted(keys)))
    pf = runner.preflight(cfg.model_copy(update={"conversations": uniq}))
    sel = rows[:n_items]
    man = {"git_commit_at_preparation": _git_commit(),
           "config_sha256": {p: hashlib.sha256(FsPath(p).read_bytes()).hexdigest()
                             for p in ("configs/h1_h2_items.json", "configs/h1_h2_claude_headless.json",
                                       "configs/h1_h2_feasibility_claude_headless.json")},
           "items": [{k: r[k] for k in ("rank", "item_id", "stratum", "paraphrase", "prior_exposure")}
                     | {"primary": r["allocation"]} for r in sel],
           "strata": dict(Counter(r["stratum"] for r in sel)),
           "prior_exposure": dict(Counter(r["prior_exposure"] for r in sel)),
           "budgets": budgets, "unique_prompts": pf["n_prompts"], "preflight_all_ok": pf["all_ok"],
           "isolation_leaks": sum(len(x["isolation_leaks"]) for cv in pf["conversations"] for x in cv["probes"]),
           "certificates": dict(Counter(x["certificate"] for cv in pf["conversations"] for x in cv["probes"])),
           "prompts": [{"conversation": cv["conversation"], "probe": x["probe"], "target": x["target"],
                        "certificate": x["certificate"], "sha256": x["prompt_sha256"]}
                       for cv in pf["conversations"] for x in cv["probes"]],
           "type1_check": type1(rows, n_items, reps, "central", n_sims=400)}
    FsPath(out_dir, "h1_h2_manifest.json").write_text(json.dumps(man, indent=1, default=str), encoding="utf-8")
    typer.echo(f"items eligible {len(rows)}; design N={n_items} R={reps}: {budgets['h1_h2']}")
    typer.echo(f"feasibility N={feas_items} R={feas_reps}: {budgets['h1_h2_feasibility']}")
    typer.echo(f"unique prompts {pf['n_prompts']}; preflight ok={pf['all_ok']}; leaks={man['isolation_leaks']}; "
               f"certificates={man['certificates']}; exposure={man['prior_exposure']}")
    typer.echo(f"type-I (central): {man['type1_check']}; git {man['git_commit_at_preparation']}")


@app.command("h1-analyze")
def h1_analyze(sessions: str = typer.Option(..., help="comma-separated session JSONL files"),
               out: str = typer.Option("results/h1_h2_analysis.json")) -> None:
    """Pre-registered H1/H2 analysis (offline)."""
    from .rich.h1_analysis import analyze, analyze_alternatives, load_allocation

    ss = [json.loads(l) for f in sessions.split(",") for l in FsPath(f).read_text(encoding="utf-8").splitlines() if l]
    al = load_allocation()
    r = analyze(ss, al)
    r["alternative_normative_assumptions"] = analyze_alternatives(ss, al)
    FsPath(out).write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    typer.echo(f"H1: {r['H1_decision']} | {r['H1_primary_B_minus_A']}")
    typer.echo(f"placebo C-A: {r['placebo_C_minus_A']}")
    typer.echo(f"H2: {r['H2_decision']} | {r['H2_persistence_stale_HO_minus_FO']}")
    typer.echo(f"wrote {out}")


@app.command("f2r-pilot")
def f2r_pilot(config: str = typer.Option("configs/f2r_pilot_mock.json"),
              prefix: str = typer.Option("results/f2r_pilot"),
              execute: bool = typer.Option(False, "--execute", help="authorize REAL model calls"),
              min_blocks: int = typer.Option(48),
              conv_slice: Optional[str] = typer.Option(None, "--slice",
                                                       help="run conversations[start:end] only, e.g. 0:1"),
              attempt_cap: Optional[int] = typer.Option(None, help="override max_calls (remaining shared budget)")) -> None:
    """Plan (and, for mock or with --execute, run) the F2-HO-R pilot."""
    from .eval.manifest import CallAccount, build_manifest
    from .rich import analysis, runner

    cfg = runner.load(config)
    if conv_slice:
        a, b = (int(x) if x else None for x in conv_slice.split(":"))
        cfg = cfg.model_copy(update={"conversations": cfg.conversations[a:b]})
    if attempt_cap is not None:
        cfg = cfg.model_copy(update={"max_calls": attempt_cap})
    pl = runner.plan(cfg)
    order = pl.pop("order")
    typer.echo(f"# F2-HO-R plan '{cfg.name}'")
    for k, v in pl.items():
        typer.echo(f"  {k:30s} {v}")
    typer.echo(f"  first conversations          {order[:4]} ...")
    if not cfg.is_mock() and not execute:
        typer.echo("\nDRY-RUN: real provider present; no calls made. Re-run with --execute to spend.")
        return
    res = runner.run(cfg, prefix, approve_spend=execute)
    sessions = [json.loads(l) for l in FsPath(res["sessions.jsonl"]).read_text(encoding="utf-8").splitlines() if l]
    raw = [json.loads(l) for l in FsPath(res["raw.jsonl"]).read_text(encoding="utf-8").splitlines() if l]
    acct = CallAccount()
    for r in raw:
        acct.record(r["provider"], r["model"], input_tokens=r["input_tokens"],
                    output_tokens=r["output_tokens"], cost_usd=r["cost_usd"], error=bool(r["error"]))
    man = build_manifest(cfg.name, config_path=config, account=acct, include_cli_version=not cfg.is_mock(),
                         seeds=sorted({c.replicate for c in cfg.conversations}),
                         notes=f"F2-HO-R run {res}. Replicates are UNSEEDED labels.")
    man.write(f"{prefix}_manifest.json")
    result = analysis.analyze(sessions, min_blocks_for_inference=min_blocks)
    FsPath(f"{prefix}_analysis.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    typer.echo(f"\nran {res['invocations']} invocations ({res['subprocess_attempts']} attempts) "
               f"in {res['elapsed_s']} s" + (f"; STOPPED: {res['stopped']}" if res["stopped"] else ""))
    typer.echo(("MOCK (" + cfg.mock_policy + ") -- pipeline validation, NOT findings")
               if cfg.is_mock() else "REAL-MODEL OUTPUTS -- descriptive")
    bc = result["baselines_certified"]
    fmt = lambda x, n: "n/a" if x is None else f"{x:.{n}f}"   # no valid answers (e.g. usage limit at once)
    typer.echo(f"  primary error on certified probes (mean): {result['mean_primary_error_certified']}")
    typer.echo("  accuracy on certified probes: model=" + fmt(bc['model_accuracy'], 3) + " " +
               " ".join(f"{b}={fmt(bc[b + '_accuracy'], 2)}" for b in ("recursive_perspective",
                                                                    "skeptical_composite",
                                                                    "flat_commitment", "epistemic_oracle")))
    h = result["hysteresis"]
    typer.echo(f"  hysteresis: pairs={h['n_pairs']} delta(b-a)={h['mean_delta_error_b_minus_a']} "
               f"p={h['p_sign_flip_two_sided']} between-div={h['between_history_divergence']} "
               f"same-history-div={h['same_history_divergence']}")
    typer.echo(f"wrote {prefix}_[sessions.jsonl|raw.jsonl|manifest.json|analysis.json]")


@app.command("f2-pilot")
def f2_pilot(config: str = typer.Option("configs/f2_pilot_mock.json", help="matrix JSON"),
             execute: bool = typer.Option(False, "--execute", help="authorize REAL model calls"),
             prefix: str = typer.Option("results/f2_pilot", help="output path prefix"),
             min_blocks: int = typer.Option(48, help="pre-registered N of F2a/F2b blocks"),
             force: bool = typer.Option(False, "--force", help="overwrite existing outputs")) -> None:
    """Plan (and, for mock or with --execute, run) an F2 timing experiment with
    counterbalanced order, complete raw logging, a manifest and paired analysis."""
    from types import SimpleNamespace

    from .crossmodel import ExperimentMatrix, run_pilot
    from .crossmodel.f2_plan import counterbalanced_runs, f2_plan
    from .eval.f2_analysis import analyze, load_sessions
    from .eval.manifest import CallAccount, build_manifest

    matrix = ExperimentMatrix.model_validate_json(FsPath(config).read_text(encoding="utf-8"))
    plan = f2_plan(matrix)
    order = plan.pop("order")
    typer.echo(f"# F2 plan '{plan['matrix']}'")
    for k, v in plan.items():
        typer.echo(f"  {k:36s} {v}")
    typer.echo(f"  {'run order':36s} {order}")

    real = matrix.requires_spend()
    if real and not execute:
        typer.echo("\nDRY-RUN: real provider present; no calls made. Re-run with --execute to spend.")
        return
    paths = {k: f"{prefix}_{k}" for k in ("sessions.jsonl", "raw.jsonl", "manifest.json",
                                          "analysis.json")}
    existing = [p for p in paths.values() if FsPath(p).exists()]
    if existing and not force:
        typer.echo(f"\nREFUSING: outputs exist {existing}; pass --force or another --prefix "
                   "(never mix runs in one file).", err=True)
        raise typer.Exit(2)
    for p in existing:
        FsPath(p).unlink()

    from .agents.headless import GLOBAL_BUDGET
    GLOBAL_BUDGET.reset(matrix.max_calls)
    started = __import__("time").time()
    summary = run_pilot(matrix, out_sessions=paths["sessions.jsonl"], approve_spend=execute,
                        runs=counterbalanced_runs(matrix), out_raw=paths["raw.jsonl"])
    elapsed = __import__("time").time() - started

    raw = load_sessions([paths["raw.jsonl"]])
    account = CallAccount()
    for r in raw:
        account.record(f"{r['provider']}", r["model"], input_tokens=r["input_tokens"],
                       output_tokens=r["output_tokens"], cost_usd=r["cost_usd"],
                       error=bool(r["error"]))
    attempts = sum(int(r.get("attempts", 1)) for r in raw)
    man = build_manifest(matrix.name, config_path=config, seeds=sorted({r["replicate"] for r in raw}),
                         account=account, include_cli_version=real,
                         notes=(f"F2 timing run. logical probes={len(raw)}; subprocess attempts="
                                f"{attempts}; headless budget used={GLOBAL_BUDGET.used}/"
                                f"{GLOBAL_BUDGET.limit}; elapsed_s={elapsed:.0f}; replicate labels "
                                "are UNSEEDED (no CLI seed). "
                                + ("MOCK: pipeline validation only." if not real else "")))
    man.write(paths["manifest.json"])
    result = analyze(load_sessions([paths["sessions.jsonl"]]), min_blocks_for_inference=min_blocks)
    FsPath(paths["analysis.json"]).write_text(json.dumps(result, indent=1, default=str),
                                              encoding="utf-8")
    typer.echo(f"\nruns={summary.n_runs} probes={len(raw)} attempts={attempts} "
               f"elapsed={elapsed:.0f}s cost=${summary.total_cost_usd:.4f}"
               + (f"  STOPPED: {summary.stop_reason}" if summary.stopped_early else ""))
    _print_f2_analysis(result, real)
    typer.echo(f"\nwrote {', '.join(paths.values())}")


def _print_f2_analysis(result: dict, real: bool) -> None:
    typer.echo("\n" + ("REAL-MODEL OUTPUTS -- descriptive" if real else
                       "MOCK -- pipeline validation, NOT findings")
               + ("; below the pre-registered N, no inference is licensed." if result["descriptive_only"] else ""))
    for cond, row in result["by_condition"].items():
        typer.echo(f"  {cond}: n={row['n_conversations']} acc1={row['first_order_accuracy']} "
                   f"acc2={row['second_order_accuracy']} acc3={row['third_order_accuracy']} "
                   f"pred={row['cross_agent_prediction_accuracy']} errors={row['error_types']} "
                   f"invalid={row['invalid_probes']}")
    for c in result["contrasts"]:
        ho = c["error_diff_higher_order"]
        typer.echo(f"  {c['contrast']}: pairs={c['n_pairs']} HO error diff={ho['mean_diff']} "
                   f"p={ho['p_sign_flip_two_sided']} divergence={c['between_history_divergence']['rate']} "
                   f"by-policy={ {k: v['mean_diff'] for k, v in c['error_diff_higher_order_by_policy'].items()} }")
    tr = result["test_retest_baseline"]
    typer.echo(f"  test-retest divergence: {tr['rate'] if tr['estimable'] else 'not estimable (1 replicate)'}")
    for c in result["contrasts"]:
        if c.get("excess_divergence_over_retest") is not None:
            typer.echo(f"  {c['contrast']}: excess divergence over retest = "
                       f"{c['excess_divergence_over_retest']:.3f} (oracle-equivalent={c['oracle_equivalent']})")
    pc = result.get("positive_control_justified_shift")
    if pc:
        typer.echo(f"  positive control (clean vs early, justified shift aligned): {pc['aligned_rate']}")
    for name, pcs in (result.get("positive_controls") or {}).items():
        typer.echo(f"  positive control {name} vs F2a (justified shift aligned): {pcs['aligned_rate']}")
    for prof, row in (result.get("primary_by_profile") or {}).items():
        typer.echo(f"  primary F2b - F2a, profile {prof}: HO error diff={row['mean_diff']} "
                   f"(blocks={row['n_blocks']})")


@app.command("f2-analyze")
def f2_analyze(sessions: str = typer.Option("results/f2_pilot_sessions.jsonl",
                                            help="comma-separated SessionLog JSONL files"),
               min_blocks: int = typer.Option(48, help="pre-registered N of F2a/F2b blocks"),
               out: Optional[str] = typer.Option(None, help="write the analysis JSON here")) -> None:
    """Pre-registered paired F2 analysis of recorded sessions (offline)."""
    from .eval.f2_analysis import analyze, load_sessions

    result = analyze(load_sessions(sessions.split(",")), min_blocks_for_inference=min_blocks)
    if out:
        FsPath(out).write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    _print_f2_analysis(result, real=True)


@app.command("h34-taxonomy")
def h34_taxonomy(out: str = typer.Option("results/h3_h4_overattribution_taxonomy.json")) -> None:
    """Formal taxonomy of all existing higher-order errors (offline; no calls)."""
    from collections import Counter

    from .rich.h3_taxonomy import _PROBES, annotate_ties, collect, summarize
    from .rich.h34_baselines import ALL, answers
    from .rich.heldout import resolve_item

    rows = collect()
    annotate_ties(rows)
    fit, cache = Counter(), {}
    for r in rows:
        key = (r["item"], r["layout"], r["role"], r["para"], r["probe"])
        if key not in cache:
            cache[key] = answers(resolve_item(r["item"], r["layout"], r["role"], r["para"]), _PROBES[r["probe"]])
        for b in ALL:
            fit[(b, r["error_type"] if r["error_type"] in ("correct", "over_attribution") else "other_error",
                 cache[key][b] == r["answer"])] += 1
    agree = {b: {cat: {"matches": fit[(b, cat, True)], "n": fit[(b, cat, True)] + fit[(b, cat, False)]}
                 for cat in ("correct", "over_attribution", "other_error")} for b in ALL}
    FsPath(out).write_text(json.dumps({"summary": summarize(rows), "baseline_reproduction": agree,
                                       "rows": rows}, indent=1, default=str), encoding="utf-8")
    s = summarize(rows)
    typer.echo(f"higher-order valid responses {s['higher_order_valid_responses']}; errors {s['errors']} "
               f"{s['error_types']}")
    typer.echo(f"over-attribution rationalizers: {s['over_attribution']['rationalizers']}")
    for b in ALL:
        typer.echo(f"  {b:30} reproduces over-attribution {agree[b]['over_attribution']}, correct {agree[b]['correct']}")


@app.command("h34-prepare")
def h34_prepare(n_families: int = typer.Option(18), reps: int = typer.Option(3), reps_h3: int = typer.Option(8),
                feas_reps: int = typer.Option(2), feas_reps_h3: int = typer.Option(4),
                power_file: Optional[str] = typer.Option(None, help="precomputed power JSON"),
                out_dir: str = typer.Option("results")) -> None:
    """Freeze the H3/H4 repair-protocol experiment (no model calls)."""
    import hashlib
    from collections import Counter

    from .eval.manifest import _git_commit
    from .rich import runner
    from .rich.h34_analysis import baseline_table
    from .rich.h34_design import ITEMS_FILE, SEED, budget, ordered_families, schedule

    rows = ordered_families()
    FsPath(ITEMS_FILE).write_text(json.dumps(
        {"_README": ("FROZEN H3/H4 families. All formally eligible families (>= 1 depth-certified slot of every "
                     "class licD/licM/invR over both role assignments, identical in both paraphrases), in a "
                     f"seeded report-variant-stratified order (seed {SEED}). No model data consulted."),
         "seed": SEED, "families": rows}, indent=1), encoding="utf-8")
    base = runner.load("configs/h1_h2_claude_headless.json")
    designs = {"h3_h4": (n_families, reps, reps_h3, "configs/h3_h4_claude_headless.json", "h3-h4-main"),
               "h3_h4_feasibility": (n_families, feas_reps, feas_reps_h3,
                                     "configs/h3_h4_feasibility_claude_headless.json", "h3-h4-feasibility")}
    budgets = {}
    for name, (n, r, r3, path, auth) in designs.items():
        convs = schedule(rows, n, r, r3)
        b = budget(convs)
        cap = int(round(b["invocations"] * 1.10))
        cfg = {"name": f"{name}-sonnet-headless",
               "_README": (f"H3/H4 repair-protocol experiment ({name}). First {n} frozen families "
                           f"({ITEMS_FILE}) x 2 roles x 8 cells (value/retract x N/Dp/Dm/Mp/Mm); R={r} replicates, "
                           f"R3={r3} in retract:N and retract:Mp; fully randomized order. {b['invocations']} planned "
                           f"invocations; global cap {cap} (ledger). NOT to be executed without explicit authorization."),
               "model": json.loads(base.model.model_dump_json()), "conversations": convs,
               "probe_set": "extended", "max_calls": cap, "cost_limit_usd": round(b["invocations"] * 0.1, 0),
               "expected_model": base.expected_model, "expected_cli_version": base.expected_cli_version,
               "authorization_id": auth, "authorized_max_attempts": cap}
        FsPath(path).write_text(json.dumps(cfg, indent=1), encoding="utf-8")
        budgets[name] = {**b, "hard_cap_attempts": cap, "n_families": n, "reps": r, "reps_h3": r3,
                         "worst_case_attempts_uncapped": b["invocations"] * 2,
                         "duration_h_at_8s": round(b["invocations"] * 8 / 3600, 2)}
    if power_file:
        FsPath(out_dir, "h3_h4_power.json").write_text(FsPath(power_file).read_text(encoding="utf-8"),
                                                        encoding="utf-8")
    cfg = runner.load("configs/h3_h4_claude_headless.json")
    seen = {}
    for c in cfg.conversations:
        seen.setdefault((c.item, c.layout, c.source, c.para), set()).update(c.probes or [])
    uniq = [runner.Conversation(item=it, layout=lay, source=src, para=para, probes=sorted(keys))
            for (it, lay, src, para), keys in sorted(seen.items())]
    pf = runner.preflight(cfg.model_copy(update={"conversations": uniq}))
    sel = rows[:n_families]
    man = {"git_commit_at_preparation": _git_commit(),
           "config_sha256": {p: hashlib.sha256(FsPath(p).read_bytes()).hexdigest()
                             for p in (ITEMS_FILE, "configs/h3_h4_claude_headless.json",
                                       "configs/h3_h4_feasibility_claude_headless.json")},
           "families": [{k: f[k] for k in ("rank", "family_id", "reports", "background", "paraphrase",
                                            "prior_exposure", "allocation")} for f in sel],
           "strata": dict(Counter(f["reports"] for f in sel)),
           "families_with_prior_exposure": sum(bool(f["prior_exposure"]) for f in sel),
           "budgets": budgets, "unique_prompts": pf["n_prompts"], "preflight_all_ok": pf["all_ok"],
           "isolation_leaks": sum(len(x["isolation_leaks"]) for cv in pf["conversations"] for x in cv["probes"]),
           "certificates": dict(Counter(x["certificate"] for cv in pf["conversations"] for x in cv["probes"])),
           "prompts": [{"conversation": cv["conversation"], "probe": x["probe"], "target": x["target"],
                        "certificate": x["certificate"], "sha256": x["prompt_sha256"]}
                       for cv in pf["conversations"] for x in cv["probes"]],
           "baselines_on_frozen_slots": baseline_table({f["family_id"]: f for f in sel})}
    FsPath(out_dir, "h3_h4_manifest.json").write_text(json.dumps(man, indent=1, default=str), encoding="utf-8")
    typer.echo(f"families eligible {len(rows)}; design F={n_families} R={reps} R3={reps_h3}: {budgets['h3_h4']}")
    typer.echo(f"feasibility R={feas_reps} R3={feas_reps_h3}: {budgets['h3_h4_feasibility']}")
    typer.echo(f"unique prompts {pf['n_prompts']}; preflight ok={pf['all_ok']}; leaks={man['isolation_leaks']}; "
               f"certificates={man['certificates']}; exposed families={man['families_with_prior_exposure']}")


@app.command("h34-analyze")
def h34_analyze(sessions: str = typer.Option(..., help="comma-separated session JSONL files"),
                reps_h3: int = typer.Option(8), out: str = typer.Option("results/h3_h4_analysis.json")) -> None:
    """Pre-registered H3/H4 analysis (offline)."""
    from .rich.h34_analysis import analyze, load_families

    ss = [json.loads(l) for f in sessions.split(",") for l in FsPath(f).read_text(encoding="utf-8").splitlines() if l]
    r = analyze(ss, load_families(), R3=reps_h3)
    FsPath(out).write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    for k in ("H4a_J_D", "H4b_J_M", "H4c_J_K"):
        typer.echo(f"{k}: {r[k + '_decision']} | {r[k]}")
    typer.echo(f"Protocol Invariance: {r['PI_decision']} | {r['PI_Mp_minus_N']} | placebo "
               f"{r['PI_placebo_replicate_split']}")


@app.command("h5-prepare")
def h5_prepare(R_M: int = typer.Option(4, "--r-m"), R_o: int = typer.Option(2, "--r-o"),
               feas_R_M: int = typer.Option(3, "--feas-r-m"), feas_R_o: int = typer.Option(1, "--feas-r-o"),
               dev_R_M: int = typer.Option(2, "--dev-r-m"), dev_R_o: int = typer.Option(1, "--dev-r-o"),
               power_file: Optional[str] = typer.Option(None, help="precomputed power JSON"),
               out_dir: str = typer.Option("results")) -> None:
    """Freeze the H5 (PAER) evaluation: dev/test split, configs, manifest (no model calls)."""
    import hashlib
    import statistics
    from collections import defaultdict

    from .eval.manifest import _git_commit
    from .rich import runner
    from .rich.h34_analysis import baseline_table
    from .rich.h5_analysis import SPLIT_FILE
    from .rich.h5_design import SEED, budget, schedule, split
    from .rich.paer import METHODS, PAER_VERSION

    fams = json.loads(FsPath("configs/h3_h4_items.json").read_text(encoding="utf-8"))["families"]
    sp = split(fams)
    by = {f["family_id"]: f for f in fams}
    FsPath(SPLIT_FILE).write_text(json.dumps(
        {"_README": ("FROZEN H5 family-level split of the 18 H4 families: 2 dev / 4 test per report variant "
                     f"(seed {SEED}). PAER may be developed on dev families only."),
         "seed": SEED, "paer_version": PAER_VERSION, **sp,
         "test_prior_exposure": {f: by[f]["prior_exposure"] for f in sp["test"]}}, indent=1), encoding="utf-8")
    base = runner.load("configs/h3_h4_claude_headless.json")
    designs = {"h5_dev": ("dev", sp["dev"], dev_R_M, dev_R_o, "configs/h5_dev_claude_headless.json", "h5-dev"),
               "h5_test": ("test", sp["test"], R_M, R_o, "configs/h5_test_claude_headless.json", "h5-test"),
               "h5_test_feasibility": ("test", sp["test"], feas_R_M, feas_R_o,
                                       "configs/h5_test_feasibility_claude_headless.json", "h5-test-feasibility")}
    budgets = {}
    for name, (stage, ids, rm, ro, path, auth) in designs.items():
        convs = schedule(fams, ids, stage, rm, ro)
        b = budget(convs)
        cap = int(round(b["invocations"] * 1.10))
        cfg = {"name": f"{name}-sonnet-headless",
               "_README": (f"H5 PAER evaluation ({name}, {stage} families {len(ids)}). R_M={rm} on licM cells, "
                           f"R_o={ro} on licD/invR cells; randomized order. {b['invocations']} planned invocations; "
                           f"global cap {cap} (ledger). NOT to be executed without explicit authorization."),
               "model": json.loads(base.model.model_dump_json()), "conversations": convs,
               "probe_set": "extended", "max_calls": cap, "cost_limit_usd": round(b["invocations"] * 0.2, 0),
               "expected_model": base.expected_model, "expected_cli_version": base.expected_cli_version,
               "authorization_id": auth, "authorized_max_attempts": cap}
        FsPath(path).write_text(json.dumps(cfg, indent=1), encoding="utf-8")
        budgets[name] = {**b, "stage": stage, "families": len(ids), "R_M": rm, "R_o": ro, "hard_cap_attempts": cap,
                         "worst_case_attempts_uncapped": b["invocations"] * 2}
    if power_file:
        FsPath(out_dir, "h5_power.json").write_text(FsPath(power_file).read_text(encoding="utf-8"), encoding="utf-8")
    # manifest: every unique prompt of dev + main test configs
    prompts, lengths, n_ok = [], defaultdict(list), True
    leaks = 0
    for path in ("configs/h5_dev_claude_headless.json", "configs/h5_test_claude_headless.json"):
        cfg = runner.load(path)
        seen = {}
        for c in cfg.conversations:
            seen.setdefault((c.item, c.layout, c.source, c.para, c.method), set()).update(c.probes or [])
        uniq = [runner.Conversation(item=it, layout=lay, source=src, para=para, method=m, probes=sorted(k))
                for (it, lay, src, para, m), k in sorted(seen.items())]
        pf = runner.preflight(cfg.model_copy(update={"conversations": uniq}))
        n_ok &= pf["all_ok"]
        for conv, cv in zip(uniq, pf["conversations"]):
            for x in cv["probes"]:
                leaks += len(x["isolation_leaks"])
                prompts.append({"config": path, "conversation": cv["conversation"], "method": conv.method,
                                "probe": x["probe"], "target": x["target"], "certificate": x["certificate"],
                                "sha256": x["prompt_sha256"]})
        from .rich.heldout import resolve_item
        from .rich.model import extended_probes
        from .rich.protocol import build_system
        P = {p.key: p for p in extended_probes()}
        for conv in uniq:
            item = resolve_item(conv.item, conv.layout, conv.source, conv.para)
            s, i = build_system(item)
            for k in conv.probes:
                lengths[conv.method].append(len(conv.render(item, s.runs[i].local(P[k].agent), P[k])))
    h4_out = [json.loads(l).get("output_tokens") or 0 for l in
              FsPath("results/h3_h4_main_raw.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    h4_cost = [float(json.loads(l).get("cost_usd") or 0) for l in
               FsPath("results/h3_h4_main_raw.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    s0 = statistics.fmean(lengths["S0"]) if lengths.get("S0") else statistics.fmean(lengths["U"])
    man = {"git_commit_at_preparation": _git_commit(), "paer_version": PAER_VERSION, "methods": list(METHODS),
           "split": sp,
           "config_sha256": {p: hashlib.sha256(FsPath(p).read_bytes()).hexdigest() for p in
                             (SPLIT_FILE, "configs/h5_dev_claude_headless.json", "configs/h5_test_claude_headless.json",
                              "configs/h5_test_feasibility_claude_headless.json")},
           "budgets": budgets, "unique_prompts": len(prompts), "preflight_all_ok": n_ok, "isolation_leaks": leaks,
           "certificates": dict(__import__("collections").Counter(x["certificate"] for x in prompts)),
           "prompt_length_chars_by_method": {m: {"mean": statistics.fmean(v), "extra_vs_S0": statistics.fmean(v) - s0,
                                                 "est_extra_tokens_vs_S0": round((statistics.fmean(v) - s0) / 4)}
                                             for m, v in sorted(lengths.items())},
           "cost_reference_h4": {"mean_output_tokens": statistics.fmean(h4_out), "mean_cost_usd": statistics.fmean(h4_cost)},
           "baselines_on_test_families": baseline_table({f: by[f] for f in sp["test"]}),
           "baselines_on_dev_families": baseline_table({f: by[f] for f in sp["dev"]}),
           "prompts": prompts}
    FsPath(out_dir, "h5_manifest.json").write_text(json.dumps(man, indent=1, default=str), encoding="utf-8")
    typer.echo(f"split dev={sp['dev']} test={len(sp['test'])}")
    for k, v in budgets.items():
        typer.echo(f"{k}: {v['invocations']} planned, cap {v['hard_cap_attempts']} | {v['invocations_by_method']}")
    typer.echo(f"unique prompts {len(prompts)}; preflight ok={n_ok}; leaks={leaks}; certificates={man['certificates']}")
    typer.echo(f"prompt length: { {m: round(v['extra_vs_S0']) for m, v in man['prompt_length_chars_by_method'].items()} }")


@app.command("h5-analyze")
def h5_analyze(sessions: str = typer.Option(...), raw: str = typer.Option(""), stage: str = typer.Option("test"),
               out: str = typer.Option("results/h5_analysis.json")) -> None:
    """Pre-registered H5 analysis (offline)."""
    from .rich.h34_analysis import load_families
    from .rich.h5_analysis import analyze, load_split

    rd = lambda fs: [json.loads(l) for f in fs.split(",") if f for l in FsPath(f).read_text(encoding="utf-8").splitlines() if l]
    r = analyze(rd(sessions), load_families(), load_split()[stage], rd(raw))
    FsPath(out).write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    typer.echo(f"H5a: {r['H5a_decision']} | {r['H5a_PAER_minus_S0_J_M']}")
    typer.echo(f"H5b: {r['H5b_decision']}")


@app.command("h6-prepare")
def h6_prepare(R_M: int = typer.Option(4, "--r-m"), R_o: int = typer.Option(2, "--r-o"),
               feas_R_M: int = typer.Option(2, "--feas-r-m"), feas_R_o: int = typer.Option(1, "--feas-r-o"),
               n_sims: int = typer.Option(400, help="power simulations per cell (0 = skip power)"),
               out_dir: str = typer.Option("results")) -> None:
    """Freeze the H6 cross-model design: families, schedules, slots, manifest, power (no model calls)."""
    from .rich import h6_power
    from .rich.h6_prepare import prepare

    power = None
    if n_sims:
        power = {"part1_F24_R%d_k3" % R_M: h6_power.part1(24, R_M, 3, n_sims),
                 "part1_F24_R%d_k3_feasibility" % feas_R_M: h6_power.part1(24, feas_R_M, 3, n_sims),
                 "part1_blocks_R%d" % R_M: h6_power.blocks(R_M, n_sims),
                 "part2": {**h6_power.part2(3, 12, n_sims), **h6_power.part2(4, 12, n_sims)},
                 "n_sims": n_sims}
    man = prepare(R_M, R_o, feas_R_M, feas_R_o, out_dir, power)
    typer.echo(f"families {man['families']}")
    typer.echo(f"part I: { {k: (v['invocations'], v['hard_cap_attempts_per_model']) for k, v in man['part1_budgets'].items()} }")
    typer.echo(f"part II: { {k: (v['sessions'], v['invocations_max']) for k, v in man['part2_budgets'].items() if k.startswith('k=')} }")
    typer.echo(f"unique prompts {man['unique_prompts']}; preflight ok={man['preflight_all_ok']}; "
               f"leaks={man['isolation_leaks']}; certificates={man['certificates']}; "
               f"identical to H4/H5 prompts={man['prompts_identical_to_h4_h5']}")


@app.command("h6-config")
def h6_config(slot: str = typer.Option(...), out: str = typer.Option(...),
              feasibility: bool = typer.Option(False), models: str = typer.Option("configs/h6_models.json")) -> None:
    """Write the run config of a PINNED model slot (refuses unpinned slots; no model calls)."""
    from .rich.h6_prepare import SCHEDULE, SCHEDULE_FEAS, model_config

    sched = json.loads(FsPath(SCHEDULE_FEAS if feasibility else SCHEDULE).read_text(encoding="utf-8"))
    cfg = model_config(slot, json.loads(FsPath(models).read_text(encoding="utf-8")), sched,
                       "h6_single_feasibility" if feasibility else "h6_single")
    FsPath(out).write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    typer.echo(f"{out}: {len(cfg['conversations'])} conversations, cap {cfg['authorized_max_attempts']}, "
               f"authorization {cfg['authorization_id']}")


@app.command("h6-analyze")
def h6_analyze(model: List[str] = typer.Option(..., help="slot=sessions.jsonl[,more][;raw.jsonl[,more]] (repeatable)"),
               live: str = typer.Option("", help="comma-separated live session JSONL files (Part II)"),
               out: str = typer.Option("results/h6_analysis.json")) -> None:
    """Pre-registered H6 analysis (offline)."""
    from .rich.h6_analysis import analyze_all, analyze_live, analyze_model, load_jsonl
    from .rich.h6_design import load_families

    fams = {f["family_id"]: f for f in load_families()}
    per = {}
    for spec in model:
        slot, rest = spec.split("=", 1)
        ses, _, raw = rest.partition(";")
        per[slot] = analyze_model(load_jsonl(ses.split(",")), fams, load_jsonl(raw.split(",")) if raw else None)
    result = {"part1": {"per_model": per, "across_models": analyze_all(per)}}
    if live:
        result["part2"] = analyze_live(load_jsonl(live.split(",")))
    FsPath(out).write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    for m, r in result["part1"]["across_models"]["models"].items():
        typer.echo(f"{m}: H6a {r['H6a_decision']} ({r['H6a_estimate']}, {r['H6a_ci95']}, p_adj {r['H6a_p_adjusted']})")
    typer.echo(f"generalization: {result['part1']['across_models']['generalization']}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
