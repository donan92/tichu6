# Corrected-scoring challenger outcome pilot

Registered November 26, 2026, before collecting or fitting this pilot. This is
stage one of [ADAPTIVE_THREE_DAY_PLAN.md](ADAPTIVE_THREE_DAY_PLAN.md), not a
production promotion. The global deadline remains November 29 16:47 KST
(1795938420); full pilot generation and gradient updates stop at the earlier
of that deadline and four hours after its launch. Already dispatched work may
finish gracefully; read-only evaluation may exceed the four-hour stage cap but
not the global deadline. No automatic
retry with a new seed, longer cap, extra updates or enlarged evaluation set.

## Motivation and limits

The corrected-scoring coverage diagnostic retained 448 decisions from 112
source rounds (56 shared initial-deal clusters). Uniform sampling selected the
highest-scored distinct alternative in 232 decisions. Under incumbent
continuation, that challenger improved conditional terminal margin over the
uniform alternative by 12.25 points, descriptive shared-deal cluster 95%
interval 1.94 to 22.48. Each separate lineage's interval included zero.
The challenger still trailed the incumbent action by 15.74 points on average,
and 83 challenger-versus-incumbent signs strictly reversed under the other
continuation. These observations justify a controlled coverage experiment;
they do not justify playing the challenger directly or claim policy strength.

No diagnostic records or previous return labels enter this pilot. Its two
initial policies were pretrained under legacy scoring; identify them as transfer
initializers, not corrected-scoring baselines with established strength.
All new outcomes and evaluations use corrected fifth/sixth-place scoring.

## Frozen implementation and data

Use the audited `coverage-scoring-v2/source` snapshot, preserving every base
file. Its engine SHA-256 is
`47789f76bb488a6c0a25ef9ffeff8d381cc62ac6db0581b065f7a3b2ab4561b9`.
Add only the challenger data adapter and study coordinator; freeze their hashes
and this protocol before generation. Verify initializer ancestry and all source
hashes before and after execution. Keep raw outcomes private. A fresh exclusive
output directory and manifest prevent accidental repetition or overwriting.

The legacy warm-initializer verifier must validate against its original immutable
source, while the corrected source is checked separately against the exact
scoring migration before and after. A coordinator-scoped synchronous adapter
restores its dependency hook and working directory on exit, including errors.
Do not edit original source hashes, weights or initializer metadata to make them
appear trained under the new rule. The first smoke stopped at this compatibility
check before any data/game/fit; preserve it and run the repaired engineering
smoke in a fresh `smoke-transfer-v2` directory and namespace. This repair changes
no sampling, objective, model, training count, evaluation count or gate.
The second smoke completed the first lineage's generation, fits and evaluation,
but failed while archiving evaluation files under incorrect names. Preserve
that attempt, correct only artifact discovery to the evaluator's actual
`evaluation-report.json` / `evaluation-manifest.json` contract, and run the full
engineering smoke in fresh `smoke-artifacts-v3`. Do not inspect smoke efficacy
to select settings or reuse these records for the full pilot.
The third smoke stopped before fitting because its seven source rounds all
hashed into one partition. Preserve that attempt. For `smoke-balanced-v4` only,
preflight the planned seven source round identifiers for both lineages before
any game: choose the first integer namespace suffix in 0..999 for which each
lineage has both train and heldout partitions. Record the suffix and partitions.
This fixture choice uses no scores, states, outcomes or fitted models. Keep
28 pairs, 256 anchors, eight updates and seven evaluation pairs per lineage.
The full pilot namespace, source-round split, counts and gates are unchanged.

Use full 223-feature initializers from completed bomb-feature reports for
lineages **84211** and **52793**. Retain both learned residual/reserve heads.
Source trajectories and continuations use the unchanged raw incumbent argmax,
with the existing three-opponent mixture, alternating team roles and seven
declaration scenarios. The application checkout's newer declaration logic is
outside this experiment.

