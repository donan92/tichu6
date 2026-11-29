# Omitted actions: blanket overrides harm play; conditional opportunity remains

The frozen 16-actor probe completed **768 mirrored pairs / 1,536 original rounds**,
5,638 sampled decisions, 1,138,115 branch moves plus 256,826 original moves in
44.05 seconds. Peak process RSS was 1.64 GiB. The actual process exited 0;
all source/model/shard/aggregate checks and **six complete pair replays** passed.
No policy was changed or deployed. Full numeric results are in
`omitted-probe-results.json`.

The reference is the retained natural neural policy, with incumbent opponents.
Each category has one uniform reservoir per mirrored side. These are conditional
category samples, not frequency-weighted move statistics. Intervals resample whole
mirrored pairs; exploratory comparisons are not multiplicity-adjusted. The first
proposal is a sole pass or the highest existing neural-scored omitted card. A
second, uniformly sampled distinct card is evaluated where available.

| Scenario | Category       | Samples | First-proposal mean change (95%) | Any sampled alternative better | Hindsight best gain |
| -------- | -------------- | ------: | -------------------------------: | -----------------------------: | ------------------: |
| natural  | bomb-preserved |     197 |            -6.60 (-23.51, 10.42) |                          35.5% |               40.05 |
| natural  | filtered-bomb  |     318 |           -16.98 (-31.75, -2.19) |                          42.8% |               45.06 |
| natural  | pass-finishing |     298 |          -21.07 (-29.59, -12.93) |                          21.1% |               13.59 |
| natural  | pass-instead   |     512 |             -8.83 (-19.12, 1.43) |                          35.7% |               32.85 |
| natural  | teammate-yield |     491 |          -20.63 (-29.10, -12.09) |                          29.1% |               25.58 |
| small    | bomb-preserved |     252 |             3.85 (-15.15, 22.79) |                          46.8% |               65.83 |
| small    | filtered-bomb  |     328 |           -21.25 (-38.22, -4.27) |                          38.7% |               55.06 |
| small    | pass-finishing |     317 |          -38.55 (-49.53, -27.63) |                          18.3% |               11.61 |
| small    | pass-instead   |     512 |             -2.70 (-13.79, 8.14) |                          35.7% |               40.00 |
| small    | teammate-yield |     504 |           -20.16 (-31.93, -8.42) |                          33.9% |               36.13 |
| large    | bomb-preserved |     265 |            12.60 (-17.60, 41.82) |                          43.4% |               92.79 |
| large    | filtered-bomb  |     332 |           -16.14 (-44.02, 11.73) |                          41.6% |               87.62 |
| large    | pass-finishing |     303 |          -40.59 (-53.81, -27.56) |                          18.5% |               13.60 |
| large    | pass-instead   |     512 |             3.69 (-13.54, 20.18) |                          37.1% |               62.27 |
| large    | teammate-yield |     497 |           -25.81 (-42.59, -8.90) |                          33.0% |               52.41 |

## Interpretation and next decision

In ordinary rounds, automatically playing over a teammate loses 20.63 round-margin
points on average (−29.10 to −12.09). Using filtered bombs loses 16.98 (−31.75 to
−2.19). Passing a finishing play loses 21.07 (−29.59 to −12.93). These results
support retaining the existing reference, **not** removing its guards wholesale.

Nevertheless, 21–43% of these ordinary sampled states have a better observed
alternative. That does not prove those states can be identified from public
information: the simulator labels use complete hidden deals, and choosing the
best observed outcome is optimistic hindsight. Large forced calls amplify both
opportunities and errors. Do not deploy the old scorer over newly exposed actions;
its action values were trained under a different selection boundary.

A bounded residual chooser experiment is warranted, not automatic adoption. Keep
the strong reference action as default; learn only whether an omitted alternative
has sufficient expected advantage. Use fresh TRAIN/validation namespaces, include
real earlier-round score contexts and retain harmful/no-gain examples. Keep
ordinary and forced-call validation separate. Then test complete matches with
independent decks and mixed teammates; revert to the reference if public-input
learning cannot realize the hindsight opportunity. These diagnostic samples will
not be used for training, and no final test data has been opened.
