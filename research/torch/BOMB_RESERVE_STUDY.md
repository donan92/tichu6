# Frozen-policy remaining-bomb scalar calibration

Preregistered November 26, 2026, before generating this study's data or opening
its game evaluations. This follows the completed
[residual scalar calibration](STRUCTURE_CALIBRATION_STUDY.md). It tests one
additional representation against that complete frozen policy. It is an
initializer-repair experiment based on teacher imitation, not a claim to learn
a policy stronger than the teacher.

## Training-only evidence and limitations

The preceding calibration improved against its initializer but still trailed
the same-adapter teacher reference and failed promotion. Its remaining-error
audit is retained in the private
`structure-calibration-2026-11-26/residual-error-diagnostic.json`. The evidence
below uses only the **3,288 training decisions from 824 source rounds**, with
the two completed models based on warm seeds 84211 and 52793. The 808 heldout
decisions were reported separately and were not used to choose this hypothesis.

- On 208/210 decisions, the teacher's selected action left at least one legal
  bomb in its remaining hand while the calibrated model's action did not. The
  reverse occurred on only 4/5 decisions.
- On 105 decisions per model, the teacher passed while the model played a
  bomb. All occurred among 2,718 nonurgent decisions; none occurred among the
  570 decisions with an unfinished opponent holding one or two cards. This
  urgency definition does not prove the other uses were strategically wrong.
- The effect has limited reach among equal-residual-feature errors. Of
  645/651 teacher disagreements with equal teacher/model residual-play values,
  bomb retention separated only 32/28 in the proposed direction, with 0/1 in
  the reverse direction. Total teacher disagreements were 935/951.
- There is a concrete tradeoff: on 139 decisions per model, the model already
  matched a teacher action that used up its remaining bomb while another legal
  action would have preserved one. A blanket rule to keep bombs could damage
  these choices.

These are correlated decisions on the same source groups and two fixed model
instances. Do not pool the two seeds as independent observations, treat teacher
agreement as strategic ground truth, or infer a game-score benefit from these
counts. In particular, there is no forced bomb prohibition, urgency override,
handwritten bonus, or positive-sign constraint in this experiment.

## Frozen policy and one added feature

For each seed, restore the **completed calibrated 222-input policy**, including
both its original 221-input network and its learned residual-play coefficient
(approximately -1.064022 and -1.079313). Bind the exact upstream completion,
report and weights artifacts to the new manifest; preserve them unchanged.
The new initializer is this full policy, not the original warm network.

Append one binary feature as column 223:

```text
psi(row) = 1 if the canonical remaining own hand contains any legal bomb
           0 otherwise
Q_new(row) = Q_frozen_222(row[0:222]) + v * psi(row)
```

Reconstruct the remaining hand from the same existing own-hand feature counts
used by the canonical residual-play feature. Detect at least four ordinary
cards of one rank or at least five distinct consecutive ranks of one suit,
and cross-check this count-based calculation against the shared engine's legal
bombs in tests. Four cards may be selected from a larger same-rank holding;
Phoenix cannot manufacture a bomb. Empty remaining hands have value zero.
This means a bomb is present in the residual hand, not that it
would beat the current table combination or be wise to use immediately.

The feature uses only information available to the acting player. It adds no
opponent cards, future cards, exchange secrets, rollout targets or hidden-state
inputs. Keep all existing 222 columns, legal-option ordering, canonical Phoenix
labels and teacher choices unchanged. The existing residual coefficient and
every network tensor stay frozen throughout calibration and evaluation.

Control fixes **v = 0**; candidate learns only **v**, unrestricted in sign.
There is no base optimizer, extra epoch schedule, learning rate, manual feature
scale, or refit of the previous residual coefficient.

## Fresh data and exact training objective

Generate **4,096 fresh teacher-generated full-option groups**, with at most
four retained decisions per source round and all seven declaration scenarios.
Use a new namespace, independent of previous audit, training, heldout,
development and confirmation namespaces. Both seeds and arms use identical
data, teacher labels and an approximately 80/20 **source-round** split. No
source round may cross the split. Keep float32-identical base options
deduplicated and require at least two distinct candidate rows per group.

Bind dataset bytes, source-state fingerprints, feature schema, labels, exact
split indices and all source/runtime hashes. The new data are not an extension
of the already inspected preceding study. Retain private exclusive publication,
bounded payloads, deadline handling and no-overwrite behavior.

For G training groups, teacher index t, and n_g unique options in group g,
minimize the same expected uniformly sampled negative hinge:

```text
L(v) = (1 / G) * sum_g [ (1 / (n_g - 1)) *
         sum_{j != t} max(0, 0.1 - Q_frozen_222(t) + Q_frozen_222(j)
                              + v * (psi(j) - psi(t))) ]
```

