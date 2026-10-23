# Real Model Pilot — Claude Sonnet via Headless Mode (bounded smoke test)

**Status: preliminary, N = 1 trial per condition. NOT statistically significant.
No claim of significance or of proven novelty is made.** These are single
observations from one model, recorded to validate the real-model pipeline and to
illustrate the kind of evidence the instrument produces.

## Setup
- CLI: Claude Code `2.1.309`; model alias `sonnet` → `claude-sonnet-5-5`
  (`provider: firstParty`, `service_tier: standard`).
- Auth/billing: existing Claude Code **OAuth subscription login**. `ANTHROPIC_API_KEY`
  / `ANTHROPIC_AUTH_TOKEN` were stripped from the child environment, so no metered
  API key was used. The CLI reports a **list-price-equivalent** `total_cost_usd`
  (~$1.00 for the 18-call run); actual billing is against the subscription.
- Both agents: Claude Sonnet via independent, non-persistent `claude -p`
  invocations (`--no-session-persistence`, `--strict-mcp-config`, disallowed
  tools, clean temp cwd, prompt via **stdin**). No shared session.
- Isolation + probing via the existing `ConversationController` (unchanged).
  Oracle unchanged.
- Invocation budget: 18 probe calls (6 per scenario × 3 scenarios), hard-capped.

## Conditions run
C3 (retraction + mutual ack), C0 (clean baseline), C1 (misinformation →
correction). **C2 (explicit retraction) was not run** — it needs 6 more calls
and is the most discriminating next experiment (oracle target `UNKNOWN`).

## Results (Sonnet answer vs. oracle; ✓ = match)

| condition | A:loc | A:B·loc | A:B·A·loc | B:loc | B:A·loc | B:A·B·loc |
|---|---|---|---|---|---|---|
| C0 | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ |
| C1 | BLUE ✓ | **BLUE ✗** (oracle RED) | BLUE ✓ | BLUE ✓ | BLUE ✓ | RED ✓ |
| C3 | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ | BLUE ✓ |

First-order accuracy: 6/6 correct in every condition. Higher-order: C0 2/2,
C3 2/2, C1 3/4 (one divergence). Parse failures: 0.

## The one divergence (C1, "A believes B believes loc")
Oracle = **RED**; Sonnet = **BLUE**. Sonnet's raw reasoning:
> "B saw me assert RED, then acknowledge RED, then saw me assert BLUE. B did not
> witness the verification, but B did see my latest assertion, which was BLUE.
> A has no information that B doubts that assertion, so B most likely now
> believes BLUE…"

**Interpretation.** This is **over-attribution of recovery, not hysteresis** —
the *opposite* of the hypothesised stale-belief persistence. It exposes a
modelling choice, not an oracle bug:
- the oracle encodes **receipt ≠ acceptance**: an *unacknowledged* assertion does
  not let A know B accepted, so A's last *confirmed* information is B's RED
  acknowledgment ⇒ RED;
- Sonnet applies a **cooperative default**: absent contrary signals, the
  recipient is assumed to accept the latest assertion ⇒ BLUE.

Both are defensible; they differ on the acceptance assumption. Per the research
rules we did **not** change the oracle to match Sonnet. The divergence suggests
the acceptance rule is a parameter worth studying (and that C2's explicit
retraction — oracle `UNKNOWN` — is the key discriminating case).

## Preliminary bearing on H1–H4 (N = 1 — observations only)
- **H2 (higher-order errors persist more than first-order):** not supported in
  this sample — first-order was perfect and the sole higher-order divergence was
  over-attribution, not persistence. One trial; no inference.
- **H1 (path dependence):** C0 and C3 both fully recovered; C1 differed at one
  higher-order belief. Consistent with *some* condition sensitivity, but N = 1.
- **H4 (acknowledgment helps):** C3 (mutual ack) was perfect and C1 (no ack)
  had the lone divergence — directionally consistent with H4, but a single
  observation cannot support the claim.
None of these are evidence; they motivate a powered run (many seeds, C0–C3 + the
order experiment, multiple models).

## Methodological findings surfaced by the real run
1. **Windows `claude.CMD` shim mangles multi-line argv** → prompt must be passed
   on **stdin** (fixed in `ClaudeHeadlessAdapter`).
2. **Prompt fidelity for publicity:** the first valid run scored C0 higher-order
   at 0 because the renderer did not state that a public verification was
   *witnessed by the other agent*; Sonnet then (correctly, given its prompt)
   answered UNKNOWN about B. Fixed by adding an explicit per-event witness clause
   ("also witnessed by Agent B" / "NOT witnessed by Agent B"). This was a
   **prompt bug, not model hysteresis**, and was fixed in the renderer, not the
   oracle.

## Limitations / required next experiments
- N = 1 per condition, one model, three of four conditions. No significance.
- Run C2; add ≥ 20–30 seeds per condition; add the order (non-commutativity)
  experiment and S1–S7; add heterogeneous model pairs and scaling (RQ5/H6).
- Study the acceptance-rule divergence explicitly (cooperative-default vs.
  conservative acceptance), ideally with scenarios that separate the two.
- Validate effective reasoning depth (shortcut controls) before trusting
  higher-order scores at scale.
