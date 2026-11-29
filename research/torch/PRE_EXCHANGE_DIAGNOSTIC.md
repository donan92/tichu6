# Pre-exchange declaration and conditional-world diagnostic

Status: **Prospective protocol draft; no actual data or execution yet.**
Independent protocol review, committed registration, and independent reviews of
exact source, sampler, coordinator, statistics and auditor must precede one actual
invocation. This diagnostic contains no model fit or model inference.

## Question, source and relation to completed studies

Does one Small Tichu declaration before exchange change actual own-team points
versus declaring after exchange, and how variable are those paired outcomes across
independent hidden-deck completions of the same legitimate own-hand context?

Use only pinned main `a187b82269db36d4d833b83891cceb740fd55ccc`. Its engine
`src/game.js` SHA-256 is
`7b303dfbdce45a56283b8ff74a880958f81ee6b84b4575c6ecf0ae5c5d588687`;
freeze `src/messages.js`, `src/bot-structure.js` and the module configuration too.
This deliberate pinned-source baseline is not an attestation of live Worker bytes.
Do not splice in local declarations-v3, old caller-support-v2 or a learned policy.

The pinned engine permits Small in the exchange phase. Native `exchangeCards`
prioritizes declared recipients and sends them higher-support-value unprotected
cards; otherwise its ordering favors singleton/low-support cards. A declaration
before exchange can therefore change card ownership. It can still lose points.
The completed Small pilot declared only after all exchanges and excluded this
causal path. Its failed gate remains final: no old worlds, labels, weights, TEST
cases, threshold, sample count or checkpoints enter this diagnostic.

This is a separate timing/conditional-sampling question, not a rescue of the closed
late-call learner. No fit follows automatically, including after a positive result.
The closed endgame, memory and other studies remain unchanged.

## Fixed population and exact conditional distribution

Use fresh namespace `six-t-pre-exchange-2026-11-27-v1`. All stream parts below are
UTF-8 strings joined by one NUL byte, followed by a decimal block counter starting
at zero. Each SHA-256 digest supplies eight uint32 big-endian words. Unbiased
Fisher–Yates rejects words at or above `floor(2^32 / bound) * bound` before modulo.
Freeze byte encoding, canonical card order and independent test vectors before
actual sampling. No ambient RNG or old source seed may enter the sampler.

Sample exactly **128 contexts**, indexed 0 through 127. The focal seat is
`contextIndex % 6`, giving 64 A and 64 B contexts. Shuffle the canonical physical
108-card deck using stream parts `[namespace, "context", contextIndex]` and retain
the first 18 physical cards as the focal original set, with the first ten as its
remembered first-ten membership. The observable context contains only the own
18 IDs and first-ten membership, each canonically sorted by ASCII ID, plus the
focal seat. Original within-batch deal order is not observed or exposed.
Context draws are sampling operations,
not additional engine source games or independent outcomes.

Seal all 128 context records and their hash-bound manifest durably **before any
outcome branch begins**. Do not select, discard, replace or rank contexts using
old outcomes, heuristic strength, model scores or their later results.

Each context receives exactly **32 completions**, indexed 0 through 31. Remove
its 18 physical cards from canonical deck order, then uniformly shuffle the
remaining 90 with stream parts
`[namespace, "world", contextIndex, worldIndex]`. Construct the focal
18-card block by concatenating its ASCII-sorted first ten with its ASCII-sorted
remaining eight; fill the five other blocks
in ascending seat order from the shuffled 90. Every completed deck has all 108
unique physical IDs and unchanged faces.

These are independent conditional draws with replacement; never deduplicate or
replace a repeated draw. The two fixed replication halves are completions 0–15
and 16–31. No outcome can change halves, stream IDs or sample sizes.

The conditioning is the focal player's **known physical 18 and own first ten**,
before any exchange, with every native Large decision fixed to decline. Native
Large declines are deterministic and card-independent, so they provide no extra
information about the remaining cards. The canonical within-first-ten and within-
last-eight ordering is an inert serialization choice: the engine sorts hands
before exchange, preserves first-ten membership, and these fixed native actions
do not depend on the original within-batch order. Synthetic permutation checks
must establish equality of normalized first-ten membership, all post-grand
decision-relevant fields, subsequent native actions and outcomes before actual data.
Uniformly filling the remaining 90 then has the exact conditional distribution
for these states/actions/outcomes after canonicalizing that inert ordering. In contrast,
conditioning on a post-exchange hand would require accounting for the hidden
exchange policy; legality alone would not establish that posterior.

