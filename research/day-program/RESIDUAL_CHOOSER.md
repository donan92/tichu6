# Residual omitted-action learner, registered before fresh data generation

The completed omitted-action probe shows that blanket overrides harm expected
team score, while some sampled alternatives improve it with hindsight. Preserve
the retained natural seed 202611296 / epoch 4 / threshold 10 as the parent policy.
The diagnostic probe is excluded from training and validation.

## Fresh data and public inputs

Generate TRAIN **8,192 natural + 1,024 Small + 1,024 Large mirrored round pairs**;
validation **1,024 natural + 128 Small + 128 Large pairs**. Namespaces
`day-residual-TRAIN-20261129-v1` and `day-residual-validation-20261129-v1` have
separate scenario suffixes. Both sides of each mirrored deck remain in one split.
These allocate 80/10/10 percent of game pairs, not exact loss weights or natural
human call frequencies. Keep per-scenario/category reports.

For pair p, first play floor(p / 6) mod 8 normal rounds under the parent/incumbent
policies, using real engine deals and scores. This crosses each of six caller
seats with every context. If a match ends early, sample that actual last round
from its saved preceding state instead of fabricating post-match scores. Then
sample one round, applying a single legal forced call only in the two stress
scenarios. Capture real prefix move counts and verify direct/fast parity.

Use the tested omitted-action reservoirs and branch continuations: reference,
highest parent-neural-ranked omitted card (or sole pass), and at most one uniform
distinct card. Retain harmful/no-gain examples. Existing 401 own/public features
encode pass without revealing another hand. Whole-state simulations create labels
only. Audit exact reference outcomes, hashes, all pair IDs and duplicate deals;
replay pairs 0/1/6/7/42/43 per scenario when present, covering early/later contexts.
The Python loader checks sealed audits, declared split roles, private-hand feature
boundaries on audited states, finite arrays and disjoint deal hashes/namespaces.

## Conservative residual policy and fitting

The parent chooses the initial action. Declarations, exchanges, Dog/Dragon
recipient and wishes stay with it. If there are omitted alternatives, retain at
most the parent's top-ranked card from each omitted category (or sole pass).
The residual value network may choose one only if its predicted advantage over
the parent action exceeds **20 or 40 round-margin points**. Otherwise preserve the
parent. No random proposal or complete-state hindsight selection at inference.

Train a fresh 401→256→128→64→1 tanh value model, paired MSE plus .25 absolute MSE,
AdamW .0003/.0001, gradient clip 5. Seeds **202611299/202611300**, snapshots
**1/2/4/8**, at most eight epochs. Train-only normalization, .05 scale floor,
1,024-group minibatches. Pool training groups from the declared population;
report actual category proportions. Reuse the tested fitter via an audited loader,
benchmark CPU versus MPS and cache useful tensors on MPS up to 4 GiB. Keep every
snapshot, all validation proxies and 128-row JS float64 parity per snapshot.
Proxy validation can include the sampled uniform extra card; deployment proposals
are narrower, so no proxy improvement is sufficient for promotion.

## Fixed complete development comparison

All eight snapshots at both thresholds (16 residual policies), plus unchanged
parent reference (index 16). Fresh prefix `day-residual-development-20261129-v1`,
independent scenario suffixes and common paired decks within each scenario:

- Team: 256 mirrored full-match pairs per policy.
- Mixed and duo: 128 full-match pairs each.
- Small/Large: 128 forced-call round pairs each, reported separately.

Total **17,408 full matches + 8,704 stress rounds**. Whole-pair bootstrap and
paired differences against parent, all snapshots retained. No selection from
partial results; later independent final confirmation and exact-artifact Worker
cost/behavior tests remain required. Do not change production from this study.

## Resource schedule and engineering gates

Run 16 CPU actors for data/continuations, no duplicate full actor pool. Freeze
source/model hashes. Sequential TRAIN generation/audit then validation/audit;
fit only after both succeed, with a six-hour data deadline capped by the global
training cutoff. Bound four-pair shards, 40 GiB process memory and 80 GiB disk
headroom. Keep audits/status and stop dependent work on failures. The policy
comparison catalog and orchestration must be implemented/tested before real fitting.

Before generating real TRAIN, run a distinct 8-pair-per-scenario varied-context
engineering dataset and its 12 available pair replays, then check the Python loader.
Before real fitting, run an actual-MPS synthetic/engineering fit and JS parity;
this checks compute only. Normal/forced traces, legal proposals, score contexts,
sealed-data refusals and grouped masking have tests. No new library is required.

## Implemented execution gate

`day_residual_pipeline.py` pins the parent before waiting. It requires a private
process-exit receipt binding both data manifests/audits after the actual data
session exits 0, rather than inferring success from progress files. It then runs
one fitter, all eight parity checks, and all 85 comparisons / 102 bounded actor
requests. Failures stop downstream stages. Do not create that receipt early.
The agent must verify session 68337, then write `residual-data/exit-receipt.json`
with `exitCode: 0` and `outputs[train|validation][manifest.json|audit.json]` SHA256s.

Synthetic orchestration tests cover the complete catalog, exact pair totals,
parent identity, receipt changes, failed fitting and exclusive output paths.
Common development analysis validates either the original curriculum catalog or
the residual catalog; reanalysis reproduced all previous curriculum results
exactly apart from the expected analysis-source hash. Residual analysis CLI:
`curriculum-analysis.mjs <output> <runtime> <new-summary.json> residual`.

A distinct engineering-data actual-MPS fit passed 128-row JavaScript parity
(maximum absolute error 7.82e-14), and its residual policy reproduced 20 mirrored
round outcomes/actions across direct and actor execution in all five scenarios.
This tiny engineering fit has no model-quality significance. Unit tests separately
force both pass/card overrides, verify engine legality and invariance to hidden
hand contents, and preserve declaration-disabled behavior.
