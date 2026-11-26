# H8 deviation log

## Preparation and freeze — 2026-11-23 (NO model call)

- **Request:** the user asked to prepare H8 (higher-order epistemic hysteresis
  and PAER beyond depth 3) with Claude Sonnet 5.5 and GPT-6 Astra, to run
  offline tests, compute the exact budget, freeze the design in Git and stop for
  authorization. No live call was made.
- **Feasibility finding:** the existing protocol has no certified depth-5 belief
  probe, and depth 4 exists only for flag reports and only for the recipient.
  Two prototypes were tried in scratch code, never in the repository:
  - an echo-note chain, in which every note gets a "received" reply: **no**
    certified depth-4/5 contrast;
  - a confirmation chain, in which each confirmation is confirmed by the next
    and the last is unanswered: certified contrasts at depth 3 (C = 1), 4
    (C = 2) and 5 (C = 3).

  The confirmation chain was adopted.
- **Decision by the user (2026-11-23):** PAER v1.0 rendered verbatim is
  incomplete at depth 4 and contains a false ledger sentence at depth 5. The
  user chose **"v1.1 primary, v1.0 secondary"**. PAER v1.1 is a new, separately
  versioned module. `rich/paer.py` (v1.0) is unchanged.
- **Additive code changes, with no change to any earlier prompt or target**
  (25,958 prompts in 27 run configs re-rendered identically):
  - `rich/protocol.py`: new ack regimes `mutual2` / `mutual3`, padded layouts
    `a<k>` / `b<k>`, surfaces t7–t10;
  - `rich/model.py`: new probe set `h8`;
  - `rich/baselines.py`: legacy translation reads the layout letter;
  - `rich/validation.py`: certificate verification looks up any probe set;
  - `rich/heldout.py`: resolves `H8_` cells;
  - `rich/runner.py`: renders method `PAER11` with `rich/paer_v11.py`.
- **New modules and scripts:**
  - `rich/h8_design.py`, `rich/h8_analysis.py`, `rich/h8_power.py`,
    `rich/paer_v11.py`;
  - `scripts/h8_prepare.py`, `scripts/h8_run.py`, `scripts/h8_verify.py`,
    `scripts/h8_analyze.py`;
  - `paper/figure_scripts/figs_h8.py`;
  - `tests/test_h8.py`.
- **Earlier experiments:** nothing was run or changed (H1–H7). H7 Stage B, the
  original H3 and the H5b live-probe extension remain unrun.

## GPT-only authorization, Codex watchdog, confound addendum — 2026-11-24 (before any H8 call)

- **Authorization (user, 2026-11-24):** the GPT-6 Astra portion of H8 only:
  4,680 planned invocations, strict cap 5,148 attempts (ledger
  `h8-gpt_astra`), Codex CLI subscription only, no metered API fallback. The
  Claude H8 portion, H7, H3 and any other experiment are **not** authorized.
  H8d (generalization across models) therefore cannot be evaluated in this
  stage and will be reported as "not evaluated", not as a verdict.
- **Codex watchdog (authorized by the user).** New operational tool:
  `src/epistemic_hysteresis/agents/codex_watchdog.py` and
  `scripts/codex_watchdog.py`. It is a separate detached process attached to
  the runner PID.
  - It terminates only `node.exe` / `codex.exe` descendants of that runner
    that were created after the watchdog started and are older than 420 s,
    together with everything they spawned. 420 s is the frozen adapter
    timeout of 300 s plus 120 s of grace.
  - It is PID-reuse safe, logs crash-safely (JSONL, fsync), stops after at
    most 200 terminations, never starts a process and never re-sends a prompt.
  - Retries stay the adapter's (`max_retries` 2), and every attempt is charged
    to the ledger and the cap. Usage limits still stop the run
    (`QuotaExhausted`).
  - Tested offline in `tests/test_codex_watchdog.py`, with no model call. The
    tests include an end-to-end reproduction of the H6 Part II Windows pipe
    hang, using the real adapter and a fake CLI: 2 attempts charged, one
    record, no duplicate.
  - No frozen file is changed. The manifest hashes are identical and
    `scripts/h8_verify.py` gives 20 PASS.
- **Depth-role confound documented** in `docs/h8_depth_role_confound.md`. The
  asked agent is the recipient at d3 and d5 and the source at d4. H8a
  (d5 − d3) is role-matched; H8b and H8c pool d4–5 and are role-mixed.
  Documentation only: no outcome, rule or analysis changed.

## GPT-6 Astra run — 2026-11-24 11:34 to 2026-11-25 14:26 (segment `results/h8_gpt_astra_s1`)

- **Outcome:** one segment and no resume. The run covered 3,600/3,600
  conversations and 4,680/4,680 planned calls, in the frozen randomized order.
- **Accounting:** 4,687 subprocess attempts were charged to the ledger
  `h8-gpt_astra` (cap 5,148). 7 calls needed a retry. Cost was $0, on the
  Codex CLI subscription. All answered calls came from `gpt-6-astra` through
  codex-cli 0.167.2.
