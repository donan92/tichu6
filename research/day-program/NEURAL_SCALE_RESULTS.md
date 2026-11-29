# Expanded-data GPU fit completed; match selection is running

The frozen pipeline completed successfully: 65,536 TRAIN games / 360,841 choice
groups / 1,283,283 action branches, plus 8,192 separate validation games / 45,200
choices / 160,605 branches. Both sealed audits passed, four games per split were
replayed, and the loader rejected cross-split deal overlap. All ten exported
snapshots passed 128-row float64 PyTorch-to-JavaScript parity at the registered
tolerance. This proves pipeline/data/portability checks, not a stronger bot.

## Generalization still deteriorates with excessive epochs

| Epoch | Validation loss, seed 202611295 | Validation loss, seed 202611296 |
| ----- | ------------------------------: | ------------------------------: |
| 1     |                        0.094062 |                        0.094040 |
| 2     |                        0.093890 |                        0.094055 |
| 4     |                        0.093705 |                        0.093560 |
| 8     |                        0.094496 |                        0.094443 |
| 16    |                        0.099735 |                        0.099205 |

Training loss fell to 0.08361/0.08366 while validation worsened after epoch 4.
The epoch-16 restricted-choice advantage is negative at every measured threshold
for both seeds. Increasing dataset size alone did not eliminate overfitting, so
there is no basis to extend these runs to more epochs. Do not compare absolute
loss values with the pilot as if its different validation population were the
same test. Nor should proxy loss alone select a gameplay policy: the initial
study already demonstrated proxy/full-match disagreement.

The preregistered full-match comparison therefore retains every saved epoch at
thresholds 10/20, both compact references, and the eligible early neural reference
(seed 202611293 / epoch 8 / threshold 20). The queued supervisor verified both
dependencies had actually exited, then started **16 CPU actors** for 23 policies,
256 team + 128 mixed mirrored pairs each (17,664 full matches). It remains a
development study; no result from the separate final population is open.

## Resource use and bottleneck

- Actual update benchmark: MPS 691,924 vs two-thread CPU 243,610 groups/second,
  approximately 2.84× kernel throughput. This is not end-to-end pipeline speed.
- 2,613,279,876 bytes (2.43 GiB) of prepared tensors stayed on MPS across epochs;
  measured MPS allocation was about 2.47 GiB. Peak process RSS was 11.75 GiB.
- The 32 total training epochs took 22.40 seconds, excluding loading, validation
  and export. TRAIN generation took 4,000.66 seconds; validation generation
  472.03 seconds, with roughly 201.7 million accepted engine moves combined.
- Simulation remains the main cost. Filling more RAM or keeping the GPU busy
  with unsupported extra epochs would not address that bottleneck.

## Coverage-driven next work

`SCALE_COVERAGE.md` identifies a serious sparse-case limitation: only 24 own-Large
TRAIN choices, and only **one own-Large, one teammate-Large and two opponent-Large
validation choices**. Those overlapping role counts cannot establish declaration
case performance. The next data design must address this explicitly while keeping
natural replay and separate stress/generalization results. Do not modify the
current registered comparison or adopt a model from its training loss.

`neural-scale-results.json` retains both seeds, every epoch, all snapshot proxies,
data checksums, resource measurements and portability artifact checksums.
`scale-validation-coverage.json` records the validation distribution separately.
