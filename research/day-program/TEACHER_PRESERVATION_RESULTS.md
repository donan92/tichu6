# Warm-start comparison complete; independent confirmation still required

Actual supervisor **77413 exited 0**, and frozen analyzer **39056 exited 0**.
All **95 cells / 19,456 full matches + 9,728 forced-declaration rounds** passed
source/artifact/count checks. All eighteen candidates, the unchanged parent and
matched zero-anchor comparisons are retained in `teacher-preservation-results.json`.
No production change or final-population access occurred.

## Complete team results

Margins are points per complete 1,000-point match, not percentage points or a
change in the target score. Intervals are descriptive 95% whole-deck-pair bootstrap
intervals; they do not adjust for choosing among eighteen snapshots.

| Index | Anchor | Seed suffix / epoch | Team win | Team margin | Change vs parent [95% interval] | Mixed win | Duo win |
| ----: | -----: | ------------------: | -------: | ----------: | ------------------------------: | --------: | ------: |
|     0 |      0 |             303 / 1 |   76.37% |      268.87 |          +18.67 [-5.18, +42.56] |    60.94% |  69.14% |
|     1 |      0 |             303 / 2 |   75.59% |      268.42 |          +18.22 [-4.75, +41.60] |    60.55% |  67.97% |
|     2 |      0 |             303 / 4 |   75.78% |      266.52 |          +16.33 [-7.60, +40.45] |    63.28% |  66.02% |
|     3 |      0 |             304 / 1 |   75.59% |      260.68 |         +10.49 [-10.96, +33.16] |    60.94% |  63.67% |
|     4 |      0 |             304 / 2 |   76.95% |      272.52 |          +22.32 [-0.43, +46.02] |    60.16% |  67.58% |
|     5 |      0 |             304 / 4 |   75.59% |      266.27 |          +16.07 [-7.40, +40.86] |    61.33% |  64.84% |
|     6 |      1 |             303 / 1 |   74.80% |      262.75 |          +12.56 [-6.76, +32.97] |    60.16% |  66.80% |
|     7 |      1 |             303 / 2 |   74.61% |      264.18 |          +13.98 [-5.35, +33.57] |    59.77% |  64.84% |
|     8 |      1 |             303 / 4 |   74.02% |      257.60 |          +7.40 [-12.11, +26.50] |    60.55% |  65.62% |
|     9 |      1 |             304 / 1 |   73.05% |      260.92 |          +10.72 [-9.67, +31.54] |    59.77% |  65.62% |
|    10 |      1 |             304 / 2 |   75.98% |      270.94 |          +20.74 [+1.11, +40.23] |    60.94% |  66.02% |
|    11 |      1 |             304 / 4 |   73.83% |      256.05 |          +5.86 [-12.32, +24.67] |    59.77% |  66.41% |
|    12 |      4 |             303 / 1 |   73.24% |      251.56 |          +1.37 [-14.16, +17.52] |    60.55% |  64.84% |
|    13 |      4 |             303 / 2 |   72.46% |      249.12 |          -1.07 [-15.78, +13.71] |    59.38% |  63.67% |
|    14 |      4 |             303 / 4 |   74.41% |      252.56 |          +2.36 [-15.21, +20.57] |    60.55% |  65.62% |
|    15 |      4 |             304 / 1 |   75.78% |      264.32 |          +14.12 [-2.32, +30.49] |    60.55% |  66.80% |
|    16 |      4 |             304 / 2 |   75.00% |      257.19 |           +6.99 [-8.32, +22.38] |    60.16% |  64.84% |
|    17 |      4 |             304 / 4 |   73.63% |      249.86 |          -0.33 [-17.23, +17.60] |    62.11% |  63.67% |
|    18 |      — |              parent |   73.24% |      250.20 |            +0.00 [+0.00, +0.00] |    60.55% |  64.06% |

## Retrospective and next decision

Unlike all twelve rejected from-scratch students, sixteen of eighteen warm-start
snapshots have positive observed team margin changes. The matched zero-anchor
controls matter: the best mean margin is **anchor 0 / seed 304 / epoch 2**
(index 4, +22.32 points), while **anchor 1 / seed 304 / epoch 2** (index 10)
has +20.74 [1.11, 40.23]. That latter descriptive interval alone does not establish
a winner after snapshot selection. Its matched zero-anchor margin difference is
reported below. Stronger anchoring lowers prediction drift, but this experiment
does not establish that more anchoring improves playing strength.

Candidate 4:

- team: margin change +22.32 [-0.43, +46.02].
- mixed: margin change +8.91 [-12.50, +30.51].
- duo: margin change +12.62 [-21.05, +47.03].
- small: margin change -14.45 [-29.92, +0.62].
- large: margin change -12.73 [-36.91, +10.98].
- Matched zero-anchor team difference: +0.00 [+0.00, +0.00].

Candidate 10:

- team: margin change +20.74 [+1.11, +40.23].
- mixed: margin change +12.97 [-2.58, +28.87].
- duo: margin change -1.33 [-30.00, +26.99].
- small: margin change -9.61 [-23.16, +4.14].
- large: margin change -6.33 [-22.30, +9.26].
- Matched zero-anchor team difference: -1.58 [-21.17, +18.67].

Retain these as replication possibilities, not selected production weights.
The original parent remains the common continuation reference for the registered
expanded data study; do not silently switch its policy to a selected snapshot.
Independent data expansion tests whether a wider outcome sample helps beyond
these small updates. It will not reuse this match-comparison population as labels.
Keep natural declaration calibration separate until any combined policy has its
own actual-game comparison. No human-play improvement is established.

The original parent shows 73.24% / 60.55% / 64.06% team/mixed/duo wins on these
deals. Differences from its previous studies reflect different game streams, not
a new parent model. CPU actors have exited; the separate engineering throughput
benchmark now determines whether the much larger fixed collection fits the
remaining time without consuming the final validation/release reserve.
