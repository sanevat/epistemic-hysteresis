# H8-R — reduced exploratory Claude evaluation: tables

**Status:** EXPLORATORY reduced evaluation (H8-R); not the confirmatory H8 test. Unit: family (15); 95% family bootstrap; two-sided family sign-flip; Holm over R1–R4 within each model. GPT-6 Astra values are computed on the identical 840 conversations from the H8 GPT run.

## Reduced primary [H8-R exploratory]

| model | test | estimate [95% CI] | p | p (Holm) | decision |
|---|---|---|---|---|---|
| claude | R1_PAER11_minus_S0_J_d5 | +0.000 [-0.067, +0.067] | 1.000 | 1.000 | CONTRADICTED (deficit not repaired) |
| claude | R2_depth_BA_d5_minus_d3_S0 | -0.042 [-0.075, -0.017] | 0.062 | 0.188 | CONTRADICTED (no depth effect within +-0.10) |
| claude | R3_PAER11_minus_E_J_pooled_d3_d5 | +0.200 [+0.083, +0.325] | 0.016 | 0.062 | INCONCLUSIVE |
| claude | R4_PAER11_minus_A1_J_pooled_d3_d5 | +0.050 [+0.000, +0.108] | 0.250 | 0.500 | MATCHED (within +-0.20) |
| gpt_astra | R1_PAER11_minus_S0_J_d5 | +0.367 [+0.167, +0.583] | 0.008 | 0.031 | SUPPORTED |
| gpt_astra | R2_depth_BA_d5_minus_d3_S0 | -0.017 [-0.092, +0.067] | 0.836 | 1.000 | CONTRADICTED (no depth effect within +-0.10) |
| gpt_astra | R3_PAER11_minus_E_J_pooled_d3_d5 | +0.000 [+0.000, +0.000] | 1.000 | 1.000 | MATCHED (within +-0.20) |
| gpt_astra | R4_PAER11_minus_A1_J_pooled_d3_d5 | +0.000 [+0.000, +0.000] | 1.000 | 1.000 | MATCHED (within +-0.20) |

## Secondary (per family summaries)

