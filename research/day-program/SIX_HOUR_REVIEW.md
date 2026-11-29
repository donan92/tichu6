# Six-hour review — November 29, 21:46 KST

The one-day improvement/release goal remains active. Training ends November 30
12:46:55 KST; the last three hours are reserved for independent confirmation,
exact application checks and a verified production release by 15:46:55 KST.
The actual final population has not been opened. No new policy is deployed.

## Evidence and current decision

The retained neural card chooser is seed 202611296 / epoch 4 / threshold 10,
SHA256 `4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`.
Across separate completed development comparisons, its full-team win estimates
were 75.98% (scale), 75.59% (curriculum), 77.54% (residual) and 76.95% (parent).
These are the **same weights on different deals**, not successive learning gains.
Mixed-team estimates vary more; humans and the unseen final population are not
represented. Earlier scale comparisons supported a substantial gain over the
compact reference; final adoption remains unproven.

- Matched declaration curriculum did not establish a better replacement.
- All sixteen residual candidates lost paired team margin to the parent.
- All twelve stronger-parent students also lost paired team margin; all their
  descriptive 95% difference intervals were below zero. The best student margin
  still trails by 33.16 points. See `PARENT_RESULTS.md` for the complete table.
- Keep the original candidate and the production incumbent fallback. Never
  replace them simply because a newer training job finished or loss decreased.

Verified mismatches include sampled one-action counterfactual labels versus
repeated decision changes during execution, and training a new student from
scratch rather than preserving the strong parent's policy. Sparse natural Large
contexts further limit declaration conclusions. These observations motivate
tests; they do not isolate the causal share of each failure. A warm-start with
explicit teacher preservation is a possible next registered experiment, not an
implemented or validated improvement.

## Useful local resource use

Sixteen generation actors measured about 1,569% CPU, approximately 1.8–1.9 GiB
RSS and zero swap. The latest teacher-continuation data contains 36,864 target
rounds, 202,289 choice groups and almost 100 million simulated transitions.
Its MPS fit caches 1.21 GiB of tensors, peaks at 1.24 GiB MPS allocation / 6.09 GiB
process RSS, and measures about 2.90× CPU throughput in the same batch kernel.
Eight update epochs take 2.84 seconds; generation and actual-match comparison
dominate elapsed time. Additional allocated RAM is not itself more learning.

Measured legal-shape indexing improved generation throughput 1.190× in the
recorded ABBA test while preserving all tested traces/options/outcomes. See
`SUIT_INDEX.md`. The now-complete parent job deliberately kept its immutable old
runtime. New calibration uses the optimized engine; an engineering comparison
against the frozen old runtime matches six full games / 8,505 actions exactly.

## Active next experiment and release work

After the actual parent comparison exited 0, its hash-bound receipt permitted
the registered declaration-calibration job: **nine fixed confidence settings,
18,432 full matches, 27 cells**, one 16-actor pool. It uses the unchanged retained
parent, natural calls and fresh development deals. Track all role-specific call
counts/successes/points, but select on total team outcomes and mixed compatibility.
No partial ranking or final-deal tuning. See `DECLARATION_CALIBRATION.md`.

Shared application policy injection and the earlier actual SQLite DO/restart
preflight are complete for the prior reference sources. The exact final shipping
artifact still needs renewed application/transport/cache/privacy/timeout checks,
acceptable measured cost, independent final confirmation, release/version notes,
backend deployment, confirmed Pages delivery and a minimal owned live smoke.
Previous local preflight is not production capacity or physical-phone validation.
All these gates and the original deadline remain intact.
