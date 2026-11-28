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
  `agents/providers.py`. `rich/paer.py` is byte-identical to `de51687`.

## Stage 0 (pin and smoke) — GPT slot, 2026-11-16 (authorized by the author: 3-call smoke)

- **Deviation (access path):** GPT is run through the Codex CLI in headless mode
  (`codex exec --json`, ChatGPT subscription login, provider `codex_headless`,
  `agents/codex_headless.py`) instead of the pre-registered metered
  `openai_http` slot. Requested by the author. The frozen `configs/h6_models.json`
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
- **Re-pin (author request, same day):** `gpt-6-astra` → `gpt-6-luna` ("Fast and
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
- **Smoke attempt 4** (`h6-smoke-gpt_codex-r4`, `gpt-6-luna`, 2026-11-16, the
  limit had reset earlier than the message said): 3 calls, 0 errors, all 3
  answers parse, no tool item, `model_version` = requested `gpt-6-luna`,
  ~9,700 input tokens per call (Codex harness), 3–11 s per call. **Smoke
  passed.**
- Smoke records (`results/h6_smoke_gpt_codex*`) are excluded from every analysis.
- Quota note for planning: Stage I is 3,456 calls (cap 3,801) per model; a
  ChatGPT plan whose limit is reached at the first call cannot carry it.

## Stage I (Part I, single-model) — prepared 2026-11-16; GPT slot run 2026-11-17/18, Claude slot run 2026-11-18/19 (both authorized)

- **Deviation (scope):** Part I is prepared for two models only, the Claude anchor
  (`claude`, Claude Code, `sonnet` → `claude-sonnet-5-5`, CLI 2.1.317) and GPT
  (`gpt_astra`, Codex CLI, `gpt-6-astra`, effort medium, codex-cli 0.167.2), on the
  user's existing subscriptions. Gemini and the open-weight slot are not run (no
  keys; user's choice). Consequences fixed now, before any Part I answer: Holm
  "over the new models" is over one model (no adjustment); the generalization
  statement (ALL / SOME / NONE) is about GPT only; heterogeneity of the effect is
  the single pair claude–gpt_astra. Analysis code is unchanged (`analyze_all`
  already treats every non-anchor slot as new).
- **GPT pin re-checked:** `codex debug models` (no model call) still lists
  `gpt-6-astra` as "Frontier intelligence for the most demanding work"; a newer
  `gpt-6.1-sol` is listed as a "workhorse" model. The flagship pin stands; the
  luna slot (`gpt_codex`) is not used in Part I. Codex harness caveats of Stage 0
  apply (own harness prompt, no server-reported model string, Codex's own output
  limit instead of the 8,192-token API limit).
- **Claude Stage 0 smoke:** `configs/h6_smoke_claude.json` = conversation 0 of the
  frozen order, authorization `h6-smoke-claude`, cap 2. Not yet run. The GPT
  smoke (`h6-smoke-gpt_astra`) passed earlier today. Smoke records are excluded
  from every analysis; the main run re-asks conversation 0.
- **Run configs:** `configs/h6_single_claude.json` (written by `eh h6-config`) and
  `configs/h6_single_gpt_astra.json`, both = the frozen 3,456-conversation order,
  cap 3,801, authorizations `h6-single-claude`, `h6-single-gpt_astra`.
- **Runner script (infrastructure, no change to prompts, schedule, PAER,
  parser or scoring):** `scripts/h6_part1_run.py` drives `rich.runner.run` with
  (1) automatic resume from the first conversation not in the ledger (refuses a
  gap) and (2) a watcher that stops after 3 consecutive technical failures (the
  Claude usage limit shows only as `exit 1`). The third failing conversation is
  left unlogged and runs on resume; earlier failures stay logged and excluded.
  Tests: `tests/test_h6_part1_run.py`.
- **Offline verification** (`scripts/h6_part1_verify.py`, output
  `results/h6_part1_preexecution_verification.txt`): 22/22 checks pass —
  manifest hashes of the five frozen configs, PAER v1.0 source (= `de51687`),
  baseline E text, system text; every scheduled prompt re-rendered matches its
  frozen SHA-256 and oracle target; preflight all OK, 0 isolation leaks, all
  certificates verified (768 surface-matched, 384 plain), 0 prompts equal to
  H4/H5; both run configs carry the frozen order exactly. Full offline suite:
  623 passed (+3 new). Mock end-to-end run of both slots through `eh h6-analyze`
  works.
- **Disclosure found during verification (not a deviation):** the manifest's
  "1,152 unique prompts" are 1,152 prompt *slots* (family × cell × method ×
  probe); they are 992 distinct byte strings. 160 pairs of slots in the licD and
  invR guardrail cells (40 per cell, never in licM) belong to two families whose
  structures differ only in what the asked agent cannot observe, so its prompt
  is identical; the oracle target is the same in every pair. The primary J_M
  (licM) is unaffected; guardrail answers in those pairs are not independent
  across the two families. Analysis unchanged.

### GPT main run (`gpt_astra`) — authorized by the author 2026-11-17

- **Authorization:** "Proceed with H6 Part I — GPT main evaluation, without an
  additional smoke test" (3,456 planned invocations, cap 3,801; Claude main run
  and Part II not authorized). Run from commit `7c4ff7d`.
