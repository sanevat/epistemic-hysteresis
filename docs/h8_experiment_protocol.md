# H8 — execution plan (prepared 2026-11-23/24; GPT slot authorized 2026-11-24, Claude slot not authorized)

- **Status:** no H8 model call has been made.
- **Design:** `docs/h8_preregistration.md`, frozen in `results/h8_manifest.json`.
- **Offline verification:** `scripts/h8_verify.py` →
  `results/h8_preexecution_verification.txt`, **20 PASS, 0 FAIL**.

## Budget (exact)

| | Claude Sonnet 5.5 | GPT-6 Astra | total |
|---|---|---|---|
| invocations | 4,680 | 4,680 | **9,360** |
| of which main probe / foil | 3,600 / 1,080 | 3,600 / 1,080 | 7,200 / 2,160 |
| hard cap (attempts, ledger) | 5,148 (`h8-claude`) | 5,148 (`h8-gpt_astra`) | 10,296 |
| billing | Claude Code subscription | Codex CLI subscription | — |

Calls by arm, per model:

| arm | calls |
|---|---|
| S0\|a | 810 |
| S0\|b | 540 |
| S0\|a_repeat | 540 |
| PAER11\|a | 810 |
| PAER11\|b | 360 |
| PAER10\|a | 540 |
| E\|a | 540 |
| A1\|a | 540 |

That is 1,560 calls per depth.

## Time and limits (from H6)

**Claude.**
- About 8 s per call, so about 10.5 h of calls.
- In H6 Part I the usage limit was hit after about 770–1,070 calls. Expect **4–6 stops**, each a wait for the reset.
- Each stop costs at most 2 excluded conversations (watcher rule).

**GPT.**
- About 8.5 s per call, so about 11 h of calls without stalls.
- In H6 Part II about one Codex call in 10 minutes stalled to the 300 s timeout. That pattern would raise the time to **about 20–30 h**.
- One Codex call hung for days, because the timeout did not fire for a grandchild process.

**Running the two models.** They use separate subscriptions, so they can run **in parallel** as two detached processes. Each has its own ledger, authorization and prefix.

## Commands (only after authorization)

```
Start-Process python 'scripts/h8_run.py','--slot','claude','--prefix','results/h8_claude_s1','--execute' -WindowStyle Hidden -RedirectStandardOutput results\h8_claude_s1_stdout.log -RedirectStandardError results\h8_claude_s1_stderr.log -PassThru
Start-Process python 'scripts/h8_run.py','--slot','gpt_astra','--prefix','results/h8_gpt_astra_s1','--execute' -WindowStyle Hidden -RedirectStandardOutput results\h8_gpt_astra_s1_stdout.log -RedirectStandardError results\h8_gpt_astra_s1_stderr.log -PassThru
```

`h8_run.py` first re-checks every frozen config and code sha256 against the manifest and refuses to run on any difference. It then runs the H6 Part I runner unchanged:
- Crash-safe ledger.
- Resume from the first unlogged conversation of the frozen order. Each new segment gets a new prefix (`_s2`, `_s3`, …).
- 3 consecutive technical failures stop the segment.
- CLI or model drift stops the run.
- Without `--execute` it is a dry run.

**Codex watchdog** (authorized 2026-11-24, operational and not part of the design): `scripts/codex_watchdog.py --root-pid <runner pid> --log results/<prefix>_watchdog.jsonl`, started detached right after the GPT runner. It terminates only stalled `node.exe`/`codex.exe` descendants of that runner older than 420 s (frozen timeout 300 s + 120 s grace), at most 200 times, with a crash-safe JSONL log. It never starts a call; the adapter's bounded retry and the ledger cap are unchanged. See `docs/h8_deviation_log.md`.

**Reduced Claude design (2026-11-25):** `docs/h8r_design.md` (H8-R, 1,200 calls, exploratory, not authorized yet).

**Authorization status (2026-11-24):** only the GPT-6 Astra slot (`h8-gpt_astra`, 4,680 planned, cap 5,148) is authorized. The Claude slot is not. Depth-role confound: `docs/h8_depth_role_confound.md`.

## After the run

1. Integrity: every conversation of the frozen order logged once, prompt sha256 = manifest, served model strings, cap.
2. Deviation log (`docs/h8_deviation_log.md`).
3. **Commit the raw data before analysis.**
4. `python scripts/h8_analyze.py` → `results/h8_analysis.json`, `docs/h8_tables.md`, `results/h8_export/h8_calls.csv`.
5. `python paper/figure_scripts/make_all.py` → `fig_h8_depth`, `fig_h8_primary`, `fig_h8_mechanism` (PDF, SVG, 400-dpi PNG, CSV, captions). These are tested on mock data only.
6. Report.

## Not done / not authorized

- No H8 call.
- H7 Stage B, the original H3 and the H5b live-probe extension were not run.
