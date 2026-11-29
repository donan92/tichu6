# Legal declaration coverage: registered development extension

The sealed natural-data audit found just 24 own-Large training choices and one
own-Large validation choice. This stage addresses that measured gap, rather than
extending epochs on the already overfitting natural-data model. The existing
23-policy comparison stays unchanged and its early champion remains available.

## Data specification, frozen before generation

- TRAIN: 32,768 new game groups, namespace `day-call-train-20261129`.
- Stress validation: 4,096 new groups, `day-call-validation-20261129`.
- Same compact reference artifact as the expanded natural-data study. Same 401
  observation features, legal candidate generation and actual round-margin labels.
- `declaration-v1` crosses six caller seats and Small/Large with the four policy
  mixtures and actual round positions 1–8. Earlier rounds play normally. The
  sampled round has exactly one caller; other declarations are disabled there.
- Large is declared through the engine's `grand` action using only the first ten
  visible cards. Small is declared through `tichu` immediately before exchanges,
  before any card has been played. No editing `state.calls`, forced successful
  finish, altered deal, or outcome-based hand selection is allowed.
- Calls are assigned independently of hand strength. This is deliberately a
  **stress distribution**, including bad calls, not an estimate of human calling
  frequency or a learned recommendation to call with every hand.
- Retain at most two sampled chooser decisions per caller-relative role (own,
  teammate, opponent), six per group. Uniform reservoir sampling and at most four
  action branches are unchanged. Deterministic reference continuations provide
  labels; the learner never observes hidden hands or simulated future outcomes.
- Both split manifests and shard hashes must seal successfully. Replay the first
  twelve complete groups, covering every caller seat and both declaration kinds.
  Audit all call features, call legality evidence and the 10/18 visible-card count.
  Report role coverage separately; decisions within a game are correlated.

## Training and evaluation constraints

This checkpoint authorizes **data generation only**, not automatic fit/promotion.
Before fitting, register the exact replay sampler, seeds, checkpoint schedule and
full-match comparison. Preserve natural data: initially target 75% natural / 25%
stress contribution, with train-only normalization and no validation gradients.
Use the existing natural validation separately from stress validation; never merge
them into a single headline score. Limit initial fits to early snapshots because
both larger-data seeds deteriorated after epoch 4. If changing the exact mixture,
record why before fitting and retain the non-curriculum reference.

Compare complete ordinary matches, mixed/duo teammates, and legal declaration
stress cases. Better stress loss alone cannot justify adoption. The current action
chooser does not learn when to declare; that is a separate decision problem.
Neither this dataset nor any development result opens the independent final set.

## Execution and resource bounds

`generate_day_declarations.py` waits for the current scale comparison to complete
**and its actual process to exit**, then uses 16 CPU actors. It freezes source and
reference hashes, records each generation/audit/coverage phase, and uses a two-hour
stage limit capped by the overall training cutoff. Data remains private/ignored.
Respect the existing 80 GiB free-disk floor, 120 GiB artifact cap, memory pressure
and final-three-hour reserve. Do not create a duplicate generator while waiting.
