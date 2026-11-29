# More distinct game groups, shorter training: registered extension

The first pilot used 22,512 training choices from 4,096 game groups. Both seeds
overfit: validation loss rose from about 0.093 at epoch 8 to 0.146–0.150 at epoch
64 while training loss fell. Early restricted-choice advantage was small and
seed-sensitive; full-match development remains separate and pending. Extending
epochs on that dataset is unsupported. This stage tests **more distinct games**,
holding features, reference mixtures, labels, loss and network size constant.

- 65,536 fresh TRAIN games, namespace `day-choice-scale-train-20261129`.
- 8,192 fresh validation games, namespace `day-choice-scale-validation-20261129`.
- Same frozen generation-8 sampled compact reference as the pilot, with the
  original four incumbent/compact policy mixtures. No pilot/final game reuse.
- Same 401 features, 401→256→128→64→1 tanh network, AdamW 0.0003/0.0001,
  1,024-group batches and paired-MSE + 0.25 absolute-MSE objective. No augmentation
  assumes that deterministic reference policies are suit-permutation invariant.
- New seeds 202611295/202611296. At most 16 epochs; snapshot 1/2/4/8/16 to detect
  early overfitting missed by the initial pilot's first epoch-8 snapshot. Selection
  remains DEVELOPMENT; independent final confirmation remains unopened.
- Same group/namespace separation, source/reference hashes, replay audits,
  independent face/context checks and JS numeric parity for every snapshot.

Use the verified research archive pruning. Every authoritative transition except
old presentation archives, full-match traces, choice rows, actions and outcomes
matched. A reversed-order 16-game benchmark repeated each mode twice and measured
2.31× throughput with identical 43,309 moves / 314 branches per repeat. This
optimization does not change production state/history or game rules.

Start with 14 actors while the two-actor first neural development evaluation
continues (combined CPU actors ≤16). Once that finishes, use spare cores for useful
independent research rather than restarting a healthy generator. MPS fitting uses
two CPU threads and caches ≤4 GiB of prepared tensors. Respect memory/disk limits
in PLAN; do not fill RAM simply to raise utilization. The stage has a four-hour
from-program-start deadline, and the program's final-three-hour reserve remains.

This is not a rescue of a failed final TEST: both earlier datasets are development
only and the quantity hypothesis is frozen before this new data is generated.
If larger-data early models still fail full-match development, examine reward/
observation/continuation bias before another scale-up. Do not deploy a neural
model merely because GPU training and portability succeeded.
