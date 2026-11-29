# Omitted-action residuals regress: retain the natural parent

The actual pipeline session 78297 exited 0. All 85 registered comparisons passed
source, artifact, pair, chunk and aggregate checks: **17,408 full 1,000-point
matches and 8,704 forced-call rounds**. No final confirmation deals were used.
No residual candidate is selected or deployed.

## All registered candidates

Team/mixed/duo are full-match win rates against incumbent opponents with three,
one or two candidate teammates. Small/Large are mean **round-score margins**
under a legal forced declaration, not full-match wins. Labels are seed / epoch /
residual override threshold. All 95% whole-pair bootstrap intervals and paired
reference differences are preserved in `residual-results.json`; they remain
exploratory and unadjusted for checkpoint selection.

| Index | Policy             |   Team |  Mixed |    Duo | Small margin | Large margin |
| ----: | ------------------ | -----: | -----: | -----: | -----------: | -----------: |
|     0 | 202611299 / 1 / 20 | 42.77% | 47.66% | 46.09% |       -17.70 |       -35.31 |
|     1 | 202611299 / 1 / 40 | 74.41% | 57.42% | 62.89% |        27.03 |        37.15 |
|     2 | 202611299 / 2 / 20 | 36.52% | 43.36% | 41.80% |       -41.33 |       -56.29 |
|     3 | 202611299 / 2 / 40 | 75.39% | 57.03% | 65.62% |        12.07 |        35.27 |
|     4 | 202611299 / 4 / 20 | 53.12% | 53.91% | 50.78% |        -3.95 |        -3.67 |
|     5 | 202611299 / 4 / 40 | 74.61% | 57.81% | 66.80% |         9.73 |        52.23 |
|     6 | 202611299 / 8 / 20 | 50.78% | 47.27% | 48.05% |         9.14 |        19.65 |
|     7 | 202611299 / 8 / 40 | 65.23% | 53.12% | 61.33% |        10.12 |        22.11 |
|     8 | 202611300 / 1 / 20 | 36.33% | 42.97% | 40.23% |       -31.25 |       -30.86 |
|     9 | 202611300 / 1 / 40 | 72.66% | 55.47% | 60.16% |        16.56 |        30.78 |
|    10 | 202611300 / 2 / 20 | 23.05% | 37.89% | 38.28% |       -58.79 |       -64.22 |
|    11 | 202611300 / 2 / 40 | 72.85% | 56.25% | 60.94% |         9.65 |        45.74 |
|    12 | 202611300 / 4 / 20 | 55.27% | 50.39% | 58.20% |       -21.80 |        18.28 |
|    13 | 202611300 / 4 / 40 | 73.63% | 60.16% | 64.84% |        31.91 |        48.28 |
|    14 | 202611300 / 8 / 20 | 54.10% | 47.27% | 57.81% |         1.21 |         8.36 |
|    15 | 202611300 / 8 / 40 | 68.36% | 54.30% | 60.16% |        17.85 |        25.27 |
|    16 | retained-natural   | 77.54% | 58.20% | 63.28% |        31.37 |        40.55 |

## Decision and retrospective

The unchanged parent wins **77.54%** of team matches (95% 74.41–80.66), **58.20%**
of mixed matches (53.13–63.28), and **63.28%** of duo matches (58.59–68.36).
Its mean team margin is **+252.40** (229.06–275.02). Different preceding deck
samples produced 75.98% and 75.59%; these are the same weights, not successive
training changes or proof of a time trend. Human performance remains unmeasured.

Every residual candidate has lower paired mean team margin than this parent;
all sixteen descriptive 95% intervals for that change lie below zero. The best
observed residual team win rate, index 3, is 75.39%; its margin change is
−25.43 (−45.70 to −6.13). The best residual mean margin, index 13, is +230.21,
still −22.19 (−43.24 to −1.88) relative to the parent. Some isolated mixed/duo
cells are higher, but they do not offset this consistent primary regression.
There is no justification to promote an added network or increase its epochs.

Threshold 20 is especially harmful: team win rates range from 23.05% to 55.27%.
Threshold 40 limits damage but does not establish an upgrade. This is actual
closed-loop evidence, substantially worse than the small restricted validation
advantages reported by early fits. Epoch 8 additionally overfit prediction loss.

The data labels evaluate **one changed action followed by the parent**, whereas
execution can repeatedly change actions and visit states absent from the sampled
parent trajectories. Reservoir sampling also weights tactical categories rather
than their actual invocation frequencies. Those are verified methodological
mismatches; their individual contribution to the loss has not been causally
measured. Approximation/calibration error, especially on pass and finishing
choices, is a plausible additional explanation, not an established finding.
Do not describe hindsight improvements or positive sampled-choice advantage as
learnable closed-loop gains. Preserve the parent and all failed evidence.

The independent next study, `PARENT_CONTINUATION.md`, retains the original guarded
choice space and collects fresh labels with the stronger parent as a continuation
policy. It anchors alternatives to the actual compact fallback and measures every
registered student in complete matches. That is a new development experiment,
not a threshold rescue on the failed residual comparison or a deployment claim.
