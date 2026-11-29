# Bounded omitted-action probe, registered before real generation

The complete 27-policy curriculum comparison did not establish an improvement
beyond the retained natural model. Keep **seed 202611296 / epoch 4 / threshold 10**
as the working continuation policy. This probe measures where its pre-chooser
pass/bomb gates leave potential value; it changes no production rule or guard.

## Frozen experiment

Use 256 fresh mirrored **round pairs** per scenario (natural, one forced legal
Small call, one forced legal Large call): 1,536 original rounds. Namespace prefix
`day-omitted-opportunity-20261129-v1`, separate scenario suffixes. No final deals.
Three retained-model bots oppose three incumbent bots; swap teams on each deck.
Other declarations are disabled only in forced-call scenarios. Calls remain real
engine actions, not state edits. This is not a study of when to declare.

On candidate-team on-turn decisions, maintain one uniform reservoir per category
and mirrored side: pass instead of a nonfinishing play, pass instead of finishing,
play over a teammate currently yielded to, use a preserved bomb instead of a
pass, or use a bomb removed from the invoked chooser. Categories are separate
strata, not a frequency-weighted estimate of all decisions. No off-turn bombs.

For each retained state, replay the exact reference action and at most two omitted
alternatives. For a single alternative use it; otherwise select the highest
existing neural score using own/public features and one uniformly sampled distinct
alternative. Select before seeing outcomes. Continue every branch with the same
retained/incumbent team policies through the end of the round. Assert that the
reference branch's team margin equals the original round. Keep first finisher,
call values, moves, public features and every outcome, including harmful choices.

The existing 401-dimensional encoder already has a pass kind, but its prior
training did not include pass choices. Do **not** infer that its pass predictions
are calibrated. It ranks card alternatives only; a sole pass requires no ranking.
The action adapter preserves the current private-receipt wish and Dog-target
metadata, with engine legality and exact reference-action parity tests.

## Analysis and limits

After successful process exit and complete manifests, verify source/model hashes,
all shard hashes and aggregate arithmetic; regenerate the first two paired games
per scenario (six pair replays). Report first-proposal mean margin change,
uniform-other mean change, harmful-first-proposal frequency, any-better frequency
and hindsight-best gain. Bootstrap whole mirrored deck pairs (5,000 draws,
seed 20261129), ratio of sums for strata with missing events. Never count a missing
category as a zero-valued decision. All intervals are exploratory development
intervals, not corrected for multiple categories.

Hindsight-best gains use the simulator's complete hidden state and are optimistic
opportunity estimates, **not deployable policy improvement**. A usable learner
must choose using public observations, fresh TRAIN/validation game groups and
separate full-match comparisons. These probe data are diagnostic, not training.
Do not remove all guardrails or deploy from positive hindsight maxima alone.

## Resources and engineering gate

Freeze the runtime, exact model and compact reference hash. Run 16 actors after
curriculum comparison has exited, never alongside another full actor pool. Use
bounded four-pair shards, an exclusive output directory, persisted checksum
manifest, 40 GiB process RSS ceiling, 80 GiB free-disk floor and two-hour deadline
capped by the global training cutoff. Terminate actors on failures. Preserve
partial failures explicitly; do not call them completed evidence.

Before the real run: unit tests cover all five categories, authoritative legality,
unchanged actual traces, direct/fast-history equality, reference continuation
identity, forced declarations and clustered missing-stratum statistics. Run a
separate real-model six-pair engineering smoke and complete analysis/replays. Its
namespace and output must differ from the real probe; it is not model-quality
proof. Full repository checks are required for the saved checkpoint.
