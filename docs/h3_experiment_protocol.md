# H3 — Noncommutativity of Epistemic Updates — Experiment Protocol

**Status.** Design frozen before any H3 model call; no live LLM call has been made. Authorization of the model stages is pending. The binding decisions are in `docs/h3_preregistration.md`; the frozen numbers are in `results/h3_manifest.json`.

## 1. Research question

Does changing the **order** of epistemic updates change LLM agents' higher-order belief attributions **beyond what the formal oracle justifies**?

The original programme hypothesis (`docs/hypotheses.md`) is:

> **H3 — Update-order sensitivity.** Responses differ between orderings the oracle deems equivalent (unjustified order sensitivity). *Falsified if* responses are invariant across oracle-equivalent orderings.

This protocol tests that statement directly (H3a). It adds two separately specified extensions: H3b (does the model *track* order where the oracle says order matters?) and H3c (does frozen PAER v1.0 help?).

## 2. How H3 differs from earlier order manipulations

| study | what is reordered | oracle status of the reordering | what was measured |
|---|---|---|---|
| **H1 correction timing** (`docs/h1_h2_*`) | the correction block relative to **inert public filler notices** (layouts a / b) | equivalent (bisimilar) | whether answers change with *when* a correction arrives |
| **Protocol Invariance** (`docs/h3_h4_*`) | nothing is reordered: the **acknowledgment regime** changes (none / delivery / mutual) with a bare retraction | equivalent targets | whether answers stay the same under protocols that leave the warrant unchanged |
| **H3 (this study)** | two **substantive, evidence-bearing update blocks** are swapped (a misreading claim, a private verification with correction, a private verification with report), and separately the **world-changing RESET** is swapped with an evidence block | **verified case by case**: commutative swaps (bisimilar) *and* noncommutative swaps (a certified target changes) | (a) unjustified order sensitivity on commutative pairs, beyond exact-repeat noise; (b) tracking of legitimate order dependence on noncommutative pairs; (c) PAER |

H1 moved one update against inert padding, so only one kind of reordering existed and the oracle always said "equivalent". In H3 both swapped events carry evidence, often **conflicting** evidence: the misread claim against the recipient's own verification. An order heuristic (recency or primacy) changes its answer on every commutative pair (eligibility E5); the oracle does not. H3 also contains genuinely noncommutative pairs, so an order-*blind* model cannot pass. No H1 or Protocol Invariance datum is reused or reinterpreted.

## 3. The formal model

### 3.1 The H3 game (`rich/h3_protocol.py`)

H3 uses the F2-HO-R dyadic game of H1–H8 (source *s* reads a display and sends a reading; messages and replies can be lost; private verifications are always correct; corrections and reports; acknowledgment regimes none / delivery / mutual). The oracle is unchanged: `rich/model.py`, interpreted systems with Spohn plausibility. Belief is what holds in the κ-minimal runs of the agent's information cell, and nested beliefs are evaluated at other runs.

Two **additive** elements are introduced in a **new module**. No frozen file is modified.

1. **Reorderable blocks.** A history is an order of atomic blocks:

   | block | events |
   |---|---|
   | M | *s* reads the display; sends the reading *m1*; *r* replies |
   | C | *s*'s private verification; if the verified value differs from the reading it sent, the correction *m2* (value or bare retraction) with the item's acknowledgment regime |
   | R | *r*'s private verification; with reports, *r*'s report *m3* (value or flag) and *s*'s reply |
   | X | **RESET**, a public, reliable notice: the queried variable is re-drawn uniformly at random, independently of its earlier value (it may stay the same) |

   M precedes C, because a correction refers to an earlier reading. Every history ends with two inert public notices. The final observation therefore never carries evidence, which removes the "final message position" shortcut.

2. **RESET.** Readings and verifications before X are about the earlier value `loc0`. After X they are about the current value `loc`, which is the queried fact. This is the standard source of noncommutativity: *update* of a changing world, in contrast to *revision* about a static one (Katsuno & Mendelzon). In a static world, conditioning on the same observations commutes unless the order itself is informative.

