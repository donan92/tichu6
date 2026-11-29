# Exact public endgame: frozen native-action regret diagnostic

November 27, 2026. Design pending independent concrete-code review and registration.
No actual data generation, model inference or search is permitted before the
public-only native adapter passes source/synthetic review and this protocol is
committed. This is a bounded counterexample screen, not model training, a powered
strength test, or an extension of any closed experiment.

## Fixed source population

Generate exactly 256 fresh single rounds, indices 0–255 in order, one source
execution per round. Use namespace `six-t-native-regret-2026-11-27-v1` and seed
`2719000 + index`; deck namespace is that namespace plus `:deck`. Preserve the
frozen SHA256-counter/Fisher–Yates `random`/`deal` semantics from the corrected
source's `research/day/experiment.mjs`; an exact source-bound extraction avoids
loading its unused TensorFlow/model imports. Check extraction equivalence using
synthetic deck permutations before actual rounds. Bind the original source file,
extracted helper and engine closure, not merely the algorithm's name.

All six seats use frozen `botAction`, with the artificial declaration overrides
from `callScenario(seed, seed % 2)` and `scenarioDeclaration`. This gives 37 rounds
each of none/partner-large/opponent-small/opponent-large and 36 each of self-small/
partner-small/self-large. The team reference alternates evenly by seed parity.
This forced context mixture is not a learned declaration policy or a population
estimate of human games. Use the unchanged corrected engine:
`47789f76bb488a6c0a25ef9ffeff8d381cc62ac6db0581b065f7a3b2ab4561b9`.
Each round starts with zero match scores and ends at its first roundEnd/matchEnd.
Bound every round by 2,000 accepted actions; an unexpected rule, observer,
legality or action-bound failure aborts the invocation without a replacement.

Initialize six independent observers from each seat's legitimate `view` before
the first declaration. After every accepted transition update all six using
their own before/after views and only the permitted public action fields. Keep
first ten, own dealt/current hand, the four own exchange-memory edges and the
complete bounded public prefix. Reuse the audited observer implementation.
No other hand, private exchange edge, captured bag or future action enters the
candidate selector, public comparator, certificate constructor or search.

## Prospective first eligible decision

At each play-phase native decision, before obtaining its action or future result,
test the acting player's capsule. Include pass-only decisions; there is no query
reservoir or requirement that a card play be available. Select only the first
eligible decision in that source round; keep scanning all turns until one is
selected or the round ends. Continue the source round to its normal terminal
state using the unchanged native policy, never a search action. Persist the
selected public input, certificates, native action and ID-to-face mapping before
search. Source generation for all rounds precedes search; partial generation does
not permit opportunistic searches of completed favorable rounds.

Use the reviewed public-endgame domain and the same ordered filters: not play;
not exactly two nonempty hands; more than eight remaining cards; a nonempty other
hand not publicly exact; special remains; structural bomb remains; Dragon in the
current top/pile. Structural means at least four ordinary same-rank cards or five consecutive
distinct ranks of one suit, independent of top/wish. Invariant/binding failures
are fatal, not exclusions. Four empty hands must be the four finishers, the first
three finishers must have mixed teams, all six players must already have played,
and there may be no Dog in top/pile. Preserve effective Phoenix/Mahjong tops,
negative pile points, wish, last, passed, calls, scores and per-seat captured totals.

Reconstruct exact other hands only with the reviewed face-ledger certifier. Its
legacy query parameter is a fixed `ledger-only` single-two shape, used solely
to satisfy its input schema. Do not use its response labels or query availability
for selection or regret. Synthetic tests must show the exact face certificates
and accounting ledger are unchanged when this irrelevant query changes. Never
invent captured-card bags to represent totals or pass private witness hands.

## Public-only native comparator

The comparator gets the acting seat's original card IDs and order, public top,
wish, last, pile, remaining counts, calls, finish and passed fields only. Other
hands are length-only placeholders. Its new allowlist state omits unknown
exchanges entirely, so frozen `botWish` cannot read privileged memory. In this
ordinary-card, no-new-declaration, non-Dragon domain its wish/target return values
cannot affect a play/pass transition. Return only meaningful type/IDs.

