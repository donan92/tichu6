# Strong-parent continuation study — registered before data generation

The retained natural network (seed 202611296, epoch 4, threshold 10) has improved
development matches over the compact reference. Its training labels nevertheless
describe compact/incumbent continuations. This study tests whether fresh outcomes
from the stronger policy improve the next card chooser. It does not change calls,
exchanges, bomb/pass guards, observations, architecture or the game rules.

## Data and validity

- Pin the retained network SHA256
  `4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`,
  its existing compact parameters, and threshold 10 before collecting anything.
- 32,768 fresh TRAIN rounds, namespace `day-parent-TRAIN-20261129-v1`, and
  4,096 validation rounds, namespace `day-parent-validation-20261129-v1`.
- Preserve the original four policy mixtures: incumbent-only, parent-only,
  parent team against incumbents, and one parent with incumbent teammates.
  Rotate candidate sides/seats and simulate actual earlier rounds for score
  context. Natural Small/Large calls remain enabled for all policies.
- At most two reservoir choices per existing tactical stratum. Keep the original
  action first, explicitly include the compact fallback when different, then
  uniformly sample remaining distinct actions up to four. Continue every branch
  with the same policy mixture. The original branch must reproduce its original
  round's score exactly. No hindsight filtering of states or alternatives.
- The neural chooser is shared with execution, rather than approximated in the
  collector. Seal the parent file inside each output and verify its hash during
  replay and Python loading. Training and validation must have identical parent
  identity/threshold and disjoint game namespaces and deal hashes.
- Public/own-hand 401 features are unchanged. Hidden cards are used only by the
  simulator to produce counterfactual outcome labels. Older diagnostics, human
  records and final confirmation deals are not used.

## Fit and complete development comparison

Use the existing 401→256→128→64→1 tanh network, paired-MSE plus 0.25 absolute-MSE,
AdamW 0.0003 / 0.0001, gradient clip 5 and 1,024-group batches. Train from scratch
with new seeds **202611301/202611302**, at most four epochs; retain epochs
**1/2/4** and compare thresholds **10/20**. Normalization uses TRAIN only.
Keep the previous retained parent as an explicit comparison and fallback.

Evaluate all twelve snapshots/thresholds plus that reference on fresh namespace
`day-parent-development-20261129-v1:<scenario>`: 256 mirrored full-match pairs
for a full candidate team, 128 pairs each for one/two candidate teammates, and
128 mirrored round pairs each for legal forced Small/Large calls. Preserve all
65 cells. Whole-pair descriptive intervals are exploratory, not confirmation;
do not select from partial rankings or prediction loss. Compare directly with
the retained parent on paired deals, including mixed-team behavior.

## Resources and stopping

First measure actual-parent generation on a separate 512-game engineering
namespace, with 16 CPU actors only after the existing residual comparison ends.
This benchmark is not training data or strength evidence. Audit its exact replay
and use elapsed throughput to assess the six-hour data budget. Stop rather than
silently reduce registered counts if the dataset cannot finish in its bounded
window. Use an immutable runtime, successful process-exit receipts and exclusive
output directories. Do not duplicate active pools. MPS handles meaningful fit
batches; all PLAN memory/disk limits and the final three-hour reserve still apply.

The current residual comparison is independent and remains frozen. This study
does not pre-judge its results or activate a new production bot. Final selection,
actual Worker/application preflight and end-of-day deployment remain required.

## Engineering preflight (completed before full data generation)

The separate 512-game, 16-actor benchmark exited 0 in **46.235 seconds**
(11.07 games/s): 2,790 choice groups and 9,905 branches, peak process RSS
**1.70 GiB**. Its four independent actual-parent round replays and Python
own-hand/public-field audits passed. This projects roughly 49 minutes TRAIN plus
six minutes validation, excluding audits; it is an estimate, not a deadline
guarantee. The registered counts therefore fit the six-hour budget unchanged.
This engineering namespace is excluded from training and strength comparisons.

The extracted shared chooser also reproduced 152 actual actions from the frozen
previous implementation exactly, including enabled/disabled declaration cases.
Tests cover state-dependent continuation replay, compact fallback inclusion,
all four mixtures and real later-round contexts. Fast-history comparisons omit
only the explicitly pruned presentation archive; all other state, actions,
features and outcomes match. Sealed-parent tampering and subprocess failure stop
downstream stages. This validates collection mechanics, not a stronger student.
