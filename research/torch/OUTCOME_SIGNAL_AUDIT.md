# Read-only outcome-continuation diagnostic

Prepared November 26, 2026 before the bounded probe. No parameter fitting, model
selection, promotion test or deployment is part of this diagnostic. Preserve the
completed bomb-reserve policy and all earlier experiments.

## Why inspect continuation before fitting

The existing `counterfactual-data.mjs` applies the first action with the learned
player's action adapter, then finishes the round using native `botAction` on all
six seats. Its labels are conditional outcomes under that continuation, not
values under the current 223-input policy controlling three teammates against
the evaluation's opponent mix. The existing fitter and its anchors are also
221-input only and cannot directly preserve both learned scalar heads.

Earlier relative-MSE training lowered its regression loss without consistently
improving heldout action ordering or game scores. Reducing its preservation
coefficient hurt performance. These findings do not establish continuation
mismatch as the cause; merely widening the old fitter would not test or fix
that assumption. First check that the full frozen model can be used consistently
and measure how first-action outcomes depend on continuation policy.

## Bounded probe

Use a fresh private namespace and the completed bomb-feature models from both
warm lineages, 84211 and 52793. Generate seven deal seeds, both team orientations
and both models: **28 source rounds**, at most **two reservoir-sampled decisions
per round**, with the last prespecified source round capped at one decision: at most 55
state/action pairs. All three allied seats use the
full incumbent policy in source play; retain the seven declaration scenarios,
fixed mixed opponent choices and existing public history/ancillary adapters.

At each sampled multi-option decision:

- First action A is the incumbent's argmax over canonical distinct candidate rows.
- If the canonical teacher choice differs, B is that teacher choice.
- Otherwise B is one different canonical option selected by a separately seeded
  uniform draw. Keep this teacher-agreement/random stratum separate from the
  teacher-disagreement stratum in every interpretation.

Clone the same pre-action full simulator state and public history for each
branch. Apply A or B using the same learner action adapter, then finish under
each of two continuations:

1. Full frozen 223-input incumbent on all three allied seats.
2. Canonical teacher play/pass choice through the **same** learner adapter on
   those three seats.

The opposing policy, deal, team orientation, declaration scenario and all other
settings remain fixed across these four branches. This is at most **220 primary
branches**, each bounded to 2,000 moves, plus at most four duplicate-action
replays for integrity checks: **224 total branches**. Retain the original 13:46:24 KST stop
and an additional 15-minute wall limit. Stop rather than silently truncate or
replace failed evidence.

Use the full hand state only inside the simulator to determine consequences.
The scorer receives only the acting player's own cards and public 223-column
observation. Do not shuffle hidden hands into assumed independent worlds, feed
hidden cards to the scorer, or use a branch-outcome oracle as a runtime policy.
All pilot data remain private and separate from any future fitting or assessment.

## Integrity and descriptive outputs

Verify source and model hashes before and after, preserve both learned heads,
and use the frozen study's engine/action adapter. Check source and sibling-branch
isolation, repeat identical first actions, and confirm that changes to hidden
opponent card identities do not alter observation inputs. Record actual device,
source-round identifiers, model lineage and mirrored-deal grouping.

Report nonzero/tied action differences, their sign and magnitude, and sign changes
between the two continuation policies. Keep model lineages, teacher-disagreement
versus random-alternative strata, and original deal clusters visible. Report
runtime/branch completion and any errors. No result threshold selects a learning
rate, head size, loss, scalar, checkpoint or model.

The probe has only seven original deal clusters per model, shared across the
two lineages rather than independent replicated deals, and correlated decisions,
a restricted action pair and one deterministic hidden-world realization per
source state. A positive alternative outcome is not a generally observable
improvement, and hindsight choice of the better branch is not an implementable
policy. A sign reversal establishes conditional target-policy sensitivity on
that sampled state; it does not explain the earlier training failure or prove
that a new learner will generalize. The teacher continuation also differs from
the historical all-six-seat native continuation, so this is not a replay of
that old study or a complete causal decomposition of its result.

Review these findings before proposing a fresh outcome-learning protocol.
Do not launch another whole-network fit or modify any original long-running
experiment as a side effect of this audit.
