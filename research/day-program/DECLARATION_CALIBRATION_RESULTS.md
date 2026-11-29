# Natural declarations: modest team signal, mixed-team uncertainty

Actual session **53036 exited 0** after all **18,432 complete matches / 27 cells**.
The frozen analyzer checked source/artifact hashes, ordered pairs, every chunk,
aggregate consistency and per-role declaration arithmetic. All nine settings are
retained in `declaration-calibration-results.json`. No production policy changed.

A separate full-reference check subsequently exited 0: every **2,048 reference
matches / 2,852,404 actions** exactly matched the original neural policy without
the calibration wrapper, including call totals, outcomes and trace hashes. This
reuses the same reference deals solely for implementation parity, adding no
independent strength evidence. See `calibration-reference-parity-results.json`.

The retained network and its card-choice threshold are identical in every cell.
Team cells contain 512 mirrored pairs (1,024 matches); mixed and duo cells contain
256 pairs each. These are exploratory comparisons after a nine-setting search,
not independent confirmation. Win rates describe games against incumbent bots.

| Large / Small | Team win | Team mean margin | Paired margin change [95% interval] | Mixed win | Duo win |
| ------------- | -------: | ---------------: | ----------------------------------: | --------: | ------: |
| 3.5 / 5       |   72.75% |           257.23 |                +5.93 [−2.84, 14.38] |    56.05% |  69.73% |
| 3.5 / 7       |   73.24% |           257.79 |                +6.49 [+0.59, 12.60] |    56.84% |  69.73% |
| 3.5 / 9       |   72.27% |           250.45 |                 −0.85 [−8.09, 6.23] |    57.03% |  69.14% |
| 5.5 / 5       |   71.78% |           250.56 |                 −0.74 [−7.95, 6.04] |    56.84% |  69.92% |
| **5.5 / 7**   |   72.46% |           251.30 |                       Reference (0) |    57.62% |  69.92% |
| 5.5 / 9       |   71.58% |           243.70 |               −7.60 [−11.91, −3.63] |    57.62% |  69.34% |
| 7.5 / 5       |   71.78% |           250.29 |                 −1.01 [−8.26, 5.77] |    56.84% |  69.92% |
| 7.5 / 7       |   72.46% |           251.27 |                 −0.03 [−0.09, 0.00] |    57.62% |  70.12% |
| 7.5 / 9       |   71.58% |           243.67 |               −7.63 [−11.96, −3.67] |    57.62% |  69.53% |

The best observed team margin is **3.5 / 7**, meeting the registered condition
for considering further independent development. Its mixed margin change is
**−5.29 [−13.81, +1.80]**, and duo change **+2.42 [−4.08, +8.52]**. Thus it is
not an established general improvement over the original parent. Keep the
original setting until an independent replication resolves the small team gain
and possible mixed-team cost. Do not transfer these thresholds to different neural
weights without testing that combined policy.

## What the natural call accounting shows

In full-team matches, the original 5.5/7 setting called Large only **once** and
succeeded. Lowering Large to 3.5 with Small fixed at 7 produced **148 calls,
96 successes and +8,800 total declaration points**. Its Small calls were
151 / 110 successes / +6,900 points versus the reference's 159 / 113 / +6,700.
These are aggregate counts across changing match trajectories and lengths, not
148 independent interventions on identical hands or guaranteed player gains.

For one neural bot with incumbent teammates, the same Large change produced
24 calls / 13 successes / +400 points, versus two calls / two successes / +400.
This helps explain why increasing call frequency does not automatically improve
mixed play; it does not isolate a causal teammate-skill effect. Team support and
subsequent play change together. Raising Small to 9 removed many profitable calls
and lowered observed team margin. Judge complete outcomes rather than success
percentage alone or a desire to make bots call more often.

## Next step

Preserve 3.5/7 as one explicitly selected **replication candidate**, not a release
winner. Register fresh counts/namespaces before opening more outcomes, compare it
with the exact unchanged 5.5/7 parent and retain mixed/duo differences. The separate
warm-start/teacher-preservation study keeps original declarations and does not
consume these matches as training. Final confirmation and end-of-day deployment
remain subject to the original gates.
