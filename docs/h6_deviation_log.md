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
- **Re-pin (user request, same day):** `gpt-6-astra` → `gpt-6-luna` ("Fast and
  affordable model for easier tasks"), effort still `medium`, to fit the
  ChatGPT Plus limit. No `gpt-6-astra` call had returned an answer. This departs
  from the pre-registered "current OpenAI flagship reasoning model": a GPT
  result from H6 is about a small current-generation GPT, not the flagship.
- **Smoke attempt 3** (`h6-smoke-gpt_codex-r3`, `gpt-6-luna`): 3 launches,
  1 attempt each, **0 answers**: the same usage-limit message. The limit is
  account-wide, not per model. Smoke not passed.
- **Runner change (usage-limit stop), before any H6 answer:** smoke attempt 3
  showed that a quota error made the runner move on to the next conversations
  (3 conversations failed in 7 s). Under the fixed missing-data rule a failed
  conversation is never re-run, so in Stage I the limit would have burned
  conversations faster than a watcher could react. Now the adapter raises
  `QuotaExhausted` (`agents/headless.py`); `rich/runner.run` and
  `rich/live.run_live` stop at once. In Part I the unanswered conversation is
  **not logged** and runs after the reset (resume = frozen order from the first
  conversation not in the ledger, as in H5 D1). In Part II a session cut
  mid-way keeps its already-made calls and is treated as an interruption, as
  before. This applies only to errors the adapter can identify as a usage limit
  (Codex: "usage limit", "purchase more credits", "not logged in"); Claude's
  usage limit still shows as a plain `exit 1` and is handled by the watcher.
  Data, prompts, analysis and the missing-data rule are unchanged.
- Smoke records (`results/h6_smoke_gpt_codex*`) are excluded from every analysis.
- Quota note for planning: Stage I is 3,456 calls (cap 3,801) per model; a
  ChatGPT plan whose limit is reached at the first call cannot carry it.

## Stage I (Part I, single-model) — not authorized

## Stage II (Part II, two-agent)

### II-A compliance pilot, Claude–Claude — authorized by the user 2026-11-16

- **Deviation (order):** run BEFORE Stage I, for the Claude anchor only (the
  protocol puts Part II after the Part I gates). Requested by the user; the GPT
  slot is blocked by its usage limit. II-A is non-confirmatory (4 pilot
  families), so no confirmatory result depends on this order. The Claude Part I
  gate (invalid-response rate ≤ 10%) is not yet checked; Claude's H5 Stage B
  invalid rate was 3/2,304.
- **Schedule:** the frozen k=3 pilot order (`schedule_live` over claude, gemini,
  gpt, homogeneous only, seed 20261112) filtered to the 24 Claude–Claude
  sessions; relative order unchanged. ≤ 240 calls, hard cap 264, authorization
  `h6-live-pilot-claude`, prefix `results/h6_live_pilot_claude`.
- **Execution:** `scripts/h6_live_pilot.py` (new; no CLI command existed for
  live runs). Claude config = the Part I slot config (`claude_headless`,
  `sonnet`, CLI 2.1.317, expected `claude-sonnet-5-5`); moves use the frozen
  `ACT_SYSTEM`. Watcher: 3 consecutive technical failures stop the run.
- **Executed 2026-11-16, complete:** 240/240 calls, 0 errors, 0 retries, all
  `claude-sonnet-5-5`; clean `finish` in the ledger. **24/24 sessions
  compliant** (every required act produced: CLAIM 24, RECEIVED 42, NOTHING 26,
  CORRECTION 24, CONFIRMATION 16, VERIFIED 12). The 80% gate passes, so the
  action prompt is **not revised**. Descriptive only (pilot families, n = 24):
  recipient depth-3 probe correct S0 9/24 (Mp 8/8, Mm 1/8, Me 0/8), PAER 24/24;
  source depth-2 probe S0 23/24, PAER 24/24.
