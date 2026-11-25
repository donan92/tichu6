# Frozen-base residual scalar calibration

Preregistered November 26, 2026, after the completed
[joint structure-feature study](STRUCTURE_FEATURE_STUDY.md). This comparison
freezes the warm action network and learns only one residual-hand coefficient.
It tests that coefficient's contribution against the same frozen base, not a
causal explanation of differences between independently generated experiments.

## Evidence and hypothesis

The joint-feature candidate did not beat its matched control: −0.67 points,
95% interval −6.61–5.43. Its change versus the same-adapter teacher reference
was −52.01, with interval −65.69–−38.34. No confirmation or deployment followed.
The fitted scalar was approximately −0.0337 in both models. Because the feature
is residual plays divided by 18, one estimated play changed a score by only
about 0.00187. An inference-only audit found that zeroing that head, while
keeping its jointly trained base fixed, changed only six of 869 heldout choices
per seed. This is not a causal retraining ablation or evidence that a larger
coefficient necessarily improves games.

The proposed test removes the arbitrary duration and learning-rate dependence
of this single coefficient. With the base fixed, its expected random-negative
imitation objective is a one-dimensional convex piecewise-linear function.
Minimize that training objective directly. Do not manually amplify the feature,
select a coefficient from game scores, or tune it on heldout states. Equal
teacher/alternative feature values cannot be separated by any scalar; the
representation still has a substantial ceiling.

## Fixed inputs and objective

- Generate **4,096 fresh teacher-generated full-option groups**, retaining at
  most four decisions per source round, with all seven declaration scenarios.
  Preserve canonical Phoenix handling, float32 base-row deduplication,
  representative legal candidates, public-information boundaries and the
  unchanged canonical residual-play feature `phi = greedy residual plays / 18`.
- Use one fresh approximately 80/20 source-round split shared by both models
  and arms. Bind dataset bytes, source fingerprints, labels, feature schema and
  exact split indices to immutable manifests. Do not use prior audit,
  development, confirmation or final-state namespaces as this training pool.
- Restore immutable warm base networks **84211 and 52793**. Freeze every base
  parameter; preserve the original artifacts and optimizer states unchanged.
  There are no base gradient updates or scalar learning-rate/epoch schedules.
  Record the scoring device and precision used to precompute base predictions.
- Control uses `w = 0`; candidate learns the sole scalar `w`, unrestricted in
  sign, in `Q(row) = Q_base(row) + w * phi(row)`. Both use the same scorer,
  feature implementation and ancillary action adapter.

For `G` training groups, teacher index `t`, and `n_g` unique rows in group `g`,
minimize

```text
L(w) = (1 / G) * sum_g [ (1 / (n_g - 1)) *
         sum_{j != t} max(0, 0.1 - Q_base(t) + Q_base(j)
                              + w * (phi(j) - phi(t))) ]
```

This is the exact expectation of uniformly choosing one non-teacher alternative
within each sampled group. Normalize each group before averaging groups; do not
give a large candidate set more weight. Teacher and padding rows do not enter
the alternatives. Use no hard maximum, extra reward, preservation penalty,
regularization coefficient or additional feature.

## Deterministic solver and precision contract

Represent every term as `c * max(0, a + b*w)`, with positive finite weight `c`.
Nonzero slopes produce breakpoints `-a/b`; the aggregate derivative is monotone.
Group exactly coincident breakpoints and use stable accumulation when finding
the interval where the one-sided derivatives bracket zero. Resolve a flat
minimum by selecting the member of the **complete minimizer interval nearest
zero**, not the first breakpoint encountered.

Handle constant objectives, zero feature differences, a unique kink, bounded
flat intervals, and flat rays extending to either infinity. In particular, an
all-zero-slope objective returns zero. Finite weighted hinge sums have an
attained minimum, possibly on an interval or ray; do not impose an arbitrary
coefficient bound to disguise an arithmetic failure. Reject nonfinite inputs,
nonpositive weights, unrepresentable breakpoints or overflow explicitly.

Form finite float64 coefficients from the fixed base scores, feature values and
group-normalization weights, then interpret those represented coefficients as
exact binary rationals. Keep knots, derivative signs, flat-interval detection
and neighbor-objective comparisons rational; do not round knots before sorting
or use an epsilon to manufacture a tie. Report both exact values and readable
floating-point approximations. Exactness refers to this represented-coefficient
surrogate, not ideal real-valued network arithmetic or arbitrary precision in
the deployed policy.

