# Teacher-preserving fit complete

The new learner initializes every student with exactly the retained parent's
normalization and parameters. It does not start from random weights. The initial
export's numbers were compared directly with the parent, and the actual MPS
engineering fit exited 0 on separate 512/4-game data (seed 202611705). Initial
and fitted engineering models passed 80-row JavaScript parity. See
`teacher-engineering-results.json`; its tiny validation set is not quality evidence.

The full immutable pipeline has now completed fitting and **all nineteen 128-row
portability checks**: initial model plus eighteen registered snapshots. The complete
95-cell actual-game comparison has since completed; see
`TEACHER_PRESERVATION_RESULTS.md`. No candidate is selected from fit loss alone. `teacher-fit-results.json` retains all epochs and checks.

## Resource use

The existing sealed parent data provides 179,755 TRAIN / 22,534 validation choice
groups. Prepared tensors, including detached teacher predictions, occupy **1.22 GiB**,
cached on MPS. Peak reported allocation is **1.24 GiB MPS / 4.33 GiB process RSS**.
All 24 update epochs took **9.19 seconds**, excluding loading, validation and export.
The measured batch kernel is **694,966 groups/s MPS vs 247,135 CPU**, about 2.81×.
Detached teacher targets are computed once and reused. No GPU work or extra epochs
are added solely to occupy hardware.

## Preservation is working mechanically; strength is still unproven

At epoch 4, stronger anchoring reduces prediction drift and preserves more sampled
rankings. These are meaningful checks that the mechanism does what it is intended
to do. They are not proof that the preserved or changed decisions win more games.

| Anchor |      Seed | Ordinary validation loss | Teacher RMS drift (round points) | Sampled ranking agreement |
| -----: | --------: | -----------------------: | -------------------------------: | ------------------------: |
|      0 | 202611303 |                 0.094637 |                            12.93 |                    86.67% |
|      0 | 202611304 |                 0.094623 |                            12.39 |                    87.02% |
|      1 | 202611303 |                 0.094698 |                             7.06 |                    92.70% |
|      1 | 202611304 |                 0.094705 |                             6.38 |                    92.92% |
|      4 | 202611303 |                 0.094850 |                             3.20 |                    96.30% |
|      4 | 202611304 |                 0.094857 |                             2.98 |                    96.54% |

Weighted training losses across anchors include different penalty amounts and are
not directly comparable. Ordinary validation loss in this table omits the anchor
penalty. Ranking agreement uses only sampled alternatives, not the complete legal
choice set or actual compact-fallback threshold. The fit output did not record an
initial validation loss; do not invent a baseline improvement from this table.

The comparison retains all eighteen students plus the original parent, and pairs
each anchor with its matching seed/epoch zero-anchor control. Total **19,456 full
matches + 9,728 Small/Large stress rounds**. The frozen runtime retains exact
parent-collection core sources; source equality is checked before every batch.
Final confirmation and the production release remain due.