Physical-copy IDs are part of the legitimate own-hand conditioning because native
ties and received-card memory may depend on them. This is not yet a face-count-only
policy result. A future face-conditional sampler would also need the correct
physical-copy mixture; arbitrarily fixing a copy does not provide that mixture.
Other players' cards, completion seeds, future transfers, future opening leader and
outcomes must not enter the sampler's observer input. Only the authoritative
simulator may use a completed hidden world to produce the outcomes.

## Three paths per completion

Start a fresh round at scores zero using the completed physical deck. Apply exactly
six Large declines in seat order, once, as a stored common prefix. Assert that the
resulting phase is exchange, all calls are zero, every exchange is unset, nobody
has played and every hand has 18 cards. Clone this state for three paths:

- `decline`: six native exchanges in seat order, then unchanged native play.
- `pre`: focal Small as the first branch action, before any exchange; six native
  exchanges in seat order; then unchanged native play.
- `post`: six native exchanges in seat order; focal Small immediately after the
  sixth exchange and before any play; then unchanged native play.

The focal declaration need not coincide with the current turn; real engine
`act` enforces its legality. It is the only Small declaration in its path. Do not
inject Large declarations, timeouts, other callers, human delays or out-of-turn
bomb behavior. All play, pass, Dog/Dragon choices and collection remain native.
Use real caller-only ±100, triple victory and corrected fifth/sixth settlement.

Use this fixed arm-order table, indexed by
`(contextIndex * 32 + worldIndex) % 6`:

1. decline, pre, post
2. decline, post, pre
3. pre, decline, post
4. pre, post, decline
5. post, decline, pre
6. post, pre, decline

Each path retains its
own six exchanges and continuation trace, even when decline/post exchanges agree;
the common prefix contains only the six Large declines.

There are **128 context clusters, 4,096 completed physical worlds and 12,288
complete branch rounds**. Neither the three paths nor the 32 completions of one
context are independent hand observations. Record context draws, actual world
invocations, accepted actions and completed branches separately.

For each world, let E, L and N be the focal team's actual terminal points in pre,
post and decline. Retain all raw team outcomes and compute:

- Early declaration value: `Y = E − N`.
- Late declaration value: `L − N`.
- Timing contrast: `D = E − L`.

These include changed card outcomes and actual declaration penalties. Do not use
caller success probability, half of a signed margin or nominal ±100 as substitutes.

## Prespecified analyses and separate screens

Every context has equal weight. Average its 32 timing contrasts first, then average
all 128 context means. The timing-mechanism screen passes only when:

1. the entire registered source and independent audit are complete;
2. mean D is at least **+5 actual own-team points**;
3. the 95% bootstrap lower bound for that mean is strictly positive; and
4. the mean D across all contexts is positive in each fixed 16-world half.

This is a material timing-effect criterion, not a moved version of the completed
late-call policy's +1 improvement gate. The halves share contexts; do not call
them two independent new-hand experiments.

For early value Y, report the average unbiased within-context sample variance,
using all 32 completions and divisor 31. Separately compute each context's first-
half and second-half mean Y, then their sample covariance across the 128 contexts
with divisor 127. Since the completion streams are conditionally independent,
this pooled cross-half covariance describes variation in conditional expected Y
across the registered hand-and-seat contexts. It includes possible between-seat
effects; it is not a hand-only signal or proof of seat exchangeability. Its
comparison with within-context variance does not identify the cause of the old
learner's regression.

Report raw variance-component estimates and intervals, including negative
cross-half covariance estimates caused by sampling error. Never clamp them or take
an undefined square root. A strictly positive lower 95% bound on the cross-half
covariance is the separate **conditional-signal repeatability screen**; it does
not establish that any conditional expected declaration value is positive.

Use a **seat-stratified whole-context bootstrap**, preserving the registered
seat counts 22/22/21/21/21/21 rather than assuming seat exchangeability. With one
NumPy `Generator(PCG64(917))`, process seats 0 through 5 in ascending order. For
seat s, take its context indices in ascending order, draw int64 local indices of
shape `(10000, nSeat)`, map them back to those context IDs, and place them into the
original seat-s columns of one common `(10000, 128)` index matrix. Each resampled
context retains its original weight 1/128. Use that same matrix for all estimates
and contrasts, with linear quantiles.

Retain all 32 worlds, all three paths and both halves inside each sampled context;
never resample paths or completions as independent hands. Recompute the specified
pooled covariance and average within-context variance for every stratified
resample; do not silently change the covariance estimand to within-seat covariance.
Independent synthetic tests must cover fixed seat counts, an explicit seat-offset
fixture and the exact per-resample covariance/variance formulas.

