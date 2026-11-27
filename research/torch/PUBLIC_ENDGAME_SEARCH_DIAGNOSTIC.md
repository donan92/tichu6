# Restricted public endgame search diagnostic

November 27, 2026. No actual-record search may run until the public-state
quotient feasibility and implementation pass independent review and this final
protocol is committed. This is a small development feasibility study, not a new
strength evaluation, training run or extension of a failed model experiment.

## Fixed cases and public boundary

Use the same first 256 TRAIN groups (indices 0–255) from the audited combination
prediction full run, all retained decisions in original order, at most 1,024.
Do not add cases, inspect heldout examples or choose by model scores, search
values or policy disagreement. These overlapping decisions are not independent
games. The parent reservoir retained only states with at least one eligible
non-pass/non-Dog query. It does not cover every turn, particularly pass-only
states; all coverage rates are conditional on that existing sample, not game-wide
endgame frequency. Existing public-accounting certificates provide exact face hands; bind
them to their original capsule projections before use. Assemble the focal hand
from its capsule and other hands only from the saved public certificates.
Neither private witness hands/captured bags, source-policy identity, source seed,
future actions, terminal outcome nor learned predictors enters search.

Read only each case's public capsule and certificate. Group/decision IDs are joins.
Byte hashing heldout artifacts for parent provenance is allowed; parsing or
scoring heldout examples is not. The corrected frozen engine is SHA256
`47789f76bb488a6c0a25ef9ffeff8d381cc62ac6db0581b065f7a3b2ab4561b9`.
All parent sources, certificates, audits and newly reviewed runtime bytes are
checked before and after. Preserve all old failed gates and endpoints.

## Eligibility, fixed before measuring coverage

Record the first applicable exclusion in this order: not phase play; not exactly
two nonempty hands; more than eight remaining cards total; a nonempty other hand
not exactly certified; a special card remains; a structural bomb remains; Dragon
is in the current top or pile. Structural bomb means rank count at least four or
at least five distinct consecutive ranks in one suit, independent of current top
or wish. This absence is hereditary under removing cards.

For cases passing these filters, require the reviewed quotient's valid-state
invariants: four finished seats exactly matching empty hands, mixed teams in the
first three finish positions, all six played flags true, consistent turn/last/
passed/top/pile, no Dog in top/pile, legal face multiplicities, captured totals
and conservation of 200 card points. Invalid bindings or invariant failures are
fatal integrity errors, not convenient eligibility exclusions. Top/pile may still
contain Phoenix or Mahjong and their effective power/negative points must remain.

The domain stays closed through play with two active hands, trick with one or
two active hands, and terminal roundEnd/matchEnd with one remaining hand. Stop at
that round's end. Never supply invented captured bags or a native bot policy to
the public transition. The code/synthetic feasibility evidence must establish
legality, projected-transition and round-reward equivalence first; testing does
not justify an unrestricted Tichu solver.

## Exact bounded search

For every eligible case, use deterministic complete minimax on the reviewed
public quotient. Enumerate every nonempty face-submultiset of the current hand,
plus a legal pass; verify eligibility using the frozen engine's actual rules.
Only identical physical copies of the same face may be merged. Both optionsFor
and legalPlays are representative generators and cannot define the full action
space by themselves. Non-Dragon collection is a single forced transition by the
last player, including a player who has finished. All declarations and bomb
interruptions are unavailable by the proven domain, not omitted heuristically.

Terminal utility is round delta[0] minus delta[1]. Team A maximizes and team B
minimizes; teammates share the same objective. Preserve corrected fifth/sixth
capture allocation and individual declaration success/penalty. Match scores remain
state inputs for engine phase parity, but the objective is round margin, not a
claim of match-win optimality. State keys are JSON arrays in this fixed field
order: schema, round, trickNumber, phase, turn, last, top, pile, passed, wish,
dragonTarget, counts, calls, played, finish, capturedPoints, scores, delta, hands.
Top is null or [kind,power,size,bomb,phoenixRank-or-null,faces]. Keep ordered pass
and finish lists and full face counts; do not omit a field for a cache hit.
Action keys are JSON [seat,type,faces-or-null], sorted by JavaScript code-unit
string comparison, never locale-dependent comparison or random ordering.
Use memoized full-width traversal, no learned leaf evaluation, alpha-beta pruning,
random tie-break, cross-case cache, iterative deepening or node-budget retuning.
Return all optimal root actions only if every reachable child is solved.

