# Fixed-compute source-data diversity comparison

Reviewed November 26, 2026. This protocol follows the completed
[pair-selection comparison](PAIR_SELECTION_STUDY.md). Consult
[STATUS](../../docs/STATUS.md) for current execution paths and outcomes. The prior
candidate improved over its initializer, but did not establish superiority over
its matched control and was not selected or deployed.

## Evidence and hypothesis

The focused-pair candidate changed game score by +35.36 points versus initial
weights (95% interval 22.40 to 48.66), and +5.59 versus uniform-pair control
(−5.35 to 16.72). All existing team-behavior guards passed, but the control
comparison did not qualify. This is an encouraging development result, not proof
that focused pairs produce a better playing model.

Common heldout diagnostics did not show a consistent gain in action ordering.
The saved focused-model trajectory also gives little support for simply adding
updates on the same small dataset. For seed 52793, steps 16 to 128 increased
training order accuracy from 56.93% to 57.88%, while heldout order accuracy fell
from 54.02% to 52.61% and heldout relative MSE rose from 0.00669 to 0.00680.
Seed 84211 showed no sustained heldout improvement: 54.82% at step 32 versus
54.62% at step 128. These are diagnostic observations from previously inspected
development data, not a basis for selecting an earlier checkpoint after the fact.

There were only 834 training source rounds in that run. Its frozen strategy
anchor remained effective, and prediction gaps did not collapse. The next
hypothesis is that more independently generated source rounds, with fewer
repeated samples from each, improve generalization at the same update budget.
The experiment does not assume classical overfitting has been proven; training
and heldout target difficulty also differ.

## Preregistered intervention

- Generate one fresh fixed master dataset of **16,384 focused action pairs**.
  At most four sampled decisions come from each original round, so this requires
  at least 4,096 independent source rounds; report the actual count. Both actions
  are rolled out from the same state with the existing frozen continuation.
- Use the unchanged focused pairing: the heuristic's selected legal option plus
  one random alternative, randomized A/B orientation, true terminal acting-team
  score difference divided by 1,000. Keep ties and negative effects. Do not alter
  Dog recipients, Mahjong wishes, game rules or feature inputs in this study.
- Small-data control: the first **quarter of complete source-round groups** in
  the master dataset, using `floor(number_of_distinct_rounds / 4)`. Take all rows
  in those groups and record the resulting row limit. The expected size is about
  4,096 pairs / 1,024 source rounds, but the source-group rule takes precedence
  when a round has fewer than four sampled decisions. Never cut a round to force
  an exact row count.
- Larger-data candidate: all **16,384 pairs**. This nested design fixes the
  quarter-source control examples as an exact subset of the larger pool and
  changes only the training pool's size/diversity. The generator is stationary across round
  indices, using independent deterministic deck seeds and the same seven-context
  declaration cycle. Check actual scenario coverage in both training pools.
- Split the **full master dataset** by the same source-round hash namespace into
  approximately 80% training and 20% heldout. The control trains only on training
  rows inside its prefix. The candidate trains on all master training rows.
  Every master heldout round is excluded from both arms.
- Keep both immutable warm initializers (84211 and 52793), their Adam state,
  relative MSE objective, anchor coefficient 0.25, 32,000 strategy anchors,
  learning rate 0.0003, **128 updates and batch 256** unchanged. This is a
  fixed-compute diversity test, not a larger-data-plus-longer-training test.
- Both arms explicitly use the same quantile sampler: generate the same uniform
  draws and map them into each arm's eligible training pool. Match the uniform
  draw/anchor schedule hash. Actual selected row-index hashes should generally
  differ because the eligible pools differ; do not require their equality.
  Both arms take exactly 32,768 row draws and the same anchor draws.
- Bind master bytes, initializer artifacts, prefix limits, split/sampler settings,
  source code and runtime in immutable manifests and resumable checkpoints.
  Refuse changed inputs or partial-round prefixes. Never mutate completed or
  currently running frozen experiments.

## Common diagnostics and game evaluation

Evaluate both models on the **same full-master heldout rows**, including the
prefix and additional heldout source rounds. Report relative MSE, non-tied order
accuracy and fixed-anchor agreement. Their own training errors describe different
pools and are not directly comparable as matched performance measures. Record
actual pool sizes, source rounds, scenario coverage and sampling schedules; where
useful, reconstruct unique sampled-row/source coverage from the fixed draws.

The primary test remains actual games: initial, small-data and larger-data models
play 256 fresh mirrored deck pairs per initial-model seed. Use matching opponents,
seats, declaration contexts and decks within a seed; use independent deck
namespaces between initial-model seeds. No evaluation performs gradient updates.

