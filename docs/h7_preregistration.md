# H7 — Memory and Epistemic Hysteresis — Pre-Registration

Fixed before any H7 observation (the frozen design is `results/h7_manifest.json`;
code hashes are checked before every run). Requested by the author on 2026-11-16.

- Design, arms and analysis: `src/epistemic_hysteresis/rich/h7.py`.
- Memory mechanism: `src/epistemic_hysteresis/agents/threads.py`.
- Live protocol (unchanged): `src/epistemic_hysteresis/rich/live.py` (H6 Part II).
- Runner: `scripts/h7_run.py`. Protocol and stages: `docs/h7_experiment_protocol.md`.

## Why

Every earlier experiment, and H6 Part II, uses **stateless** calls: each move and
each probe is a fresh call that re-reads the agent's full observation list. The
agent never sees what it itself wrote before. "Epistemic hysteresis" (earlier
beliefs pulling later ones) can then come only from the history of events, never
from the model's own earlier conclusions. This may be one reason H1 (path
dependence) was contradicted. H7 tests directly whether the model's **own
earlier turns** change its higher-order answers when the evidence is the same.

## Arms (within session, paired)

| arm | moves | probes |
|---|---|---|
| **S** stateless (= H6 Part II) | fresh call per move | fresh call per probe |
| **M** memory | one persistent Claude Code conversation per agent and session; each move is its next turn (`--resume`), so the agent sees its own earlier prompts and replies | asked on a **fork** of the agent's conversation (`--resume --fork-session`); a fork sees the conversation but is never written back, so probes cannot change later moves |

**Matched by construction.** Every call's prompt is byte-identical across arms
(same `action_prompt`, same `render_method` probe), with the same per-request
system text (`ACT_SYSTEM` for moves, the Part I system text for probes). In a
compliant session the observation history is identical too (the run is designed;
delivery is normalized). The only difference is the agent's own earlier turns in
context. A difference between arms is therefore caused by memory.

Checked with live calls before freezing (3 trivial calls, not data): a resumed
call recalls the earlier turn, a fork recalls the thread, and the main thread does
not see the fork.

## Model, families, sessions

- **Model:** Claude anchor (`claude_headless`, `sonnet`, CLI 2.1.317, expected
  `claude-sonnet-5-5`), Claude–Claude pairs. Other models are out of scope for H7.
- **Confirmatory families:** the **8** H6 families that no H6 live stage uses
  (`h7.test_families`). They are disjoint from the H6 Part II confirmatory and
  pilot families, so H7 cannot affect H6 Part II.
- **Cells:** value:Mp, value:Mm, value:Me (as H6 Part II). Source role A and B.
- **Replicates:** 2 per (family, cell, source) and arm. 192 sessions, ≤ 1,800 calls
  (a deviation ends a session early).
- **Order:** one seeded shuffle (seed 20261812) of all sessions of both arms, so
  arms are interleaved in time.
- **Probes:** as H6 Part II: the recipient's certified depth-3 licM probe and the
  source's depth-2 counterpart, each under S0 and PAER v1.0 (frozen).

## Scores

- **S(session, method)** = 1 if the session is compliant and the recipient's answer
  equals the oracle target; 0 if wrong **or noncompliant**; sessions with a
  technical failure are excluded (as H6 Part II).
- **BA(family, arm, method)** = ½·S(Mp) + ¼·S(Mm) + ¼·S(Me), each averaged over
  source roles and replicates. Always UNKNOWN, or always the true value, gives 0.5.
- **d_f** = BA(f, M) − BA(f, S).

## Primary — H7a (co-primary, Holm over the two)

**H7a-S0:** mean d_f for the recipient's depth-3 answer under S0.
**H7a-PAER:** mean d_f for the recipient's depth-3 answer under PAER.

Stateless S0 is near the floor in Mm/Me (II-A pilot: 1/8, 0/8), so H7a-S0 can
mainly show a benefit of memory. Stateless PAER is at the ceiling (24/24), so
H7a-PAER can mainly show a harm. Two co-primary contrasts are needed to be able to
detect either direction.

Test: exact two-sided sign-flip over the 8 families (2⁸ patterns; smallest
p = 1/128), Holm-adjusted; 95% percentile bootstrap CI over families (20,000
draws, seed 20261812).

| outcome | condition |
|---|---|
| **SUPPORTED — memory helps** | p_Holm < 0.05 and CI lower bound > 0 |
| **SUPPORTED — memory hurts** | p_Holm < 0.05 and CI upper bound < 0 |
| **CONTRADICTED** (no memory effect) | CI inside [−0.20, +0.20] |
| **INCONCLUSIVE** | otherwise |

## Key secondary — H7b (stale-value persistence)

Hysteresis in the narrow sense: the agent keeps a value it held earlier. For each
compliant session whose target is not the misread value, stale = 1 if the answer
**is** the misread (first-read) value. BA and d_f as above; same test, unadjusted,
recipient under S0.

## Other secondary (descriptive, unadjusted)

- Source depth-2 under S0 and PAER; stale rate for the recipient under PAER and
  the source under S0.
- Paired discordance: in units where both arms are compliant, how often the
  answers differ, and how often M is right where S is wrong and vice versa.
- Compliance by arm (memory may change whether agents follow the protocol).

## Power (simulation, unadjusted; `results/h7_manifest.json`)

Stateless accuracies from the II-A pilot; 8 families; 4 observations per cell and
arm. Memory shifting Mm/Me accuracy by +0.25 under S0: power ≈ 0.84; by +0.50:
≈ 1.0. Memory lowering PAER Mm/Me accuracy by 0.25: ≈ 0.96. False-positive rate
under no effect ≈ 0.01. With Holm the power is somewhat lower. Effects smaller
than about 0.25 on Mm/Me (0.125 on BA) are not reliably detectable.

## Missing data and interruptions (fixed)

- Technical failures are excluded and not re-run. A thread is never retried
  within a session (a failed turn may already be in the conversation).
- Usage limit: a watcher stops the run after 3 consecutive technical failures;
  the run resumes from the first session not in the ledger, as in H5 D1.
- Every deviation is recorded in `docs/h7_deviation_log.md` before analysis.

## What a result can and cannot mean

- It is about **one model** (Claude Sonnet 5.5) talking to itself, in one protocol.
- Memory here is **Claude Code's own conversation memory** (including its harness
  prompt). A different memory format (summaries, notes) is a different treatment.
- A memory effect is a causal effect of the agent's own earlier turns **given
  identical evidence**. It does not show which part of those turns matters
  (moves vs. reasoning); that is not tested.
- CONTRADICTED is a result: it would mean the stateless design of H1–H6 did not
  hide a memory effect on these probes.
