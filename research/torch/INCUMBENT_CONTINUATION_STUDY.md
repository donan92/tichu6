# Outcome targets under the frozen incumbent continuation

Preregistered November 26, 2026, before generating this comparison's training
data or opening its evaluation games. This follows the completed
[bomb-reserve study](BOMB_RESERVE_STUDY.md). It tests **which fixed policy
continues a counterfactual branch**, with identical source decisions, first
actions, input features, fitting settings and preservation examples in both
arms. No outcome from the preceding studies is reused as a training target.

## Evidence and falsifiable hypothesis

The complete 223-input incumbent improved against its preceding initializer by
25.41 points (paired 95% interval 14.67 to 36.20), but still trailed the
same-adapter teacher reference by 18.18 points (interval -31.13 to -4.95).
Its promotion gate failed. The two learned scalar heads and their base network
form the new fixed initializer; neither scalar is a hand-selected bonus.

The earlier [counterfactual pipeline](COUNTERFACTUAL_PLAN.md) applied the first
move through the learner adapter and then continued all six seats with native
heuristic actions. Those labels describe that continuation, not the current
incumbent playing three teammates against the evaluation opponent mix. Earlier
relative-value fits reduced loss without consistently improving heldout action
ordering. Weakening the preservation coefficient subsequently reduced game
score. These failures do not establish that continuation mismatch caused them.

A bounded private diagnostic used the complete incumbent, matching first moves,
hidden deal, opponent policy and ancillary adapter while changing only the
three teammates' continuation between incumbent and teacher choices. It found
11 strict preference reversals among 55 distinct action pairs; including changes
to or from ties, 26 pairs changed sign category. This demonstrates conditional
target dependence in those sampled worlds. It does not establish that a model
can predict the better action from its permitted observation.

The diagnostic had only seven shared deal clusters per model, 28 source rounds,
55 correlated pairs, 224 branches including four repeated branches, and no
first-action immediate-finish pair. Teacher-disagreement and agreement/random
alternative strata remained separate. A NumPy-scalar summary serialization
failure required a technical replay with the same frozen namespace, deals,
weights, scripts and original wall deadline; it added no independent samples.
Original failure artifacts and recovered raw events are preserved under
`.research-private/outcome-signal-2026-11-26/`, with independent review in
`recovery/independent-review.json`. Neither this pilot nor an oracle choice
using its hidden-world outcomes is a deployable strategy or strength estimate.

**Hypothesis:** with the full stronger initializer preserved, learning
action-relative outcomes under its own fixed teammate continuation improves
actual play more than learning outcomes under a fixed teacher continuation.
The comparison may fail through noisy hidden-world labels, limited features,
preservation conflict or insufficient fitting. No winner is required.

## Fixed initializer, features and optimizer

Use the completed bomb-feature artifacts descended from warm model seeds
**84211 and 52793**. Bind each artifact's weights, report, completion marker,
calibrated residual ancestor and original warm initializer. Preserve all prior
artifacts; never overwrite a best pointer or resume a completed experiment.

Every source policy, counterfactual incumbent continuation, fitting forward pass
and learned-policy evaluation uses the complete score:

```text
Q_theta(x) = MLP_theta(x[0:221]) + w_residual * x[221] + w_reserve * x[222]
```

The existing canonical residual-play feature and binary remaining-bomb feature
are unchanged. Their learned coefficients are fixed bitwise in both arms.
Train only the original 221-input MLP. Loading a 221/222-input fallback or
silently dropping either head is an error. Both trained exports retain explicit
`featureMode: "bomb-feature"`; the arm identifies its target continuation, not
a different feature mode.

Before restoring the original warm student's Adam state, verify that every
current MLP tensor is bitwise equal to the corresponding warm MLP tensor. This
holds because the two intervening calibrations froze that network; verify it
from artifacts rather than assuming it from the experiment names. Restore Adam
only for those MLP parameters, with the original parameter ordering, moments,
step counts and hyperparameters. Neither scalar enters the optimizer. Reject
an incompatible ancestry or changed tensor instead of resetting the optimizer.

## Fresh matched source decisions and two label arms

For **each** initializer, generate **4,096 fresh paired decisions**. Use distinct
model-seed namespaces and no prior training, pilot, heldout, development or final
decks. Within a seed the two arms share the exact same source trajectories,
sampled states/history, first action pairs and approximately 80/20 source-round
split. Keep every original source round wholly in one split.

Source rounds use the frozen complete incumbent on all three seats of one team,
alternating teams normally, with the fixed baseline/production/calls opponent
schedule on the other team. Include all seven self/partner/opponent declaration
scenarios. Declarations, exchange and collection remain heuristic and common.
Retain at most four sampled decisions per source round. Record scenario counts
and the actual acting-seat call context; a scenario named relative to the
original focal seat is not automatically the same role for another teammate.

