# Matched declaration replay: no established upgrade over retained natural model

All 135 registered comparisons completed and their runtime, input, chunk and
aggregate checks passed: **27,648 full 1,000-point matches + 13,824 forced-call
rounds**. The real pipeline process exited successfully. All models see identical
paired streams within each scenario. This remains DEVELOPMENT; all intervals
are descriptive whole-pair bootstrap intervals, not adjusted for checkpoint
selection. No final population was opened, and no model was deployed.

## Every registered policy

Team/mixed/duo columns are full-match win rates (three/one/two candidate teammates
against incumbent opponents). Small/Large columns are **mean round-score margins**
under one forced legal call, not match win rates or natural calling frequencies.
Labels are arm / seed / epoch / override threshold. Full statistics, ties and
matched comparisons are preserved in `curriculum-results.json`.

| Index | Policy                       |   Team |  Mixed |    Duo | Small margin | Large margin |
| ----: | ---------------------------- | -----: | -----: | -----: | -----------: | -----------: |
|     0 | control / 202611297 / 1 / 10 | 69.34% | 59.38% | 61.33% |        28.55 |        38.79 |
|     1 | control / 202611297 / 1 / 20 | 61.91% | 57.03% | 56.64% |        10.51 |        28.95 |
|     2 | control / 202611297 / 2 / 10 | 70.70% | 55.86% | 62.11% |        34.38 |        45.12 |
|     3 | control / 202611297 / 2 / 20 | 61.52% | 57.81% | 61.33% |        23.24 |        31.72 |
|     4 | control / 202611297 / 4 / 10 | 74.22% | 58.98% | 65.23% |        36.33 |        49.06 |
|     5 | control / 202611297 / 4 / 20 | 69.34% | 59.77% | 58.59% |        21.84 |        44.77 |
|     6 | control / 202611298 / 1 / 10 | 72.27% | 57.03% | 60.55% |        13.67 |        48.44 |
|     7 | control / 202611298 / 1 / 20 | 64.84% | 57.42% | 60.94% |        13.44 |        24.41 |
|     8 | control / 202611298 / 2 / 10 | 71.48% | 58.20% | 62.89% |        21.72 |        66.95 |
|     9 | control / 202611298 / 2 / 20 | 61.33% | 57.03% | 58.59% |         8.98 |        35.12 |
|    10 | control / 202611298 / 4 / 10 | 73.05% | 57.81% | 64.84% |        37.30 |        62.23 |
|    11 | control / 202611298 / 4 / 20 | 67.97% | 57.42% | 61.33% |        27.77 |        40.00 |
|    12 | replay / 202611297 / 1 / 10  | 70.70% | 57.81% | 62.50% |        19.10 |        51.95 |
|    13 | replay / 202611297 / 1 / 20  | 64.06% | 57.81% | 61.72% |        16.13 |        34.22 |
|    14 | replay / 202611297 / 2 / 10  | 72.27% | 59.38% | 66.02% |        32.62 |        52.70 |
|    15 | replay / 202611297 / 2 / 20  | 67.19% | 57.42% | 60.94% |        26.13 |        47.07 |
|    16 | replay / 202611297 / 4 / 10  | 75.39% | 59.38% | 61.72% |        27.81 |        63.87 |
|    17 | replay / 202611297 / 4 / 20  | 69.14% | 59.77% | 60.55% |        30.90 |        46.33 |
|    18 | replay / 202611298 / 1 / 10  | 70.12% | 59.38% | 61.33% |        23.48 |        59.49 |
|    19 | replay / 202611298 / 1 / 20  | 66.02% | 57.42% | 63.28% |        18.36 |        54.65 |
|    20 | replay / 202611298 / 2 / 10  | 73.44% | 57.81% | 64.45% |        20.35 |        51.80 |
|    21 | replay / 202611298 / 2 / 20  | 67.58% | 57.42% | 61.72% |        22.62 |        44.34 |
|    22 | replay / 202611298 / 4 / 10  | 74.02% | 58.20% | 62.89% |        29.10 |        57.66 |
|    23 | replay / 202611298 / 4 / 20  | 63.28% | 53.12% | 59.77% |        18.67 |        53.87 |
|    24 | retained-natural             | 75.59% | 60.55% | 64.45% |        33.01 |        55.51 |
|    25 | retained-early               | 66.41% | 53.91% | 53.91% |         1.88 |        12.07 |
|    26 | selected-compact             | 55.08% | 55.08% | 54.30% |        10.31 |        12.62 |

## Retain the existing natural-data reference

Index 24 (seed 202611296 / epoch 4 / threshold 10) remains the working reference:
team **75.59%** (95% 72.27–78.91), mixed **60.55%** (55.47–65.63), duo **64.45%**
(59.77–69.14). Mean margins are +236.05, +88.48 and +127.19. These are against
incumbent bots, not human teammates or a final test. Its preceding 75.98% team
result used different development decks; the same weights have not deteriorated.

Replay index 16 has team 75.39%, mixed 59.38%, duo 61.72%. Relative to reference
24 on these same decks, differences are −0.20 percentage points (−4.30–3.71),
−1.17 (−7.42–5.08) and −2.73 (−8.98–3.52): no established improvement.
Replay index 22 has the highest observed team **margin** (+244.88), but its +8.83
margin increment over reference 24 has interval −22.70–39.96. Its team/mixed/duo
win rates are 74.02/58.20/62.89%. Do not select by this isolated higher margin.

## Matched-arm retrospective

At epoch 4 / threshold 10, replay versus its same-seed control changes team margin
by −0.66 (−31.17–29.57) for seed 297 and +10.70 (−19.02–40.68) for seed 298.
Neither seed establishes an improvement in any of the five scenario margins.
Some earlier/threshold-20 cells improve, while seed 298 / epoch 4 / threshold 20
regresses: team −38.14 (−60.82 to −15.61), mixed −19.77 (−36.88 to −3.87).
These selected cells are exploratory among many comparisons, not proof of a
universal treatment effect. Preserve every snapshot and the matched controls.

The added data repaired rare-role coverage and reduced stress prediction loss;
it did **not** establish stronger gameplay than the retained reference. Possible
reasons include an artificially broad forced-call distribution, compact-policy
continuation labels, and a chooser that cannot change prefiltered pass/bomb
choices. These are hypotheses, not measured causal attributions. Do not increase
epochs merely to lower loss; earlier epoch-16 experiments already harmed play.

Next measure bounded, paired continuations for actions omitted by that chooser.
Keep the retained natural model as the continuation/reference policy, separate
ordinary and forced-call populations, and report that complete-state hindsight
opportunity is not a deployable public-information strategy. Preserve rules and
production guards until a learned alternative passes actual independent matches.
