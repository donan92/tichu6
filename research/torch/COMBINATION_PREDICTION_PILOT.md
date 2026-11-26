# Observable-memory combination prediction pilot

Registered November 27, 2026 before fresh data or fitting. This is a separate
supervised information test, not an extension of the failed legal-support screen
or evidence that uncertainty caused earlier policy failures. All closed studies,
their gates, weights and data remain unchanged. No production model is changed.

## Question and fixed target

Does full observable memory improve prediction of another seat's currently
available beating combinations, beyond the existing aggregate query features?
The label is exactly
`Number(legalPlays(targetCurrentHand, query.play, null).length > 0)` under the
frozen corrected-scoring engine SHA-256
`47789f76bb488a6c0a25ef9ffeff8d381cc62ac6db0581b065f7a3b2ab4561b9`.
This includes beating bombs. It is availability under the frozen representative
generator, not exhaustive enumeration of physical subsets, immediate legality
under turn/wish restrictions, or the probability that the player will respond.
There is no secondary finishing-response learning objective.

Queries are the acting player's current non-Dog, non-pass options from the frozen
`optionsFor`/`incumbentDecision` path. Preserve each option's effective kind, size,
power, bomb tier and Phoenix interpretation; never reclassify a single Phoenix
against an empty table. Canonicalize by sorted rank/suit/special face multiset plus
those effective shape fields, excluding physical-copy IDs. Keep the first option
for each canonical key, sort keys by deterministic ASCII/UTF-16 order and select
up to two uniformly without replacement with a separate query RNG. Selection may
use only the observer capsule and independent random words, never hidden hands,
labels, terminal outcomes or disagreement. Ordinary passes are history, not
negative labels.

The five output positions are relative seats +1 through +5. Training loss and
primary evaluation include only seats whose public current count is positive.
Finished-seat labels must be zero and are reported separately. A small hand is
not automatically negative: a smaller bomb can beat a larger normal combination.
Freeze/hash public features and selected queries before a detached labeler reads
the six synthetic current hands. Keep those private witnesses in a separate audit
sidecar; they never enter the training/evaluation input file or query selector.

## Fresh groups and source distribution

Generate **6,144 distinct single-round underlying deals**, one complete source
execution each, with no mirrors, alternate policy replays or terminal branches:

- TRAIN: global group indices 0–4095 (4,096 groups).
- Validation: indices 4096–5119 (1,024 groups).
- Sealed test: indices 5120–6143 (1,024 groups).

Numeric source seed is `2711000 + groupIndex`. Namespace is
`six-t-combination-full-2026-11-27-v1:<train|validation|test>`; independent deck,
reservoir and query streams use separate suffixes. Partition the whole underlying
deal before deriving any seats, snapshots, queries or labels. IDs, partitions,
source-policy identity and seeds are metadata only, never predictor inputs.
Check complete, unique coverage and partition disjointness before evaluation.

Group index modulo three selects **native, initial84211, initial52793**, in that
order. Apply that policy to all six seats during play. Both initial policies are
the unchanged complete 223-feature initializers from the audited capture-input
pilot; do not substitute its fitted endpoints. Other phases use frozen native
`botAction`, with the existing seven `callScenario(seed, seed % 2)` contexts and
`scenarioDeclaration` override. Forced calls are interventions, not natural
signals of strong hands. This is a fixed synthetic policy distribution, not a
model of humans or a mixed-policy match evaluation.

Start a reviewed full observer collector for every seat before the first Large
decision. At each play state with at least one public canonical query, sample
uniformly into a reservoir of at most four decisions. Eligibility is based on
public query existence even if the next source action is a declaration. After
the round ends, choose up to two queries per retained decision, then attach
labels. Future events may not change an immutable at-time capsule. A sparse or
empty group stays sparse/empty; no replacement deals. Maximum full label count
is 6,144 × 4 × 2 × 5 = **245,760** before the public nonempty-seat mask.
Cap each source at 2,000 accepted actions; exceeding it is an error, not a
discarded hard example. Four deterministic shards `groupIndex % 4` may run in
parallel; store whole groups durably and merge in global index order.

## Matched predictors and input boundary

Both arms use the exact frozen **229 query features**: original223 including
aggregate last128 history plus six public relative captured-point values.
There is no data-fitted normalization. Both have the same parameter layout:

- Static branch: Linear229→128, ReLU, Linear128→64, ReLU.
- Memory branch: one GRU, input180, hidden64, no dropout, full sequence.
- Fusion: concatenate static64 and memory64, Linear128→64, ReLU, Linear64→5.

The memory columns of the fusion layer start at zero, so both arms have exactly
the same initial logits. The **memory** arm receives chronological public-event
tokens followed by four own exchange tokens. The **control** arm forces its
memory contribution to zero and must not read tokens, lengths, padding, position
or exchange-existence signals. No dropout or arm-dependent randomness is added.
Preserve the two arms' identical initial state for each seed **184211, 152793**.
These are four fresh predictor fits; all game policies remain frozen.

