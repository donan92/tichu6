# Conditional planning for pre-exchange Small

Status: prospective; no study contexts, planning or evaluation outcomes exist.
Commit the exact independently reviewed protocol and approve the complete
runtime before one invocation. Earlier studies remain closed and immutable.

## Question and limits

Can a fixed-budget simulator policy choose profitable pre-exchange Small
declarations without learning a cross-hand value function? This replaces the
failed fitted predictor with per-observation conditional rollouts. It tests a
potential source of teacher decisions, not whether distillation will succeed.
Both decision procedure and sampling precision differ from the earlier learner;
success would not establish the cause of that learner's generalization failure.

The approach draws on single-agent blueprint search in
[SPARTA (Lerer et al., AAAI 2020)](https://aima.eecs.berkeley.edu/~russell/classes/cs294/f21/papers/Lerer-Hu-Foerster-Brown-AAAI20-Hanabi-search.pdf)
and actual imperfect-information policy rollouts in
[Furtak and Buro (2013)](https://skatgame.net/mburo/ps/recmc13.pdf).
This is a narrow one-decision experiment, not either complete algorithm or a
transfer of their performance guarantees to six-player Tichu. Subsequent moves
use the native player's own hand, private exchange receipt and public state;
no perfect-information action optimizer is introduced.

This is one exploratory screen chosen after multiple prior negative studies.
Its interval does not control program-wide multiple-testing error. No result
authorizes deployment, proves human-team/full-match/multiple-caller strength,
or establishes Cloudflare serving latency. No neural model, optimizer update,
TRAIN/VALIDATION split, calibration or threshold search occurs in this screen.

## Fixed source and fresh population

Use copied, byte-identical main `a187b82269db36d4d833b83891cceb740fd55ccc`:
`src/game.js` SHA-256
`7b303dfbdce45a56283b8ff74a880958f81ee6b84b4575c6ecf0ae5c5d588687`,
its `bot-structure.js`, `messages.js` and minimal ESM package manifest.
Bind these files, the new runtime, reviews and Python dependency manifests.
Do not import mutable application work or old experimental runtime at execution.
Use corrected fifth/sixth scoring and unchanged `structure-gentle-v1` play.

Fresh namespace: `six-t-conditional-planning-2026-11-28-v1`.
Manual fixture namespace: `manual-synthetic-conditional-planning`.
Use **768 own-hand contexts**, index 0..767; focal seat is index modulo six,
so each seat has 128 contexts. Fix **64 planning worlds** and **8 evaluation
worlds** per context. Totals: 49,152 planning + 6,144 evaluation worlds,
55,296 worlds and 110,592 complete paired branch rounds. The statistical
sample size is 768 original hands, never the number of worlds or branches.
The allocation favors fresh-hand coverage while increasing planning samples
above the old eight-world labels. It is fixed before any new source draw.

Canonical physical deck order: copy 0 then 1, suits 0..3 and ranks 2..14,
then Mahjong, Dog, Phoenix, Dragon. SHA-256 counter streams concatenate UTF-8
string parts with NUL separators and a decimal counter starting at zero; consume
eight big-endian uint32 words per digest. Fisher-Yates rejects words at or above
`floor(2^32 / bound) * bound` before taking modulo.

Context stream parts: `[namespace, "context", String(index)]`. Shuffle 108
cards; first 18 are the focal hand and first ten are remembered initial cards.
Store each as an ASCII-sorted physical-ID set. The only observation is exactly
`{ownIds, firstTenIds, focalSeat}`. Context index, namespaces, seeds, other hands
and future outcomes are provenance, not policy inputs.

An overlap key hashes the JSON array of 56 face counts: suit-major ranks 2..14
then four specials, ignoring physical copy, seat and first-ten membership.
A duplicate anywhere among the 768 contexts fails without replacement.
Seal all contexts, their hashes and a common manifest before any world outcome.
Both phases must use exactly these same contexts, not independently drawn hands.

Define observation hash with recursively sorted object keys, JSON primitives,
array order retained and no whitespace. Planning hidden stream parts are
`[namespace, "plan", observationHash, String(worldIndex)]`, indices 0..63.
Evaluation hidden streams are
`[namespace, "evaluation", String(contextIndex), String(worldIndex)]`, 0..7.
The planner's simulated worlds therefore depend on its observation, not a hidden
evaluation identifier. Remove the known 18, shuffle the canonical remaining 90,
fill other seats' 18-card blocks in seat order; the focal block is sorted first
ten followed by sorted remaining eight. A whole-deck duplicate between planning
and evaluation for the same context is a fatal integrity error, not resampled.

All six native Large responses decline independently of cards. Therefore no
informative Large-call history needs conditioning at this specific pre-exchange
point. This is not a posterior conditioned on exchange or observed passes.

## Policy, outcomes and separation

For every world start a fresh zero-score round. Apply six Large declines once;
assert exchange phase, all calls zero, no exchanges or plays, 18 cards per seat.
Clone this common prefix for two complete paths: `decline` (native exchange and
play) and `pre` (focal Small, then native exchange and play). No other caller.
Even world indices run decline then pre; odd indices reverse the order.
Bound each branch at 2,000 accepted actions, excluding the common six declines.
Never use truncated rounds, oracle plays or selected successful tails as labels.

Paired gain is the integer difference of actual focal-team final points,
`score_pre - score_decline`, including caller-only success, triple victory and
corrected fifth/sixth transfers. Independently replay all branches and compute
settlement from card points, finishing order and declarations.

Generate every planning world, audit it once, then construct each decision from
exactly 64 verified gains: **declare iff their integer sum is strictly positive**.
Zero declines. No confidence threshold, adaptive sample count, hand filters,
alternate budget, model fit or baseline selection. Independently reconstruct
the sum and exact boolean when verifying the decision artifacts.

Seal all 768 observation-bound decisions, the verified planning inputs and one
global decision manifest before any evaluation-world generation. Evaluation
generation must require this immutable seal. Its outcomes never enter planning
or change a decision. Use eight new paired worlds even for a declined hand;
the selected policy's per-context gain is its boolean times the mean of those
eight paired gains. Every context, including zero-gain declines, remains in the
denominator. No outcome-driven early stop or zero-call sample replacement.

## One analysis and interpretation

Primary statistic: the mean selected-policy gain over all 768 contexts against
never declaring. Report call count/rate, mean and 95% percentile interval.
Use whole-context stratified bootstrap, 128 rows per seat, 10,000 replicates,
NumPy PCG64(917). For each replicate visit seats 0..5, draw 128 integer indices
with replacement within that seat, concatenate in seat order and average.
Quantiles use NumPy's linear method at .025 and .975. No world-level bootstrap.

The exploratory practical gate is **mean at least +1 actual team point and
lower 95% bound strictly above zero**, plus complete integrity. Report the
always-declare mean on the same evaluation worlds descriptively; it cannot
replace the registered policy. Never-declare is identically zero. No further
subgroup, checkpoint, threshold, seed or budget comparisons. Report planning
value only as an in-planning diagnostic, explicitly not performance evidence.

A failure closes this population. A pass supports a separately reviewed future
teacher/distillation question only, not automatic fitting on these evaluation
hands. Keep this screen exploratory in cumulative reporting, including earlier
failures. There is no approved neural performance gain in advance of evidence.

## Runtime, evidence and budgets

Use a new private sibling `adaptive-2026-11-26/conditional-planning`.
Stages: context seal; planning generation; independent planning replay/audit;
decision construction and independent verification/seal; evaluation generation;
independent evaluation replay/audit; one statistics/verification stage.
The parent must wait for each child exit zero as well as its successful receipts.
Freeze runtime, tests, reviews and outputs once the one exclusive invocation
starts. No resume, second invocation, repaired-runtime retry or second audit.

At most eight source actors. Total invocation cap **six hours**, generation
**90 cumulative minutes**, all replay/audit/statistics **four cumulative hours**,
decision/control stage **30 minutes**. Deadline counters never reset at phase
changes. Every action and evidence publication checks inherited absolute and
monotonic limits. The parent terminates child process groups on error or timeout.
All work ends before **November 29 2026 16:47 KST**, epoch 1795938420.
Require six full hours remaining and 10 GiB free disk before launch. No MPS or
GPU preflight is required because no fitting occurs.

Nonborrowable eight-GiB artifact envelope: six GiB source/control including a
256-MiB control reservation; two GiB audit/statistics including 256 MiB control.
Each world is at most one MiB, with at most eight in-flight reservations against
published bytes. Logs are at most eight MiB each in their owning pool; reserve
16 KiB for failure records. Enforce size before writing and account partial
files; never truncate evidence to fit. Descriptor-bound bounded reads must
retain each file's initial cap and hash during final rereads. Reject symlinks,
traversal, changed evidence, missing/duplicate/swapped receipts and oversized
manifests before dependent stages. Persist attempted/invoked/completed counters
separately and durable prefix/branch/world receipts for independent replays.

Before actual data, independently review the exact protocol, source, coordinator,
auditor/decision path and statistics. The whole-runtime approval must cover all
executed modules, tests, component reviews, engine files and Python manifests.
Manual/disjoint synthetic tests cover shared context identity, independent phase
streams, observation-only planning seeds, zero tie, swapped world/decision IDs,
seal-before-evaluation, realistic large-manifest reread/completion, corrected
scoring and 108-card/200-point conservation, cumulative deadlines, one-invocation
and byte controls. Engineering tests are not playing-strength evidence.

No application, live room, release version or deployed bot changes in this study.
