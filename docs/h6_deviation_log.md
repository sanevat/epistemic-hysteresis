# H6 (cross-model generalization) — Deviation & Event Log

Per `docs/h6_preregistration.md`, every deviation is recorded here **before**
analysis. Absence of an entry means the frozen protocol was followed exactly.

## Preparation — 2026-11-11 (no model calls)

- Design, families, schedules, analysis and power frozen in Git. No model was
  called for H6; no H6 authorization exists.
- New-model slots (`gpt`, `gemini`, `open`) are unpinned: identifiers, dated
  snapshots, prices and cost limits are null in `configs/h6_models.json`.
- Changes to shared code are additive and leave every earlier prompt unchanged
  (the H4/H5 manifest hash tests pass): four new vocabularies in
  `rich/protocol.py`, H6 item resolution in `rich/heldout.py`, method dispatch
  through `rich/h6_methods.py` in `rich/runner.py`, two HTTP providers in
  `agents/providers.py`. `rich/paer.py` is byte-identical to `70cf82d`.

## Stage 0 (pin and smoke) — GPT slot, 2026-11-16 (authorized by the user: 3-call smoke)

- **Deviation (access path):** GPT is run through the Codex CLI in headless mode
  (`codex exec --json`, ChatGPT subscription login, provider `codex_headless`,
  `agents/codex_headless.py`) instead of the pre-registered metered
  `openai_http` slot. Requested by the user. The frozen `configs/h6_models.json`
  is unchanged; the new slot `gpt_codex` lives in `configs/h6_models_codex.json`.
- **Pinned:** `gpt-6-astra` ("Frontier intelligence for the most demanding work"
  in `codex debug models`), `model_reasoning_effort = "medium"`, codex-cli 0.167.2.
- **Isolation:** empty temp cwd, `--ephemeral`, `--ignore-user-config`,
  `--ignore-rules`, read-only sandbox, web search off, every tool-bearing
  feature disabled; any tool item in the event stream is recorded as an error.
  `OPENAI_API_KEY` / `CODEX_API_KEY` stripped (no silent metered billing). The
  H6 system text is sent as `developer_instructions`.
- **Validity notes (not removable):** (1) the model also sees Codex's own
  harness prompt (~22k chars: agent persona, built-in skill list, multi-agent
  role text that `--disable multi_agent` does not remove), as the Claude anchor
  sees Claude Code's; (2) `codex exec --json` does not report the serving model,
  so `model_version` is the requested id and the drift gate can check only the
  request, not the server.
- **Smoke attempt 1** (`h6-smoke-gpt_codex`, conversations 0–2 of the frozen
  Stage I order): 2 process launches, **0 model calls**. The npm `codex.CMD`
  shim passed arguments through cmd.exe, which read `<value>` in the system
  text as a redirection ("The system cannot find the file specified"). Fixed:
  the adapter runs `node …/@openai/codex/bin/codex.js` directly; verified with
  `codex debug prompt-input` (no model call) that the system text arrives intact.
- **Smoke attempt 2** (`h6-smoke-gpt_codex-r2`): 2 launches, **0 answers**: the
  ChatGPT account's usage limit was reached ("try again at Nov 18th, 2026
  9:36 AM"). The adapter now stops immediately on quota errors instead of
  retrying. **Smoke not passed; Stage I for GPT is blocked** until the limit
  resets (or the plan is upgraded) and a new smoke passes.
- Smoke records (`results/h6_smoke_gpt_codex*`) are excluded from every analysis.
- Quota note for planning: Stage I is 3,456 calls (cap 3,801) per model; a
  ChatGPT plan whose limit is reached at the first call cannot carry it.

## Stage I (Part I, single-model) — not authorized

## Stage II (Part II, two-agent) — not authorized
