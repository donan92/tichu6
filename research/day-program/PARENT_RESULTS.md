# Stronger-parent continuation: retain the original network

The actual parent fit/comparison process (3902) exited 0. Its frozen analyzer
validated all **65 cells**, source/model/data hashes, chunk correspondence and
complete pair IDs: **13,312 full matches + 6,656 forced-call rounds**. All twelve
student configurations have worse paired full-team mean margin than the retained
natural network; every descriptive 95% difference interval is below zero.
**No student is adopted.** The production default remains the incumbent; the
retained neural candidate still needs independent final confirmation and release.

`parent-results.json` preserves all cells, 5,000-resample whole-pair intervals
and paired differences. These are development results against bots, not human
performance or final confirmation. Each team cell has 256 mirrored pairs;
mixed, duo and each call-stress cell have 128 pairs.

| Policy                  | Team win | Team mean margin | Paired margin change [95% interval] | Mixed win | Duo win |
| ----------------------- | -------: | ---------------: | ----------------------------------: | --------: | ------: |
| Retained 296 / e4 / t10 |   76.95% |           263.96 |                                   — |    57.42% |  67.97% |
| Student 301 / e1 / t10  |   69.73% |           190.29 |            −73.67 [−101.56, −46.86] |    61.72% |  64.06% |
| Student 301 / e1 / t20  |   68.75% |           159.98 |           −103.98 [−131.72, −76.84] |    55.47% |  62.50% |
| Student 301 / e2 / t10  |   73.24% |           230.80 |              −33.16 [−60.59, −5.86] |    59.38% |  60.94% |
| Student 301 / e2 / t20  |   67.38% |           158.95 |           −105.02 [−132.54, −77.23] |    54.69% |  63.67% |
| Student 301 / e4 / t10  |   72.07% |           216.17 |             −47.79 [−79.94, −16.37] |    57.42% |  66.80% |
| Student 301 / e4 / t20  |   65.82% |           158.36 |           −105.61 [−135.21, −75.27] |    53.52% |  66.02% |
| Student 302 / e1 / t10  |   67.97% |           181.19 |            −82.77 [−114.80, −50.37] |    57.03% |  63.67% |
| Student 302 / e1 / t20  |   65.82% |           152.91 |           −111.05 [−139.26, −82.93] |    54.69% |  57.42% |
| Student 302 / e2 / t10  |   68.36% |           178.83 |            −85.14 [−115.72, −55.10] |    57.03% |  57.03% |
| Student 302 / e2 / t20  |   63.87% |           134.88 |          −129.08 [−157.64, −101.43] |    52.34% |  59.38% |
| Student 302 / e4 / t10  |   73.63% |           217.23 |             −46.74 [−73.67, −18.79] |    54.30% |  67.19% |
| Student 302 / e4 / t20  |   67.38% |           144.36 |           −119.61 [−147.95, −89.84] |    51.95% |  59.38% |

Seed labels abbreviate 202611xxx. The best observed student by team margin is
301/e2/t10, while 302/e4/t10 has the highest observed student win rate. Neither
surpasses the parent, and choosing between them does not solve that regression.
Parent Small/Large stress mean margins are 45.59 / 43.91; all student means are
lower, although some Large intervals overlap zero. Do not present forced-round
results as full-match wins or cherry-pick a better mixed-team point estimate.

## Retrospective and next action

Stronger continuation labels alone did not make a stronger replacement. The
student was trained from scratch, not initialized from or constrained to the
parent. Its validation proxy chooses among sampled alternatives relative to the
recorded action, whereas actual inference compares its scores with the compact
fallback and repeatedly changes future states. These are verified methodological
differences; their individual causal contributions are not established by this
comparison. Small proxy gains and lower prediction loss were insufficient.

Keep the original weights and stop this registered student family. Do not extend
epochs or tune thresholds on these results to rescue it. A future warm-start or
teacher-preserving update would need a separate registered design and fresh
development matches; it has not yet been implemented or validated. The next
already registered study fixes the retained parent and varies only natural
declaration confidence (`DECLARATION_CALIBRATION.md`). Exact default-policy
engineering parity passed six full matches / 8,505 actions and three actual actor
cases. Final populations remain unopened and the end-of-day release remains due.
