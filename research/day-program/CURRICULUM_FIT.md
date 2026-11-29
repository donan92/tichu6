# Matched declaration-replay experiment, registered before fitting

The completed natural-data comparison retained seed 202611296 / epoch 4 /
threshold 10 (index 16): 75.98% team and 62.11% mixed development wins. Its
artifact is an immutable reference, not permission to deploy. Declaration data
generation is running from the separate frozen `DECLARATION_CURRICULUM.md` plan.
This specification supplements that data-only checkpoint with a learning design.

## Matched controls and short fits

- Two arms: **control**, 100% natural training; **replay**, 75% natural / 25%
  declaration-stress contribution to each minibatch loss. Both retain the entire
  65,536-game natural training population. Stress TRAIN uses the separate 32,768
  legal-declaration game groups; stress validation is never a gradient input.
- New seeds **202611297 / 202611298**, identical initial weights within each
  seed's two arms. Four epochs, snapshots **1/2/4**. Keep every snapshot, not just
  the best-looking proxy. No extension to epoch 16, which already deteriorated.
- Same 401→256→128→64→1 tanh model, AdamW learning rate .0003 / weight decay .0001,
  gradient clipping 5, and paired-MSE + .25 absolute-MSE objective.
- Each arm uses the same sequence of up to **768 natural groups** per optimizer
  step; each natural group appears once per epoch. Replay adds up to 256 stress
  groups, using a separately seeded shuffled stream that reshuffles on exhaustion.
  The final short batch keeps an exact .75/.25 loss weight. Control does not gain
  extra steps or a different natural permutation when the stress RNG is used.
- Train-only normalization uses 100% natural row moments for control and .75/.25
  weighted natural/stress row moments for replay, with the existing .05 scale
  floor. Accumulate moments in bounded chunks, not a giant float64 copy. This
  normalization difference is explicitly part of the replay treatment.
- Check all six pairwise split intersections, namespace uniqueness, reference
  policy identity and sealed audits. Stress requires at least 500 choices in each
  Small/Large × own/teammate/opponent TRAIN category and 50 per validation category.
  Those are coverage checks, not independent effective-sample-size claims.
- Separate natural and stress validation reports at every snapshot. Export
  float64 JS parity fixtures from **both** validation populations for each model.
  Model names encode arm/seed/epoch, and metadata binds all four manifest hashes.

## Fixed development comparison to implement before fitting

All 12 snapshots at thresholds 10 and 20 (24 policies), plus the retained natural
reference, retained early neural reference and selected compact reference: **27
policies**. Use fresh identical paired streams within each scenario:

- Team: 256 mirrored full-match pairs per policy.
- Mixed: 128 mirrored full-match pairs per policy.
- Duo: 128 mirrored full-match pairs per policy.
- Small and Large stress: 128 mirrored **round** pairs each, with one legally
  assigned caller per sampled round, cycling its seat; other calls disabled.
  These are intentionally shifted round-score diagnostics, reported separately
  from normal full-match win rates. A round may tie; never call these match wins.
- Namespace prefix `day-call-replay-development-20261129`, one suffix per scenario.
  Use all results with whole-pair bootstrap, and paired arm-to-arm changes at
  matched seed/epoch/threshold as well as changes against retained references.

The legal stress simulator and `day_curriculum_pipeline.py` are implemented and
tested. Freeze the exact runtime and retained reference artifacts before queuing
fitting/evaluation. No candidate ranking or promotion is encoded
from incomplete results. A later independent final and exact-artifact DO preflight
remain mandatory; this study consumes no final-deck namespaces.

## Resources and limits

Keep the existing 16-actor generator running; do not duplicate it. Fit after its
successful exit and sealed audits. Benchmark useful CPU/MPS updates; use MPS when
faster and cache prepared tensors up to 8 GiB. Leave at least 8 GiB available or
reclaimable headroom, keep the overall 40 GiB process bound and disk protections.
The fitter checks the global training cutoff within batches. GPU portability
success and lower loss are insufficient for release.

## Engineering checks before any real fit

The matched sampler/normalization, all cross-split overlap checks and minimum role
coverage have unit tests. A synthetic-compute smoke (not game data or model-quality
evidence) exercised both arms on actual MPS, exported six snapshots and passed
all twelve 128-row JavaScript parity checks from both input populations. Observed
maximum absolute error was 1.14e-13. Natural full-match action/outcome traces for
the retained real model matched the frozen previous runtime across team, mixed
and duo scenarios (six mirrored matches per runtime). The legal stress simulator
also reproduced direct/parallel/fast-history results for all six caller seats and
both declaration kinds, and refuses stress evaluation labeled as a full match.
The pipeline's synthetic orchestration test covers all 25 fit/parity phases and
162 bounded comparison requests: 27,648 normal full matches plus 13,824 stress
rounds. It rejects changed retained artifacts, wrong snapshot identity, failed
fits and duplicate output directories. Actual generation must both complete its
audits and exit before the pipeline can fit. All references are pinned when the
job is queued, not chosen from later partial results.

## Complete-result analysis

After the pipeline exits successfully, run
`curriculum-analysis.mjs <curriculum-output> <frozen-runtime> <new-summary.json>`.
It requires all 135 comparisons, exact global pair IDs, matching bounded chunks,
aggregate/status arithmetic, unchanged runtime/input hashes and the fixed catalog.
It reports all five scenarios separately with whole-pair bootstrap intervals,
matched opposite-arm changes and changes against references 24/25/26. Round ties
remain ties; the reported positive-margin frequency is explicitly not called a
full-match win rate for stress rounds. The output binds both manifest and analysis
source hashes and removes private model-directory paths. Fixture tests cover exact
paired differences, ties, matched-arm identity and incomplete/altered evidence.
