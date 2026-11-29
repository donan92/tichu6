# Separate choice-threshold study — registered before its deals

The closed expanded and independent replication studies keep the original parent.
They are not reopened, enlarged or reinterpreted. Expanded student 9 lowered
held-out prediction error and has uncertain positive replication margins, but
failed the registered parent-replacement gate. This new study asks whether its
fixed ten-point intervention threshold remains appropriate after its prediction
scale changed. It does not fit more weights or change game-rule overrides.

Keep the original parent and the already integrated application candidate as
fallback. Never open final confirmation deals before the original cutoff.

## Fixed policies

Use original expanded model 16 (parent, threshold10) and model9 (student,
threshold10) as controls. Test only the same student's thresholds **0, 5, 20, 40**.
Keep weights, normalization, nine compact parameters, natural declarations and
all engine rules identical. Do not mix declaration calibration into any policy.
Only the four previously unevaluated threshold policies may advance; the old
threshold10 student cannot get another chance through this study.

## Screening

Fresh namespace `day-choice-calibration-screen-20261130-v1:<scenario>`.
For each of six policies, complete **512 team, 256 mixed, 256 duo** mirrored
full-match pairs and **128 Small /128 Large** diagnostic round pairs.
Total **12,288 full matches +3,072 diagnostic rounds**. Retain every cell.
Report 95% whole-pair bootstrap intervals, 10,000 resamples, seed20261201.

Select at most one new threshold: observed team mean margin must exceed **both**
controls, with mixed and duo observed win rates at least50%. Choose greatest team
mean margin; ties choose the smaller threshold. If none qualifies, stop and keep
the original parent. No intermediate ranking, extra grid points or rerolled deals.

## Independent replication and decision

Fresh namespace `day-choice-calibration-replicate-20261130-v1:<scenario>`.
Run the parent, unchanged threshold10 student, and selected new threshold on
**4,096 team, 1,024 mixed, 1,024 duo** mirrored full-match pairs and
**256 Small /256 Large** diagnostic pairs each. Total **36,864 full matches
+3,072 diagnostic rounds**. No extra pairs after seeing outcomes.

Use **99%** whole-pair percentile bootstrap intervals, 10,000 resamples,
seed20261202. A new policy can replace the parent only when:

1. Paired team margin lower bound is positive against **both** the parent and
   unchanged student. This requires evidence for the calibration itself as well
   as parent improvement.
2. Mixed and duo observed win rates are at least50%.
3. Their paired win-rate-change lower bounds against the parent are at least
   **−3 percentage points mixed /−5 points duo**.
4. Every cell completes and all source/artifact/trace validations pass.

Forced declaration rounds remain diagnostic. A passing policy is only a neural
finalist candidate and needs exact shipping preflight and the unchanged final
gates. If any criterion fails, retain the original parent. Do not combine
screening and replication estimates or claim human/team-seed generalization.

## Execution and resources

Require actual successful expanded/replication exit receipts and immutable
source/model snapshots. One **16-actor CPU pool** per stage; close it before
starting the next. GPU fitting already finished and this study uses actual
JavaScript match execution, so unused GPU memory is not artificially allocated.
Screening has45 minutes; replication has90 minutes. Start only with at least
three hours before the original training cutoff, and reserve at least30 minutes
before that cutoff for preparation. Never consume the final three-hour reserve.
Incomplete stages cannot promote. Keep all raw synthetic results ignored and
publish aggregate evidence and the fixed decision on main.
