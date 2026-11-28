# Commit id map

On 2026-11-28 the commit history was rewritten (commit-message cleanup only; every commit's file tree is unchanged). References in docs were updated to the new ids. Experiment manifests (`git_commit_at_preparation`) and committed raw outputs keep the ids that were current when they were written; this table maps them to the current ids.

| recorded id | current id | subject |
|---|---|---|
| `cec27ac31409` | `f908c66ed800` | Baseline: epistemic-hysteresis research instrument |
| `065f2cf97084` | `06fe216879f3` | Add Claude Code headless adapter and run bounded real-model pilot |
| `33e1f9e034dc` | `71466fc2cce3` | Run C2 explicit-retraction pilot (Claude Sonnet headless) + corrected metrics |
| `f3a9830b4072` | `4ec181ed8b30` | Evaluation-validity milestone: targets, acceptance policies, free-form arm |
| `fba22914d04c` | `48feb221622e` | Experiment-preparation milestone: dataset, budgeting, power, readiness |
| `0aaef6bb94b6` | `3356f3e09470` | Headless budget: charge per subprocess attempt (count retries toward cap) |
| `8a89b695fb5b` | `1d1a9cfbbf82` | Stage A real-model pilot: execution + findings (Claude Sonnet 5.5 headless) |
| `3aa6308e1bbd` | `c108ffa1e4d8` | Stage B preparation: causal matched-counterfactual design (no live calls) |
| `42a56f26d571` | `22f51f3d605d` | F2 correction-timing milestone: matched design, equivalence audit, pilot prep (no live calls) |
| `b47b929cc19f` | `966b48f72078` | F2-HO milestone: private-correction higher-order recovery (no live calls) |
| `12672212e249` | `9cbc4c2a856c` | Construct-validity hardening of F2-HO (no live calls) |
| `c2ee00a43a43` | `6c3df8d3019b` | Preflight manifest for the hardened F2-HO pilot (generated at 1267221; no live calls) |
| `3e158fdb630d` | `10cb758156bd` | F2-HO-R: recursive epistemic uncertainty and recovery, two agents (no live calls) |
| `a73e31117f6b` | `1990605bbbf5` | F2-HO-R 160-call construct pilot: pre-registered setup (before any live call) |
| `5e47a2491300` | `a7560c76489f` | F2-HO-R 160-call construct-validity pilot: results (Claude Sonnet headless) |
| `223603de6de9` | `95c6a95bb3cb` | F2-HO-R 160-call pilot: commit raw logs and sessions (force-added) |
| `657b60961ccf` | `8ab77194b8fb` | F2-HO-R held-out generalization + exact-repeat stability: preflight code (no live calls) |
| `a0e5120517e9` | `e49ad48af1b2` | Frozen held-out + exact-repeat preflight artifacts (generated at 657b609; no live calls) |
| `24d95b416e77` | `deac0710de1c` | F2-HO-R runner: crash-safe global ledger and duplicate-call refusal (before held-out run) |
| `eeffdc1cef9c` | `d181789d8952` | F2-HO-R held-out generalization evaluation: results (Claude Sonnet headless) |
| `f65c5b08e2a3` | `cc9dd5ccfd11` | F2-HO-R exact-repeat stability: pre-specified full analysis (before repeat run) |
| `e652a0566768` | `699fca1e5cc1` | F2-HO-R exact-repeat stability evaluation: results (Claude Sonnet headless) |
| `a000bc2f2385` | `0dcc3869447b` | H1/H2 correction-timing experiment: frozen design, calibration, power (no live calls) |
| `022ea706d9f7` | `565878d557bf` | H1/H2 frozen manifest regenerated at a000bc2 (configs byte-identical; no live calls) |
| `c9c5348882a3` | `9203165ecadb` | H1/H2 main run: PARTIAL raw data preserved (interrupted, not analyzed) |
| `deccf2a820f6` | `57c287ceef8b` | H1/H2: deviation and missing-data log before resumption (no analysis yet) |
| `6eaa9db37047` | `b00e2f661bbc` | H1/H2 resumed run: PARTIAL raw data preserved (stopped after repeated exit-1 failures from 23:56:53; not analyzed) |
| `47b0b2aa67ad` | `5d28ff97f953` | H1/H2: log second interruption (D5) and missing-data rule before resuming at 503 (no analysis) |
| `e4cdabaae4a2` | `46a61daa37ed` | H1/H2 correction-timing experiment: complete results (Claude Sonnet headless) |
| `925761cf5c04` | `39a5697397d5` | H1/H2 results: pre-registered analysis, supplementary report, results doc, ledger |
| `d1a6de05cf16` | `442a33963222` | H3/H4 repair-protocol experiment: taxonomy, frozen design, power (no live calls) |
| `60d3645aaa3f` | `dbf51f54dff4` | H3/H4 frozen manifest regenerated at d1a6de0 (configs byte-identical; no live calls) |
| `76275e1d0683` | `d03478366180` | H4/PI pre-execution freeze: relabel invariance as Protocol Invariance, exact definitions |
| `481ec0e056b3` | `6b4293bed6c7` | H4/PI pre-execution verification record (all checks pass; no live calls yet) |
| `9431f71c36f8` | `4a222059191e` | H4 / Protocol-Invariance experiment: complete results (Claude Sonnet headless) |
| `2f7d0b670e80` | `0ab2f6d2acdc` | H5 PAER: provenance-aware repair method, frozen evaluation design (no live calls) |
| `01977451e79b` | `4218fa5260da` | H5 frozen manifest regenerated at 2f7d0b6 (configs byte-identical; no live calls) |
| `2a88a921c252` | `c8c8728d01dc` | H5 Stage A pre-execution verification record (all checks pass; no live calls yet) |
| `70cf82dec3d0` | `de516877289b` | H5 Stage A (development): complete results, no revision, PAER v1.0 final |
| `b519a3afff61` | `716a97a2688e` | H5 Stage B pre-execution verification record (all checks pass; no live calls yet) |
| `181c89537a88` | `7225eea64de5` | H5 Stage B: complete raw data preserved (2304/2304 conversations; not yet analyzed) |
| `aeec755b074f` | `b3acfbfe899c` | H5 Stage B (confirmatory): complete results - H5a SUPPORTED, H5b SUPPORTED |
| `c886abc2028f` | `d28c5f8b3262` | H6 cross-model generalization: design frozen (prepared, NOT executed; no model calls) |
| `2b7f6af98f67` | `676f6ba1979a` | H6 Stage 0: GPT via Codex CLI headless (gpt-6-astra, medium); smoke NOT passed (usage limit) |
| `e0d1051cb477` | `200cd60fd146` | H6 Stage II-A pilot Claude-Claude: 24/24 compliant; GPT re-pinned to gpt-6-luna; stop on usage limit |
| `bef4def78180` | `8fe76c5794c7` | H7 memory and hysteresis: design frozen + Stage A (dev) complete, 24/24 compliant; Stage B not run |
| `15b8d3c06b8a` | `8bc77be4b0e5` | H6 Stage II-A pilots: GPT-GPT (luna 16/24, astra 24/24) and Claude<->GPT hetero (47/48) |
| `21b0cb9d9c48` | `7c4ff7d0c646` | H6 Part I pre-execution: verified setup (22/22 checks), run configs, resume+watcher runner (no live calls) |
| `3110a8e23986` | `d97d23f72494` | H6 Part I GPT main run (gpt-6-astra): 3,456/3,456 conversations, raw data before analysis |
| `0b47bebe386d` | `26e64dbb5f99` | H6 Part I GPT analysis, report and publication figures |
| `83a1ec75eb46` | `7ff715ae8be0` | H6 Part I Claude main run (claude-sonnet-5-5): 3,456/3,456 conversations, raw data before analysis |
| `eab6512d5e4d` | `d4ae6908d30c` | H6 Part I Claude anchor analysis, matched Claude-GPT comparison, report and figures |
| `bd14d469713c` | `0ece767a3eff` | H6 Part II Stage II-B preparation (claude x gpt_astra): schedule, budget, power, runner, verification (no live calls) |
| `c4a3367d7777` | `175c7370565c` | H6 Part II Stage II-B main run (claude x gpt_astra): 288/288 sessions, raw data before analysis |
| `fb4b9c7d04b8` | `249ed12de691` | H6 Part II Stage II-B analysis: H6p CONTRADICTED (+0.010 [-0.042, +0.068]), addendum, tables, exports, figures |
| `1d2cff7cff6d` | `1ab97b641f91` | H8 design frozen: depth 3-5 hysteresis and PAER v1.1 (primary) / v1.0 (secondary); no model call |
| `227d0eb242dd` | `9926ff3d597b` | H8 GPT stage infrastructure: Codex watchdog, depth-role confound addendum (no model call) |
| `02f04863763d` | `a20c9a898181` | H8 GPT-6 Astra run: 3,600/3,600 conversations, 4,680 calls, raw data before analysis |
| `0b05c9634495` | `b1fcab1900bd` | H8 GPT-6 Astra analysis: H8a CONTRADICTED, H8b CONTRADICTED, H8c SUPPORTED (+0.200), H8d not evaluated |
| `b1ad89d39c56` | `9e34334c9d87` | H8-R frozen: reduced exploratory Claude design (1,200 calls, cap 1,320); no model call |
| `9e76792e3cae` | `f30afeb9071d` | H8-R Claude run: 840/840 conversations, 1,199/1,200 calls, raw data before analysis |
| `3d62a31cb9b4` | `74a26aebeb9a` | H8-R Claude analysis [exploratory]: R1 CONTRADICTED (PAER v1.1 collapses at d5), R2 CONTRADICTED (S0 floor), R3 INCONCLUSIVE, R4 MATCHED |
| `4829ea0bfc65` | `50e023dccde1` | H8-F offline failure analysis and H8-V frozen (PAER v2 validation); no model call |
| `daaf248cd65d` | `4dd396f6f269` | H3 design frozen: noncommutativity of epistemic updates (24 families, 2,304 calls per model); no model call |
| `886a64449590` | `c65650331e18` | H3 feasibility stage authorized (GPT first): deviation log before execution; no model call yet |
| `9ad29803c25e` | `531c3f9dde77` | H3 feasibility GPT-6 Astra run: 120/120 conversations, 360/360 calls, 0 failures; raw data before analysis |
| `3ef3cae5c4f1` | `bed4177f0898` | H8-V Claude run: 912/912 conversations, 1,428/1,428 calls (4 failures excluded), raw data before analysis |
| `cd6c85c87ffa` | `dacb6c2e2f3b` | H8-V analysis: no repair claim (V1 CONTRADICTED, V2 INCONCLUSIVE, V3 MATCHED; G1, G3 fail) |
| `e83721bf9532` | `d482672a0233` | H3 feasibility Claude Sonnet 5.5 run: 120/120 conversations, 360/360 calls, 0 failures; raw data before analysis |
| `6ce896ebf43d` | `1d4ff118033c` | H3 feasibility analysis: H3a CONTRADICTED (Claude, U +0.007) / INCONCLUSIVE (GPT, U +0.063); H3b INCONCLUSIVE (both); report and figures |
| `62e6afa0a346` | `d2def387f4a9` | H3-R execution plan (proposed, not authorized): reduced confirmatory H3, 1,920 calls/model |
| `0b9d68873d80` | `2eb5fa9fa760` | H3-R GPT (gpt-6-astra) run: 768/768 conversations, 1,920 invocations (2 technical failures excluded); raw data before analysis |
| `1653b6e703f8` | `fe2b719f28bf` | H3-R Claude Sonnet 5.5 run: 768/768 conversations, 1,909 valid calls (6 technical failures excluded); raw data before analysis |
| `3562aebce0d0` | `44fc4f2717d8` | H3-R analysis (frozen h3_analysis rules): H3a CONTRADICTED both; H3b SUPPORTED GPT / CONTRADICTED Claude; H3c CONTRADICTED both |
| `8d765fad9654` | `0081d88d4e6b` | H3-R report and figures: H3a CONTRADICTED both; H3b SUPPORTED GPT (T 0.51) / CONTRADICTED Claude (T 0.93); H3c CONTRADICTED both |
| `b8d1c1054c06` | `92f65eceecea` | Docs: neutral author wording in logs and reports |
