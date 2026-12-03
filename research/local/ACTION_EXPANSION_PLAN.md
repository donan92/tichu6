# Pass/bomb action expansion

## Frozen boundaries

Production and ongoing local training remain untouched. The existing independently
tested fe70f9f candidate did not establish win-rate improvement over ac978397:
50.39%, 99% interval49.78–51.00%. Keep that confirmation population closed.

All stages below require fresh UUID namespaces. Diagnostic outcomes may guide
research design, but are not a final performance test. Human tactical suggestions
are hypotheses, not mandatory strategy rules. Game legality remains mandatory.

## Stage1: opportunity diagnostic

Run `npm run bot:explore -- --rounds 2000 --actors 4 --hours 2`.
Export and hash the repository's bundled model and parameters; snapshot source.
Use1000 mirrored source pairs, cycling natural, forced Small and forced Large
contexts. Stress calls are legal engine actions, not natural declaration rates.
Both teams use the same frozen neural policy, with candidate-side observation
alternating between mirrored rounds. Distinct deals count1000, not2000 independent
deals. Natural and stress statistics must remain separate.

Observe only on-turn play/pass decisions. Offer legal pass alternatives to plays
and rank/straight-flush bombs that the current chooser did not offer. Exclude
off-turn interrupts, exchanges, declarations and recipient selection. Existing
automatic teammate passes with non-bomb alternatives are not covered yet.

Sample one state per action kind per observed team per pair by deterministic
min-hash before seeing outcomes. Sample one omitted bomb uniformly through hash
ordering; do not choose the bomb by its outcome. Continue both actions from the
same actual deal and policy to round end, including declaration scoring.
Save pair-level outcomes and public situation labels; do not export hidden hands.

Report actual team ROUND margin changes, beneficial/harmful counts and coverage.
Positive-only gains are hindsight quantities, not an achievable agent's expected
gain. Samples share deals and decisions: no move-level significance claim.
This first diagnostic does not estimate beliefs or demonstrate that public
information can distinguish beneficial changes. Lack of coverage is inconclusive.

## Stage2: public-information learnability

If stage1 finds beneficial cases with adequate coverage, build a separate fresh
dataset with audited public/own-hand features and legal alternative masks.
Compare A: pass expansion, B: omitted bomb expansion and, only after those
results, C: combined expansion. Include both beneficial and harmful examples.
Never train on hindsight-selected positive examples alone.

Use multiple hidden continuations consistent with public information as a later
comparison; current stage1 rollouts use actual hidden deals. Verify hidden-hand
permutation invariance of policy inputs. Audit wish, finishing, caller support and
special-card legality before any learned override reaches application code.

## Stage3: development experiments

Keep original neural weights as a reference. Use multiple training seeds and
frozen development deal populations to compare action expansion and preservation
strength. Compare old neural, engine heuristic and mixed/duo teammate settings.
Measure CPU generation, GPU fit, waiting time and peak memory before enlarging
compute. Abort invalid runs; retain inconclusive or negative results.

The diagnostic command does not train. The separate local runner now supports
`--action-space pass`: fixed card policy plus learned legal play-to-pass override,
public features, paired outcome data and expanded-policy match evaluation. It does
not yet learn omitted bombs or convert existing automatic passes into plays.
No strength improvement has been established by the functional smoke checks.

## Stage4: one independent confirmation

Select one candidate/configuration using development results. Freeze it before
opening a fresh49152-game confirmation. Keep current99% team superiority and
mixed/duo noninferiority gates. Do not reroll until passing, relax gates after
seeing results or claim human-game strength from synthetic matches.

## Stage5: release review

A passing confirmation is evidence for review, never automatic deployment.
Verify portable inference, engine legality, application policy paths and actual
Worker/reconnect behavior before a separately authorized release.
