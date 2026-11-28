# Commit id map

On 2026-11-28 the commit history was rewritten (commit-message cleanup only; every commit's file tree is unchanged). References in docs were updated to the new ids. Experiment manifests (`git_commit_at_preparation`) and committed raw outputs keep the ids that were current when they were written; this table maps them to the current ids.

| recorded id | current id | subject |
|---|---|---|
| `cec27ac31409` | `cdd6376781f6` | Baseline: epistemic-hysteresis research instrument |
| `065f2cf97084` | `21ce947c1d1e` | Add Claude Code headless adapter and run bounded real-model pilot |
| `33e1f9e034dc` | `decde9177d25` | Run C2 explicit-retraction pilot (Claude Sonnet headless) + corrected metrics |
| `f3a9830b4072` | `6185e507f653` | Evaluation-validity milestone: targets, acceptance policies, free-form arm |
| `fba22914d04c` | `95982a306d41` | Experiment-preparation milestone: dataset, budgeting, power, readiness |
| `0aaef6bb94b6` | `8037a99a6c60` | Headless budget: charge per subprocess attempt (count retries toward cap) |
| `8a89b695fb5b` | `176da5f69d12` | Stage A real-model pilot: execution + findings (Claude Sonnet 5.5 headless) |
| `3aa6308e1bbd` | `42c9e7282a09` | Stage B preparation: causal matched-counterfactual design (no live calls) |
| `42a56f26d571` | `0246eaca2428` | F2 correction-timing milestone: matched design, equivalence audit, pilot prep (no live calls) |
| `b47b929cc19f` | `c76240088e7a` | F2-HO milestone: private-correction higher-order recovery (no live calls) |
| `12672212e249` | `e991088dda61` | Construct-validity hardening of F2-HO (no live calls) |
| `c2ee00a43a43` | `388589bb0747` | Preflight manifest for the hardened F2-HO pilot (generated at 1267221; no live calls) |
| `3e158fdb630d` | `b2003da3c3df` | F2-HO-R: recursive epistemic uncertainty and recovery, two agents (no live calls) |
| `a73e31117f6b` | `57e55900c104` | F2-HO-R 160-call construct pilot: pre-registered setup (before any live call) |
| `5e47a2491300` | `5d1054697147` | F2-HO-R 160-call construct-validity pilot: results (Claude Sonnet headless) |
| `223603de6de9` | `deb8aff167a3` | F2-HO-R 160-call pilot: commit raw logs and sessions (force-added) |
| `657b60961ccf` | `0634e6851e67` | F2-HO-R held-out generalization + exact-repeat stability: preflight code (no live calls) |
| `a0e5120517e9` | `9a318923bb85` | Frozen held-out + exact-repeat preflight artifacts (generated at 657b609; no live calls) |
| `24d95b416e77` | `2e79be1b58cc` | F2-HO-R runner: crash-safe global ledger and duplicate-call refusal (before held-out run) |
| `eeffdc1cef9c` | `22d8a84fa229` | F2-HO-R held-out generalization evaluation: results (Claude Sonnet headless) |
| `f65c5b08e2a3` | `c99780287749` | F2-HO-R exact-repeat stability: pre-specified full analysis (before repeat run) |
| `e652a0566768` | `1ab9fd17e045` | F2-HO-R exact-repeat stability evaluation: results (Claude Sonnet headless) |
| `a000bc2f2385` | `930f079f1640` | H1/H2 correction-timing experiment: frozen design, calibration, power (no live calls) |
| `022ea706d9f7` | `dfddce94d6ea` | H1/H2 frozen manifest regenerated at a000bc2 (configs byte-identical; no live calls) |
| `c9c5348882a3` | `2fac7282ff96` | H1/H2 main run: PARTIAL raw data preserved (interrupted, not analyzed) |
| `deccf2a820f6` | `cf54853e923b` | H1/H2: deviation and missing-data log before resumption (no analysis yet) |
| `6eaa9db37047` | `18c9c5d14ba4` | H1/H2 resumed run: PARTIAL raw data preserved (stopped after repeated exit-1 failures from 23:56:53; not analyzed) |
| `47b0b2aa67ad` | `f9e87562bd40` | H1/H2: log second interruption (D5) and missing-data rule before resuming at 503 (no analysis) |
| `e4cdabaae4a2` | `2424ac41e943` | H1/H2 correction-timing experiment: complete results (Claude Sonnet headless) |
| `925761cf5c04` | `1a555d10af1f` | H1/H2 results: pre-registered analysis, supplementary report, results doc, ledger |
| `d1a6de05cf16` | `cc310d0e7ef5` | H3/H4 repair-protocol experiment: taxonomy, frozen design, power (no live calls) |
| `60d3645aaa3f` | `0f3509a591e2` | H3/H4 frozen manifest regenerated at d1a6de0 (configs byte-identical; no live calls) |
| `76275e1d0683` | `9bd49b39068b` | H4/PI pre-execution freeze: relabel invariance as Protocol Invariance, exact definitions |
| `481ec0e056b3` | `be905df3d58c` | H4/PI pre-execution verification record (all checks pass; no live calls yet) |
| `9431f71c36f8` | `5c863b746472` | H4 / Protocol-Invariance experiment: complete results (Claude Sonnet headless) |
| `2f7d0b670e80` | `d73cc009374f` | H5 PAER: provenance-aware repair method, frozen evaluation design (no live calls) |
| `01977451e79b` | `c41e9fb9a9b8` | H5 frozen manifest regenerated at 2f7d0b6 (configs byte-identical; no live calls) |
| `2a88a921c252` | `d7b3873ec251` | H5 Stage A pre-execution verification record (all checks pass; no live calls yet) |
| `70cf82dec3d0` | `7012d1f6dea4` | H5 Stage A (development): complete results, no revision, PAER v1.0 final |
| `b519a3afff61` | `3dbc44498e8c` | H5 Stage B pre-execution verification record (all checks pass; no live calls yet) |
| `181c89537a88` | `28a7fa70c67c` | H5 Stage B: complete raw data preserved (2304/2304 conversations; not yet analyzed) |
| `aeec755b074f` | `4fa3e28adf90` | H5 Stage B (confirmatory): complete results - H5a SUPPORTED, H5b SUPPORTED |
| `c886abc2028f` | `38e98443e4e3` | H6 cross-model generalization: design frozen (prepared, NOT executed; no model calls) |
| `2b7f6af98f67` | `3eda8cd1522e` | H6 Stage 0: GPT via Codex CLI headless (gpt-6-astra, medium); smoke NOT passed (usage limit) |
| `e0d1051cb477` | `f7ade9eb7e23` | H6 Stage II-A pilot Claude-Claude: 24/24 compliant; GPT re-pinned to gpt-6-luna; stop on usage limit |
| `bef4def78180` | `71218e9e8e68` | H7 memory and hysteresis: design frozen + Stage A (dev) complete, 24/24 compliant; Stage B not run |
| `15b8d3c06b8a` | `f552ddff8018` | H6 Stage II-A pilots: GPT-GPT (luna 16/24, astra 24/24) and Claude<->GPT hetero (47/48) |
| `21b0cb9d9c48` | `df556f243bbf` | H6 Part I pre-execution: verified setup (22/22 checks), run configs, resume+watcher runner (no live calls) |
| `3110a8e23986` | `795b57ade612` | H6 Part I GPT main run (gpt-6-astra): 3,456/3,456 conversations, raw data before analysis |
| `0b47bebe386d` | `a6cc610e752a` | H6 Part I GPT analysis, report and publication figures |
| `83a1ec75eb46` | `90e4e6040d0b` | H6 Part I Claude main run (claude-sonnet-5-5): 3,456/3,456 conversations, raw data before analysis |
| `eab6512d5e4d` | `7eb2468290ad` | H6 Part I Claude anchor analysis, matched Claude-GPT comparison, report and figures |
| `bd14d469713c` | `19b004f4a911` | H6 Part II Stage II-B preparation (claude x gpt_astra): schedule, budget, power, runner, verification (no live calls) |
| `c4a3367d7777` | `06f3d7b697d2` | H6 Part II Stage II-B main run (claude x gpt_astra): 288/288 sessions, raw data before analysis |
| `fb4b9c7d04b8` | `92a45654db44` | H6 Part II Stage II-B analysis: H6p CONTRADICTED (+0.010 [-0.042, +0.068]), addendum, tables, exports, figures |
| `1d2cff7cff6d` | `d0afd5e07f6d` | H8 design frozen: depth 3-5 hysteresis and PAER v1.1 (primary) / v1.0 (secondary); no model call |
| `227d0eb242dd` | `aeae7c398e0c` | H8 GPT stage infrastructure: Codex watchdog, depth-role confound addendum (no model call) |
| `02f04863763d` | `a61ad723bbb8` | H8 GPT-6 Astra run: 3,600/3,600 conversations, 4,680 calls, raw data before analysis |
| `0b05c9634495` | `5ede3cfa1747` | H8 GPT-6 Astra analysis: H8a CONTRADICTED, H8b CONTRADICTED, H8c SUPPORTED (+0.200), H8d not evaluated |
| `b1ad89d39c56` | `860fd41ac405` | H8-R frozen: reduced exploratory Claude design (1,200 calls, cap 1,320); no model call |
| `9e76792e3cae` | `826588d6907a` | H8-R Claude run: 840/840 conversations, 1,199/1,200 calls, raw data before analysis |
| `3d62a31cb9b4` | `781c88b4a0f0` | H8-R Claude analysis [exploratory]: R1 CONTRADICTED (PAER v1.1 collapses at d5), R2 CONTRADICTED (S0 floor), R3 INCONCLUSIVE, R4 MATCHED |
| `4829ea0bfc65` | `47b72c6e03b7` | H8-F offline failure analysis and H8-V frozen (PAER v2 validation); no model call |
| `daaf248cd65d` | `c1e050c5d7a6` | H3 design frozen: noncommutativity of epistemic updates (24 families, 2,304 calls per model); no model call |
| `886a64449590` | `a7e03cc37390` | H3 feasibility stage authorized (GPT first): deviation log before execution; no model call yet |
| `9ad29803c25e` | `c30a8da0306a` | H3 feasibility GPT-6 Astra run: 120/120 conversations, 360/360 calls, 0 failures; raw data before analysis |
| `3ef3cae5c4f1` | `94439ee81e7c` | H8-V Claude run: 912/912 conversations, 1,428/1,428 calls (4 failures excluded), raw data before analysis |
| `cd6c85c87ffa` | `0d46f8cdb00a` | H8-V analysis: no repair claim (V1 CONTRADICTED, V2 INCONCLUSIVE, V3 MATCHED; G1, G3 fail) |
| `e83721bf9532` | `75604b488674` | H3 feasibility Claude Sonnet 5.5 run: 120/120 conversations, 360/360 calls, 0 failures; raw data before analysis |
| `6ce896ebf43d` | `21a942b2fc13` | H3 feasibility analysis: H3a CONTRADICTED (Claude, U +0.007) / INCONCLUSIVE (GPT, U +0.063); H3b INCONCLUSIVE (both); report and figures |
| `62e6afa0a346` | `574aa8f8ee99` | H3-R execution plan (proposed, not authorized): reduced confirmatory H3, 1,920 calls/model |
| `0b9d68873d80` | `6567b779598e` | H3-R GPT (gpt-6-astra) run: 768/768 conversations, 1,920 invocations (2 technical failures excluded); raw data before analysis |
| `1653b6e703f8` | `e532bacd5149` | H3-R Claude Sonnet 5.5 run: 768/768 conversations, 1,909 valid calls (6 technical failures excluded); raw data before analysis |
| `3562aebce0d0` | `bf01697855fa` | H3-R analysis (frozen h3_analysis rules): H3a CONTRADICTED both; H3b SUPPORTED GPT / CONTRADICTED Claude; H3c CONTRADICTED both |
| `8d765fad9654` | `c7ade93bf530` | H3-R report and figures: H3a CONTRADICTED both; H3b SUPPORTED GPT (T 0.51) / CONTRADICTED Claude (T 0.93); H3c CONTRADICTED both |
| `b8d1c1054c06` | `47c6ce8fe3ab` | Docs: neutral author wording in logs and reports |
