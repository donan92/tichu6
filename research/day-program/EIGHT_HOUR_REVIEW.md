# Approximately eight-hour review — November 29, 23:42 KST snapshot

The full one-day improvement and verified production-release goal remains active.
This snapshot is 7.92 hours after the start; the next major review remains on the
ten-hour schedule, November 30 **01:46:55 KST**. Training cutoff **12:46:55 KST**
and final release deadline **15:46:55 KST** are unchanged. No actual final deal
population has been opened. No new model has been deployed.

## What the completed comparisons changed

The original neural parent remains seed 202611296 /epoch 4 /threshold 10, SHA256
`4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`.
Its weights have not changed merely because its win estimate varies between
different development deal streams. The production incumbent is still
`structure-gentle-declarations-v3`.

The completed warm-start comparison is more promising than the twelve rejected
from-scratch students: sixteen of eighteen snapshots have positive observed team
margin changes. The strongest observed mean is the unanchored seed 304 /epoch 2:
**+22.32 points per full match [−0.43, +46.02]**, with **76.95%** team wins versus
the same-study parent's **73.24%**. These are selected exploratory results from
256 mirrored team pairs per policy, not confirmed improvement. The anchored
counterpart is **+20.74 [+1.11, +40.23]**, but its paired difference from the
unanchored control is **−1.58 [−21.17, +18.67]**. There is no established advantage
from the anchor itself. Their forced Small/Large round margins also lean lower;
do not hide those diagnostics. See `TEACHER_PRESERVATION_RESULTS.md` for every arm.

Natural Large 3.5 /Small 7 calibration gives a smaller team signal,
**+6.49 [+0.59, +12.60]**, while mixed-team change is
**−5.29 [−13.81, +1.80]**. More declarations do not establish stronger mixed play.
Keep it as a separate replication candidate, not a threshold silently applied to
new student weights. See `DECLARATION_CALIBRATION_RESULTS.md` for all nine settings
and actual role-specific call counts. No human-player improvement is established.

The evidence therefore supports retaining the strong initialization, testing more
diverse independent outcomes and controlling update size. It does **not** support
restarting a larger model merely to occupy GPU memory, adopting lower validation
loss as a win, or claiming the originally suggested tactics are immutable rules.
Policy-distribution mismatch and destructive weight updates remain plausible
failure mechanisms; these studies do not isolate their causal contributions.

## Current resource use and remaining work

Actual handles **32634** (data) and **36296** (queued learning) were re-polled live.
The data generator uses **16 actors /1,541.9% CPU /1.75 GiB RSS**, zero swap,
89% system free memory and about 620 GiB available disk. The queued learner has
not started fitting and consumes no GPU training cache yet.

The 23:42 KST snapshot contains **54,368 /327,680 TRAIN rounds**, **298,680 choice
groups**, **1,056,940 continuation rows** and **146,907,492 simulated moves**.
Separate **40,960 validation rounds** still follow. Aggregate rate is
**14.446 rounds/s** including concurrent local QA. These counts are not independent
full matches or an audited complete dataset. See `eight-hour-progress.json`.

At that rate, allowing an additional 30% time and 20 minutes for audits gives an
estimated completion around **07:53 KST**, about **2h53m before the data cutoff**.
This is an estimate, not a guarantee. Keep all fixed counts and the original final
reserve; do not turn a late or partial collection into a claimed successful fit.

The engineering learner actually ran on MPS and passed all nine export parities.
Its measured batch kernel was about 3.78× CPU under concurrent generation load.
The complete learner budgets roughly 12 GiB of useful tensors, subject to sealed
shape checks, ≤16 GiB MPS cache and ≤40 GiB conservative peak allocation. Those
full-data allocations have **not** occurred yet. RAM allocation alone is not
progress; generation and actual-match evaluation dominate this workload.

## Fixed next decisions and release readiness

After the actual successful data exit and audits, the queued expanded pipeline
fits the fixed two rates ×two anchors ×two seeds ×two snapshots. It checks all
17 portable exports and completes all 100 comparison cells before selection.
Its immutable 74-source runtime and the active collection are unchanged.

The independent development replication is now registered, implemented and
synthetically tested before those results. It keeps the parent, both warm
references and calibration, adding at most one eligible expanded snapshot. Each
gets 1,024 team /512 mixed /512 duo mirrored full-match pairs and both forced-call
diagnostics. A challenger needs positive paired team evidence and compatible
mixed play before replacing the parent as a finalist. The 77-source runtime is
frozen but **not launched**. See `DEVELOPMENT_REPLICATION.md` for fixed confidence,
selection, deadline and receipt gates. Final confirmation is still separate.

The shared application policy entry point already serves RoomEngine, executor,
practice and timeout paths. Exact final weights and their shipping module remain
to be integrated after selection. Dense-hand SQLite DO probes passed for the
retained parent, and read-only app/policy version checks passed locally; both need
the actual selected release artifact and live deployment verification later.
Neither local inference cost nor build health proves production capacity or
physical-phone behavior. No additional structure change is needed while waiting.

Checkpoint **1488114** is pushed to `main` with production skipped; Verify and
Python research CI both succeeded. Local checks passed **346 unit /113 UI /
312 Python tests (5 optional skips)**, Ruff, ESLint/type checks, format and build.
The one local Unix-socket sandbox failure passed on the actual permitted retry.
Keep the original final confirmation, full application checks, version notes,
separate backend deployment, confirmed Pages delivery and owned live reconnect/
bot smoke requirements. Goal completion is still unproven and release is due.
