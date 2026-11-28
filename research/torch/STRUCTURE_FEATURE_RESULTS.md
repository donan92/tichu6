# Hand-structure comparison: final result and retrospective

November 29, 2026. The single registered invocation completed at **05:34:40 KST**
and its supervisor exited **0**. All 16 stages passed integrity checks. The fixed
TEST performance gate also passed. This is a research candidate, not a release.

## What improved

The model chooses whether one focal player should declare Small Tichu before
exchange. Everyone else declines declarations; both branches use identical native
exchange/play logic and corrected fifth/sixth settlement. The outcome is the
change in that player's **team's terminal round points**, compared with declining.
It is not match win rate or team score margin.

The structured arm adds 64 exact natural-card facts to the same own-hand
observations: rank multiplicities and available natural runs. These are rule
features, not hand-written preferences for which action to take. Both arms used
the same fresh hands, initializations, shuffle order, architecture and MSE budget.
The raw arm's extra inputs are zero, so effective input capacity is not matched.

| Selected method              | Epoch | TEST declarations / hands | Mean team-point gain | 95% interval           |
| ---------------------------- | ----: | ------------------------: | -------------------: | ---------------------- |
| Raw inputs with zero padding |     0 |                 0 / 1,536 |             0.000000 | [0.000000, 0.000000]   |
| Raw inputs plus structure    |    32 |               253 / 1,536 |            +2.927246 | [+1.777659, +4.084127] |
| Paired structured minus raw  |     — |           All 1,536 hands |            +2.927246 | [+1.777659, +4.084127] |

The denominator includes hands where neither method declares. Each hand has
eight independently drawn evaluation worlds, with declaration/decline paired
within a world. Confidence intervals resample whole hands, stratified by seat,
with 10,000 fixed bootstrap replicates. The 12,288 TEST worlds are not 12,288
independent hand samples. Predictions and decisions were sealed before outcomes.

The raw arm failed its validation eligibility gate and selected the registered
epoch-zero fallback. Its TEST result is therefore the exact never-declare policy,
not a measured victory over an existing production declaration heuristic. The
structured arm met all three fixed TEST gates: mean at least +1, positive absolute
lower bound, and positive paired-comparison lower bound. No TEST teacher estimate
was generated, and no threshold or checkpoint was changed after TEST outcomes.
Because the selected raw policy is zero, absolute and paired gains are the same
contrast; they are not two independent confirmations.

## Validation and overfitting

Structured epoch 16 gained +2.453613 on validation and epoch 32 gained +3.044434;
both were eligible. Epoch 32 was selected by the registered rule. Its validation
interval was [+1.650391, +4.506897], with 127 declarations among 768 hands.
Raw epoch 32 gained +0.389811, interval [-0.652690, +1.494975], with 65 calls.

Structured training MSE fell from 0.054253 at epoch 16 to 0.029555 at epoch 32,
while validation MSE rose from 0.085578 to 0.089719. Generalization error has not
disappeared. The independent TEST supports this selected decision policy in its
specified population; it does not justify unlimited epochs or a larger model.
The two seeds form one ensemble, not two independent replication experiments;
this interval does not cover variability from retraining on fresh hands/seeds.

The earlier distillation and matched-loss studies failed their fixed gates and
remain closed. Their validation sets differ from this study's, so comparing those
scores does not establish a training-time trend. The within-study raw/structured
comparison supports trying this feature recipe again. It does not prove which
individual feature caused the gain or that representations explain all earlier
failures. The broader adaptive research program did **not** control its combined
false-positive rate; this remains an exploratory success requiring replication.

## Work actually performed

- 6,400 distinct own-hand contexts: TRAIN 4,096, VALIDATION 768, TEST 1,536.
- 329,728 simulated worlds / 659,456 paired branch rounds; 109,027,506 accepted
  actions. TRAIN/VALIDATION/TEST phases were separately generated and audited.
- Four 6,401-parameter MPS networks, two seeds for each method, 32 epochs each;
  2,048 optimizer updates. The selected policy averages two structured models.
- Source generation 112.19 minutes; all audit stages 127.50 minutes; fit parent
  stage 37.84 seconds, including a 4.26-second learner process; control stages
  1.02 minutes. Total invocation wall time was 241.63 minutes.

Most elapsed time was simulation and verification, not gradient updates. Repeated
draws reduce target noise but do not turn the 4,096 training hands into hundreds
of thousands of independent training examples. Synthetic throughput benchmarks
and engineering checks are separate from these measured policy results.

## Evidence and next boundary

The [prospective protocol](STRUCTURE_FEATURE_COMPARISON.md) was committed as
`93561d5c56841f108910bd9f925a7525a6d4dcc0` before enrollment. The private artifact
root is `.research-private/adaptive-2026-11-26/structure-feature-comparison/full`.
Keep it and its runtime immutable; do not replay, refit, tune or reuse TEST for
selection. Final evidence includes `completion.json`, the four source phase
proofs, `model-seal.json`, `fit/selection.json`, and `audit/statistics/completion.json`.

- Whole-runtime approval: `cfa2f9a0e4b159c20c4301956923cdfa1f2910518ca1251bae15f142a9d90798`.
- Model seal: `4e9b7643ddbc47201a60448c9716dc8e009f613d4896471569f56eae02e82e17`.
- Selection: `440e5fcb9f52e9d2a4f237db4ed677f4420717a4a1b4e6d98843390d0bce5a79`.
- Final TEST decision seal: `a9cc7764a34f52ddc7da8c369ea3772591b2ec61b544db84651c6fd5db1d1392`.

No model was deployed. Before adoption, a new prospective study should replicate
this fixed recipe with fresh training seeds and held-out hands, compare against
the actual production declaration policy, and then evaluate multiple declaring
players, teammate Small/Large calls, match-score context and mixed human teams.
Play selection, exchange, opponent-hand inference and Large Tichu were not learned
by this model and must not inherit its performance claim.

The current registered workload is finished. Its complete 12-hour launch window
no longer fits before the original November 29 16:47 KST program cutoff. Do not
shorten a budget, repeat TEST, or manufacture another attempt to occupy the clock.
Preserve this candidate and these limitations for the next research program.