- **Execution in four segments** (same config, same frozen order, automatic
  resume; no conversation asked twice):

  | segment | conversations | first – last call (local time) | how it ended |
  |---|---|---|---|
  | `s1` | 800 | 2026-11-17 09:10 – 12:43 | Claude Code killed its background shell (host low on memory) |
  | `s2` | 249 | 2026-11-17 16:56 – 17:38 | same (memory); restarted on the author's instruction |
  | `s3` | 214 | 2026-11-17 18:07 – 19:50 | watcher: 3 consecutive Codex failures `Reconnecting... 2/5 (workspace routing discovery failed)` (network/backend, not a quota message) |
  | `s4` | 2,193 | 2026-11-17 19:58 – 2026-11-18 03:20 | completed |

  From `s3` on the runner was started as a detached process so memory reaping of
  Claude Code's shells could not stop it. A killed segment leaves its in-flight
  conversation unlogged (re-asked on resume) and writes no manifest; `s1`/`s2`
  therefore have no `_manifest.json`. Inside `s4` there was a ~2 h pause
  (20:42–22:44, one call needed 2 attempts), probably host sleep or network;
  no error resulted.
- **Technical failures (excluded, per protocol):** 2 conversations, both from
  the `s3` failure burst, are logged with `exit 1` and no answer:
  `H6_none_d11e10cr0d31e31_t3b__value__Mm__b__srcB__t3__r2__mA1` (A1) and
  `H6_none_d11e11cr1d31e31_t4b__value__Mm__b__srcA__t4__r1__mPAER` (PAER), both
  licM cells of new-surface families. They are not re-asked (frozen rule: a
  logged conversation is never repeated). The third failure of the burst was
  unlogged and re-asked in `s4`.
- **Integrity** (`scripts/h6_part1_integrity.py`, output
  `results/h6_part1_gpt_astra_integrity.txt`): 3,456 raw and session records,
  no duplicate, order equals the frozen order, every response from
  `gpt-6-astra`, one CLI version (codex-cli 0.167.2), every executed prompt's
  SHA-256 equals the frozen manifest. Budget: 3,470 attempts charged of 3,801.
  Tokens 35.9 M in / 0.35 M out; cost reported 0 USD (ChatGPT subscription).

### Claude main run (`claude`, anchor) — authorized by the author 2026-11-18

- **Authorization:** "Proceed with H6 Part I — Claude main evaluation only"
  (3,456 planned calls, cap 3,801, on the author's Claude Code subscription; Part
  II and H7 not authorized). Run from commit `26e64db` after re-running the
  offline verification (`results/h6_part1_claude_preexecution_verification.txt`,
  22/22 PASS). The Claude Stage 0 smoke (`h6-smoke-claude`) was not run; the
  main run started directly, as for GPT.
- **Execution in four segments**, all started as detached processes (same
  config, same frozen order, automatic resume; no conversation asked twice):

  | segment | conversations | first – last call (local time) | how it ended |
  |---|---|---|---|
  | `s1` | 932 | 2026-11-18 12:45 – 14:44 | watcher: 3 consecutive `exit 1` (Claude subscription usage limit) |
  | `s2` | 767 | 2026-11-18 17:11 – 19:10 | same (usage limit) |
  | `s3` | 1,066 | 2026-11-19 09:59 – 12:40 | same (usage limit) |
  | `s4` | 691 | 2026-11-19 14:55 – 16:25 | completed |

  Each segment was resumed only after the usage limit had reset. Claude Code
  twice killed the background *watcher* shell (memory); the detached runner was
  unaffected.