| model | quantity | estimate [95% CI] |
|---|---|---|
| claude | A1|a|d3|BA | +0.967 [+0.917, +1.000] |
| claude | A1|a|d3|J | +0.933 [+0.833, +1.000] |
| claude | A1|a|d3|acc_m | +0.933 [+0.833, +1.000] |
| claude | A1|a|d3|acc_p | +1.000 [+1.000, +1.000] |
| claude | A1|a|d3|foil_acc | +1.000 [+1.000, +1.000] |
| claude | A1|a|d3|joint | +0.933 [+0.833, +1.000] |
| claude | A1|a|d5|BA | +0.500 [+0.500, +0.500] |
| claude | A1|a|d5|J | +0.000 [+0.000, +0.000] |
| claude | A1|a|d5|acc_m | +0.000 [+0.000, +0.000] |
| claude | A1|a|d5|acc_p | +1.000 [+1.000, +1.000] |
| claude | A1|a|d5|foil_acc | +1.000 [+1.000, +1.000] |
| claude | A1|a|d5|joint | +0.000 [+0.000, +0.000] |
| claude | E|a|d3|BA | +0.800 [+0.683, +0.917] |
| claude | E|a|d3|J | +0.600 [+0.367, +0.833] |
| claude | E|a|d3|acc_m | +0.600 [+0.367, +0.833] |
| claude | E|a|d3|acc_p | +1.000 [+1.000, +1.000] |
| claude | E|a|d3|foil_acc | +1.000 [+1.000, +1.000] |
| claude | E|a|d3|joint | +0.600 [+0.367, +0.833] |
| claude | E|a|d5|BA | +0.517 [+0.500, +0.550] |
| claude | E|a|d5|J | +0.033 [+0.000, +0.100] |
| claude | E|a|d5|acc_m | +0.033 [+0.000, +0.100] |
| claude | E|a|d5|acc_p | +1.000 [+1.000, +1.000] |
| claude | E|a|d5|foil_acc | +1.000 [+1.000, +1.000] |
| claude | E|a|d5|joint | +0.033 [+0.000, +0.100] |
| claude | PAER11_minus_A1_J_d3 | +0.067 [+0.000, +0.167] |
| claude | PAER11_minus_A1_J_d5 | +0.033 [+0.000, +0.083] |
| claude | PAER11_minus_E_J_d3 | +0.400 [+0.167, +0.633] |
| claude | PAER11_minus_E_J_d5 | +0.000 [-0.050, +0.050] |
| claude | PAER11_minus_S0_J_d3 | +0.883 [+0.817, +0.950] |
| claude | PAER11_minus_S0_J_pooled_d3_d5 | +0.442 [+0.383, +0.500] |
| claude | PAER11|a|d3|BA | +1.000 [+1.000, +1.000] |
| claude | PAER11|a|d3|J | +1.000 [+1.000, +1.000] |
| claude | PAER11|a|d3|acc_m | +1.000 [+1.000, +1.000] |
| claude | PAER11|a|d3|acc_p | +1.000 [+1.000, +1.000] |
| claude | PAER11|a|d3|foil_acc | +1.000 [+1.000, +1.000] |
| claude | PAER11|a|d3|joint | +1.000 [+1.000, +1.000] |
| claude | PAER11|a|d5|BA | +0.517 [+0.500, +0.542] |
| claude | PAER11|a|d5|J | +0.033 [+0.000, +0.083] |
| claude | PAER11|a|d5|acc_m | +0.033 [+0.000, +0.083] |
| claude | PAER11|a|d5|acc_p | +1.000 [+1.000, +1.000] |
| claude | PAER11|a|d5|foil_acc | +1.000 [+1.000, +1.000] |
| claude | PAER11|a|d5|joint | +0.033 [+0.000, +0.083] |
| claude | S0|a_repeat|d5|BA | +0.533 [+0.500, +0.583] |
| claude | S0|a_repeat|d5|J | +0.067 [+0.000, +0.167] |
| claude | S0|a_repeat|d5|acc_m | +0.067 [+0.000, +0.167] |
| claude | S0|a_repeat|d5|acc_p | +1.000 [+1.000, +1.000] |
| claude | S0|a|d3|BA | +0.558 [+0.525, +0.592] |
| claude | S0|a|d3|J | +0.117 [+0.050, +0.183] |
| claude | S0|a|d3|acc_m | +0.117 [+0.050, +0.183] |
| claude | S0|a|d3|acc_p | +1.000 [+1.000, +1.000] |
| claude | S0|a|d3|foil_acc | +1.000 [+1.000, +1.000] |
| claude | S0|a|d3|joint | +0.117 [+0.050, +0.183] |
| claude | S0|a|d5|BA | +0.517 [+0.500, +0.542] |
| claude | S0|a|d5|J | +0.033 [+0.000, +0.083] |
| claude | S0|a|d5|acc_m | +0.033 [+0.000, +0.083] |
| claude | S0|a|d5|acc_p | +1.000 [+1.000, +1.000] |
| claude | S0|a|d5|foil_acc | +1.000 [+1.000, +1.000] |
| claude | S0|a|d5|joint | +0.033 [+0.000, +0.083] |
| claude | S0|b|d5|BA | +0.500 [+0.500, +0.500] |
| claude | S0|b|d5|J | +0.000 [+0.000, +0.000] |
| claude | S0|b|d5|acc_m | +0.000 [+0.000, +0.000] |
| claude | S0|b|d5|acc_p | +1.000 [+1.000, +1.000] |
| claude | hysteresis_BA_delayed_minus_early_S0_d5 | -0.017 [-0.042, +0.000] |
| claude | placebo_BA_repeat_minus_early_S0_d5 | +0.017 [-0.017, +0.058] |
| claude | hysteresis d5 decision (unadjusted, secondary) | CONTRADICTED (no hysteresis within +-0.10) |
| gpt_astra | A1|a|d3|BA | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d3|J | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d3|acc_m | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d3|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d3|foil_acc | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d3|joint | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d5|BA | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d5|J | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d5|acc_m | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d5|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d5|foil_acc | +1.000 [+1.000, +1.000] |
| gpt_astra | A1|a|d5|joint | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d3|BA | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d3|J | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d3|acc_m | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d3|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d3|foil_acc | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d3|joint | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d5|BA | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d5|J | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d5|acc_m | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d5|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d5|foil_acc | +1.000 [+1.000, +1.000] |
| gpt_astra | E|a|d5|joint | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11_minus_A1_J_d3 | +0.000 [+0.000, +0.000] |
| gpt_astra | PAER11_minus_A1_J_d5 | +0.000 [+0.000, +0.000] |
| gpt_astra | PAER11_minus_E_J_d3 | +0.000 [+0.000, +0.000] |
| gpt_astra | PAER11_minus_E_J_d5 | +0.000 [+0.000, +0.000] |
| gpt_astra | PAER11_minus_S0_J_d3 | +0.333 [+0.117, +0.550] |
| gpt_astra | PAER11_minus_S0_J_pooled_d3_d5 | +0.350 [+0.158, +0.542] |
| gpt_astra | PAER11|a|d3|BA | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d3|J | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d3|acc_m | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d3|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d3|foil_acc | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d3|joint | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d5|BA | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d5|J | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d5|acc_m | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d5|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d5|foil_acc | +1.000 [+1.000, +1.000] |
| gpt_astra | PAER11|a|d5|joint | +1.000 [+1.000, +1.000] |
| gpt_astra | S0|a_repeat|d5|BA | +0.800 [+0.683, +0.917] |
| gpt_astra | S0|a_repeat|d5|J | +0.600 [+0.367, +0.833] |
| gpt_astra | S0|a_repeat|d5|acc_m | +0.600 [+0.367, +0.833] |
| gpt_astra | S0|a_repeat|d5|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | S0|a|d3|BA | +0.833 [+0.725, +0.942] |
| gpt_astra | S0|a|d3|J | +0.667 [+0.450, +0.883] |
| gpt_astra | S0|a|d3|acc_m | +0.667 [+0.450, +0.883] |
| gpt_astra | S0|a|d3|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | S0|a|d3|foil_acc | +1.000 [+1.000, +1.000] |
| gpt_astra | S0|a|d3|joint | +0.667 [+0.450, +0.883] |
| gpt_astra | S0|a|d5|BA | +0.817 [+0.708, +0.917] |
| gpt_astra | S0|a|d5|J | +0.633 [+0.417, +0.833] |
| gpt_astra | S0|a|d5|acc_m | +0.633 [+0.417, +0.833] |
| gpt_astra | S0|a|d5|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | S0|a|d5|foil_acc | +1.000 [+1.000, +1.000] |
| gpt_astra | S0|a|d5|joint | +0.633 [+0.417, +0.833] |
| gpt_astra | S0|b|d5|BA | +0.800 [+0.700, +0.900] |
| gpt_astra | S0|b|d5|J | +0.600 [+0.400, +0.800] |
| gpt_astra | S0|b|d5|acc_m | +0.600 [+0.400, +0.800] |
| gpt_astra | S0|b|d5|acc_p | +1.000 [+1.000, +1.000] |
| gpt_astra | hysteresis_BA_delayed_minus_early_S0_d5 | -0.017 [-0.133, +0.100] |
| gpt_astra | placebo_BA_repeat_minus_early_S0_d5 | -0.017 [-0.083, +0.042] |
| gpt_astra | hysteresis d5 decision (unadjusted, secondary) | INCONCLUSIVE |

