# Stronger-parent data and GPU fit; full comparison pending

**Follow-up:** the full comparison subsequently completed and rejected every
student; see `PARENT_RESULTS.md`. The fit-stage findings below are preserved.

The actual data supervisor (session 1594) exited 0 after both datasets and audits
completed. Only then was its hash-bound exit receipt written for the waiting
learner. The learner has completed MPS fitting and all six numerical parity
checks and is now evaluating every registered policy. Neither prediction loss
nor partial match rankings are a selection result. Production remains unchanged.

## Sealed data

| Split      | Target rounds | Choice groups | Action rows | Replayed target rounds |
| ---------- | ------------: | ------------: | ----------: | ---------------------: |
| TRAIN      |        32,768 |       179,755 |     636,472 |                      4 |
| Validation |         4,096 |        22,534 |      79,806 |                      4 |

`parent-data-results.json` preserves manifest hashes, complete aggregate counts
and sampled-choice coverage. All shards are checksummed; replay checks use the
sealed stronger parent. TRAIN generation took 2,552.09 seconds and validation
331.21 seconds, including real earlier-round prefixes and counterfactual branches:
88,522,092 / 11,070,473 transitions. Peak generator RSS was 1.87 / 1.86 GiB with
16 actors. This is synthetic outcome data, not newly collected human records.

All four policy mixtures and actual round contexts 1–8 are represented. Natural
Large-call choices remain scarce: own/teammate/opponent counts are **6/15/21** in
TRAIN and **3/4/5** in validation. Corresponding Small counts are 370/868/1,162 and
34/111/139. Roles can overlap. These counts do not establish robust declaration
coverage, independent sample sizes or coverage of all legal hands. Keep the
separate registered call-stress comparisons and earlier negative curriculum
findings visible; do not infer Large-call strength from overall validation loss.

## Actual GPU fit

Both seeds use the unchanged 401→256→128→64→1 architecture, four epochs and
registered snapshots 1/2/4. Prepared tensors occupy **1.21 GiB**, cached on MPS;
peak reported MPS allocation is **1.24 GiB**, peak process RSS **6.09 GiB**.
Eight training epochs together took **2.84 seconds**, excluding loading,
validation, export and parity. The local batch benchmark measured 710,756 groups/s
on MPS versus 244,717 on CPU, about **2.90×** for that kernel. Generation and actual
match validation dominate elapsed time. Filling additional RAM or repeating
epochs only to keep the GPU occupied would not establish better learning.

|      Seed | Epoch | Train loss | Validation loss | Sampled proxy @10 | Sampled proxy @20 |
| --------: | ----: | ---------: | --------------: | ----------------: | ----------------: |
| 202611301 |     1 |   0.095694 |        0.095755 |             0.635 |             0.403 |
| 202611301 |     2 |   0.094288 |        0.095574 |             0.616 |             0.400 |
| 202611301 |     4 |   0.093489 |        0.095491 |             0.734 |             0.516 |
| 202611302 |     1 |   0.095788 |        0.095776 |             0.652 |             0.487 |
| 202611302 |     2 |   0.094244 |        0.095570 |             0.573 |             0.436 |
| 202611302 |     4 |   0.093436 |        0.095449 |             0.460 |             0.525 |

The proxy is sampled-choice round-margin improvement against each recorded
original action, under the fixed continuation. It is not full-match points,
win rate or the effect of repeatedly replacing the parent's decisions. Validation
loss improves modestly through four epochs, but proxy gains are small and not
monotonic. Six snapshots each pass 128-row Python/JavaScript parity (maximum
error below 1e-9); this proves numerical agreement, not playing strength.
`parent-fit-results.json` retains every epoch, benchmark and parity result.

## Next decision

Complete all **65 comparison cells**: twelve students/thresholds plus the unchanged
parent, across full-team, one-bot, two-bot and Small/Large stress scenarios.
The fixed total is **13,312 full matches + 6,656 stress rounds**. Analyze paired
changes only after the actual comparison process exits successfully, retaining
negative findings. Independent final confirmation, exact shipping-artifact
application/DO tests and the end-of-day production release remain due.
