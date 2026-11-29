# Natural declaration calibration — registered before evaluation

Natural Large calls are scarce in the stronger-parent dataset. Earlier forced-call
curricula and residual updates did not establish better gameplay. This study asks
a narrower empirical question: with the retained strong card policy fixed, does
adjusting declaration confidence improve complete matches? Strategy advice remains
an adjustable hypothesis, not an additional game rule.

## Fixed policy and grid

Pin seed 202611296 / epoch 4 / choice threshold 10, model SHA256
`4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c`, and its exact
compact parameters. This reference does not change according to the concurrently
running parent-student comparison. Results cannot be applied to a different card
policy without a new comparison.

Evaluate the Cartesian product of Large control thresholds **3.5 / 5.5 / 7.5**
and Small thresholds **5 / 7 / 9**, nine policies in that order; index 4 is the
unchanged **5.5 / 7** reference. Keep the disjoint hand plan, lead-cost requirement,
teammate-call penalty, nearly-made shortcut and legal immediate finish unchanged.
Only declaration confidence changes. No exchange, bomb/pass guard, model weights,
choice threshold, game rule or private-information boundary is altered.

The research wrapper must reproduce the reference's complete traces at index 4,
including declaration permissions. Large uses only the visible first ten cards;
Small remains after exchange and before the first actual own play and first-out.
No legal response means no new call. Pending Dog, wish, teammate priority and
forced-human `allowDeclarations: false` behavior remain intact. Invalid threshold
specifications fail before any simulation. The production default stays unchanged.

## Complete development evaluation

Use fresh namespace `day-declaration-calibration-20261129-v1:<scenario>` with
**512 mirrored full-match pairs** per policy for a complete candidate team,
**256 pairs** for one candidate plus incumbents, and **256 pairs** for two
candidates plus an incumbent. Total **18,432 full matches**, 27 cells; rotate
seats and swap teams on identical full deck streams. Natural calls only; forcing
calls would erase the behavior being compared. Record candidate, incumbent
teammate and opponent call counts/successes/point contributions separately.

Retain all cells, including losses. Do not rank partial runs. Report wins, margin,
whole-pair exploratory 95% intervals (5,000 resamples, seed 731), and paired
changes against index 4. These are development comparisons with nine tested
configurations, not confirmatory proof. Consider further independent development
only when team mean margin improves and mixed/duo wins remain at least 50%; retain
the original reference otherwise. A higher declaration success percentage alone
does not justify adoption; missed calls and overall team outcome matter.

## Resources and release boundaries

Use one immutable runtime, hash-pinned artifacts, exclusive output and at most
16 CPU actors. Begin the full pool only after the existing parent comparison
actually exits; a status file alone is insufficient. Stop at a three-hour bound
or the original training cutoff, whichever is earlier, without silently shrinking
the sample counts. Engineering smoke namespaces are excluded. No final confirmation
deals or human records are used. Exact final application/DO cost checks,
independent final confirmation and the end-of-day release remain required.