The exported runtime coefficient is float32. Compare finite representable
neighbors around the continuous nearest-zero solution using the **training
objective only**, including zero when it lies in the minimizer interval.
Choose the smaller objective, then the smallest absolute coefficient, with an
explicit deterministic final tie rule. Validate the selected coefficient and
record both the continuous solution and exported value, objective difference
and minimizer interval/ray. Floating-point deployment rounding is not exact
continuous minimization; distinguish the mathematical surrogate from actual
float32 network scoring and verify both. Do not use heldout choice accuracy to
resolve rounding or ties.

Artifact publication must preserve the base tensors exactly, declare the
feature mode and coefficient, and bind solver/source/data/runtime hashes.
Interrupted or completed runs may resume only with the same contract. A
completed resume must not recalibrate against altered data or replace evidence.

## Contamination and engineering checks

Before launch, verify:

- Analytic optima for unique kinks, plateaus on either side of zero, intervals
  containing zero, left/right rays, constant losses, repeated knots, mixed
  slopes, tiny scaled terms and invalid/nonfinite inputs. Check one-sided
  derivatives and objective values, not just the returned number.
- Correct per-group normalization with unequal option counts, teacher exclusion,
  invariance to term ordering and positive rescaling of the whole objective,
  deterministic ties and nearest-float32 neighbor selection. Test rounding near
  a knot and a flat-interval boundary, signed zero and representability limits.
- The complete scalar-selection path, including rounding, reads only training
  rows. Perturb valid heldout labels/features while preserving split identity
  and show that the fitted scalar and training optimum remain unchanged.
  Heldout diagnostics are computed only after freezing the result.
- Base weights and initial predictions are unchanged, the zero control matches
  the initializer exactly, and scalar-only exports reload without dropping the
  branch. No Adam or base-network update is performed. Verify actual float32
  inference on real engine rows and report feature/inference overhead.
- Unchanged data/label/split fingerprints across arms, source-round separation,
  complete declaration coverage, canonical duplicate handling, original-source
  preservation and no hidden opponent information in the feature.
- A bounded end-to-end smoke with all four evaluation policies; reject changed
  manifests, malformed coefficients and incomplete results before selection.

Report training/heldout expected hinge and top-choice agreement, head-only
argmax changes, corrected/worsened teacher choices, equal-feature limitations,
candidate-count/remaining-hand/finish strata and coefficient scale. These are
diagnostics, not alternative promotion criteria or reasons to refit the scalar.

## Four-policy game evaluation

Evaluate **256 fresh mirrored deal pairs per warm-base seed**, controlling three
team seats, with identical deals, team orientations, declaration contexts and
the existing baseline/production/calls opponent mix within each seed. Keep deck
namespaces independent between the two warm bases. Include the initializer,
zero-scalar control, calibrated candidate and frozen teacher-choice reference.

Initializer and zero-scalar control are expected to produce identical behavior.
Check their predictions and complete game results explicitly. Their separate
labels are an integrity check, **not independent baselines or additional
replications**. The two fixed warm seeds remain the two conditional model
instances; the deterministic calibration does not create extra training seeds.

The teacher reference uses the canonical heuristic play/pass choice through the
same learner Dog/Mahjong ancillary adapter. It is not the full native heuristic
policy. Declarations, exchanges and collection remain unchanged for every arm.
Keep all existing score and behavior gates, without weakening redundant checks:

- Candidate versus initializer: mean gain at least five points, positive paired
  95% lower bound, and nonnegative mean change for each warm-base seed.
- Candidate versus zero-scalar control: positive paired 95% lower bound.
  This comparison is expected to duplicate the initializer comparison.
- Per seed, relative to initializer, partner-overcall and missed-finish rates
  may increase by at most 0.02; team-first-out may decline by at most 0.02.
- Candidate versus teacher reference: positive paired 95% lower bound and
  nonnegative mean change on each seed.

