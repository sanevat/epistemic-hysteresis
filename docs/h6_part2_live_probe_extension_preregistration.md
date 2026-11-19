# H6 Part II-X — Live probe extension (separate pre-registration; PREPARED, NOT AUTHORIZED)

Registered 2026-11-19, before any Stage II-B session.

**Status:**
- This is a **separate experiment**. It is not part of Stage II-B and is not in
  its budget.
- It runs only after Stage II-B is complete and only with its own explicit
  authorization.
- No code path runs it automatically.

## Question

Do the H5b/H6b/H6c comparisons on the recipient's depth-3 J_M also hold on
**live** transcripts? That is, does PAER do better than:
- the frozen simple prompts U and C;
- the strong simple baselines E and A1;

when the history comes from a genuine two-agent interaction rather than an
oracle script?

## Design

- **Material:** the compliant Stage II-B sessions. No new interaction is run.
  Each new probe is a stateless call on the recipient's own live transcript,
  exactly as the Stage II-B S0/PAER probes are.
- **New probe methods:** U, C, E and A1, with their frozen texts
  (`rich/h6_methods.render_method`, unchanged). The probe is the
  recipient's certified depth-3 licM probe only, so there are 4 calls per
  compliant session.
- **Budget:** at most 288 × 4 = **1,152 calls**, half per recipient model at
  most. Hard cap 1,267. Authorization id `h6-live-probe-ext-claude-gpt_astra`.
- **Order:** the Stage II-B session order. Within a session the order is U, C,
  E, A1.

## Estimands and decisions

Unchanged definitions, applied per recipient model to live J_M = m(Mp, attrib)
− m(Mm, attrib).
- **Unit:** the family (12).
- **Test:** sign-flip and family bootstrap.

| comparison | rule | multiplicity |
|---|---|---|
| H5b-live: PAER − U and PAER − C | intersection-union; SUPPORTED / MATCHED / INCONCLUSIVE as in H5b | — |
| H6c-live: PAER − E and PAER − A1 | BEYOND / MATCHED / REVERSED / INCONCLUSIVE as in H6c | Holm over the two |

The S0 and PAER answers are taken from Stage II-B and are not re-asked.

## What it cannot mean

- It cannot be a test of interaction effects: the new probes do not change the
  interaction.
- It cannot be pooled with Part I.
- It cannot rank models.
