# Old structured model: application gate failed

Evaluation completed November 29, 2026. Frozen implementation and protocol:
`f6ef7c1`. No errors, missing pairs or source changes; 2,048 full matches,
17,516 rounds and 2,956,173 accepted actions in 278.892 seconds.

| Candidate composition         | Wins / games | Win rate (95% interval) | Mean final margin (95% interval) |
| ----------------------------- | -----------: | ----------------------: | -------------------------------: |
| Three candidates              |  462 / 1,024 | 45.12% [42.58%, 47.66%] |          −60.21 [−80.60, −39.81] |
| One candidate, two incumbents |  475 / 1,024 | 46.39% [44.43%, 48.34%] |          −39.28 [−53.09, −25.62] |

The comparator is current main's complete heuristic with Large and Small calls,
not the never-call fallback used in the old narrow research TEST. Intervals
resample the 512 complete mirrored pairs per scenario. The registration required
a team lower win-rate bound above 50%, plus mixed-team mean at least 50% and lower
bound at least 45%. Both scenarios failed. **Do not activate this model.**

The neural policy made 3,790 declarations in the team scenario, with 1,742
successes and −30,600 total declaration-point adjustment. Mixed teams made 1,458
neural calls, 646 successful, with −16,600 adjustment. This is diagnostic evidence
of costly overcalling in application; declaration adjustment alone does not
explain the entire match-margin difference.

## Retrospective and correction

Numerical portability is not the problem detected by our checks: all 182
features and original CPU-float64 outputs matched on 96 new synthetic fixtures,
and inference used only known own cards/seat. That does not prove universal
numerical equivalence, but no mismatch was found.

The original result was conditional on a different continuation/comparator:
single Small caller, others declining, native simulation and own-team terminal
round points. Application includes the actual JavaScript caller-aware exchange
and play, heuristic later calls and a 1,000-point match objective. These are
plausible distribution/objective shifts; this experiment does not isolate their
individual causal effects. The old +2.93 round-point result was not evidence of
superiority over this deployed-policy family.

The corrective study is separately registered in
`../declaration-current-engine/PLAN.md`. It generates entirely new TRAIN and
VALIDATION hands in the actual JavaScript engine, comparing immediate Small to
the incumbent continuation (including later Small), with paired team-margin
targets. It does not read these final deals, tune this artifact or change this
failed gate. The final result below remains immutable evidence, not a new
training population. Human-team performance remains unverified.

Machine-readable aggregate: `result.json`; private trajectories remain ignored.
