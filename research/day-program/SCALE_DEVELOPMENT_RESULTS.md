# Expanded-data full-match development: early snapshots improved

All 23 frozen policies completed 256 team + 128 mixed mirrored match pairs each:
**17,664 full 1,000-point matches**, with no incomplete comparison. Training data,
validation data and these match namespaces are distinct. This is DEVELOPMENT;
confidence intervals are descriptive and do not adjust for selecting among 23
candidates. Independent final confirmation remains unopened.

## Every registered policy

Expanded-model labels are seed / epoch / chooser override threshold. Team means
three candidate bots against the incumbent; mixed means one candidate and two
incumbent teammates against incumbents, with the candidate seat rotated. Mixed is
not a measurement with actual human teammates. Each policy sees the same paired
match streams within its scenario.

| Index | Policy                 | Team win | Team margin | Mixed win | Mixed margin |
| ----: | ---------------------- | -------: | ----------: | --------: | -----------: |
|     0 | compact-data-reference |   54.30% |       47.42 |    55.86% |        28.63 |
|     1 | selected-compact       |   55.08% |       59.41 |    54.30% |        42.89 |
|     2 | 202611295 / 1 / 10     |   68.95% |      198.26 |    56.64% |        82.07 |
|     3 | 202611295 / 1 / 20     |   66.80% |      159.98 |    55.08% |        55.00 |
|     4 | 202611295 / 2 / 10     |   68.95% |      196.23 |    61.33% |        94.06 |
|     5 | 202611295 / 2 / 20     |   64.45% |      128.32 |    57.81% |        59.45 |
|     6 | 202611295 / 4 / 10     |   74.02% |      228.54 |    57.42% |        78.48 |
|     7 | 202611295 / 4 / 20     |   66.21% |      158.87 |    59.38% |        80.16 |
|     8 | 202611295 / 8 / 10     |   71.48% |      205.86 |    55.08% |        56.37 |
|     9 | 202611295 / 8 / 20     |   68.55% |      179.49 |    56.25% |        79.38 |
|    10 | 202611295 / 16 / 10    |   41.60% |      -86.11 |    46.88% |       -23.83 |
|    11 | 202611295 / 16 / 20    |   51.56% |       12.13 |    48.05% |         2.85 |
|    12 | 202611296 / 1 / 10     |   70.12% |      190.31 |    57.42% |        64.92 |
|    13 | 202611296 / 1 / 20     |   59.96% |      111.56 |    53.52% |        35.94 |
|    14 | 202611296 / 2 / 10     |   73.63% |      234.14 |    60.16% |        78.71 |
|    15 | 202611296 / 2 / 20     |   64.06% |      151.95 |    53.91% |        53.48 |
|    16 | 202611296 / 4 / 10     |   75.98% |      252.58 |    62.11% |        98.40 |
|    17 | 202611296 / 4 / 20     |   67.38% |      179.04 |    56.64% |        70.66 |
|    18 | 202611296 / 8 / 10     |   72.27% |      226.31 |    61.72% |        92.27 |
|    19 | 202611296 / 8 / 20     |   70.70% |      185.98 |    60.55% |        84.65 |
|    20 | 202611296 / 16 / 10    |   39.45% |     -107.54 |    51.17% |       -13.48 |
|    21 | 202611296 / 16 / 20    |   53.91% |       10.49 |    50.39% |        17.93 |
|    22 | retained-early-neural  |   64.45% |      123.28 |    58.98% |        66.56 |

## Strongest observed early snapshot, not a release decision

Index 16, seed **202611296 / epoch 4 / threshold 10**, has the highest team mean
margin and also the highest observed mixed win rate in this comparison:

- Team: **75.98%** win, descriptive 95% interval **72.66–79.30%**, mean margin
  **+252.58**. Against the selected compact on these same paired streams, the
  change is **+20.90 percentage points** (16.41–25.59), margin **+193.16**
  (161.64–224.55). These are differences in performance against the incumbent,
  not head-to-head wins against the compact candidate.
- Mixed: **62.11%** win (57.42–67.19), mean margin **+98.40**. Its paired increment
  over the selected compact is **+7.81 points** (2.73–12.89), margin **+55.51**
  (20.82–90.82).
- Against the retained early neural snapshot, team improvement is **+11.52 points**
  (7.62–15.43), but mixed improvement **+3.13 points** (−2.73–8.98) is uncertain.
  Retain the early artifact; a different population can change the ranking.

Preserve index 16 as the natural-data reference for subsequent experiments. The
other seed's epoch-4/threshold-10 policy also achieves 74.02% team wins, giving
more support than a single favorable seed, though this is not independent final
confirmation and the two networks share a training population.

## Retrospective and next work

The data-quantity experiment helped early models: on the same match decks, they
improve substantially over both compact references and the retained pilot model.
However, epoch 16 collapses to 39.45–41.60% team wins at threshold 10, agreeing with
its deteriorating validation loss. More epochs are demonstrably not the solution.
The more conservative threshold 20 limits that collapse but also suppresses useful
early-model changes. Do not tune a threshold using final evaluation data.

The single-caller coverage gap remains: these normal matches do not prove robust
Large-call interactions, and no model here learns when to call. The separate
registered `DECLARATION_CURRICULUM.md` data generation now runs with 16 actors.
Keep natural replay and separate ordinary/stress validation. Before fitting it,
freeze the exact sampler and development comparison, including this natural-data
reference. A later broad opponent/duo study and final exact-artifact Worker/DO
checks are still required. No production model, version or live room was changed.

`scale-development-results.json` retains every policy, whole-pair bootstrap and
paired comparison against compact indices 0/1 and retained neural index 22. The
source manifest checksum binds the complete private experiment. Reproduce with
`summarize-development.mjs <scale-development> neural <new-output> 0,1,22`.
