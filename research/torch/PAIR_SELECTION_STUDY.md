# Counterfactual pair selection comparison

Reviewed November 26, 2026. This is the next isolated hypothesis after the
[anchor-strength study](ANCHOR_STUDY.md). Consult [STATUS](../../docs/STATUS.md)
for actual execution paths and results. No playing-strength improvement has been
established by this design or its engineering checks.

## Evidence and hypothesis

Weakening the strategy anchor from 0.25 to 0.0625 reduced development game score
versus its matched control by 14.82 points (95% interval −27.25 to −2.66). Lower
regression error did not establish better choices. Keep the original 0.25 anchor
for this comparison; do not weaken it again based only on gradient conflict.

A read-only audit reconstructed the frozen generator's sampled states from the
first 160 source-round indices, retaining **training-split rounds only**. It found
528 sampled focal-seat decisions:

- Mean number of legal options: 7.59.
- The uniformly selected pair included the heuristic's chosen option in 283 of
  528 decisions (53.6%).
- With more than eight legal options, only 19 of 153 pairs (12.4%) included that
  option.
- The existing `imitationExample` mapping, including Phoenix classification,
  found the heuristic action in every candidate set.

The audit is descriptive coverage evidence, not evidence that the omitted action
was best. Its aggregate record is
`.research-private/anchor-2026-11-26/study/pair-coverage-diagnostic.json`.

The hypothesis is that comparing two arbitrary alternatives spends too much of
this small dataset on choices unrelated to improving the preserved policy.
Including the heuristic choice in each pair may provide more relevant examples
of when to follow it or choose another action. Its actual rollout can still lose:
never label the heuristic option as the winner merely because it was selected.

## Matched intervention

- Control: two distinct uniformly sampled legal options.
- Candidate: the frozen heuristic's selected legal option and one uniformly
  sampled distinct alternative. Randomize which side contains the heuristic
  option so the label position does not reveal its source.
- Both modes use the same fresh source namespace, source-round seeds, sampled
  pre-action states, public history and frozen continuation policy. Pair
  selection must not change reservoir sampling or subsequent source states.
  Record a full pre-action state/history sampling fingerprint in each generator
  summary and require matching fingerprints before fitting. Also verify public
  contexts, special-card presence and source-round split indices. Fingerprints
  are metadata only; hidden state never enters the network input.
- Produce 4,096 comparison pairs per mode, with at most four retained states per
  source round. Branch each action from the same state and keep the actual final
  acting-team score difference divided by 1,000. Retain ties, small gains,
  negative differences and cases where the heuristic loses.
- Use the same source-round 80/20 partition and sample indices in both modes.
  Both datasets must contain all seven declaration contexts; record split
  coverage. These are new synthetic data, not the previously inspected dataset
  or any opened final-test games.
- Keep the relative objective `((Qa - Qb) - (Ga - Gb))² / 4`, anchor coefficient
  0.25, 128 updates, batch 256, learning rate 0.0003, both warm initializers
  (84211 and 52793), their Adam state and 32,000 strategy anchors unchanged.
  Compare minibatch and anchor sampling hashes. Only pair selection changes.
- Models receive the acting hand and public features. Simulator hidden hands may
  affect synthetic terminal rewards but must never enter the network input.

## Evaluation and safeguards

Evaluate initial, control and candidate on 256 fresh mirrored deck pairs per
initial-model seed. Match opponents, declaration contexts, seats and decks
within each seed, and use independent deck namespaces between seeds.

Retain the existing qualification requirements: candidate-versus-initial mean
improvement of at least 5 with a positive paired 95% lower bound; positive
candidate-versus-control lower bound; nonnegative initial improvement for each
seed. Per seed, partner-overcall and missed-immediate-finish rates may increase by
at most 0.02, and team-first-out may decline by at most 0.02. These behavioral
limits are pragmatic safeguards, not statistical guarantees.

Only a qualifier proceeds unchanged to 1,000 fresh mirrored confirmation pairs
per seed under the same gates. This is new-deck confirmation of the same trained
models, not an additional independent training seed. Fit error or sampled pair
accuracy alone cannot qualify a candidate. There is no forced winner or automatic
production deployment.

