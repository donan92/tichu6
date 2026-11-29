# Fresh paired native outcome screen

November 27, 2026. Registration takes effect only after independent exact-design review and a commit of this protocol. Actual execution additionally requires passing independent implementation review and synthetic verification. This is one bounded round-score screen following the five stored-state counterexamples, not an extension of the old experiment or authorization for training, deployment, further sampling or a full-match trial.

## Question and fixed population

Does a resource-bounded, public-information exact choice **once per round** improve actual controlled-team round points over the same frozen native policy and native continuation? This measures realized outcomes against native opponents, not the minimax guarantee against optimal continuation.

- Fix **512 independent deals**, 2 controlled-team roles (A/B), 2 arms: **2,048 complete single-round executions**. No replacement deals, optional stopping, adaptive extension or best-subset analysis.
- Proposed fresh namespace: `six-t-native-outcome-2026-11-27-v1`; deal index `i=0..511`, proposed numeric seed `2721000+i`. The coordinator must verify these identities were not used previously before registration. All four executions of a deal use the identical 108-card physical deck/permutation; store its digest.
- Freeze corrected engine `47789f76bb488a6c0a25ef9ffeff8d381cc62ac6db0581b065f7a3b2ab4561b9`, native policy, observer, face certifier, public quotient, solver and their full import closure. No adaptation to current production code during this screen.
- Use the existing fixed seven-scenario `callScenario(seed, candidateTeam)` mapping, with candidateTeam encoded 0/1. Pure schedule counts are **partner-small 74**, and **none, self-small, self-large, partner-large, opponent-small, opponent-large 73 each** per role/arm; 512 is intentionally not an exact multiple of seven. Calls map relative to reference seat 0/1, so the A/B controls are **different baselines and cannot be shared**. Record that reference seat/caller separately from the eventual acting seat and its actual call role; scenario `self` does not necessarily mean that later actor. No call or exchange policy change. All six seats otherwise use the same frozen native policy.
- Use **one worker** and counterbalance task order by `i mod 4`: `(Ac,Ai,Bc,Bi)`, `(Bi,Bc,Ai,Ac)`, `(Ai,Ac,Bi,Bc)`, `(Bc,Bi,Ac,Ai)`. Here c/i mean control/intervention. Every task remains in its original deal cluster.

512 is a modest, explicitly power-limited engineering screen, not a sample size justified by an assumed true effect. Existing complete-run evidence was 256 source rounds plus 178 searches in 64.159 seconds; summed search/persistence was 19.548 seconds. Roughly scaling its source component to 2,048 rounds and allowing at most 1,024 searches suggests minutes rather than hours, with substantial uncertainty. The old five favorable regrets and `0.390625` guaranteed margin are **not** an expected effect, variance estimate or power calculation. A null/inconclusive result closes this screen without enlargement.

## Exactly one intervention

Control is frozen native throughout. Intervention also follows native until the **first eligible play turn belonging to its designated team**. Earlier eligible opponent turns do not consume the intervention. Eligibility uses only the acting player's lawful observer capsule and public face accounting: two active players; at most eight remaining ordinary cards; both remaining hands exactly certified; no structural bombs; all six have played; no Dragon/Dog in current top or pile; the existing quotient's other domain checks pass. Pass-only roots are included. Neither labels, hidden cards, native error, score magnitude nor number of choices may select an opportunity.

The eligibility/action hook must accept only the allowlisted observer capsule, public face-accounting receipts and resource budget. Its reconstructed hands come from those certificates, never authoritative hidden hands. Authoritative source state, hidden exchanges, captured-card bags, deck seeds and future trace/outcomes are not accepted hook inputs. Source/task IDs belong to outer provenance records, not the selection function. The source simulator may hold private state for normal native execution, but must enforce this separate public-only boundary and retain the public receipts used by the hook.

At that first opportunity, compute the native meaningful action with real own IDs/order and the reviewed public-only adapter. Solve the public quotient within the limits below. If native belongs to **any** optimal root tie, retain it exactly. Otherwise choose the lexicographically first canonical optimal action under the frozen solver ordering and map its faces to the first matching own physical cards in existing hand order. Seal public input, native action, chosen action and status before applying the action. The opportunity is consumed even for a tie, pass-only root, search cap or native fallback. All subsequent actions, including the other controlled teammates, are native. No second search in that round.

