# Preserve already sufficient outcome margins

Preregistered November 26, 2026, after the training-only diagnosis below and
before this comparison's new data, fitting or evaluation. Commit the protocol
before generating experiment data. Implement and independently review the
comparison, then run a bounded engineering smoke.
Start full-study generation, fitting and evaluation only after those checks
pass.

This compares two outcome losses on the same fresh incumbent-continuation
targets. It changes neither the continuation policy nor the preservation
anchors. It follows the completed
[incumbent-continuation comparison](INCUMBENT_CONTINUATION_STUDY.md), whose
candidate failed its gameplay gates. That failure alone does not establish the
mechanism proposed here.

## Training-only evidence and hypothesis

The read-only diagnostic at private
`.research-private/incumbent-loss-diagnostic-2026-11-26/summary-final.json`
binds its original `summary.json`, source, weights and input hashes. It uses only the preceding comparison's
training partitions and fresh training-only anchors: no heldout or evaluation
rows, optimizer steps, new games or model selection. For the full initializers
and their incumbent-continuation labels it found:

| Measurement                                                                  |  Seed 84211 |  Seed 52793 |
| ---------------------------------------------------------------------------- | ----------: | ----------: |
| Training pairs / source rounds                                               | 3,192 / 798 | 3,308 / 827 |
| Exact target ties                                                            |         984 |         963 |
| Non-tied, label-consistent gaps meeting the target magnitude                 |         648 |         760 |
| Ties plus sufficient margins: share of summed absolute gap derivatives       |      35.66% |      35.65% |
| Mean absolute-gap change on initially sufficient margins after the prior fit |    -0.01948 |    -0.02972 |
| Strict initial ranking reversals on those sufficient margins                 |           6 |          11 |
| Strict reversals on tied targets                                             |          30 |          46 |
| Strict reversals on initially label-consistent but insufficient margins      |          38 |          37 |

The derivative share sums `abs((z - delta) / 2)` over pairs; it is not the
fraction of a full-network gradient norm. A separate fixed sample of 512
training pairs and 512 anchors per seed measured actual local MLP gradients
at the initializer. Switching from relative MSE to the proposed hinge changed
outcome gradient norms from **0.03089 to 0.01416** and **0.02174 to 0.01114**.
The unchanged weighted-anchor norms were **0.01321** and **0.02017**. The
outcome/anchor cosine changed from **-0.362 to -0.265** and **+0.047 to +0.224**.
These are local Euclidean gradients, not Adam update predictions or estimates
over every training batch. Reducing the total gradient is a plausible effect
path alongside removing particular contraction terms; do not rescale it away.

The measured contraction is substantial enough to test, but its initially
sufficient margins had fewer ranking reversals than the insufficient-margin
stratum. It therefore does not explain all ranking damage or establish the
cause of the earlier gameplay failure. In training pairs offering a finish,
the initial finish preference changed only from 140 to 139 and from 128 to 128
under the prior fit; these pairs cannot causally explain the observed gameplay
finish guard. Do not predict a finish improvement from this diagnosis.

**Hypothesis:** removing outcome-driven contraction of already sufficient
label-consistent gaps, together with tie contraction, improves actual play
against matched relative-MSE fitting while preserving the stronger initializer.
This remains a falsifiable hypothesis. A realized tie or preference in one
hidden world is not an estimate of equality or superiority across all worlds
compatible with the player's observation.

## Single changed factor

Let `z = Qa - Qb` be the full incumbent score gap and `delta = Ga - Gb` the
acting team's terminal score-margin difference, divided by 1,000. The paired
first actions, branch continuation and observed inputs are identical in both
arms.

| Arm                 | Fitter objective | Outcome loss per pair                      |
| ------------------- | ---------------- | ------------------------------------------ |
| `margin-control`    | `relative`       | `(z - delta)^2 / 4`                        |
| `margin-preserving` | `relative-hinge` | `relu(abs(delta) - sign(delta) * z)^2 / 4` |

Use `sign(0) = 0`, giving zero outcome loss and gradient for exact ties. There
is no new margin constant, temperature, gap threshold, coefficient or
hand-selected sign constraint. Retain all rows, including ties, and average
over the entire batch of 256. Do not divide by the number of active or non-tied
rows, resample informative rows, or replace small effects with ties.

For nonzero `delta`, when `sign(delta) * z < abs(delta)`, both losses have the
same derivative with respect to `z`: `(z - delta) / 2`. Once a gap has the
correct sign and meets the realized magnitude, the candidate removes the
control's contraction gradient. It also removes contraction toward zero on
exact ties. A/B reversal preserves both losses. The boundary derivative is
zero for both losses.