Before execution, independently review that dependency argument and test parity
against frozen native choices with paired synthetic states. Include six seats,
duplicate copy IDs and hand order, action ties, mandatory wishes, pass-only states,
same-team cases, old special tops and negative piles. Poison unavailable hands,
exchange entries, captures, names/logs/source/future fields; getters must show the
public projection never reads them. The comparator is this frozen reference,
not a claim about today's deployed bot. At a selected source decision require
its meaningful action to equal the native source action, then seal it before
solving. Any mismatch is an integrity failure.

## Exact regret and bounded work

Use the unchanged reviewed complete face-action public quotient/minimax and its
canonical state/action ordering. Every root child must solve before a result is
exact; retain all root ties. Utility is terminal round delta A minus B. Regret is
`V(root) - V(native child)` for an A actor and its negative for B. Map the sealed
native physical IDs to faces and require that exact action in the complete graph.
Missing actions, negative/noninteger regrets or inconsistent mappings are fatal.
Both values assume optimal continuation; this is not realized score against
native opponents, expected team improvement, or match-win optimality.

The producer's 600-second wall clock includes provenance, all source generation,
observation/certification, native comparisons, search and data persistence. Stop
at the earlier of that bound and global November 29 16:47 KST, epoch1795938420.
Per case: 20,000 states, 200,000 transitions, 30 seconds including graph/payload
persistence. Total: 1,000,000 states, 10,000,000 transitions. Count each newly
entered state including terminals and every accepted edge before memo lookup.
No pruning, heuristic leaf, budget retuning, cross-case cache or random tie break.

Bound all producer and verification artifacts/logs/temporary files together to
1GiB. The producer may use at most 1GiB minus 4MiB, with 8MiB reserved inside its
own bound for control/failure records; the remaining 4MiB is for independent
audit output. Check bytes before writes and charge partial writes. Keep one source
round/six bounded observers and one search graph resident, stream output, and do
not spill outside the bounded output locations. After a cap only bounded retained-
metadata status/NOT_RUN/completion/failure bookkeeping and file closure may finish.
No additional source action, input parsing, hash scan, graph or solution write
may start. Qualify durable graph/payload completion under both clocks before
committing SOLVED; late payloads remain uncommitted. A global cap is incomplete.

Source rounds without an eligible decision are NO_OPPORTUNITY. Selected but
capped cases are UNSOLVED; globally unstarted/unfinished work is NOT_RUN/INCOMPLETE.
These unknown regrets never become zero. Keep all 256 identities, source-start/
completion/action counts, selected decision IDs, first-filter reasons, graph
counters, elapsed times and durable hashes. No replacement or retry is allowed.
There is no actual-data smoke; use synthetic source/observer/budget integration
fixtures before the one fixed pass.

## Independent verification and interpretation

Bind the entire actual import closure, source/adapter tests, concrete independent
reviews and exact committed protocol before dispatch; verify them again afterward.
The independent verifier has a separate 600-second bound within the unchanged
global deadline and the reserved 4MiB output quota. It may replay the already
generated source traces for legality, observer reconstruction, first-eligible
selection and unchanged native-action parity, but may not generate a new source
deal, rerun search or fit/infer a learned model. Count such verification replays
separately; they are not new independent samples. Use each stored initial deck
and accepted trace at most once, at most 256 source replays in the one audit.
Derive regrets independently
from the sealed action and audited stored graph. Verify physical-subset action
completeness, quotient edges, acyclicity, terminal values, team max/min and every
root tie with the existing separate graph evaluator.

Report all registered rounds, source completions, NO_OPPORTUNITY, eligible,
SOLVED, UNSOLVED, NOT_RUN, positive regrets and integer magnitudes separately.
Report total regret divided by all registered rounds and by solved cases with
their denominators and unknown counts; these describe the fixed diagnostic only.
When coverage is incomplete, positive-count/256 and observed nonnegative regret
sum/256 are lower bounds, not fully observed opportunity frequency or mean regret.
No-opportunity rounds are not solved zero-regret decisions. Do not infer game-wide
opportunity frequency from the old reservoir or power from its 18 examples.

No solved eligible case or no positive audited regret ends this branch for the
remaining research budget, without claiming universal optimality. A positive
regret is a concrete counterexample that permits a new design review only, not
automatic labels, fitting, integration, another dataset or deployment. Separate
fresh registered paired team-score and complete-match evidence plus target-runtime
fallback/privacy/persistence verification remain necessary for a policy claim.
All older failed gates, endpoints and corrected/legacy scoring distinctions remain
unchanged. Model inference and optimizer updates in this diagnostic are zero.
