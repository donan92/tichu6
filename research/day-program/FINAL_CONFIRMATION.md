# Independent confirmation and release contract

Prepared while only DEVELOPMENT results are available. **Do not generate or
inspect final outcomes before the training cutoff, 2026-11-30 03:46:55 UTC
(12:46:55 KST).** End-of-program deadline remains 06:46:55 UTC (15:46:55 KST).
No final result may be used to tune a threshold, weight, epoch or model family.

## Freeze before opening

- At most two eligible finalists, chosen on development evidence. Prefer the
  strongest eligible compact policy and strongest eligible neural/derived policy;
  if a family has no credible development candidate, omit it rather than force
  inclusion. Rank full-match team mean margin subject to mixed mean win rate
  ≥50%; use larger independent development populations over small pilot proxies.
- Freeze source/runtime and model artifacts with SHA256; record initialization,
  data groups, selection evidence, inference threshold and original incumbent.
- Preflight exact inference portability, all game-rule/hidden-information guards,
  CPU cost and local Worker compatibility. Ineligible candidates do not consume
  final data. Incumbent fallback remains `structure-gentle-declarations-v3`.
- Record a final manifest before generating its first pair. All models share
  the same prespecified deal streams within each comparison. Use absolute pair
  IDs and bounded durable chunks; a retry can only reproduce missing work with
  identical frozen inputs. Never reroll a bad final result.

## Fixed comparisons

| Comparison per finalist                              |        Mirrored pairs | Purpose                           |
| ---------------------------------------------------- | --------------------: | --------------------------------- |
| Three candidate bots vs incumbent                    |                 4,096 | Primary strength                  |
| One candidate + two incumbent teammates vs incumbent |                 1,024 | Mixed noninferiority              |
| Two candidates + one incumbent teammate vs incumbent |                   512 | Additional teammate configuration |
| Candidate team vs frozen v0.8.5 legacy               |                   512 | Opponent-style regression         |
| Incumbent team vs same legacy/decks                  | 512, shared reference | Paired regression baseline        |
| Finalist A vs B, if two finalists                    |           1,024, once | Direct selection comparison       |

Distinct final namespaces, separate from all training/development, are fixed in
the final manifest. Rotate individual/duo seats across pair IDs. Each mirror
swaps candidate team on the same complete deck stream. The authoritative game
engine runs each full 1,000-point match; do not substitute single-round results.
The archive-pruning wrapper is allowed only with its recorded parity evidence.

Bootstrap **whole mirrored pairs**, 10,000 resamples, seed 20261130, 97.5%
two-sided percentile intervals for each finalist. This is conservative for the
at-most-two primary candidate comparisons. Report full-match win rate and score
margin separately, with denominators and selected-policy/training-seed limits.
Do not call development intervals confirmatory or treat individual actions as
independent observations. Completed matches cannot tie; reject incomplete pairs.

## Adoption and tie breaking

1. Primary lower interval bounds must exceed 50% match win rate and zero mean
   score margin against the incumbent.
2. Both mixed configurations need observed win rate ≥50% and lower bound ≥45%.
3. Against legacy, paired win-rate change relative to the incumbent must have
   mean ≥−2 percentage points and lower bound ≥−5 points. Report score change too.
   A win rate merely above 50% against a weak opponent does not prove no regression.
4. No illegal action, private-information dependency, nonfinite result or runtime
   failure; acceptable actual local Worker cost and preserved timeout behavior.
5. If both finalists pass, prefer a direct-comparison winner only when both its
   win-rate and score-margin lower bounds exceed the neutral values. If superiority
   is unresolved, prefer lower measured Worker CPU cost, then the compact policy.
   State that tie-breaking reflects uncertainty/resources, not proven superiority.
6. If none qualifies, deploy/verify the best-supported incumbent and report the
   unsuccessful improvement honestly. Never weaken gates to claim completion.

## Release evidence required

- Integrate selected inference into the real server/practice bot path; keep
  `allowDeclarations: false` for human timeout takeover, all legality/wish/finish
  overrides, reconnection semantics, private-state projection and persistence.