Compute fixed scores using the **entire frozen 222-input model**, including
its residual coefficient. Each group has equal total weight, irrespective of
its number of options. Do not include the teacher in its own negative set,
choose only hard negatives, add reward labels, or reweight bomb examples.

Reuse the existing exact one-dimensional solver. Interpret the finite float64
term coefficients as exact binary rationals; preserve exact knot ordering,
slope signs and flat intervals. Choose the minimizer nearest zero over the
complete minimizer interval or ray. Among finite neighboring float32 values,
use the training objective only, then smallest absolute value and the existing
deterministic final tie rule. Constant losses, zero slopes, signed zero,
plateaus, rays and nonfinite/unrepresentable failures retain their tested
behavior. Do not introduce an epsilon, arbitrary search range or manual sign.

Report continuous and exported coefficients, exact/readable minimizer interval,
surrogate objective, rounding difference and actual float32 inference metrics.
Exactness concerns the represented-coefficient surrogate, not ideal real-valued
network arithmetic. Heldout rows and game outcomes cannot affect the solution,
rounding, tie breaking or model selection.

## Contracts and prelaunch checks

- Preserve existing 221/222-input defaults, model loaders, actor behavior and
  completed study contracts. The 223-input path must be explicit and versioned;
  reject wrong widths, invalid binary values, wrong feature modes and silently
  missing frozen residual heads. Reuse the common solver and driver instead of
  maintaining copied calibration algorithms.
- Bind the upstream completed calibration's report, completion marker, model
  hash and original initializer provenance. Reject incomplete, corrupted,
  mismatched-seed or altered upstream artifacts. Preserve the fixed network and
  old residual coefficient bitwise in each exported artifact and on reload.
- Verify feature semantics using rank bombs, more than four same-rank cards,
  straight flushes, near misses, Phoenix, special-only and empty hands. Compare
  against the shared engine on real candidate rows and verify invariance to
  irrelevant hidden-card identity and physical-copy aliases.
- Prove coefficients use the frozen 222-input score rather than only its base
  network. Verify unequal-option group normalization, exact candidate/control
  input and coefficient hashes, and that perturbing valid heldout rows leaves
  the fitted coefficient unchanged.
- Verify zero-head predictions and complete trajectories match the previous
  calibrated initializer, on the actual scoring device. Verify nonzero-head
  score formula, exports/reloads and batched float32 inference. Report added
  feature and inference overhead separately from gameplay performance.
- Test read-only completed resume, strict changed-contract rejection,
  incomplete/deadline publication, source/hash validation and absence of writes
  to upstream studies. Run a bounded end-to-end smoke covering all four policies
  before the fresh full comparison.

After freezing the result, report train/heldout expected hinge, teacher
top-choice agreement, corrected/worsened choices, head-only argmax changes,
equal-psi limitations and bomb-use/retention strata. Include legitimate bomb
uses and immediate-finish opportunities so retention gains do not conceal
over-conservatism. These diagnostics do not replace the game gates or authorize
refitting on the inspected dataset.

## Four-policy game evaluation and unchanged gates

Evaluate **256 fresh mirrored deal pairs per seed**, controlling three team
seats. Use the same deals, orientations, seven declaration scenarios and
baseline/production/calls opponent mix within each seed, and independent deck
namespaces between the two seeds. Compare:

1. The preceding complete calibrated initializer.
2. The same initializer with the new zero bomb head.
3. The same initializer with the newly fitted bomb head.
4. The frozen teacher-choice reference through the unchanged learner ancillary
   adapter.

Initializer and zero-head control must have identical complete game records.
Their duplicate labels are an integrity check, **not independent baselines**.
The two fixed warm-base lineages are the only conditional model instances;
deterministic scalar calibration does not create additional training seeds.
The teacher reference retains the same Dog/Mahjong adapter used previously and
is not the full native heuristic policy. Declarations, exchange, collection,
turn timing and all gameplay rules stay unchanged across arms.

Retain every existing gate:

- Candidate versus initializer: mean gain at least five points, positive
  paired 95% lower bound, and nonnegative mean change for each seed.
- Candidate versus zero-head control: positive paired 95% lower bound. This
  intentionally duplicates the initializer comparison when integrity holds.
- Per seed versus initializer: partner-overcall and missed-finish rate
  increases at most 0.02; team-first-out decline at most 0.02.
- Candidate versus teacher reference: positive paired 95% lower bound and
  nonnegative mean change for each seed.

Only an unchanged candidate passing **all** gates proceeds to **1,000 fresh
mirrored confirmation pairs per seed**, evaluating all four policies under the
same rule. Failure prompts a retrospective without extending opened evaluation
seeds, weakening a guard or choosing a different coefficient. Learner-relative
gain with a failed reference gate is at most representational repair, not a
stronger-than-reference or promotable policy; it triggers no confirmation.
Do not force finishing or prohibit bombs to make a guard pass.