**Conservative extension (verified).** Without a RESET and with the frozen block orders a / b / r, the H3 builder produces **exactly** the frozen system (same runs, κ, observation texts and rules) for every correction kind, report kind, acknowledgment regime and tested background run (`tests/test_h3.py`, `scripts/h3_verify.py` §2). The H3 game is therefore the earlier game plus the two elements above, and nothing else.

### 3.2 Formal definitions

Let a family fix a protocol variant *V* and an actual run. Let *o* be an order of the blocks, *h_o* the resulting history, and *t_o(c)* = `System.value` of the belief chain *c* (for example *r s r* = "r believes that s believes that r believes …") at the actual run.

- **Same evidence.** *o* and *o′* contain the same events if every agent's observations in *h_o* and *h_{o′}* are the same multiset of texts. Then message counts, evidence exposure, source reliability and prompt length are identical by construction.
- **Commutative pair.** The actual runs of *h_o* and *h_{o′}* are 6-bisimilar, and *t_o(c) = t_{o′}(c)* for every alternating chain *c* of depth 1–5 from either agent.
- **Noncommutative pair at depth d\*.** For the asked agent *Y*, *t_o(c_d) = t_{o′}(c_d)* for every chain *c_d* of *Y* with *d < d\**, and *t_o(c_{d\*}) ≠ t_{o′}(c_{d\*})*. The order effect lives exactly at depth *d\**.
- **Depth certification** (`selection.certifiable`; explicit certificates by bisimulation and formula enumeration). A depth-*k* probe is *genuinely depth-dependent* if there is a run in which *Y*'s depth-(*k*−1) theory is identical but the target differs. Otherwise it is only *syntactically* nested: a depth-(*k*−1) rule could answer it.

Swapping two blocks is **never assumed** to preserve equivalence. Every pair is classified by the oracle.

### 3.3 Families

A **family** consists of:
- one H3/H4 structure (report variant × background run of the channel);
- a correction kind;
- an acknowledgment regime;
- an asked role (source or recipient);
- three orders of the same blocks:

| member | definition |
|---|---|
| **o0** | reference order |
| **oc** | o0 with two adjacent **evidence** blocks swapped (M↔R or C↔R) |
| **on** | o0 with the RESET swapped with an adjacent evidence block |

**Eligibility.** Every check is formal and is made in both name assignments (source = A and source = B) on the family's own surface:

| | requirement |
|---|---|
| E1 | same evidence in o0, oc, on |
| E2 | (o0, oc) commutative (6-bisimilar, all targets of depth 1–5 equal) |
| E3 | (o0, on) noncommutative at *d\** ∈ {1, 2} (the screen finds no certified *d\** = 3 in this game), and the contrast target is depth-certified in both orders when *d\** ≥ 2 |
| E4 | recorded, not required: certification of the commutative probes at depths 2 and 3 (genuine vs syntactic depth) |
| E5 | an order heuristic (recency, primacy or post-RESET recency) changes its answer between o0 and oc on at least one asked probe, where the oracle does not |

**Selection.**
- At most one family per structure × correction × acknowledgment variant, so families are independent statistical units.
- Seeded (20261125), round-robin stratified over (contrast depth, asked role).
- New surfaces t11–t14 (never shown to any model), assigned cyclically. Eligibility is re-verified on the assigned surface.

### 3.4 Probes and depth

**Probes.**
- Every conversation asks the asked agent's alternating belief chains of depth 1, 2 and 3.
- Each probe is a separate stateless call.
- The same probes are asked in o0, oc and on.
- In on, the contrast probe has a different target; every shallower probe has the same target. This gives the **depth-localization** check: answers should change only at *d\**.

