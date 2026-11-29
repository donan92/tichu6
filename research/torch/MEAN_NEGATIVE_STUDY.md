# Exact mean-negative imitation comparison

Reviewed November 26, 2026. This protocol follows the completed
[hard-negative comparison](HARD_NEGATIVE_STUDY.md). Consult
[STATUS](../../docs/STATUS.md) for execution paths and outcomes. The next test
changes how an existing imitation objective is estimated; it does not introduce
a new teacher, reward, temperature or strategy rule.

## Evidence and hypothesis

The hard-negative candidate reduced development game score by 19.01 points
versus the random-negative control (95% interval −32.43 to −5.68), and by 14.87
versus its initializer (−28.56 to −0.26). Team-first-out fell by approximately
3.1 and 3.7 percentage points on the two seeds, exceeding the existing guard.
The candidate was rejected; its lower training objective was not a playing
improvement.

On the same 871 heldout groups, hard-negative training lowered its own
max-alternative hinge from approximately 0.0800/0.0814 to 0.0686/0.0680. However,
mean pairwise teacher agreement declined from 84.61%/83.81% to 83.69%/81.99%,
and the expected uniform-negative hinge increased from 0.03756/0.03872 to
0.04665/0.04807. Top-choice agreement changed from 64.64%/64.06% to
64.98%/62.46%, with no consistent improvement. These diagnostics support a
tradeoff: optimizing the worst alternative damaged other teacher rankings.
They do not establish that every model score collapsed or that every teacher
disagreement was strategically wrong.

The previous implementation already forwards all legal feature rows in both
arms. Using the mean over all alternatives can therefore remove the randomness
of choosing one training alternative without requiring additional model forward
passes. This is the next hypothesis, rather than retaining the failed maximum
objective or introducing an arbitrary softmax temperature. A separate
training-only gradient audit may quantify the current variance, but no measured
variance reduction should be presented as a guaranteed gain in playing strength.

## Matched estimator change

For a decision with teacher option `t` and `n` unique options, define
`h(j) = relu(0.1 - Q(t) + Q(j))` for every non-teacher option `j`.

- Random-negative control: draw one `J` uniformly from the `n - 1` alternatives
  and use `h(J)`.
- Mean-negative candidate: use `sum(h(j), j != t) / (n - 1)`.

Thus `E[h(J) | decision, model]` equals the candidate loss. The same identity
holds for the implemented subgradients. This changes the estimator of the
existing objective, not its expected target. It eliminates the conditional
negative-selection variance for a fixed decision and model. Variation from
sampling source decisions, optimizer dynamics and model generalization remains.

Average those losses **per sampled decision group**. Do not average every
candidate across the whole batch: that would overweight groups with more legal
options. Exclude teacher and padding rows from both the sum and denominator.
The hard maximum is not a third arm and is not reused as a training term.

## Preregistered data and fitting

- Generate **4,096 fresh teacher-imitation groups**, retaining at most four
  decisions per source round, with the existing seven declaration contexts.
  Keep heuristic continuation, the representative legal-action set, canonical
  Phoenix mapping and ancillary Dog/Mahjong execution unchanged.
- Keep all unique 221-value option rows at model float32 precision, treating
  signed zero as equal, preserving first occurrence order and remapping the
  teacher index. Skip groups with fewer than two unique options and record
  duplicate/skip counts. The fitter rejects noncanonical duplicates.
- Store only acting-hand/public rows, teacher index, source-round identifier,
  seat and scenario. Do not introduce hidden opponent hands or terminal outcome
  labels. These are fixed teacher states, not learner-generated states.
- Use one fresh approximately 80/20 source-round split for both arms. Verify
  identical dataset bytes, teacher labels, source fingerprints and split hashes,
  with all seven declaration contexts represented in training.
- Restore the same two immutable warm initializers, seeds **84211 and 52793**,
  including their Adam states. Keep the small architecture, learning rate
  0.0003, margin 0.1, **128 updates, batch 256** and MPS device unchanged.
- Both arms forward all option rows and consume identical sampled-group indices
  and uniform-negative draws. The mean arm consumes but does not use the latter
  draw in its loss. Require identical shared sampling hashes. Record the
  aggregation mode accurately: the mean arm uses the entire eligible set, not
  one purportedly selected random negative. Its negative-schedule sentinel `-1`
  means all eligible alternatives; it is metadata only and must never index a
  model row. Dataset, teacher labels and group IDs bind the eligible set.
- Use no counterfactual return regression, hard-negative term, extra anchor
  penalty, score regularizer or new coefficient. The 32,000 frozen strategy
  anchors are diagnostics only, as in the preceding imitation study.
- Bind source code, dataset, initial artifacts, objective mode, sampler/split,
  runtime and deadline in immutable manifests and resumable checkpoints. Resume
  restores optimizer and random-generator states and rejects changed contracts.
  Do not modify or restart completed experiments.

This comparison isolates mean versus random estimation within the new matched
experiment. Its results cannot be attributed to that factor by directly
comparing absolute scores with previously inspected experiments using different
datasets or evaluation decks. Suit-permutation augmentation remains a separate
possible future hypothesis and is not implemented in this study.

## Diagnostics and actual games

The built-in reports retain common train/heldout top-1 and strict-top-1 teacher
agreement, max-negative hinge and teacher margin, plus frozen-anchor agreement.
Before concluding, separately audit the same heldout groups for expected
uniform-negative hinge, mean pairwise agreement, candidate-count strata and
immediate-finish choices. Preserve aggregate diagnostics alongside the study.
Do not select a favorable intermediate checkpoint after inspecting these data.