- Match production inference to its frozen evaluated artifact. Version the policy
  and record its source/model checksum; raw human records/credentials stay ignored.
- Bump package + both lock roots + localized release note together; run release
  check, ESLint/type checks, full JS/UI/Python checks as applicable, formatting,
  build, and fresh local Worker authorization/reconnect/idle/full-flow suites.
- Main checkpoint/release commit and CI; backend `npm run deploy:server`, confirmed
  Pages build, both live versions/artifacts and minimal authorized live bot/reconnect
  smoke. Do not equate build success or a health response with verified new behavior.
- Preserve live room state and immediate DO code updates. No paid plan, permission
  expansion, production load test or domain purchase. Retain prior deploy IDs and
  exact rollback artifacts. Record physical-device and human-team validation limits.
- Update STATUS/results with actual checks, deployment evidence and limitations.
  Only then audit the full one-day goal and mark it complete. A checkpoint, research
  score, successful export, or queued deployment is insufficient.

## Execution and audit

`research/torch/confirm_day_final.py` refuses execution before the cutoff and
after the deadline. Before launching, save a private configuration with one or
two `finalists`, each containing an `id`, the exact evaluation `model` (nine
compact parameters or the existing neural specification), and absolute paths to
`selectionEvidence` and `preflightEvidence`. These reports must contain actual
development selection, inference parity, privacy/legality and local Worker
measurements; merely supplying a file is not proof those requirements passed.

Freeze a new runtime after the preflight checks with
`node research/day-program/freeze-final.mjs <new-private-runtime>`, from a clean,
committed `main` checkout. This captures all regular tracked files, including
the complete application adapter/model, clock modules, assets and dependency
locks; do not reuse the early research-only source list. It records the exact
commit and hashes and rejects dirty trees, other branches and existing output.
Ignored datasets, environments and credentials remain outside the snapshot.
Freezing code does not open final deals or authorize release.

Run from that immutable runtime with `--runtime`, `--config`, `--out` and
`--actors 16`. The runner freezes
the configuration, sources, artifacts and fixed comparisons before opening data.
It journals every 128-pair chunk with a checksum. An explicit `--resume` accepts
only identical inputs and intact chunks. A stale `running.lock` must first be
resolved by checking the actual process; never delete it based on elapsed time.
Unjournaled, missing or modified chunks fail closed for manual investigation.

Once status is complete, run that runtime's
`research/day-program/confirmation-analysis.mjs <output-directory> <report.json>`.
It checks chunk/aggregate correspondence and hashes, uses whole-pair intervals,
and reports all gates, including paired legacy regression and direct orientation.
An unresolved direct comparison reports `resource-tiebreak-required` for the
registered Worker-cost comparison. **Statistical eligibility never authorizes
release by itself.** Complete the release evidence above before deployment.

Runner and analysis unit tests use fabricated outcomes and a fake actor bridge;
they do not generate, inspect or consume any actual final deck stream.

## Minimal live behavior check

After the actual selected backend is deployed, `scripts/check-live-bot.mjs` checks
one owned room with one identity and five server bots, observes bot-card progress,
reconnects the same identity and confirms room cleanup. It checks the deployed
application/policy health before and after, excludes player-visible opponent
hands, and opts out of training collection. It reports observed snapshots rather
than treating every asynchronous state update as an acknowledged client action.
No load test is run on production.

Production requires the exact existing Worker origin in `TEST_API`, explicit
`ALLOW_PRODUCTION_SMOKE=true`, and an ignored `SMOKE_REPORT` destination. The
default target is localhost8795. Unexpected origins, credential-bearing URLs and
production without explicit opt-in are rejected before connecting. This check
does not replace final strength confirmation, frontend verification or device
testing. Preserve its report and actual process exit before claiming success.

Engineering68289 actually exited0 against local Worker41028 (subsequently stopped143): four observed bot
progress snapshots/ten cards, no stale retries, same-seat reconnect and owned-room
cleanup passed. Three endpoint/authorization rejection cases also passed. This
is local evidence only; the production smoke remains pending.
