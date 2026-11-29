# Team strategy research

Research-only candidate from the user's six tactical suggestions. It is not
imported by production or either running 24-hour experiment.

- Exchange middle singletons while protecting existing groups. Avoid handing off
  Dog, Mahjong and weak low cards by default; support a declaring partner with
  high cards. A singleton in our hand does not prove a partner can combine it.
- Estimate the number of remaining plays using a bounded partition search over
  representative legal shapes (8,192 memo states, then greedy fallback).
- Protect a teammate's control; use public plays and passes only as weak shape
  evidence. Passing is not proof that a player cannot beat a combination.
- Penalize spending K/A as low full-house kickers and conserve control cards.
- Balance hand reduction with control strength. This is a heuristic, not a
  calibrated probability of winning a trick.
- Usually avoid Phoenix over K: 13.5 loses to A. Finishing, mandatory wishes and
  urgent defense take priority over this preference; this is not a rule change.

`tests/team-strategy.test.js` covers these decisions and checks that reading
other players' card identities is unnecessary. Counts and public calls are used.

## Reproduce

```sh
node --test tests/team-strategy.test.js
node research/strategy/evaluate.mjs .research-private/new-strategy-run 256
```

Each opponent gets 256 independently seeded deals with both team assignments
(512 rounds). The manifest records source hashes and a random namespace. Results
include pair-bootstrap confidence intervals. This is development evaluation,
not the sealed final test of the current learners or a full-match deployment gate.

The initial fixed candidate lost to production: mean round margin -70.04
(95% interval -80.31 to -60.27), round win rate 24.61%, 512 rounds.
All three opponents completed: 768 mirrored pairs / 1,536 rounds, zero errors.
Mean margins against baseline and calls opponents were -53.42 and -67.73.
Do not promote this candidate or use it as an unquestioned training teacher.
No weights were tuned on that evaluation. The failure does not isolate which
principle or weighting is responsible; test one change at a time on fresh seeds.

Next learning design: use tactical scenarios as validation and compare separate
ablation candidates before creating demonstration/ranking data. A supervised
anchor may help preserve useful play during RL, but neither such an anchor nor
new training from this strategy has been implemented in the live experiments.
