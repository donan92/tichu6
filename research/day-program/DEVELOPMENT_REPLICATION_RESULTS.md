# Independent development replication results

The frozen five-policy study completed **20,480 full matches and 5,120 forced
declaration rounds**. Original supervisor **26361 actually exited 0**; frozen
analyzer **41544 exited 0**. All 25 cells are complete. Standard exit receipt
binds manifest `700a8e25991fef0c956fd5bb541290a0328466cab24bd735ca7dfeeb7a9479cd`
and status `33c8b33d7d775887a3d037b98f6b9a977038bfde30160b20dc71e4900b68742c`.
The aggregate `development-replication-results.json` retains every result.

The preregistered decision is **retain original parent, expanded index 16**.
No challenger meets every gate. This preserves the earlier neural finalist;
it does not activate that model in production or authorize deployment.

## Match results

Intervals below are 98.75% whole-pair bootstrap intervals, 10,000 resamples,
seed 20261131. Each team cell has 1,024 mirrored pairs /2,048 full matches;
mixed and duo each have 512 pairs /1,024 matches. All use fresh replication
namespaces, with paired common deals across policies. These are selected-policy
development estimates, not human performance or across-training-seed intervals.

| Expanded index / policy             | Team wins | Team margin change vs parent (interval) | Mixed wins | Duo wins |
| ----------------------------------- | --------: | --------------------------------------: | ---------: | -------: |
| 16 / original parent                |    75.63% |                               reference |     58.40% |   66.11% |
| 17 / earlier unanchored student     |    74.56% |                   −6.07 [−21.24, +9.71] |     58.01% |   64.75% |
| 18 / earlier anchored student       |    75.24% |                   +2.98 [−9.13, +15.51] |     57.71% |   67.38% |
| 19 / parent declaration calibration |    75.24% |                    −2.82 [−8.26, +2.21] |     58.69% |   65.72% |
| 9 / expanded student                |    75.68% |                   +7.94 [−7.82, +23.49] |     59.28% |   68.26% |

The parent's team margin is **+254.31 [239.23, 269.87]**, with win interval
**[73.58%, 77.78%]** against the incumbent. Mixed and duo win intervals are
**[55.27%, 61.43%]** and **[63.09%, 69.14%]**. These support retaining the parent
for final confirmation, not bypassing that independent final population.

## Retrospective

Expanded student 9 has positive observed changes in all three match settings,
but its primary team margin interval still spans zero. The registered primary
gate therefore fails. Its duo margin change **+27.24 [6.74, 48.08]** contrasts
with the earlier smaller population's **−25.82 [−54.41, 2.11]**. This reversal
illustrates why a small development population's apparent regression or gain
must not be asserted as established, and why we froze a separate replication.

Earlier anchored student 18 also improves observed duo margin, while its team
interval spans zero and its mixed win-change lower bound (**−3.027 percentage
points**) misses the registered −3-point gate. Do not round it into a pass.
Earlier unanchored student 17 misses that mixed gate as well. Declaration-only
calibration does not establish team improvement. Do not combine weights and
calibration without a separate registered study.

Forced Small/Large rounds are reported separately, 256 mirrored pairs each per
policy. No challenger has a positive lower bound on its paired margin change in
these diagnostics. They are not full-match win rates or evidence about natural
human declaration behavior. No new human logs were used.

## What remains

The current warm-start/declaration selection study is closed: no added pairs,
rerolled populations, weakened gates or candidate substitution after seeing its
results. Any subsequent method needs its own explicit design and development
evidence; the original parent stays available. Final confirmation still begins
only at **Nov 30, 12:46:55 KST**, with release deadline **15:46:55 KST**.

The tested inactive bundled-policy adapter is on main **0451f69**, with Verify
and Python CI both successful. It has not changed the operational bot. Exact
selected-artifact Worker and practice integration, final confirmation, versioned
release, backend and Pages verification, and live behavior checks remain due.
No current simulation process remains from replication; its original exit was
observed rather than inferred from a status file. Local resources are available
for the next bounded, useful experiment or deployment preflight.
