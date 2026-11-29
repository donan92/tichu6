# Dense-hand application preflight — engineering only

Before final selection, extend the real SQLite Durable Object preflight to
combinatorially dense but legal hands. This tests latency, permissions and durable
retries, not game strength. No training data or final population is opened.

Seven fixed 18-card constructions, rotated through all six seats, cover long
paired runs, consecutive triples, four simultaneous rank bombs, two ranks with
eight physical copies each, a full same-suit run with duplicates, a rainbow run,
and all four special cards with consecutive pairs. Every hand includes Mahjong
so the tested player legally leads. Reverse the mandatory two-card teammate
exchange to produce the desired final hand, then apply all six real Large-decline
and all six exchange actions. Verify every physical card and all six final hands;
never set `phase`, `turn`, `hands` or call fields to fabricate the position.

Add these **42 fixtures** to the existing real-trajectory, declaration-permission
and randomized-deal fixtures through an explicit `--dense` option. Keep old runs
immutable. Pin the exact selected model, all runtime sources and fixture content.
Run the same full checker before and after restarting the owned local Worker
with the same SQLite storage. Require exact Node actions/transitions, permission
cache invalidation, no declaration during forced-human takeover, preserved
invalid-action state and cold retry persistence. Record per-fixture durations so
the dense cases cannot disappear into an aggregate average.

For the current local 16-actor background load, a practical preflight target is
ordinary-case p95 below 100 ms, dense-case p95 below 250 ms and no observed
uncached decision above 1,000 ms. These are engineering guardrails, not a claim
about the full distribution or Cloudflare accounting. A miss requires diagnosis
and re-verification; do not silently omit a slow fixture. Recheck exact shipping
weights/runtime after final selection even if this retained-parent probe passes.

Cloudflare documents a default 30-second CPU limit per Durable Object invocation;
local elapsed time is not production CPU accounting or a proof of sustainable
free-tier capacity. [Cloudflare Durable Objects limits](https://developers.cloudflare.com/durable-objects/platform/limits/)
No paid plan, production load test or live-room mutation is involved. Existing
authentication/WebSocket/multiroom checks remain separately required for release.
