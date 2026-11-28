# Fresh conditional-planning value distillation

Prospective protocol, November 28, 2026. Commit this exact independently reviewed
protocol and approve the complete tested runtime before the one actual invocation.
No registered hand, world or model has been drawn or fitted for this study yet.

## Question and limits of interpretation

Can a small neural value policy learn the useful conditional-planning declaration
signal and improve actual own-team points on fresh hands? The closed planning
screen gained +4.33105 points per hand on independent worlds. That motivates a
new teacher, not reuse of its hands or proof that a neural student can learn it.
The earlier physical-ID learner failed validation. This combined change of
representation and target precision cannot identify the cause of that failure.

All earlier populations, outcomes, weights and runtime artifacts remain frozen.
No favorable old hand, opened evaluation case or selected tail enters this study.
The new screen is exploratory after multiple earlier studies; its intervals do
not control error across the entire research program. No result authorizes
deployment. Concurrent callers, human teams, full matches and live Workers remain
outside the estimand. Strategy advice is a hypothesis, never an added game rule.

## Frozen source and fresh population

Use exact native main `a187b82269db36d4d833b83891cceb740fd55ccc`, including
`structure-gentle-v1`, corrected fifth/sixth scoring and unchanged exchanges/play.
Engine SHA-256 is
`7b303dfbdce45a56283b8ff74a880958f81ee6b84b4575c6ecf0ae5c5d588687`.
Bind the complete copied engine, messages, bot module and minimal ESM package,
the research runtime and Python manifest/lockfile in the runtime approval.

Fresh namespace: `six-t-neural-distillation-2026-11-28-v1`.

| Split                         | Original hands | Planning worlds/hand | Independent value worlds/hand |
| ----------------------------- | -------------: | -------------------: | ----------------------------: |
| TRAIN                         |          4,096 |                   64 |                             0 |
| VALIDATION                    |            768 |                   64 |                             8 |
| TEST, only after non-futility |          1,536 |                   64 |                             8 |

Maximum: **6,400 hands, 428,032 worlds and 856,064 full branch rounds**. TRAIN
uses 262,144 worlds, VALIDATION 55,296 and TEST 110,592. Each world has one shared
six-action Large-decline prefix and two full branches. A world is not a new
independent hand. Indices start at zero in each split; caller seat is index mod 6.
TRAIN seat counts are 683/683/683/683/682/682, VALIDATION 128 per seat, TEST 256.

Canonical physical cards: copy 0 then 1; suits 0..3, ranks 2..14; then Mahjong,
Dog, Phoenix, Dragon. SHA-256 counter words use UTF-8 NUL-joined string parts
followed by a decimal counter beginning at zero, consumed as eight big-endian
uint32 words. Fisher-Yates rejects words at or above `floor(2^32/bound)*bound`
before modulo. Context parts are `[namespace,"context",split,String(index)]`.
Shuffle 108 cards; first 18 are own cards and first ten are remembered membership.
Store each as an ASCII-sorted set of physical IDs; original batch order is absent.

An allowed observation contains exactly `ownIds`, `firstTenIds`, `focalSeat`.
Its hash is SHA-256 of canonical JSON with recursively ASCII-sorted object keys
and preserved array order. Planning stream parts are
`[namespace,"plan",observationHash,String(worldIndex)]`. Evaluation parts
are `[namespace,"evaluation",split,String(contextIndex),String(worldIndex)]`.
Remove the known 18 from canonical order, shuffle the remaining 90 and fill other
18-card seat blocks in ascending seat order. The focal block is sorted first ten
followed by sorted remaining eight. Verify this serialization is inert for native
actions. All Large declarations decline, so no hidden-card inference follows.

The whole-hand overlap key is SHA-256 of `JSON.stringify` of 56 own-face counts:
suit-major ranks, then the four specials. Ignore copy ID, seat and first-ten
membership. Any duplicate key within or across new splits fails without
replacement. Different phase samples for one hand remain grouped. Reject a
repeated whole-deck hash within a phase or across planning/evaluation for that
hand; do not resample. No old outcome or hand-tail search is used to select data.

Seal all TRAIN and VALIDATION contexts and both manifests in one common barrier
before any outcome. TEST contexts must not even be drawn before model selection,
independent model audit and the non-futility model seal. Then seal all TEST
contexts and every student prediction before any TEST planning world. Independently
verify TEST planning, derive teacher decisions, and seal the joint student/teacher
decision manifest before any TEST value world. For VALIDATION, seal all teacher
decisions before its independent value worlds. Every decision is fixed per hand.

