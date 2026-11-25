# Current-rule 24-hour learning experiment

This is local research, not a production bot or an automatic model deployment.
It imports the current authoritative game engine (including exchange revision
and per-caller scoring). Timers are not wall-clock waits in simulation: legal
turns resolve immediately, and server reconnect transport is not learned.

## Frozen protocol

- Six 221-feature DMC models: seeds 411, 522, 633, each with random and teacher
  warm-start arms. Same initial weights, decks and opponent schedule per seed;
  both arms receive the same number of subsequent reinforcement updates.
- Warm arms first get 1,000 fresh production-bot rounds, up to 32 reservoir
  examples per round, using a small pairwise ranking objective. Report the extra
  imitation updates separately; total compute is not equal between the arms.
- Training alternates self-play and production, old-baseline and declaring-bot
  opponents. DMC reward is actual team score margin / 1,000, not an LLM label.
  Non-play stages use the current production heuristic. Only play/pass is learned.
- Learning uses only the acting hand, public card counts and public history.
  Other hands are replaced by null placeholders before calling the model.
  Legal candidates still use representative engine combinations. Full suit
  enumeration, out-of-turn bombs, learned declarations/exchanges and match-level
  planning remain limitations. A longer run does not establish stronger play.
- Independent namespaces separate imitation, training, validation and final
  decks. Validation uses 256 mirrored pairs across three opponents, after
  warm-up, every two hours and at the end. Keep each model's best checkpoint;
  never replace a better checkpoint just because training loss decreases.
- Freeze the primary by validation mean before opening the final set. Evaluate
  1,000 new mirrored pairs per production/baseline/declaring opponent, plus
  one- and two-model-seat mixtures with production teammates. Final results
  never feed back into weights or model selection. Primary gate: mean >=10
  against production and paired bootstrap 95% lower bound >0. Passing alone
  is not authorization to deploy; also review runtime and partner performance.
- The 24-hour wall-clock window includes imitation and periodic validation.
  Finish the current six-model cycle at the deadline, then final validation and
  sealed evaluation. Consequently the process can finish after 24 hours.
  Local CPU, six model worker threads after the resource upgrade, no paid/cloud
  training and no per-turn LLM calls.

## Human reference

The operator fetched retained consented records through the authenticated export
endpoint. Private input and credential files live only in `.research-private/`
(owner-only permissions, excluded from Git, formatting and linting).
The export on November 25 contained one complete round / 69 human events. All
fell into the deterministic match-group training partition; validation/test
partitions were empty. `human-review.mjs` reads only that training partition.
All 57 play/pass decisions were legal under the current engine. Of 18 plays,
17 appear in representative candidates and one does not. This illustrates the
candidate-coverage limitation; it is not an invalid human move.

These few rows are a compatibility/opponent-diversity reference, not repeated
neural training examples. They lack current-pile and complete-history inputs
required by this model. Do not invent missing inputs or claim human-trained
weights. Export omits dates, and the 80KiB buffer may evict older rounds: these
records cannot be described as all of yesterday's games or dated precisely.
Do not open held-out human partitions for tuning or publish raw hands.

## Run and recover

Run from an immutable copy of the source with its pinned node_modules available:

```sh
node research/day/train.mjs --hours=24 --out=/absolute/private/output
node research/day/train.mjs --resume --out=/absolute/private/output
```

`--smoke` exercises warm-up, three matched update cycles and sealed evaluation
with two pairs per condition. Never use smoke scores as strength evidence.
An existing run requires explicit `--resume`; source hashes must match. The
original deadline is retained, so downtime is not silently added to the budget.
The exclusive PID lock prevents concurrent writers. After final evaluation is
opened, resume refuses to reopen that set; preserve partial results for review.

Checkpoint every 25 cycles or 60 seconds (whichever comes first); warm-up every
25 teacher rounds. Adam moments and iteration, weights, counters, namespace,
validation-best references and original deadline are saved. Two rotating slots
and an atomic checkpoint pointer preserve the previous committed generation
until the next completes. Model and optimizer file hashes are verified on resume.
At most the uncommitted cycle/window repeats following an abrupt interruption.
SIGTERM/SIGINT stop cooperatively. A stopped validation rolls back to the last
committed checkpoint on resume. Best models are immutable files.

Inspect `status.json`, `checkpoint.json`, `learning.jsonl`, `final-manifest.json`
and `final-report.json`. Status includes PID, deadline, updatedAt, stage,
per-model gradients, initial/current weight hashes, RSS and tensor count.
No run is complete merely because it launched. Check status=complete, finite
metrics and final-report.complete=true before reporting a result. Do not restart
completed runs, extend the deadline, alter frozen hyperparameters or deploy
weights without a new decision. The computer must remain powered on; a
process-scoped caffeinate assertion prevents idle sleep, not shutdown/reboot.

## Resource upgrade (November25)

The user subsequently requested full local resource use and allowed Python and
large teacher models. The original serial run stopped gracefully at cycle2536.
Model weights, Adam moments, RNG namespaces, validation history and deadline were
migrated into a new output, with a source-hash audit. The old source/output remain
archival and MUST NOT be restarted. Two full rounds of serial/worker updates
matched bit-for-bit, including Adam data (local variable names differ).

Active paths: `.research-private/day-2026-11-25/source-parallel` and
`output-parallel`. Use `--resume --parallel`, never the old source. Six persistent
workers own independent models and optimizers; complete cycles remain synchronized
before committing checkpoints. The main process maintains weight mirrors for
existing artifact/evaluation compatibility. Independent validation runs in parallel.
Observed throughput increased from1.99 to5.00 six-model cycles/second in separate
local intervals (about2.5×, not a controlled hardware benchmark). The new GPU job
can reduce these rates through shared CPU/memory contention.

A separate large-model GPU experiment is described in `research/torch/README.md`.
It has new namespaces and its own validation/final sets; its single-seed,
asynchronous learning results must not be represented as the original paired
ablation. Both stop training at the original November26 13:46:24 KST deadline,
then perform their final evaluation. No new24-hour window was silently added.
