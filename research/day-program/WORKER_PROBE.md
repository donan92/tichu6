# Local Worker compatibility and inference cost

November 29 engineering probe, while the expanded-data generator and wider
development comparison continued with 14 + 2 actors. **No production Worker was
deployed or called.** The localhost-only fixture had no production bindings,
credentials or player records. Its Wrangler process was stopped after the probe.

Eight fresh synthetic game trajectories, targeting rounds 1–8 and rotating the
four existing policy mixtures, supplied 44 captured decision states. The fixture
is separate from all final namespaces. Seven policies ran on the same states:
incumbent, original compact data reference, wider-selected compact, and both
early neural seeds at thresholds 10/20. Node and local `workerd` actions matched
exactly on **2,772 decisions**, and the authoritative engine accepted every move.

Eight measured repetitions after the first request produced 352 timings/policy:

| Policy                              | Mean elapsed ms | p95 ms | Maximum ms |
| ----------------------------------- | --------------: | -----: | ---------: |
| Incumbent                           |            0.78 |      3 |         12 |
| Compact data reference              |            1.09 |      3 |         14 |
| Wider-selected compact              |            1.14 |      3 |         17 |
| Neural seed 202611293, threshold 10 |            3.80 |     12 |         37 |
| Neural seed 202611293, threshold 20 |            3.91 |     12 |         41 |
| Neural seed 202611294, threshold 10 |            4.05 |     14 |         33 |
| Neural seed 202611294, threshold 20 |            3.95 |     12 |         39 |

Policy order reverses every other repetition. The first request lazily initializes
all seven policies, so its startup timing is **not** an isolated production model
startup estimate. Inference timings exclude legality checking and transport;
separate full-request wall measurements are retained in `worker-probe-results.json`.
Sources were hashed immediately after the run; none changed during measurement.

The compact candidate adds modest local inference overhead. The early neural
policies cost roughly 3.3–3.5× the selected compact mean on these states. Adoption
therefore still needs independent strength evidence and a preflight of the final
artifact in the real Durable Object path; this probe does not authorize release.

## Limits and reproducibility

These are **local elapsed durations**, quantized to milliseconds by this runtime,
under concurrent training load. They are not Cloudflare production CPU accounting,
a rare-case upper bound, a free-tier capacity test or a multi-room load result.
No persistence, reconnect or actual Durable Object scheduling is measured here.
[Cloudflare's timer documentation](https://developers.cloudflare.com/workers/runtime-apis/performance/)
distinguishes advancing local timers from production timers that only advance
after I/O. Use actual production profiling for production CPU measurements.

`prepare-worker-probe.mjs <private-program-root> <new-private-output>` prepares
the synthetic fixture and no-binding local Wrangler config. Start that config
with `wrangler dev --local --ip 127.0.0.1` on an unused local port, then run
`check-worker-probe.mjs <private-output> http://127.0.0.1:<port>`; stop the owned
Wrangler process afterward. Never deploy this research fixture. Model and input
checksums are recorded, the checker requires exact Node/workerd action parity,
and output uses exclusive creation to preserve earlier measurements.
