# Independent development replication — registered before expanded results

The expanded comparison has not started. Freeze this selection rule now. Its
purpose is to decide whether a warm-start or declaration candidate should replace
the retained neural parent as a finalist. This is not the final confirmation set,
and no replication result authorizes deployment.

## Fixed policies and populations

After actual successful exit of expanded pipeline **36296**, validate all 100
cells with its frozen analyzer. Keep these four policies, in this order:

1. Original natural parent (expanded index 16), the reference.
2. Earlier unanchored warm-start (expanded index 17 / teacher index 4).
3. Earlier anchored warm-start (expanded index 18 / teacher index 10).
4. Original parent with Large 3.5 / Small 7 calibration (expanded index 19).

Include at most one additional expanded snapshot from indices 0–15. It must have
positive observed team margin change relative to index 16 and mixed/duo observed
win rates at least 50%. Among eligible snapshots, choose greatest team mean
margin; exact ties choose the smaller original index. Do not add a runner-up or
combine its weights with calibrated declaration thresholds. If none is eligible,
run the four fixed policies only. Keep all prior development results.

Use fresh `day-development-replication-20261129-v1:<scenario>` deal namespaces.
For every policy, run **1,024 mirrored full-match team pairs**, **512 mixed**,
**512 duo**, and **256 forced Small / 256 forced Large round pairs**. Rotate seats
as in the existing actor. Every policy shares the same pair IDs and deal streams
within each scenario. All cells must finish: four policies require **16,384 full
matches + 4,096 diagnostic rounds**; five require **20,480 + 5,120**. Chunks are
128 complete mirrored pairs. No partial ranking, repeated sampling after a poor
result, or proxy loss selection.

## Decision fixed before seeing these deals

Resample whole mirrored pairs, **10,000 resamples, seed 20261131**. Use **98.75%**
two-sided percentile intervals for paired differences from the original parent,
conservatively accounting for at most four challenger comparisons in the primary
margin outcome. These remain development estimates, not training-seed or human
performance confidence intervals; secondary diagnostics are not a separate
confirmation claim.

A challenger advances only when its paired team margin lower bound is positive,
both mixed configurations have observed match win rates at least 50%, and their
paired win-rate-change lower bounds are at least **−3 percentage points (mixed)**
and **−5 points (duo)** relative to the parent. Choose the eligible challenger with
greatest observed team margin, breaking exact ties by original expanded index.
Otherwise keep the original parent. Small/Large outcomes are reported as forced
round diagnostics, never full-match strength or additional tuning opportunities.

The selected neural finalist still needs exact shipping/preflight evidence and
the original independent final gates. No population or gate in
`FINAL_CONFIRMATION.md` changes.

## Runtime and resource boundaries

Require a hash-bound actual exit receipt for session 36296, complete expanded
source/data/export/artifact audits, and identical engine, chooser, declarations
and actor code. Freeze this new runner, analyzer, plan and selected artifacts
before its first deal. Never change the active data or expanded-learner runtimes.

Only one 16-actor pool may run, after the expanded pool exits. No GPU allocation
is needed for this exact JavaScript execution. Cap the complete replication at
90 minutes; require at least two hours before the original training cutoff to
start, leaving 30 minutes for finalist preparation. A missed window or incomplete
study does not promote a challenger. Preserve the original strong parent and the
three-hour final confirmation/release reserve instead of shrinking the samples.