Only an unchanged candidate passing **all** gates proceeds to **1,000 fresh
mirrored confirmation pairs per seed**, with all four policies and the same
decision rule. Passing learner-relative gates but failing the teacher-reference
gate is at most a representational improvement, not a stronger-than-reference
or promotable result; it does not trigger automatic confirmation. Failed gates
require a retrospective, never extension of an already inspected evaluation.
The missed-finish guard remains a pragmatic diagnostic; do not add a forced
finish or other strategy override to satisfy it.

This isolates the learned scalar against a frozen warm base. It cannot identify
the causal effect of freezing versus the previous jointly trained experiment
because datasets, base trajectories and evaluation decks differ. A lower
training objective is not proof of improved games or optimal Tichu strategy.

## Scope and deadline

Keep all artifacts, source copies, data and evaluation namespaces separate from
completed studies. No human records, production changes or automatic deployment
are authorized by this research protocol. New data generation and calibration
stop at **November 26, 2026 13:46:24 KST**; prepared evaluations may finish
afterward. Record actual checks and outcomes without rewriting the decision
rule around a favorable result.

## Execution and outcome — November 26, 2026 06:12 KST

The preregistered comparison is complete under
`.research-private/structure-calibration-2026-11-26/{launcher.json,source,study}`.
The frozen protocol/source copy remains unchanged; this section records the
outcome after evaluation. Do not restart this completed study.

The fresh dataset contains 4,096 groups from 1,026 source rounds, split into
3,288 training and 808 heldout groups with all seven declaration contexts.
All 31,646 candidate feature values were independently recomputed without a
mismatch. The two calibrated coefficients are -1.0640221834 and -1.0793128014.
The warm base tensors remain exactly unchanged, and the training-only solver
used 21,743 non-teacher terms per model. No model or coefficient was selected
using heldout diagnostics or game scores.

| Measure                                         | Seed 84211 | Seed 52793 |
| ----------------------------------------------- | ---------: | ---------: |
| Heldout teacher top-choice agreement, control   |     59.16% |     58.91% |
| Heldout teacher top-choice agreement, candidate |     71.41% |     70.30% |
| Heldout expected hinge, control                 |    0.04815 |    0.04983 |
| Heldout expected hinge, candidate               |    0.03376 |    0.03449 |
| Paired game-score change versus initial         |     +31.76 |     +19.28 |
| Missed-finish rate change                       |   -6.14 pp |   -3.75 pp |
| Team-first-out rate change                      |  +14.26 pp |  +12.50 pp |
| Partner-overcall rate change                    |   +0.72 pp |   +0.55 pp |

All 4,096 development games completed. Candidate minus initializer/control is
**+25.52 points**, paired 95% interval **+11.41 to +40.00**. Both seed changes
are positive, and all behavior guards pass. Initial and control have exactly
identical records in 1,024 games; these duplicate records are an integrity
check, not extra independent evidence.

Against the same-adapter teacher reference, however, the change is **-42.59
points**, interval **-55.82 to -28.91**; both seeds are negative (-42.42/-42.75).
The learner-relative gate passes but the reference gate fails. Final status is
`needs_revision`, with **no confirmation and no deployment**. This is evidence
for a useful learned residual coefficient on these frozen bases, not evidence
of a stronger-than-teacher or human-team policy. Cross-study gains cannot isolate
the causal effect of freezing because the datasets and evaluation decks differ.

Verification includes 109 Python tests, 198 JavaScript and 72 UI tests,
Ruff/format/syntax, npm check/build/format, and an independent exact-rational
solver oracle on 1,000 random cases plus analytic edge cases. An actual MPS smoke
completed 112 games and four fits. A separate 28-game MPS parity audit verified
2,238 decisions/7,930 candidate rows: initial/control score differences and
candidate score-formula errors were zero. Its 14 matched trajectory pairs were
identical. Full-study independent audit passed all 44 source/input/model/split/
record/selection checks (36 launcher and 34 study source hashes).

Private aggregate evidence: `independent-launch-audit.json`,
`independent-feature-audit.json`, and `study/study.json`. Earlier solver, smoke
and inference checks live in `calibration-solver-review-2026-11-26/`,
`structure-calibration-smoke-2026-11-26/` and
`calibration-parity-2026-11-26/`. Preserve all artifacts. Diagnose remaining
choice errors before designing any fresh follow-up; do not refit against this
opened evaluation or silently increase its sample size.