## Paired targets and teacher

Start each world as a fresh zero-score round. Apply six Large declines in seat
order. Assert no calls/exchanges/plays and six 18-card hands, then clone:

- `decline`: native exchanges followed by native play and collection.
- `pre`: focal Small before any exchange, then native exchanges and play.

There are no other Small/Large calls. Even world indices execute decline then
pre; odd indices reverse the order. Each branch permits at most 2,000 accepted
actions, including its declaration/exchanges and excluding the common prefix.
Any illegal, incomplete or oversized trajectory fails the whole invocation.

Use actual focal-team terminal points, with caller-only declaration success,
triple victory and corrected settlement. Per-world target is `score_pre-score_decline`.
TRAIN target is the equally weighted mean of exactly 64 planning-world gains.
The teacher declares iff their exact integer sum is strictly positive; zero
declines. VALIDATION/TEST value is the mean over their eight separate evaluation
worlds. No first-place probability, nominal declaration reward, half-margin,
selected successes or partial round replaces this target.

## Fixed student

Encode 118 inputs: 56 own-card face counts, 56 remembered-first-ten face counts,
then six seat indicators. Keep suits distinct and remove physical-copy identity.
The first ten must be a subset of the physical own 18. Inference never receives
split/index, RNG, unknown cards, exchange receipts, future leader or game state.

Use two PyTorch MLPs **118 → 32 → 16 → 1**, ReLU hidden activations, **4,353
parameters each**, seeds 20261128 and 20261129. Construct both CPU float32
models in seed order with `torch.manual_seed` and standard Linear initialization,
then zero the final weight and bias exactly. Complete both initializations before
fitting seed one, then fit the entire first seed before the second. No dropout,
warm start, alternative architecture or tuned strategy rule.

TRAIN-only feature mean and population standard deviation use float64; replace
an exactly zero deviation with one. Normalize float64 then cast to float32 for
MPS fitting; divide targets by 100. Fit 32 epochs, batch 256, with each seed's
separate CPU Generator seeded seed+1000. Call randperm(4096) exactly once per
epoch, then consecutive batches. Each seed performs 512 optimizer updates.

AdamW: learning rate .001, weight decay .01, betas (.9,.999), epsilon 1e-8,
amsgrad/foreach/fused false, mean squared loss. No clipping or scheduler. MPS
is required for actual fitting; no silent device fallback. Set CPU torch threads
to one. Save model/optimizer/shuffle RNG snapshots at epochs **0,1,2,4,8,16,32**.
Retain both seeds' TRAIN/VALIDATION predictions and teacher-target MSE at those
epochs. VALIDATION policy value uses independent value targets, never its plan
targets. Keep these two target roles explicit in files and audit calculations.

Policy inference uses CPU float64 copies of saved float32 weights, float64
normalization and ordered batches of exactly 256. Convert seed outputs to raw
points before averaging: `(seed0_output*100 + seed1_output*100)/2`. Call iff this
value is strictly positive. Exact zero declines. Nonfinite values or shape errors
fail. Checkpoint zero implements never-call. No threshold fitting is permitted.

Comparators are the fresh per-hand teacher, never-call and descriptive always-call.
There is no claim that neural nonlinearity is necessary or superior to an untested
linear learner. A teacher pass cannot rescue a student failure.

## Validation, futility and one independent TEST

For each retained trained checkpoint, multiply its one call indicator by each
VALIDATION hand's independent eight-world mean gain, retaining all 768 hands
including declines. Qualify only with at least **32 calls**, mean **at least +1**
actual own-team point and strictly positive 95% bootstrap lower bound. Select
the qualifying checkpoint with greatest mean, breaking exact ties by earlier
epoch. Validation intervals guide selection and are not simultaneous confidence
claims across checkpoints. If none qualifies, select epoch zero.

After independent verification of all checkpoints, normalizer, optimizer/RNG
evidence, predictions and selector, a zero selection ends for **futility before
any TEST hand, prediction or world**. Its gain is analytically zero, not a measured
TEST result. No extra epochs, altered threshold, sample replacement, new split or
automatic retry rescues this population.

For non-futility, freeze the selected model and all hashes, then perform TEST in
the sealing order above. Primary value is mean student call times independent
evaluation gain over **all 1,536 hands**. Pass with full integrity, mean at least
+1 point and positive lower 95% bound. Report teacher versus never and paired
student-minus-teacher separately using the same bootstrap draws. Also report
call counts, always-call mean and teacher agreement as diagnostics, not substitute
gates. Passing the student gate need not imply parity with the teacher.

