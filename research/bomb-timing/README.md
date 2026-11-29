# Team-aware bomb timing

November 25 user feedback described an opening enemy K being bombed by a bot,
followed by a low full house, while a teammate had called Small Tichu and retained
strong control cards. The screenshot is contextual evidence, not a complete
replay of the bot's private hand. Synthetic regression scenarios reproduce the
code path without publishing chat identities or real hands.

## Adopted scope

The former policy allowed any legal response bomb once the pile contained ten
points. A single K was enough, even if a calling teammate had not responded.
The new `structure-gentle-caller-support-v2` adds a narrow cooperation guard:

- Before first-out, an uncalled bot preserves its bomb while a calling teammate
  still has cards and has not passed on the current trick.
- A mandatory wish, a play that empties the bot's hand immediately, or emergency
  defense against an opponent with at most two cards retains priority.
- The preference ends when the caller passes or first-out has already been
  decided. Ordinary non-bomb responses remain possible.
- Existing protection of a teammate's winning play, combination-preservation
  scoring, and general bomb policy are retained. With no teammate calls the
  action selection is unchanged, including the earlier ten-point threshold.

This addresses the declared-teammate interference in the feedback. It is not a
claim to have solved overall bomb timing, minimum-turn decomposition or hidden
hand inference. General restrictions below were tested and rejected because
winning performance decreased. Running learning experiments remain frozen;
this patch does not retroactively alter their labels or weights.

## Rejected broad policies

Both candidates were fixed before their evaluation and used fresh namespaces.
Each evaluation included512 mirrored round pairs with three candidate teammates,
256 each with one and two candidates among old-bot teammates, and128 independent
mirrored full-match pairs to1,000 points. All actions went through the real engine.
The old policy source was captured before editing. No model training sets were
used; these are heuristic development experiments, not human-team evaluations.

| Candidate                           | Round margin,3 seats (95% interval) | Match margin (95% interval) | Match wins |
| ----------------------------------- | ----------------------------------- | --------------------------- | ---------- |
| Only urgent defense / two-play exit | -20.55 (-26.02,-15.11)              | -180.94 (-215.78,-147.54)   | 26.6%      |
| Opening restraint + late control    | -2.17 (-6.22,+1.86)                 | -25.04 (-47.66,-2.54)       | 44.5%      |

The second candidate also scored+3.13 in one-candidate teams and+2.23 in
two-candidate teams, but this did not establish an overall gain. Its full-match
regression determined rejection. Neither broad candidate is deployed or retained
as the active bot. The second evaluation contained4,274 total rounds, errors0.
The narrow final caller guard is covered by tactical tests and exact no-call
policy parity; the above negative scores are not its performance measurements.
There is no measured human-team win-rate claim for the final guard.

Use a new output directory and frozen copies to reproduce a candidate comparison:

```sh
node research/bomb-timing/evaluate.mjs before/src/game.js after/src/game.js new-output
```

Reports contain source hashes, seed namespace, per-pair results, pair-bootstrap
intervals, bomb counts and decision timings. Round and full-match scores must
not be conflated. Raw bomb counts in mixed-seat conditions have unequal exposure.
Private outputs: `.research-private/bomb-timing-2026-11-25/output` and `output-v2`.
Do not change those captured sources or tune using the neural experiments' tests.

## Regression coverage

Ten targeted tests cover calling-partner opportunity over K/valuable piles,
teammate Dragon/control protection, emergency defense, a complete legal
bomb→collect→full-house finish, mandatory wishes, finishing, ordinary responses,
straight-flush conservation for a caller, caller-pass/failed-call behavior, and
throwing proxies that reject any access to other players' card identities.
The original gentle-policy full-round parity test remains exact when no
teammate has declared. Full-suite and local Worker checks are in docs/STATUS.md.

A next learning experiment should evaluate team outcomes, opportunities to regain
lead, combinations left after playing, and caller success together. Merely adding
a large penalty to bombs or awarding points for holding the lead is not validated
by these results. The user-proposed aim remains fewer plays to a clean team exit,
not high bomb counts or immediate trick points alone. No deployment in this task.
