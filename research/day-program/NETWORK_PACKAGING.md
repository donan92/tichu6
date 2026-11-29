# Lossless network packaging preflight

This is deployment engineering, not a model-selection result. The application
still uses `structure-gentle-declarations-v3`; no new network is activated.
Final selected weights and the actual shipping entry point must be checked again.

`scripts/pack-bot-network.mjs input.json output.json report.json` selects only
inference fields and uses stable `@msgpack/msgpack` 3.1.3. Every value must round
trip exactly, including negative zero. Float32 encoding is used only when **every
value already has that precision**; otherwise the whole artifact uses float64.
This is not quantization. Output files are exclusive and never overwrite earlier
evidence. Reports contain source/artifact hashes and sizes, not private paths or
training records. `src/bot-network.ts` validates fixed feature/version/dimensions,
finite values, positive normalization and bounded encoded content. Models are
bundled resources, never accepted from a player or fetched dynamically.

## Retained-parent engineering evidence, November 30 KST

Original source SHA256:
`4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`.
All **144,931** numbers round trip exactly. Inference-only JSON gzip is
**1,326,197 bytes**, packed artifact gzip **638,966 bytes**. Artifact SHA256:
`c55f895d788e44ad775aa75c30bfe275601982c84479b159408687389839cf92`.

Actual Vite ES2026 browser-target library builds, including the decoder and same
predictor, are **1,365,165 vs 645,589 gzip bytes**, a **52.71% reduction**.
Executing both bundles in Node produces identical predictions for all 128 fixed
engineering input vectors. This is not a real mobile-browser startup benchmark;
single-process import timings are not used as a performance claim.

The packed SQLite Durable Object probe includes all **91 fixtures**, including
42 legal dense hands. Its Node oracle independently reads the original raw
network. Source snapshot pins 26 files, fixture/policy hashes and codec version.
Warm checker **29543 exited 0**; actual owned Worker **4184** was stopped (143).
Restart with the same SQLite storage, checker **78250 exited 0**; restored Worker
**16068** was then stopped (143). Across both phases: **2,172 requests /724 checks
/720 uncached decisions**, exact actions/state, declaration permission and cache
invalidation, invalid-action atomicity and randomized-deal retry persistence.

| Phase          | Ordinary p95 | Dense p95 | Overall maximum |
| -------------- | -----------: | --------: | --------------: |
| Warm           |        15 ms |     74 ms |           98 ms |
| SQLite restart |        14 ms |     48 ms |           60 ms |

All registered local latency guards pass while the 16-actor data collector runs.
These are local elapsed times, not Cloudflare CPU accounting or production load
capacity. Wrangler 4.169.1 dry run exited 0: **664.65 KiB gzip**, including probe
fixtures; this is not the final application bundle. No deployment occurred.

Full checks: **351 unit +113 UI**, release/lint/Vue and native server types,
format/build passed. Actual test **72289 exited 0**, check **52507 exited 0**,
format/build **73054 exited 0**. Initial sandbox check **15314** failed only on
Wrangler's required local listen EPERM, before the unrestricted successful retry.
Python and frozen live training runtimes were not changed.

Private detailed evidence is under the day run's `model-packaging/` and
`packed-do-preflight/`. Keep these engineering cases separate from unopened final
strength populations. Final release still requires selected-artifact parity,
actual application/transport checks, independent confirmation, both backend and
Pages deployments, and live verification.
