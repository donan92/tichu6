# Wider teacher result — retained control, no promotion

Supervisor12390 actually exited0 after the frozen91-source fit, all45 screen
and15 replication cells. Exit receipt seals both stages and the root decision.
No final population or production deployment was involved.

The370,177-parameter teacher was widened from the144,129-parameter control.
Two8-epoch fits and eight matched small students completed on MPS; useful tensors
occupied12.17 GiB, peak process RSS15.79 GiB, recorded MPS12.45 GiB (overlapping
unified memory, not additive). Swap remained0. The device benchmark used the
small-network training kernel:235,667 CPU versus757,601 MPS groups/s; it is not
a whole-pipeline or teacher-specific speed comparison. Loading TRAIN/validation
took138.47/17.09 seconds. All nine small/initial portable exports passed1,152
JS/Python vectors. See wide-distillation-fit-results.json.

Screening18,432 full matches+4,608 diagnostic rounds selected distilled
rate0.00003/seed202612042/epoch2. Independent replication completed36,864 full
matches+3,072 diagnostic rounds, comparing retained student5, selected distilled
student and its matched outcome-only continuation.99% whole-pair intervals use
10,000 resamples and the registered seed20261204.

| Policy               | Team wins | Mixed wins | Two-candidate wins | Team mean margin |
| -------------------- | --------: | ---------: | -----------------: | ---------------: |
| Retained student5    |    79.58% |     61.52% |             73.14% |           307.25 |
| Selected distilled   |    80.74% |     62.65% |             73.73% |           325.47 |
| Matched outcome-only |    80.65% |     62.74% |             74.37% |           318.20 |

Selected versus retained: paired margin change+18.22 [10.17,26.69] points,
but win change+1.16pp **[−0.0123,+2.3193]pp**. The registered requirement that
both lower bounds be positive fails. The near-zero lower bound is not rounded
up for selection, and no additional pairs are requested.

Selected versus matched outcome-only: margin+7.27 [0.58,13.94], win+0.085pp
[−0.903,+1.074]pp. A distillation-specific match-win benefit is unestablished.
Large-call diagnostic mean margin was46.97 versus retained61.52; these are forced
single-round diagnostics, not match win rates or an added promotion criterion.
Complete aggregate reports preserve every policy, scenario and comparison.

## Retrospective and next hypothesis

More capacity and lower prediction error did not provide the required evidence
of stronger match wins. Both continued students moved similarly, so attributing
the small observed gain entirely to the wider teacher would be unsupported.
The old parent generated all labels; the stronger threshold5 policy can visit
different trajectories. That distribution mismatch is a testable hypothesis,
not an established cause of this result.

POLICY_ITERATION.md was registered before this replication completed. It allows
one fixed fresh-continuation experiment, with an engineering time forecast and
the original untouched final reserve. Its reference remains the already qualified
`c0d2b139…84d9d5` threshold5 model. Do not promote the matched control as a second
chance. Cross-study absolute rates use different decks and are not a learning
curve; compare paired policies within their own populations. No human-performance
claim is supported by these synthetic matches.
