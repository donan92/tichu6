# Wider compact and initial neural results — selection evidence only

All numbers below are full 1,000-point matches. Confidence intervals resample
complete mirrored deck pairs. They are descriptive **95% development intervals**,
not adjusted for repeated checkpoint selection. No final confirmation is open.

## Compact policy

Eight valid candidates completed 512 team pairs and 256 mixed pairs each, after
an execution-only retry of the original timed-out all-model batch. All eight had
positive mean margins and mixed observed win rates above 50%. The registered
ranking selects the repaired phenotype mean from seed 202611292, generation 16:

- Team: **58.89%** win rate (56.35–61.52%), mean margin **+79.53** (62.59–97.74),
  1,024 matches.
- One candidate with incumbent teammates: **54.69%** (51.76–57.81%), mean margin
  **+29.61** (10.37–49.00), 512 matches.
- The original neural data-reference compact model scored 55.57% / 52.15% on
  these same populations. Do not overwrite the already-running scale study's
  reference: that study holds it fixed to isolate the effect of more distinct data.

The earlier small pilot favored a different seed. This changes which candidate
we retain and illustrates selection noise; more optimizer generations did not
uniformly improve strength. Joint outcome optimization looks promising, but no
single weight's causal effect is established. Details: `compact-wide-results.json`.

## Initial neural policy

Seven policies (fixed compact reference plus two networks × three thresholds)
completed 128 team and 64 mixed pairs each. Results vary substantially:

| Policy                       | Team win rate | Mixed win rate |
| ---------------------------- | ------------: | -------------: |
| Fixed compact data reference |        60.55% |         52.34% |
| Seed 202611293, threshold 0  |        56.25% |         43.75% |
| Seed 202611293, threshold 10 |        64.45% |         55.47% |
| Seed 202611293, threshold 20 |        65.63% |         49.22% |
| Seed 202611294, threshold 0  |        36.72% |         50.00% |
| Seed 202611294, threshold 10 |        58.20% |         55.47% |
| Seed 202611294, threshold 20 |        64.06% |         57.03% |

The apparent neural win-rate improvements over the compact reference still have
paired intervals crossing zero; do not credit the reference's own strength to
the network. The positive restricted-choice proxy for seed 202611294 did not
predict its catastrophic zero-threshold full-team result. Later checkpoints also
overfit, as recorded separately in `NEURAL_PILOT_RESULTS.md`.

Possible mechanisms requiring further evidence are maximization error over the
full action set (training samples at most four alternatives), and states visited
after repeatedly following the new policy rather than the fixed continuation.
These are hypotheses, not proven causal explanations or justification to alter
game rules. Thresholds 10/20 keep both seeds under consideration in the separately
registered `NEURAL_WIDE.md` comparison, including the newly selected compact
candidate. The 16× larger-data stage continues with unchanged features/objective.
Details including all failures and paired changes: `neural-development-results.json`.

## Limits and next action

No human-team generalization or global optimum is established. The current day
uses synthetic data only; the older truncated human record lacks the complete
public-history/pile features required by this model, and missing fields must not
be fabricated as zero. Current Cloudflare OAuth read-only preflight succeeded;
no model/release was deployed by that check.

Complete broader neural development and the larger-data pipeline, then decide
the next experiment from their actual results. `FINAL_CONFIRMATION.md` fixes the
unopened confirmation/release contract, including 97.5% intervals, both mixed
configurations, opponent regression and direct finalist comparison.
