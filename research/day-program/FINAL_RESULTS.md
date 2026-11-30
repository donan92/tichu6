# One-day final confirmation — neural candidate selected

The fixed independent confirmation completed27,648 full1,000-point matches
(13,824 mirrored pairs across all comparisons). Actual supervisor61071 exited0;
runner, analysis, sources, configuration and chunk journal are sealed. Both
candidates passed every registered statistical gate; the neural candidate also
won the direct comparison. The selected policy is
`neural-choice-c0d2b139ff363bf5-t5-v1`, with no post-final tuning.

## Results

Intervals below are97.5% whole-mirrored-pair percentile bootstrap intervals,
10,000 resamples, fixed seed20261130. The denominator is full matches, not rounds
or individual decisions. These are comparisons of the selected trained artifact,
not uncertainty across arbitrary training seeds or proof against human teams.

| Comparison                                        | Matches | Neural win rate | 97.5% interval | Mean final score margin |
| ------------------------------------------------- | ------: | --------------: | -------------- | ----------------------: |
| Three neural bots vs incumbent                    |   8,192 |          80.20% | 79.30–81.08%   |                 +308.61 |
| One neural + two incumbent teammates vs incumbent |   2,048 |          61.67% | 59.67–63.62%   |                 +118.64 |
| Two neural + one incumbent teammate vs incumbent  |   1,024 |          73.34% | 70.70–75.98%   |                 +229.00 |
| Neural team vs current-rule-compatible legacy     |   1,024 |          98.54% | 97.66–99.32%   |                 +644.87 |
| Neural team vs compact finalist                   |   2,048 |          72.51% | 70.51–74.46%   |                 +229.37 |

Primary margin interval: +301.34 to +315.77 points. The compact finalist's
incumbent win rate was55.11% [54.16,56.08], margin+55.93 [49.12,62.86]. Its
mixed/duo means52.39%/53.91% also passed. Direct neural superiority is established
on both win rate and margin; no resource tie-break was needed.

The incumbent's legacy win rate was89.55%. Neural paired legacy improvement was
+8.98 percentage points [6.84,11.23], so the fixed regression guard passed.
Mean margin is a difference between final team scores in a1,000-point-target
match; it is not a win probability or a guaranteed bonus each game.

## Compatibility failure and same-deal replay

The original run failed at its first legacy comparison because frozen v0.8.5
selected an illegal Dog recipient under current rules. No partial score analysis
preceded the documented [compatibility amendment](FINAL_COMPATIBILITY_AMENDMENT.md).
The original baseline file, candidate artifacts and all rules remained unchanged.
A research-only adapter replaces only illegal Dog/Dragon recipients with the
first current legal recipient; use this precise opponent description.

A new immutable runtime recomputed the identical fixed final deal streams.
All44 previously completed chunks,5,632 pairs/11,264 matches, reproduced exact
results and action-trace hashes before final analysis. They are not additional
independent samples. Both the failure evidence and corrected complete evidence
remain preserved. There were no extra pairs, new seeds, tuned thresholds or
alternate final candidates after observing results.

## Decision, engineering and limitations

Retain raw model SHA256
`c0d2b139ff363bf53b49eb536824a7910a3a13ced21e3d8f5a8778e21284d9d5`
and threshold5. The larger-teacher and fresh-policy studies failed their fixed
promotion gates; neither replaces this candidate. This is the best supported
candidate measured in this program, not a globally optimal strategy.

The actual application already reproduces17,041,510 evaluated actions exactly.
Local SQLite Worker parity/restoration, hidden-hand guards, dense duplicate-suit
hands and a one-hour100-identity/100-bot soak passed. The soak completed125 rounds
and6 matches; it is not production load/quota evidence. Final evaluation used16
CPU actors; a start snapshot measured1,532% CPU,~1.48 GiB RSS and zero swap.
MPS was used for meaningful neural training; memory was not allocated merely
to increase a utilization percentage.

Release0.8.52 was deployed with this exact model and verified practice-loading
changes. Worker5939f9e9… and Pages8395091a… are live. The owned-room bot/reconnect
smoke passed and all eight asset checks across public/canonical URLs matched.
Release-commit Verify/Python/Pages CI passed. See
[release evidence](release-0.8.52-verification.json) and `docs/STATUS.md` for
exact versions, checks and rollback identifiers.
Physical-phone rendering and performance with real human teammates remain
unverified. Future improvements require fresh independent experiments rather
than repeatedly selecting against this final population.
