# What the current action learner can and cannot change

The current neural selector is called from `botAction` after existing decisions
about declarations, passing on teammate leads, filtering low-priority bombs and
automatic finishing. It chooses among the remaining card combinations. It does
not learn those earlier gates, exchange cards, when to declare, the wish, recipient
choice or off-turn bomb timing. The 401-feature encoder has a pass type, but the
current chooser is never offered a pass candidate. More training alone cannot
change an action that is outside its candidate set.

## Engineering sample, not policy-quality evidence

The retained natural-data model (seed 202611296 / epoch 4 / threshold 10) ran 16
mirrored round pairs per scenario, 96 rounds total. Opposing bots were incumbent;
only candidate-team on-turn play decisions were counted. The separate Small/Large
cases deliberately assigned one legal caller. All actions ran through the actual
engine, and pass eligibility was independently checked with `act`. This sample is
small, correlated and not a representative human-game frequency estimate.

| Diagnostic                                         | Natural | Small stress | Large stress |
| -------------------------------------------------- | ------: | -----------: | -----------: |
| Candidate-team play decisions                      |   2,164 |        2,220 |        2,195 |
| Chooser invoked                                    |     772 |          748 |          746 |
| More than one learned card choice                  |     613 |          579 |          591 |
| Chooser invoked but legal pass omitted             |     504 |          490 |          489 |
| Automatic pass despite a legal card alternative    |     191 |          273 |          194 |
| Those passes on a teammate lead                    |     172 |          207 |          158 |
| Pass on opponent lead with a legal bomb            |      19 |           66 |           36 |
| Invoked chooser with some legal bombs filtered out |      41 |           65 |           52 |
| Direct finishing plays, bypassing chooser          |      79 |           83 |           85 |

In the natural sample, only 613/2,164 decisions reached a multi-option learned
choice. Many other decisions correctly have no legal card response, so this is
not an error rate. The overlapping counts above are coverage diagnostics, not
independent opportunities or evidence that the existing heuristics are wrong.
No finishing-before-calling-teammate case was observed in this sample; do not
invent a demonstrated regression from that theoretical possibility.

## Evidence needed before expanding the policy

The user's tactical suggestions are guidance, not game rules. A future experiment
may test legal passes and withheld bombs, but must preserve wish fulfillment,
turn/ownership rules, recipient constraints and actual engine validation. Start
with paired counterfactual rollouts from fresh states: compare the retained
model's action against omitted legal alternatives, with the same continuation
policy/deals. Quantify actual team-score effects before spending a large training
budget. Hidden-outcome best-action gains would be an oracle bound, not achievable
policy improvement. Then use independent full matches and mixed/duo safeguards.

Do not change the running matched-curriculum study or production guards from this
audit. Its complete comparison comes first. Preserve the natural-data champion
and current good card ranking while testing any expanded decision boundary.

`action-space-audit-results.json` preserves counts, model checksum and scope.
`action-space-audit.mjs` uses fixed engineering namespaces and a bounded sample;
tests verify that instrumentation leaves action traces/results unchanged and that
reported legal passes are accepted by the authoritative engine.
