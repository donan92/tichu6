# Full-option teacher-imitation comparison

Reviewed November 26, 2026. This protocol follows the completed
[data-diversity comparison](DATA_SCALE_STUDY.md). Consult
[STATUS](../../docs/STATUS.md) for execution paths and results. This study tests
whether the small model can reproduce a fixed heuristic's choices more reliably;
it does not assume that the heuristic is optimal or that imitation alone can
surpass it.

## Evidence and hypothesis

The larger-data candidate improved game score by 20.63 points versus its
initializer (95% interval 8.93 to 32.52), but only 0.20 versus its matched
small-data control (−10.04 to 10.61). All behavioral guards passed; the candidate
was not selected. The larger pool actually increased unique sampled rows from
3,288 to about 12,020, yet common-heldout ordering did not improve consistently
across both model seeds. Another blind increase in data or updates is not the
next intervention.

The existing preservation loss compares the teacher's action to one alternative,
whereas the deployed network selects the highest score across the complete
enumerated legal set. A read-only audit reconstructed 528 decisions from 132
training-only source rounds in the completed study. After exact feature-row
deduplication, 527 groups remained. Initial-model agreement with the teacher's
top choice was 62.62% and 60.72%. Among the 135 groups with more than eight unique
candidates, agreement was only 38.52% and 35.56%. These measurements are distinct
from approximately 83% agreement on the frozen pairwise anchors.

Across the six inspected initial/control/larger-data models, a uniformly sampled
alternative could produce zero hinge loss while another, distinguishable action
already outranked the teacher. The expected incidence was 4.8–6.2% of all usable
states and 6.4–13.4% among groups with more than eight unique candidates. This identifies
a concrete gap between a randomly sampled training comparison and the actual
argmax decision. It does not establish that every disagreement with the teacher
is strategically wrong. The private aggregate record is
`.research-private/data-scale-2026-11-26/study/training-fullset-unique-diagnostic.json`.

The hypothesis is that explicitly training against the highest-scored alternative
improves teacher-choice reproduction and downstream play more effectively than a
single uniformly chosen alternative. Both arms use pure imitation so the
comparison introduces neither a new return-loss coefficient nor a changed
mixture of old anchors and new examples.

## Preregistered data and objectives

- Generate **4,096 fresh full-option decision groups**, retaining at most four
  decisions per source round, using the existing seven declaration contexts and
  deterministic heuristic continuation. Do not reuse inspected evaluation games
  or the audit states as the new training dataset.
- Record only the acting hand/public feature rows, canonical teacher index,
  source-round identifier, seat and scenario. No terminal counterfactual returns
  or hidden opponent hands enter this dataset. Preserve the existing feature
  schema, Dog recipient/Mahjong wish adapter, Phoenix canonicalization and
  representative legal-action enumeration.
- Deduplicate **all identical 221-value feature rows at model float32 precision**
  in each group, treating signed zero as equal, preserving first occurrence order
  and remapping the teacher to its unique
  feature class. A double deck can produce physically distinct single cards with
  identical visible features. In the audit, 16 states had another row identical
  to the teacher and one had no distinguishable alternative. A positive hinge
  margin between identical rows is unlearnable. Apply the same deduplication in
  both arms; skip groups with fewer than two unique rows and record these counts.
  The fitter must reject duplicate rows rather than silently change the data.
- Partition whole source rounds by one fresh approximately 80/20 hash split.
  Both arms receive the same groups, teacher labels, split and source fingerprint.
  Verify all seven contexts in the training pool and report actual coverage.
- Control: uniformly choose one non-teacher row and minimize
  `relu(0.1 - Qteacher + Qrandom_other)`.
- Candidate: choose the highest-scored non-teacher row and minimize
  `relu(0.1 - Qteacher + max(Qother))`.
- Average either objective **per sampled decision group**, not per candidate.
  Both arms forward all unique legal rows. Exclude the teacher and padding from
  the alternative set; resolve equal-valued distinct alternatives deterministically.
  Use no counterfactual return regression, additional frozen-anchor term or new
  score regularizer in either arm.
- Keep the two immutable warm initializers (84211 and 52793), their Adam states,
  small-network architecture, learning rate 0.0003, **128 updates, batch 256** and
  MPS device fixed. Both arms generate the same sampled-group indices and uniform
  negative draws; the max-negative arm ignores the uniform choice when choosing
  its training negative. Compare those shared schedule hashes. Actual selected
  negative indices may differ and must be recorded separately.
- Bind dataset bytes, initial weights/Adam state, source code, runtime, objective,
  split, sampler and deadline in immutable manifests and resumable checkpoints.
  Refuse changed data or settings on resume. Preserve all completed experiments.

This is a new imitation protocol. Its absolute effects cannot be attributed to
the changed negative choice by comparison with older counterfactual experiments;
only the matched random-negative control supports that comparison. Computing all
rows in both arms matches inference exposure, but gradient activity deliberately
differs: a random alternative may already satisfy the margin while the hardest
alternative does not.

## Diagnostics and game evaluation

The built-in fit reports record teacher top-1/strict-top-1 agreement, max-negative
hinge and teacher margin on identical heldout groups, plus agreement on the
unchanged frozen anchors as a diagnostic only. Before drawing conclusions, run a
separate retrospective on those same heldout groups for mean pairwise agreement,
expected random-negative hinge, candidate-count strata and immediate-finish
choices; preserve its aggregate output alongside the study. Inspect common
training/heldout metrics without selecting a favorable intermediate checkpoint
after the fact. Teacher imitation accuracy alone cannot select a playing model.

