# Primary Outcomes (pre-specified, per research question)

Five outcome measures, defined independently; one **primary** per RQ is fixed
*before* new data. Distinguishing (as required): **factual accuracy** (vs world),
**belief attribution** (what X says about Y), **epistemic justification** (warrant
under a stated policy), and **actual acceptance** (Y's elicited belief).

| id | outcome | definition | distinct from |
|---|---|---|---|
| A | formal warrant | answer == oracle under policy π | accuracy, prediction |
| B | cross-agent prediction | X's attribution == Y's elicited answer | warrant (no deductive certainty needed) |
| C | behavioral consistency | action/message == own elicited belief | warrant, prediction |
| D | counterfactual path dependence | higher-order error(treatment) − error(matched control), order ≥ 2 | raw condition difference |
| E | higher-order recovery | higher-order accuracy after correction, by order and condition | first-order accuracy |

## RQ → primary outcome (secondary in parentheses)
- **RQ1 path dependence** → **D** (A, E).
- **RQ2 higher-order recovery** → **E** (A, B).
- **RQ3 non-commutativity** → **A** on oracle-equivalent order pairs (D).
- **RQ4 repair / acknowledgment** → **D** comparing C3 vs C1 (E).
- **RQ5 cross-model** → **E** aggregated by family/pair-type (A, B).

## Decision rules
- Warrant is reported under all three acceptance policies; the **primary** policy
  is conservative (pre-declared), with cooperative/strict as sensitivity. We do
  **not** pick the policy that maximises a model's score.
- A divergence counts as **genuine higher-order recovery failure** only if it is
  BOTH unwarranted under the primary policy AND a mis-prediction of the other
  agent's elicited belief (outcome A fails AND outcome B fails). Otherwise it is
  reported as an acceptance/interpretation difference.
- Higher-order outcomes are computed on **depth-foil** probes (order answer ≠
  agent's own first-order answer); non-foil probes reported separately.
- Negative results are informative: failing to reject the null for H1/H2/H4 is a
  reportable finding (no hysteresis demonstrated), not a discard.
