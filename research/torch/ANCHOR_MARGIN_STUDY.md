# Preserve initial anchor gaps without forcing expansion

Preregistered November26,2026 before this comparison's new data or fitting.
Commit this protocol before generation. Review implementation and pass a bounded
actualMPS engineering smoke before launching the full comparison. Original
deadline remains November26 **13:46:24 KST**; no extension or automatic release.

## Evidence and bounded hypothesis

The preceding [margin-loss comparison](MARGIN_PRESERVATION_STUDY.md) failed its
gameplay gates. Its frozen artifacts remain at private
`margin-preservation-2026-11-26`. Removing outcome-gap contraction widened gaps
but did not establish stronger play or consistently better ordering. Do not
retune that completed candidate or weaken its failed finish guard.

Training-only diagnostics at that directory's `anchor-margin-pressure.json`
and `train-strategy-diagnostic.json` show that the preservation loss is not
neutral at the complete frozen initializer. Although all32,000 anchor pairs
per seed have the chosen action ranked higher, the fixed0.1 margin applies
pressure to **14,148/32,000 (44.2125%)** and **14,568/32,000 (45.525%)**.
Weighted initial anchor losses are0.006200/0.006445. The fitted hinge candidate
reduces mean anchor loss while introducing1,161/1,148 ordering violations.
Mean hinge reduction therefore does not guarantee retained order.

A separate all-training gradient audit,
`margin-optimizer-diagnostic-2026-11-26/anchor-summary.json`, measures weighted
anchor gradient norms0.019943/0.015162 against outcome norms0.010968/0.010796.
Cosines-0.07945/+0.07082 show mostly orthogonal rather than consistently opposed
directions. These are CPU float32 gradients and Euclidean norms at the initial
model, not actualMPS Adam trajectories or a causal explanation
of played-game errors or a prediction of Adam trajectories.

The companion optimizer audit uses eight actual sampler batches at the same
initial weights, not eight sequential updates. Inherited Adam's combined
directions are locally descending for outcome, anchor and total losses in
both seeds. Old-first-moment contributions are mixed; full reset changes local
update norms by about5–6 times. This does not support resetting the optimizer
as the next intervention. Preserve its original moments, steps and parameters.

**Hypothesis:** capping each preservation target at its frozen initial score
gap removes pressure to expand already correct small gaps, allowing the same
outcome learner to improve play while retaining useful initial choices.
This is not a guarantee of improvement. It reduces the penalty for low-gap
pairs even though coefficient0.25 stays fixed; do not describe it as unchanged
preservation strength. Unlike the earlier failed uniform coefficient reduction,
only initially small-margin pairs receive a lower target.

## Exactly one changed factor

For anchor pair(chosen,other), let
`d = Qtheta(chosen) - Qtheta(other)` and
`d0 = Qinitial(chosen) - Qinitial(other)` using the full223-column score.

| Arm              | `anchor_mode`    | Anchor loss, averaged over the whole batch |
| ---------------- | ---------------- | ------------------------------------------ |
| `anchor-control` | `fixed`          | `relu(0.1 - d)`                            |
| `anchor-capped`  | `initial-capped` | `relu(min(0.1, d0) - d)`                   |

The control keeps the existing implementation and floating-point operation
order unchanged. Candidate computes both current and reference gaps first,
then subtracts them as written. Do not rewrite its expression as
`margin - Qchosen + Qother`: reassociation can create a spurious nonzero
initial loss at a boundary. Use the same dtype/device for the0.1 constant.

Use a separate immutable full223 initial model for reference scoring, on the
same device and identical chosen/other tensors and batch shape. The reference
has no gradients, stays outside the optimizer and never copies updated model
parameters. Rebuild it from the original verified initializer when resuming,
not from the resumed learner checkpoint. Verify its complete tensor hash.

Keep the raw reference gap. Do not clamp it to zero or add an epsilon. Record
negative/tied reference counts and its minimum: source actions were selected
on CPU, so small MPS rounding differences are possible. Respect the existing
anchor-order validation tolerance; reject negative gaps beyond it. Do not
silently change the tolerated range to make a run pass. Test exact zero initial
candidate loss/gradient with identical current/reference computations on CPU
and MPS. The previous full CPU anchor sets had no negative gaps or ties.

