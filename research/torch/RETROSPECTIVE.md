# November 25: declining validation, behavior audit and declaration coverage

The earlier hourly checks detected declining scores and retained the best weights,
but did not adequately diagnose the failure before scaling compute. Preserving a
checkpoint is containment, not an explanation. The original run continues under
its frozen protocol: no manual weight replacement, condition/deadline change or
final-test reuse was performed.

## Read-only paired diagnostic

Captured original GPU at 57,052 RL rounds / 232,204 updates per network and enhanced
combined at 13,131 RL rounds / 56,520 updates. Each latest network was compared with
its **own** warm initializer. Original and enhanced warm decks differ. Eight frozen
networks each played 64 mirrored pairs against the frozen production heuristic:
1,024 new diagnostic rounds total, with identical decks/sides across networks.
These are fresh development diagnostics, not the sealed promotion evaluation.

| Network          | Initial round margin | Latest margin | Paired change (95% bootstrap CI) |
| ---------------- | -------------------: | ------------: | -------------------------------: |
| Original teacher |               -54.45 |       -212.97 |       -158.52 (-184.22, -133.52) |
| Original student |               -42.66 |       -225.16 |       -182.50 (-207.82, -158.35) |
| Enhanced teacher |               -52.73 |        -98.59 |          -45.86 (-71.96, -21.64) |
| Enhanced student |               -48.44 |        -46.02 |           +2.42 (-21.80, +25.86) |

The original decline is much larger than this evaluation's uncertainty. Retention
and diversified replay did not prevent the enhanced teacher's decline either.
The enhanced student's change is inconclusive; do not call it an improvement.

Measured behavior on these same games:

| Behavior                                                      | Original teacher initial → latest | Original student initial → latest |
| ------------------------------------------------------------- | --------------------------------: | --------------------------------: |
| Nonfinishing overcall when partner controls and pass is legal |       0/2,629 → 425/2,636 (16.1%) |       0/2,764 → 411/2,742 (15.0%) |
| Team finishes first                                           |                      28.1% → 6.3% |                      32.0% → 1.6% |
| Cards per non-pass play                                       |                       1.68 → 1.55 |                       1.72 → 1.58 |
| Skip an available immediate finish                            |   51/306 (16.7%) → 21/128 (16.4%) |   65/345 (18.8%) → 50/140 (35.7%) |

A partner overcall is a tactical diagnostic, not automatically an error: the
counter excludes immediate finishing and mandatory-wish cases, but some remaining
overcalls can be useful. Finish opportunities are not independent game samples.
Bomb-splitting per decision changed only 0.60%→0.67% for the original teacher;
these data do **not** justify calling bombing the sole or principal cause.
The initial networks already missed finishes, so retaining all imitation behavior
is not sufficient. Enhanced student's missed-finish count fell 67/338→3/273,
but its score did not establish a statistically reliable improvement.

## Confirmed implementation/data findings

- The original RL phase clears imitation replay and has no persistent ranking
  anchor. The student follows the changing teacher. Loss of team-control behavior
  above is observable; its exact causal share needs further ablation.
- Original update ratio is four batches of 2,048 rows per completed round, while
  that round adds at most 32 choices: **at least 256 sampled training rows per
  newly added row**, not 256 optimizer updates per row. Replay reuse is substantial.
  Reuse alone does not prove overfitting; changing this ratio needs a matched trial.
- A frozen original replay snapshot contained 65,536 rows: **0 own declarations,
  0 partner declarations, 1,033 opponent-declaration rows**. Controlled seats
  used a heuristic that never calls, including in self-play. Their six declaration
  features existed but own/partner inputs were always zero. This is a coverage
  defect, not a demonstrated explanation for the no-declaration diagnostic decline.
- 82.04% of sampled terminal targets were negative (mean -0.13946, SD 0.14621).
  These are actual team outcomes; losing games should have negative targets.
  Engine caller-only success and signed team rewards have regression coverage.
  There is no evidence here of a reversed reward sign.
- Training targets are terminal team margin/1,000, with the same terminal result
  assigned to every retained choice of a team. They do not directly label useful
  team support, control or combination preservation. Credit assignment and
  changing off-policy data are plausible contributors, not isolated proof.
- Both models learn only play/pass. Exchanges, announcements and collection are
  heuristic. Candidate enumeration is representative, not exhaustive, and no
  out-of-turn bomb policy is learned. More parameters cannot supply missing actions.

## Changes and next decisions

1. Added a deterministic declaration curriculum and separate scenario reports:
   [CALL_SCENARIOS.md](CALL_SCENARIOS.md). Own/partner Small/Large cases enter warm
   anchors and RL. Signed terminal scores include the caller's actual ±100/±200.
2. Kept the original, enhanced and CPU experiments immutable. The new calls run
   uses its own namespace/source and the original November 26 13:46:24 KST deadline.
   Its current rules/caller-support heuristic differ from older frozen sources;
   it is **not** a clean single-factor causal comparison or a deployment candidate.
3. Hourly reviews must inspect scenario coverage, separate teacher/student scores,
   caller success and best weights. Low loss, replay growth and GPU occupancy are
   not evidence of stronger play. No automatic production replacement.
4. Next causal experiments should separately vary update-to-data ratio, terminal
   credit assignment and retention on matched initializers/opponents/decks. The
   original matched short retention pilot is suggestive but one seed/32 pairs is
   insufficient. Do not tune on existing final namespaces.
5. Learn whether to declare only in a separate decision model/protocol: compare
   call/no-call outcomes on first-ten observations for Large, and legal pre-first-
   play observations for Small. Forced random calls intentionally cover weak hands
   too; they are not a recommended calling strategy.

Evidence: [aggregate diagnostic JSON](../diagnostics/retrospective-2026-11-25.json).
Read-only runner: `research/torch/diagnose.py` and `research/diagnostics/actor.mjs`.
Private snapshot manifests, hashes and per-game counters are under
`.research-private/retrospective-2026-11-25/`; no human records are involved. Run
`research/torch/.venv/bin/python research/torch/diagnose.py PRIVATE_SNAPSHOT_DIR`
only with a new prepared snapshot directory. It refuses an already opened audit.
