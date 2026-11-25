# Contingent follow-up: action-relative rollout targets

Design reviewed November25 22:42 KST. **Not implemented or launched.** First
finish the active update-ratio comparison; consider this only if its completed
development results require another revision before the original deadline.
Never change the existing frozen learners or reuse sealed final results to tune.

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
