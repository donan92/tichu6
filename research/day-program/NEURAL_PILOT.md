# Neural card-choice pilot, registered before generation

Separate development study within the active one-day program. No old final
deals or human logs are used. This tests card-choice action values, not just the
previously unsuccessful Small declaration head. It is not a production release.

## Data and observation

Reference: the **valid sampled** seed-202611291 generation-8 compact candidate,
frozen in the private `neural-reference.json`. Its development result was the
best sampled-candidate team margin among the first compact pilot's checkpoints,
with mixed mean win rate above 50%. This is a data policy, not a confirmed winner.
Never use an unbounded raw-mean candidate. Record reference and source SHA256.

Engineering smoke uses a separate namespace and is excluded from training.
Initial TRAIN: 4,096 synthetic game groups; validation: 1,024, disjoint namespaces
`day-choice-pilot-train-20261129` / `day-choice-pilot-validation-20261129`.
Round position cycles 1–8, following actual engine matches up to that round or
the final earlier round. Never invent the score context. Four equally represented
policy mixtures: incumbent-only, compact-only, compact team and compact individual.

Reservoir sample at most two chooser decisions from each of four disjoint strata:
any active declaration, bomb available, ordinary response, ordinary lead. A
decision contains the reference action plus up to three uniformly sampled other
chooser actions. Each branch uses the same complete synthetic state, continues
with the same frozen mixture to round end, and records terminal team margin.
The reference branch must exactly recover the original trajectory's final margin.
The chooser's existing tactical candidate restrictions remain: this does not
learn exchange/declaration/pass eligibility or enumerate all physical plays.

401 finite seat-relative features: own/remaining face counts, natural rank/run
structure, two remainder estimates, action shape, public counts/calls/finish/
passed/top/scores/wish/pile, previously played cards and own sent exchange cards.
No opponent hand contents, other exchange choices, identities, credentials or
future events. `captured` contains already-public played cards; encoding is
restricted to play phase. Poisoned-access tests enforce the privacy boundary.
All labels may use simulator hidden states, never policy input.

Data is grouped by entire deck stream, split before generation, hash-verified,
stored in bounded compressed shards and loaded into contiguous RAM tensors.
Audit first four game groups per split with full deterministic replay and
independent feature checks; include all rows/strata in finite/count checks.

## Learner and selection

PyTorch MLP 401→256→128→64→1, tanh hidden layers; seeds 202611293/202611294.
TRAIN-only feature standardization (standard deviation floor 0.05); outcomes
scaled by 400 points. AdamW learning rate 0.0003, weight decay 0.0001, gradient
norm cap 5, batch 1,024 groups. Loss is within-group action-difference MSE plus
0.25 absolute-return MSE. All groups are weighted equally; padded choices masked.
No imitation penalty forces the reference strategy to remain optimal.

64 epochs, snapshots at 8/16/32/64. Record training/validation loss, restricted
choice advantage, action changes, throughput, RSS and MPS allocated memory.
Use real MPS after an actual update benchmark; CPU comparison uses two threads.
When the combined TRAIN/validation tensors fit within 4 GiB, keep them on MPS
across epochs to avoid repeated host indexing and transfers. Otherwise use bounded
batch transfers. This changes data movement, not model/labels or selection.
Later inference/selection thresholds 0/5/10/20 points are DEVELOPMENT only.
Full-match development evaluation, mixed teammates and runtime latency are
required: improved MSE or four-option choice score is not proof of stronger play.
Freeze any data-size/architecture extension as a new development stage, keeping
pilot outcomes and failures. Independent final confirmation remains unopened.

## Resources and stop conditions

Use 16 CPU actors for data-only generation and at most 14 actors plus two learner
CPU threads when concurrent. Keep the original immutable run snapshots. Stop
on illegal actions, source/data hash mismatch, nonfinite values, 2,000-action
round cap, insufficient disk or global training deadline. Measure actual
generation/fit bottlenecks before scaling. Respect the main PLAN's RAM/disk
headroom and final-three-hour release reserve.
