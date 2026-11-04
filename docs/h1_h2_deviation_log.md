# H1/H2 Main Experiment — Deviation and Missing-Data Log

Written **before** any H1/H2 response was analyzed. The pre-registration
(`docs/h1_h2_preregistration.md`), the prompts, the oracle, the item allocation
and the analysis code are unchanged.

## D1. Interruption and resumption (2026-11-03)
- **What happened:** the first main run (prefix `results/h1_h2_main`) was killed
  at about 22:15 CEST by the controlling Claude Code session's memory-pressure
  reaper. It was not an integrity failure, and no model or CLI drift occurred.
  Details: `results/h1_h2_run_status.json`, commit `c9c5348`.
- **Completed:** schedule conversations 0–274. 0 is the smoke test
  (`results/h1_h2_smoke`); 1–274 are `results/h1_h2_main`, in exact schedule
  order.
- **Resumption:** schedule conversations 276–767 run under the same frozen config
  and the same ledger/cap (`h1-h2-main`, 1593) with prefix `results/h1_h2_main2`
  (`--slice 276:`). No completed call is repeated.
- **Same-history structure is preserved:** the randomized order is unchanged, so
  arms remain interleaved within the resumed segment.

## D2. Missing data: the interrupted conversation
- **Which conversation:** schedule index 275,
  `C_value_flag_d10e11d20e21cr1d31e31__a__srcA__t2__r0` (arm A, replicate 0).
  6 of 7 probes have raw rows; the secondary `KABA` was never asked. No session
  row was written.
- **Rule:** the whole conversation is treated as **missing**. Its 6 logged
  responses stay in `results/h1_h2_main_raw.jsonl` but are **excluded** from all
  analyses (they are not reconstructed into a session). It is **not re-run**,
  since re-running would repeat completed calls.
- **Effect on the design:** for item `C_value_flag_d10e11d20e21cr1d31e31`, role A,
  arm A loses replicate 0. That is its 2 primary probes (ABA, BAB) and its
  secondary probes, which are asked only at replicate 0. Arm A for this item-role
  keeps replicates 1–2 of the primary probes. The item-level estimand averages
  the available responses, as the frozen code does for any invalid response.

## D3. Missing data: the failed call
- **Which response:** `C_retract_flag_d11e11d20e21cr1d31e31__a__srcB__t0__r0`,
  probe `KBAB` (a secondary knowledge counterpart).
- **What happened:** both attempts failed (`claude.exe` not found) during an
  in-place reinstall of the same CLI version, 2.1.317.
- **Rule:** the frozen analysis already treats it as invalid/missing. No change.

## D4. Execution safeguards added for the resumed segment (no design change)
- **Updates:** the runner is started with `DISABLE_AUTOUPDATER=1`, inherited by
  every headless CLI child. The same variable is set in the user's Claude Code
  settings `env`.
- **Memory:** the runner runs as a detached process, not a background shell of
  the controlling session, so the session's memory reaper cannot kill it.
- **Drift:** a monitor checks the CLI version and the `claude.exe` SHA-256
  (`26b01ec2…`). If either changes, the run is stopped.

## D5. Second interruption (2026-11-03, 23:56:53 CEST): failed calls
- **What happened:** in the resumed segment (`results/h1_h2_main2`), every call
  from 23:56:53 onward failed with `exit 1` and empty output. The timing matches
  the subscription usage limit being reached; the CLI gave no message, so the
  cause is inferred.
- **Action:** the runner was stopped manually (PID killed) after 21 consecutive
  failures. Data preserved in commit `6eaa9db`.
- **Completed:** schedule conversations 276–502 have session rows.
- **Affected conversations:** 22 failed probe responses (all `parse_status`
  error, 2 attempts each) in schedule conversations 493–502:
  - 493 (B): 3 of 5 failed;
  - 494 (B): 6 of 6;
  - 495 (B): 5 of 5;
  - 496 (A), 497 (D), 498 (C), 499 (D), 500 (C), 501 (A): 1 of 1 each;
  - 502 (D): 2 of 2.
- **Rule** (as D3; the frozen analysis already does this): failed responses are
  **missing**. They are excluded and **not re-run**, because the ledger's
  duplicate guard covers these conversations and no code is changed.
- **Ledger:** 962 attempts charged, which is 958 actual plus 2 conservatively
  charged for each killed run.
- **Continuation:** schedule conversations 503–767 (265 conversations, 512
  planned invocations) run under the same frozen config, ledger and cap, with
  prefix `results/h1_h2_main3` (`--slice 503:`). 631 attempts remain under the
  cap.
- **Added safeguard:** the watcher stops the runner after 3 consecutive failed
  calls, so failures cannot drain the cap.
- **Analysis inputs:** the sessions of `h1_h2_smoke`, `h1_h2_main`,
  `h1_h2_main2` and `h1_h2_main3`.