Each intervention-arm controlled play's eligibility check is timed. A negative eligibility result permits scanning later controlled turns **only if the call returned and its result was checked strictly before the absolute 250ms decision deadline**. A late positive or negative result consumes the round's attempt and permanently falls back to native; report it as `ELIGIBILITY_TIMEOUT`, never as a proven eligible case or permission to select a later, easier state. An opponent turn never starts this decision budget. This exceptional rule makes the resource policy defined even when eligibility itself exceeds its bound.

**Fallback outside the certified domain uses the ordinary full native path**, not `publicNativeAction`. In particular an eligibility timeout may occur with special cards or otherwise unsupported public state. The outer simulator must obtain the unchanged frozen `scenarioDeclaration`/`botAction` action, preserving all meaningful wish/target arguments, and apply it only while producer/shared time remains. The public-only native adapter, its parity check and physical-ID/face mapping are used only after timely eligible certification. Full native fallback is baseline behavior outside the public hook; it does not grant the hook access to authoritative private state.

## Resource policy, failures and accounting

- **Per attempted decision:** 5,000 unseen states, 50,000 transitions, and 250ms inclusive of eligibility, public projection, native/optimal comparison, durable candidate seal and final override qualification. Start before eligibility; check around every potentially expensive boundary. Pass only the remaining duration to the frozen solver's per-case clock and also enforce the original absolute decision deadline during record callbacks and after final fsync. A late/partial solution is not usable. Discard any unqualified override and commit the native fallback; no partial value or best-so-far action. The ordinary fallback engine action and its required logging must still complete within the study limits and are included in total producer time.
- **Shared study safety caps:** reuse **one** frozen global solver budget of 1,000,000 states, 10,000,000 transitions and 600 seconds; never reset it per attempt, role or deal. Start it immediately before the **first intervention-arm controlled-play eligibility check**, including a check that returns negative. All wall time between later checks, including control rounds, consumes that window. Exhaustion makes the **study incomplete and ineligible for the efficacy gate**; it must not turn later registered tasks into zero-effect native substitutes. After recognizing a study-global cap, perform **no further engine actions**, including native fallback or completion of an in-flight round. Preserve its partial status, mark remaining identities `NOT_RUN`, and permit only bounded failure/control metadata. This separates per-decision policy fallback from a batch-wide safety abort and prevents a batch-order-dependent substitution policy.
- **Coordinator:** one 1,200-second attempt including preparation, hashing, all 2,048 rounds, graph/action/source persistence and success publication; bounded by the unchanged global deadline, epoch `1795938420` (November 29, 16:47 KST). Each round has a 2,000-accepted-action cap. No retry or extension after actual execution begins. Task order and all caps are fixed before viewing outcomes.
- **Artifacts:** proposed combined cap 4 GiB, including an explicitly reserved 64 MiB for independent verification and a 16 MiB producer control/failure reserve. This larger declared allowance is prospective, not an extension of the old 1 GiB run. Charge partial writes. Exhaustion of this study-wide quota makes the screen incomplete rather than selectively suppressing later interventions. Reserve enough space for bounded failure/control records and stream one graph at a time. The preregistration must bind the final byte-accounting implementation before dispatch.
- A completed round with no opportunity or a **per-decision** budget fallback remains in the **intention-to-treat** outcome denominator with its actual terminal score. No-opportunity is not an observed successful search. Study-wide cap failures cannot silently drop later deals or qualify a completed prefix.
- Any source action-limit failure, malformed public certificate, illegal/missing action, non-resource engine error, immutable-hash mismatch, source timeout or missing score is a failure/incomplete run. **Never fill an unfinished task with zero, infer its result from its paired control, or analyze a favorable completed prefix as a qualifying result.** Record all 512 identities and statuses; incomplete runs cannot pass the outcome gate.

The 250ms bound is an experiment's override-qualification rule, not a production latency claim or hard CPU preemption guarantee: a synchronous call may return after it, in which case its result is unusable. It is intentionally stricter than the old case limit; its usage and fallback rate are part of this new policy's measured result.

## Outcomes and one decision rule

For deal i and controlled team t, let `D[i,t]` be its actual terminal **team round points** under intervention minus those under its same-role control, including declaration points. The primary observation is `D[i]=(D[i,A]+D[i,B])/2`; the primary mean averages all 512 deals equally. Do not treat 1,024 role comparisons or individual decisions as independent samples. Report both roles descriptively and also the paired change in `own−opponent` margin, with distinct units.

