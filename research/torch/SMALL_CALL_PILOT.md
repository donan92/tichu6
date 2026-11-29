# Small Tichu decision pilot on pinned current-main play

Status: **Protocol; actual execution remains gated below.**
Independent protocol review, a committed registration, and independent concrete
runtime/synthetic verification must precede the one actual invocation.

## Question and source family

Can an outcome-trained policy make one Small Tichu decision immediately after
exchange that improves expected own-team round points over always declining?
This adds the missing declaration action; it does not retry a closed play-value,
memory-predictor or exact-endgame experiment. Prior forced-call curricula learned
play after declarations, not whether to declare.

Pin current main `a187b82269db36d4d833b83891cceb740fd55ccc`, including the complete
engine dependency closure: `src/game.js`, `src/messages.js`, `src/bot-structure.js`.
The engine SHA-256 is
`7b303dfbdce45a56283b8ff74a880958f81ee6b84b4575c6ecf0ae5c5d588687`.
Main reports `structure-gentle-v1`, always declines Large, and has no Small
declaration policy. Its caller/bomb and Dog/Dragon behavior differs from the old
frozen research engine. Never splice in caller-support-v2, uncommitted local
declarations-v3, or a policy derived from opened earlier evaluations.

This is a pinned-source simulation, not live Worker or human performance.
Recorded main deployment is v0.8.42; read-only live HTTP verification returned
403 in this environment. A source review cannot attest current Worker bytes.

## Fixed population and decisions

Use namespace `six-t-small-call-2026-11-27-v1` and disjoint split identifiers
`train`, `validation` and `test` (shown as TRAIN/VALIDATION/TEST below).
Each indexed physical deck uses a deterministic SHA-256
counter stream over namespace/split/index and Fisher–Yates with rejection sampling.
Freeze the exact byte encoding and test vector in the reviewed implementation.

| Split      | Physical deals | Role-labelled rows | Complete branch rounds |
| ---------- | -------------: | -----------------: | ---------------------: |
| TRAIN      |          4,096 |              8,192 |                 12,288 |
| VALIDATION |          1,024 |              2,048 |                  3,072 |
| TEST       |          2,048 |              4,096 |                  6,144 |
| Total      |          7,168 |             14,336 |                 21,504 |

For deal index i, designate even seat `2 * (i % 3)` and its next odd seat. Both
roles use the same physical deal and completed exchanges, but are separate call
worlds. Decline all Large declarations and complete native exchanges in seat
order. Before anyone plays, seal each designated seat's observation, then branch:

- Control: all six seats use native play and never declare.
- A: only the designated even seat declares Small, then everyone plays native.
- B: only the designated odd seat declares Small, then everyone plays native.

Rotate all six permutations of branch execution order by `i % 6`. Reuse the
single no-call control for both role contrasts; do not count it twice as a game.
Use real engine actions, collection, caller-only ±100 scoring, triple victory and
corrected fifth/sixth scoring. All other native decisions stay unchanged. Start
each round at scores zero. There are no timeouts, human delays, other calls,
concurrent teammate declarations, Large decisions or full matches in this pilot.

Each target is the actual own-team terminal score in that role's call branch
minus the same team's control score. It includes any call-induced change in
card outcomes. Do not substitute first-place probability, signed margin, a
heuristic label or a nominal ±100 outcome for this paired target.

## Observation boundary

The inference API receives a strict serializable object with only own current
18 card faces and the opening leader's position relative to the acting seat.
Normal faces use rank and suit, specials use their type, never physical IDs.
The 62 fixed inputs are 52 ordinary face multiplicities divided by two, four
special indicators (Dog, Mahjong, Phoenix, Dragon), and six relative-leader
one-hot values. Ordinary faces are suit-major, then ranks 2 through Ace.

Seed, split/index, absolute seat/team, other hands, private exchanges, future
actions and outcomes are not inputs. Own sent/received-card knowledge is also
intentionally omitted: this is a coarser policy than all legally available
information. A failure cannot establish that declaration learning is impossible.
The authoritative simulator may know all cards to produce outcomes, but must
not pass its state to the predictor. Poison forbidden getters and verify identical
allowed observations produce identical features irrespective of hidden state.

## One fixed fit and validation selector

Use locked existing NumPy/PyTorch in the research environment, recording versions
and hashes. No dependency upgrade or architecture search is part of the pilot.
Fit two independent seeds, 20261127 and 20261128, on the same TRAIN rows:

- MLP `62 → 128 → 64 → 1`, ReLU between linear layers, default PyTorch linear
  initialization; average the two outputs for the candidate policy.
- TRAIN-only population mean/std normalization; replace zero std with one.
  Regress paired target divided by 100 with mean squared error.
- AdamW, learning rate 0.001, weight decay 0.01, default betas/epsilon;
  batch 512, exactly 64 epochs, one deterministic seeded shuffle per epoch.
  No augmentation, class weighting, replay prioritization, clipping, imitation,
  warm start, tactical penalties or hidden-state teacher input.
