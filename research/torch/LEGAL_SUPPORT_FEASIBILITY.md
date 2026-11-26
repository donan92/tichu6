# Observer-only hidden-world support feasibility

Preregistered November 27, 2026, before fresh source collection or proposal draws.
This bounded engineering diagnostic follows the failed composition screen. It
does not extend a closed learner, fit a model, or measure playing strength.

## Question and interpretation

Can a complete at-time observer record support several legal alternative hidden
worlds within a modest fixed budget? This is groundwork for the user's suggested
team/opponent combination inference. An ordinary pass is strategic evidence, not
proof that a combination is absent. Forced declaration scenarios are interventions,
not evidence of strong hands. No strategy advice becomes a legality constraint.

Independent rejection sampling yields the specified proposal **q conditioned on
legal/public consistency**, not an opponent-policy posterior and not a uniform
distribution over compatible current hands. Passing feasibility only permits
designing a later experiment. No conditional action-gap rollout, learned belief,
policy change, strength claim or deployment is authorized by this screen.

## Fixed source cases

Use the independently audited capture-input pilot's original complete 223-feature
initializers, lineages **84211** and **52793**, and frozen corrected-scoring engine
SHA-256 `47789f76bb488a6c0a25ef9ffeff8d381cc62ac6db0581b065f7a3b2ab4561b9`.
Keep all prior data, weights, outcomes and gates unchanged.

Full collection uses seven rounds per lineage, numeric seeds `modelSeed + i`,
`i=0..6`, namespace `six-t-legal-support-full-2026-11-27-v1:<modelSeed>`.
The unchanged source generator determines side, opponents and seven declaration
scenarios. Retain exactly one eligible controlled-team play decision using its
original outcome-independent reservoir with `maxSamples=1`. If a fixed round has
no eligible decision, retain the missing case and fail the screen; no replacement.

For every round run the observer-annotated source and the unchanged original
sampler separately. Require identical action trace, moves, eligible count,
reservoir state/history/index and original float32 feature rows. Full accounting
is **14 cases / 28 complete source executions**, plus separately counted sampled
prefix replays. These source runs finish only to preserve the original reservoir
contract; their future events and terminal returns never enter a capsule or
proposal. There are **zero counterfactual terminal rollouts and zero gradients**.

## Observer boundary

Start one collector for each seat before the first Large decision. An immutable
capsule at the selected decision contains an explicit public-state allowlist and
the full chronological prefix, its own first ten, its own original eighteen only
after revealed, current hand and four own exchange edges. Remember one's own
meaningful nominal Dog/Dragon target and Mahjong wish. For others use only public
effective outcomes, never raw private targets. Played-card order comes from
public sorted top; reconstruct the pile from observed plays/collections.

Exclude source seeds/namespaces/recoverable identifiers, hidden hands (including
teammates), others' first ten, unseen exchanges, actual hidden captured-card
ownership, original-state objects, future snapshots and retrospective private
history. Player names are unnecessary. The source oracle stays in the coordinator;
a separate sampling process receives only the serialized capsule and an independent
random stream. The driver retains case ordinals solely for joining results and
separating RNG streams; the pure sampler receives neither ordinal nor source ID.
No ordinal-to-source-deal lookup is permitted. Poisoned unavailable truth/future
must not change the capsule or proposals. Original and reconstructed at-time focal legal options, 223/229 float32
rows and frozen Q scores must match exactly for every accepted world.

## Exact proposal

Use a fresh 256-bit sampler seed independent of source deals. Each case ordinal
and attempt ordinal has a distinct SHA-256 counter word stream. Unbiased bounded
integers reject uint32 values at or above `floor(2^32 / b) * b` before `% b`.
Count raw RNG draws/rejections separately; world budgets count world proposals.
Canonical ID order is ASCII/UTF-16, never locale order.

1. Pin the focal current hand and known focal sent cards still held by recipients.
   Remove all publicly played cards, validating their known ownership. Uniformly
   shuffle the remaining unknown current cards and fill residual capacities in
   seat order. Unordered allocation mass is `prod(k_i!) / N!`. Add each seat's
   played cards back to obtain its post-exchange eighteen and verify the partition.
