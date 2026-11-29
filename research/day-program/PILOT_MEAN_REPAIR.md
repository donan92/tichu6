# Engineering correction: genotype versus phenotype export

Detected during the first pilot's development review, November 29. The frozen
pilot used `parameters(es.mean)` for its **development mean probe**. pycma's
`es.mean` is an internal genotype and can exceed the registered phenotype bounds;
one generation-8 response-power coefficient was 3.805 rather than ≤3.5.

The actual `ask()` population and `tell()` optimization are in phenotype space.
Their per-generation candidate/fitness data and best-of-generation probes remain
separately auditable. The mean probe does not feed back into optimizer updates.
Therefore the already-running hash-frozen pilot can finish unchanged, but **all
raw-mean development probes are diagnostic-only and ineligible for selection**.
Do not silently replace its original files or interpret an invalid probe as a win.

The corrected source uses the documented `es.result.xfavorite` phenotype export,
checks every coordinate against the registered bounds, and has a regression test
where the internal mean lies outside the bounds. After the pilot finishes, export
corrected means from its own verified private optimizer checkpoints and evaluate
them on DEVELOPMENT only, explicitly recording this repair. This does not open
or reuse a final TEST and does not change the optimizer, samples, fitness or bounds.

Future runtime snapshots use the corrected exporter. Preserve both source hashes,
the first-run evidence and the correction's results. Final candidates must be
frozen valid artifacts before independent confirmation.
