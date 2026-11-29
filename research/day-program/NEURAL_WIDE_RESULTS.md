# Broader early-neural development results

All six policies completed **512 mirrored team pairs and 256 mixed pairs** each:
1,024 + 512 full 1,000-point matches per policy, 9,216 total. The registered run
exited 0. These are fresh DEVELOPMENT decks, not final confirmation. Report all
policies; intervals below are descriptive 95% paired-bootstrap intervals and do
not adjust for selecting epochs, seeds or thresholds.

| Policy                                | Team win rate | Team mean margin | Mixed win rate | Mixed mean margin |
| ------------------------------------- | ------------: | ---------------: | -------------: | ----------------: |
| Original compact data reference       |        54.69% |           +55.35 |         52.93% |            +16.95 |
| Seed 202611293, epoch 8, threshold 10 |        61.13% |          +112.75 |         52.34% |            +29.00 |
| Seed 202611293, epoch 8, threshold 20 |        64.65% |          +142.49 |         52.15% |            +28.91 |
| Seed 202611294, epoch 8, threshold 10 |        57.23% |           +72.12 |         51.56% |             +8.01 |
| Seed 202611294, epoch 8, threshold 20 |        62.89% |          +125.99 |         54.10% |            +33.65 |
| Wider-selected compact policy         |        55.96% |           +55.82 |         54.10% |            +24.80 |

## What changed our assessment

The first seed at threshold 20 now shows a clear **development** team improvement
over the stronger compact reference on identical paired decks: +8.69 percentage
points in match wins (5.47–12.01) and +86.67 mean score margin (64.51–108.96).
Its absolute team win interval is 62.21–66.99%. This is evidence of a neural
increment beyond simply reusing the compact reference's existing advantage.

The same model's mixed win rate is 52.15% (49.02–55.27%). Its change relative to
the stronger compact policy is −1.95 percentage points (−6.05–1.95), so an
additional mixed-team benefit is **not established**. A strong three-bot result
cannot be extrapolated to an individual bot helping two humans. The second seed
at threshold 20 has the strongest observed neural mixed margin here, but its
mixed increment over the compact reference is also uncertain.

The wider-selected compact policy scored 58.89% on its earlier selection
population and 55.96% here. Its exact parameters are unchanged; these are different
deck populations, not deterioration from further training. Selection noise and
sampling variation remain relevant. Do not pool this population back into a
claim that the previously selected estimate was unbiased.

## Retention and next decision

The already-registered retention rule in `SCALE_DEVELOPMENT.md` chooses **seed
202611293 / epoch 8 / threshold 20**: highest team mean margin with mixed win rate
at least 50%. Preserve its exact artifact and compare it alongside all twenty
expanded-data seed/epoch/threshold policies and the two compact references.
Neither the early network nor the larger-data network is automatically promoted.

The team/mixed gap may reflect policy interactions or different visited states;
the aggregate experiment does not identify the mechanism. Do not turn this into
a new hand-written rule. The larger-data stage remains unchanged. If its models
do not improve the tradeoff, diagnose outcome/continuation error before increasing
data or model size again. Local Worker measurements already show the early neural
policy costs roughly 3.4× the selected compact mean on the sampled states.

`neural-wide-results.json` records every policy and paired changes against **both**
compact references (indices 0 and 5). No final data, live player record, production
policy change or human-team generalization claim is included in these results.
