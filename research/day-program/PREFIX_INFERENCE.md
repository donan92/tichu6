# Reusing exact inference work without changing policy

Within one choice, the first122 own-hand features are constant. The predictor
now computes their first-layer contribution once and resumes each alternative
at the same position in the original accumulation order. No suffix is summed
separately, no multiply/add is reassociated, and no weight is quantized. The
prepared closure captures its prefix and rejects reuse with another hand.

The frozen original predictor and both new execution paths produced bit-identical
values on240 synthetic vectors. The16 alternating-order timing repetitions,
including prefix setup, gave a median elapsed ratio0.783. An earlier run reported
upper-median0.803; a second run corrected the even-sample median calculation and
added source-integrity recording, without changing inputs or the implementation.
These are microbenchmarks, not game strength or phone latency.

Actual original and optimized SQLite Workers were then compared under the same
concurrent evaluation load, with identical artifacts/fixtures, alternating order
and declaration permissions. All720 paired decisions matched; mean inference
elapsed time11.646→9.792 ms (ratio0.841), p9536→32 ms. See the complete paired
measurements in `prefix-do-comparison.json`. Earlier standalone Worker timings
occurred under different load and are not used to claim a speed improvement.

Optimized warm99916 and restored72667 exited0, covering2,172 real Worker
requests; all owned Workers stopped143. After the calibration pool closed,
replay11190 exited0 with **4,096 full matches +1,024 stress rounds and5,870,859
exact actions** from the already completed parent replication. No new strength
population was used. Source/input hashes were checked before and after.
See `prefix-worker-preflight.json` and `prefix-application-trace-parity.json`.

Full49880 passed366 unit and119 UI tests. Check/format71801 and build97014
passed. The whole-repository final freezer also passed its synthetic Git tests.
The inference change is compatible with the parent, but a newly selected model
still needs its own exact artifact and application preflight. No release or final
population is authorized by these engineering results.