Playing performance remains primary. Evaluate initial, random-negative and
mean-negative models on **256 fresh mirrored deck pairs per initial-model seed**,
with matching decks, seats, declaration contexts and opponents within a seed,
and independent deck namespaces between seeds. Evaluation never updates weights.
Retain every existing gate:

- Candidate versus initializer: mean score improvement at least 5, positive
  paired 95% lower bound, and nonnegative change on each seed.
- Candidate versus random-negative control: positive paired 95% lower bound.
- Per seed, partner-overcall and missed-immediate-finish rates may increase by
  at most 0.02; team-first-out may decline by at most 0.02.

The behavioral thresholds are pragmatic guards. An available finish is not
always strategically mandatory when a teammate has an unresolved Tichu call;
do not add a forced-finish rule. Only a qualifying, unchanged candidate proceeds
to **1,000 fresh mirrored confirmation pairs per seed** under the same gates.
This confirms new decks for the same two trained models, not another training
seed. Failed selection requires a retrospective, not extending an opened
evaluation. No study automatically deploys a model or demonstrates strength
beyond the heuristic teacher.

## Engineering and scope

Test equality between the exact mean loss/gradient and enumeration of all
uniform alternatives, variable-size group weighting, teacher/padding exclusion,
two-option equivalence, finite gradients, duplicate canonicalization and bounds.
Verify matched group/draw schedules, explicit mean aggregation metadata,
optimizer/RNG resume and read-only completed resume. Run a small actual MPS study
before the full launch. Engineering success is not evidence of playing strength.

The model still learns play/pass only. Declaration, exchange and collection
remain heuristic. Teacher-only state coverage, representative action enumeration
and the current feature representation remain limitations; this is not DAgger
or a claim that imitation can discover a policy better than its teacher. Human
records, old final evaluation sets and production changes are outside scope.

Use fresh source, dataset, evaluation and output namespaces. New generation and
gradient updates stop at the unchanged deadline,
**November 26, 2026 13:46:24 KST**; prepared evaluations may finish afterward.

## Execution and validation

Launched November26 at03:59 KST under
`.research-private/mean-negative-2026-11-26/`: `launcher.json`, frozen `source`,
output `study`, pointer `study/study.json`. Supervisor97417/caffeinate97418,
initial generator97435. Use current pointer ownership/phase when monitoring.
All28 launcher hashes matched after launch. Stable dependencies come from the
prior frozen study; only the reviewed fitter/driver and protocol changed.

Two independent reviews verified per-group weighting, exact expected loss and
gradient, teacher/padding exclusion, metadata semantics and unchanged gates.
77 Python tests,188 JS+72 UI tests, Ruff, syntax, check/build and formatting pass.
Old random/hard8-update CPU runs matched frozen weights, both schedule hashes and
diagnostics bitwise. Actual MPS smoke completed four4-update fits and84 games,
with common88 training/24 heldout groups and matching group/draw schedules.
An8-update mean MPS run stopped after3 and resumed to the exact uninterrupted
parameters and schedules. These are integrity checks, not performance evidence.

A training-only gradient audit on16 fixed256-group batches and eight independent
negative draws found mean squared gradient deviation divided by squared
mean-gradient norm0.1918/0.1301 for the two initializers. Average cosine was
0.9284/0.9480. The private source is the preceding study's
`mean-negative-gradient-audit.json`. It establishes a removable conditional
sampling component, not that the complete optimizer or resulting policy improves.

Suit-permutation augmentation was audited separately and is not included.
Preserving physical card order gave exact mapped features/actions in the sample,
but canonical hand re-sorting changed representative sets16.81% and teacher
choices7.79%. Its teacher-label assumptions require a separate protocol. Likewise,
older counterfactual fitting curves do not establish the appropriate duration
for this new imitation objective; evaluate its own training/heldout trajectories
before any future, separately preregistered duration comparison.

## Completed development outcome

The study completed all four128-update fits and3,072 development games. It did
not qualify: candidate versus initializer was+11.93 points (paired95% interval
−1.49..25.83), and versus the random-negative control+1.56 (−9.30..12.50).
Per-seed missed-immediate-finish rates increased2.21 and2.05 percentage points,
both above the existing two-point guard. No confirmation or deployment followed.
Independent review reproduced source/data/weight/checkpoint/manifest hashes,
sampling alignment, aggregation metadata and the selection result.

The fresh dataset contains4,096 groups from1,025 source rounds:3,287 training
and809 heldout groups, with1,083 duplicate rows collapsed and no singleton skip.
On the common heldout, random→mean top-choice agreement was65.51→66.01% and
65.51→65.39%; pairwise agreement85.15→85.37% and85.00→84.89%. Neither metric
shows a consistent advantage. Reducing conditional gradient noise did not
establish stronger play.

The random control's training objective continued improving from64 to128 steps,
while heldout expected hinge slightly worsened in both seeds
(0.03578→0.03620 and0.03721→0.03783). This is a generalization warning, not proof
of classic overfitting or a justified choice of an earlier checkpoint. More
duration is therefore not assumed to fix the result. Teacher-heldout finish
choices improved despite worsening finish behavior in actual games; this
motivated a separate trajectory/hand-structure audit rather than another blind
update increase. See [the structural-feature protocol](STRUCTURE_FEATURE_STUDY.md).

Preserve the completed output and its common-imitation-diagnostic.json. The
learner-state audit is separate exploratory evidence, not additional samples
added to this evaluation or a revision of this study's decision rule.
