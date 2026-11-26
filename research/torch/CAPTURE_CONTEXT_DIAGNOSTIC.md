# Public captured-score context diagnostic

Registered November 26, 2026, before replay. This continues the conditional
three-day program, ending November 29 16:47 KST (1795938420). It is a bounded
training-data diagnosis, not another evaluation or a model-strength claim.

## Evidence and question

The corrected-scoring challenger pilot completed and passed independent audit,
but failed its improvement gate: candidate minus initial +1.455 points (paired
95% -7.044..9.785), minus uniform control -0.811 (-8.790..7.139). Preserve the
closed experiment. Do not extend its fit, reopen its evaluation or change gates.

The frozen `research/day/experiment.mjs` observation omits per-seat captured
points. Its 221-feature encoder retains current pile points, aggregate played
cards and prior match scores, but not captured-point ownership. The two added
features describe residual play count and bomb presence, not that ownership.
The application explicitly exposes per-seat `capturedPoints`; this information
is public. Corrected fifth/sixth settlement routes those captured points by
finishing order. This is a concrete representation omission, not proof that it
caused the failed pilot or that adding it will improve play.

Measure how much the already captured points contribute to conditional action
return differences in existing training worlds, without changing those worlds.

## Fixed sample and replay

- Reuse only the completed challenger pilot's **TRAIN** partition, according to
  its original source-round hash and fit namespace. Select the first **56
  complete source rounds per lineage** in original journal order, keeping all
  retained decisions (at most four each). Maximum: 448 states and 1,344 unique
  incumbent-continuation branches across A/B/C. Selection uses identifiers and
  partition only, never outcomes, captures, disagreement or fitted-policy scores.
- Preserve original lineage 84211/52793, pretrained initializer, source
  namespace/seed, declaration/opponent schedule, A raw argmax, B highest distinct
  challenger, C uniform alternative and orientation draw. Compare every source
  hash, feature/score row, action selection, branch value/move count/trace and
  source trace against the stored training journal. Duplicate first actions share
  one branch. Any mismatch stops the diagnostic; never accept a changed rollout.
- Copy the frozen corrected-scoring 49 base files and two additive challenger
  data files unchanged. Create a separate instrumented incumbent module whose
  only difference is extra terminal metadata in the branch return object.
  Verify the exact diff and all parent hashes. No edits to the closed pilot,
  original engine, initializer metadata, raw journals or evaluation artifacts.
- First run an engineering smoke on the first seven TRAIN rounds per lineage.
  Then run the fixed 56-round diagnostic under a **20-minute** cap, additionally
  bounded by the global deadline. Replayed smoke/full observations overlap and
  are not new independent samples. No gradient updates or fresh evaluation.
  Preserve failures and partial output; never silently extend or overwrite.

## Exact decomposition

At a retained state let `P_i` be the integer point sum of seat i's already
captured cards. For branch j, derive each seat's final recipient from the actual
corrected settlement: first–fourth to its own team, fifth to the first finisher's
team, sixth to the sixth player's opposing team. Use coefficient `c_ji` +1 for
the controlled team and -1 for its opponent. All coefficients are zero for a
triple victory, where captured points do not determine the 300-point award.

Compute `K_j = sum(c_ji * P_i)`. For B versus A and C versus A, report actual
integer terminal margin difference `G`, already captured contribution
`D = K_alternative - K_A`, and remainder `G - D`. Terminal margin must reproduce
the original normalized return exactly. Preserve negative Phoenix points,
declarations and triple outcomes. These are arithmetic components of the same
realized branch outcome; the remainder is **not** a new legal counterfactual.
Never reassign captured cards, shuffle hidden hands or infer unseen cards.

Report all states, zero/nonzero D, target ties, sign and tie changes between G
and the remainder, absolute/quantile magnitudes, finishing stage and declaration
role, plus counts of distinct source rounds. Keep each lineage separate and
avoid treating decisions within a source round as independent evidence. Repeat
replay gives no extra statistical power. Do not interpret these counts as wins.

## Decision and follow-up

Only if all engineering/trace checks pass and **at least five distinct source
rounds in each lineage** have nonzero D for B-A or C-A, the omission passes a
pragmatic relevance screen for a fresh one-factor learning comparison. Report
sign/tie changes regardless; this screen is not a significance test or evidence
of effectiveness. Otherwise preserve and review the hypothesis without launching
a larger capture-input experiment.

Any subsequent fit needs its own preregistration and fresh data/evaluation.
Proposed factor: six seat-relative public captured-point inputs divided by 200
versus six zeros in an identical expanded model. A zero-initialized input
projection into the existing first hidden layer can preserve initial predictions;
a context-only scalar output would cancel in within-state action comparisons.
Match original MLP/Adam ancestry, fixed structural heads, loss, anchors, updates
and samplers; verify actual CPU/MPS initial equivalence before fitting. This
document authorizes diagnosis only, not a particular fit, larger stage or release.
