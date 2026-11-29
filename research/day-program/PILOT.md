# First compact-policy pilot (development only)

Freeze this specification before launching the one-day program's first optimizer.
This does not open final confirmation or amend any preceding closed study.

- Nine coefficients: lead/response/urgent power, bomb break/lead/response,
  Dragon pile points, leading Dog, original/copy-aware remainder blend.
  Remainder cost stays at 15 to remove the unidentifiable common score scale.
- Incumbent vector `[.5,.5,-1,100,20,35,.5,-20,0]` reproduces the current selector
  exactly. Center standardized coordinates there; scales
  `[1,1,2,60,30,40,1,30,.5]`, bounds ±3 except blend coordinate [0,2].
  Initial blend coordinate .1 (actual blend .05); sigma .6; population 24.
- Maintained pycma 4.6.0, two seeds 202611291/202611292, at most 16 generations
  each, or pycma's reported convergence. Objective: maximize mean terminal team
  margin across 128 fresh mirrored round pairs per candidate. All 24 candidates
  within a generation share decks; each generation/seed gets fresh TRAIN decks.
- Every eighth generation and at a converged ending: freeze the current CMA mean
  and current-generation best, evaluate on 128 mirrored **full-match** development
  pairs in both three-candidate and one-candidate/two-incumbent scenarios. This
  DEVELOPMENT population is reused for candidate ranking and is not a TEST.
- Maximum training population: 196,608 branch rounds; development adds variable
  complete-match rounds. Each selected action passes through the actual engine.
  No human gameplay, old final deals or hidden cards in the policy.
- Start with the fastest actor count supported by the resource benchmark, at
  most 16. One persistent worker pool; compact journals and checkpoints, no
  per-action files. Respect the global 21-hour training cutoff and one-hour
  pilot wall-clock cap; no new generation after either bound. Save partial
  status honestly if the cap interrupts a batch.
- Save optimizer/RNG state privately each completed generation, plus model
  coefficients, pair outcomes and source/dependency hashes. Restart only after
  the old process is verified terminal, with a recorded engineering reason.
- Baseline parity, serial/parallel replay, finite models and legal actions are
  mandatory. A pilot result supports continuation/design selection only, never
  automatic production promotion. Neural exploration and independent final
  comparison remain part of the full one-day goal.
