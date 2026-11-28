# Local research throughput — November 28, 2026

Completed matched-loss run and fresh representation run, November29 01:34KST:
previous317,440worlds required108.62minutes generation and115.77minutes audit.
Four MPS models performed2,048updates in a4.145-second learner process; parentfit
37.425seconds. Policy gates failed, so throughput is not a strength improvement.

New supervisor73835 keeps eight source/sixteen exclusive audit workers and the
same fixed capacities. Both learners now use6401parameters and182inputdimensions;
source rows stay118. All184manual checks and independent MPS/NumPy integration
passed. Initial4864contexts sealed, source generation underway. New-run throughput
and neural performance are not yet measured; invocation ends13:33:02KST within
the original16:47KST program cutoff.

Fresh matched comparison, November 28 19:40 KST: the reviewed runtime retains
eight source workers and an exclusive sixteen-worker auditor. Four fixed audit
phase metadata shapes and parent/shard pre-write quotas pass manual checks;
TEST planning is absent in this protocol. The sole invocation45719 started at
19:39:30 KST with 709,456,265,216 free bytes, sealed all 4,864 initial contexts
and began TRAIN generation. No actual neural optimization has happened yet.
The 163 manual checks and separate MPS/NumPy fixtures establish engineering
compatibility, not actual throughput or improved game performance for this run.

Completed-run timing, November 28 19:22 KST: all actual TRAIN/VALIDATION data
and model verification completed at 18:03:11 KST. Across 317,440 worlds, generation
used 149.77 minutes and audits 115.32 minutes. The learner recorded 3.216 seconds;
parent fit stage 36.118 seconds. Two models performed 1,024 optimizer updates.
These timings distinguish data work from gradient fitting; unused GPU capacity
was not evidence of hours of active neural optimization. The performance gate
failed, so throughput improvement did not establish a deployable neural policy.

Actual-study measurement, November 28 17:18 KST: TRAIN generation completed
262,144 worlds in **7,888.787 seconds (131.48 minutes)**. Its independent
16-worker audit and parent finalization completed in **5,356.058 seconds
(89.27 minutes)**, or **48.94 worlds/second**, including real source input,
durable receipts and final rereads. The child audit itself took 5,316.024 seconds.
The earlier serial planning population processed 49,152 worlds in 5,120.883
seconds (9.60 worlds/second): the observed per-world rate is about **5.10×**
higher across these different datasets. This is not a matched causal benchmark
or a whole-pipeline speedup; generation now consumed more time than auditing.
No runtime modification or repeated benchmark followed this measurement.

Integration update, November 28 13:37 KST: the new registered neural-distillation
runtime now uses exclusive sixteen-worker audit phases after eight-worker source
phases. The 33 auditor and 17 pool tests, exact coverage/replay checks, pre-write
quotas, five full-size metadata fixtures and independent review passed. All 144
cross-component manual checks plus a separate MPS model/NumPy compatibility
fixture passed before the single actual invocation 42798. All 4,864 initial
contexts are sealed and TRAIN generation is active; the new audit has not yet
run. Therefore the benchmark below remains a component measurement, not an
observed whole-study speedup. The actual runtime and outputs are now frozen.

## Measured bottleneck

The local computer has 16 physical CPU cores (12 performance and four efficiency)
and 64 GiB RAM. A read-only resource snapshot found no competing training job or
swap activity. The closed conditional-planning run used eight source actors but
a serial independent auditor: 55,296 worlds took 1,101.03 seconds to generate and
5,797.55 seconds to audit/analyze. Those timings identify an engineering priority;
they do not authorize reopening that study.

## Bounded engineering benchmark

A new private `throughput-lab/` implements a bounded `worker_threads` transport and
runs the unchanged replay checks on 32 disjoint manual fixtures, repeated to 512
worlds (1,024 paired branches) per configuration. No registered study data was
replayed. The one benchmark completed in 148.51 seconds, below its
five-minute cap, and allocated 40.20 MiB, below 256 MiB.

Each durable case includes worker startup/warm-up, full rule/action replay, four
fsynced receipts per world, directory sync, parent receipt reread/hash checks,
exact task coverage and canonical result comparison. All five configurations
produced the same output hash as the CPU-only serial reference.

| Workers | Time for 512 worlds | Worlds/second | Speedup vs durable serial |
| ------- | ------------------- | ------------- | ------------------------- |
| 1       | 53.23 s             | 9.62          | 1.00×                     |
| 4       | 18.07 s             | 28.33         | 2.95×                     |
| 8       | 11.87 s             | 43.12         | 4.48×                     |
| 12      | 10.43 s             | 49.11         | 5.11×                     |
| 16      | 9.93 s              | 51.58         | 5.36×                     |

Sixteen workers were fastest in this run: **5.36×** the durable serial case.
Twelve workers were close; sixteen added only 5.02% throughput. Whole-process
sampled peak RSS across the benchmark was **1.50 GiB**.
The working set does not require filling the available 64 GiB to run efficiently.
CPU-only serial took 41.83 seconds versus 53.23 seconds for durable serial. Their
11.39-second difference includes I/O, worker startup/warm-up and parent checks;
it is not an isolated disk measurement. Parallel CPU contention, GC and workload
imbalance are not individually attributed by this small benchmark.

## Implementation and readiness

The reusable private transport bounds concurrency, in-flight work, task/result/
receipt sizes and wall/monotonic deadlines. It validates task identity, requires
durable publication before completion, preserves canonical result ordering and
terminates all workers on error or timeout. Fifteen tests pass, including actual
threads, forced timeout, duplicate/missing/corrupt results, save failure and caps.
A separate source review found no blocking issue for this bounded manual use.

For the next reviewed experiment, choose **16 audit workers in an exclusive
stage**, with the existing eight source workers in a separate stage. Keep total
concurrent simulation/replay workers at or below 16. Preserve exact RNG task
identity and canonical reduction order. Keep neural fitting on the existing MPS
path. Do not spend extra memory or enlarge the model merely to increase usage.

This is **not yet an integrated actual-study parallel auditor**. Before actual
reuse, bind additional worker-data/heap limits, reserve disk budgets before
publication, verify complete context/world/branch coverage and retain the final
all-source reread and global completion seal. The publisher owns pre-write disk
limits; the generic helper's post-callback receipt-byte limit is only a transport
bound. Test the complete fresh runtime and register it before new study data.
Closed source, tests, runtime and evaluation artifacts stay unchanged.

## Timing scope and next step

This short benchmark repeats warm manual fixtures. Real source-file parsing,
whole-input final rehash, long-run thermals and large-manifest effects are not
measured. It cannot establish a 5.36× end-to-end training speedup or model strength.

For the proposed 4,096-hand × 64-world TRAIN set, the previous serial extrapolation
was 9.08 hours of generation plus auditing. Applying the measured replay factor
only to the historical audit component gives **2.87 hours** arithmetically;
all proposed splits give 4.68 hours, before integration/preparation and margin.
These are conditional estimates, not measured ETAs. Actual fresh-pipeline timing
must be reported after safe integration. No new model training is running yet.
The program cutoff remains November 29, 2026 at 16:47 KST.

Private evidence: `adaptive-2026-11-26/throughput-lab/` contains the hardware
snapshot, tested helper, benchmark, integration README, independent review and
`audit-benchmark-2026-11-28T02-53-39.056Z/report.json`. Result hash:
`ec802b35433ea91989a859277b5746ed4a90419bd53d7e03e553983777960b3b`.
