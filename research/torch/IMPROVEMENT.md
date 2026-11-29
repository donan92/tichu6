# Experience diversity, strategy retention and bottleneck measurement

Implemented November 25, 2026 after the user authorized all three changes.
Research only. Frozen original CPU/GPU experiments and production are unchanged.

## Changes and boundaries

Four profiles make the changes independently testable:

| Profile  | Experience memory                              | Initial strategy retention       |
| -------- | ---------------------------------------------- | -------------------------------- |
| control  | 65,536-row recent FIFO                         | None after warm-up               |
| diverse  | 1,048,576-row balanced memory; mixed teammates | None after warm-up               |
| anchored | 65,536-row recent FIFO                         | Ranking loss on warm-up examples |
| combined | Balanced memory; mixed teammates               | Ranking loss on warm-up examples |

All new profiles use an explicit equal schedule of self-play, production,
baseline and declaring opponents, alternating sides. Diverse profiles also vary
one/two/three learned seats with heuristic teammates. Therefore `diverse` is a
bundle of replay and partner-diversity changes, not an isolated capacity ablation.
The new control schedule differs from the older live experiment; do not claim a
causal comparison against that older run.

Each diverse opponent bucket has half recent FIFO experience and half uniform
historical reservoir samples. Batches assign equal quotas to nonempty opponent
buckets and split each quota equally between recent/historical samples. This
prevents a frequent opponent from overwhelming minority experience. Empty
buckets are reported; they are not fabricated. Recent/reservoir rows can overlap,
so occupied slots are not unique-experience counts. Targets remain actual team
round margin / 1,000. Memory is bounded at about 888 MiB for features/rewards
plus about 55 MiB for 32,768 anchor pairs, before models/batches/checkpoints.
Memory is populated by real generated games rather than artificial duplication.
A larger buffer may retain stale policies; improvement is not guaranteed.

Initial strategy examples are chosen/alternative action pairs from the 1,000
synthetic production-bot warm-up rounds only. A separate reservoir retains up to
32,768 pairs and freezes them before RL. Teacher and student receive an additional
0.25 × max(0, 0.1 − Q(chosen) + Q(alternative)) mean loss. The anchor preserves
relative ordering rather than old absolute Q targets. It does not force every
heuristic move, use human data, or make the new hand-written strategy a teacher.
It can also constrain useful innovation; the ablation measures that trade-off.

Timings cover replay sampling/transfer enqueue, synchronized update completion,
inference completion, queue delay, checkpoint writing, and actor feature/engine/
inference-wait/round elapsed time. Fields are scoped by warm/train/evaluation.
The `.cpu()` reads already needed for scores/losses synchronize GPU work. Timings
include scheduling contention; they are not isolated kernel benchmarks. Actor
waits and queue durations overlap across actors; never sum them into utilization.
`sampled` coverage counts restart with a process; seen/history sizes persist.
No card data, player identities or credentials are recorded by the profiler.

## Matched pilot and long run

`study.py` freezes the combined profile as the primary before looking at results.
It runs control/diverse/anchored/combined sequentially with four actors, shared
initial model AND optimizer states, identical warm-up anchor examples, identical
deck namespaces, and 256 RL rounds each. The control's immutable `initial.json`
is written before its first validation or RL. Other arms start from that state,
not from its later selected best. Evaluation never enters either replay or anchors.

Pilot validation uses 32 mirrored pairs per model; pilot final diagnostics use
8 pairs per model/configuration. These small results are engineering evidence,
not a deployment gate or proof of general superiority. Asynchronous result order
and GPU arithmetic remain sources of variation. There is one initialization;
multiple independent seeds are still needed for a strong algorithm-level claim.

The combined extension starts from the same initial checkpoint with an independent
namespace and fresh replay. It uses 256-pair periodic validation and 1,000 final
pairs per opponent/mixed-teammate configuration. Best teacher/student checkpoints
are retained separately. The predeclared final gate is mean margin >=10 and a
paired bootstrap 95% lower bound >0 against production. No automatic deployment.
Final results must not be reused to tune weights or pick another configuration.

The original deadline remains **November 26, 2026, 13:46:24 Asia/Seoul**. Final
evaluation can finish afterward. No additional 24-hour window was added.

## Active paths and recovery