- **Integrity:** every executed prompt's sha256 equals the frozen manifest, and
  every logged target equals the frozen oracle target.
  `scripts/h8_integrity.py` passes (`results/h8_gpt_astra_integrity.txt`).
- **Technical failures:** 2 calls failed both allowed attempts. Under the
  preregistered missing-data rule they are excluded and are not re-run.
  - `…t8__d4__p__b__srcB__t8__r1__mS0`, probe BABA: "Reconnecting... 2/5
    (request timed out)".
  - `…t8__d5__p__a1__srcA__t8__r101__mS0`, probe BABAB: "Reconnecting... 2/5
    (workspace routing discovery failed)". This happened right after the wake
    from the second sleep (below).
- **The host PC went to sleep twice** (Windows Power-Troubleshooter log). The
  runner and the watchdog were suspended and resumed. No call was lost or
  duplicated.
  - 2026-11-24 15:53 to 16:25.
  - 2026-11-25 05:03 to 13:12 (woken by the power button).
- **Watchdog:** 2 termination events and no errors.
  - At wake 1, a call aged 2,160 s by wall clock was already gone, so nothing
    was terminated.
  - At wake 2, a call started before the sleep (wall-clock age 29,341 s) was
    terminated, and the adapter's bounded retry followed.
  - Known limitation, now observed: the age is measured in wall-clock time,
    so time spent asleep counts toward the 420 s limit. A call that was
    in flight across a sleep can therefore be terminated on wake. The effect
    is at most one retry attempt charged to the cap. It never produces a
    duplicate answer, and it did not change the prompt or target of any call.
- **Not run:** Claude H8, H7, H3 and any other experiment.

## Analysis — 2026-11-25 (after the raw-data commit 02f0486)

- The frozen `rich/h8_analysis.py` was run unchanged. With one model, the
  driver `scripts/h8_analyze.py` reports H8d as NOT EVALUATED and keeps the
  frozen rule's vacuous one-model output as `frozen_rule_output_with_one_model`.
- The figure captions in `figs_h8.py` now name only the model that was run.
  They state the depth-role confound, and the depth axis shows the asked
  agent's role. No estimate changed.
- No prompt, PAER version, outcome or decision rule was changed after the
  responses were seen.

## H8-R: reduced exploratory Claude design — 2026-11-25 (NO model call)

- **Request:** the user judged the 4,680-call Claude H8 too expensive and asked
  for a smaller, statistically defensible Claude evaluation of about
  1,000–1,500 calls.
- **Design:** H8-R, documented in `docs/h8r_design.md`, frozen in
  `results/h8r_manifest.json`.
  - It is a byte-identical subset of the frozen Claude schedule: 1,200 calls,
    cap 1,320, depths 3 and 5 only.
  - It is labelled **exploratory**. The confirmatory H8 design, manifest and
    preregistration are unchanged.
  - PAER v1.0 and v1.1 are unchanged.
- **Verification:** `scripts/h8r_verify.py` gives 22 PASS and 0 FAIL.
- **Interruption:** a first freeze-and-verify run was stopped by Claude Code
  under low memory after the freeze files were written. Verification was
  re-run detached at the user's request.

## H8-R authorization and launch — 2026-11-25

