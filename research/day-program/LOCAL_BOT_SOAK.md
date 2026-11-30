# Local bot-heavy operational soak

`scripts/check-bot-soak.mjs` uses the real local Worker WebSocket protocol with
100 identities in20 rooms: one simulated human owner and four spectators per
room, plus five authoritative server bots. It is an operational test, not a
strength benchmark or production capacity claim. Simulated humans choose only
from their own legal cards; spectators never control a player's decisions.

The runner rejects non-loopback endpoints and requires a fresh local persistence
directory and matching application/policy health. It checks private-field
exclusion, player/observer hand projections and the first-ten-card restriction.
It advances preparation, ordinary play, Dragon collection and following rounds;
completed matches leave normally and recreate rooms without erasing storage.
Owner identities reconnect at capacity after one minute and every five minutes.
Active observers reselect their current room once per minute; this is separate
from transport heartbeat. Server state may legitimately advance while a socket reconnects; compare room,
seat and monotonic revision rather than demanding a frozen hand.

An asynchronous broadcast is not proof of acceptance of the last submitted
action. Consequently reports count submitted actions, stale-revision retries
and observed state progress separately. Unexpected server errors or socket
closures fail the run. A four-minute room stall fails. Heartbeats check
transport only: they deliberately do not reset the30-minute user-idle clock.
All clients opt out of research recording, and cleanup closes
only this runner's sockets. It never writes room state directly.

Set `TEST_API=http://localhost:8794`, `SOAK_SECONDS=3600` and `SOAK_REPORT` to a
private output path, then run `node scripts/check-bot-soak.mjs`. Durations are
bounded120–3600 seconds. Use a short engineering run before an hour-long test.
Record the actual runner exit, model/source hashes and report; a started process
or generated report alone is insufficient proof of completion.

## Engineering result

Runner98316 actually exited0 against local Worker34102; the dedicated Worker
then stopped143. Active duration120.258 seconds,100 identities,20 rooms and100
server bots;20 owner reconnects,172 submitted actions,0 stale retries,4,370
snapshots, minimum38 observed revisions per room. No round or match completed
within this short run. Long-run continuation and an hour's stability remain
unverified until a separate actual run finishes. This pilot overlapped the tail
of the16-actor application replay, so it is not an isolated latency benchmark.

The first long run33557 was deliberately stopped143 before completion after
source review found that heartbeat alone would allow inactive spectators to time
out. Its Worker28958 also stopped143; no pass claimed. The revised runner models
explicit observer room reselection, skips it during match recreation and retains
the actual server idle policy. A fresh one-hour run62599 on Worker26033 is pending;
its separate source manifest and persistence preserve the aborted run's evidence.

The v2 hour run62599/Worker26033 were also deliberately stopped143 while a full
suite failure was investigated. The failing test incorrectly represented six
humans with one human/five bots and forbade a legitimate bot Small declaration
on the following play phase. Only that fixture was corrected; all captured
application hashes stayed unchanged. No v2 hour pass is claimed. Fresh v3 run53134
on Worker43600 remains pending with a new source manifest and persistence.

## Completed one-hour result

V3 runner53134 actually exited0 after3,601.115 active seconds; Worker43600 then
stopped143. All190 recorded JS/TS/config/network/lock sources still match their
frozen hashes and are present unchanged in checkpoint5cc110c. Receipt seals the
original private report and source manifest. See student5-bot-soak-results.json.

The run kept100 identities/20 rooms/five bots per room, with240 owner reconnects,
4,800 explicit observer reselections,4,120 submitted actions,106,755 snapshots,
zero stale retries,125 completed rounds and6 completed matches. Each logical
room group observed at least1,026 revision changes, including replacement rooms
after completed matches. No server state was erased to restart a match.

This validates the student5 application under actual local Worker transport and
SQLite Durable Objects with concurrent data generation. It does not establish
production latency, paid/free quota sufficiency, physical-phone reliability or
human-team strength. Final independent confirmation and actual release remain.