This is one loss-factor comparison, encompassing both satisfied-margin and
tie behavior. It cannot identify their separate causal effects. Fewer active
outcome terms also reduce effective outcome influence relative to the fixed
anchor loss; that is part of the intervention and must not be normalized away.
Zero per-pair outcome gradient does not freeze that pair's score or ordering:
shared network parameters, other examples, preservation anchors and inherited
Adam momentum can still move it.

## Fixed initializer and matching

Start from the complete **bomb-reserve study's** frozen candidate for each warm
lineage, **84211 and 52793**, including both calibrated scalar heads. Do not use
either failed model from the subsequent continuation comparison. Verify all
weights, reports, completion markers, the residual calibration ancestor and
the original warm initializer before use.

The full score remains:

```text
Q_theta(x) = MLP_theta(x[0:221]) + w_residual * x[221] + w_reserve * x[222]
```

Only the original MLP is trainable. Both learned scalar coefficients remain
bitwise unchanged, outside the optimizer, across fitting, export and evaluation.
Every learned policy retains explicit `featureMode: "bomb-feature"`; reject a
221/222-column fallback. Before restoring the original warm student's Adam,
verify the MLP tensors still equal that warm initializer exactly. Restore its
parameter ordering, moments, step counts and hyperparameters without resetting
or extending the optimizer to include the heads.

For each seed, use **4,096 fresh paired decisions** and **32,000 fresh
incumbent-ranking anchors**, with separate namespaces for outcomes and anchors.
Use new namespaces for this study's data, source-round split and evaluation;
none of the preceding pilot, training, heldout or gameplay observations become
new fitting records. The existing generator may retain its matched teacher
continuation returns for provenance, but both arms here fit exactly the same
**incumbent-continuation** dataset. Teacher continuation is not an additional
training label or experimental factor in this comparison.

Preserve the preceding generator's complete source policy on all three
teammate seats, fixed opposing baseline/production/calls schedule, all seven
declaration scenarios and at most four retained decisions per source round.
For each decision, compare the incumbent's raw argmax with one uniformly chosen
feature-distinct canonical alternative and randomly flip A/B. Do not select
alternatives using returns, teacher disagreement or margin activity.

Clone the same synthetic state and history for the two first actions; continue
all three controlled teammates with the frozen complete initializer and use
the common learner action adapter. Other phases remain heuristic. Include real
caller-only Small/Large Tichu penalties in the terminal team margin. Hidden
hands may determine training outcomes but never enter input features. Do not
shuffle unknown hands, add tactical rewards or use the fitted model in target
generation.

Keep each source round wholly in the approximately 80/20 train/heldout split.
Anchors use a separate training-only namespace and compare the same frozen
incumbent's chosen option with a uniform feature-distinct alternative. No
outcome-heldout round, evaluation trajectory or prior pilot enters anchors.
The two arms share exact dataset and anchor bytes, row order, source hashes,
split indices, A/B orientation and all sampled indices.

## Fixed fitting and diagnostics

Keep **128 updates**, batch size **256**, original Adam learning rate
**0.0003**, sampler seed **917**, and the original checkpoint schedule. Add the
same incumbent ranking hinge, margin **0.1**, coefficient **0.25**, using the
full 223-column score. Match initial MLP/Adam state and both sample schedules;
the fitting contract may differ only in the objective and its output location.
Do not weaken the anchors, retune either head or select an intermediate
checkpoint from observed diagnostics.

Both fitted policies and the initializer are scored on the same heldout
inputs under the single common incumbent-return target set. Report relative
MSE, candidate hinge loss, exact tie count, non-tied sign accuracy and signed
and absolute gap distributions for all policies. Describe active, already
satisfied and tied pairs without treating them as independent experiments.
Report full-score anchor agreement and both frozen scalar values/hashes.
Anchor agreement is measured on training preservation pairs, not heldout
full-option choice accuracy. Pair-only records cannot establish full-option
argmax accuracy or immediate-finish reliability.

Preservation influence may dominate the reduced outcome gradient. Report this
as a limitation; do not adjust coefficients afterward to equalize gradient
norms. Lower loss, wider gaps or higher anchor agreement are not the success
criterion. The candidate loss is not a calibrated value-regression objective.

## Fresh actual-game gates

