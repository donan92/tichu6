# First-change versus repeated-policy diagnostic

Registered November 26, 2026, after the completed captured-score input pilot
failed its unchanged performance gates. This is a bounded TRAIN replay diagnostic,
not additional evaluation, fitting, or an extension of that pilot. Preserve the
completed models, sources, outcomes, gates and failed decision unchanged.

## Question and limits

The outcome targets measure changing one action and then following the original
incumbent. The fitted policy instead changes decisions throughout the round for
all three teammates. Determine whether the first actual changed choice benefits
these fixed source worlds under the original continuation, and whether applying
later changed choices preserves that benefit. Current pair-order diagnostics
cannot establish either property over the full legal candidate set.

This does not estimate hidden-world uncertainty or prove a causal explanation
for failed generalization. Training worlds informed the fitted models. Replaying
them supplies paired diagnostic contrasts, never new independent strength data.
A first-change contrast is a conditional local intervention; a repeated-policy
contrast combines subsequent decisions, policy interaction and trajectory change.
Do not call their difference a uniquely identified credit-assignment defect.

## Fixed worlds and policies

Use the immutable corrected-scoring `capture-input-pilot/full` artifacts, its
original complete 223-feature initializers and both 229-feature fixed endpoints.
Verify the parent independent full audit, all source/model/data hashes, actual
mode and complete initializer ancestry. No optimizer or training API is used.

For each lineage **84211** and **52793**, select the first **56 complete outcome
source rounds in recorded generation order** whose existing fit-namespace hash
marks them TRAIN. Do not choose by returns, disagreements, declaration success,
loss or any model prediction. Use the original source namespace, numeric seed,
deal, team orientation, opponent and declaration schedule exactly. Report their
actual scenario coverage without replacing rounds to balance it.

For each selected world compare five paths:

1. **Initial:** original full223 incumbent for all controlled-team play decisions.
2. **Capture once:** use the initial policy until the first raw legal-option
   argmax disagreement with the fitted capture model; take that capture choice,
   then return to the initial policy for every later controlled-team play.
3. **Capture throughout:** use the fitted capture policy for all three teammates.
4. **Control once:** the identical one-change rule using the fitted masked control.
5. **Control throughout:** use that masked control for all three teammates.

All other phases, action conversion, legal options, history, opponents and calls
remain identical to the frozen source generator. If there is no disagreement,
the once path's action trace, move count and result must exactly match initial.
Before the first divergence, each
throughout path must match its once counterpart. Raw argmax retains the original
first-index tie behavior; do not insert heuristic tactical vetoes. Every capture
query uses only the existing acting-player inputs and the same six public,
pre-action captured-point values. Control masks them internally. No future
settlement, hidden hands or exchange secrets enter the policy.

A different raw index in the same canonical float32 action class is an integrity
failure: identical rows and stable first-index argmax should make it impossible.
Do not silently skip that discrepancy or redefine it as an unchanged action.

The initial replay must reproduce the recorded source trace, move count,
reservoir decisions, source-state hashes, selected rows and captured context.
Reuse the unchanged source generator for that check, then run the five scored
paths separately. Thus the maximum is **112 source replays plus 560 scored
paths = 672 round executions**, not 560 independent trials. Count actual work
including repeated paths; never skip or reuse one path's outcome based on observed
agreement. This conservative accounting permits exact old-generator verification
without editing its return contract. Source replays are not another scored arm.

## Frozen outputs and comparisons

Journal each complete source-world group before aggregation: source identity,
original verification, terminal team margins, moves and action trace hashes for
all five paths; first divergence seat/action index/source-state hash and score
vectors, public-row hash and both complete action objects (including card IDs,
Phoenix assignment, target and wish); later changed-decision counts. In a
throughout path, count changes against the initial model's shadow argmax on
that path's actually visited state and identical ordered legal options, never
against the unrelated original trajectory. A once path executes at most one
substitution; record later shadow disagreements separately from executed changes.
Save only synthetic research data in the
private directory. Check immutable models and parent artifacts before and after.

Use actual corrected-rule terminal controlled-team margin, including calls and
triples, in raw score points. Preserve negative outcomes and zeros. The primary
contrasts are capture-once minus initial and capture-throughout minus capture-once.
Report capture-throughout minus initial and all corresponding control contrasts
as diagnostics. Compute within each source world before aggregating; retain
no-disagreement worlds as zero contrasts. Report both lineages and their equally
weighted mean. Use a fixed **2,000-draw, seed-917, lineage-stratified bootstrap**
over 56 source rounds per lineage. Intervals describe these TRAIN worlds
conditional on the two fixed models, not general playing strength.

The prespecified screen for investigating policy-composition effects requires
all of the following, plus complete engineering and integrity checks:

- At least **20 source rounds in each lineage** have a capture/initial divergence.
- Capture-once minus initial has pooled 95% lower bound **above zero**, with
  nonnegative mean in each lineage.
- Capture-throughout minus capture-once has pooled 95% upper bound **below zero**,
  with nonpositive mean in each lineage.

Passing only justifies designing a separately reviewed fresh-data policy-refresh
experiment. It does not authorize its fitting, replication or deployment.
Failure means this mechanism is not supported by this diagnostic; do not change
thresholds, expand rounds, select a favorable arm/subgroup, or retry until positive.
Control contrasts and tactical rates cannot override the primary screen.

## Engineering and execution

Use an additive private replay adapter; keep the 51 parent files and all previous
adapters unchanged. Freeze the adapter, runner, this protocol, exact selected IDs,
model files and audits before dispatch. Test first-divergence state transitions,
raw ties, no-disagreement paths, source identity and privacy, invalid scores,
counts, whole-group journaling, deadline checks and exclusive publication.

A separate engineering smoke uses the first **seven TRAIN source rounds per
lineage**, at most **84 total round executions** under the same six-path
accounting. It may overlap the later full diagnostic because both are replays;
never count repeated worlds as independent data. Smoke efficacy selects no
settings and must not satisfy the substantive screen. Independent code and
complete-smoke review precede the full diagnostic. Independently audit the full
results before using the screen to choose future work.

Cap each smoke/full invocation at **20 minutes**, also bounded by the program's
November 29 16:47 KST deadline (1795938420). Check the deadline within the actor
and before every dispatch. Preserve failures/partial artifacts; do not restart or
extend automatically. Run CPU inference with unchanged eval mode; no GPU fitting
or original learner restart is required. The existing two-hour reports continue.