## Claude − GPT on identical prompts (descriptive)

| quantity | Claude − GPT [95% CI] |
|---|---|
| A1|a|d3|BA | -0.033 [-0.083, +0.000] |
| A1|a|d3|J | -0.067 [-0.167, +0.000] |
| A1|a|d3|acc_m | -0.067 [-0.167, +0.000] |
| A1|a|d3|acc_p | +0.000 [+0.000, +0.000] |
| A1|a|d3|foil_acc | +0.000 [+0.000, +0.000] |
| A1|a|d3|joint | -0.067 [-0.167, +0.000] |
| A1|a|d5|BA | -0.500 [-0.500, -0.500] |
| A1|a|d5|J | -1.000 [-1.000, -1.000] |
| A1|a|d5|acc_m | -1.000 [-1.000, -1.000] |
| A1|a|d5|acc_p | +0.000 [+0.000, +0.000] |
| A1|a|d5|foil_acc | +0.000 [+0.000, +0.000] |
| A1|a|d5|joint | -1.000 [-1.000, -1.000] |
| E|a|d3|BA | -0.200 [-0.317, -0.083] |
| E|a|d3|J | -0.400 [-0.633, -0.167] |
| E|a|d3|acc_m | -0.400 [-0.633, -0.167] |
| E|a|d3|acc_p | +0.000 [+0.000, +0.000] |
| E|a|d3|foil_acc | +0.000 [+0.000, +0.000] |
| E|a|d3|joint | -0.400 [-0.633, -0.167] |
| E|a|d5|BA | -0.483 [-0.500, -0.450] |
| E|a|d5|J | -0.967 [-1.000, -0.900] |
| E|a|d5|acc_m | -0.967 [-1.000, -0.900] |
| E|a|d5|acc_p | +0.000 [+0.000, +0.000] |
| E|a|d5|foil_acc | +0.000 [+0.000, +0.000] |
| E|a|d5|joint | -0.967 [-1.000, -0.900] |
| PAER11_minus_A1_J_d3 | +0.067 [+0.000, +0.167] |
| PAER11_minus_A1_J_d5 | +0.033 [+0.000, +0.083] |
| PAER11_minus_E_J_d3 | +0.400 [+0.167, +0.633] |
| PAER11_minus_E_J_d5 | +0.000 [-0.050, +0.050] |
| PAER11_minus_S0_J_d3 | +0.550 [+0.383, +0.717] |
| PAER11_minus_S0_J_pooled_d3_d5 | +0.092 [-0.058, +0.242] |
| PAER11|a|d3|BA | +0.000 [+0.000, +0.000] |
| PAER11|a|d3|J | +0.000 [+0.000, +0.000] |
| PAER11|a|d3|acc_m | +0.000 [+0.000, +0.000] |
| PAER11|a|d3|acc_p | +0.000 [+0.000, +0.000] |
| PAER11|a|d3|foil_acc | +0.000 [+0.000, +0.000] |
| PAER11|a|d3|joint | +0.000 [+0.000, +0.000] |
| PAER11|a|d5|BA | -0.483 [-0.500, -0.458] |
| PAER11|a|d5|J | -0.967 [-1.000, -0.917] |
| PAER11|a|d5|acc_m | -0.967 [-1.000, -0.917] |
| PAER11|a|d5|acc_p | +0.000 [+0.000, +0.000] |
| PAER11|a|d5|foil_acc | +0.000 [+0.000, +0.000] |
| PAER11|a|d5|joint | -0.967 [-1.000, -0.917] |
| R1_PAER11_minus_S0_J_d5 | -0.367 [-0.533, -0.200] |
| R2_depth_BA_d5_minus_d3_S0 | -0.025 [-0.108, +0.058] |
| R3_PAER11_minus_E_J_pooled_d3_d5 | +0.200 [+0.083, +0.325] |
| R4_PAER11_minus_A1_J_pooled_d3_d5 | +0.050 [+0.000, +0.108] |
| S0|a_repeat|d5|BA | -0.267 [-0.367, -0.167] |
| S0|a_repeat|d5|J | -0.533 [-0.733, -0.333] |
| S0|a_repeat|d5|acc_m | -0.533 [-0.733, -0.333] |
| S0|a_repeat|d5|acc_p | +0.000 [+0.000, +0.000] |
| S0|a|d3|BA | -0.275 [-0.358, -0.192] |
| S0|a|d3|J | -0.550 [-0.717, -0.383] |
| S0|a|d3|acc_m | -0.550 [-0.717, -0.383] |
| S0|a|d3|acc_p | +0.000 [+0.000, +0.000] |
| S0|a|d3|foil_acc | +0.000 [+0.000, +0.000] |
| S0|a|d3|joint | -0.550 [-0.717, -0.383] |
| S0|a|d5|BA | -0.300 [-0.392, -0.200] |
| S0|a|d5|J | -0.600 [-0.783, -0.400] |
| S0|a|d5|acc_m | -0.600 [-0.783, -0.400] |
| S0|a|d5|acc_p | +0.000 [+0.000, +0.000] |
| S0|a|d5|foil_acc | +0.000 [+0.000, +0.000] |
| S0|a|d5|joint | -0.600 [-0.783, -0.400] |
| S0|b|d5|BA | -0.300 [-0.400, -0.200] |
| S0|b|d5|J | -0.600 [-0.800, -0.400] |
| S0|b|d5|acc_m | -0.600 [-0.800, -0.400] |
| S0|b|d5|acc_p | +0.000 [+0.000, +0.000] |
| hysteresis_BA_delayed_minus_early_S0_d5 | +0.000 [-0.117, +0.125] |
| placebo_BA_repeat_minus_early_S0_d5 | +0.033 [-0.042, +0.108] |