The two fit reports describe different pair distributions. Do not compare their
own heldout errors or accuracies as if they were matched. For retrospective
ordering diagnostics, evaluate both models on the same uniform heldout rows,
and optionally both on the same focused heldout rows. Their source-round groups
are excluded from training in both arms. Matched game results remain primary.

Required engineering checks include distinct options, teacher inclusion, randomized
orientation, canonical Phoenix/pass mapping, equal source-state sampling between
modes, source-round split alignment, reward-sign reversal under A/B swap,
unchanged hidden-hand privacy, optimizer/RNG resume and a small actual MPS run.

## Boundaries and remaining limitations

The neural action adapter currently chooses a Dog recipient by fewest remaining
cards and requests rank 14 for Mahjong. The heuristic instead prefers a calling
teammate for Dog and may wish for a rank received in exchange. Among the 528
sampled teacher choices above, five were Dog (four recipient mismatches) and seven
used Mahjong (five wish mismatches). These small counts identify an adapter gap;
they do not measure its performance effect. **Keep that adapter identical in both
arms** so this experiment isolates pair selection.

Declaration, exchange and collection decisions remain heuristic. The learned
choice is play/pass. Representative action enumeration and a single fixed
continuation remain limitations, and including the heuristic action does not
make the rollout target an optimal value or a correct hidden-state belief.

Preserve all previous sources, runs, weights and results. Use a new frozen source
and output directory. New generation and gradient updates stop at the unchanged
**November 26, 2026 13:46:24 KST** deadline; pending evaluations may finish afterward.

## Execution and engineering checks

Launched November26 at00:57 KST. Private root:
`.research-private/pair-selection-2026-11-26/`, with`launcher.json`, frozen`source`,
output`study`, and`study/study.json`. Supervisor15968/caffeinate15969; generation
uses two owned CPU processes, initially15973/15974. Read the pointer's`childPids`
map rather than assuming one generator. Existing four long learners continue.

The two generators share source namespace and seed but write separate datasets.
Their manifests bind dataset and emitted full source-state/history fingerprints.
Alignment verifies the fingerprints, source-round splits, public context and own
special-card presence before fitting. Generator failure cancels and reaps its
sibling; partial evidence is retained. Each fit uses the common split namespace
and matched index/anchor draws; its dataset hash differs intentionally.

Actual MPS smoke completed four4-update arms and84 games. Both datasets had112
pairs from28 identical source rounds, split88/24, and identical source hashes.
Within each model seed the batch hashes matched and the objectives/anchor0.25
were identical. Uniform default output matched the older frozen generator in all
seven declaration contexts. These are engineering checks, not playing evidence.

## Completed review — November 26, 01:55 KST

All 3,072 development games completed. Independent review reproduced source,
initializer, weights, checkpoint, dataset and schedule hashes and the selection
decision. Focused minus initial was **+35.36** (95% interval 22.40 to 48.66), but
focused minus uniform control was **+5.59** (−5.35 to 16.72). All team-behavior
guards passed. Status is `needs_revision`; no confirmation or deployment occurred.
Focused absolute game margin was −37.95, so this is not evidence of superiority
over the evaluation opponents. All seven scenario-specific differences from
control had intervals containing zero; none warrants targeted tuning.

On the same 760 uniform heldout rows, non-tied ordering accuracy for seed84211
was initial53.28%, control54.87%, focused54.87%; for seed52793 it was54.47%,
53.08%,53.88%. The focused datasets had834 training and190 heldout source rounds
with no overlap. Comparing saved checkpoints on the same focused heldout rows:

- Seed52793, step16 to128: training ordering56.93% to57.88%, heldout54.02% to52.61%,
  heldout relative MSE0.00669 to0.00680.
- Seed84211, step32 to128: training56.72% to57.37%, heldout54.82% to54.62%,
  heldout relative MSE0.00649 to0.00660.

These are retrospective diagnostics, not an instruction to select an earlier
checkpoint. They suggest a generalization plateau; they do not prove classic
overfitting. Strategy-anchor agreement remained83.59%/83.07%, above the
initial83.21%/82.49%, and predicted gaps showed mild shrinkage, not collapse.
The private `study/common-outcome-diagnostic.json` preserves aggregates and
trajectories. No further updates or evaluation expansion will reuse this study.

The next isolated hypothesis is more independent source situations at fixed
optimizer exposure: [data diversity comparison](DATA_SCALE_STUDY.md).
