# Larger compact-policy development comparison

Freeze the eight valid artifacts: sampled-best and repaired-phenotype mean from
generations 8/16 of seeds 202611291/202611292. Exclude all original raw-genotype
mean probes. No new parameter search is performed in this stage.

All eight share 512 mirrored full-match pairs in the three-candidate scenario,
and 256 pairs with one candidate plus two incumbent teammates. Fresh namespaces:
`day-compact-wide-development-20261129:team` and `:mixed`. These are development
data for ranking and diagnosing seed/checkpoint stability, never final evidence.
Preserve paired margins/wins, policy coefficients and source hashes.

Rank team mean margin among candidates with mixed observed win rate at least
50%; retain leading candidates and uncertainty, without asserting superiority
from this selector. The program's independent confirmation/gates remain unchanged.
Do not repeatedly resample until a candidate looks favorable. If all are mixed
regressions, retain the incumbent while investigating on separately registered
development studies. CPU actors ≤14 when the GPU learner uses two CPU threads.

Engineering retry, November 29: the first all-eight-model request reached the
bridge's 600-second batch cap before returning an aggregate. It exited 1 and its
actor pool stopped; no partial estimate was used. Preserve `compact-wide/` and
its log. Retry the exact same eight models/decks/counts into a new directory,
one durable model batch at a time, using the independently parity-verified
archive-pruning simulator. This changes execution cost, not the comparison or
selection criterion. Save failure status and each completed model immediately.