For each sampled decision:

1. Enumerate the existing representative legal options and their full 223-column
   public/own-hand inputs. Canonicalize float32-identical options for alternative
   sampling, without changing the raw incumbent argmax or played first action.
   Exclude groups without a feature-distinct alternative.
2. Compare the incumbent's selected action with one uniformly sampled distinct
   canonical alternative. Randomly flip A/B orientation. Do not substitute the
   teacher's chosen action, prefer positive examples, or select alternatives by
   their rollout return. Pair and source-sampling RNG streams must not depend
   on which continuation is executed or how many moves a branch takes.
3. Clone the same complete synthetic state and public history for each first
   action and each continuation. Apply first actions through the unchanged
   learner adapter, including Dog target, Mahjong wish and canonical Phoenix
   rank. Neither branch may mutate the source or another branch.
4. Finish both actions under each of the following fixed continuations. Only
   play/pass choices for the three controlled teammates differ:

| Arm                                | Controlled teammates after the first move                               |
| ---------------------------------- | ----------------------------------------------------------------------- |
| `teacher-continuation` control     | Canonical frozen teacher choice through the same learner action adapter |
| `incumbent-continuation` candidate | Full frozen 223-input incumbent choice through that adapter             |

Both continuations use the same fixed opposing policy, caller scoring, other
phases and deterministic environment. The teacher-continuation control is
**not** the old native-heuristic-all-six-seats pipeline. Neither continuation
uses the model being fitted; generate and freeze targets before updates.

The target for each branch is the final score difference for the original
acting player's team, divided by 1,000. Include real caller-only +/-100 and
+/-200 scoring. Preserve ties, small effects and unfavorable alternatives.
Do not add tactical rewards, select a hidden-world oracle at runtime, or
shuffle hidden hands into histories that may be inconsistent with them.

Emit two datasets whose row ordering, round identifiers, public contexts,
features, A/B orientation and source-state/history fingerprints match exactly;
**only the two return fields may differ**. Hidden simulator state can determine
the labels but never enters model features or a player's observation. Full
state fingerprints are integrity metadata, not model inputs.

## Fresh preservation anchors and fixed fitting schedule

For each seed, generate **32,000 fresh incumbent-ranking pairs** in a separate
namespace reserved exclusively for training anchors. Use the same frozen full
223-input incumbent, three controlled teammates, fixed opponents, declaration
coverage and at most four retained decisions per source round. Each anchor
compares the incumbent-chosen option with a uniformly sampled distinct
canonical alternative. Preserve all 223 columns, including both head inputs.

No counterfactual heldout source, evaluation trajectory or pilot record may
enter these anchors. The two arms within a seed share exactly the same anchor
bytes, labels, source fingerprints and sampled anchor indices. These labels
preserve the current learned initializer's decisions; they do not assert that
those decisions are optimal. A fixed argmax tie is still the incumbent's
defined choice, not evidence of a strictly superior action.

Keep the fitting procedure identical across arms:

- Relative outcome loss `((Qa - Qb) - (Ga - Gb))^2 / 4`.
- Incumbent-ranking hinge with margin 0.1 and coefficient **0.25**, computed
  using the full score including both fixed heads.
- **128** updates, batch size **256**, original Adam learning rate **0.0003**
  and hyperparameters, and the existing deterministic sampler seed **917**.
- Same initial MLP, Adam state, pair indices, anchor indices, update count and
  checkpoint schedule. Record and compare exact sampling hashes.

The known conflict between outcome and preservation gradients is a limitation,
not permission to weaken the coefficient, remove anchors, change the loss,
rescale features, add updates or choose a checkpoint after seeing results.
The inherited scores were fitted for ranking rather than calibrated team
returns; regression fit alone is therefore especially insufficient evidence
of policy improvement. Do not retune their scalar coefficients to address this.

## Diagnostics and actual-game gates

Report both fitted models on the **same heldout inputs under both label sets**.
For each label set, retain the original round split and report ties, non-tied
ordering accuracy, relative MSE and predicted gap distributions. Do not compare
each arm's own MSE as though its targets were identical. Report incumbent-anchor
agreement, full-option argmax changes where available, and fixed-head equality.
These are descriptive checks, not hyperparameter selectors or substitutes for
game evaluation. A lower value loss does not demonstrate better top choices.

Evaluate four policies on **256 new mirrored deal pairs per seed**:

