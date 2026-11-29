# Bounded wider-teacher study — registered November 30, 07:51 KST

Keep the independently replicated threshold5 student as the preferred fallback.
This separate study asks whether increased capacity followed by distillation
improves actual play beyond simply continuing the same small network. No old
population is reopened, and the original final confirmation reserve is unchanged.

## Fixed learning intervention

Use only the sealed expanded TRAIN327680/validation40960 rounds. Their labels
come from the original parent at threshold10, **not** the new student's on-policy
continuations. Retain normalization and the exact small student with raw SHA256
`c0d2b139ff363bf53b49eb536824a7910a3a13ced21e3d8f5a8778e21284d9d5`.

Widen hidden layers256/128/64 to512/256/128 by duplicating units and dividing
outgoing weights. Zero-sum paired outgoing noise, standard deviation0.0001,
breaks symmetry while preserving the real-arithmetic function. Check actual
float32 prediction drift; reject initialization above0.001 normalized units.
This is an adaptation of [Net2Net](https://arxiv.org/abs/1511.05641), not evidence
that a larger network is stronger at this game.

Two teacher seeds202612031/202612032, AdamW learning rate0.00003, weight decay
0.0001, clipping5, batch1024, eight epochs. Save epochs1/2/4/8; choose one teacher
by lowest existing validation objective, ties by seed then epoch. No match-based
teacher selection. The teacher is research-only and cannot enter production.

Eight small students: seeds202612041/202612042 × rates0.000003/0.00003 ×
arms outcome-only and distillation. Initialize each from the same frozen student;
match minibatch order between arms, train exactly two epochs, keep only epoch2.
Distillation objective is0.5 actual-outcome loss +0.5 detached teacher loss;
control uses actual-outcome loss. Both use the existing paired/absolute objective.
Keep threshold5, compact parameters and natural declarations unchanged.

Engineering uses the existing disjoint4096/512 engineering rounds, one teacher
epoch and one student epoch with distinct seeds. It verifies execution and
portability only; never use its games for strength selection. Before the full
fit, require exact initial parameters, finite weights/loss, successful widening
and gradient tests, sealed data audits and all student JS/Python parity checks.

## Fixed development comparisons

Screen all eight new students and the retained threshold5 control using fresh
namespace `day-wide-distillation-screen-20261130-v1:<scenario>`:512 team,
256 mixed,256 duo full-match mirrored pairs and128 Small/128 Large round pairs
per policy. Select at most one new student with team mean margin above control
and mixed/duo win means at least50%; rank by team margin, then catalog index.
All eight are eligible, including outcome-only controls. Report every arm.

Replicate the selected policy and retained control, plus the matched opposite
arm when distinct, using namespace
`day-wide-distillation-replicate-20261130-v1:<scenario>`:4096 team,1024 mixed,
1024 duo full-match mirrored pairs and256 Small/256 Large round pairs each.
Use10,000 whole-pair bootstrap resamples,95% seed20261203 for screen and99%
seed20261204 for replication. Do not combine populations or increase samples.

Promotion requires positive paired **team margin and win-change lower bounds**
against retained; mixed/duo means≥50% and paired win-change lower bounds≥−3/−5pp.
The opposite-arm comparison is attribution evidence, not a second chance to
promote it. Claim a distillation-specific benefit only if selected distilled arm
also beats its matched outcome-only control with positive paired team margin
and win-change lower bounds. Otherwise report method attribution as unresolved.
Forced-call rounds are diagnostics. A passing policy still needs exact application
preflight and the original unopened final gates; failure retains verified student5.

## Resources and stopping

Use measured faster MPS fitting, two learner CPU threads and a useful resident
feature cache (about12 GiB). Preserve40 GiB allocation/8 GiB headroom and stop on
increasing swap. Use16 CPU actors for match execution after fitting closes.
Freeze code and artifacts before full execution; archive all failures.
Fit at most60 minutes, screen45, replication90, all ending before the original
training cutoff minus30 minutes. No incomplete phase can promote. No new
dependencies, final deals, production activation or paid resources are authorized
by this study. Report device/memory/throughput and actual process exits.
