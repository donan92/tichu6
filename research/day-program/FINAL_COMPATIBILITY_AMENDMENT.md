# Final confirmation compatibility amendment

At 2026-11-30 03:52 UTC the first final runner failed while starting the legacy
opponent comparison. Supervisor55631 actually exited1. Its frozen v0.8.5 bot
selected a finished Dog recipient while another teammate was still active,
which the current authoritative engine correctly rejects with `error.dogTarget`.
This was an opponent/harness compatibility failure, not a candidate action or
statistical rejection. No partial score or win-rate analysis was performed.

The original runtime, configuration and failed output remain intact. The failure
receipt seals44 completed chunks: compact versus incumbent team/mixed/duo,
5,632 mirrored pairs. The first legacy chunk produced no accepted result.

## Narrow correction

Keep `research/bots/baseline.js` byte-identical. A research-only adapter retains
all its choices, cards, exchange ordering, declarations and legal recipients.
Only an illegal Dog/Dragon recipient is replaced with the first legal recipient
from the current engine's public-count-based `recipientSeats`. The same adapter
is used for both finalists and the incumbent legacy-reference comparison.
No candidate model, parameter, threshold, rule, namespace, pair count, bootstrap
or acceptance gate changes. Do not describe this opponent as unmodified v0.8.5;
it is the frozen v0.8.5 strategy with current recipient legality.

Synthetic tests cover all six seats, active/finished/all-finished recipients,
preserved legal choices, state purity, and24 complete mirrored engineering games
on a separate namespace. They do not use final outcomes. The shared engine and
production policies are unchanged. The development freezer includes the adapter
so future snapshots do not miss the dependency.

## Resume contract

Freeze a new clean main runtime; never modify the original frozen snapshot.
Use the exact existing finalist-configuration-v2.json and fixed final namespaces
in a new final-confirmation-compatible directory. Recompute the identical deal
pairs, not a new sample or reroll. Before any final analysis, require exact
result/trace equality for all44 previously completed chunks. Any discrepancy
blocks selection pending investigation. Preserve both run manifests and exits.
The superseded failed run is not counted as additional independent observations.
Only the completed corrected run enters the original registered analysis.

This amendment is recorded before resumption, with no outcome-based selection,
extra model or relaxed gate. It must remain visible in the final report.