1. The complete frozen 223-input initializer.
2. The model fitted to teacher-continuation labels.
3. The model fitted to incumbent-continuation labels.
4. The frozen teacher-choice reference through the common learner adapter.

All three learned policies retain `bomb-feature` scoring. Match deals, roles,
seven declaration scenarios and mixed opponents within each seed; use distinct
fresh evaluation namespaces between model seeds. Control three team seats.
The trained control is no longer an identical zero-head copy of the initializer.

The incumbent-continuation candidate must pass every existing requirement:

- Versus initializer: mean gain at least five points, paired 95% lower bound
  strictly positive, and nonnegative mean change for each model seed.
- Versus teacher-continuation control: paired 95% lower bound strictly positive.
- Per seed versus initializer: partner-overcall and missed-immediate-finish
  rate increases at most 0.02, and team-first-out decline at most 0.02.
- Versus teacher reference: paired 95% lower bound strictly positive and
  nonnegative mean change for each seed.

Only an unchanged candidate passing all gates proceeds to **1,000 fresh mirrored
confirmation pairs per seed**, with all four policies and the same gates.
This confirms new decks for the same two trained lineages, not an additional
independent training seed. Do not extend an opened evaluation, select a best
intermediate checkpoint or force confirmation after failure. No automatic
production deployment follows a passing result.

## Engineering, isolation and stopping rules

- Freeze source/runtime, initializer ancestry, dataset/anchor hashes, sampling
  fingerprints, split indices, optimizer state and arm settings. Validate that
  the two datasets differ only in returns before any fitting.
- Verify full223 inference and both fixed heads on the actual scoring device;
  prove initializer parity, scalar immutability through optimizer updates and
  export/reload, and exact warm-MLP/Adam restoration before training.
- Test branch/history isolation, identical-action reproducibility, reward-sign
  reversal when swapping A/B, hidden-card input invariance, canonical duplicate
  handling, actual special-card/call scoring and invalid feature widths.
- Test deterministic sample/anchor schedules, interruption/resume with exact
  optimizer/RNG restoration, changed-artifact rejection, read-only completed
  resume, bounded child cleanup and no writes to upstream studies.
- Persist raw completed evidence before summaries, use exclusive publication
  and preserve failed partial artifacts. A reporting repair cannot silently add
  observations or replace a failed run. Verify a bounded end-to-end CPU/MPS
  smoke before a full launch and independently reproduce selection afterward.

The original four long-running learners, their sources and sealed final sets
remain untouched. Stop new data generation and gradient updates at the original
**November 26, 2026 13:46:24 KST** deadline; already prepared evaluations may
finish. Do not prolong the deadline to rescue this experiment. Record incomplete
work honestly. Any successful result would support this continuation comparison
under its stated policies and data, not causally explain earlier 221-input
failures, establish hidden-state belief accuracy, or prove human-team strength.

## Completed result — November26 08:44 KST, audited09:03

The preregistered comparison completed4,096 paired examples and32,000 fresh
preservation anchors per model lineage, four128-step fits and4,096 evaluation
rounds. Sources, full223 inference, exact inherited scalars and sampling
schedules remained intact. Independent audit reconstructed every evaluation
record/report/selection and recomputed144,384 unique pair/anchor feature rows
with zero mismatches. Private evidence is
`incumbent-continuation-2026-11-26/independent-audit.json`.

| Candidate comparison           | Mean score change | Paired95% interval |
| ------------------------------ | ----------------: | -----------------: |
| Complete frozen initializer    |            -13.70 |    -25.26 to -2.76 |
| Teacher-continuation control   |             +1.05 |     -7.52 to +9.89 |
| Same-adapter teacher reference |            -42.36 |   -55.20 to -28.87 |

Both model seeds decline against their initializer (-13.16/-14.24). One
missed-immediate-finish guard fails: +4.67 percentage points for84211 versus
-4.35 for52793. Partner-overcall changes are+0.03/+0.55 points and team-first-out
changes-1.17/-1.56 points. Overall status is `needs_revision`; no confirmation
or deployment was performed. The small control-relative difference does not
establish an advantage for incumbent-continuation labels.

Heldout incumbent-label relative MSE falls0.01183→0.01078 and0.00994→0.00865,
but non-tied ordering accuracy changes56.32%→56.01% and54.30%→55.02%.
Fresh training-anchor pair agreement falls100%→96.79%/96.28%. Thus lower
regression error did not produce better game play or consistent ordering gains.
These observations do not by themselves identify the cause. A follow-up must
separate training-only gradient/ranking diagnostics from these heldout and
development outcomes, preserve this failed experiment, and use a fresh
registered comparison rather than retune an opened checkpoint.
