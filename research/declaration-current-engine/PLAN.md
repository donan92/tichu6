# One corrective study: declarations in the actual JavaScript engine

Registered November 29, 2026, after the portable old model failed application
evaluation. The failed model, its final population and threshold remain frozen.
Its outcomes will not enter training, normalization, selection or a new TEST.

## Correction and scope

The old model learned a single call against never calling in a native simulator.
Application uses caller-aware exchange/play, existing later declarations and
full matches. This study trains the counterfactual action **in current main's
JavaScript engine** against its actual heuristic continuation, including the
option to call Small later. It predicts change in own-team round score margin,
not probability of winning. Model input remains only own eighteen cards, first
ten and seat, with the audited 182-feature representation.

Generate 4,096 TRAIN contexts with eight hidden worlds each and 768 VALIDATION
contexts with sixteen worlds each: 45,056 worlds / 90,112 paired rounds.
Fresh SHA-256 namespaces for each split; no gameplay or previous study rows.
For each fixed own hand/first ten/seat, redistribute the other 90 cards. Retain
only worlds where all current bots decline Large, as required by application.
Play earlier exchange decisions normally; fork immediately before focal exchange.
One branch declares Small, the other follows the incumbent. Finish both rounds
with exactly the current-main bot. Preserve each world's paired margin difference
and trace hashes. At most 256 attempts per context, 2,000 actions per round.
Fail on any illegal action, incomplete record, duplicate own-hand face counts
across splits or source mutation. Twelve local workers; no production traffic.

## Fixed learner and selector

Two freshly initialized 182→32→16→1 ReLU networks (seeds 20261129/20261130),
TRAIN-only normalization, zero-initialized final layers, AdamW (lr .001, weight
decay .01), batch 256, 64 epochs. MSE on mean paired margin difference / 200.
Use MPS if available and explicitly report the device; CPU is an allowed fallback
for this small model, not evidence of GPU training. Export float32 weights for
CPU-float64 ensemble inference. Checkpoints 8,16,32,64; thresholds 0,5,10,20 points.

For each checkpoint/threshold, apply predictions to fresh VALIDATION contexts.
Value is mean(call × observed paired gain) over ALL contexts, not just calls.
Eligibility: at least 32 calls, positive mean and positive bootstrap lower 95%
bound (5,000 resamples of whole contexts, seed 20261129). Select highest mean;
exact ties prefer earlier epoch, then higher threshold. No eligible candidate
means stop and retain the incumbent. Validation selection is exploratory and
does not itself justify adoption. Record training and validation MSE by epoch.

## Independent application gate

If selected, freeze artifact and threshold before creating final deals. Run
512 new mirrored full-match pairs per scenario (3 candidates vs incumbent team;
1 candidate + 2 incumbent teammates vs incumbent team), 2,048 complete matches.
Use the same integrity limits and pair bootstrap as the previous application
evaluation, with a new namespace. Adopt only if team lower win-rate bound >50%,
mixed mean >=50% and lower bound >=45%, zero errors, parity/regressions/real local
Worker checks pass. No threshold/candidate changes from these final outcomes,
and no repeat of the final namespace. One corrective candidate, not an open-ended
search. Report failure honestly; do not deploy an inferior model to claim finish.

Human behavior, learned play and learned Large declarations remain outside scope.
