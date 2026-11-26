# H3 — Deviation Log

Every deviation from `docs/h3_preregistration.md` is recorded here BEFORE any analysis.

| date | stage | deviation | reason | effect on analysis |
|---|---|---|---|---|
| 2026-11-25 | authorization | The user authorized the pre-registered **feasibility option** only (`h3f-gpt_astra` first, then `h3f-claude`; cap 396 attempts each). The full design is not authorized. | user decision | H3c is not run; H3a/H3b are estimated on 12 families with R = 1 and labelled as a feasibility stage (pre-registration §5). |
| 2026-11-25 | invocation route (not a deviation of the design) | `scripts/h3_run.py` maps a slot to the full config; the feasibility config is selected by passing `--config configs/h3f_<slot>.json` after `--slot`, which the frozen runner forwards to `h6_part1_run.py` (argparse keeps the last `--config`). The h3f configs are hashed in the manifest and checked by the guard. | no frozen file changed | none |
| 2026-11-25 | GPT stage | Run detached with the H8 Codex watchdog (`scripts/codex_watchdog.py`, same defaults as H8). | Codex stalls on Windows (H6/H8 experience) | none (the watchdog never re-sends a prompt) |
| 2026-11-26 | planning (not a deviation of the frozen design) | A separately labelled reduced confirmatory execution **H3-R** is proposed (`docs/h3r_execution_plan.md`): the 24 frozen families, R = 2, all arms, with `on` probed only at the contrast depth (1,920 calls/model, cap 2,112; ids `h3r-<slot>`; replicate ids 10/11/110/111). The frozen full design is unchanged. Not authorized. | user request: smallest statistically defensible execution | if run: H3-R is analysed with the frozen `h3_analysis.py` on new calls only; depth localization is not estimable |
