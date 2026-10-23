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
from typing import Optional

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


def main() -> None:
    app()


if __name__ == "__main__":
    main()
