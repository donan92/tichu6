# Residual data and MPS fit complete; actual match comparison pending

The data process exited 0 after both complete audits. A receipt binds their exact
manifest/audit hashes and released the queued learner. This remains fresh synthetic
development data; no diagnostic probe, human records or final deals were trained.
See `residual-data-results.json` and `residual-fit-results.json` for all aggregates.

## Data and coverage

| Split      | Mirrored pairs | Choice groups | Action rows | Full pair replays |
| ---------- | -------------: | ------------: | ----------: | ----------------: |
| TRAIN      |         10,240 |        74,031 |     159,582 |                18 |
| Validation |          1,280 |         9,247 |      19,901 |                18 |

TRAIN includes 8,192 natural + 1,024 Small + 1,024 Large pairs; validation uses
1,024 + 128 + 128. Both cover actual round contexts 1–8. Own-Large choices number
1,040 / 132; teammate-Large 2,976 / 361; opponent-Large 3,755 / 472. Own-Small
choices number 1,438 / 175, teammate-Small 3,875 / 553, opponent-Small 4,761 / 645.
Role counts may overlap in natural rounds and are not independent sample sizes.
Round-count differences reflect real early match endings; no score was fabricated.

TRAIN generation took 980.20 seconds, peak RSS 1.68 GiB, with 14,890,121 branch
moves, 3,401,881 original target-round moves and 11,816,104 prefix moves. Every
stored branch uses actual team outcomes under the retained neural/incumbent
continuations. Harmful and tied alternatives remain in the data.

## Actual GPU fit and all registered snapshots

MPS benchmark: 693,530 groups/second versus 246,842 on two CPU threads (about
2.81× for this kernel). Prepared cached tensors occupied 0.50 GiB; peak MPS
allocation was 0.51 GiB and process RSS 2.39 GiB. All sixteen update epochs across
two seeds took 2.44 seconds excluding load, validation, export and portability.
Simulation/data generation is the dominant cost; allocating more RAM or extending
epochs merely to occupy hardware is not an optimization.

All eight snapshots passed their 128-row JS float64 parity checks. All history is
preserved; the table lists registered snapshots only. Advantage is the validation
**sampled-choice round-margin proxy**, allowing the uniform extra card as well as
the parent proposal. Deployment proposals are narrower, so this is not a match
win rate or proof of improved actual decisions.

|      Seed | Epoch | Train loss | Validation loss | Proxy advantage @20 | Change rate @20 |
| --------: | ----: | ---------: | --------------: | ------------------: | --------------: |
| 202611299 |     1 |   0.140894 |        0.140665 |               0.284 |           3.33% |
| 202611299 |     2 |   0.136577 |        0.140140 |               0.258 |           4.52% |
| 202611299 |     4 |   0.133837 |        0.140588 |               0.228 |           4.82% |
| 202611299 |     8 |   0.119323 |        0.151380 |              -2.195 |          15.38% |
| 202611300 |     1 |   0.141411 |        0.140656 |               0.357 |           3.48% |
| 202611300 |     2 |   0.136676 |        0.139905 |              -0.203 |           4.90% |
| 202611300 |     4 |   0.133689 |        0.140201 |               0.134 |           5.00% |
| 202611300 |     8 |   0.119649 |        0.150119 |              -1.396 |          14.68% |

Both epoch-8 fits lower training loss while worsening validation loss and proxy
advantage. Early proxy gains are small and do not establish that hidden-state
hindsight opportunities can be identified reliably from current public inputs.
Do not extend epochs or promote a snapshot from these numbers. The frozen complete
comparison still evaluates **all 16 residual policies plus the parent** across
17,408 full matches and 8,704 forced-call rounds. Wait for all 85 comparisons,
retain negative findings and compare paired changes against the parent. Independent
final confirmation, actual application/DO portability and production release remain
due at the end of the one-day goal.
