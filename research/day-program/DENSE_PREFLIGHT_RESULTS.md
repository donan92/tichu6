# Dense-hand actual Durable Object preflight passed

The retained parent completed all 91 fixtures, including 42 dense hands across
all six seats, through the real application GameExecutor and SQLite RoomEngine.
Both checker processes **91689 / 38894 exited 0**. The Worker was stopped between
checks and restarted with the identical persisted storage. Both owned Workers
were stopped afterward (expected exits 143); training was left running.

The engineered hands span **27–121 legal options**. All hands were reached through
actual dealing, Large declines and team exchanges, preserving all 108 physical
cards. These cases are neither independent strength data nor exhaustive coverage
of every possible hand. Full aggregates and source/model hashes are retained in
`dense-do-results.json`; synthetic full states remain in ignored local artifacts.

Across **2,172 HTTP requests / 724 grouped checks / 720 uncached decisions**:

- Candidate and incumbent actions and transitions matched Node exactly.
- Changed declaration permissions invalidated cached decisions correctly; forced
  human actions did not declare Small or Large Tichu.
- Repeated identical requests reused persisted transitions, including after a
  real process restart. Invalid requests left the stored retry state unchanged.
- Randomized deals survived restart exactly, without silently dealing again.

## Elapsed inference cost

The table isolates uncached decisions with declaration permission disabled, so
fast declaration returns cannot hide card-choice cost. Counts are per phase.

| Phase             | Cases    | Decisions | Candidate mean ms | p95 ms | Max ms |
| ----------------- | -------- | --------: | ----------------: | -----: | -----: |
| First process     | Ordinary |        48 |              5.27 |     15 |     31 |
| First process     | Dense    |        42 |             26.76 |     39 |     60 |
| Restarted process | Ordinary |        48 |              3.88 |     12 |     48 |
| Restarted process | Dense    |        42 |             48.17 |    104 |    118 |

The full candidate sample, including enabled declaration decisions, had maxima
65 ms / 118 ms in the two phases. Both phases passed the preregistered local
guardrails: ordinary p95 <100 ms, dense p95 <250 ms and observed maximum <1,000 ms.
Incumbent decisions remained faster; this verifies acceptable local cost, not
that neural inference is free or as cheap as the old bot.

Sixteen CPU actors were generating data concurrently. The restart phase also
overlapped project regression tests; the two timing rows are not an isolated
before/after performance comparison. These are millisecond-quantized local
elapsed measurements, not Cloudflare CPU accounting, production capacity,
physical-phone responsiveness or a guarantee about unsampled tails.

The local dry run also compiled successfully: **1,342.30 KiB gzip**, including
synthetic fixtures. That is the research probe bundle, not a final production
bundle or a deployment. No production room, binding or paid plan was changed.

## Decision

No observed local latency blocker requires changing inference arithmetic for the
retained parent. Preserve its exact policy while learning continues. Re-run the
preflight with the final chosen weights/runtime, then separately verify application
transport, permissions, reconnect, multiroom cost, compiled release artifacts and
live deployment. Final confirmation remains unopened; no new bot is adopted yet.