Evaluate initial, random-negative and max-negative models on **256 fresh mirrored
deck pairs per initial-model seed**. Match decks, seats, declaration contexts and
opponents within each seed and use independent deck namespaces between seeds.
No evaluation performs gradient updates. Keep the existing selection gates:

- Candidate versus initializer: mean score improvement at least 5 with a
  positive paired 95% lower bound, and nonnegative change on each model seed.
- Candidate versus random-negative control: positive paired 95% lower bound.
- Per seed, partner-overcall and missed-immediate-finish rates may increase by at
  most 0.02; team-first-out may decline by at most 0.02.

The behavioral thresholds are pragmatic safeguards. A missed immediate finish
is not automatically a strategic mistake, particularly when a teammate has an
unresolved Tichu declaration. Do not add a forced-finish rule to this experiment.

Only a qualifying, unchanged candidate proceeds to **1,000 new mirrored
confirmation pairs per seed** under the same gates. This checks new decks for
the same two trained models, not a third independent training seed. Failed
selection requires another retrospective, not extension of an already inspected
evaluation. There is no automatic deployment or claim of strength beyond the
heuristic teacher.

## Engineering checks and limits

Test duplicate physical cards, teacher-index remapping, Phoenix/pass choices,
groups with no distinct negative, exact state/label/split agreement, nonfinite or
oversized inputs, masked padding, teacher exclusion, deterministic ties, finite
gradients and group-weighted loss. Verify identical group/uniform-draw schedules,
optimizer/RNG restoration and read-only completed resume. Run a small actual MPS
study before the full launch. Engineering checks do not establish playing skill.

This dataset contains teacher-generated states only. Sequential imitation can
encounter different states after the learner makes its own mistakes; the
distribution issue is explained by
[Ross, Gordon and Bagnell (2011)](https://proceedings.mlr.press/v15/ross11a.html).
This experiment does **not** implement DAgger, collect new learner-policy states
or use that paper's guarantees. The current representative action set is not an
exhaustive enumeration. Declaration, exchange and collection remain heuristic;
the learned decision remains play/pass, with the same ancillary execution gap
as earlier experiments.

Human records, old final evaluation sets and production code are outside this
study. Use fresh source, dataset, evaluation and output namespaces. New data
generation and gradient updates stop at the unchanged deadline,
**November 26, 2026 13:46:24 KST**; prepared evaluations may finish afterward.

## Execution and engineering validation

Launched November26 at02:54 KST under
`.research-private/hard-negative-2026-11-26/`: `launcher.json`, frozen `source`,
output `study`, pointer `study/study.json`. Supervisor73519/caffeinate73520,
initial generator73524. Read the pointer for current process ownership and phase.
All28 launcher source hashes matched. Stable engine/actor dependencies came from
the preceding frozen experiment; only the reviewed new imitation modules and
protocol were added. No running experiment or production source was replaced.

Two independent reviews found no remaining blocker. The actual MPS smoke
completed four4-update fits and84 evaluation games:112 distinct-option groups,
common104 training/8 heldout groups, identical group/uniform draw hashes and
different actual negative-selection hashes. An additional MPS run stopped after
three of eight updates, then resumed to exactly the uninterrupted parameters
(maximum difference0) and both schedule hashes.73 Python tests,188 JS+72 UI
tests, Ruff, syntax, npm check/build and formatting passed. These are engineering
results, not evidence of better imitation or game performance.

## Completed outcome — November26 03:50 KST

All3,072 development games completed and source, dataset, initializer, fitted
weights, checkpoints, manifests and common sampling schedules passed independent
verification. Hard-negative minus initializer was **−14.87** (95%−28.56..−0.26),
and minus random-negative control was **−19.01** (−32.43..−5.68). Team-first-out
declined by3.13/3.71 percentage points from initial, failing the behavioral guard
as well. Status is `needs_revision`; no confirmation or deployment occurred.

On the same871 heldout decision groups, random versus hard top-choice agreement
was64.64→64.98% for seed84211 and64.06→62.46% for seed52793. Average pairwise
agreement fell in both seeds:84.61→83.69% and83.81→81.99%. Worst-alternative
hinge decreased from0.0800/0.0814 to0.0686/0.0680, while expected random-alternative
hinge increased from0.0376/0.0387 to0.0467/0.0481. Optimizing the worst comparison
did not preserve the ordering of the remaining alternatives.

Hard-fit score spread was lower than the random control but still above initial
overall, so this is not a universal prediction-collapse finding. For102 heldout
groups with more than16 choices, hard pairwise agreement77.27/76.66% was below
control80.26/78.83%. The44 immediate-finish situations were slightly better under
hard training (39/38 chosen finishes versus38/37); that diagnostic does not
explain the overall game decline and must not override the score/first-out gate.

The next isolated comparison retains the safer random-negative control and uses
the exact per-state mean over all distinguishable alternatives. Its expected
objective equals uniform random-negative hinge; it removes only that conditional
sampling component rather than imposing the maximum-error objective. It still
needs actual game validation: [mean-negative protocol](MEAN_NEGATIVE_STUDY.md).
