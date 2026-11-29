# Autonomous recovery study — November25

The user authorized continuing evidence-driven model improvements until the
original **November26 13:46:24 KST** training deadline, then asked for a review
and fixes before relying on the new version. Existing four experiments, their
sources, initial/best weights, evaluation namespaces and deadline remain intact.
This study is separate. No production model replacement is authorized by a good
development score, and no change here deploys server/UI code.

## First hypothesis: excessive update reuse

Compare three settings:4 batches per round (control),1 batch per round (quarter),
and1 batch per4 rounds (sixteenth). Batch size remains2,048. Warm-up remains4
updates per round in every arm. Rounds with no retained choices do not update;
report actual optimizer counts rather than claiming an exact realized ratio.
The completion counter controls sparse cadence and is saved across restarts.

Two independent model seeds84211/52793 each receive1,000 warm-up rounds. Within
each seed, all arms load exactly the same immutable initial models, optimizers,
RNG and up to32,000 ranking examples. They share training/validation deck namespaces,
2,048 RL rounds, opponent schedule, declarations, replay, anchor strength and
batch size. Asynchronous completion order remains a source of variation.
Newly started arms verify identical initial validation results. Do not compare
these scores directly against old experiments using different frozen rules.

Development evaluations occur at0,1,024 and2,048 RL rounds,256 mirrored pairs
per teacher/student. They record per-pair scores, seven declaration scenarios,
and public-information-only tactical counters. Final-test decks are not opened
by these development runs. No evaluation choice enters replay or gradients.

## Selection and continued work

The small student is the predeclared primary. A lower-reuse candidate must:

- Improve its initial mean by at least5 points, with paired95% lower bound>0.
- Beat matched control with paired95% lower bound>0, and have nonnegative
  initial-relative mean change for **each** of the two model seeds.
- On each seed, increase neither nonfinishing partner overcalls nor missed
  immediate finishes by more than2 percentage points, and lose no more than2
  points of team first-out frequency.

These behavioral thresholds are pragmatic guards, not confidence tests. A partner
overcall is not always wrong. Pair-bootstrap intervals are conditional on two
training seeds; they do not establish robustness across arbitrary initializations.
All candidates and results are retained, including rejected ones.

If several qualify, choose largest pooled initial-relative mean. A qualified
setting starts a fresh third model seed77319, with independent warm/training/
validation namespaces until the original deadline. Only then does its selected
best model open an independent sealed final evaluation (1,000 pairs per opponent/
mixed-team configuration). No automatic production promotion follows.

Confirmation best-checkpoint selection is score-based. Screening behavior guards
do not certify a later checkpoint. Before any promotion claim, freeze the selected
candidate and initializer, then compare them in a new independent paired behavior
audit with identical opponents, declaration scenarios and learned-seat counts.
Include score, first-out, partner overcalls and missed immediate finishes. Do not
compare a mixed-opponent initial rate with a production-only final rate. A final
score-gate field alone is insufficient evidence of improved team play.

If none qualify, the supervisor writes `needs_revision`, with no forced winner.
Hourly automation24 must perform the next retrospective and a new isolated,
tested development experiment before the remaining deadline without requesting
routine approval. Prioritize credit assignment/decision-relative training if the
ratio study fails; isolate one change with a matched control, preserve initial
strategy, use new development namespaces, and never tune on sealed final results.
Do not restart a completed/rejected study or change old learner weights to hide
regression. At the deadline, stop launching/training new variants, finish pending
evaluations, and report whether any model actually passed independent checks.

## Review findings and fixes

- Actual GPU integration found that the subclass lost the base actor acknowledgement
  return value. The actor receivednull and exited. Fixed by returning the response;
  a regression test checks both acknowledgement and zero evaluation gradients.
- Runtime drift could make comparisons inconsistent. The supervisor now passes an
  explicit Node executable; model manifests include its version and reject runtime
  changes on resume. Source hashes include the recovery and metrics modules.
- Development results are named/marked as development, rather than selecting
  hyperparameters from a final holdout. Changed initializer results, mismatched
  exposure, corrupted weights/results, duplicate evaluations and incompatible
  resume settings fail closed.
- Supervisor/child locks prevent duplicate writers. Completed studies cannot be
  restarted; a live orphan child blocks a second supervisor until reviewed.
  Latest weights, best weights, initial weights and selection reports stay distinct.

A second review at22:41 found no reason to invalidate the healthy active study,
but identified a hard-crash window between writing a development report and
committing the incremented validation checkpoint. Future source reconciles an
exactly identical existing report; conflicting contents still fail closed. This
resilience fix must not be patched into the active frozen source. A graceful
SIGTERM/resume smoke alone does not cover this hard-crash window.

The first-seed quarter arm completed2,048 rounds: student -76.02→-26.60,
paired change+49.41 (95%31.99..66.82), but versus matched control its+16.52
interval[-3.73,36.27] includes0. Team first-out34.77%→44.14%, missed immediate
finish14.20%→11.10%, partner overcalls0%→0.056%. This is promising development
evidence for one initializer, not an established advantage over control or a
qualified candidate. Wait for both seeds and every predeclared guard.

## Running and artifacts

`recovery.py` extends the tested learner; `recovery_study.py` supervises the matched
arms and independent confirmation. `strategy-metrics.mjs` reads only the acting
hand and public state. It measures behavior without shaping training rewards.
All generated data/models stay under ignored owner-only `.research-private/`.
The exact active source, command and PID must be read from
`.research-private/recovery-2026-11-25/launcher.json`; `study/study.json` identifies
the child. `source-smoke*`, `smoke*`, `resume-check` and `final-path-smoke` are
engineering artifacts, never performance evidence or live learners to restart.

Use the recorded frozen command with`--resume` only after checking the process is
gone, the original deadline, source/checkpoint/runtime hashes and absence of an
opened final manifest. Full checks and actual GPU results are in`docs/STATUS.md`.