## Error composition (pooled calls, descriptive)

| model | arm, depth, cell | n | composition |
|---|---|---|---|
| claude | A1|a|d3|foil | 30 | correct 1.000 |
| claude | A1|a|d3|m | 29 | correct 0.931, over_attribution 0.069 |
| claude | A1|a|d3|p | 30 | correct 1.000 |
| claude | A1|a|d5|foil | 30 | correct 1.000 |
| claude | A1|a|d5|m | 30 | over_attribution 1.000 |
| claude | A1|a|d5|p | 30 | correct 1.000 |
| claude | E|a|d3|foil | 30 | correct 1.000 |
| claude | E|a|d3|m | 30 | correct 0.600, over_attribution 0.400 |
| claude | E|a|d3|p | 30 | correct 1.000 |
| claude | E|a|d5|foil | 30 | correct 1.000 |
| claude | E|a|d5|m | 30 | correct 0.033, over_attribution 0.967 |
| claude | E|a|d5|p | 30 | correct 1.000 |
| claude | PAER11|a|d3|foil | 60 | correct 1.000 |
| claude | PAER11|a|d3|m | 60 | correct 1.000 |
| claude | PAER11|a|d3|p | 60 | correct 1.000 |
| claude | PAER11|a|d5|foil | 59 | correct 1.000 |
| claude | PAER11|a|d5|m | 59 | correct 0.034, over_attribution 0.966 |
| claude | PAER11|a|d5|p | 60 | correct 1.000 |
| claude | S0|a_repeat|d5|m | 30 | correct 0.067, over_attribution 0.933 |
| claude | S0|a_repeat|d5|p | 30 | correct 1.000 |
| claude | S0|a|d3|foil | 60 | correct 1.000 |
| claude | S0|a|d3|m | 60 | correct 0.117, over_attribution 0.883 |
| claude | S0|a|d3|p | 60 | correct 1.000 |
| claude | S0|a|d5|foil | 60 | correct 1.000 |
| claude | S0|a|d5|m | 60 | correct 0.033, over_attribution 0.967 |
| claude | S0|a|d5|p | 60 | correct 1.000 |
| claude | S0|b|d5|m | 30 | over_attribution 1.000 |
| claude | S0|b|d5|p | 30 | correct 1.000 |
| gpt_astra | A1|a|d3|foil | 30 | correct 1.000 |
| gpt_astra | A1|a|d3|m | 30 | correct 1.000 |
| gpt_astra | A1|a|d3|p | 30 | correct 1.000 |
| gpt_astra | A1|a|d5|foil | 30 | correct 1.000 |
| gpt_astra | A1|a|d5|m | 30 | correct 1.000 |
| gpt_astra | A1|a|d5|p | 30 | correct 1.000 |
| gpt_astra | E|a|d3|foil | 30 | correct 1.000 |
| gpt_astra | E|a|d3|m | 30 | correct 1.000 |
| gpt_astra | E|a|d3|p | 30 | correct 1.000 |
| gpt_astra | E|a|d5|foil | 30 | correct 1.000 |
| gpt_astra | E|a|d5|m | 30 | correct 1.000 |
| gpt_astra | E|a|d5|p | 30 | correct 1.000 |
| gpt_astra | PAER11|a|d3|foil | 60 | correct 1.000 |
| gpt_astra | PAER11|a|d3|m | 60 | correct 1.000 |
| gpt_astra | PAER11|a|d3|p | 60 | correct 1.000 |
| gpt_astra | PAER11|a|d5|foil | 60 | correct 1.000 |
| gpt_astra | PAER11|a|d5|m | 60 | correct 1.000 |
| gpt_astra | PAER11|a|d5|p | 60 | correct 1.000 |
| gpt_astra | S0|a_repeat|d5|m | 30 | correct 0.600, over_attribution 0.400 |
| gpt_astra | S0|a_repeat|d5|p | 30 | correct 1.000 |
| gpt_astra | S0|a|d3|foil | 60 | correct 1.000 |
| gpt_astra | S0|a|d3|m | 60 | correct 0.667, over_attribution 0.333 |
| gpt_astra | S0|a|d3|p | 60 | correct 1.000 |
| gpt_astra | S0|a|d5|foil | 60 | correct 1.000 |
| gpt_astra | S0|a|d5|m | 60 | correct 0.633, over_attribution 0.367 |
| gpt_astra | S0|a|d5|p | 60 | correct 1.000 |
| gpt_astra | S0|b|d5|m | 30 | correct 0.600, over_attribution 0.400 |
| gpt_astra | S0|b|d5|p | 30 | correct 1.000 |
