# Expanded fresh parent outcomes — registered before generation

The 32,768-round parent dataset and small warm-start experiment cannot establish
that more diverse outcomes would help. Test that possibility with substantially
more independent synthetic continuations, while retaining the original strong
parent as an identifiable reference. This is data expansion, not evidence that a
larger network or longer training will improve play.

## Fixed population and resource gate

- Keep parent SHA256
  `4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`, threshold
  10, its compact parameters, natural declarations, four teammate/opponent
  mixtures, prefix rounds 1–8 and existing sampled-choice strata. No new human
  records, final populations, forced declarations or held-out match results enter
  this data. Changing a sampling policy later requires a separate study.
- Use the current suit-index engine, whose ordered actions and complete outcomes
  already passed exact old/new parity. Freeze all source files before generation;
  do not modify the completed teacher-preservation runtime.
- First benchmark **4,096 engineering TRAIN + 512 engineering validation** rounds
  with **16 actors** on separate `day-expanded-engineering-{split}-20261129-v1`
  namespaces. Run the complete shard audit and four exact round replays per split.
  These rounds never become learner or selection data.
- The complete collection is **327,680 TRAIN + 40,960 validation** rounds, ten
  times the recent parent dataset. Namespaces are
  `day-expanded-parent-TRAIN-20261129-v2` and
  `day-expanded-parent-validation-20261129-v2`. No overlap or reuse of earlier
  game streams. Keep every shard and require exact requested counts.
- Only launch after the teacher comparison actually exits successfully and the
  engineering process exits successfully. Verify their manifests/status hashes
  against actual exit receipts. Reject a mutated receipt or unfinished phase.
- Estimate generation time from the engineering games/elapsed time, multiply by
  **1.30** for slower long-run conditions, then add **1,200 seconds** for audits.
  Launch only if this fits before **TRAINING_END minus two hours** (Nov 30
  01:46:55 UTC / 10:46:55 KST). That leaves two hours for fit/development and the
  existing separate three-hour final/release reserve. If it does not fit, reject
  this fixed expansion; do not silently reduce its sample count.
- Require 80 GiB free disk and the existing 120 GiB output cap. Measured current
  free space is about 620 GiB, RAM 64 GiB and swap zero. Expected padded float32
  learner arrays are roughly 12 GiB, not an allocation requirement. Learner code
  must budget actual shapes before allocation and normalize in bounded/in-place
  buffers; do not create avoidable full-size temporary arrays. Keep combined
  useful process allocations under the plan's 40 GiB limit and preserve 8 GiB
  available/reclaimable headroom. Lower concurrency on memory pressure.

Record actual generation duration, moves, choices, branches, compressed bytes,
peak RSS and complete split audits. Independently inspect sampled-category and
declaration coverage. Scaling a sample does not imply coverage of all legal
states. A learner and its comparison schedule must be registered separately
before fitting this data. Production changes still require independent final
confirmation, exact application/Worker preflight and verified release.

## Explicit resource revision before any learner-data generation

Engineering **62294 exited 0**, both complete audits passed. It generated 4,608
separate engineering rounds in **359.033 seconds**, **12.8345 rounds/s**. Peak
process RSS was about **1.86 GiB**. Keep the full timing, including overlapping
normal local QA load; do not discard slower intervals. The original 393,216 /
49,152 proposal requires **46,007 seconds (12.78 hours)** under the fixed safety
formula, exceeding the **43,710 seconds** then available. Its gate actually
rejected it. No data from that proposed learner population was generated.

Before collecting any learner data, explicitly replace that proposal with the
fixed tenfold counts above and independent **v2** namespaces. The new budget is
**38,539 seconds (10.71 hours)**, including the same 30% slowdown allowance and
1,200-second audit reserve. It must still pass the time gate at actual launch.
See `expanded-resource-results.json` for both budgets and all engineering audits.
This is a resource decision, not selection using policy outcomes.

Freeze a separate collection runtime. Exactly the budget wrapper and this plan
may differ from the benchmark snapshot; require identical file inventory and
hashes for every other source, including generator, audit, engine, features and
inference. The benchmark's immutable snapshot and actual successful exit receipt
remain intact. Changes to counts are now closed; a partial collection is not a
complete dataset. Register subsequent fitting separately before it begins.
