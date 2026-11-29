# Expanded learning: complete development comparison

All 16 warm-start snapshots and four retained controls completed all five
scenarios: **20,480 full matches and 10,240 forced-call diagnostic rounds**.
Supervisor **36296 actually exited 0**. The frozen analyzer produced all 100
cells, and the receipt binds the complete manifest and status. The aggregate
`expanded-learning-results.json` preserves every candidate, not only winners.
These are development results; independent final populations remain unopened.

## What improved, and what did not

The original parent's validation loss was **0.094670**. All new snapshots reduced
it, to **0.094067–0.094393**, but this did not establish stronger gameplay.
Fifteen of the 16 new snapshots had lower observed team mean margin than the
parent. All 16 had lower observed duo-team margin. Most differences have
intervals spanning zero; this does not establish that all new fits are worse.

Expanded index 9 (rate 0.00003, no anchor, seed 202611305, epoch 2) is the only
new snapshot with positive observed team margin change: **+2.97 points**, 95%
paired interval **[−23.13, +28.36]**. Its team win rate is **74.22%**, versus
parent **75.78%**; ranking by margin does not mean every metric improves.
Mixed win rate is **56.25%** and duo **62.11%**, versus parent **57.81% /64.06%**.
Duo margin change is **−25.82 [−54.41, +2.11]**. No deployment follows from this.

The earlier anchored student, expanded index 18, has **77.15%** team wins and
**+5.59 [−16.02, +27.68]** paired team margin. Earlier unanchored index 17 is
**−9.30 [−34.30, +16.68]**. Declaration-only index 19 is
**−1.41 [−9.04, +6.31]**. None has established superiority on this population.
Forced Small/Large results are round diagnostics, not match win rates.

## Retrospective and limits

The evidence supports a prediction-objective/gameplay mismatch: smaller held-out
outcome error and higher sampled-choice advantage did not reliably translate to
better complete matches. For example index 9's restricted-choice advantage at
threshold 10 rose from **0.819 to 0.921** while duo margin fell. That proxy covers
sampled alternatives under recorded continuations; it does not evaluate every
newly induced trajectory. It is not proof of a causal explanation by itself.

Teacher anchoring reduces measured prediction/ranking drift, but these matches
do not establish an advantage from anchoring. More data or GPU use alone is not
a promotion criterion. Natural Large-call validation contexts are still sparse,
despite zero exact initial-deal overlap and successful data audits. Do not claim
human-team quality, comprehensive state coverage, or independent observations
for every correlated choice row.

## Registered next step and resources

The previously fixed rule selects **[16, 17, 18, 19, 9]** for independent
development replication. Actual supervisor **26361 /PID23092**, actor **23107**,
started at approximately **Nov 30, 06:08:35 KST**, with the frozen 77-source
runtime. It must complete **20,480 fresh full matches and 5,120 diagnostic
rounds** before ranking, under the unchanged 98.75% paired decision gates.
Deadline approximately **07:38:35 KST**. The initial launch failed before any
output directory or deals because the exit receipt was not yet written; the
successful run began only after sealing the receipt from the observed exit 0.

Read-only process measurement showed **1,540% CPU**, about **1.46 GiB actor RSS**,
and zero swap. Earlier GPU fitting used 12.17 GiB cached tensors; its job is
complete, so JavaScript match evaluation now uses the CPU pool. Artificially
allocating GPU memory would not accelerate this inference path. The original
training cutoff **12:46:55 KST** and final release deadline **15:46:55 KST** remain
unchanged. Production still uses `structure-gentle-declarations-v3`.
