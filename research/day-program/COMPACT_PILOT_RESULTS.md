# First compact-policy pilot: development evidence, not promotion

Both 16-generation seeds completed normally, approximately 231,661 simulated
rounds in 19.7 minutes including development matches. The 768 actual sampled
models all passed the registered bounds audit. Full aggregate parameters and
metrics are in `compact-pilot-results.json`; no raw human records are included.

The genotype/phenotype export defect is documented in `PILOT_MEAN_REPAIR.md`.
All original raw-mean probes are excluded. Correctly exported means were freshly
evaluated on the existing DEVELOPMENT namespaces, with immutable originals kept.

| Candidate                           | Team win rate | Mixed win rate | Team mean margin |
| ----------------------------------- | ------------: | -------------: | ---------------: |
| Seed 1, generation 8 sampled best   |        58.20% |         52.73% |           +60.08 |
| Seed 1, generation 8 repaired mean  |        56.64% |         51.56% |           +65.23 |
| Seed 1, generation 16 sampled best  |        54.69% |         52.73% |           +43.91 |
| Seed 2, generation 16 repaired mean |        54.69% |         54.30% |           +35.94 |

Each cell uses 128 mirrored pairs / 256 full matches. These are checkpoint
selection data with repeated comparisons: the largest observed win rate is not
a confirmed gain. No independent final population was opened or model deployed.

The promising direction is joint outcome optimization of card/plan/control
weights, rather than another isolated declaration predictor. Both seeds retain
positive development margins, but more training generations did not consistently
improve full-match results. Preserve earlier candidates and compare them on a
larger development set before allocating more optimization compute. The neural
data policy uses the first seed's valid generation-8 sampled candidate as one
mixture component; it does not presume that candidate is the final winner.

CPU actors reached approximately 1,553–1,560% utilization on the 16-core machine.
The separate card-choice GPU update smoke measured about 668,000 groups/sec on
MPS versus 225,000 with two CPU threads. This kernel benchmark excludes data
generation, validation, export and complete training time; do not present it as
overall end-to-end acceleration.