Require all existing selection gates:

- Candidate versus initializer: mean improvement at least 5 and positive paired
  95% lower bound, with nonnegative change on each model seed.
- Candidate versus small-data control: positive paired 95% lower bound.
- On each seed, partner-overcall and missed-immediate-finish rates may increase
  by at most 0.02; team-first-out may decline by at most 0.02.

These behavioral thresholds are pragmatic guards, not statistical guarantees.
Only a qualifying fixed candidate proceeds unchanged to 1,000 fresh mirrored
confirmation pairs per seed under the same gates. This confirms new decks for
the same trained models, not another independent training seed. Failure requires
another retrospective rather than extending an already inspected evaluation or
selecting a favorable intermediate checkpoint. There is no automatic deployment.

## Engineering checks and limits

Test nested-prefix membership, complete-round boundaries, common heldout
exclusion, all seven scenario contexts, matched quantile and anchor draws,
finite bounded inputs, unchanged default sampler behavior for older comparison
modes, and optimizer/RNG resume. Complete a small actual MPS study before the
full detached launch. Engineering success does not establish playing strength.

The same representation and single-continuation assumptions remain. Larger
synthetic data cannot by itself repair missing information, an unsuitable target
or a policy-execution mismatch. The network still learns play/pass choices;
declarations, exchange and collection choices remain heuristic. Inputs contain
the acting hand and public information, never opponents' hidden hands. Human
records and previously opened final sets are not used.

Use new source, data, game-evaluation and output namespaces. Preserve all old
runs, weights and reports. Stop new data generation and gradient updates at the
unchanged deadline, **November 26, 2026 13:46:24 KST**; prepared evaluations may
finish afterward. Do not extend that deadline or alter production merely because
a study passes development gates.

## Execution and engineering validation

Launched November26 at01:58 KST under
`.research-private/data-scale-2026-11-26/`: `launcher.json`, frozen `source`,
output `study`, pointer `study/study.json`. Supervisor51975/caffeinate51976,
initial generator51982. Read the pointer for current children and phase.
The frozen source was copied from the tested MPS smoke, not concurrently edited
application code. All25 source hashes matched after launch.

Independent implementation and protocol reviews found no blocking issue. The
MPS smoke completed four4-update fits and84 games. Its112 master pairs contained
28 source groups, with a28-pair/seven-group control prefix. Control trained on16
rows/four groups, candidate84 rows/21 groups; both excluded the same28 heldout
rows. Quantile and anchor hashes matched, actual sample hashes differed.

An additional actual MPS check stopped after three of eight planned updates;
resuming produced exactly the uninterrupted final parameters and all three
schedule hashes. Direct CPU comparison with the previous frozen fitter confirmed
unchanged legacy weights, actual sampling and diagnostics after eight updates.
The complete Python suite has62 passing tests; Ruff, syntax and formatting pass.
These checks establish execution integrity, not a playing-strength improvement.

## Completed outcome — November26 02:42 KST

All3,072 development games completed; independent review reproduced source,
dataset, initial weights, fitted weights, checkpoints, manifest and sampler
hashes. Larger-data minus initial was+20.63 (95%8.93..32.52), but larger-data
minus small-data control was+0.20 (-10.04..10.61). Both seeds passed the behavioral
guards. Status is `needs_revision`; no confirmation or deployment occurred.

The intervention did increase actual exposure: each arm drew32,768 training
groups. Control reached3,288 unique decisions from822 source rounds; the larger
pool reached12,020/12,026 unique decisions from3,264/3,263 rounds, while the anchor
draws matched. The master had16,384 decisions from4,098 rounds. The control's
complete prefix contained4,096 decisions/1,024 rounds. Both excluded the same
3,334 heldout decisions from834 rounds.

Common heldout non-tied ordering changed from54.93% to55.24% for seed84211 and
55.45% to55.19% for seed52793. The average change was+0.022 percentage points
(source-round block bootstrap95% -0.472..0.508). Relative MSE decreased slightly,
but even650 large-return-gap pairs showed no consistent ordering improvement.
The train-versus-heldout accuracy gap narrowed without established game benefit.
Saved update trajectories also plateaued; do not extend training or select a
convenient earlier checkpoint based on these opened diagnostics.

Private `study/common-outcome-diagnostic.json` records actual sampling coverage
and common metrics. This rules out "the larger pool was never sampled" as the
explanation, but does not prove data scale can never help. Preserve the completed
study and shift the next isolated hypothesis toward multi-option decision
learning: [hard-negative imitation comparison](HARD_NEGATIVE_STUDY.md).
