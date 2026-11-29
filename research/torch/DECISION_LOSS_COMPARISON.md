# Fresh matched decision-loss comparison

Prospective protocol, November 28, 2026. This document must be independently
reviewed and committed, and the complete runtime approved, before one actual
invocation. Preparation is authorized; no new actual data or fitting has begun.

## Question and interpretation

Does score-loss-weighted binary decision learning outperform value regression
under the same fresh hands, architecture, initial weights and training budget?
The closed distillation study's epoch-32 validation gain was +0.852865 points,
below its fixed +1 practical gate. Its teacher gained +4.038086. These observations
motivate a different loss comparison; they do not license extending the old fit,
changing its threshold, reopening its outcomes or claiming that underfitting was
the cause. Its validation MSE rose late while training MSE continued to decrease.

For a fixed signed teacher value m, maximizing m times the call decision is
equivalent to minimizing abs(m) times a wrong binary decision. Weighted logistic
loss is a smooth surrogate, not that exact zero-one objective. In a restricted
small network with finite optimization it need not produce the same optimal
policy. See [Kitagawa, Sakaguchi and Tetenov, Constrained Classification and Policy
Learning](https://ipl.econ.duke.edu/seminars/system/files/seminars/3653_paper.pdf).
The simultaneous MSE control and independent paired test are therefore essential.
The estimated 64-world teacher is noisy, not a known true conditional value.

Only the loss changes between arms of this fixed training procedure. Loss scales
interact with the fixed optimizer; any difference concerns the specified recipe,
not a universal theorem about logistic loss. All prior populations, labels,
weights and runtimes remain closed and unused. This is an exploratory follow-up;
intervals do not control error across the entire research program. No deployment,
human-team, full-match, Large-call or multiple-caller claim is authorized.

## Fresh data and exact simulation

Namespace: `six-t-decision-loss-comparison-2026-11-28-v1`.
Use exact native main `a187b82269db36d4d833b83891cceb740fd55ccc`, including
corrected fifth/sixth scoring and native `structure-gentle-v1` exchanges/play.
Engine SHA-256: `7b303dfbdce45a56283b8ff74a880958f81ee6b84b4575c6ecf0ae5c5d588687`.
Bind copied engine/messages/bot/package, every runtime/test/review file and both
Python dependency manifests to the reviewed runtime. No old data or model loads.

| Split                             | Own hands | Planning worlds/hand | Independent value worlds/hand |
| --------------------------------- | --------: | -------------------: | ----------------------------: |
| TRAIN                             |     4,096 |                   64 |                             0 |
| VALIDATION                        |       768 |                   64 |                             8 |
| TEST, only after BCE non-futility |     1,536 |                    0 |                             8 |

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

## Two matched learners

Methods in order: `mse`, `bce`. Each has two MLPs **118→32→16→1**, ReLU hidden
layers, **4,353 parameters**, matched seeds **20261130, 20261201**. Features:
56 own-face counts, 56 remembered-first-ten counts, six seat indicators. No hidden
cards, outcome, stream/index, future leader or exchange receipt enters inference.

Initialize all four models on CPU float32 before training any model: method order
then seed order, torch.manual_seed(seed), standard sequential Linear initialization,
then exactly zero final weight/bias. Matching methods start from identical weights.
Fit sequentially in the same order. For each method/seed use its own CPU Generator
seed+1000, one randperm(4096) per epoch, and identical consecutive batches of 256.
Each model has 32 epochs and 512 updates; total **2,048 optimizer updates**.

TRAIN-only mean/population standard deviation are float64, zero deviation→1.
Normalize in float64 then cast to float32 on MPS. Let z be the raw scalar output:

- MSE loss: mean((z-m/100)^2).
- BCE loss: mean(abs(m/100) * BCEWithLogits(z, 1[m>0])). Exact m=0 has weight 0.

The denominator is the entire batch, including zero weights. No class balancing,
weight renormalization, clipping, oversampling, label smoothing, alternative loss,
threshold tuning, learning-rate tuning or warm start. Use numerically stable
BCEWithLogits. Both use AdamW lr=.001, weight_decay=.01, betas=(.9,.999), eps=1e-8,
amsgrad/foreach/fused=false and the same default remaining optimizer settings.
MPS is required, no CPU fallback for actual training. CPU torch threads=1.

Save all model/optimizer/CPU/shuffle/MPS RNG states at epochs **0,1,2,4,8,16,32**.
For each method save TRAIN and VALIDATION per-seed/ensemble outputs and losses;
losses use planning targets, policy metrics use independent VALIDATION values.
Four CPU zero-head initializations and matched shuffle progression must be checked
independently without replaying optimizer updates. Flat fit artifacts include
46 shared/per-method files plus selection.json, **47 files total**.

Inference uses CPU float64 copies of saved float32 weights, batches of exactly 256. For MSE multiply each seed's output by 100, then average; for BCE average
raw logits. Call iff the resulting method scalar is strictly >0; zero declines.
BCE logits are not point-value predictions and must not be reported as such.
Nonfinite values fail. A selected MSE epoch-zero control returns exact zero and
is valid when BCE is non-futile. No alternative threshold or method ensemble.

## Selection, seals and one paired TEST

Seal all 4,864 TRAIN/VALIDATION contexts and both manifests before any source
outcome. Independently audit each source phase. Seal all VALIDATION teacher
choices before its independent values. Fit both learners only after the three
verified inputs are sealed; VALIDATION outcome-informed checkpoint selection is
explicit and is not represented as an outcome-independent final test.

Each method independently selects the trained checkpoint with highest all-hand
VALIDATION gain among those with mean>=1 point, lower95>0 and at least32calls;
exact ties choose earlier epoch. No eligible checkpoint selects epoch0.
If BCE selects0, finish as futility after independent model audit and model seal,
with no TEST context, predictions or outcomes. MSE success cannot rescue BCE.
If BCE is nonzero, its MSE comparator may be zero. The model seal binds both
choices, all fit artifacts and independent model audit. Runtime checks reject
premature TEST artifacts before/after that model audit.

Then seal all1,536 TEST contexts and every prediction from BOTH fixed methods
before any TEST world. Bind their calls to one joint decision manifest, globally
sealed before all TEST evaluation draws. Source auditing checks both decisions
against these artifacts without inference; final model analysis independently
recomputes predictions using NumPy float64 and confirms exact call signs.
No TEST planning worlds, teacher choice, second threshold, selection or refit.

For hand i, value g_i is the mean of8 fresh paired world gains. Compute BCE
contribution c_bce_i*g_i, MSE contribution c_mse_i*g_i, and paired difference
(c_bce_i-c_mse_i)*g_i. ALL1,536 hands remain in the denominator, including no-call
hands. Summaries of never-call and always-call are descriptive only.

For VALIDATION and TEST intervals use10,000 bootstrap replicates, NumPy PCG64(917),
replicate first then seat0..5, uniformly sampling each seat's original-hand indices
with replacement at its original count and placing draws in original seat columns.
Use linear .025/.975 quantiles. TEST absolute and paired metrics share the same
resample matrix. The vectorized implementation must match a scalar reference and
known nondegenerate synthetic fixtures. No world-level bootstrap or cherry-picking.

TEST success requires jointly **BCE mean>=1, BCE lower95>0, and paired(BCE−MSE)
lower95>0**. Both absolute usefulness and incremental loss-recipe benefit must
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
11. Seal both selected models; finish if BCE is futile.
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