Also report early-versus-decline and late-versus-decline unconditional means and
intervals; both fixed-half means; per-context descriptive counts; seat/team counts;
caller successes/failures; declaration and card-point components; changed exchange
ownership; unique physical completions; and every technical failure/partial count.
Positive-hand subsets, selected thresholds, maximum sampled gains and successful
exchange anecdotes cannot replace these all-context summaries. No policy or hand
selection is fitted from these outcomes.

## Limits on interpretation and follow-up

Early can outperform late while both lose against decline. Conditional variation
can exist while all relevant expected declaration values are negative. Repeating
worlds for the same hands does not establish a model's generalization to new hands.
These data cannot retrospectively attribute the closed post-exchange model's
observed overfitting to noise: the timing, information set and outcome function
differ. No trained-policy strength, current live performance or match-win claim is
supported by this diagnostic alone.

A positive screen permits only a new independent review of whether a separate
question is justified. It does **not** authorize another fit, live policy change,
full-match trial or deployment. Failure closes this diagnostic with its fixed
population: no extra contexts/completions, alternate opponents, threshold, gate,
phase timing or favorable subgroup. The original late-call pilot stays closed in
every case.

## Hard resource and integrity bounds

Use at most eight CPU actors. Each common prefix has exactly six accepted actions.
Each branch has at most **2,000 accepted actions including its exchanges and any
Small declaration**, excluding the six already stored common-prefix actions.
Illegal actions, exceptions and malformed outcomes stop the study; they are not
rejection samples or permission to replace the world.

Generation has one two-hour elapsed budget starting before the first context draw,
including all context seals, worlds, worker waits and final artifact publication.
The one independent audit has at most 90 minutes. Both also stop by **November 29,
2026 16:47 KST**, epoch **1795938420**. Use monotonic elapsed checks plus the absolute
cutoff. No GPU fit, model inference, optimizer step, paid service or budget reset.

The combined artifact cap is **8 GiB**, with fixed nonborrowable allocations:
**6 GiB source/control** and **2 GiB audit**. Inside source/control, reserve
**128 MiB for context records, manifests, generation logs and control/failure
records**; the remaining 6 GiB minus 128 MiB is the source-world pool. Reserve at
most **1 MiB per world record** before parallel work; reject oversized artifacts
before publishing. The audit pool includes all audit receipts, statistics, audit
logs and its bounded failure/completion records. Define subordinate log and
emergency-record limits in the reviewed runtime; no unbounded stdout accumulation.

Preserve all context records, physical decks, accepted action traces and outcome
receipts. Independently reconstruct the SHA streams and conditional decks, verify
one common prefix and all three stored paths per world, and recompute score/label
and statistical results. The maximum allowed verification work is **4,096 common-
prefix replays and 12,288 branch replays, each once**. Context reconstruction is
not an additional game. No source regeneration, second audit, old trace or closed
experiment replay is permitted. Persist hash-bound prefix/branch/world receipts
before later phases, so a late failure cannot erase earlier verification evidence.

A resource limit, missing path or incomplete required audit yields an incomplete
study, never a favorable completed subset. Preserve the original failure and all
started/completed counts. Do not silently retry, enlarge a cap or publish a partial
result as a completed screen.

## Engineering and execution gates

Before sampling registered contexts, independently review this committed protocol,
all source dependencies and exact implementation. Synthetic fixtures use manual
decks or explicitly disjoint synthetic stream labels, never enrolled context or
completion IDs. They must cover:

- physical-card/first-ten membership preservation and invariance to unobserved
  within-batch permutations; exact conditional sampling mass on an enumerable
  reduced example, uniform bounded draws and independent stream parts;
- early/post phase boundaries, non-turn Small legality, no double declarations and
  a native exchange-ownership difference in a manual witness;
- shared-world branch isolation, both own-team signs, caller-only success, triple
  and corrected fifth/sixth settlement, and rejected-action nonmutation;
- observer noninterference, context sealing before outcomes, unchanged continuations,
  exact action/count/byte/time limits, partial failures and durable receipts;
- seat-stratified whole-context bootstrap, paired timing contrasts, both fixed
  halves, unbiased within-context variance, pooled signed cross-half covariance
  including possible seat effects, and separate screen logic.

Full-round synthetic source/auditor checks must use real pinned engine actions.
Independent statistical calculations must not import producer summary functions.
The one actual invocation requires a hash-bound runtime approval referencing the
committed registration, exact dependencies and completed independent checks.

Research artifacts stay private and ignored. Public docs record exact checks,
counts, results, limits and the next decision. This work changes no application
source, release version, consent setting, live room, deployment or unrelated WIP.
