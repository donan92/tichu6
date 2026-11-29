# Duplicate-card planning repair: gate not met

The frozen implementation at `a19aba0` completed all 2,048 matches, 17,511
rounds and 2,937,822 accepted actions in 268.779 seconds. Zero illegal actions,
missing pairs or source mutations. The original incumbent remains the default.

| Candidate composition                | Wins / games | Win rate (95% interval) | Final score margin (95% interval) |
| ------------------------------------ | -----------: | ----------------------: | --------------------------------: |
| Three repaired planners              |  492 / 1,024 | 48.05% [45.41%, 50.68%] |            −17.60 [−35.15, +0.63] |
| One repaired planner, two incumbents |  513 / 1,024 | 50.10% [48.05%, 52.15%] |             +2.69 [−9.98, +15.29] |

The team superiority gate failed. Neither interval establishes a clear overall
improvement; the mixed result must not be described as a successful rollout.
This candidate remains research-only. The historical `learned` bucket in the
machine aggregate counts candidate-produced Small calls; **this policy is not
a neural network**.

The reproducing tests still demonstrate the local defect: initial masks can
miss a second straight, causing a Queen bomb to be used unnecessarily. Rebinding
also correctly counts two disjoint rank bombs from eight copies and does not
reuse a consumed Phoenix. Fixing that estimate did not prove that the complete
policy was stronger. The scorer remains greedy and its unchanged weights mix
estimated plays, rank strength, bomb preservation and lead control. Improving one
estimate can change their balance. This is a plausible explanation, not a causal
ablation result.

Do not tune those weights or select example-specific exceptions from these final
deals. Future work would need a separate development population, plan quality and
lead-control diagnostics, then a fresh full-match test. Keep the reproduced
cases and implementation for that work; do not activate this failed candidate.

Local cost on 256 new synthetic 18-card hands: mean 0.3825 ms, p95 1.2877 ms,
max 2.5520 ms (incumbent mean 0.0225 ms). Three dense 18-card edge cases took
0.692–2.363 ms. These are local CPU measurements, not Worker latency guarantees.
`result.json` contains the aggregate, pair-bootstrap settings and artifact hashes.
