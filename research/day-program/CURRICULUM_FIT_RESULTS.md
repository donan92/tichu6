# Matched curriculum fit completed; outcome comparison is running

Both arms and both registered seeds completed four epochs on the four sealed
datasets. All six pairwise split-overlap checks passed, and all 24 portable-model
checks passed (12 snapshots × natural/stress fixture populations). These validate
data separation and numeric portability, not better gameplay.

## Validation proxies at epoch 4

| Arm / seed          | Natural loss | Stress loss | Natural restricted advantage at threshold 10 | Stress restricted advantage at threshold 10 |
| ------------------- | -----------: | ----------: | -------------------------------------------: | ------------------------------------------: |
| Control / 202611297 |      .093525 |     .254385 |                                        +.970 |                                       +.929 |
| Replay / 202611297  |      .093728 |     .209774 |                                        +.968 |                                      +1.189 |
| Control / 202611298 |      .093447 |     .251163 |                                        +.888 |                                      +1.237 |
| Replay / 202611298  |      .093561 |     .209986 |                                        +.929 |                                      +1.029 |

Replay consistently reduces stress prediction loss, while natural loss is slightly
higher than its matched control. Restricted action advantage is small and not
uniformly better: on one seed the control has the higher stress advantage. This
again shows why a lower prediction loss cannot select the production bot. These
proxies cover only the sampled alternatives with reference continuations, not
full-match wins. All epochs/thresholds remain in the registered evaluation.

## Actual resource use

- MPS benchmark: 640,515 groups/s vs two-thread CPU 244,126 groups/s (2.62× kernel
  throughput; not end-to-end throughput).
- Peak prepared tensors: 4,036,652,764 bytes (3.76 GiB); peak measured MPS
  allocation 4,093,811,712 bytes (3.81 GiB). Peak process RSS 12,378,718,208 bytes
  (11.53 GiB). Both arms cached their prepared tensors on MPS.
- Sixteen total update epochs took 17.33 seconds. Loading, normalization,
  validation, export and parity are separate costs. During initial data loading,
  the child was observed at 99.2% CPU and about 3 GiB RSS; that is a one-time
  loader observation, not evidence that the GPU update phase was CPU-only.

The pipeline has transitioned to the 16-actor complete outcome comparison:
27,648 normal full matches and 13,824 legal-declaration stress rounds. No partial
ranking is published or used to prune candidates. At least the natural-data
champion is retained, and the independent final population remains unopened.

`curriculum-fit-results.json` preserves every epoch, both validations, benchmarks
and all portability results. No production model or version has changed.