- Parent launcher: `.research-private/enhanced-2026-11-25/launcher.json`.
- Frozen source: `.research-private/enhanced-2026-11-25/source-v2`.
- Study pointer: `.research-private/enhanced-2026-11-25/study/study.json`.
- `childPid`, `profile` and `command` identify the current learner; logs are
  adjacent. Never start a duplicate while the parent or current child is alive.
- Parent recovery uses its recorded command plus `--resume`, only after verifying
  the exact parent/child is gone, the original deadline, and frozen hashes.
- A child with an opened `final-manifest.json` is not resumed/re-evaluated;
  preserve partial results and investigate. Completed reports must also have a
  successful terminal child status before being treated as verified completion.
- Original CPU output/source and original GPU output/source are separate. The
  old serial CPU source/output remains archival and must never be restarted.

Checkpoints save models, optimizers, RNG, pending tasks, balanced replay buckets,
reservoir counts and frozen anchors with hashes. A watchdog saves even if no round
has completed recently. An interrupted asynchronous batch can repeat unfinished
rounds, so recovery is not bitwise deterministic. Runtime/source/config checks
reject incompatible resumes. Original frozen schema-1 runs keep their own code;
this schema-2 learner does not silently migrate them.

## Verification

- Thirteen Python tests cover real gradients, bounded/balanced historical replay,
  frozen ranking examples, offset-invariant ranking gradients, invalid data,
  checkpoint checksums, identical initial weights/optimizer restoration,
  evaluation exclusion, opponent/side/partner coverage, and exact round limits.
- All four profiles passed actual MPS smoke runs through warm-up, RL, independent
  validation/final evaluation and student export (4 RL rounds; no strength claim).
- Updated initial-checkpoint path also passed a real MPS stop/resume run: stopped
  after22 rounds, restored, completed exactly24, errors0.
- Full application checks/results are recorded in `docs/STATUS.md` after completion.

## First pilot result (November 25, 18:39 KST)

All four arms completed 256 RL rounds without errors. Initial validation was
identical across arms: teacher -26.09, student -9.84. Shared initializer hashes
and completed report/status pairs were checked. Latest 32-pair mixed-opponent
validation after training:

| Profile  | Teacher mean round margin (95% interval) | Student mean round margin (95% interval) |
| -------- | ---------------------------------------- | ---------------------------------------- |
| control  | -107.03 (-130.95, -80.93)                | -35.00 (-62.03, -10.93)                  |
| diverse  | -128.12 (-156.41, -100.94)               | -86.56 (-111.41, -61.40)                 |
| anchored | -14.06 (-47.04, 19.84)                   | +14.84 (-7.50, 37.50)                    |
| combined | +2.97 (-26.88, 32.03)                    | -13.59 (-31.57, +2.97)                   |

These are latest validation checkpoints, not validation-selected final diagnostics
and not match win rates. The combined teacher's interval includes zero; the
student is not better than its initial point estimate. The diversity-only arm
regressed. There is no established strength gain yet. The short pilot does not
fill the large buffer, so it cannot establish a large-capacity benefit.

Control actor inference waits took136.90s out of153.87 summed actor round seconds
(~89%). Its synchronized updates averaged19.77ms, versus31.23ms with anchors;
there is a real computation cost to retention. These run sequentially alongside
other jobs, so timing differences are observational, not an isolated benchmark.
No scheduling/batch hyperparameter was tuned using final results. The predeclared
combined extension is now running, starting with independent baseline validation.

Private aggregate evidence: `study/pilot-summary.json` beneath the active base.
Do not publish private checkpoints or claim the 8-pair final diagnostics establish
superiority. Wait for the extension's independent final evaluation and repeat
with additional seeds before drawing an algorithm-level conclusion.

## References and interpretation

- [Revisiting Fundamentals of Experience Replay](https://arxiv.org/abs/2007.06700)
  distinguishes replay capacity from update-to-experience ratio and reports
  algorithm-dependent benefits. Our large buffer is a hypothesis, not a guarantee.
- [Deep Q-learning from Demonstrations](https://arxiv.org/abs/1704.03732) combines
  RL and supervised action preferences. Our small ranking anchor borrows that
  principle; this is Monte Carlo training, not a reproduction of DQfD.
- [PyTorch MPS documentation](https://docs.pytorch.org/docs/stable/mps.html) documents
  synchronization/memory APIs; measurements must include GPU completion.
