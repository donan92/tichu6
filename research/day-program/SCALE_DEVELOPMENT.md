# Expanded-data full-match development, registered before fit results

The initial restricted-choice proxy did not reliably predict full-match strength.
The 65,536-game learner already freezes two seeds and epochs 1/2/4/8/16. Evaluate
**every saved snapshot at thresholds 10 and 20**, rather than selecting solely by
validation MSE or restricting to the best-looking training seed. This changes no
data-generation or learning conditions and consumes no final confirmation deals.

- Twenty expanded-data neural policies, original compact data reference and
  wider-selected compact policy (22 fixed policies).
- Retain one early neural reference if eligible on the completed `neural-wide`
  study: positive team mean margin and mixed win rate ≥50%; maximize team mean
  margin, breaking exact ties by lower original index. If none qualifies, omit
  that reference. This rule is set before opening the wider study's full results.
- For each policy, 256 mirrored team pairs and 128 mixed pairs, full 1,000-point
  matches. Fixed fresh namespaces `day-neural-scale-development-20261129:team`
  and `:mixed`; identical decks across policies. Counts never adapt to outcomes.
- Keep 128-pair durable chunks, exact pair IDs, core engine/feature/selector
  source parity and model hashes. Report all seed/epoch/threshold results,
  descriptive paired intervals and paired changes versus both compact baselines.
  This is development selection, not final confirmation or permission to deploy.
  Summarize the complete output with `summarize-development.mjs <private-output>
neural <new-summary.json> 0,1`; those two references are fixed at indices 0/1.

Queue behind **both** actual supervisor processes for expanded-data fitting/parity
and initial broader neural evaluation. A complete status file is insufficient
while its process is still alive. Reject PID changes, failed dependencies or a
dead incomplete dependency. Acquire 16 CPU actors only once both have exited
successfully; do not duplicate existing data/evaluation jobs. GPU use is confined
to the neural fitter; this full-match stage uses CPU actors.

Stage deadline is three hours after dependencies finish, capped at the global
training cutoff. Preserve all early models. If larger-data models still fail to
add reliable match strength, inspect continuation/distribution and full-action
selection error before another data or model-size increase. If promising, use
further development validation to choose the at-most-two final candidates.
