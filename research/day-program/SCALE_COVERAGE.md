# Expanded-data coverage audit: a declaration gap

The completed TRAIN split contains 65,536 independently generated game groups,
360,841 sampled choice situations and 1,283,283 evaluated action branches. Its
sealed integrity audit passed; four game groups were fully replayed. The separate
coverage pass rechecked shard hashes and decoded the versioned public/own-hand
feature schema. These counts describe the sampled training distribution, **not**
all possible Tichu hands, complete legal-action coverage or human gameplay.

## What is represented

- Four policy mixtures: 90,045–90,488 choices each, close to balanced.
- Round positions 1–8: 36,335–48,974 choices each. Earlier match termination can
  reduce the target-round-8 count; actual score/round context is preserved.
- Hands of 2–18 cards appear. The one-card/forced-finishing path bypasses the
  learned chooser, so its absence here is expected, not an omitted legal rule.
- Choices with at least one sampled bomb: 54,818; full house: 79,146; straight:
  19,807; consecutive pairs: 31,189; dog: 11,174. These counts overlap. Only
  two to four alternatives were sampled from the chooser's allowed candidates.

## Declaration coverage is insufficient for broad claims

Only 4,994 choices (1.38%) have any declaration. Role counts overlap:

| Caller relative to acting bot | Small | Large |
| ----------------------------- | ----: | ----: |
| Acting bot                    |   797 |    24 |
| Teammate                      | 1,730 |    45 |
| Opponent                      | 2,373 |    61 |

This is concrete evidence that scaling natural rollouts did **not** adequately
cover Large Tichu interaction. Twenty-four own-Large decisions are not twenty-four
independent games, and cannot establish reliable caller behavior. The conservative
unchanged declaration policy and at-most-two-caller-choices reservoir both limit
coverage. The current action-value learner also does not learn when to declare.

Do not change the running scale study, fabricate missing histories, or claim that
the overall win rate proves performance in these rare cases. Preserve this study
as the data-quantity comparison. A subsequent development stage should create
additional **legally declared** games through engine actions, cover own/teammate/
opponent Small/Large cases, and label actual continuations. Report the deliberately
shifted distribution separately from natural play, retain natural-data replay,
and check both normal and declaration-focused validation before any adoption.
Set the precise generation/training specification before that stage begins;
current expanded-data learning and fixed full-match evaluation still come first.

The completed independent validation split has 45,200 choices, but just one
own-Large, one teammate-Large and two opponent-Large choices. Its corresponding
Small counts are 95/194/269. This confirms that the natural validation population
also cannot support a broad Large-interaction claim. See
`scale-validation-coverage.json`; it is not a declaration-focused holdout.

## Label signal and limits

77,587 choices (21.50%) give identical outcomes for all sampled alternatives.
156,172 contain an alternative better than the reference; 194,589 contain one
worse (those two groups overlap). Choosing the best hidden-outcome branch would
yield +44.40 mean **round** margin in this restricted sample. This is an oracle
diagnostic, not an achievable score or a prediction of full-match improvement.

`scale-train-coverage.json` retains exact counts and the input manifest checksum.
Reproduce with `choice-coverage.mjs <sealed-data-directory> <new-output.json>`.
The tool rejects incomplete/unsealed data and modified shards, and its fixture
tests verify caller roles, overlap, action and hand counts, and oracle arithmetic.
