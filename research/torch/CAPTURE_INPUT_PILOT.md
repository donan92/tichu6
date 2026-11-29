# Conditional public captured-score input pilot

Registered November 26, 2026 before fitting-data generation. Run only after
`CAPTURE_CONTEXT_DIAGNOSTIC.md` passes its independent replay/integrity checks
and its prespecified relevance screen: at least five distinct TRAIN source
rounds in each lineage with nonzero already-captured contribution difference.
Preparing code or synthetic engineering tests does not establish that condition.
Failure of the screen means no full input pilot under this registration.

This is a new single-factor stage-one experiment under the three-day program,
not an extension of the closed challenger study. Generation/gradient work stops
at the earlier of four hours after full launch and November 29 16:47 KST
(1795938420). Read-only evaluation may exceed the four-hour cap but not that
global deadline. Preserve all failures and partial artifacts; no automatic
extra data, update count, seed replacement or evaluation expansion.

## Hypothesis and matched model

The original 223-dimensional policy omits public captured-score ownership,
which corrected fifth/sixth settlement uses. Test whether supplying that public
context improves learned team decisions. The diagnostic's arithmetic relevance
does not prove learnability, sufficiency, a cause of prior failure or better play.

Both arms use the same 229-input architecture: original 223 features plus six
source-state captured point sums divided by 200, ordered relative to the acting
seat. Preserve negative Phoenix points and values above one; do not clamp.
Every option in the same decision receives the identical pre-action six values.
No future state, branch settlement, opponent hand or private exchange is input.

- **Control:** the model replaces the six context inputs with zeros.
- **Candidate:** the model uses their actual public values.

The existing first hidden preactivation `W*x + b` gains a bias-free `P*c`
term, with **P a zero-initialized 6-to-128 projection**. Keep the existing tanh,
remaining MLP and calibrated residual/bomb-reserve scalar heads. A context-only
scalar output is excluded because it cancels in within-state action differences.
The original 221-input dot product remains separate, preserving its operation
order. Initial full Q values must match the original model bit-for-bit on actual
CPU/MPS inputs, not merely select the same argmax. Zero construction must not
consume RNG. Keep scalar heads frozen throughout; the original MLP and P learn.

Use the same original full223 lineages **84211** and **52793**, identified as
legacy-scoring pretrained initializers. Restore unchanged original MLP parameter
objects and warm Adam state; add P with matching Adam hyperparameters, zero
moments and step zero. Verify both initial optimizer groups and all ancestry.
Do not reuse either model fitted in the failed challenger experiment. Preserve
the scoped legacy-source verifier and separate exact scoring-migration checks;
never relabel original weights as trained under the corrected rule.

## Fresh shared data and fixed fitting

For each lineage collect **4,096 uniform action pairs** and **32,000 separate
preservation-anchor pairs** under fresh namespaces. Both arms read identical
229-feature files and labels. Sources and all continuations follow the frozen
original full223 incumbent, with the existing three-opponent mixture, alternating
team roles and seven declaration scenarios. At most four retained decisions per
source round. Pair the raw incumbent choice with a uniformly sampled canonical
feature-distinct alternative, using the same orientation rule as the tested
incumbent generator. Keep canonical deduplication on the unchanged action rows;
same-state context cannot create new action classes.

Targets are actual corrected-rule terminal team margin divided by 1,000,
including declarations. No teacher-preference labels, inspected diagnostic
records, old scoring rewards or previous evaluation games enter the new fit.
Journal source identities, context, choices, branches and artifact hashes.
Check that source/continuation behavior is unchanged by recording context.

Use complete-source-round 80/20 hash splits and identical training/anchor sample
indices in both arms. Fix **128 updates**, batch **256**, learning rate
**0.0003**, sampler seed **917**, existing legacy sampling, **relative-hinge**
outcome loss and **initial-capped anchors with coefficient 0.25**. Preserve the
entire-batch denominator including tied/inactive outcomes. The cap reference is
an immutable copy of each expanded initial model before fitting/restoration,
with mode, zero projection, fixed heads and initial prediction parity verified.
Save the fixed endpoint, not a selected heldout checkpoint. Heldout losses and
ordering are diagnostic only. Different capture mode/reference metadata are
expected; dataset, initializer, sampler, steps and every other setting must match.

## Engineering smoke and immutable execution

Keep the audited parent source files unchanged and use explicit additive data,
model, fit and evaluation adapters. Bind every adapter and this protocol in
manifests. Verify original files, initializers, fixed heads, sample schedules,
mode binding and all completed artifact hashes before and after execution.
Reject nonfinite/out-of-range rows, unequal pair contexts, hidden-input effects,
invalid labels and incomplete publications. Control P must stay zero. Test
checkpoint/resume and mode mismatch rejection on synthetic CPU/MPS cases.

The engineering smoke uses seven source contexts per lineage, **28 pairs**,
**256 anchors**, **eight updates**, and **seven mirrored evaluation pairs**.
Before any games, select the first suffix in 0..999 whose planned seven source
round identifiers give both train/heldout partitions in each lineage. Use only
identifier hashes, never states/outcomes; actual split checks still apply.
No smoke effectiveness may select settings. Run a separate fresh full namespace
with its original hash split and counts; never apply this smoke fixture search
to the full pilot. Review the complete smoke independently before full launch.

## Fixed evaluation and eligibility

Evaluate initial, control, candidate and the frozen same-adapter teacher-choice
reference on **256 mirrored pairs per lineage**, 4,096 games total. Within each
lineage share initial deals and both team orientations; use fresh independent
lineage-specific namespaces and the existing opponent/declaration schedule.
The teacher reference retains its existing decision inputs and logic.

Compute candidate-minus-initial and candidate-minus-control round-margin changes.
Average orientations per deal, then use **2,000 bootstrap draws, seed 917**,
resampling 256 deals independently within each fixed lineage and averaging the
two lineage means equally. Report each lineage separately. This estimates deal
uncertainty conditional on two models, not all possible training seeds.

Eligibility for separately preregistered replication requires all: mean gain
versus initial **at least five points**, its paired 95% lower bound **above
zero**, candidate-minus-control paired 95% lower bound **above zero**, and
nonnegative candidate-minus-initial means in **both** lineages, plus complete
engineering/integrity checks. Teacher comparisons and tactical rates are
diagnostics, not vetoes. Failure closes this pilot without a longer rerun.

Passing permits only a new 6–12-hour replication with additional training
seeds, mixed teammates/opponents and complete-match outcomes. It does not prove
human-team strength or authorize production deployment. Keep the global program
deadline and requested two-hour reports unchanged.
