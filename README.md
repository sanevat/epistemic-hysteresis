# Epistemic Hysteresis in Language Model Agents

A reproducible research instrument for studying **higher-order belief dynamics,
misinformation retraction/correction, and epistemic recovery** in two interacting
LLM agents, grounded in a **deterministic symbolic reference model**.

> This is research infrastructure, not a chatbot. It is designed to let the
> central hypotheses be **falsified**. No result here is an empirical finding
> about real language models; the symbolic oracle and mock agents validate the
> *measurement instrument*, and real-LLM experiments are a Phase-2 task.

**Central question.** Can two LLM agents recover correct factual beliefs after
explicit correction while retaining *unjustified* incorrect beliefs about what
the other agent believes?

## Why a symbolic oracle

Standard public-announcement logic is **factive S5** (MindGames, EMNLP-F 2023):
false information and belief recovery cannot even be expressed. We instead use a
**doxastic, non-factive K45** model (false beliefs representable, à la Lorini et
al. KR 2022) with **provenance-ranked belief revision**. The oracle computes the
*justified* nested belief state for any history, so we can distinguish
**justified history dependence** from **unjustified hysteresis** — and grade LLMs
against the normative answer. See `docs/formal_semantics.md`.

## Quickstart

```bash
python -m venv .venv && . .venv/Scripts/activate      # (Windows Git Bash)
pip install -e .                                       # pydantic + typer; pytest for dev
pip install pytest

# run the offline test suite (no API keys needed)
pytest                        # 42 tests

# verify the oracle reproduces every hand-verified scenario
eh check

# the folder example across C0–C3 with a formal equivalence analysis
eh demo

# inspect one scenario / score mock agents / export results
eh oracle S5_private_correction_justified_lag
eh score  S5_private_correction_justified_lag --style naive_first_order
eh export                     # -> results/oracle_answers.jsonl

# two-agent session: message delivery + isolation + non-invasive probes
eh session C2_explicit_retraction --style-b naive_first_order

# cross-model family protocol (RQ5/H6), ALL-MOCK and zero-cost by default
eh crossmodel-config          # write configs/crossmodel_default.json
eh crossmodel --trials 30     # run matrix, print family/scaling/H6 summary

# C0–C3 pilot: mock (free) by default; real needs --execute + a budget
eh pilot                                          # mock pilot
eh pilot --config configs/pilot_real_template.json  # dry-run (no spend)
```

`eh demo` shows the core phenomenon: under private correction (C1/C2) the oracle
says "A believes B believes = RED" is **justified** (A has no confirmation B was
corrected); only mutual acknowledgment (C3) restores common belief and recovers
equivalence with the clean baseline C0.

## Layout

```
src/epistemic_hysteresis/
  formal/     language, events, belief_state, transitions, oracle, provenance
  scenarios/  schema (pydantic), C0–C3 conditions, hand-verified library
  agents/     Agent protocol, isolation, mock, prompting, controller, providers
  eval/       metrics + scenario/agent scoring runner
  crossmodel/ model specs, pairing, matrix, batch runner, pilot, stats (H6)
  cli.py      list-scenarios | oracle | check | demo | score | export |
              crossmodel-config | crossmodel | session | pilot
tests/        71 tests (language, belief state, transitions, oracle, scenarios,
              isolation, metrics, properties, crossmodel, phase2)
docs/         research_specification, literature_matrix, novelty_risks,
              formal_semantics, formal_audit, experimental_design,
              implementation_status
configs/      crossmodel_default.json, pilot_real_template.json
papers/       pointer to the reference corpus (PDFs not committed)
```

### Cross-model protocol (RQ5 / H6)

Five+ labeled model families (GPT, Claude, Gemini, Qwen, Llama/DeepSeek) as an
experimental factor — **not** an architecture claim. Homogeneous & heterogeneous
pairs, both role orders (directional effects), open-weight scaling (qwen 7B/72B),
repeated seeds with bootstrap CIs, a permutation test for **H6** (homogeneous vs
heterogeneous recovery — falsifiable, no assumed improvement), and tracked
tokens/cost/latency/versions. **Infrastructure-first:** the default matrix is
all-mock and runs offline; real API runs require an explicit positive
`cost_limit_usd` or the runner refuses to spend.

## Design commitments

- **Offline-first.** The formal core is pure standard library; the full test
  suite runs with no third-party deps beyond pytest and **no API keys**.
- **No secrets in source.** LLM credentials are read from environment variables
  named in `LLMConfig.api_key_env` only.
- **Reproducible & deterministic.** Scenarios build deterministically; events
  carry ids/timestamps/seeds; `RunRecord` logs prompt/output/model/settings.
- **Honest accounting.** Mock outputs are never presented as model findings;
  semantics restrictions (R1–R4) and UNAVAILABLE references are stated openly.

See `docs/implementation_status.md` for what is done, what is not, and the next
task.
