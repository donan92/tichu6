# Learned residual-hand structure feature comparison

Preregistered November 26, 2026, after the completed
[mean-negative comparison](MEAN_NEGATIVE_STUDY.md). This experiment tests one
explicit input to the learned action scorer. It does not change game rules,
teacher choices, rewards, action enumeration or production behavior.

## Evidence and limits

The preceding negative-selection studies did not establish a playing gain.
Before another update schedule, a fresh training-only audit compared matched
teacher, initial-model and random-negative-model trajectories. The audit used
14 deal seeds with both team orientations, three controlled seats and the same
declaration scenarios and opponent mix. These were separate namespaces from
development and final evaluation, with no human records or weight updates.

The simple claim that learner-owned states are harder to imitate was not
supported. On a second fresh audit, initial-model teacher agreement on its own
multi-option states was higher than on teacher-choice trajectories using the
same ancillary adapter: +6.26 and +5.92 percentage points, with paired
deal-cluster 95% intervals of 1.91–10.39 and 2.26–9.35. Expected random-negative
hinge was also lower. Earlier counts showed that learner trajectories rarely
reached the teacher's opportunities to finish a larger remaining hand. These
findings do not justify a generic DAgger claim or guarantee that collecting
learner states improves play.

A more specific difference appeared in residual hand structure. The diagnostic
reproduced the current teacher's greedy residual-cover calculation, while also
counting integer plays and uncovered single cards. Among initial-owned decisions
where teacher and model chose different plays of the **same card count**, the
initial choices left 0.902 and 0.921 more estimated residual plays. The respective
95% intervals were 0.772–1.044 and 0.813–1.032, across 205 and 227 decisions.
Leftover low-single counts increased by 0.688 and 0.722; here “low” is the
diagnostic's existing rank-below-12 cutoff, including low special cards.

For hands containing at least eight cards, the same-card-count residual-play
differences were +1.074 and +1.073. With more than eight enumerated options they
were +1.179 and +1.185. Most observations were responses; the corresponding
lead strata contained only nine and seven decisions. Do not infer a reliable
lead-specific effect from those small counts. Random- and mean-negative models
still showed the residual-structure difference when scored on the same states.

Intervals resampled the 14 original deal-seed clusters 10,000 times, preserving
both mirrored sides and every correlated decision within a cluster. They are
exploratory conditional estimates from a small number of clusters. The metric
partly defines the heuristic teacher, so the association is teacher-aligned,
not independent evidence of optimal strategy or a causal game-score gain.
Artifacts and source manifests are preserved privately under
`.research-private/learner-structure-audit-2026-11-26/`, including
`paired-structure-diagnostic.json` and the `same-size/` replay. All 84 replay
trajectory fingerprints matched their original audit trajectories.

## One feature, one matched comparison

The existing 221-value row already represents the remaining ordinary cards and
special-card retention. A small network may nevertheless fail to derive a useful
combination-cover estimate from those inputs. Test the following explicit scalar:

1. Reconstruct the remaining hand from the existing row alone. Use a fixed
   canonical ordering and deterministic synthetic physical-card identifiers.
   Do not use original card IDs, hidden hands, exchange receipts or other state.
2. Generate the existing representative legal shapes for that remaining hand.
   Greedily cover available groups in the fixed size/power order, then count
   uncovered singles. Use integer play counts, not the teacher's weak-card
   weights, bomb penalty, points, urgency or other strategy coefficients.
3. Set `phi = estimated residual plays / 18`, in the range zero to one.
   An empty hand has zero. This is a deterministic estimate, not an exact
   minimum or a promise that those plays can be made consecutively. It ignores
   initiative and opponent responses, including the Dog's lead requirement.

This canonical remaining-hand calculation is intentionally distinct from the
audit's original-hand shape pool and weighted greedy residual scorer. It avoids
physical-copy aliases: identical base rows must always produce identical `phi`.
The audit supports testing the direction, not equating the two estimators.

Both arms use `Q = Q_base221 + w * phi_input`. Add the same single trainable
scalar parameter `w` to both arms, initialized to exactly zero. The candidate
receives the calculated `phi`; the control receives zero. Keep `w` unrestricted
in sign. Restore the original base Adam group and moments unchanged, then add an
identical new scalar parameter group in each arm, copying the base group's Adam
hyperparameters. Initialize only the new scalar's optimizer state. At step zero
both arms must reproduce
the immutable initializer exactly. The zero-feature control must reproduce the
existing random-negative fit, including actual MPS training, not merely its
initial predictions.

No extra feature, fixed strategy penalty, auxiliary loss, forced finish, bomb
rule or override is included. The sole experimental difference is the scalar
input versus zero. Compute the feature consistently for both arms where needed
to measure implementation cost; distinguish shared research overhead from the
additional production inference cost that a candidate would require.

