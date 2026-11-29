# Warm start with teacher preservation — registered before fitting

The completed stronger-parent study rejected every from-scratch student. Preserve
that negative result. This experiment isolates two plausible improvements: start
from the strong weights rather than a random network, and penalize unnecessary
drift from its predictions. These are hypotheses, not established explanations of
the previous regression. Declaration calibration is a separate frozen study.

## Fixed input and learning arms

- Parent: seed 202611296 / epoch 4 / threshold 10, SHA256
  `4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`.
  Preserve its exact 401-feature normalization and 401→256→128→64→1 parameters.
  An initial export must reproduce all normalization/parameter numbers exactly.
- Reuse the sealed **32,768 TRAIN / 4,096 validation** stronger-parent synthetic
  rounds. These are training/validation data, not the failed match comparison or
  a final population. Verify every shard, role, namespace, parent hash and absence
  of train/validation deal overlap. No human records are added.
- Each arm starts from the same parent and fresh AdamW state: learning rate
  **0.00003**, weight decay **0.0001**, gradient clip **5**, batches **1,024**.
  Two seeds **202611303 / 202611304** control minibatch order; use the same order
  across arms for a given seed. Four epochs, snapshots **1 / 2 / 4**.
- Three fixed teacher weights **0 / 1 / 4**. Zero is a warm-start-only control.
  Loss is the existing paired outcome MSE plus 0.25 absolute MSE, added to the
  teacher-weight times that same masked objective against the **frozen parent's
  predictions**. Parent predictions are detached and cached; the teacher is
  never optimized. There is no hidden-card input, policy rule or forced action.
- Keep original natural declarations, compact parameters and inference advantage
  threshold **10** for all eighteen candidates. Do not transfer another study's
  declaration thresholds into this one. No extra threshold search.

## Validation and complete gameplay comparison

Retain all epochs and report ordinary validation loss, sampled-choice proxies,
teacher prediction drift in round points and sampled ranking agreement. None is
an adoption criterion. Verify Python/JavaScript parity for all eighteen snapshots
and the numerically identical initial model.

After the ongoing declaration comparison actually exits, evaluate all eighteen
candidates plus the retained parent, without partial selection, on fresh
`day-teacher-preservation-20261129-v1:<scenario>` deals:

- Team: 256 mirrored complete-match pairs per candidate.
- One candidate with incumbent teammates: 128 pairs.
- Two candidates with an incumbent teammate: 128 pairs.
- Forced Small and forced Large: 128 mirrored round pairs each, as diagnostics.

Total **19,456 full matches + 9,728 stress rounds**, **95 cells**. Whole-pair
descriptive 95% bootstrap intervals use 5,000 resamples and seed 731. Compare to
the unchanged parent and to the matched seed/epoch zero-anchor arm. Keep all
negative results. Better prediction agreement merely proves preservation, not
better decisions; improved team outcomes without mixed regression are required
before considering further independent development/final selection.

## Resource and release bounds

Use MPS for fitting when its measured kernel is faster, retaining reusable tensors
within the existing 4 GiB cache bound. Use one frozen runtime and at most one
16-actor full comparison pool. Fitting may overlap the independent CPU declaration
study, but its comparison must wait for that study's verified successful exit.
Bound the pipeline to three hours from launch,
and never cross the original training cutoff. An engineering smoke uses separate
small data and a distinct seed; it is not a quality candidate. Never weaken sample
counts or use final deals to rescue a regression. Production remains unchanged
until the original independent-confirmation and verified-release gates pass.

For this study, copy the exact core engine/features/chooser from the completed
parent-collection runtime, then add the new learner/orchestrator/analyzer once
before hashing. Data-to-inference source equality remains a strict gate. This
deliberately retains the pre-index engine for the controlled learning comparison;
the independently verified indexing optimization remains available to other
studies and the final shipping preflight. Do not mutate either active runtime.