**Depth 4 is not used.**
- The screen of depth-4 certification on commutative probes is reported in the manifest (`depth4_screen`).
- At depth 4 the H3 game has no confirmation chain (H8 needed `mutual2` for a depth-4 contrast).
- A depth-4 order contrast would therefore not be certified, and the statistical budget is better spent on independent families (§5).

## 4. Arms, controls and isolation

**Arms.**

| arm | method | members | replicate ids |
|---|---|---|---|
| S0 | frozen-structure prompt (header, setting, observations, question, answer line) | o0, oc, on | 0…R−1 |
| S0rep | **exact repeat**: the same S0 prompts again, independent calls | o0, oc | 100…100+R−1 |
| PAER | the **frozen PAER v1.0 block** (`paer.method_block`, called unchanged) inserted between observations and question, as in `paer.render_method` | o0, oc, on | 0…R−1 |

**Controls.**

| requirement | how it is met |
|---|---|
| same evidence, message count, source reliability, prompt length | E1: permutations of identical observation lines. The prompt length is identical across the three orders of a family (manifest check). |
| identical formal initial state within a pair | Same protocol variant, prior (κ) and actual hidden values. Only the order differs. |
| no recency / final-position shortcut | Two inert notices always come last. In commutative pairs, recency or primacy would change its answer (E5) while the oracle does not. In noncommutative pairs, the shallow `post_reset_latest` and recency rules are scored (manifest `shallow_baselines`); no shallow rule solves both classes (Q < 0.75). |
| counterbalanced roles | Every family is run in both name assignments (source = A, source = B), and asked roles are stratified across families. |
| randomized execution | One seeded random order (seed + 1) over all calls, identical for both models. |
| exact-repeat control | The S0rep arm estimates ordinary model variability on the same prompts. H3a is order discordance **minus** repeat discordance. |
| information isolation | Each prompt is a function of the asked agent's own local state and the public rules. The target is constant on its information cell, and rendering is injective. No partner-private text appears in any prompt (0 leaks). |
| validity of counterfactual pairs | E1–E5 re-verified on the assigned surface, in both name assignments, by `scripts/h3_verify.py` before any call. |

**PAER.**
- PAER v1.0 is used **verbatim**. Its delivery ledger makes only delivery claims, and every one of them is checked against the agent's information cell on every H3 history (manifest `paer_v10_ledger_validity_on_h3`: 0 false claims).
- PAER v1.1 equals v1.0 on the none / delivery / mutual regimes, so it adds nothing here.
- PAER v2 is proposed but not frozen, and is not used.
- PAER has no instruction about RESETs. H3c therefore tests whether the frozen method transfers.

## 5. Statistical design

- **Unit of inference:** the family. Names, probes, replicates and members are aggregated within family.
- **Tests:** family sign-flip (two-sided; exact for ≤ 16 families, else 20,000 random flips) and a 95% family bootstrap (10,000, seed 0), using the routines of all earlier analyses (`h1_analysis._summary`). Holm correction over H3a–H3c within each model.
- **Power:** simulation (`rich/h3_power.py`, `results/h3_power.json`).
  - Logistic accuracy with family and probe random effects.
  - Mostly systematic errors.
  - Exact-repeat discordance calibrated to the H8 S0 exact-repeat arms: GPT-6 Astra 0.078, Claude 0.05.
  - Grid over F ∈ {12, 16, 20, 24} and R ∈ {1, 2}.
- The frozen size, budget and feasibility option are in the pre-registration §5.

## 6. Execution (after authorization only)

```
python scripts/h3_verify.py                                            # offline, must PASS
python scripts/h3_run.py --slot gpt_astra --prefix results/h3_gpt_astra_s1            # dry run
python scripts/h3_run.py --slot gpt_astra --prefix results/h3_gpt_astra_s1 --execute  # needs authorization
python scripts/h3_run.py --slot claude    --prefix results/h3_claude_s1    --execute  # needs authorization
git add results/h3_*_raw.jsonl results/h3_*_sessions.jsonl ... && git commit   # raw data BEFORE analysis
python scripts/h3_analyze.py
python paper/figure_scripts/figs_h3.py
```

