# Frozen model integration evaluation — November 29, 2026

The user requested completion after the previous research program closed. This
is a new application evaluation; old studies, deadlines, artifacts and TEST
results remain frozen. No retraining, checkpoint selection or threshold tuning.

## Candidate and comparator

- Export the two previously selected structured epoch-32 networks and TRAIN
  normalization, verifying SHA-256 against the original selection. Average
  predictions in float64, multiply by 100, declare strictly above zero.
- Verify all 182 inputs and outputs against the original PyTorch implementation
  on 96 newly synthesized portability fixtures. These are not strength tests.
- Candidate adds a pre-exchange Small declaration to main's
  `structure-gentle-declarations-v3`. Only consider an unexchanged own 18-card
  hand with the remembered first ten, no prior declaration by anyone, and no
  previous play or finish. Existing Large, post-exchange Small, play, exchange,
  team cooperation and settlement remain identical in both arms.
- Compare against that complete current-main heuristic, not a never-call bot.
  Use actual JavaScript game actions through complete 1,000-point matches.
  Later multiple Small/Large callers remain allowed through the incumbent logic.

## Fixed evaluation, registered before outcomes

Engineering smoke uses a disjoint namespace and two mirrored pairs per scenario.
It can detect broken actions and estimate throughput; it cannot select a model.
The single final run uses 512 mirrored deal pairs in each scenario:

1. Three candidate players versus three incumbent players.
2. One candidate with two incumbent teammates versus three incumbents; rotate
   the candidate's within-team seat with pair index.

Total: 1,024 independent deck streams, 2,048 complete matches. Both halves of a
pair use identical round-indexed decks and swap the candidate's team. Shuffle
uses SHA-256 with rejection sampling. No old training/evaluation rows are read.
Maximum 80 rounds/match, 2,000 actions/round; any illegal action, incomplete match,
source mutation or missing pair fails the evaluation. Eight workers; never run
this load on the production service. Save each completed pair durably.

Primary measure: complete-match win rate. Bootstrap whole mirrored pairs, 5,000
fixed resamples, percentile 95% intervals. Matches end with unequal scores;
report ties defensively. Final score margin and declaration outcomes are
secondary diagnostics, not substitute gates.

Adoption requires ALL: three-candidate lower win-rate bound > 50%; mixed mean
win rate >= 50% and lower bound >= 45%; zero integrity/action failures; parity
within 1e-9 points; regression checks and local Worker compatibility. This is
one candidate with conjunctive gates, not a multi-candidate search. No interim
outcome peeking or early stopping for favorable results. Smoke outcome data
cannot change the candidate. If failed/inconclusive, retain the existing bot,
report the limitation and use a separately specified development population for
any later work. Do not rerun this final namespace or tune from its outcomes.

This tests fixed synthetic opponents, not human-team strength, learned play,
Large declaration learning or robustness to every strategy. Candidate source,
weights, protocol and engine are hash-bound before launch and checked at end.

## Portability

PyTorch remains the training/reference library. The deployment candidate has
only three affine layers and two ReLUs per network. A small deterministic JS
forward pass avoids a training runtime or WASM initialization inside each Worker;
cross-language fixtures audit every feature and prediction. No model fetch,
credential, remote inference, optimizer or hidden opponent hand is needed.
