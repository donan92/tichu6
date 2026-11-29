# Fourteen-hour review — November 30, 05:48 KST

The one-day improvement and verified production-release goal remains active.
Next major review: **07:46:55 KST**. Training cutoff **12:46:55 KST**, release
deadline **15:46:55 KST** and the final three-hour reserve are unchanged.

## Complete data and separation evidence

Original collection **32634 actually exited 0**. All four generation/audit phases
completed successfully. TRAIN has **327,680 rounds /1,800,606 choices /6,374,283
outcome rows**; validation has **40,960 /224,935 /796,220**. Total: **2,025,541
sampled choices and 7,170,503 rows**. Choices within a game and continuation
outcomes are correlated, not that many independent full matches.

Both audits verified all shard hashes, identities, finite row/outcome values and
totals, plus four exact generated-game replays per split. Independent split audit
**16137 exited 0**: distinct namespaces, matching generation settings and **zero
shared initial-deal hashes** across all 368,640 games. It binds both input audits,
manifests and its own source hash. This concerns exact first-round physical-card
permutations; later related states or strategic equivalents are not asserted
unique. See `expanded-split-audit.json`.

Coverage checks **41761 /24951 exited 0**. See `expanded-train-coverage.json` and
`expanded-validation-coverage.json`. Mixtures remain balanced, but natural Large
contexts are sparse: own/teammate/opponent counts **107/229/332 TRAIN** and
**16/23/49 validation**, with overlapping roles. Keep forced-call diagnostics;
do not claim these counts establish performance with human Large callers or
coverage of all legal hands. Hindsight outcome maxima are not deployable gains.

Only after the actual successful exit, complete audits and split check was the
standard **32634** receipt written. The already-running learner accepted it.
The receipt and original private report hashes are in `fourteen-hour-progress.json`.

## Actual GPU fit and portable inference

All **16 registered snapshots** completed on **MPS**, starting from the retained
parent with exact initial-parameter equality. The full training/validation tensors
were cached on MPS: **12.17 GiB**. Peak process RSS **15.79 GiB** and peak recorded
MPS allocation **12.45 GiB** are separate measurements on unified memory; do not
add them as independent physical allocations. Recorded swap remained **0**.

The device-selection microbenchmark measured **248,343 CPU vs 705,289 MPS groups/s**
(about **2.84×**). This is a specific batch kernel, not end-to-end game throughput
or a claim of GPU utilization percentage. Loading took **137.94 s TRAIN +17.31 s
validation**; all registered update epochs totaled **61.54 s**. GPU arithmetic is
fast; simulation and data handling dominate the overall workflow. No larger
architecture was introduced merely to occupy memory.

All **17 export checks**, including the untouched initial model, passed for
**2,176 feature vectors**. Log model hashes match the actual 17 exported artifacts;
the progress JSON records the maximum absolute error. The pipeline reached actual
full-match comparison only after those successful subprocesses. These are
portability results, not evidence that the trained snapshots win more games.

## Current comparison and next decisions

At 05:48:30 KST, original learner **36296** was confirmed live in `comparison`,
**7 /100 cells** complete. At 05:52 KST it reached 16 cells; actor **14160** used
about **1,564% CPU /1.93 GiB RSS**, zero swap. Preserve the single 16-actor pool.
The full pipeline deadline is **07:41:43 KST**. Do not rank incomplete cells.

After actual **36296 exit 0**, seal its standard manifest/status receipt, run the
frozen expanded-results analyzer and launch the already-registered independent
development replication from its 77-source snapshot if its time gate permits.
No replication deals or final confirmation population have been opened yet.
Retain the existing parent until the independent evidence supports replacement.

Source checkpoint **3e4a71e** is on main; Verify/Python CI passed. Required local
checks passed **353 unit +113 UI**, lint/types, format/build. Python dependencies
and frozen live runtimes were not changed. Read-only Cloudflare authentication
check **31465 exited 0**, reporting a valid login; it is not deployment evidence.
No policy/version activation or production deployment occurred. Selected shipping
artifact parity, final strength gates, full application/release checks, backend
and Pages delivery and live bot/reconnect verification remain required.