For each split, use a fresh NumPy Generator(PCG64(917)), 10,000 bootstrap replicates.
Loop replicate first, then seats 0..5; draw `nSeat` int64 local indices for that
seat and place mapped indices in the original seat columns. Reuse this common
matrix for all policies/contrasts within that split. Keep complete hands together,
equal hand weights, and linear 2.5/97.5% quantiles. There are no world-level
confidence intervals or program-wide multiple-testing guarantees.

## Independent verification and parallel execution

Independently reconstruct all context/world shuffles, physical cards, actions,
exchanges and scores. Each source world is replayed exactly once by its assigned
audit worker; persist prefix, both branch and world receipts. No second replay,
audit or source regeneration repairs a failure. The parent verifies complete
context/world/branch coverage and canonical ordering, rehashes every source
artifact under its original immutable size cap, then writes one completion seal.
Parallel completion order must never affect RNG, population or reductions.

Use eight source actors, then sixteen audit workers in exclusive stages. Bound
worker bootstrap data/heap, one in-flight shard per worker, messages and receipts.
Use fixed context shards with one file owner each and pre-reserved nonborrowable
receipt/control quotas. Include failed/partial files in accounting. On any worker
failure or deadline, terminate its peers, preserve evidence and fail globally.
Missing/duplicate/swapped shards, changed source, oversized manifests and failed
final rereads must prevent fitting. Test the complete declared read → final
reread → completion lifecycle, including full-size manual manifests, before launch.

The fit consumes only the sealed verified TRAIN-plan, VALIDATION-plan and
VALIDATION-evaluation wrappers. Before TEST, a separate NumPy float64 forward
audit verifies all 14 checkpoints, initialization, TRAIN normalization, stored
float32 weights, optimizer step/shapes, shuffle RNG progression, predictions and
selection. Tolerance is at most 1e-8 raw points with exact call-sign agreement.
Do not replay optimizer updates. Final statistics independently verify every
sealed TEST prediction and teacher decision. Count audit forwards separately
from gradient updates and source branch rounds.

## Resource and artifact contract

One invocation lasts at most **12 hours**, ending no later than **November 29,
2026 16:47 KST**, epoch 1795938420. Require a full 12-hour window at launch;
latest permissible launch is November 29 04:47 KST. Require 64 GiB free disk
immediately before the exclusive claim. No source/model/audit work is already
authorized by an unreviewed implementation; bind exact approved bytes first.

Cumulative elapsed pools: generation **4 hours**, independent audits/statistics
**7 hours**, fitting **30 minutes**, control/sealing **30 minutes**. Charge all
context creation, waits, worker startup, persistence and child stages to their
owning pool; completion never resets elapsed consumption. Wall and monotonic
deadlines apply to parent/children; the global limit takes precedence.

Total logical artifacts at most **28.5 GiB**, in nonborrowable pools:

- Source/control 20 GiB, including a 2 GiB control reserve; worlds at most 1 MiB
  each, with at most eight reserved source results in flight.
- Audit 8 GiB, including a 1 GiB global control reserve. Divide the 7 GiB receipt
  pool across five split-phases proportionally to their fixed world counts, then
  sixteen fixed shards, rounded down. Unused quotas cannot be borrowed. Control
  ownership likewise has fixed parent/shard allowances before publication.
- Fit 512 MiB, including logs and failure evidence. Each log at most 8 MiB.

Use explicit immutable read caps: context/phase manifests at most 8 MiB, verified
context wrappers at most 128 MiB, optional world summary artifacts at most 512 MiB,
worker evidence manifests at most 32 MiB. Keep each cap attached to its original
hash through final reread. Never fall back to a smaller default or widen a limit
after seeing a real artifact. Reserve emergency failure capacity before writes.
The logical limit plus 64 GiB free-space preflight allows filesystem block overhead;
report actual allocated footprint separately rather than calling logical bytes
physical usage. Check remaining free space between phases and fail if needed.

The exact eighteen ordered stages and byte/millisecond constants live in the
reviewed `contract.json` in the new private directory. Its content and the protocol
must agree. Seal stages and their start/end/cumulative receipts. TEST-related
stages occur only after a successful non-futile model audit. A failed stage closes
the study without resume, altered budgets or automatic retry.

Before launch, independently review source, learner, auditor, statistics and
coordinator, run meaningful manual/synthetic component and full integration tests,
including an actual MPS fixture, and commit this protocol. Keep real datasets and
weights ignored/private. No application source, release version, deployment or
live room changes belong to this experiment.
