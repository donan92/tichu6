# Game rules are constraints; strategy advice is a hypothesis

User direction, November 26, 2026: rebuild the strategy when that improves
score. Treat the user's tactical suggestions as advice, not additional game
rules. This applies to future research decisions and evaluations.

## What must stay correct

The authoritative engine defines legal actions, scoring, turn order, wishes,
declarations and card visibility. Learned action selection must respect these
rules. Hidden opponent hands cannot enter the acting policy's observations.
Reproducible experiments, independent evaluation and privacy remain required.

## What the model may change

Saving bombs or high cards, protecting combinations, passing over a teammate,
helping a declaring teammate and finishing immediately are strategic hypotheses.
They are neither mandatory labels nor universal tactical prohibitions. A policy
may contradict any of them when evidence supports a better team outcome.

Teacher-action agreement is a diagnostic, not the objective. Imitation and
preservation losses are optional optimization aids: their usefulness must be
tested against learned policies that can depart from their reference. A decline
in imitation accuracy does not by itself establish worse playing strength.

The objective is the team's outcome, not an individual player's first-out rate,
the number of cards captured, a low bomb count or a high agreement percentage.
Measure terminal team score difference and complete-match win rate separately.
Match evaluation must include score-dependent declaration risk; a good average
round margin alone does not prove a better chance of winning the match.

## Infer combinations to choose useful leads

User feedback, November 26: estimate both opponents' and teammates' possible
hands. Prefer leads opponents are less likely to answer and teammates can use
to shed cards or take control, when that improves the team's outcome. This is
a research objective, not a hard tactical rule or evidence of an existing gain.

Retain who played which combination, its strength, the table situation when
each player passed, remaining counts, declarations, and the acting player's own
sent/received exchange knowledge. The current aggregate history loses much of
that context. A voluntary pass can reflect strategy; it is not proof that the
player lacks the combination. Track uncertain possibilities rather than a
single invented hand, and never supply actual hidden teammate/opponent cards
to an acting policy.

Future tests should separate calibrated hand/combination predictions from their
usefulness for team outcomes: whether opponents can answer, teammates can regain
control, and the team can finish efficiently. Good prediction alone does not
prove stronger play. Current legality-conditioned world proposals are support
models, not behavior-conditioned probabilities. Resolve that distinction and
the observer-history boundary before treating their frequencies as beliefs.

For new protocols, preregister the primary team-outcome measure, its uncertainty
threshold and the acceptable tradeoff with the other outcome before evaluation.
Compare against the frozen production heuristic, the candidate's initializer
and diverse opponents using mirrored deals, mixed teammate policies and multiple
training seeds. Confirm an unchanged selected policy on fresh, unopened games.
Do not interpret repeated development selection as an independent confirmation.

## How to use tactical measurements

Track bombs, teammate overcalls, retained combinations, immediate-finish choices
and declaration success to explain behavior. Do not reject a new strategy solely
because those frequencies differ from the heuristic. Inspect the associated
team score and win outcomes, especially in declaration and mixed-team contexts.
Neither a changed frequency nor a favorable correlation proves the mechanism.

The already registered studies used explicit tactical promotion gates. Preserve
their original results and failed decisions; do not relabel a failed study as a
success after changing its criteria. An existing candidate can enter a separately
registered outcome-focused comparison with new evaluation games. That is a new
test, not a rerun or reinterpretation of its opened final set.

## Immediate scope and next research step

The user subsequently authorized the [three-day staged program](ADAPTIVE_THREE_DAY_PLAN.md)
through November 29, 2026 at 16:47 KST. That program starts with a small
diagnostic and controlled pilot; only supported improvements receive longer
replication and training. It does not extend the original four learners below.

The four original learners keep their frozen sources and settings, with an
explicit user-authorized deadline amendment to November 26 **18:00 KST**.
Only their stop times changed; saved models, optimizer state and evaluation
conditions remain intact. Study13 completed under its original **13:46:24 KST**
budget and failed its performance gates; its protocol and results are preserved.
No new strategy has been trained or deployed by this policy clarification.

Before another run, test whether the bottleneck is the objective, preservation
loss or available actions; do not assume that copying the teacher more closely
will solve it. The next proposal should compare score-driven strategy selection
against a matched reference and use tactical frequencies as diagnostics.
Changing exchange, voluntary declarations, action-candidate coverage and learned
play/pass together requires a separately scoped design and budget; the current
learner still does not learn those other phases. Record those limits explicitly.

The user also requires capable bots to declare Small and Large Tichu. A separate
application change adds provisional declaration advice to botAction; this is a
heuristic capability, not a learned declaration head or an update to live runs.
Future declaration learning must include both call and decline choices, first-ten
visibility for Large, pre-first-play eligibility for Small and actual +/-200 or
+/-100 team outcomes. Forced call scenarios test play after a call; they do not
teach whether choosing that call was worthwhile. Include match score state and
teammate declarations in the eventual decision context.

No automatic promotion follows this clarification. Choose a deployment candidate
using the new protocol's independent team-outcome evidence and implementation
checks, not fidelity to earlier advice or training loss alone.
