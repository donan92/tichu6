# Neural action-value pilot: correct implementation, early overfitting

The complete pipeline exited 0: 4,096 TRAIN / 1,024 separate validation games;
22,512 / 5,665 choice contexts; 80,100 / 20,137 counterfactual action branches.
Both splits passed exact replay and hash audits; the learner also independently
checked own/remaining card counts and seat-relative public context on audit rows.

Two 401→256→128→64→1 networks trained on actual Apple MPS. Prepared tensors stayed
on MPS (181.3 MB), avoiding repeated host copies; peak process RSS was 1.37 GB.
The 128 training epochs totaled 5.58 seconds **excluding loading, evaluation and
export**, whereas data generation took 756.5 seconds. Dataset generation, not GPU
compute, is the end-to-end bottleneck. Do not equate allocated RAM with learning.

| Seed / snapshot      | Held-out loss | Four-option advantage at threshold 0 |
| -------------------- | ------------: | -----------------------------------: |
| 202611293 / epoch 8  |        0.0928 |                         −0.84 points |
| 202611293 / epoch 64 |        0.1498 |                         −6.05 points |
| 202611294 / epoch 8  |        0.0928 |                         +0.95 points |
| 202611294 / epoch 64 |        0.1464 |                         −5.88 points |

Training loss continued downward while validation worsened. Early evidence is
small and seed-sensitive; late snapshots are excluded. Lower training error is
not better play. `NEURAL_DEVELOPMENT.md` fixes a full-match comparison of both
epoch-8 models against the incumbent **and the compact data-reference policy**.
The reference's own advantage must not be credited to the neural model.

All eight exports matched a separate float64 PyTorch forward pass on 128 fixtures
each within 1e-9 points. Local CPU inference on 22 sampled decisions: mean 3.07 ms,
p95 12.35 ms, max 22.86 ms, accepted by the engine. These small local timings are
not Worker latency or proof of strength. Detailed aggregates: `neural-pilot-results.json`.

Profiled four later-round game groups: 7.37 of approximately 10.30 seconds in
`structuredClone`, mostly accumulated past trick archives. A research-only wrapper
retains current-trick deduplication, current logs, public captured cards, scores
and all game state, but omits completed presentation archives from cloning.
Every transition except omitted archives, complete-match traces and 16-game
counterfactual features/actions/outcomes matched. Alternating full/pruned timing
repeats measured **2.31× speedup**, recorded in `archive-benchmark.json`.
Production history and authoritative engine code are unchanged.

Next hypothesis is more independent game groups and earlier snapshots, holding
the model/features/objective fixed; `NEURAL_SCALE.md` registers that extension.
Do not repeat the small dataset for longer, use final outcomes for tuning, or
promote a model because training/export checks passed.
