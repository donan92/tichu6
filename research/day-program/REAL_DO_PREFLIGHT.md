# Retained neural parent: actual local Durable Object preflight

The retained seed 202611296 / epoch 4 / threshold 10 network completed a local
preflight through the **application `GameExecutor` and `RoomEngine`**, backed by
real SQLite Durable Objects. This goes beyond the earlier bare Worker probe.
The application default remains the incumbent; no production binding, room,
player record or credential was used, and no new policy was deployed.

The fixture pins 20 source files and the exact model SHA256
`4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`.
Eight separate engineering trajectories provide 47 play states. An explicit
strong ten-card hand tests Large-call permission, and a lobby state tests
randomized dealing. They are not final confirmation data or strength evidence.

## Observed checks

Both policies ran all 49 fixtures, before and after stopping the owned Wrangler
process and restarting it with the **same local storage directory**. Both actual
checker processes exited 0. Across **1,164 HTTP requests / 388 grouped checks**:

- All 384 uncached bot decisions and resulting transitions matched Node exactly;
  cached retries returned the same actions/states without another inference.
- Enabling/disabling declarations in the same object invalidated its decision
  cache correctly. Forced-human actions did not declare Small or Large Tichu.
- Invalid actions preserved the stored transition retry key.
- After a real process restart, every object's first request was observed cold
  with its prior durable transition present. Identical retries reused that key.
- Both policies' randomized deals survived restart exactly, rather than silently
  dealing a different set of cards. The probe only observed storage; production
  RoomEngine code performed every write, validation and retry.

The owned Worker was stopped afterward (the expected shutdown exit was 143).
Training data generation and the queued learner were left running.

## Cost and limits

| Phase             | Policy          | Uncached calls | Mean elapsed ms | p95 ms | Max ms |
| ----------------- | --------------- | -------------: | --------------: | -----: | -----: |
| First process     | Retained neural |             96 |            5.14 |     16 |     42 |
| First process     | Incumbent       |             96 |            0.76 |      2 |      6 |
| Restarted process | Retained neural |             96 |            5.11 |     24 |     53 |
| Restarted process | Incumbent       |             96 |            0.78 |      3 |      5 |

These are local, millisecond-quantized **inference elapsed durations inside the
actual DO path**, with concurrent 16-actor training and some test load. They are
not Cloudflare production CPU accounting, startup/module-compilation timings,
a rare-case maximum, a service-capacity test or an isolated timing comparison.
The added neural cost remains material. Final shipping still requires the exact
selected artifact, complete application/transport/permission tests, appropriate
local multi-room checks, independent strength confirmation and live verification.
Lounge authentication, reconnect, hibernating WebSockets and physical phones were
not tested by this fixture. Existing unit checks are not substitutes for those.

## Reproduce with a fresh private output

`prepare-do-probe.mjs <absolute-neural-specification-json> <new-private-output>`
accepts `{kind: "neural", path, parameters, threshold}`, with an absolute model
path. It creates synthetic fixtures and a localhost-only, no-production-binding
Wrangler configuration. Run that config with `wrangler dev --local --ip
127.0.0.1`, unused HTTP/inspector ports, and an explicit private `--persist-to`.

Run `check-do-probe.mjs <output> http://127.0.0.1:<port> warm`, stop only the owned
Worker, restart the identical configuration/storage, then run the checker with
`restored`. Both result files are exclusive and source/model/fixture hashes are
checked. A second run requires a fresh output; never wipe evidence to make an
assertion pass. Stop the owned local Worker after collecting results. Never
deploy this research configuration. Aggregated results are in
`real-do-probe-results.json`; full synthetic states stay in ignored private output.