Evaluate four policies on **256 fresh mirrored deal pairs per seed**:
the complete frozen initializer, `margin-control`, `margin-preserving`, and
the same-adapter frozen teacher-choice reference. All learned policies use
their complete 223-input score. Match deals, team roles, seven declaration
scenarios and mixed opponents within each seed, with separate fresh evaluation
namespaces between the two lineages. Control all three teammate seats.

The candidate must satisfy every existing requirement:

- Versus initializer: mean gain at least five points, paired 95% lower bound
  strictly positive, and nonnegative mean change for each seed.
- Versus `margin-control`: paired 95% lower bound strictly positive.
- Per seed versus initializer: partner-overcall and missed-immediate-finish
  rate increases at most 0.02, and team-first-out decline at most 0.02.
- Versus the teacher reference: paired 95% lower bound strictly positive and
  nonnegative mean change for each seed.

Only an unchanged candidate passing every gate proceeds to **1,000 fresh
mirrored confirmation pairs per seed**, with all four policies and unchanged
gates. Do not extend opened evaluation sets, add updates, pick a different
checkpoint or promote an imitation-preserving result that fails gameplay.
Intervals remain conditional on two trained lineages, not evidence of broad
training-seed or human-team generalization. No automatic deployment follows.

## Review, tests and stopping rules

Before launch, commit the completed evidence and protocol, independently review
implementation, and pass focused loss tests and an actual CPU/MPS smoke. Test
the unchanged default fitter, active-region gradient agreement, already
satisfied gaps, exact ties, boundary behavior, A/B symmetry, whole-batch
normalization, finite-value rejection, frozen heads, exact optimizer resume
and matched sampling schedules. Do not use smoke scores to change settings.

Freeze source/runtime, complete initializer ancestry, dataset/anchor hashes,
split indices and optimizer contracts. Persist source evidence before reports
and publish only completed datasets. Preserve failures and incomplete outputs;
do not replay them as extra independent observations. Independently reproduce
the full evaluation reports and gates before drawing conclusions.

The original four long-running learners and their sealed final sets remain
untouched. Stop new generation and gradient updates at **November 26, 2026
13:46:24 KST**; already prepared evaluations may finish. Do not extend this
deadline to rescue the comparison.

Even if this loss improves actual play, it does not prove that contraction
caused the earlier failure, that ignored ties are truly equivalent actions,
or that single-world return magnitudes are reliable expected advantages. Large
or incorrectly signed conditional outcomes still drive active gradients. This
experiment does not solve hidden-state uncertainty, teach declaration or
exchange decisions, guarantee a legal immediate finish, or establish optimal
play.

## Completed result — November26 10:30 KST

The unchanged full comparison completed4,096 development rounds and returned
`needs_revision`. The candidate versus initializer changed **+2.51953 points**
(paired95% -9.78735..14.88281), with seed changes+8.69141/-3.65234. Versus the
matched relative-MSE control it changed+9.43359 (-0.71606..19.52295). Neither
establishes the required improvement. Versus the teacher-choice reference it
changed-29.51172 (-42.49097..-15.94702); both seeds remain below that reference.
No confirmation or deployment follows.

The missed-immediate-finish rate rose2.14693 percentage points in84211 and
1.28367 in52793. The former exceeds the unchanged2-point guard. Partner-overcall
decreased0.04690/0.06243 points; team-first-out changed-0.19531/+0.19531 points.
Do not relax the failed guard because its excess is small. Its opportunity
population depends on the played trajectory, so it is not a fixed-state
causal estimate of this loss's effect on finishing.

In the common heldout sets (776 pairs/194 source rounds each), predicted-gap
standard deviations were initial0.15142/0.15245, control0.13406/0.13364,
candidate0.15869/0.15329. The contraction mechanism changed as intended, but
non-tied ordering was initial52.68/55.30%, control51.02/54.58% and candidate
50.83/55.48%. The candidate's heldout hinge loss also exceeded its initializer
in both seeds. Training-anchor agreement was96.37/96.41%, slightly below
control96.79/96.47%. Wider gaps did not establish better decisions or stronger
gameplay. These diagnostics do not prove a unique cause of the remaining loss.

Independent full audit at private
`margin-preservation-2026-11-26/independent-audit.json` reproduced48launcher/
46study source hashes, initializer ancestry, exact shared targets/anchors,
128-step RNG schedules and objective-only fit differences. Both scalar heads
stayed bitwise fixed and all8 MLP tensors changed. It independently verified
144,384 unique derived-feature rows and every game record/report/selection.
The completed comparison and its frozen source are retained unchanged.
