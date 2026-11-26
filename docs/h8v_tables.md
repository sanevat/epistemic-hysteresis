# H8-V tables

Headline: **no repair claim (see primary and guardrails)**

| test | estimate [95% CI] | p | p (Holm) | decision |
|---|---|---|---|---|
| V1_PAER2_minus_PAER11_J_d5 | -0.028 [-0.194, +0.167] | 0.8828125 | 1.0 | CONTRADICTED (no difference within +-0.20) |
| V2_PAER2_minus_LVL_J_d5 | +0.125 [+0.000, +0.306] | 0.5 | 1.0 | INCONCLUSIVE |
| V3_PAER2_minus_REC_J_d5 | +0.000 [-0.111, +0.097] | 1.0 | 1.0 | MATCHED (within +-0.20) |

| guardrail | value | pass |
|---|---|---|
| G1_joint_localization_PAER2_d5 | +0.125 [+0.000, +0.306] | False |
| G2_control_accuracy_PAER2 | +1.000 [+1.000, +1.000] | True |
| G3_PAER2_d3 | acc_p +1.000 [+1.000, +1.000], acc_m +0.806 [+0.667, +0.931] | False |