2. Pin all four own exchange edges. For recipients in seat order, reserve all
   pinned incoming IDs first; choose each other incoming edge uniformly without
   replacement in ascending sender order. Reverse the simultaneous transfers and
   require the observed focal dealt18. Unknown exchange mass is
   `1 / (17^2 * (18*17)^3)`. Do not impose heuristic exchange preferences.
3. Pin own first10 membership; uniformly draw a ten-subset from each other
   reconstructed original eighteen, mass `C(18,10)^-5`. Sort the selected ten and
   remaining eight separately to build canonical seat-contiguous deal blocks.
   Test that within-block order preserves normalized first-ten membership,
   observations and subsequent behavior; raw stored first-ID order may differ.
4. In chronological order, pin remembered own meaningful targets. For nonfocal
   Dog choose either partner uniformly; for nonfocal Dragon collection choose
   any of three opponents uniformly, even if a prior public dragonTarget marker
   differs. Their mass is `2^-d * 3^-g`. Public transitions reject incompatible
   choices. Zero-point Dragon collection need not identify its recipient.
5. Omit irrelevant targets. Preserve effective public Phoenix assignment. Use
   the observed Mahjong wish; an unobserved immediately-satisfied wish may be
   canonical null only after a test proves identical future engine state.

Replay the entire prefix with frozen `act`; reject illegal or publicly inconsistent
worlds without repair, privileged fallback or arbitrary first witness. Compare
every public transition and own visible memory, then final proposed current hands.
Preserve all latent exchange identities because later native bot decisions read
received-card memory. Record exact symbolic mass factors/denominator and label
floating log mass approximate. Different exchange witnesses remain different worlds.

## Fixed budgets and separate gates

For each of the 14 fixed full cases, attempt at most **512 world proposals**, stop
at **16 accepted worlds**. Cap the complete invocation at **20 minutes**, also
bounded by November 29 16:47 KST, epoch **1795938420**. Check inside replay and RNG
loops and before every dispatch. Do not replace hard cases, raise caps or retry
until acceptance. Save failures and partial counts.

The full screen requires all three separately reported conditions:

- Integrity: complete fixed sources, exact parity, observer noninterference,
  replay validation, option/row/Q equality and unchanged artifacts/models.
- Throughput: every fixed case reaches 16 accepted worlds within its 512 budget
  and the invocation/global deadlines.
- Diversity: every case has at least two distinct **current card-face allocations**.

Also count unique physical allocations and complete latent worlds; report
seat-card ownership variation. Sixteen identical draws mean observed low diversity,
not proven unique support. Accepted draws from one information set are clustered,
never independent games. No efficacy confidence interval is estimated here.

## Engineering smoke, audit and artifacts

First run synthetic enumerable tests for proposal mass, allocation/exchange
inversion, hidden-target ambiguity, known-wish equivalence, independent randomness,
full-prefix privacy, bounded failures and source/transport contracts. Independent
code review precedes actual source generation.

A separate engineering smoke uses one round per lineage with numeric seed equal
to modelSeed and namespace `six-t-legal-support-smoke-2026-11-27-v1:<modelSeed>`:
two cases, **four source executions**, at most **32 proposals per case**, stopping
at **four accepts**, with the same twenty-minute/global cap. Smoke must demonstrate
correct collection, source parity and audited sampling mechanics. Synthetic tests
cover rejection paths; any observed real rejections must be valid, but zero real
rejections or zero accepts alone is not an engineering failure. Exceptions such as
timeout, malformed input, type errors or row/Q mismatch abort the run rather than
counting as legal-world rejections. Acceptance rate is not a tuning signal or a
full feasibility pass.
Independently audit smoke before full dispatch. Do not silently retry failed
engineering attempts; record any justified repair and preserve failed artifacts.

Freeze this committed protocol, source/adapter/model hashes, exact source IDs and
independent RNG seed before dispatch. Bind selected capsules and references as
they are collected. Exclusively create private output directories; fsync complete
source/case groups and bind completion to journal/report hashes. Count actual
source executions, proposals, replay steps, rejection reasons, RNG draws and time.
Independently audit full results before choosing a separately registered next step.
Production remains unchanged; the two-hour reports and three-day deadline remain.
