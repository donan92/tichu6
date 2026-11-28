# Fresh matched hand-structure representation comparison

Prospective protocol, November 29, 2026. Independently review and commit this
protocol, then approve the complete runtime before one actual invocation.
Preparation alone does not enroll data. All previous data/models remain frozen.

## Question and interpretation

Does appending 64 exact natural-card structure features to the known-own-card
encoding improve a neural Small-declaration policy over the same network with
those 64 inputs fixed to zero? Both arms use MSE and the same fresh hands, seed
initializations, training order and budget. No action preference or payoff rule
is manually assigned. The raw118 encoding already contains all information used
by the derived64; this tests representation/learning convenience, not additional
information or a proven explanation of previous failure.

The closed loss comparison's MSE/BCE validation gains were +0.132650/+0.087077;
both failed and TEST stayed unopened. Teacher gain +3.460286 suggests a learnable
signal might remain, but no guarantee. Late validation loss rose while training
loss fell. Do not rescue those weights/data, extend their training, change a
threshold or conclude that a bigger network necessarily helps.

[Grinsztajn et al., NeurIPS 2022](https://papers.neurips.cc/paper_files/paper/2022/file/0378c7692da36807bdec87ab043cdadc-Paper-Datasets_and_Benchmarks.pdf)
reports neural-network challenges with irregular functions and input representation
on tabular benchmarks. [DouZero, ICML 2021](https://proceedings.mlr.press/v139/zha21a.html)
combines card-game Monte Carlo methods, neural networks and action encoding.
These are motivations for testing an encoding, not evidence that this particular
64-feature recipe works. This is not a DouZero replication or full-play learner.

Both arms have identical architecture and nominal parameter counts, but raw's
64 padded coordinates are inactive. Thus any effect concerns this specific
feature addition, not a universal encoding or pure effective-capacity claim.
One exploratory comparison only: intervals do not control program-wide error.
No human/full-match/multiple-caller/Large-call/deployment claim is authorized.

## Fresh data and exact simulation

Namespace: `six-t-structure-feature-comparison-2026-11-29-v1`.
Use exact native main `a187b82269db36d4d833b83891cceb740fd55ccc`, including
corrected fifth/sixth scoring and native `structure-gentle-v1` exchanges/play.
Engine SHA-256: `7b303dfbdce45a56283b8ff74a880958f81ee6b84b4575c6ecf0ae5c5d588687`.
Bind copied engine/messages/bot/package, every runtime/test/review file and both
Python dependency manifests to the reviewed runtime. No old data or model loads.

| Split                                    | Own hands | Planning worlds/hand | Independent value worlds/hand |
| ---------------------------------------- | --------: | -------------------: | ----------------------------: |
| TRAIN                                    |     4,096 |                   64 |                             0 |
| VALIDATION                               |       768 |                   64 |                             8 |
| TEST, only after structured non-futility |     1,536 |                    0 |                             8 |

Maximum: **6,400 hands, 329,728 worlds, 659,456 paired branch rounds**.
TRAIN uses 262,144 worlds, VALIDATION 55,296, TEST 12,288. TEST planning is
forbidden: this comparison needs fixed student decisions and fresh values only.
There is no TEST teacher-performance or teacher-agreement estimate.

Canonical physical deck: copy 0 then 1, suits 0..3 and ranks 2..14, followed by
Mahjong, Dog, Phoenix, Dragon. Context stream is
`[namespace,"context",split,String(index)]`. Hash UTF-8 NUL-joined parts plus a
decimal counter starting at zero with SHA-256, consuming eight big-endian uint32
words per block. Fisher-Yates rejects draws >=floor(2^32/bound)*bound before
modulo. A shuffled deck's first 18 are own cards, first ten remembered membership;
store both as ASCII-sorted physical-ID sets. Caller seat=index mod 6. TRAIN seat
counts are 683/683/683/683/682/682, VALIDATION 128 each, TEST 256 each.

The observation is exactly `{ownIds,firstTenIds,focalSeat}`. Hash canonical JSON
with recursively sorted object keys and preserved array order. Planning streams
are `[namespace,"plan",observationHash,String(worldIndex)]`; independent values
use `[namespace,"evaluation",split,String(index),String(worldIndex)]`. Remove
known own cards from canonical order, shuffle the other 90, fill other seat blocks
in ascending order. Own block is sorted first ten then sorted remaining eight.
This ordering must be verified inert for native actions.

Whole-hand identity is SHA-256 of JSON of 56 own-face counts (suit-major ranks,
then four specials), ignoring copy ID, seat and first-ten membership. Any duplicate
within/across new splits fails without replacement. For each own hand, repeated
whole-deck hashes within a phase or across its VALIDATION planning/value phases
also fail. No resampling
or favorable-tail search. Contexts are independent units; worlds for one context
remain grouped in every estimate.

Each world starts a zero-score round. Apply six Large declines in seat order,
verify six 18-card hands and no other actions, then clone into `decline` (native
exchange/play) and `pre` (focal Small before exchange, then native exchange/play).
No other Small/Large calls. Even world indices execute decline then pre, odd
indices pre then decline. Each branch has at most 2,000 accepted actions excluding
the shared six-action prefix. Any illegal/incomplete/oversized trajectory fails
the invocation. Use actual focal-team terminal score_pre minus score_decline,
including caller-only declaration outcome, triple victory and corrected settlement.

TRAIN target m is the equal mean of 64 planning-world gains. The VALIDATION
planning teacher calls iff its exact integer gain sum is positive; zero declines.
VALIDATION and TEST value targets are means of their eight separate value worlds.
No hand-level win probability, nominal declaration reward, score margin, selected
successes or partial round substitutes for actual own-team points.

## Two matched learners and exact feature representation

The verified source row and public predictor evidence retain **118 raw features**:
56 own-face counts (suit-major rank2..14, then Mahjong/Dog/Phoenix/Dragon),56
remembered-first-ten counts and six caller-seat indicators. Only the exact known
ownIds/firstTenIds/focalSeat observation is accepted. No hidden cards, outcomes,
world/index/seed, future leader or exchange receipts enter inference.

Methods in order: `raw`, `structured`. Each model input has **182 dimensions**.
`raw` appends 64 zeroes to the raw118. `structured` appends the following exact
64 integers, computed solely from its own18 face counts, in this fixed order:

| Derived indices | Definition                                                                                  | Count |
| --------------- | ------------------------------------------------------------------------------------------- | ----: |
| 0..12           | Total held cards of rank2,3,...,14 across all suits/copies                                  |    13 |
| 13..25          | Indicator total for that rank is at least2 (pair available)                                 |    13 |
| 26..38          | Indicator total for that rank is at least3 (triple available)                               |    13 |
| 39..51          | Indicator total for that rank is at least4 (can choose an exact-four bomb)                  |    13 |
| 52..53          | Longest natural straight length, largest ending rank among runs of that length              |     2 |
| 54..55          | Longest consecutive-pair run in number of ranks, largest ending rank among ties             |     2 |
| 56..63          | Suit0,1,2,3 order: longest natural straight-flush length and largest ending rank among ties |     8 |

For runs, scan consecutive ranks without wrapping; A=14. Plain straights scan
ranks1..14, rank1 is available exactly when Mahjong is held, numeric ranks when
at least one card of that rank is held. Minimum accepted straight length is5.
Consecutive pairs scan2..14 using count>=2, minimum length2 ranks. Straight flush
scans2..14 separately for each suit using at least one card of each rank, minimum
length5. If no qualifying run exists, BOTH length and ending rank are0. Otherwise
use the longest contiguous qualifying run and maximum ending rank across ties.
Duplicate same-suit/rank physical copies never lengthen a run. Phoenix is never
substituted; Dragon/Dog do not participate; Mahjong enters only plain straights.
These features describe natural-card subsets, not all wildcard combinations.
No full-house heuristic, hand-strength probability, turn-control score, minimum
play estimate, strategic recommendation or outcome-derived feature is included.

Both arms have two MLPs **182→32→16→1**, ReLU hidden layers, **6,401 parameters**
each, matched seeds **20261202,20261203**. Initialize all four on CPU float32 before
any training, method order then seed order, torch.manual_seed(seed), standard
sequential Linear initialization, then exactly zero final weight and bias.
Matching arms start with identical complete weights. Fit sequentially in that
order. Each method/seed has its own CPU Generator seed+1000, one randperm(4096)
per epoch and consecutive batches256. Each model trains32epochs/512updates;
four models total **2,048 updates**. No model/feature/hyperparameter search.

Each arm separately computes TRAIN-only float64 mean/population std for its182
inputs; zero std becomes1. Normalize float64, then cast to float32 on MPS. Base118
normalization must match across arms; raw's extra64 have mean0/std1. Save exactly
normalization.json with keys methods:{raw:{mean,std},structured:{mean,std}},
targetScale:100,features:182,sourceFeatures:118. Arrays have exactly182 entries.

Both losses are **mean((z-m/100)^2)**, with raw scalar output z and64-world teacher
mean m. All TRAIN hands remain equally weighted. No weighting, oversampling,
clipping, balancing, label smoothing, warm start, threshold or learning-rate tuning.
AdamW lr=.001,weight_decay=.01,betas=(.9,.999),eps=1e-8,
amsgrad/foreach/fused=false and default remaining settings. MPS required for
actual fit, no CPU fallback; CPU torch threads=1.

Save full model/optimizer/CPU/shuffle/MPS RNG states at epochs0,1,2,4,8,16,32.
Save per-arm TRAIN/VALIDATION per-seed and ensemble predictions and MSE losses;
losses use planning targets, policy metrics independent VALIDATION value targets.
Four initializations, matched shuffle progression and both independent feature
encoders must be checked without replaying optimizer updates. All47 flat fit
artifacts (46 shared/per-arm plus selection.json) are hash-bound.

Inference uses CPU float64 copies of saved float32 weights in batches256. Derive
and normalize182 features for each arm, multiply each seed's output by100, then
average the two scores. Both are own-team-point predictions, strict score>0calls,
exact0declines. Predictor evidence returns original raw118 features plus both
method scores/calls. Nonfinite values fail. Raw selected0 is exact-zero comparator
when structured is non-futile; no alternative threshold or method ensemble.

## Selection, seals and one paired TEST

Seal all 4,864 TRAIN/VALIDATION contexts and both manifests before any source
outcome. Independently audit each source phase. Seal all VALIDATION teacher
choices before its independent values. Fit both learners only after the three
verified inputs are sealed; VALIDATION outcome-informed checkpoint selection is
explicit and is not represented as an outcome-independent final test.

Each method independently selects the trained checkpoint with highest all-hand
VALIDATION gain among those with mean>=1 point, lower95>0 and at least32calls;
exact ties choose earlier epoch. No eligible checkpoint selects epoch0.
If structured selects0, finish as futility after independent model audit and model seal,
with no TEST context, predictions or outcomes. raw success cannot rescue structured.
If structured is nonzero, its raw comparator may be zero. The model seal binds both
choices, all fit artifacts and independent model audit. Runtime checks reject
premature TEST artifacts before/after that model audit.

Then seal all1,536 TEST contexts and every prediction from BOTH fixed methods
before any TEST world. Bind their calls to one joint decision manifest, globally
sealed before all TEST evaluation draws. Source auditing checks both decisions
against these artifacts without inference; final model analysis independently
recomputes predictions using NumPy float64 and confirms exact call signs.
No TEST planning worlds, teacher choice, second threshold, selection or refit.

For hand i, value g_i is the mean of8 fresh paired world gains. Compute structured
contribution c_structured_i*g_i, raw contribution c_raw_i*g_i, and paired difference
(c_structured_i-c_raw_i)*g_i. ALL1,536 hands remain in the denominator, including no-call
hands. Summaries of never-call and always-call are descriptive only.

For VALIDATION and TEST intervals use10,000 bootstrap replicates, NumPy PCG64(917),
replicate first then seat0..5, uniformly sampling each seat's original-hand indices
with replacement at its original count and placing draws in original seat columns.
Use linear .025/.975 quantiles. TEST absolute and paired metrics share the same
resample matrix. The vectorized implementation must match a scalar reference and
known nondegenerate synthetic fixtures. No world-level bootstrap or cherry-picking.

TEST success requires jointly **structured mean>=1, structured lower95>0, and paired(structured−raw)
lower95>0**. Both absolute usefulness and incremental feature-recipe benefit must
pass. A positive teacher/alternative comparator cannot substitute. Report both
selected epochs, call counts, all-hand means/intervals, paired difference and all
failures. Integrity completion is separate from performance success. A selected
zero baseline is analytic unchanged native play, not measured TEST if TEST is absent.

## Coordinator and fixed engineering budgets

One invocation, no retry/resume. Stages:

1. Generate TRAIN planning, after common TRAIN/VALIDATION context seal.
2. Independently audit TRAIN planning.
3. Generate VALIDATION planning.
4. Independently audit VALIDATION planning.
5. Seal VALIDATION teacher decisions.
6. Generate VALIDATION independent values.
7. Independently audit VALIDATION values.
8. Seal verified training inputs.
9. Fit both methods and select their checkpoints.
10. Independently audit both models/selection and unopened TEST.
11. Seal both selected models; finish if structured is futile.
12. Prepare/seal all TEST contexts and both methods' predictions.
13. Seal joint TEST decisions.
14. Generate TEST independent values.
15. Independently audit TEST values.
16. Independently verify TEST predictions, seals and paired statistics.

Eight source workers and sixteen audit workers in exclusive stages. Preserve
canonical task order, full native replay/scoring/card conservation checks, four
durable receipts per audited world and whole-source final rereads. Parent audit
controls own128MiB; shard controls own896MiB, with four fixed phase allocations.
Validate full-sized metadata shapes before actual data. Worker descriptor<=4KiB;
source world<=1MiB, context manifest<=8MiB, verified wrapper<=128MiB, shard
metadata<=32MiB, optional summary<=512MiB, child log<=8MiB. Retain original read
bounds on final rehash. Bound heaps/messages, reserve before writes, charge partial
files after failures, reject duplicate/lost tasks, and fail on worker termination
errors. Manual synthetic CPU/MPS tests and independent reviews precede enrollment.

Cumulative caps: generation4h, audit7h, fitting30min, controls30min; overall12h.
Source20GiB including2GiB controls; audit8GiB including1GiB controls; fit512MiB.
Require at least64GiBfree at preflight and every stage boundary. Preserve emergency
failure reservations. Every child inherits its fixed stage deadline. The absolute
program cutoff is **November29,2026 16:47KST,1795938420000ms**. Launch only with
the complete12-hour window remaining; latest launch is November29 04:47KST.
No limit extension, partial-dataset fit, second attempt, TEST rescue or deployment.

Bind contract, source, coordinator, learner, auditor/pool, analysis, tests, six
component review approvals, committed protocol and Python manifest/lockfile in one
whole-runtime approval before actual invocation. Record all completed checks,
limits, source/model counts, technical failures and exit status in the handoff.
