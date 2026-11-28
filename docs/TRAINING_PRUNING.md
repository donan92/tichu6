# Training pruning follow-up

Baseline: main f0728f2ef7c9afeaff4b1e8818cd8389dfee6bcd (v0.8.50).

## Decision

Keep the existing training-v1 persistence format. Event serialization caching is
already present; splitting into sessions/chunks has no demonstrated billing
benefit and exact head pruning can introduce additional row writes. This patch
addresses a concrete remaining repeated-scan cost without a storage migration.

When the logical archive exceeds 80 KiB, the previous implementation repeatedly
summed the remaining session and shifted its event array. The replacement sums
once, subtracts cached event lengths and exact comma overhead, adjusts mutable
metadata once, then splices the exact removed prefix. Whole-session order,
empty-session behavior, truncated semantics and the seven-day policy remain.
Even if changing truncated:false to true alone reaches the cap, the original
algorithm removes at least one event; the implementation and regression preserve
that edge case.

## Local evidence

Five alternating-order repetitions, identical synthetic fixtures, independent
object ownership, exact JSON equality after each workload:

| Workload                                                           | Baseline median | Candidate median |
| ------------------------------------------------------------------ | --------------: | ---------------: |
| Restore oversized 2,000-event archive                              |       77.019 ms |        10.912 ms |
| 2,000 appends + current serializer + structuredClone storage proxy |      115.777 ms |       115.803 ms |

The oversized case is a stress/normalization case, not a claim that normal
persisted archives exceed their existing cap. Normal-path timing is effectively
unchanged. No Worker P95, billable-row or operating-cost reduction is claimed.

The existing 3,000-operation differential harness also matched return values,
archive JSON, export JSON and byte caps after each operation. Mutation/loader JSON
bytes fell from 9,554,664 to 9,335,006 (2.30%); calls fell 22,379 to 21,071.
These exclude runtime storage serialization. Existing atomic multi-key storage,
failed-save retry and cold-load behavior are unchanged.

## Reproduction

Use an isolated baseline checkout of the SHA above and run from the candidate:

```sh
node scripts/performance/training-byte-review.mjs "$BASELINE_DIR"
node --expose-gc scripts/performance/training-pruning-benchmark.mjs "$BASELINE_DIR" .
node --test tests/training-bytes.test.js
```

The new benchmark deliberately uses each version's own serializer. The older
Phase-1 benchmark's baseline JSON.stringify path is not suitable for a fair
v0.8.50 comparison. No production data or traffic is used.

## Rollback and follow-up

Rollback to v0.8.50 requires no reverse migration: stored keys, values and all
retention semantics are unchanged. Before considering storage V2, measure actual
session sizes, per-save changed sessions, partial-head pruning and actual local
SQLite row mutations. Preserve the existing requirement for controlled 2h/24h
Worker validation before claiming V2 throughput or latency improvements.