For each lineage collect **4,096 retained source decisions**, at most four per
source round, and **32,000 separate preservation-anchor pairs**. Use fresh
lineage-specific namespaces, separate from the inspected diagnostic, smoke,
other studies and development evaluation. Stop and preserve partial output if
the bounded generator cannot complete; do not fit partial data.

At each decision define A as the raw incumbent argmax, B as the highest-scored
representative outside A's canonical float32 feature class, and C as a uniform
representative outside that class. Exact ties preserve original option order.
Both arms share the same source state, A action/return and orientation coin.
Only the alternative row/terminal return changes: **control A versus C** and
**candidate A versus B**. Continue each distinct first action using the frozen
incumbent; cache duplicates within a state, including B=C. Labels are terminal
team point margin divided by 1,000, including declarations. Preserve ties and
negative outcomes. Journal complete candidate scores/features, source identity,
choices, coin and branch outcomes so selection and pair alignment can be audited.

This remains conditional on one legal hidden world per source state, not belief
sampling. No deterministic repeat counts as an independent label. No teacher
action is relabeled as correct. Split complete source rounds into train/heldout
with the existing deterministic 80/20 hash; neither arm may split individual
decisions across those partitions. Heldout loss is diagnostic, not a checkpoint
selection or tuning signal.

## Matched fitting

Fit both arms from exactly the same initial MLP and original warm Adam state,
learning rate **0.0003**, **128 updates**, batch **256**, sampler seed **917**,
existing legacy sampling, relative-hinge objective and **initial-capped anchors
with coefficient 0.25**. Keep both calibrated scalar heads bitwise fixed.
Share anchors, source split, sample indices, anchor indices and update count.
Only the alternative input/return pair differs. Save the endpoint, not the best
heldout checkpoint. Require actual MPS execution, finite outputs, complete
ancestry, identical sampling hashes and unchanged head hashes.

The engineering smoke uses seven declaration contexts per lineage, 28 pairs,
256 anchors, eight updates and seven mirrored evaluation pairs. It tests the
full generator/fitter/evaluator, both orientations, duplicate cache behavior,
privacy and matching contracts. Its effectiveness cannot select settings. A
failed engineering check is repaired and documented before full launch; a
failed effectiveness gate must not be disguised as an engineering retry.

## Fixed evaluation and stage gate

After both complete fits, evaluate initial, control, candidate and the frozen
same-adapter teacher-choice reference on **256 mirrored pairs per lineage**:
4,096 games overall. Use distinct fresh lineage-specific development namespaces
and the frozen three-opponent/seven-declaration schedule. Within a lineage all
policies share initial deals and both team orientations. Do not reuse the
diagnostic's games. Preserve raw conditions, results, behavior and weight hashes.

Compute paired candidate-minus-initial and candidate-minus-control round-margin
changes. Average the two orientations within each deal, then use the existing
2,000-replicate stratified bootstrap (seed 917): independently resample 256
deal clusters within each lineage, then combine their means with equal weight.
This retains the fixed 50:50 lineage mixture. Report each lineage separately; these
intervals describe deal uncertainty conditional on two trained seeds, not
uncertainty across all possible training runs.

Stage-two eligibility requires **all** of:

- Candidate versus initial mean improvement at least **5 points**.
- Its paired 95% interval lower bound strictly above zero.
- Candidate versus control paired 95% interval lower bound strictly above zero.
- Candidate versus initial mean nonnegative in **both** lineages.
- All engineering, source, privacy and artifact-integrity checks pass.

Teacher comparison, declaration success, bombs, overcalls and finishing rates
are reported as diagnostics, with no tactical veto. No match-win or human-team
strength claim follows from this round-margin pilot. Passing only authorizes a
separately preregistered 6–12-hour replication with additional training seeds,
mixed teammates/opponents and complete matches. Failure closes this pilot;
preserve it and diagnose before choosing a new, separately controlled method.
There is no automatic production deployment or confirmation-set opening here.
