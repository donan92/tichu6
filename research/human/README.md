# Human-record adaptation — November 25

The requested recent human game was initially unavailable: authenticated export
returned zero completed rounds at21:14 KST. A bounded read-only capture then caught
one newly completed round at21:35:45 KST, before subsequent traffic could evict it.
It contained94 decisions:92 human decisions across all six seats and2 automatic
moves. This is one retained, truncated round, not every round of the user's match.
Raw files/credentials/models remain in ignored, owner-only `.research-private/`.

## Retention defect

The80KiB archive could drop its only completed round as soon as one action in the
next round arrived. Reproduced locally with126 accepted synthetic moves:87 retained
records at completion, then zero exportable rounds after the next first action.
This establishes the eviction mechanism; we cannot prove which past production
rounds were deleted because the export does not provide that audit history.

The local fix shares the same fixed byte budget between completed and pending
records, keeping a completed export while a new round proceeds. It preserves
storage schema, consent, seven-day expiry and authorization. Records can still
be truncated under memory pressure; this is not a full long-term replay store.
Unit reconstruction and a real local Worker153-move test passed, including the
next deal retaining the previous outcome. **This server fix is not deployed.**
No production rollback, room-state edit, or new paid service was performed.

## Input contract and safeguards

`prepare.mjs` uses the existing validated, deterministic match-group split and
reads only its training partition into examples. All rounds of a match remain in
one partition. Bot/takeover moves are excluded. The captured match happened to be
in training; there are no independent human validation/test matches yet.

Records omit the current pile and complete public history. We cannot infer these
from a truncated sequence. Instead, this separate candidate disconnects those63
input columns (history126–187, pile195): first-layer weights start at zero, their
gradients are masked, and they remain zero after every update. The original221-
column network format is retained, but the candidate uses only158 observed inputs.
Missing information is not represented as a real empty pile/history. Tests verify
that arbitrary changes to those unavailable columns cannot change predictions.

Each example uses only that actor's hand and the recorded public board. Other
players' private hands are never pooled. Legality is checked with the shared
engine. A legal recorded move absent from representative candidates is included
in the training choice set; this does not expand the runtime candidate generator.

From92 human decisions:

- 41 choices trained; all passed legality checks, one needed a recorded candidate.
- 39 forced choices excluded because only one legal option was available.
- 11 decisions outside the supported play/pass stage excluded.
- 1 out-of-turn play excluded; the current model does not learn interrupting bombs.
- All41 examples are from truncated records. No own/partner Small/Large declaration
  examples occurred in this round; the separate synthetic declaration run continues.

## Bounded learning and audit

Initialization is the immutable student from the declaration experiment's1,000-
round warm-up. The original remains untouched. We create a projected prior and
candidate with identical disconnected columns, then perform3 passes over41
examples (18 optimizer steps), Adam1e-5, gradient clipping1. Synthetic64,000-row
anchor distillation with weight10 limits drift. A tiny correlated sample is not
an expert strategy label; all moves are imitated without assuming they are optimal.

Training-set action agreement changed21/41→23/41 (51.2%→56.1%). This measures fit
to seen actions, **not** generalization. Model parameters actually changed; the
squared parameter difference is0.00051363 and missing columns remained zero.

A fresh synthetic diagnostic compared the original, projected prior, and adapted
candidate on the same decks/sides,128 mirrored pairs per condition:1,536 rounds.
No human held-out data or previously sealed experiment decks were used.

| Condition              | Projected prior | Human-adapted | Paired change,95% CI |
| ---------------------- | --------------: | ------------: | -------------------: |
| No forced declaration  |          -63.28 |        -62.62 | +0.66 (-11.99,13.09) |
| Declaration curriculum |          -88.09 |        -88.98 | -0.90 (-19.11,17.54) |

Neither change establishes stronger play. The original full-feature initializer
scored-53.05/-84.77 respectively; disabling missing inputs has a cost. The candidate
is retained for research and is **not deployed or substituted into the four live
experiments**. More independent matches and richer recorded public context are
needed before any claim of human-team strength or promotion.

## Reproduction and artifacts

```sh
node research/human/prepare.mjs PRIVATE_EXPORT PRIVATE_EXAMPLES
research/torch/.venv/bin/python research/torch/human.py \
  --examples=PRIVATE_EXAMPLES --initial=IMMUTABLE_INITIAL_JSON --out=NEW_PRIVATE_MODEL
research/torch/.venv/bin/python research/torch/evaluate_human.py NEW_PRIVATE_MODEL --pairs=128
```

The converter and trainer refuse overwrites and empty/incompatible datasets. The
read-only evaluator refuses an opened evaluation. Initial weights/anchors and
candidate files are checksummed. Do not tune on its diagnostic decks or promote
from training agreement. Synthetic engineering runs must pass`--synthetic-smoke`.

Private evidence: `.research-private/human-live-capture-2026-11-25/` contains
`captured.json`, `examples.json`, capture status and`model/training-report.json`,
`evaluation-manifest.json`, `evaluation-report.json`. Capture PID96495 exited after
success. No new continuous collector remains. Earlier zero export is in
`.research-private/human-2026-11-25T12-14-13-802Z/`. These are not public artifacts.
