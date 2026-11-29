# Legal-shape indexing: identical behavior, faster measured generation

The stronger-parent CPU profile attributed 53.48% of sampled execution locations
to the game engine, including repeated suit/rank scans during legal-shape
generation. Neural inference accounted for 22.65%; accelerating only the network
would leave the larger measured bottleneck intact.

`legalPlays` now indexes the first ordinary physical card at each suit/rank once
per invocation. Straight-flush windows look up that index instead of repeatedly
scanning the hand. Input order, duplicate-copy choice, option order, wish filtering,
classification and Phoenix/Mahjong handling are unchanged. There is no global
cache, retained hand reference or cross-game mutable state.

## Evidence before adoption

Frozen before/after runtimes differed **only in `src/game.js`**. The benchmark
process exited 0 and verified:

- **12,288 exact ordered legal-option comparisons**, varying hand size 0–18,
  top shape (including Phoenix/Dragon/bomb) and wishes.
- **24 full matches + 24 forced Small/Large rounds**, rotating team/mixed/duo
  roles. All results, round counts and complete action-trace hashes matched;
  each engine executed 38,276 trace actions.
- Eight separate counterfactual-data games, repeated twice for each engine.
  Every choice group, feature row, action, branch outcome and move count matched.
  Each repetition executed 20,981 transitions and 161 branches.
- Focused regression coverage for all four suits, reversed duplicate-copy order,
  actual returned card references, wishes and prohibited special substitutions.

After warming both implementations, ABBA timings were:

| Run | Implementation | Eight-game elapsed seconds |
| --- | -------------- | -------------------------: |
| 1   | Original       |                      9.451 |
| 2   | Indexed        |                      7.885 |
| 3   | Indexed        |                      7.815 |
| 4   | Original       |                      9.228 |

Mean generation throughput improved **1.190×** (about **15.9% less elapsed time**)
in this engineering workload under concurrent 16-actor training. The two repeats
are not a universal performance guarantee or production CPU accounting; exact
measurements and hashes are in `suit-index-results.json`.

The active parent data generator and queued learner retain their original frozen
engine. Do not restart or mutate them to apply this optimization mid-study.
Subsequent runtimes may use the indexed engine after the project checks pass.
This changes neither game rules nor learned strength, and does not deploy a model.
The earlier real-DO preflight used the original engine hash; final shipping must
still preflight the exact selected artifact and final application sources.

`benchmark-suit-index.mjs <before-runtime> <after-runtime> <neural-spec-json>
<new-output-json>` checks immutable source hashes and permits exactly one source
change, then runs all comparisons. Use separate engineering namespaces; do not
reuse final confirmation deals or overwrite existing evidence.
