# Strategy-anchor strength comparison

Reviewed November26,2026. This is the protocol for the isolated follow-up to the
completed [action-relative study](COUNTERFACTUAL_PLAN.md). Consult
[STATUS](../../docs/STATUS.md) for the actual running source and output paths.
Neither completed development study established a stronger playing model.

## Evidence and hypothesis

The action-relative candidate improved its paired score by7.54 points versus the
initializer, but its95%interval (-5.57..21.66) includes zero. Against the absolute
control it changed-2.45 (-16.01..10.81). It therefore failed selection.

Its heldout relative error decreased while non-tied action-order accuracy stayed
near52% and did not improve. Of4,096 comparison pairs,1,282 had equal rollout
returns; median absolute return difference was0.03 (30 game points). Merely
reducing prediction gaps can improve regression error without better choices.

A fixed eight-batch diagnostic on **training data only** found opposing value and
weighted strategy-anchor gradients. At the relative candidate, mean gradient
norms for value/anchor were0.02134/0.03853 and0.01610/0.03107 for the two initial
seeds; mean gradient cosines were-0.770/-0.811. Initializers had weaker opposition:
-0.459/-0.613. A separate diagnostic independently found the same direction.
These are sampled gradient measurements, not a causal explanation or confidence
interval for game performance.

The narrow hypothesis is that the existing coefficient0.25 constrains adaptation
more than intended. Reduce it fourfold while keeping a nonzero strategy anchor.
This is preferable as the immediate comparison to changing both the objective
and effective weighting of small versus large rollout gains.

## Matched protocol

- Both arms use the existing relative loss
  `((Qa - Qb) - (Ga - Gb))² / 4`, with true terminal team margins divided by1,000.
- Control anchor coefficient0.25; candidate0.0625. This coefficient is the only
  learning intervention. Retaining a nonzero anchor does **not** guarantee that
  initial strategy or team behavior is preserved.
- Create a fresh fixed synthetic dataset of4,096 action pairs using the unchanged
  generator. The same pre-action state branches to two legal choices and fixed
  heuristic continuation. At most four sampled decisions per source round;
  retain ties and negative differences. No human records or former final decks.
- Share the dataset and source-round80/20 partition between arms. All seven
  declaration contexts must be present in training; report each split's counts.
  The previously inspected dataset/heldout diagnostics are not reused as a fresh
  evaluation set.
- Use the same two immutable warm student initializers (84211 and52793), their
  Adam state,32,000 strategy anchors,128 updates, batch256, learning rate0.0003,
  and matched sample/anchor order. Verify schedule and artifact hashes.
- Evaluate initial/control/candidate on256 fresh mirrored deck pairs per seed,
  with the same mixed opponents, seats and declaration contexts within a seed.
  Different initial seeds get independent deck namespaces. Evaluation performs
  no gradient updates.
- Require candidate-versus-initial mean improvement≥5 with paired95%lower>0,
  candidate-versus-control95%lower>0, and nonnegative initializer improvement on
  both seeds. Per seed, partner-overcall and missed-immediate-finish rates may
  increase by at most0.02; team-first-out may decline by at most0.02. These are
  pragmatic behavioral limits, not statistical guarantees.
- A qualifier remains fixed for independent confirmation on1,000 new mirrored
  pairs per seed with the same score and behavior gates. This confirms new decks
  for the same two trained models, not a third training seed. Failure requires a
  new retrospective; there is no forced winner and no automatic deployment.

## Interpretation and operating limits

In the retrospective, compute train and heldout pair-order accuracy alongside
error, gradient diagnostics, anchor agreement and actual game score/behavior.
The fitter itself currently stores split MSEs; the additional diagnostics are
separate read-only analyses. Better fit alone cannot qualify
an arm. Do not tune further using confirmation or previously opened final data.
The models still learn play/pass; declarations, exchange and collection choices
use existing heuristics. Fixed-rollout labels describe that continuation policy,
not optimal action values. Inputs remain the acting hand plus public information.

Preserve all old runs, sources, weights, results and bests. Use a new frozen source,
namespace and output directory. Stop new data generation/gradient updates at the
unchanged deadline, **November26,2026 13:46:24 KST**; already prepared evaluations
may finish afterward. Check partial-result, optimizer/RNG and hash-preserving
resume paths before launch. No production or paid-service changes are authorized
by a successful training run alone.

## Active execution

Launched November26 at00:27 KST after independent review and actual MPS smoke.
The private root is `.research-private/anchor-2026-11-26/`: `launcher.json`, frozen
`source`, and `study/study.json`. Supervisor96640, caffeinate96641; use the pointer
for the current child. Command uses `counterfactual_study.py --comparison
anchor-strength`. The manifest binds this comparison and its exact coefficients;
selection results explicitly name control/candidate and use `vsControl`.

The small engineering smoke completed all four4-update arms and84 games, with
matching per-seed sample hashes and correct coefficients. It provides no playing
strength evidence. The full study is generating its fresh dataset; follow STATUS
and actual artifacts for results. All original frozen runs remain unchanged.