## Immutable data and fitting

- Generate **4,096 fresh teacher-generated full-option groups**, with at most
  four retained decisions per original source round and all seven declaration
  contexts. Do not use the diagnostic trajectories or any opened evaluation set.
- Keep teacher labels, representative legal candidates, Phoenix canonicalization,
  float32 duplicate-row collapse and singleton exclusion unchanged. The feature
  is derived from the base row and must not create distinguishable alternatives
  from identical base inputs.
- Both arms use identical base dataset bytes, labels, source fingerprints and
  an approximately 80/20 source-round split. Never split decisions from the same
  round across train and heldout. Record complete scenario coverage and hashes.
- Restore the two immutable initializers, **84211 and 52793**, including their
  base Adam state. Keep learning rate 0.0003, margin 0.1, **128 updates, batch 256**,
  MPS device and the existing uniformly sampled non-teacher hinge objective.
  Do not switch back to hard- or mean-negative fitting in this comparison.
- Both arms forward the complete padded option sets, use the same sampled group
  indices and uniform negative draws, and exclude teacher/padding from negatives.
  Require identical sampling and selected-negative schedule hashes. The frozen
  anchors remain diagnostics only; add no preservation or outcome-regression loss.
- Bind source, feature specification, data, initialization, optimizer, sampler,
  split, runtime and deadline to immutable manifests and resume contracts. Keep
  existing experiments and their final sets untouched. Do not select intermediate
  checkpoints after viewing heldout or game results.

Report common train/heldout top-choice agreement, expected random hinge,
pairwise agreement, candidate-count and remaining-hand strata, finish choices,
frozen-anchor agreement and learned `w`. If old 221-value anchors are evaluated
without a derived scalar, label that result as base-network-only compatibility;
it does not measure preservation of the complete residual-feature policy.
Audit residual structure on shared
states using both the new canonical feature and the original diagnostic, naming
them separately. These diagnostics explain behavior; they cannot select a model
in place of actual games.

## Four-policy development and unchanged gates

Evaluate **256 fresh mirrored deal pairs per initial-model seed**, with matching
deals, team orientations, declaration contexts and opponent mix within a seed,
and independent namespaces between seeds. Three team seats use each evaluated
policy. Include four policies: immutable initializer, zero-feature control,
structure-feature candidate and a frozen teacher reference.

The teacher reference chooses the canonical heuristic **play/pass option** and
executes it through the same learner ancillary adapter, including Dog recipient
and Mahjong wish handling. It is not the complete native heuristic policy.
Declarations, exchanges and collection remain the unchanged heuristic routines
for all four policies. Record the reference source and adapter in the evaluation
manifest; comparing against this reference cannot establish superiority over
every native-teacher behavior or human play.

Keep every original gate:

- Candidate versus initializer: mean score improvement at least five points,
  a positive paired 95% lower bound, and nonnegative change on each model seed.
- Candidate versus zero-feature control: positive paired 95% lower bound.
- Per seed, relative to the initializer, partner-overcall and missed-immediate-
  finish rates may increase by at most 0.02; team-first-out may decline by at
  most 0.02.

Add one stronger-than-reference gate: candidate minus teacher-reference score
must have a positive paired 95% lower bound and a nonnegative mean change on
each initial-model seed. A candidate that passes the original
gates but not this additional gate can be described as **representational
improvement only**. It does not qualify for automatic confirmation or a
promotable/stronger-than-heuristic claim. Failure of an original gate remains a
failure, regardless of favorable imitation metrics.

Only a candidate passing **all** gates proceeds unchanged to **1,000 fresh
mirrored confirmation pairs per seed**, retaining all four policies and the same
gates. These are new deals for the same two fitted models, not new independent
training seeds. An unsuccessful result triggers a retrospective; never extend an
already inspected evaluation until it passes. Neither development nor
confirmation automatically deploys a model.

The behavior thresholds remain pragmatic guards. An available finish may be
strategically deferred for a calling teammate; do not change that behavior by
adding a rule merely to satisfy a metric.

## Engineering validation and scope

Before launch, verify:

- Canonical reconstruction for all four suits, duplicate copies, empty hands,
  all special cards and retained/used special encodings; exact feature parity
  across training and inference. Identical float32 base rows yield identical
  scalar values despite physical-ID or input-card-order changes.
- Deterministic greedy ordering, range, realistic straights/pairs/full houses/
  bombs, and malicious or malformed feature rejection. The shape enumeration
  remains representative, not exhaustive.
- Exactly unchanged initial predictions with `w = 0`; unchanged base Adam
  moments; same architecture/optimizer path in both arms; correct scalar and
  base gradients with teacher/padding excluded.
