# Epistemic Hysteresis in LLM Agents

Diploma thesis project (FINKI, UKIM).

The question I wanted to answer: when two LLM agents get wrong information and later a correction, do they fix not only what *they* believe, but also what they think the *other* agent believes? Or does some of the wrong belief "stick" (hysteresis)?

To check the answers I wrote a symbolic oracle that computes the correct nested beliefs ("A believes that B believes X") for any history of events. Every model answer is compared against it.

## What is in the repo

```
src/epistemic_hysteresis/
  formal/      the oracle (belief states, events, belief revision)
  scenarios/   scenario definitions and conditions C0-C3
  agents/      model adapters (Claude Code, Codex CLI, HTTP APIs, mock)
  eval/        metrics and scoring
  crossmodel/  running pairs of different models
  rich/        experiment designs, power analysis and analysis for H1-H8
scripts/       prepare / run / verify / analyze scripts for each experiment
tests/         pytest tests (all offline)
configs/       experiment configs
results/       raw model outputs (.jsonl), manifests and analysis results
docs/          pre-registrations, deviation logs and results for each hypothesis
paper/figures/ figures for every experiment
papers/figs/   figures used in the thesis
```

## Setup

Python 3.11 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e .
pip install pytest
```

Run the tests (no API keys needed, everything is offline):

```bash
pytest
```

Some basic commands:

```bash
eh check                                   # oracle matches all hand-checked scenarios
eh demo                                    # small example across conditions C0-C3
eh oracle S5_private_correction_justified_lag
eh score S5_private_correction_justified_lag --style naive_first_order
```

## Models

- **Claude Sonnet 5.5**, called through Claude Code in headless mode (`claude -p`)
- **GPT-6 Astra**, called through the Codex CLI

Every call is stateless and gets a scripted history, so the oracle knows the correct answer for each question.

## How an experiment is run

Every hypothesis goes through the same steps:

1. **prepare**: generates the scenarios, config and a manifest with hashes of the code and prompts
2. **verify**: offline checks with a mock model (the analysis has to give the expected result)
3. **run**: real model calls, with a hard limit on the number of calls
4. **analyze**: the pre-registered analysis (bootstrap CIs over scenario families, sign-flip tests, Holm correction)

Example for H3-R:

```bash
python scripts/h3r_verify.py
python scripts/h3r_run.py --slot gpt_astra --prefix results/h3r_gpt_astra_s1 --execute
python scripts/h3r_analyze.py
```

The design of each experiment is written down before running it (`docs/*_preregistration.md`). Everything that changed during a run is noted in `docs/*_deviation_log.md`.

## Hypotheses and results

| | hypothesis | result | details |
|---|---|---|---|
| H1 | path dependence | not supported | `docs/h1_h2_results.md` |
| H2 | higher-order errors persist more than first-order | not supported | `docs/h1_h2_results.md` |
| H3 | sensitivity to the order of updates | no unjustified order effect in either model; GPT under-tracks legitimate order changes (T = 0.51), Claude does not (T = 0.93) | `docs/h3r_results.md` |
| H4 | explicit acknowledgment helps | supported | `docs/h3_h4_results.md` |
| H5 | provenance-aware repair (PAER) | supported for Claude | `docs/h5_results.md` |
| H6 | different model pairs | see results | `docs/h6_part1_results.md`, `docs/h6_part2_results.md` |
| H7 | memory | prepared, not run yet | `docs/h7_preregistration.md` |
| H8 | deeper nested beliefs | see results | `docs/h8_gpt_results.md`, `docs/h8r_results.md`, `docs/h8v_results.md` |

All results are about the models' *answers* in this setup, not about what happens inside the models.
