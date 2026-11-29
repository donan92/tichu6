# Current-engine corrective study: no eligible model

The frozen corrective study completed 4,096 TRAIN hands × 8 hidden worlds and
768 VALIDATION hands × 16 worlds: 90,112 paired branch rounds and 14,452,247
accepted actions in 417.801 seconds. The exact JavaScript engine, current
heuristic continuation and corrected settlement generated both branches.
Independent replay of 32 fixed contexts / 768 branches matched every recorded
action-trace hash and score. An independent Python encoder also matched all
4,864 feature rows, with no duplicate face-count hand groups across splits.

Two new 6,401-parameter networks trained on Apple MPS for 64 epochs. The first
invocation failed before validation when converting an MPS tensor directly to
CPU float64. A GPU regression test verified the repair (transfer float32 to CPU,
then convert to float64); the same data, seeds and hyperparameters were restarted
once. No performance result or checkpoint was selected from the failed launch.
The repaired invocation took 2.503 seconds including data audit and selection.

| Epoch | TRAIN MSE | VALIDATION MSE | Calls at threshold 0 | Value / all validation hands (95% interval) |
| ----- | --------: | -------------: | -------------------: | ------------------------------------------: |
| 8     |   0.08321 |        0.06530 |                    0 |                                           0 |
| 16    |   0.06511 |        0.06518 |                    0 |                                           0 |
| 32    |   0.03438 |        0.07711 |                   49 |                     +0.509 [−0.495, +1.515] |
| 64    |   0.01068 |        0.10717 |                  116 |                     −3.530 [−5.445, −1.733] |

MSE targets are scaled by 200; value is unscaled paired **team-margin** gain.
None of the 16 registered checkpoint/threshold candidates passed validation.
Therefore no model was exported, no new final evaluation population was created,
and no neural policy is activated. Do not lower the gate or increase epochs to
rescue this study. The validation curve demonstrates late overfitting in this
run; it does not establish that every possible architecture/data regime fails.

The actual-engine target removes several comparator/continuation mismatches
from the first study, but this sample/model did not reliably identify better
early calls than retaining the incumbent's later-declaration option. More epochs
are not supported by these observations. Future declaration research needs a
separate protocol, stronger regularization/data design and a fresh final test.

`selection.json` contains every checkpoint/threshold, losses and source/data
hashes. `data-audit.json` binds the independently replayed private datasets. Raw
world records and the failed invocation remain ignored. This closes the
corrective **declaration-learning** study, not unrelated deterministic bot fixes.
