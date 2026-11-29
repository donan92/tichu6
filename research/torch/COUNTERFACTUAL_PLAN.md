# Contingent follow-up: action-relative rollout targets

Implemented and reviewed November26 00:03 KST after all six update-ratio arms
completed without a qualifying student. The separate fixed-source study is
running; this is not evidence of a stronger playing model. Existing learners,
weights and sealed final namespaces remain unchanged.

## Hypothesis and matched intervention

Current Monte Carlo learning assigns the same terminal team result to retained
choices in one round. The hypothesis is that fitting a common outcome level can
interfere with learning action ordering. It is not yet a demonstrated cause.

Create a fixed synthetic dataset of about4,096 pairs, each containing two legal
actions from the **same pre-action state**. Clone the state, apply each action,
and finish both branches with the same frozen heuristic continuation policy.
Use the sampled acting player's team for both final margins, divided by1,000.
Continue real caller-only ±100/±200 scoring; add no tactical reward bonuses.

Train two small students with identical initial weights, examples, batch order,
optimizer settings, update counts and strategy anchors. Only their target loss
differs, with`ea = Qa - Ga` and`eb = Qb - Gb`:

- Absolute control:`(ea² + eb²) / 2`.
- Relative candidate:`(ea - eb)² / 4`.

The absolute objective equals the relative term plus`(ea + eb)² / 4`, making the
omitted common-error term explicit. Train students directly in both arms so a
moving teacher does not become another changed factor. Reuse existing PyTorch
models/Adam, anchors, engine, observation and feature code; no new library needed.
Use two independent initial seeds and a fresh matched game evaluation. Retain the
existing score/team-behavior gates, and require independent confirmation.

## Data and evaluation boundaries

- At most4 sampled states per original synthetic round; keep each original round
  wholly in one split. Include all seven own/partner/opponent declaration contexts.
- Freeze and checksum the generated data and continuation policy before learning.
  Keep ties, negative differences and small effects; do not filter to successes.
- Input contains only the acting hand and public observation/history. Simulator
  hidden cards may determine outcomes but must never enter model features.
- Keep original state/history and both branches independent. Use common random
  continuation draws if the frozen policy is stochastic.
- These labels estimate consequences under that particular continuation policy,
  not optimal action values. Representative action enumeration remains a limit.
- Validation/evaluation observations never enter training or anchors. Match both
  arms on fresh deck pairs and opponents; do not promote from dataset fit.

## Required checks before launch

1. Swapping A/B reverses relative target; identical actions give difference0.
2. Both branches terminate legally and do not mutate the original/other branch.
3. Hidden-card changes preserve observation inputs, even when outcomes differ.
4. Adding the same constant to both Q predictions leaves relative loss unchanged;
   its common output-bias gradient is0. Team-relative reward signs are correct.
5. Actual call, Dog, Dragon, Phoenix, bomb, forced-wish and immediate-exit cases.
6. Dataset split isolation, bounded generation, checksum/optimizer/RNG resume,
   and actual small CPU/MPS end-to-end completion before a detached launch.

Conceptual motivation: [Dueling Networks](https://proceedings.mlr.press/v48/wangf16.html)
separates state value and action advantage; [COMA](https://arxiv.org/abs/1705.08926)
uses a counterfactual baseline for multi-agent credit assignment. This proposed
fixed-rollout loss ablation is neither paper's implementation or claimed result.

## Implemented protocol and operation

- Generator: `counterfactual-data.mjs`, fixed deterministic continuation,
  4,096 synthetic pairs, at most4 sampled decisions per original round. Focal
  acting seat is0 or1 so own/partner call labels are accurate; other seats are
  represented in the full continuation but not as focal training seats.
- `counterfactual_fit.py`: warm student initializers84211/52793 from the completed
  recovery controls, immutable Adam state and32,000 strategy anchors. Per arm,
  128updates, batch256, original student learning rate0.0003, anchor coefficient
  0.25. Exactly the absolute/relative loss changes. Sampling hashes must match.
  Source-round80/20 split is fixed by hash; heldout fit errors are descriptive and
  never select hyperparameters. Both split scenario counts are recorded.
- `counterfactual_eval.py`: CPU inference-only actors, all seven declaration
  contexts, mixed production/baseline/calls opponents, three learned teammates,
  256 mirrored deck pairs per model and initializer. Each model seed has its own
  fresh deck namespace; the three arms within that seed share decks.
- `counterfactual_study.py`: requires relative-vs-initial mean improvement≥5 and
  paired95%lower>0, relative-vs-absolute lower>0, nonnegative initial improvement
  on each seed, partner-overcall/missed-finish increases≤0.02 and team-first-out
  decline≤0.02 per seed. Failure records`needs_revision`, never forces a winner.
- A qualifier is tested unchanged on1,000 fresh mirrored pairs per seed with the
  same score/behavior gates. This is independent deck confirmation of the two
  trained seeds, **not a third independent training seed**. No automatic deploy.
- PID79110, caffeinate79111, launcher/source/study under
  `.research-private/counterfactual-2026-11-25/`. Active source is`source-v2`, output`study-v2`; follow`study-v2/study.json` and the
  launcher command. Source, settings, dataset, weights and results are bound by
  hashes. Resume requires unchanged settings and`--resume`; kernel locks reject
  duplicate writers. Completed experiments are not resumed. A failed partial
  dataset is preserved for audit, never silently overwritten.
- Original deadline remains November26 13:46:24 KST. Dataset generation and new
  gradient updates stop by the deadline; already prepared evaluations may finish.

## Review and engineering evidence

- A real MPS smoke caught a final-result/normal-actor-exit polling race. Fixed by
  rechecking completion after the poll wait; true early exits still fail. The
  failed first smoke remains preserved, not reused for strength claims.
- Fixed completed-fit resume to preserve exact artifact bytes/hashes. Reject
  changed data, initializer, runtime, sources, checkpoint or report. Replaced
  stale-PID deletion in the supervisor with a kernel lock. Verify expected model
  seeds and model/engine input semantics before loading prior initializers.
- Distinct model-seed evaluation namespaces prevent treating repeated deck
  samples as independent. The older recovery study was separately checked and
  already used distinct namespaces; its confidence intervals need no correction
  on this basis. Intervals remain conditional on two trained models.
- MPS`smoke-v2` completed all four4-update arms and84 games covering seven
  contexts. `mps-resume-check` stopped at3 of8 updates; resumed and uninterrupted
  runs had identical sample hashes and maximum weight difference0. Independent
  CPU evaluator integration completed28 games and read-only resume.
  -53 Python tests and177 JavaScript+57 UI tests pass, including branch isolation,
  hidden-hand input privacy, actual call scoring, special cards, loss invariance,
  optimizer/RNG resume, hash failures and duplicate-report rejection. These are
  engineering checks, not performance evidence. Root sources passed Ruff,
  ESLint/types and build; no server protocol or deployment change.

A later forced-timeout integration exposed shutdown waiting for active clients
before terminating them. Close clients and owned actors before waiting for server
closure. The first study was aborted during generation before any gradient
updates; its source/partial data remain archived. The final frozen`source-v2`
passed another full MPS`smoke-v3` before launching`study-v2`. Actual partial eval
stopped after26 of256 games in2.13seconds; resume completed256 and preserved all26
records. Do not restart archived`source`/`study`. Both active paths are recorded
in the current launcher. Models still learn play/pass only; declaration and
exchange decisions remain heuristic.