- **Technical failures (excluded, per protocol):** 6 conversations, the first
  two failures of each usage-limit burst, logged with `exit 1` and no answer
  (the third of each burst was unlogged and re-asked):
  1 PAER (licD, Dp), 1 PAER (licM, Mm), 2 A1 (licM, Mm), 1 U (licM, Mm),
  1 C (invR, N). IDs in `results/h6_part1_claude_integrity.txt`. They are not
  re-asked (a logged conversation is never repeated).
- **Integrity** (`scripts/h6_part1_integrity.py`, output
  `results/h6_part1_claude_integrity.txt`): ALL PASS — 3,456 raw and session
  records, no duplicate, order equals the frozen order, every answered response
  from `claude-sonnet-5-5`, one CLI version (2.1.317), every executed prompt's
  SHA-256 equals the frozen manifest. Budget: 3,469 attempts charged of 3,801.
  Script fix (infrastructure only): the model check now reads `model_version`
  (Claude's raw `model` field is the alias `sonnet`) and skips failed calls,
  which carry no model string; GPT re-check unchanged (ALL PASS).
- **Tokens and cost:** 2.14 M output tokens. The record field `input_tokens`
  holds only uncached input (≈2 per call); with cache creation and cache reads
  from the CLI usage block (as the frozen analysis counts them) input is ≈21 k
  tokens per call, mostly Claude Code's own harness prompt. Claude Code reports a
  notional `cost_usd` of 216.73 USD (sum over calls); nothing was billed beyond
  the subscription.

## Stage II (Part II, two-agent)

### Stage II-B preparation (claude × gpt_astra) — 2026-11-19, NO model call

- **Request:** the author asked to prepare H6 Part II (confirmatory live
  two-agent interaction) without live calls and to stop for authorization.
- **Models (pre-registered gate):** both Part I models pass the invalid-rate
  gate (Claude 0.17%, GPT 0.06%), so k = 2. Gemini and the open-weight slot are
  not run, as in Part I.
- **Schedule:** `configs/h6_live_schedule_k2.json` is `schedule_live(12 live
  families, [claude, gpt_astra])`, in the frozen seed order. It has 288
  sessions over the four ordered pairs Claude–Claude, GPT–GPT, Claude–GPT and
  GPT–Claude.
- **Budget:** at most 2,928 calls (1,776 moves, 1,152 probes), 1,464 per model.
  Hard cap 3,220, authorization `h6-live-claude-gpt_astra`. The frozen k = 3
  and k = 4 budgets in `h6_live_design.json` do not apply and are unchanged.
- **Consequence of k = 2, fixed now:**
  - there is one model pair, so D_f = δ_f;
  - the sign-flip test over 12 families is exact (smallest p = 2/4,096).
- **Power:** the frozen `h6_power.part2` was run at k = 2, plus a calibrated
  scenario (`results/h6_part2_plan.json`). The design detects δ ≈ 0.20 with
  power ≈ 0.84–0.92.
- **New infrastructure** (no change to prompts, ACT_SYSTEM, PAER, probes, stop
  rule, parser or scoring):
  - `scripts/h6_part2_run.py`: resume, a shared 3-failure watcher, CLI and
    model drift guards;
  - `scripts/h6_part2_verify.py`: offline verification, 44/44 PASS;
  - `scripts/h6_part2_integrity.py`: post-run check;
  - `scripts/h6_part2_analyze.py`: analysis, tables and CSV exports;
  - `paper/figure_scripts/figs_h6_part2.py`: figures.
- **Addendum pre-registration** (`docs/h6_part2_addendum_preregistration.md`,
  code `rich/h6_part2_addendum.py`), registered before any Stage II-B data. It
  adds secondary measures, all from the H4 definitions:
  - directional partner effects;
  - over-attribution and recovery by pair type;
  - an episode-level stratified-permutation sensitivity analysis.

  It also documents which H1–H5 estimands are evaluable on live transcripts:
  H4b and H5a, descriptively.
- **Separate experiment, not authorized:** the live probe extension (U, C, E
  and A1 on the Stage II-B transcripts), in
  `docs/h6_part2_live_probe_extension_preregistration.md`.
- **Pilot data:** re-analysed descriptively with the frozen and addendum code
  (`results/h6_part2_pilot_analysis.json`, `docs/h6_part2_pilot_tables.md`,
  `results/h6_part2_pilot_export/`). This adds no new calls. The 4 pilot
  families are disjoint from the confirmatory 12.
- **Plan:** `docs/h6_part2_execution_plan.md`. Stage II-B awaits explicit
  authorization.

### Stage II-B main run (claude × gpt_astra) — authorized by the author 2026-11-20, run 2026-11-20 to 2026-11-23

- **Authorization:** the author authorized 2,928 planned invocations with a hard
  cap of 3,220 attempts, on the existing Claude Code and Codex CLI
  subscriptions only.
- **Pre-execution checks** (2026-11-20, before the first call):
  - HEAD `0ece767`;
  - `h6_part2_verify.py` 44/44 PASS;
  - full offline test suite passed;
  - `h6_part2_prepare.py --check` up to date;
  - dry run: ledger charged 0, resume at index 0.
- **Execution:** one segment `results/h6_live_k2_s1`, launched detached
  (PID 17576).
  - First call 2026-11-20 11:26, last call 2026-11-23 19:36.
  - Result: 288/288 sessions, 2,863 logged calls, 2,934 attempts charged
    (cap 3,220).
  - No resume was needed. No Claude usage limit occurred.
- **Codex latency pattern (operational, not a design change):**
  - 80 GPT calls took more than 60 s, and no Claude call did.
  - On 2026-11-20 and on the morning of 2026-11-23, about one Codex call every
    10 minutes stalled. The first attempt hit the frozen 300 s timeout and was
    retried (the frozen `max_retries`). Throughput was about one third of the
    plan until the afternoon of 2026-11-23, when it recovered.
  - The retried answers are ordinary successful calls from `gpt-6-astra`.
- **Hung call, manual intervention (logged deviation):**
  - On 2026-11-20 at 18:21 a Codex call (`codex.exe` under `node.exe`) hung and
    the `subprocess.run` timeout did not return. This is a known Windows
    behaviour when a grandchild process keeps the pipe open.
  - The run was idle until 2026-11-23 10:28. That stalled pair was then killed by hand:
    that `node.exe` / `codex.exe` pair.
  - The adapter treated it as a timed-out attempt and retried it, exactly as a
    timeout. The session continued.
  - No code, prompt, schedule or budget was changed. No call was duplicated,
    because the attempt was charged in the ledger before it started.
- **Excluded sessions** (technical failure, frozen rule, not re-run): 3. In
  each, both attempts of one GPT call timed out after 300 s.
  - `H6_value_d11e10cr1d31e30_t3b__value__Mp__srcA__A-gpt_astra__B-gpt_astra`
    (step 7);
  - `H6_none_d11e11cr0d31e31_t4b__value__Mm__srcB__A-gpt_astra__B-gpt_astra`
    (step 4);
  - `H6_flag_d11e11cr1d31e30_t5r__value__Mm__srcB__A-claude__B-gpt_astra`
    (step 6).
- **Noncompliant sessions** (stop rule, kept in ITT): 12.
  - In every one, Claude answered NOTHING where the rules required RECEIVED.
  - Pairs: Claude–Claude 6, GPT–Claude 3, Claude–GPT 3.
- **Integrity** (`scripts/h6_part2_integrity.py --segments s1`, written to
  `results/h6_part2_integrity.txt`): ALL PASS.
  - 1,771 action prompts and all probe prompts re-render from the agent's own
    prefix.
  - 0 receipt violations.
  - Served models `claude-sonnet-5-5` (1,425) and `gpt-6-astra` (1,434).
  - 4 error rows, all timeouts.
- **Raw data committed before any analysis.**


### Heterogeneous pilot Claude ↔ GPT (gpt-6-astra) — NOT pre-registered; authorized by the author 2026-11-16

- The pre-registered II-A pilot is homogeneous only. At the author's request a
  heterogeneous pilot is added, **descriptive only**: both ordered pairs
  (A-claude/B-gpt and A-gpt/B-claude) on the same 4 compliance-pilot families,
  in the seeded order of `schedule_live` over (claude, gpt), heterogeneous
  sessions only: 48 sessions (24 per order, 24 per source role), ≤ 480 calls,
  cap 528, authorization `h6-live-pilot-claude-gpt_astra`, prefix
  `results/h6_live_pilot_claude_gpt_astra` (`scripts/h6_live_pilot.py --pair`).
- The pilot families are not in the confirmatory live subset, so this does not
  touch Stage II-B. Together with the two homogeneous pilots it allows a
  descriptive pair contrast δ on 4 families; it is not the pre-registered H6p
  test and will not be reported as one.
- **Executed 2026-11-16, complete:** 476 calls (238 per model), 0 errors, model
  strings as pinned. **47/48 sessions compliant**: the one deviation is
  Claude's (source A, value:Mp, VERIFIED required → NOTHING produced); GPT
  produced every required act. Claude never made this error in the 24 Claude–Claude
  sessions.
- Descriptive (4 pilot families, recipient depth-3, BA as pre-registered):
  δ under S0 = −0.047 (per family 0, −0.125, −0.062, 0); under PAER = −0.031.
  Mean BA under S0: Claude–Claude 0.531, GPT–GPT 0.750, Claude→GPT 0.625,
  GPT→Claude 0.562; under PAER 1.000, 1.000, 1.000, 0.938. Both δ values come
  only from the single noncompliant session. Each model answers as recipient
  the same way whatever its partner: Claude S0 Mm+Me 0/16 (with Claude 1/16),
  GPT 8/16 (with GPT 8/16); PAER 16/16 for both. Recipient depth-3 equals the
  partner's actual depth-2 answer in 60/94 (Claude–Claude 32/48, GPT–GPT 31/48).

### II-A compliance pilot, GPT flagship (gpt-6-astra) — authorized by the author 2026-11-16

- After the `gpt-6-luna` pilot the author asked for a stronger GPT. New slot
  `gpt_astra` (`gpt-6-astra`, medium, Codex headless) in
  `configs/h6_models_codex.json`; this is the model class the pre-registration
  names ("current OpenAI flagship"). The luna slot and data are kept separate.
- Smoke (`h6-smoke-gpt_astra`, first Stage I conversation): 1 call, no error,
  `gpt-6-astra`, parses (UNKNOWN), 17 s, ~10,400 input tokens. **Passed.**
- Pilot: same procedure as the luna pilot, authorization
  `h6-live-pilot-gpt_astra`, ≤ 240 calls, cap 264.
- **Executed 2026-11-16, complete:** 240/240 calls, 0 errors, all
  `gpt-6-astra`, no usage limit reached. **24/24 sessions compliant** (every
  required act produced, including VERIFIED 12/12), so the action prompt is not
  revised. Descriptive only: recipient depth-3 S0 Mp 8/8, Mm 4/8, Me 4/8; PAER
  24/24; source depth-2 S0 23/24 (Me 7/8), PAER 24/24.

### II-A compliance pilot, GPT–GPT (gpt-6-luna) — authorized by the author 2026-11-16

- Same deviation as the Claude pilot (before Stage I). Slot `gpt_codex`
  (`gpt-6-luna`, medium, Codex headless). The frozen k=3 pilot order is filtered
  to the GPT sessions; the session ids say `gpt_codex` instead of `gpt`; the
  relative order is unchanged. ≤ 240 calls, cap 264, authorization
  `h6-live-pilot-gpt_codex`. A usage limit stops the run at once (`QuotaExhausted`).
- **Executed 2026-11-16, complete:** 199 calls (noncompliant sessions end
  early), 0 errors, all `gpt-6-luna`. **16/24 sessions compliant (67%)**, below
  the 80% level. Every deviation is a parseable, legal move that the rules do
  not allow; none is unparseable or mis-formatted: VERIFIED required → NOTHING
  (5 of 12 VERIFIED decisions), CLAIM → NOTHING (1), RECEIVED → NOTHING (1),
  NOTHING → REPORT (1). The pre-registered revision applies only to
  unparseable or mis-formatted moves, so **the action prompt is not revised**.
  GPT's noncompliance is a result, scored 0 in BA as pre-registered.
- Descriptive only (compliant sessions; n is small): recipient depth-3 S0
  Mp 4/6, Mm 5/6, Me 1/4; PAER 5/6, 5/6, 2/4. Source depth-2 S0 3/6, 3/6, 3/4;
  PAER 1/6, 2/6, 4/4.

### II-A compliance pilot, Claude–Claude — authorized by the author 2026-11-16

- **Deviation (order):** run BEFORE Stage I, for the Claude anchor only (the
  protocol puts Part II after the Part I gates). Requested by the author; the GPT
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
