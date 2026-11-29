# Learning play under Small and Large Tichu declarations

This curriculum fixes an observed missing-data problem: controlled seats in the
older learner never declared, leaving own/partner call features permanently zero.
It trains **play after a declaration**, not the decision of whether to declare.
No application behavior or production model is replaced.

## Scenarios and legality

`--call-scenarios` rotates deterministically through seven cases: no forced call,
self Small, partner Small, self Large, partner Large, opponent Small, opponent
Large. Self means the first model-controlled seat; partner is its second teammate,
which is heuristic-controlled in one-/two-model mixed teams. In three-model teams,
all teammate seats are learned: reports describe the setup, while `callCoverage`
records the actual relative role at each neural decision. `none` means no forced
call; a declaring opponent may still choose one naturally. Concurrent natural
calls remain legal and are included in outcome counts.

- Both team orientations and production/baseline/declaring opponents are covered.
  Seven scenario slots are coprime with the four opponent schedule slots.
- Large is forced only during the initial declaration phase; the choice does not
  inspect any card, including the final eight or another player's hand.
- A Small target declines Large and declares just before its first play. The
  actual engine validates every announcement. Played seats cannot declare Small.
- Inference features contain the acting hand/public state only. Existing relative
  call inputs distinguish 100/200 and the acting seat, partners and opponents.
- Forced calls include strong and weak random hands. This broadens conditional
  experience; it is not an estimate of how often real users should declare.
- Warm examples/immutable ranking anchors include these contexts. RL uses actual
  terminal team margins including ±100/±200: only the caller finishing first
  succeeds, even if a teammate wins. Evaluation never adds gradients/replay rows.

## Measurement and reproducibility

Scenario round counts and own/partner/opponent neural-decision counts are recorded
per phase. Validation/final reports split score margin by all seven scenarios,
keeping both sides of a mirrored pair together. `callOutcomes` counts actual
calls/successes by own/opposing team and 100/200 stake. It includes extra natural
calls; it is not a per-scenario causal estimate. Overall means and best selection
remain separate for teacher and student. Confidence intervals for small groups
are uncertain; a one-pair engineering smoke is not a strength estimate.

The new run uses 1,000 warm rounds, combined replay/retention, four actors, MPS,
256 validation pairs and 1,000 final pairs per opponent/mixed-team configuration.
It shares the original wall-clock deadline, not an additional 24 hours. Its source
also includes the current local rules and teammate-caller bomb guard, unlike the
older frozen experiments. Their scores are not directly comparable benchmarks.

Frozen source/launcher/output live under `.research-private/calls-2026-11-25/`.
Use `launcher.json` for the exact source and command. Resume only that source with
`--resume`, only if stopped and no final manifest exists. Call settings, models,
optimizers, replay, anchors, pending tasks and coverage are checkpointed; mismatched
curriculum settings or warm initializers fail closed. Keep other active runs intact.

Validation includes 14 real engine rounds across both teams/all scenarios, public
feature/privacy assertions, caller-only rewards, Python schedule/report tests,
actual MPS pipeline completion and interrupted/resumed actor execution. Inspect
actual retained replay as well as counters before claiming coverage. Reproduction:

```sh
node --test tests/torch-calls.test.js
research/torch/.venv/bin/pytest research/torch -q
# From a separate frozen source; private output must not already exist:
/path/to/research/torch/.venv/bin/python research/torch/train.py \
  --profile=combined --call-scenarios --device=mps --actors=4 \
  --out=/private/output --deadline=UNIX_SECONDS --template=student-template.json
```

Limits: one teacher seed, heuristic declaration/exchange/collection, limited action
candidates, no learned out-of-turn bombs and no human training data. Whether the
new curriculum improves playing strength remains an empirical question.
