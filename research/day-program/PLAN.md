# One-day outcome-driven bot program

User authorization starts **2026-11-29 06:46:55 UTC (15:46:55 KST)** and runs
through **2026-11-30 06:46:55 UTC (15:46:55 KST)**. Goal: find the strongest
supported model within this day, then deploy the selected best policy and verify
production. Do not replace this objective with a completed diagnostic. The user
also explicitly requires maximizing useful local-computer resource utilization.

## Evidence and direction

All preceding studies stay closed. Their failed final populations are never
training inputs or reopened selection sets. Main starts at `0a99057`, with
`structure-gentle-declarations-v3` as the incumbent. Recent evidence shows that
pre-exchange Small prediction did not generalize to the actual match objective,
and correcting one greedy remainder estimate did not establish stronger play.

This program prioritizes **actual team outcomes from the current JS engine**:

1. A compact outcome-optimized scoring model, using maintained `cma` ask/tell
   optimization, common random deals within each population and changing TRAIN
   deals across generations. Learn the balance between remainder estimates,
   control strength and bomb use together. Preserve engine legality; tactical
   preferences are hypotheses, not new rules.
2. A neural action-value/ranking candidate using fresh actual-engine transitions
   and paired action continuations. Train on MPS, with TRAIN-only normalization,
   separate game groups, early selection on development outcomes and independent
   final evaluation. Diagnose whether it adds value beyond the compact model.
3. Select on development data, freeze candidates, and compare full 1,000-point
   matches against the incumbent, other candidate family, diverse opponents and
   mixed teammate policies. Reserve the final three hours for confirmation,
   local Worker compatibility, release checks, deployment and live smoke.

The plan is staged and adaptive on **development** evidence. Freeze each concrete
pilot/learner specification before it starts; record changes and stop unsupported
paths rather than blindly consume the day. Final confirmation is not a tuning
set. At most two frozen finalists enter confirmation; use 97.5% intervals for
each to account for those two comparisons. A global-best-policy claim is not
possible from these experiments: report best measured eligible model and limits.

## Resource use

Fresh reading: 16 physical/logical cores, 64 GiB unified RAM, 621 GiB disk free,
zero swap I/O. Benchmark 8/12/14/16 CPU actors on identical disjoint engineering
tasks; choose measured throughput while leaving the desktop usable. Use up to
16 actors when no learner needs CPU; normally 14 actors plus two learner threads.
Use Apple MPS for meaningful neural batches; compare CPU for tiny-network kernels
instead of occupying GPU without a throughput gain. Never stop unrelated apps.

Keep vectorized feature batches and replay in RAM rather than millions of tiny
files. Grow useful replay/cache as supported by measured throughput, up to 40 GiB
process allocation, maintaining at least 8 GiB available/reclaimable headroom.
Respond to memory-pressure warnings or increasing swap by reducing buffers and
actor concurrency. Disk safety floor 80 GiB, run-artifact cap 120 GiB. Record
CPU/actor throughput, RSS, MPS allocation and data/fit/evaluation timings. Do not
allocate memory merely to report a high utilization percentage.

## Validity and delivery

- Observations contain own cards/known exchanges and public history/counts only.
  No opponent/teammate hidden hand enters the policy. Synthetic complete states
  may be used by the simulator to compute outcome labels.
- Baseline parity, action legality, deterministic replay, source hashes, bounded
  rounds/actions and finite features/weights are mandatory before a long run.
- Freeze a private runtime snapshot per run. Editing main must not silently alter
  active actors. Append compact journals with durable checkpoints; inspect live
  process handles before considering a job stopped or launching a replacement.
- Use new namespaces for TRAIN, development and final. Pair whole deck streams
  across swapped teams and bootstrap whole pairs. Report win rate separately
  from score margin; neither imitation nor lower MSE proves improvement.
- A new policy needs positive confirmed match advantage over the incumbent,
  mixed-team noninferiority (lower bound ≥45%, mean ≥50%), no material regression
  against the prespecified opponent set, and acceptable actual Worker cost.
- If no challenger qualifies, incumbent is the best supported fallback. Do not
  deploy a statistically inferior model to manufacture completion; report this
  honestly while still finishing the authorized production release/verification
  of the selected best policy at the end of the day.
- Main is canonical. Push validated `[CF-Pages-Skip]` checkpoints. Final release
  requires version/locale notes, all project checks, fresh local Worker suites,
  backend deployment, frontend confirmation and an authenticated minimal live
  smoke without a production load test. Preserve live state and rollbackability.

## Research grounding

CPU-parallel outcome optimization is motivated by
[Evolution Strategies (2017)](https://arxiv.org/abs/1703.03864); implementation
uses the maintained [pycma ask/tell interface](https://cma-es.github.io/apidocs-pycma/cma.evolution_strategy.CMAEvolutionStrategy.html).
The neural track draws on action encoding and parallel actor learning in
[DouZero](https://arxiv.org/abs/2106.06135). These sources motivate techniques,
not a claim that either method already improves six-player Tichu.

## Progress cadence

Record durable status at each generation/checkpoint. Review major training trends
about every two hours as previously requested, plus immediate failures or phase
transitions. Keep the active goal open until the day program and verified release
are actually finished; a saved checkpoint is not completion.