- Bitwise zero-feature control equivalence against the frozen random-negative
  fitter, including actual MPS updates. Investigate any numerical difference
  before attributing an effect solely to the feature.
- Matched labels, source splits, sampled groups and negative schedules;
  interrupted/resumed versus uninterrupted weights, Adam state and RNG on MPS;
  completed resume performs no new updates and rejects changed contracts.
- Teacher-reference action matching, common ancillary execution and all four
  evaluator policy names; score/behavior/reference-gate failure tests.
- A small actual MPS end-to-end study plus measured candidate feature-generation
  and inference overhead, bounded memory and no hidden-information exposure.
  Model artifacts must declare the residual branch so evaluation cannot silently
  load only the base network or omit the new scalar.

Keep production code, real participant data, prior final evaluation sets and
automatic deployment outside this experiment. Engineering success does not
establish playing strength. New generation and gradient updates stop at the
unchanged deadline, **November 26, 2026 13:46:24 KST**; prepared evaluations may
finish afterward. Record actual source hashes, checks and outcomes after running
them, without rewriting the preregistered decision rule around the result.

## Launch and validation

Full study launched November26 at04:25 KST under
`.research-private/structure-feature-2026-11-26/`: `launcher.json`, frozen `source`,
output `study`, pointer `study/study.json`. Initial supervisor9634/caffeinate9635,
generator9641. All33 launcher source hashes matched. The source is copied from
the verified smoke snapshot, retaining the preceding frozen engine/features;
concurrent application changes were not incorporated.

88 Python and198 JavaScript+72 UI tests, Ruff/syntax, npm check/build and
formatting passed. Independent implementation/protocol review found no remaining
blocker. Actual MPS smoke completed four4-update fits and112 games across all
four evaluated policies, with88 train/24 heldout groups and matched sampling
and negative hashes. Both initial models' real221-row predictions matched the
new zero-head wrapper on222-row inputs exactly.

An actual8-update MPS audit compared frozen legacy fitting, new base fitting,
zero-feature control and candidate. Legacy and new base checkpoints were equal;
the control's base weights and Adam state were bitwise equal. Candidate pause
after3 updates followed by resume to8 matched uninterrupted parameters, optimizer,
Torch/MPS/NumPy RNG and diagnostics exactly. No silently reset optimizer or
changed training schedule was used. These checks are engineering evidence only.

An isolated fresh200-decision benchmark measured additional feature calculation
at mean1.062ms/p954.310ms, with mean8.1/max62 options. Total original-feature plus
additional-feature calculation was mean1.313ms/p955.115ms. These are local
research timings under concurrent training, not production Worker latency.

## Completed development outcome

All four128-update fits and4,096 development games completed. The candidate
failed selection: versus initializer+13.78 points (95%0.04..27.67), versus
zero-feature control−0.67 (−6.61..5.43), and versus teacher reference−52.01
(−65.69..−38.34). Initial-relative changes were−2.27/+29.82 on the two seeds;
the negative first-seed change fails consistency even though the pooled
initial-relative interval is slightly positive. All behavior guards passed.
There is no established feature advantage and no confirmation or deployment.

The dataset contains4,096 groups from1,026 rounds, with3,227 training and869
heldout groups. Independent audit reproduced all hashes, fit contracts, source
splits and both128-step sampling/negative schedules. Recomputing every one of
the31,002 scalar feature values with the frozen implementation found zero
mismatches. The control scalar stayed zero; both candidates learned approximately
−0.0337. Heldout teacher top-choice agreement control→candidate was64.56→65.02%
and64.21→64.21%, not a consistent substantial gain.

Preserve `independent-launch-audit.json` and `independent-feature-audit.json`
beside the study. The completed read-only `study/head-contribution-diagnostic.json`
shows that removing the head from the same jointly trained base changes only
six of869 heldout choices per seed (0.69%). The head corrects3/3 teacher choices
and worsens0/1. Median within-state head span is0.00187 versus base top-two gaps
0.08544/0.07415. Its direct effect at this fixed endpoint is small. This is not
a causal retraining ablation: the candidate's jointly trained base differs from
the control. Approximately half the wrong-base choices have identical teacher
and selected-action phi, limiting what this scalar alone can distinguish.

One next hypothesis is to preserve a common warm base and fit only the scalar
on a fresh training-only convex hinge objective, using deterministic one-dimensional
minimization with a minimum-absolute-weight tie rule. That is a separately
reviewed experiment, not a manual rescaling or an update to this completed
protocol. No such follow-up has been launched. Do not tune a coefficient on
opened evaluation games or reinterpret the structural metric as playing gain.