Count each previously unseen state, including terminal states, on first entry;
count each accepted transition before expansion even when its child is memoized.
Limits are 20,000 states and 200,000 transitions per case, 30 seconds per case,
1,000,000 states and 10,000,000 transitions total, and ten minutes for the research
workload including provenance and graph/solution output. All research clocks stop at the global
November29 16:47 KST deadline, epoch1795938420. Bound the combined size of all
new artifacts, partial graphs, logs and temporary files to 1GiB, checking bytes
before every write. Reserve 8MiB of that same limit for manifest/status/failure/
completion records; graph/data writes cannot consume the reserve. Keep at most
one case graph resident, bounded by its state/transition limits, and stream graph
serialization rather than retaining additional full copies. Actual disk bytes,
including partial writes, count toward the bound; no outside-directory spill.

Before the first actual-record execution, clarify the shutdown boundary: after
a research deadline or resource cap, only bounded control bookkeeping may finish
within the same 8MiB reserve. This includes case statuses/NOT_RUN IDs, summaries,
artifact descriptors and completion/failure markers derived from already retained
metadata, plus closing open files. No further input parsing, provenance hashing,
search, graph writes or solution-payload writes may start. Graph and provisional
solution payloads must be durably written and the case/global clocks rechecked
before a case can qualify as SOLVED; a late payload stays uncommitted and the
case is UNSOLVED. A later SOLVED control reference may commit only such a
previously qualified payload. Final control persistence is not additional research
time or a retry; report its elapsed wall time honestly. A run reaching a global
cap remains incomplete, even if its shutdown records finish successfully.

A per-case cap yields UNSOLVED with counters and reason, never a partial value,
heuristic leaf or claimed optimal action; continue later fixed cases only within
the total limits. A total cap preserves an incomplete run and remaining NOT_RUN
IDs. No extension, replacement or automatic retry. Unexpected rule/schema errors
abort with preserved failure artifacts. Zero eligible cases is a valid uninformative
result and does not permit widening this domain or subset.

## Evidence and decisions

Save every case's public eligibility result, admission reason, binding and counts.
For solved cases, save the canonical state/complete-action/child graph, terminal
values and optimal root actions. Preserve capped partial graphs distinctly.
Independently verify all solved transitions and complete action sets and recompute
minimax values from the saved graph with a separate evaluator. The action-set
audit independently enumerates physical subsets/canonical face aliases using the
frozen classify/beats/wish contract; it does not call the solver's or quotient's
action-list generator as its sole completeness check. Verify edges against the
reviewed quotient transition, then use a separate graph traversal for all terminal
values, max/min/forced choices and optimal root ties. Do not invoke the solver's
value routine to audit it. Reject missing children, cycles, altered inputs or a
cap-hit case claiming a solution. Bind the
independent review, tests, exact protocol commit and runtime metadata before run.

Before actual data: test full-width ties and team signs, same-team remaining
players, forced collection by finished last, all cap paths, memo accounting,
exclusive durable output, malformed inputs and zero coverage using synthetic
fixtures only. Those fixtures are not source games or independent performance
samples. No additional actual-data smoke or setting-selection run is allowed.

Report eligibility/exclusion coverage by source group, solved/unsolved counts,
state/transition/time distributions and integrity. There are zero new complete
source games, terminal source replays, predictor inferences or optimizer updates.
Search node expansions are separately counted computational work. This measures
public-state feasibility and tractability on reused TRAIN only. It establishes
neither superiority over a bot nor broader tactical/generalization benefits.

A complete sound solved subset may support a separately reviewed proposal for a
narrow search-backed teacher or policy. It never automatically permits new labels,
fitting, policy integration or deployment. Any subsequent action-policy claim
requires fresh registered team-score and full-match outcomes. If no eligible case
can be solved soundly within these bounds, stop this branch rather than enlarge
models or exhaust the remaining program budget without supporting evidence.
