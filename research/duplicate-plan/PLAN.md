# Duplicate-card remainder repair: fixed application check

November 29, 2026. This is a deterministic bug repair, separate from the two
closed neural declaration studies. No training or past evaluation data is used.

The gentle scorer enumerates initial legal groups using particular physical IDs.
After playing the first copy of a straight, it misses the second remaining copy,
because none of the original masks fit. A reproduced 14-card example therefore
spends a Queen bomb instead of answering a five-card straight with the first of
two available straights. This is a hand-evaluation defect, not a new game rule.

The single candidate rebinds each legal rank pattern to remaining actual cards,
preserving suit constraints for straight-flush bombs and exact special cards.
It may consume the same pattern more than once if disjoint copies remain. All
other action costs, declaration logic, mandatory wishes, finishing overrides,
team cooperation and bomb eligibility stay unchanged. Planning is still greedy,
not an exact optimal hand partition. No new learned weights or tuning grid.

First verify the reproduced defect, duplicate pairs/triples, special-card and
suit constraints, deterministic ties and bounded local cost. Then two smoke
mirrored pairs per scenario and one fixed final comparison: 512 pairs each for
three candidates and one candidate with two incumbent teammates, 2,048 full
matches. The comparator is current main `structure-gentle-declarations-v3`.
Fresh namespace; shared SHA-256 round decks mirrored across teams, 80-round and
2,000-action bounds, source hashes and durable results. No interim tuning.

Adoption requires all: team lower 95% win-rate bound >50%; mixed mean >=50% and
lower bound >=45%; no illegal actions/missing pairs/source mutations; meaningful
regression tests and local Worker checks. Pair bootstrap: 5,000 resamples with
seed 731. Do not rerun the final namespace or alter costs from its outcomes.
If not supported, preserve the incumbent and the reproducing test as research.

The harness's historical `learned` declaration bucket means candidate-generated
Small calls in this run; there is no neural inference. This checks synthetic
opponents, not human teammate behavior. It does not revive declaration learning.