**Runner.**
- The runner refuses to start if any frozen file differs from `results/h3_manifest.json`.
- It uses the frozen H6 Part I run loop unchanged: crash-safe ledger, resume, 3-failure watcher, model and CLI drift guards.
- It is bound to the H3 builder and renderer in-process (`scripts/h3_run.py: bind_h3`).

## 7. Publication-ready visualization plan (`paper/figure_scripts/figs_h3.py`)

Every figure is written as PDF + SVG + 400-dpi PNG, with its CSV in `paper/figure_data/` and a caption in `paper/figures/H3_CAPTIONS.md`.

**Design figure (generated now).**

| figure | content |
|---|---|
| `fig_h3_power` | power by families and replicates |

**Results figures (generated only from `results/h3_analysis.json`; never before).**

| figure | requested view | content |
|---|---|---|
| `fig_h3_classes` | commutative vs noncommutative | U and T per model and arm, family CIs, decision bands |
| `fig_h3_sensitivity` | correct vs incorrect order sensitivity | unchanged / changed in the oracle's direction / changed wrongly; descriptive |
| `fig_h3_depth` | accuracy by depth | per order member; U by depth |
| `fig_h3_models` | Claude vs GPT on matched scenarios | per-family scatter and model differences with CI |
| `fig_h3_paer` | S0 vs PAER | Q, U, T with CIs and the H3c decision |
| `fig_h3_errors` | error categories | over-attribution, under-attribution, stale, other, invalid |

Effect sizes are reported as family-mean differences with 95% CIs on the probability scale. The results figures were tested offline on mock analyses only (§9 of the pre-registration).

## 8. Remaining threats to validity

1. **The RESET is an artificial device.** It is the cleanest way to obtain noncommutativity while keeping the evidence multiset identical, but real conversations rarely announce a uniform re-draw. H3b and H3c are therefore claims about this protocol. H3a, the original H3, does **not** depend on the RESET: its pairs swap evidence blocks on the same side of it.
2. **The RESET is present in commutative pairs too.** It appears in all three members (same evidence). This matches the classes, but the RESET rule adds a reasoning demand to every prompt. Order sensitivity on commutative pairs could partly reflect confusion about the RESET rather than pure order effects. The analysis reports U for pairs whose swapped blocks are both after the RESET, where the RESET is irrelevant to the swapped evidence (per-family `cm_swap` and `orders` in the families file).
3. **Correction text with a RESET.** The bare retraction reads "no longer holds" instead of the frozen "was wrong", because after a RESET a reading may have been right when made. Results on retraction families are not directly comparable with the frozen retraction wording.
4. **Systematic errors.** Earlier stages show mostly deterministic errors (for example Claude's over-attribution). A model can be consistently wrong in both orders, so U = 0 with low accuracy. H3a is about order sensitivity, not accuracy; accuracy and Q are reported alongside.
5. **Exact-repeat control.** It assumes that model variability is the same in o0 and oc. Repeats are run for both members, and Rep is averaged over them.
6. **Depth.** Some commutative probes at depths 2–3 are only syntactically nested (E4 recorded). H3a is reported separately for certified and uncertified probes. Depth 4 is not covered.
7. **Hosted models.** The serving version can change, and Codex does not report the serving model. Two models are tested and the results do not rank them.
8. **Behavioural measurement.** Differences in answers show order sensitivity of the *responses*. They do not show a change in internal belief states.
9. **Multiplicity.** Holm applies within a model over three tests. Secondary analyses are labelled and make no confirmatory claim.
10. **Same family pool as H4/H8.** The structures are the H3/H4 structures (on new surfaces with new block orders). Prompts are not identical to any earlier prompt (manifest check), but the protocol rules are familiar to neither model beyond their H4–H8 exposure in separate stateless calls.