`combination-prediction/token-schema.json` fixes all 180 coordinates, vocabulary,
normalizations and relative-seat conventions and is hash-bound before dispatch.
They include event type/actor, public and legitimately remembered own targets,
card-face counts, effective combination/wishes, and the then-public turn, last,
counts, calls, played/passed/finish, captured totals, readiness, phase and scores.
Own exchange tokens contain only type/from/to/card face. The sequence is the
entire observed prefix plus four memory tokens, at most **2,004**, with no
truncation. “Full memory” means this fixed token package; it does not include
every possible private recollection, such as own initial-ten membership.
Physical-copy IDs, hidden teammate/opponent hands, unseen exchange
choices/first-ten cards, source identity and future events are excluded. The
strict dataset schema accepts only group/decision/query metadata, public row,
tokens, labels and public target mask. Metadata never enters a tensor feature.

## Fixed fitting and sealed evaluation

For each seed fit control then memory, sequentially on actual MPS. Use float32,
AdamW learning rate **0.0003**, weight decay **0.0001**, gradient norm clip **1**,
batch **128**, exactly **2,048 updates**, and no schedule, calibration fitting,
early stopping or checkpoint selection. Sample uniformly from eligible TRAIN
groups, then uniformly from that group's eligible decisions, then uniformly from
its queries. Average unweighted BCE across nonempty target seats and then batch
examples. The same seed-917 sampling stream and exact sampled-index schedule are
shared across arms and predictor seeds; save/compare its hash. This matches the
group-weighted natural-prior objective. Fixed empty groups are coverage counts,
not artificial zero-loss examples.

Checkpoint every 128 updates for provenance and failure diagnosis. A partial fit
is incomplete, not an endpoint; do not automatically resume or extend it. Freeze
all four final weight hashes and training reports before opening validation/test
labels for audits or prediction metrics. Generation may write sealed test labels
and perform schema checks, but neither fitter nor pre-endpoint analysis may read
test examples, labels, sidecars, prevalence, predictions or losses. Fitting accepts
only the TRAIN file. Validation is post-endpoint diagnostics, never selection.

The fixed constant comparator is the TRAIN label mean under exactly the same
group → decision → query → active-target averaging, not a pooled label mean.
For each endpoint on each test group, average squared probability error across
active targets per query, queries per decision, then decisions per group. Missing
groups have no metric denominator and remain in the coverage report. Require at
least **900 nonempty test groups**; failure closes the pilot without resampling.

Compute memory-minus-control and memory-minus-constant Brier differences per
group for each initialization. Average the two seed differences within each
group, then use **2,000 bootstrap draws, RNG seed917**, resampling whole test
groups with the same indices across seeds and arms. Do not ensemble probabilities
or pretend the shared test set becomes 2,048 independent groups. A passing
information gate requires, for **both** comparisons, pooled upper95% bound below
zero and strictly negative mean for each seed, plus full integrity and coverage.
Uncertainty is conditional on this dataset and these two predictor initializers.

Report raw endpoint Brier, log loss (probabilities clipped to1e-6 for logs only),
ten equal-width reliability bins, TRAIN constant, coverage and positive counts.
Prespecified diagnostic strata are teammate/opponent, lead/response, finished
seats, and **one other nonempty seat / at least two other nonempty seats**, using
only public counts. The last division is not a claim of legal-world diversity or
posterior uncertainty. These diagnostics cannot rescue a failed primary gate.
Lower Brier does not prove absolute calibration, stronger leads, team score or
match wins. A pass permits only a separately reviewed fresh policy-integration
proposal; a failure ends this pilot without another test peek or more epochs.

## Engineering, resources and limits

Before real data, independently review code and test effective Phoenix queries,
bomb response labels, empty/finished hands, canonical-copy weighting, public-only
selection and hidden-data noninterference, control length/padding isolation,
group splits/sampling/metric weights, initial-arm equality and finite actual-MPS
updates. Bound streams, payloads, datasets and actor groups; abort on malformed
records, unexpected errors or changed immutable files. Do not hide failures as
negative labels or missing groups. Save failed/partial artifacts without reuse.

A separately namespaced **smoke** uses 32 TRAIN,8 validation,8 test groups
(global indices0–47 and the same numeric-seed rule), with
`six-t-combination-smoke-2026-11-27-v1:<partition>`, four fixed **16-update,
batch16** MPS fits, and post-endpoint predictions. Its 48 complete source
executions are additional engineering work, never test evidence for the full
pilot or a setting-selection signal. Cap smoke at20 minutes; independently audit
its sources, labels, boundaries, fits and aggregation before full launch.

Cap the entire full invocation—source generation, four matched fits and sealed
evaluation—at **four hours**, also bounded by the program's November29 16:47 KST
deadline, epoch **1795938420**. Check before dispatch and within all source,
training and evaluation loops. If all matched endpoints cannot finish, preserve
incomplete status and keep test sealed. No time extension or unequal-arm result.
Use four Node source workers, CPU inference for frozen policies, and one MPS fit
at a time. Measure throughput/memory; do not fill RAM or repeat work for appearance.
No paid services or new dependencies are required.

Freeze this committed protocol, exact task list, token schema, initializers,
source/adapters, tests/reviews and runtime metadata before dispatch. Bind generated
datasets/sidecars and all endpoints. Independently audit the fixed full result
before deciding next work. All research outputs stay private and isolated from
production; the three-day deadline and requested two-hour reports remain.