This comparison isolates the new scalar against the complete fixed predecessor.
It does not isolate why earlier training failed or demonstrate a generally
optimal reserve-bomb strategy. A lower imitation loss does not prove a better
game policy, and success on these two lineages is not human-team validation.

## Scope and deadline

Use separate private source copies, data, manifests and evaluation namespaces.
Keep the original four long-running learners and all completed studies
unchanged. No human records, production edits or automatic deployment are
part of this study. Stop new data generation and calibration at
**November 26, 2026 13:46:24 KST**; prepared evaluations may finish afterward.
Record actual validation and outcomes without changing these decision rules
after seeing results.

## Prelaunch validation — November 26, 2026

The prior completed calibration's training-only diagnostic supported this
specific test, with independent design review. The implementation reuses the
existing exact scalar solver, calibration driver and paired evaluator through
explicit bomb modes; the previous modes retain their defaults. Review found an
upstream-provenance gap between wrapper creation and publication. The fitter
now rechecks the prior report, completion marker, original initializer, weights
and anchors at entry, completed resume and immediately before publication.
Mutation tests verify that no completed artifact is published after a change.

Validation passed: 129 Python tests, 207 JavaScript tests and 72 UI tests;
Ruff/format/syntax, npm check/build/format. The local socket regression needed
permission for Unix sockets; it passed when run with that permission. No game
server or browser protocol was changed by this research work.

The actual MPS smoke at
`.research-private/bomb-reserve-smoke-2026-11-26/` completed 112 groups, four fits
and 112 games. Both seeds' initializer/zero-control records are identical.
Its small game result is not an efficacy decision and is not reused in the
full study. Frozen source and the preregistered document remain unchanged.

A separate read-only MPS audit compared the frozen previous 222-column actor
and calibrated model with the new 223-column zero-reserve model/actor over
28 games, 1,818 decisions and 6,728 candidate rows. Inherited tensors, GPU scores,
public decision transcripts and final score/behavior/call results match exactly.
A nonzero coefficient used only as a formula probe has error zero. Recomputing
the previous study's 21,743 training coefficients and exact solver result also
matches the previous committed value. This audit performed no model fitting.
Private evidence: `bomb-parity-2026-11-26/actual-mps/summary.json`.

## Full outcome — November 26, 2026

The full frozen comparison is complete at
`.research-private/bomb-reserve-2026-11-26/`. Its final status is
`needs_revision`; preserve it and do not restart it. The 4,096 fresh groups
cover 1,025 source rounds, split into 3,261 training and 835 heldout groups.
All 31,086 rows independently match the engine's bomb presence and the
unchanged residual-play feature. The learned reserve coefficients are
0.1055721343 and 0.1009875312; all inherited weights and residual coefficients
remain exactly unchanged.

| Measure                                                | Seed 84211 | Seed 52793 |
| ------------------------------------------------------ | ---------: | ---------: |
| Heldout teacher top-choice agreement, control          |     71.38% |     69.46% |
| Heldout teacher top-choice agreement, candidate        |     74.13% |     71.26% |
| Heldout expected hinge, control                        |    0.03337 |    0.03424 |
| Heldout expected hinge, candidate                      |    0.03086 |    0.03200 |
| Paired game-score change versus calibrated initializer |     +33.87 |     +16.95 |
| Partner-overcall rate change                           |   -0.23 pp |   -0.23 pp |
| Missed-finish rate change                              |   +0.17 pp |   +1.24 pp |
| Team-first-out rate change                             |   +2.73 pp |   +3.13 pp |

All 4,096 games completed. Against the frozen calibrated initializer and its
identical zero-head control, the candidate improves **25.41 points**, paired
95% interval **14.67 to 36.20**. Both seed changes and all behavior guards pass.
This is a second, separately tested incremental gain. Do not add it to the
previous study's 25.52-point gain to invent a cumulative paired estimate:
those experiments use different evaluation decks.

The same-adapter teacher reference still leads by **18.18 points** (candidate
minus reference 95% **-31.13 to -4.95**; seed changes -11.58/-24.79). The full
reference gate therefore fails. There is **no confirmation or deployment**.
This repairs a measured weakness in the learner without establishing teacher
superiority. Initial/control 1,024 identical game records are duplicate
integrity checks, not independent observations.

Independent audit passed all 47 checks, including 41 launcher/39 study source
hashes, exact smoke-source identity, upstream provenance, every binary/phi row,
frozen inherited tensors, fit/input/split/publication contracts, complete
records and independently recomputed selection. Evidence:
`independent-launch-audit.json` in the private study root. Preserve the
preregistered frozen source and all successful and failed artifacts.
