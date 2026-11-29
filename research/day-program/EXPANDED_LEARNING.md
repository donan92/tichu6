# Expanded outcome learner — registered before fitting

The complete warm-start study suggested that retaining the strong initialization
is more promising than fitting the recent continuation data from scratch. It did
not prove teacher anchoring or any selected snapshot superior. Keep those limits.
This study uses the independently registered tenfold parent dataset to test more
diverse outcomes while controlling destructive updates. No partial collection,
engineering data, human records or final population enters the actual learner.

## Inputs and fixed learning grid

- Require actual successful exit of expanded data session **32634**, all four
  generation/audit phases, exact **327,680 TRAIN / 40,960 validation** rounds,
  v2 namespaces, every shard checksum and no shared deal hashes. The original
  parent SHA256 remains
  `4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`, threshold 10.
- Preserve the parent's exact normalization and 401→256→128→64→1 weights.
  Save and independently verify a numerically identical initial export. Cache
  detached parent predictions once; parent parameters never receive updates.
- Two fresh minibatch seeds **202611305 / 202611306**, anchors **0 / 1**, learning
  rates **0.000003 / 0.00003**, epochs and snapshots **1 / 2**. Sixteen candidates.
  Match minibatch order across rates/anchors for each seed. Fresh optimizer and
  original initialization for every arm. AdamW weight decay 0.0001, gradient clip
  5, batch 1,024; keep the existing masked paired-outcome plus 0.25 absolute loss.
  Anchor uses the same objective against detached teacher predictions.
- The lower rate tests a smaller update per example as the number of examples
  grows tenfold; it is not mathematically equivalent to the earlier optimizer
  trajectory. The higher rate preserves the earlier per-step rate. Do not choose
  rates or add epochs based on intermediate validation loss.
- All candidates retain original natural declarations, compact parameters and
  inference threshold 10. No new architecture, production heuristic or forced
  declaration rule is introduced. More GPU work or parameters are not goals by
  themselves; actual match improvement is the criterion.

## Useful resource allocation and engineering

Before allocating, validate sealed manifests and estimate padded float32 arrays,
targets, masks, group/deal bookkeeping, cached teacher outputs and peak copies.
Use a conservative **two times tensor bytes plus 4 GiB** peak budget, bounded
by **40 GiB** and requiring an additional **8 GiB** available/reclaimable system
headroom. Refuse an oversized input before loading any shard. Record memory and
swap readings rather than assuming a 64 GiB machine is empty.

Normalize the original float32 feature buffers **in place**, in bounded chunks
with finite checks. Keep full useful arrays on MPS only when the measured MPS
batch kernel is faster and the complete tensor cache is **at most 16 GiB**.
Otherwise stream batches from CPU; neither path changes sample order or loss.
Do not retain unnecessary full-size NumPy temporaries or duplicate CPU/GPU caches.
Record load/normalization/cache/prediction/update/evaluation time, peak process RSS
and MPS allocation. Refuse rising swap or lost headroom at phase/epoch boundaries.

An engineering run uses only the already sealed **4,096 / 512 engineering**
rounds, separate seeds **202611706 / 202611707**, one epoch, the same two rates
and two anchors, and all eight export parities plus the initial parity. It tests
MPS execution, memory gates and portability, never model quality. A large-buffer
allocation solely to report high memory use is not authorized by this plan.

## Complete development comparison

After actual data/fit/parity success, freeze all sixteen snapshots plus four
references: original parent; previous warm-start indices **4** and **10**; and
original parent with Large **3.5** / Small **7** calibration. Those are fixed
existing policies, not new combined calibration/student weights. Evaluate all
twenty, with no partial selection, on fresh
`day-expanded-learning-20261129-v1:<scenario>` deals:

- Team: 256 mirrored full-match pairs per model.
- Mixed: 128 pairs, one candidate and two incumbent teammates.
- Duo: 128 pairs, two candidates and one incumbent teammate.
- Forced Small / Large: 128 mirrored rounds each, diagnostics only.

Total **20,480 full matches + 10,240 stress rounds**, **100 cells**. Preserve every
result. Report descriptive whole-pair 95% bootstrap intervals (5,000 resamples,
seed 731), against the original parent and matched rate/seed/epoch zero-anchor
control. No validation MSE or sampled-choice proxy constitutes stronger play.

New candidates need a complete-game improvement signal with mixed/duo mean win
rates at least 50% to advance. Any selected warm-start or calibration policy still
needs a fresh larger development replication before it can replace the retained
parent as the preferred neural finalist. Register that exact comparison before
generating its first deal. Final confirmation remains separate and unopened until
the original cutoff, with its original sample sizes and gates unchanged.

Freeze a new runtime with the exact collection engine/features/chooser; it may add
the registered learner/orchestrator/analyzer, never modify the active collection.
Use at most one 16-actor comparison pool; it starts only after collection exits.
Bound the complete fit/comparison to two hours and the original training cutoff.
A deadline failure leaves the study incomplete; do not declare partial results a
win, reduce the required populations, or consume the final/release reserve.