Compute one two-sided percentile 95% bootstrap interval from **10,000 resamples of the 512 whole deal clusters**; both roles and both arms travel together. Exact implementation: `rng = numpy.random.Generator(numpy.random.PCG64(917))`; `indices = rng.integers(0, 512, size=(10000, 512), dtype=numpy.int64)`; compute the mean of `D[indices]` across each row; then `numpy.quantile(means, [0.025, 0.975], method='linear')`. Use no scenario/eligibility-conditioned gate, multiple endpoint choice or alternative interval selected after results. The worthwhile-effect gate is **mean controlled-team gain at least 1 point per registered round AND lower 95% limit strictly above 0**, with complete audited execution. One point is a proposed practical floor for pursuing a nontrivial runtime addition, not an effect estimated from old regret or a claim that a one-point gain is sufficient to ship. Freeze it before data; changing it afterward requires a different future proposal, not reinterpretation of this screen.

Report opportunity/search/override/tie/fallback counts, runtime percentiles including failures, byte usage, actual score contrasts, and completeness. Retain all solved optimal ties and native root-child references for independent stored-graph verification. Source verification must persist per-round results before later graph checks so the old audit's lost-array limitation is not repeated. Any verifier repair must be separately registered and preserve the original failed attempt; no unqualified PASS substitution.

At intervention time four finishers and the first finisher are already fixed. Within each same-role pair, assert exact equality of first-four order, calls, callResults and declaration-point contributions, and persist the checks in a durable pair receipt. Card points total 200 in this nontriple branch, while nonintervened pairs remain identical native trajectories. Consequently assert exact equality of the two terminal total team-point sums and `ownPointGain == signedOwnMinusOpponentMarginGain / 2`; include both units and the equality checks in the pair receipt. The scenario mixture changes earlier trajectories and opportunity prevalence, but this trial cannot establish better declaration decisions or declaration success.

## Interpretation and next boundary

Passing would justify discussing a separately registered fresh **full-match** comparison, including cumulative team score, wins, repeated-round behavior and practical runtime. It would not itself demonstrate match strength or improvement over today's deployed bot. Failing the practical/uncertainty gate or incomplete verification closes this bounded screen; do not rescue it with more deals, looser limits or a bigger model. Per-decision fallbacks are already included in the primary effect, not subjected to an additional outcome-selected cutoff. No result automatically authorizes production integration or any learning run.

Historical evidence remains unchanged: the old graph-only continuation passed, while the original full audit remains failed and its completed source phase has only the failure counters plus executor attestation, not retained per-source audit arrays. The new trial must have its own fresh provenance and cannot repair that historical retention gap retroactively.

## Implementation and independent verification boundary

Use only synthetic fixtures before the one fixed actual invocation; there is no
actual-outcome smoke or tuning pass. Synthetic full-round fixtures, if needed,
use explicitly identified fixed deck permutations outside this protocol's source
namespace and never supply efficacy evidence. Verify the full runtime, synthetic
test, dependency and reviewer hash closure before dispatch and again afterward.
The proposed namespace was found only in its design draft by a scoped source/
manifest/configuration search before registration; the runtime must still create
an exclusive fresh output directory and bind the complete fixed task schedule.

One independent audit has a separate **600-second** limit within the unchanged
global program deadline and the reserved **64 MiB**. It may replay each saved
full-round trace at most once, for at most **2,048 verification replays**. It must
not generate a fresh source round, rerun the search, or execute a learned model.
Persist a hash-bound receipt immediately after each source replay and each graph
verification, before advancing. Reconstruct lawful observers, eligibility/latch,
common prefixes, meaningful native parity, actual accepted actions, both terminal
scores, declaration/total-score invariants and each deal's four task bindings.
Validate time-based selection/fallback from the original durable deadline,
qualification and timing receipts; a faster or slower audit replay must not
reclassify the original eligibility timeout or rerun the solver to time it.
Verify complete SOLVED graphs, all optimal ties and the chosen physical action
with the separately reviewed physical-subset graph verifier. Partial/capped/late
graphs cannot justify an override. Recompute all 512 paired own-score effects
and the fixed bootstrap independently; unfinished tasks or failed integrity
cannot pass. Preserve any failed audit and its durable partial receipts.

Recognized local decision caps permit ordinary native continuation, which remains
charged to producer/shared clocks and bytes. Recognized study-wide state/edge,
wall or artifact exhaustion permits only bounded retained-metadata failure and
file closure, not more engine actions or verification. An individual synchronous
operation can overrun a cooperative clock; record the overrun and reject any late
exact decision. Qualification means every necessary graph/decision record was
durable and checked before its absolute decision deadline. Reserve the producer
control bytes before any source/graph write and include partial writes.

All earlier failed gates, immutable source snapshots and original audit failures
remain unchanged. Model inference, optimizer updates and production deployment
are zero in this experiment.
