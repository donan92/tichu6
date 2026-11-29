# Legal declaration dataset completed

The registered generator exited successfully. Both complete manifests passed
integrity audits and twelve full game replays each, covering Small/Large and all
six caller seats. Every audited choice carries exactly one caller through real
engine actions. Large-call evidence contains only the initial ten visible cards.

| Split             |  Games | Choice groups | Action branches | Engine moves | Generation time |
| ----------------- | -----: | ------------: | --------------: | -----------: | --------------: |
| TRAIN             | 32,768 |       196,585 |         691,744 |   91,257,120 |      1,758.07 s |
| Stress validation |  4,096 |        24,573 |          86,412 |   11,203,997 |        221.66 s |

Generation used 16 CPU actors; measured peak process RSS was approximately 1.90 GB
(decimal). The two splits used separate namespaces, sealed shard hashes and
deterministic replay. Cross-split checks against the natural population also run
inside the learner before any update.

## Coverage gap materially reduced

| Caller relative to acting bot | TRAIN Small | TRAIN Large | Validation Small | Validation Large |
| ----------------------------- | ----------: | ----------: | ---------------: | ---------------: |
| Own                           |      32,758 |      32,755 |            4,098 |            4,091 |
| Teammate                      |      32,772 |      32,764 |            4,100 |            4,092 |
| Opponent                      |      32,772 |      32,764 |            4,100 |            4,092 |

The earlier natural data contained just 24 own-Large training choices and one
own-Large validation choice. This separate dataset supplies thousands per role,
but choice counts within a game are correlated and are **not** independent game
counts. The deliberately assigned calls include weak hands; these frequencies
must not be presented as typical human behavior or evidence that calling is good.
The action learner still does not learn when to declare.

The already-frozen matched-control/replay pipeline started after the generator
actually exited. It reads all four sealed splits, trains paired arms, checks both
portable-input populations, and runs the complete registered comparison. Fit and
match results are pending; increased coverage alone does not prove improvement.
The natural-data champion remains available and final confirmation is unopened.

`declaration-data-results.json` retains complete per-split counts, audits, coverage
and manifest checksums. Raw synthetic states/model artifacts remain private and
ignored. No production policy or room state was changed by this data operation.