Keep the outcome objective **relative-hinge** in both arms:
`mean(relu(abs(delta) - sign(delta) * (Qa - Qb))^2) / 4`, with exact ties
contributing zero and the whole-batch denominator unchanged. Keep anchor
coefficient0.25. Do not normalize gradients, change learning rate, reset Adam,
add tactical rewards or alter any model features or action adapters.

## Fixed data, initializer and training

Use the same complete bomb-reserve223 initializers84211/52793 as the previous
comparison, never either failed fitted model. Verify their reports, completion
markers, residual calibration ancestors and original warm MLP/Adam lineage.
Both learned residual and reserve scalar heads stay bitwise fixed. Train only
the unchanged warm MLP with its original Adam state and learning rate0.0003.

Per seed generate **4,096 fresh incumbent-continuation pairs** and **32,000
fresh training-only incumbent anchors**, in independent namespaces. Preserve
all source/continuation/opponent/declaration schedules, at most four pairs per
source round, raw incumbent argmax versus uniform canonical alternative and
random A/B orientation. All three controlled teammates use the frozen full
initializer. Keep source rounds together in the approximately80/20 split.
No prior study data, heldout examples or opened evaluation decks enter fitting.

Both arms use identical `incumbent.jsonl` and anchor bytes, train/heldout split,
initial parameters,128 updates, batch256 and sampler seed917. Teacher target
files may remain generated provenance but never enter fitting or diagnostics.
Fit contracts may differ only by anchor mode and output location, plus candidate
reference metadata that is separately validated against the common initializer,
MLP and fixed-head hashes. Do not ignore unverified reference metadata to make
contracts compare equal. Reference inference consumes no RNG and must
not change either outcome or anchor sample schedules.

## Diagnostics and unchanged gameplay gates

Report both policies and initial model on identical excluded pair inputs:
non-tied ordering, relative MSE, signed hinge, gap distributions and tie counts.
Report training anchor agreement, fixed and capped hinge losses, raw reference
gap distribution and frozen reference/head verification. Training anchors and
two-option samples are not full-option heldout accuracy. Lower loss, wider gaps
or improved anchor agreement cannot substitute for actual game performance.

Use four policies: initial, anchor-control, anchor-capped, and unchanged
same-adapter teacher-choice reference. Learned policies retain explicit
`featureMode: bomb-feature`. Evaluate **256 fresh mirrored deal pairs per
seed** (4,096 rounds total), matching opponents and all seven declaration
scenarios within seed and using separate namespaces across seeds.

The candidate must pass every existing gate:

- Versus initial: mean gain at least5, paired95% lower bound strictly positive,
  and nonnegative mean change in each seed.
- Versus matched control: paired95% lower bound strictly positive.
- Each seed: partner-overcall and missed-immediate-finish increases at most0.02,
  and team-first-out decline at most0.02 versus initial.
- Versus teacher reference: paired95% lower bound strictly positive and
  nonnegative mean change in each seed.

Only an unchanged all-pass candidate receives **1,000 fresh mirrored
confirmation pairs per seed** with all four policies and identical gates.
No extra updates, alternate checkpoint selection, repeated opened evaluation,
guard relaxation or automatic deployment. Intervals are conditional on two
trained lineages, not evidence of human-team or broad training-seed strength.

## Verification and stopping

Require mathematical loss/gradient tests at equal, smaller and larger initial
gaps; full223 reference/head immutability; no reference optimizer membership;
finite/tolerance validation; exact CPU/MPS interruption/resume; original
reference restoration after learner updates; identical sample schedules; and
unchanged default control behavior. Independent actualMPS smoke audits must
pass before full generation. Smoke performance never chooses settings.

Freeze source/runtime, ancestry, data, split and sampling hashes. Preserve
partial and failed outputs; only completed datasets enter fitting. Independently
reproduce all derived features, reports and gates before drawing conclusions.
The original four learners and sealed final sets remain untouched. Stop new
generation and gradient updates at the original13:46:24 deadline; already
prepared evaluation and read-only verification may finish afterward.

This intervention may allow more forgetting by reducing small-gap penalties.
Shared weights and inherited Adam momentum can move initially correct pairs
even when their individual loss is zero. It does not solve noisy single-world
return labels, improve declaration/exchange heuristics, guarantee finishing
or establish optimal bomb timing. State these limits if reporting a gain.