- **Authorization:** the user authorized H8-R ("odobruvam H8-R, pushti go
  izvrshuvanjeto"): 1,200 planned calls, cap 1,320 (ledger `h8r-claude`),
  Claude Code subscription.
- **Launch:** segment `results/h8r_claude_s1`, detached. The dry run passed
  first. The first calls were served by `claude-sonnet-5-5`.

## H8-R execution: usage-limit stop and resume — 2026-11-25

- **Segment s1:** 512 conversations, 725 invocations, 729 attempts charged.
  It stopped on the Claude usage limit, i.e. 3 consecutive technical failures
  (`exit 1:`), each with 2 attempts.
  - Two failure records are excluded under the missing-data rule:
    - `H8_value_d10e11cr1d30e31_t7__d3__m__a2__srcB__t7__r0__mA1`, probe ABA (main);
    - `H8_none_d11e10cr1d31e31_t10__d5__m__a__srcB__t10__r1__mPAER11`, probe ABAB (foil).
  - **One scheduled call was never executed:** the main probe ABABA of that
    second conversation. The frozen runner stops at the third failure. It logs
    a partially answered conversation as `complete: false` and does not re-run
    it, so the probe is missing data. It is **not** re-run: doing so would need
    a new authorization and would break the frozen resume rule.
- **Segment s2:** after the user confirmed that the limit had reset ("limitot
  se resetira, prodolzi go izvrshuvanjeto"), the run resumed at index 512.
  It covered 328 conversations and 474 invocations, with 0 failures.
- **Total:** 840 / 840 conversations and 1,199 / 1,200 calls; 1,197 answered.
  1,203 attempts were charged against the 1,320 cap.
- **Integrity:** `scripts/h8r_integrity.py` reports ALL PASS
  (`results/h8r_claude_integrity.txt`). There were no duplicate calls.
  Prompt sha256 values equal both manifests; the model was `claude-sonnet-5-5`
  and the CLI 2.1.317.
- **Nothing was analysed before this raw-data commit.**

## H8-F offline failure analysis and H8-V proposal — 2026-11-25 (no model call)

- **Request:** the user asked for a rigorous offline failure analysis of the H8-R depth-5 collapse, a PAER v2 proposal and a validation design. No LLM call was allowed, earlier results were not to be modified, and H7 and H3 were not to be started.
- **Verification:** an independent re-implementation of the oracle (`rich/h8f_oracle.py`) agrees with the frozen oracle on all 22,320 compared (item, chain) pairs. Semantics, effective-depth certificates and the PAER v1.1 ledger (538 sentences) all check out (`results/h8f_oracle_verification.txt`).
- **Analysis:** `docs/h8f_failure_analysis.md`. No H8 or H8-R number or decision changes. Two interpretations in `docs/h8r_results.md` are corrected by an appended erratum, with the original text kept:
  - depth-5 foil accuracy as evidence of localization (withdrawn);
  - the over-broad "55 of 57" keyword count.
- **Proposal:**
  - PAER v2 (`rich/paer_v2.py`), a new module; `paer.py` and `paer_v11.py` are unchanged (sha256 checked);
  - the H8-V validation design (`docs/h8v_design.md`, `results/h8v_proposal.json`).
  - Neither is frozen nor authorized.

## H8-V frozen — 2026-11-25 (no model call)

- **Request.** The user asked to:
  - finish the offline work;
  - correct `papers/thesis.tex` (not committed: user draft);
  - freeze an H8-V validation of PAER v2 against PAER v1.1, REC and LVL, with controls against trivial UNKNOWN strategies, a realistic power analysis and exact invocation limits;
  - commit, and stop for authorization.
- **Freeze.** `scripts/h8v_freeze.py` → `configs/h8v_families.json`, `configs/h8v_claude.json`, `results/h8v_power.json`, `results/h8v_manifest.json`.
  - 1,428 calls; cap 1,571; authorization `h8v-claude`.
- **Additive hook.** `rich/h8v_runner.py` installs at run time:
  - the new surfaces t11–t14;
  - the `H8V_` item names;
  - the methods PAER2, REC and LVL.

  `runner.py`, `heldout.py` and `protocol.py` are frozen in the H8 and H8-R manifests and were not edited. With the hook installed, all 1,200 H8-R prompts re-render to their manifest sha256 values.
- **Earlier work unchanged.** PAER v1.0 and v1.1 and every earlier result are unchanged.
- **Test fix.** During the first full test run, one new H8-F test failed. It called the H8-V budget function, whose signature I was changing at the time. The test was rewritten for the frozen design. No earlier test was changed.

## H8-V authorization and launch — 2026-11-25

- **Authorization.** The user authorized H8-V ("odobruvam H8-V, pushti go izvrshuvanjeto"): 1,428 planned calls, cap 1,571 (ledger `h8v-claude`), Claude Code subscription.
- **Launch.** Segment `results/h8v_claude_s1` (PID 35972), started detached through `scripts/h8v_run.py`. The frozen-design guard passed. The first call was served by `claude-sonnet-5-5`.
- **Usage-limit stop (s1).** Segment s1 stopped on the Claude usage limit after 111 conversations, 173 invocations and 177 attempts charged. The watcher fired on 3 consecutive `exit 1:` failures. The two logged failures are excluded under the missing-data rule.
- **Resume (s2).** After the user reported that the limit had reset, the run resumed as `results/h8v_claude_s2` (PID 16184) from the first unlogged conversation. The first call was served by `claude-sonnet-5-5`.
- **Usage-limit stop (s2).** Segment s2 stopped on the Claude usage limit after 969 invocations, 620 conversations and 973 attempts charged. The watcher fired on 3 consecutive `exit 1:` failures. The two logged failures are excluded under the missing-data rule. Charged so far: 1,150 of the 1,571 cap.
- **Resume (s3).** After the user reported that the limit had reset, the run resumed as `results/h8v_claude_s3` (PID 32668) from the first unlogged conversation. The first call succeeded.
- **Completion (s3).** Segment s3 finished with no stop: 286 invocations and 286 attempts charged.
  - Over the three segments, 912 of 912 conversations and 1,428 of 1,428 scheduled calls are logged. 4 technical failures (2 at each usage-limit stop) are excluded under the missing-data rule.
  - Ledger `h8v-claude`: 1,436 attempts charged, against the 1,571 cap.
  - `scripts/h8v_integrity.py`: ALL PASS (`results/h8v_claude_integrity.txt`).
- **Ledger commit.** `results/f2r_invocation_ledger.jsonl` is committed with only the `h8v-claude` lines appended. Two `h3f-gpt_astra` lines, written by a separate H3 session, stay uncommitted in the working tree.
