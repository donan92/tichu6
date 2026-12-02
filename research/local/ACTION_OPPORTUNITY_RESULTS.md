# Pass/bomb opportunity diagnostic — December2

## Decision

Proceed to a **public-information learnability experiment**, starting with pass
and keeping bomb expansion separate. Do not change production heuristics or
promote a model from this diagnostic. Blindly changing either action is worse on
average, while some sampled situations benefit. Whether a policy can identify
those situations without seeing hidden hands remains unknown.

## Frozen experiment

- Private run: opportunity-9cc836c099974f91ae9d8d77f5738475.
- Bundled baseline: exported parent ac97839765f1849c4514a082e7606932bf2143c6f1f4a769edfdae5139f07a7a.
- Completed1000 mirrored source pairs /2000 rounds; four actors. Fresh namespace,
  frozen source/model/reference, bounded legal actions, same continuation for
  each original/alternative branch.
- Natural672 rounds, Small stress668, Large stress660. Declaration kinds cross all
  six caller seats. Stress calls are not estimates of real calling frequency.
- One pre-outcome min-hash state per action type and observed team per pair,
  at most four samples per pair. One randomly hash-ordered omitted bomb per state.
- Original and alternative play to round end on the same actual hidden deal.
  Outcome is acting-team round score minus opposing-team round score.
  Deltas are **changes in that margin**, not win-rate percentage points.

## Results

| Context      | Alternative  | Samples | Better | Worse | Same | Mean margin change |
| ------------ | ------------ | ------: | -----: | ----: | ---: | -----------------: |
| Natural      | Pass         |     672 |    238 |   276 |  158 |              −6.80 |
| Natural      | Omitted bomb |     491 |    177 |   261 |   53 |             −28.47 |
| Small stress | Pass         |     668 |    231 |   286 |  151 |              −6.41 |
| Small stress | Omitted bomb |     532 |    215 |   260 |   57 |             −26.17 |
| Large stress | Pass         |     660 |    233 |   264 |  163 |              −6.83 |
| Large stress | Omitted bomb |     508 |    210 |   256 |   42 |             −19.31 |

These are sampled-state descriptive results. Samples share source deals; do not
treat3531 situations as independent matches or derive move-level significance.
Positive-only hindsight gains in the raw JSON are not achievable policy gains.
Natural observations include normal calls; forced stress groups are separate.

## What this supports and does not support

The existing policy is useful and must remain the fallback. Missing alternatives
can improve some actual continuations, so investigating a selective override is
reasonable. The current evidence does not establish a learnable signal,
generalization to other opponents, full-match improvement or human-team benefit.

Next: generate a fresh dataset with own/public features, both positive and negative
outcomes and immutable TRAIN/development splits; train pass-only and bomb-only
candidates separately. Keep all final confirmation populations closed. This
diagnostic does not implement expanded-policy training or automatic deployment.

## Verification and exclusions

-24-round pilot passed, followed by an initial2000-round run whose declaration kind
was coupled to caller seat. That run (opportunity-1010d026515c49d7b1e5a951ae8b7876)
is retained but excluded from this report. Corrected source generated fresh data.

- Regression covers legal alternatives, unchanged source trajectories, identical
  branch outcomes, deterministic bounded sampling, all caller seats and hidden-card
  identity invariance of alternative enumeration.
- Off-turn bombs, exchange, declaration decisions, recipients and automatic
  teammate passes with non-bomb alternatives remain outside this experiment.
- Only aggregate synthetic results are committed; raw source states/hands are not
  exported by the diagnostic. Original training and production remain unchanged.
