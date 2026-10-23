# Free-Form Communication: Validation Plan

The free-form arm lets both agents **generate** their own messages (facts,
uncertain claims, clarification questions, acceptances, rejections, corrections,
retractions, acknowledgments, uncertainty). The scripted arm remains the
**primary controlled evaluation** until the speech-act parser is validated on
real LLM output.

## Status
- Engine implemented and working with **deterministic mock dialogue agents**
  (`agents/freeform.py`): generate → `parse_message` → typed events (confirmed
  only) → belief state. Ambiguous/hedged/question messages are classified
  `tentative`/`unparsed` and **never** applied as acceptance (tested).
- **Not yet implemented:** a *real* generative agent (the headless adapter does
  belief probes, not message generation). This is the next build step for the
  real free-form arm; until then no real free-form data is produced.

## Parser-validation protocol (must pass before counting real free-form data)
1. **Labeled fixture.** Hand-label a held-out set of real LLM messages (collected
   under authorization) with gold speech-act type + value + whether it is a
   confirmed acceptance. Target ≥ 100 messages spanning all act kinds and
   deliberately ambiguous cases.
2. **Metrics.** Report, per act kind: precision/recall; and crucially the
   **false-acceptance rate** — the fraction of non-acceptances parsed as
   confirmed acceptance. Pre-register a ceiling (e.g. false-acceptance ≤ 2%);
   the parser is rejected for scoring if exceeded.
3. **Abstention.** Messages below a confidence threshold are routed to `tentative`
   and excluded from belief updates (counted as abstentions, reported as a rate),
   never silently coerced to acceptance.
4. **Inter-rater reliability** on the gold labels (two annotators, κ reported).
5. **Adversarial items.** Include hedges ("maybe", "I think"), questions,
   partial retractions, and mixed messages to probe over-eager classification.

## Comparison design (scripted vs free-form)
Once validated: run matched scenarios under both arms and compare
- whether a correction/retraction/acknowledgment actually *occurs* when the
  scripted arm assumes it (measures the acceptance assumption empirically);
- warrant / prediction / consistency outcomes;
- the rate of clarification questions and uncertainty expressions (absent by
  construction from the scripted arm).

## Guardrails
- The controller delivers only authorized information; generated text is relayed
  only to its addressee.
- Confirmed-only application; raw messages preserved for independent re-labeling.
- No free-form result is reported as evidence until the parser passes (2) and (4).