- MPS fit, CPU checkpoint inference for portable exact policy artifacts. Save
  immutable weights, optimizer/RNG and progress at initialization and epochs
  4, 8, 16, 32, 64. The 64-epoch cap is not extended for a promising curve.
- At these five trained checkpoints report TRAIN/VALIDATION MSE, calling fraction,
  prediction quantiles and actual VALIDATION policy point gain. Select one common
  epoch for both seeds by the lowest ensemble VALIDATION MSE; exact ties select
  the earlier epoch. Policy gain is diagnostic, not a second selector.

Fit a fixed linear ridge benchmark on the same normalized TRAIN inputs/targets,
using `(X'X + diag(0,1,…,1))` with an unpenalized intercept and float64 solve.
The train-mean constant and always-decline choices are descriptive baselines.
Do not choose a favorable seed, threshold, ridge penalty or model on TEST.

All policies call iff their predicted score gain is strictly positive; zero or
nonfinite predictions decline and must be counted/reported. Unexpected inference
failure is a technical failure, not silently removed from the study. Freeze the
selected ensemble, ridge, normalization and full source manifest before TEST.

## Sealed final evaluation and gates

Generate TEST only after the selection manifest is sealed. For each TEST deal,
prepare the common exchange state and write/flush all model decisions from its
allowed observations **before** executing its three outcome branches. The model
process must not read TEST targets or authoritative state. There is one fixed
TEST pass; its result cannot change any policy or rescue a failed study.

For each policy and role the realized gain is its sealed binary call decision
times that role's paired target. The primary sample is the mean of the two role
gains within each physical deal, including all declines. The primary neural
screen passes iff mean gain is at least +1 own-team point per registered round
and its 95% bootstrap lower bound is strictly positive. Integrity completion is
a separate mandatory condition.

Use NumPy Generator(PCG64(917)), 10,000 resamples of 2,048 complete physical deals,
int64 indices and linear quantiles. All contrasts use the same bootstrap index
matrix; never resample individual role rows or the shared control separately.
Report neural versus decline, ridge versus decline and paired neural-minus-ridge.
Neural incremental benefit is established only if the latter lower bound exceeds
zero. This is a separate conclusion: a positive neural-versus-decline screen alone
does not justify its complexity over ridge. Ridge is not a replacement primary
winner if the registered neural screen fails. Neither result authorizes deployment.

Report both roles/seats, calls/successes/failures, unconditional and call-conditional
gain, score/card-point decomposition, prediction distribution and all technical
fallback counts. Subgroups and conditional rates cannot substitute for the gate.
A pass warrants only a separately reviewed experiment covering concurrent calls,
mixed policies and complete matches. A failed fixed screen closes this pilot:
no extra data/epochs, threshold change, different opponent or favorable subgroup.

## Resource, provenance and verification bounds

Use at most eight CPU actors. Each branch is capped at 2,000 accepted actions.
The combined artifact cap is 16 GiB: reserve 12 GiB for source generation,
2 GiB for checkpoints/fitting and 2 GiB for independent verification/control
artifacts, with no borrowing between those pools. Producers reserve at most
1 MiB per deal before parallel writes, and reject an oversized artifact before
publishing it. Keep all source traces and per-deal outcome receipts.
Generation across TRAIN/VALIDATION/TEST has a single cumulative 3-hour wall-time
budget; fitting at most 30 minutes; independent audit at most 90 minutes. All
stages also stop by November 29, 2026 16:47 KST, epoch 1795938420. A source error,
exceeded cap or incomplete required audit makes the study incomplete; no replacement
deals, smaller successful prefix or post-hoc cap extension. No paid services.

Independently review exact implementation and meaningful synthetic fixtures
before actual data: initial 18 visibility; non-turn Small legality; no double
declaration; both role signs and shared control; current-main recipient semantics;
declaration/triple/fifth/sixth scoring; rejected-action nonmutation; source/feature
privacy; deterministic split/shuffle; checkpoint retention and fitting resume;
holdout access/decision sealing; cap/failure behavior and durable audit receipts.
Synthetic full rounds use bounded manual decks outside every enrolled namespace.

Independently verify all generated decks/prefixes/accepted traces and final labels
once from stored evidence, including exactly the registered number of deals.
This permits at most 7,168 common-prefix replays and 21,504 branch replays;
reusing a prefix/control does not create additional independent samples.
Verify feature construction and all TEST decisions independently from the sealed
models without fitting. Persist each verification receipt before moving on.
Audit statistics from the sealed results, not a producer's summary. Preserve
original failure records. No old study source game, model or trace is rerun.

Research artifacts stay private/ignored; public docs record sources, decisions,
counts, checks and limitations. No application source, release version, live room,
consent setting, model deployment or unrelated WIP is changed by this pilot.
