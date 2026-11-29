# Expanded learner engineering passed; full data still generating

Actual GPU learner **42200 exited 0** on the separate 4,096 / 512 engineering
rounds, and independent JavaScript portability checker **86553 exited 0**.
These are execution and resource checks, not strength evidence. Full learning
has not started and no model was promoted or deployed.

The eight registered engineering arms cover both learning rates, both anchor
weights and both engineering-only seeds for one epoch. The initial export retains
all parent normalization/parameter numbers exactly. All **nine 128-row parities**
pass, maximum absolute point error **1.066 × 10⁻¹³**. Full output and every metric
are preserved in `expanded-engineering-fit-results.json`.

## Measured useful work

- TRAIN / validation choice groups: **22,580 / 2,802**.
- Actual cached tensors: **0.153 GiB**, all reused on MPS.
- Peak process RSS **0.721 GiB**; reported peak MPS allocation **0.158 GiB**.
- Load time **2.34s + 0.26s**; in-place normalization/cache preparation **0.068s**;
  one-time teacher prediction cache **0.010s**; eight update epochs **1.33s**.
- Current-load synthetic batch kernel: **326,125 groups/s MPS vs 86,241 CPU**,
  about **3.78×**. The separate 16-actor generation was running concurrently;
  this is not an isolated hardware benchmark. Benchmark losses are not model
  quality evidence or directly comparable across differently generated inputs.

The complete learner must budget its actual sealed shapes before allocating.
Its expected roughly 12 GiB arrays are not yet loaded or measured. The theoretical
peak-copy bound is twice useful tensors plus 4 GiB, capped at 40 GiB, with 8 GiB
additional available/reclaimable system headroom. Chunked in-place normalization
was checked for exact float32 equality and original-buffer identity; no full-size
normalization temporary is needed. More than 16 GiB of useful tensors streams
from CPU rather than forcing an oversized MPS cache. Rising swap/lost headroom
fails the phase rather than silently continuing with a partial model.

## Complete follow-through is queued

The immutable 74-source expanded pipeline waits for the actual successful data
exit receipt for **32634**. Status flags alone cannot start the fit. It validates
all four generation/audit phases, requested counts, source equality, sealed hashes
and the successful engineering receipts before progressing. It then runs all
sixteen full-data candidates, seventeen parities including the initializer, and
all twenty models across **100 comparison cells**: **20,480 full matches +
10,240 Small/Large stress rounds**. The pipeline has no deployment step.

Synthetic orchestration tests cover waiting for the receipt, altered data,
wrong counts/sources/phases, failed parity before actor creation, snapshot identity,
fixed namespaces and every required comparison. They are not generated game data.
The expanded analyzer additionally rejects changed rates, engineering snapshots
and unauthorized declaration/student combinations, while retaining matched
rate/seed/epoch zero-anchor controls. The original final confirmation and verified
production release remain due after the training cutoff.
