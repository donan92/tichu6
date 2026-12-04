# Project status / resume point

## v0.8.57 release — December4

- GitHub email verification resolved push403. User approved deployment; releasec60331d updates package/lock/notes together. Prior386 unit +135 UI tests and local Worker flow retry passed; release check/lint/types/format/build repeated successfully.
- Worker a7f23a13-48e5-453f-81ab-094d07938aa4 deployed. Health confirms0.8.57 and unchanged neural-choice policy/protocol6. One owned-room smoke passed4 progress snapshots/4 cards, reconnect, zero stale retries and cleanup; no production load test.
- Pages eebc9e26-d5f5-4eb8-b799-b7268f933beb fromc60331d published. Live browser confirms0.8.57 header/footer, matching note and dismissal/focus restoration. Physical-phone and all-human-finished live scenario not separately exercised; dedicated local regression covers timing.

## Trick bombs, persistent selection and bot-only pace — December4

- Fixed GameControls hiding the play row during trick collection: rank/straight-flush bombs submit immediately, including from the collector; ordinary plays/pass remain unavailable. Shared engine already supports interrupting collection.
- Practice retains selected in-hand cards after pass, collect and other actions, like online snapshot reconciliation; removes submitted cards and still clears exchange/new-round drafts.
- Shared timing detects all non-bot seats having zero cards, not disconnected humans. Bot-only actions and collection (including Dragon) wait at most1s from persisted phase start; active-human trick5s and Dragon30s deadlines remain. Server action/load/reconnect/alarm scheduling and practice use the same condition. No game rules, bot policy, schema, version or deployment changes.
- Checks:386 unit +135 UI tests passed; focused12 engine/timing tests passed. Final clock adjustment adds elapsed-time gating to prevent scheduling from extending bot-only waits; focused timing passed afterward. Check/format/build passed. Real local Worker flow retry passed preparation, deadline/reconnect, Dragon, Dog cancellation, private admission and isolation checks; first run timed out observing offline pass at check-flow.mjs:241. No production test; physical-device UI not tested.

## Learned pass action mode — December3

- Added `--action-space pass` to the existing local pipeline/continuous/adaptive
  runner. Frozen card-base neural policy selects a play; a separately trained
  401-feature head compares that play with legal pass, overriding only when its
  predicted advantage exceeds fixed5 points. Existing automatic passes remain;
  declarations/exchange/recipients/off-turn bombs and omitted bombs are unchanged.
  No application policy activation, release or long training launched.
- Fresh paired round-outcome data includes positive and harmful passes, natural/
  forced Small/Large contexts crossing six caller seats, neural/incumbent mixtures
  and valid later-round score contexts. Continuations use fixed card base, not
  newly learned on-policy self-play. Input features inspect own/public information
  only; hidden deals are used solely to simulate outcome labels.
- Added pass-v1 dataset provenance and54-game deterministic replay audits,
  fixed-card-base hash checking and split/deal checks. Existing cards mode remains
  default. Keep both candidate.json and card-base.json for expanded inference.
  Full-match actors now explicitly evaluate neural-pass; promoted head carryover
  preserves card base. Independent bot:confirm recognizes this composite policy
  and compares it against original neural baseline, with separate confirmation ID.
- Actual MPS single pipeline9960 completed128 TRAIN/64 validation rounds, JS parity
  and48 matches. Updated two-cycle MPS continuous/adaptive79046 exited0 at cycle-limit
  (local-d0aff429996344c18677f45f886ea9db): each128/64 rounds and48 matches; expanded
  actor kind, unchanged ac978397 card base and MPS device verified. These functional
  smoke results do not establish strength; no candidate was promoted.
- App check and383 unit+130 UI passed59137; its format stage raced with editing the
  new test file, then final format/build72917 passed. Five final focused JS tests
  passed including legal actual overrides, neutral-policy trajectory, dataset
  replay/stress/later rounds, hidden-hand proxy and mandatory wish. Python full
  364 passed/5 environment skips, plus16 focused tests after adding pass-parent
  carryover coverage. Final83489 passed365 with5 environment skips, plus
  Ruff/format/syntax. Production unchanged.

## Bounded autonomous training experiments — December2

- User requested automatic evaluation/iteration without repeated agent review.
  Added opt-in continuous `--adaptive`: preregister baseline, higher learning
  rate/no preservation, and lower rate/strong preservation settings; after two
  consecutive nonpromotions advance, retain successful settings, stop at
  stagnation after schedule exhaustion. All normal time/disk/failure limits remain.
- Existing promotion gates stay fixed. Per-cycle gate explanations, next decisions,
  settings and automatic summary.md/series.json are saved. No LLM/API calls,
  independent-confirmation reuse or automatic deployment. This controls existing
  card-ranker training only; pass/bomb expansion fitting remains future work.
- Real MPS smoke72579 exposed unsupported preservation weight1/3 in historical
  teacher loss. Preserved the old loss's registration boundary; schedule now uses
  supported weights0/1/4 and CLI restricts to them. Added actual-loss compatibility
  regression. Failed run retained; corrected three-setting smoke18828 exited0.
  Series local-d094cef746b14f9a83e991a3f9362475 actually completed all three MPS
  settings (weights1/0/4), JS parity and144 full smoke games, then stopped at
  stagnation. Automatic decision logs and summary.md verified.
- App check/test/format/build58614 passed379 unit+130 UI. Python62841 passed361
  with5 environment skips; Ruff/format/syntax and final focused validation passed.
  Production and user's active training were not modified.

## Pass/bomb opportunity exploration — December2

- Added bot:explore CLI, frozen bundled-model/source export, bounded four-worker
  counterfactual runner and private per-pair records. Compare legal pass/omitted
  on-turn bomb against baseline from same state through round end. Public/own
  information enumerates actions; actual hidden deals supply diagnostic outcomes.
  No training, policy override or release. See research/local/ACTION_EXPANSION_PLAN.md.
- Pilot99243 completed24 rounds. Initial2000-round66034 completed but declaration
  kind/caller seat were coupled; retained and excluded. Corrected36525 completed
  fresh2000 rounds across all caller seats in each declaration kind:
  opportunity-9cc836c099974f91ae9d8d77f5738475. Natural pass238/672 beneficial,
  bombs177/491 beneficial; mean round-margin changes−6.80/−28.47. Stress cases
  separately reported. No claim of achievable learned improvement.
- Decision: retain baseline; next phase is separate pass-only/bomb-only public-
  information learnability experiments with fresh data, not blind overrides.
  Expanded-policy fitting is not implemented. Full evidence/scope in
  research/local/ACTION_OPPORTUNITY_RESULTS.md; raw artifacts remain ignored.
- Python357 passed/5 environment skips, Ruff/format/syntax. Five focused JS tests
  passed including caller-seat rotation and hidden-card invariance; first full
  suite377 unit+130 UI passed; final42883 passed379 unit+130 UI, check/format/build.
  User then requested autonomous evaluation; bounded adaptive schedule work follows.

## User-run independent model confirmation — December 2

- Added `npm run bot:confirm -- --series <directory>`: snapshots the current
  completed/promoted champion and the series' original baseline, verifies model/
  reference/source hashes and uses fresh confirmation namespaces. No fitting,
  source activation, series mutation or deployment. Default4 actors to limit
  competition with ongoing16-actor training;24-hour deadline.
- Full plan fixes8192 team pairs and2048 pairs in each mixed scenario, totaling
  49152 complete games across candidate/reference and mirrored seats. Existing
  99% team superiority/mixed noninferiority gates remain unchanged. Reports
  confirmation.json and terminal verdict; smoke never confirms improvement.
- One full output directory per candidate/baseline hash pair prevents easy repeated
  rerolling. Interrupted output is retained without success; automatic resume is
  not implemented. Repeated different-candidate tests still require multiplicity
  caution. These synthetic results do not establish human-team strength.
- Actual48-game smoke11810 exited0 against fe70f9f37263792f candidate and
  ac97839765f1849c baseline using the frozen series runtime. Production and active
  training were untouched; no full confirmation launched. Seven focused tests
  passed for original-baseline selection, integrity, no-write dry run, no reroll,
  immutable series and incomplete-output rejection. Check/test/format/build21291
  passed374 unit+130 UI; Python24567 passed355 with5 environment skips, plus
  Ruff/format/syntax. Final seven focused tests also passed after CLI summary edits.

## Semi-batch local training pipeline — December 1

- Added opt-in `--pipeline --chunk-games 4096`, compatible with continuous mode.
  Validation is generated first; audited TRAIN chunks then use one-chunk CPU
  lookahead while MPS fits the current chunk. Network and AdamW state persist
  across chunks; actor parent remains fixed for the cycle. Final matches run
  only after all chunks, selecting the best validation checkpoint.
- Dataset integrity/parent/deal-disjointness checks remain active, including
  cross-chunk duplicate rejection. Memory remains bounded to a current TRAIN
  chunk plus validation; pending data is on disk. Producer failure propagates;
  consumer failure/interrupt cancels and joins generation. No incomplete chunk
  can be selected. Disk headroom checked before each chunk; no existing run edited.
- Each chunk receives up to the configured epochs, so update order and validation
  selection frequency differ from whole-dataset fitting. This is not a measured
  strength/speed improvement. CPU-bound generation can still leave the GPU idle.
- Actual MPS pipeline80724 exited0: local-4c77eadeebf148b88c82be41344707bd,
  64 validation rounds + two64-round TRAIN chunks, two GPU epochs, JS parity and
  48 full matches. Second generation started before first candidate export;
  timestamp evidence saved in overlap-observation.json. Candidate remained the
  first chunk's lower-loss checkpoint; smoke correctly declined review.
- Python full suite347 passed/5 environment skips; final focused suite17 passed
  including added remainder-partition test. Ruff/format/syntax passed. Full app
  check/test/format/build27744 passed374 unit+130 UI. No release or long run
  launched; production policy unchanged. See research/local/README.md for invocation.

## v0.8.56 release — November 30

- User approved deployment. Release9b44eb0 includes responsive seat/pile separation, latest per-player combinations, compact score inputs and calculator John Doe defaults. Release notes/package/lock updated together; check/format/build passed after version bump. Prior374 unit +130 UI tests passed.
- Worker4fa90b6c-ed07-4419-93c8-51c2a89aec89 health confirms0.8.56 with unchanged policy/protocol. One owned-room smoke passed5 progress snapshots/5 cards, reconnect, zero stale retries and cleanup.
- Pages925ad9ae-9c5f-4917-b5c8-eadade0ede01 from9b44eb0: live browser confirms0.8.56, new note and modal close/focus restoration. Actual phone Safari verification remains outstanding. No production load test.

## Responsive table layout audit — November 30

- Reproduced desktop player panel covering the played-combination caption. Replaced absolute seat/pile positioning with three reserved grid rows across desktop, tablet and mobile. Metadata and multi-row plays can increase height without overlap. Replaced height-contained card sizing with inline-width sizing so the pile does not collapse or clip growing content.
- Local practice browser checks at320/390/600/768/850/851/1024/1440px found zero seat/pile intersections and body scroll width equal to viewport width. Captured desktop, mobile and tablet examples; score dialog opens/closes and restores trigger focus. Screenshots: /tmp/tichu6-ui-audit/. This was a gameplay-layout audit, not complete coverage of every lobby/utility/authorization state or physical Safari devices.
- Full374 unit +130 UI tests passed. Check, format and build passed. No version change or deployment.

## Calculator default player name — November 30

- Calculator declaration defaults now use John Doe, John Doe 2, etc., preserving case-insensitive uniqueness. Existing records and game nickname defaults are unchanged, per user clarification.
- Check, 130 UI tests, format and build passed; the preceding full suite passed 374 unit tests. No version change or deployment.

## Current-trick player combinations — November 30

- Player panels now show each player's latest public combination in the current trick beside bot/call/starter metadata. Pass badges remain independent; a new trick or preparation phase clears the labels. Uses existing public logs and localized combination descriptions without protocol or persistence changes.
- Local 390px browser verified six distinct last-play labels and no panel horizontal overflow (117px client/scroll widths). Physical mobile devices remain unverified. Regression covers repeated plays, passes, translation, trick collection and clearing.
- Validation: check, 374 unit + 130 UI tests, format and build passed. Initial sandbox Unix-socket denial resolved with local-test permissions. No version change or deployment.

## Compact score-entry UI — November 30

- Moved ± into the left input shell with44px touch target. Both score fields now use64px equal-height shells; automatic opponent score has distinct styling and an Auto label. Removed button from input label, shortened hints and reduced declaration spacing.
- Check,374 unit+129 UI tests, format and build passed. Subsequent CSS-only label specificity/direction fix verified in390px browser: both input tops299px and heights64px. Physical iPhone keyboard remains unverified. No release or deployment.

## v0.8.55 release — November 30

- Approved release5aada76 updates package/lock/notes together. Prior374 unit+129 UI tests passed; release check/lint/types/format/build repeated successfully.
- Worker283506f4-fd1d-46cd-bbb6-b17e6fd76e83 deployed; health confirms0.8.55 and unchanged bot policy. Owned-room smoke passed4 bot progress snapshots/17 cards, reconnect, zero stale retries and cleanup.
- Pages19da924f-b839-4ba9-a99e-7632684ab849 from5aada76 published. Production browser confirms0.8.55, numeric inputmode and17→15 with opponent185 on blur. A transient blank page during rollout resolved on reload. Actual iPhone keypad remains unverified.

## Numeric offline score entry — November 30

- Card point input requests numeric mobile keyboard, filters nonnumeric text and provides an explicit ± button. On blur/Enter/save it rounds to the nearest five and clamps to-25..225; typing stays unchanged until completion. Opponent points stay automatic; empty input cannot save.
- Added UI coverage for17→15,18→20 on submit, negative sign, range cap, blank input and inputmode. Check,374 unit+129 UI tests, format and build passed. Actual iPhone keyboard appearance remains unverified. No release/version change or deployment.

## v0.8.54 release — November 30

- User approved deployment. Release c4ab1bc includes beginner guide and utility/scorekeeping improvements; package/lock/release notes updated together. Prior374 unit+128 UI passed; release check/lint/types/format/build repeated successfully.
- Worker13103c43-eeca-4465-96cf-3fa8c6768cb8 deployed; uncached health confirms0.8.54 and unchanged bot policy. One owned-room smoke passed4 bot progress snapshots/17 played cards, same-seat reconnect, zero stale retries and cleanup. No production load test or state reset.
- Pages954292c2-444b-4426-b9c1-d801bad01685 fromc4ab1bc published. Production browser verified0.8.54, collapsible utilities,18-lesson guide lazy loading/dismissal/focus restoration. Physical-device touch testing remains unperformed.

## Beginner guide and utility cleanup — November 30

- Replaced the large home utility promotion with the shared GuidePanel disclosure. Calculator stores the newest 30 game books for seven days from creation, prunes on load/save and every 30 seconds while open. Legacy undated books receive a persisted migration timestamp. Edits do not renew retention; closed browsers clean up on next calculator visit. Per-book round cap remains200 to preserve score history.
- Left card points automatically derive right points as200 minus left; invalid/non-five-point values cannot save. New nickname defaults to john (saved names preserved); calculator callers default to john/john2/etc. Editable names and existing authorization remain unchanged.
- Replaced the old rules/connection accordion with an18-lesson beginner guide using actual card assets, EN/KO text, contents, previous/next, touch swipe, native dialog dismissal and focus restoration. Quick combination reference remains. See docs/BEGINNER_GUIDE.md and docs/OFFLINE_SCOREKEEPER.md.
- Validation: check,374 unit+128 UI tests, format and build passed. Initial unit run hit sandbox Unix-socket EPERM; rerun with local-test permission passed. Local390px browser verified home disclosure, default name, guide contents/rank artwork/navigation/dismissal/focus, calculator creation and125:75 auto-fill. Physical-phone touch checks remain unperformed. Build retains existing large practice-runtime chunk warning. No version bump, server change or deployment.

## v0.8.53 release — November 30

- User approved deployment of offline scorekeeper and faster bot passes. Release notes and package/lock versions updated together. Prior full validation373 unit+126 UI passed; release check/types/lint/format/build repeated successfully.
- Backend deployed as f5b437a6-2ab9-4332-9faf-209b1cce3abc. Uncached health matches0.8.53 and unchanged neural-choice-c0d2b139ff363bf5-t5-v1 policy. Owned-room smoke passed4 progress snapshots/7 bot cards, same-seat reconnect, zero stale retries and cleanup. No state reset or load test.
- Pages58d32bab-5e53-4dba-807c-5b57d14fd06c from12806cc published. Production browser shows0.8.53, correct release note, modal focus restoration and lazy-loaded utility screen. Server and frontend verified; physical-phone checks remain unperformed.

## Offline scorekeeper — November 30

- Implemented approved navy/gold mobile design: home utility entry, utility list, team/target setup, score board and round editor. Supports settled card totals, triple victories, Small/Large declarations, earlier-round edits, local resume and confirmed deletion. Lazy-loaded, no game server or nickname required.
- Local-only versioned storage, bounded20 books/200 rounds; malformed data is not overwritten and save failure keeps editor open. All copy uses existing flat English/Korean keys. See docs/OFFLINE_SCOREKEEPER.md for limits (no offline cold-start/PWA guarantee, no cross-tab merge or server backup).
- Browser checks at360/390px and1024px: entry, creation,120:80 recording, edit with Small success to220:80;360px document width equals scroll width. Not physical iPhone/Galaxy verification. Focus returns to page heading and home entry; drafts/deletion require confirmation. Validation passed: check (ESLint/frontend/server types),373 unit+126 UI tests, format and build. Initial sandbox Unix-socket denial resolved with local-test permissions. No release/version/deployment.

## Faster bot passes — November 30

- Reduced shared bot pass wait from5s to1s from turn start, including extended deadlines. Server and local practice share the same clock helper. Trick completion and Dragon collection remain5s; ordinary bot actions unchanged.
- Updated server boundary regression to check999ms/1000ms; retained Dragon14999/15000ms regression. Validation passed: check,370 unit+122 UI tests, format and build. Initial sandbox Unix-socket denial resolved by rerunning local tests with socket permissions. No deployment or version change.

## Continuous local training — November 30

- Diagnosed user run local-f3132cb3cc484d0d91948b30634e6f3f: completed the
  fixed65536/8192-round experiment and all8 epochs, not a timeout or early stop.
  Team win rate49.49% against frozen parent;99% interval48.24–50.68%, so improvement
  was not established and review eligibility was false. Original output preserved.
- Added opt-in `--continuous`: fresh data/validation/matches each cycle, frozen
  source snapshot for the entire series, full-gate-only local champion carryover,
  explicit series progress/history, bounded wall time/cycles and disk headroom.
  Failed, interrupted or timed-out partial cycles never promote; completed output
  is retained. No automatic retry, optimizer resume, deployment or LLM/API calls.
- Repeated-cycle evaluation is adaptive research selection, not independent final
  proof. Fresh confirmation remains necessary before release. Smoke/quick cannot
  promote. The current model/action space is unchanged; more runtime alone does
  not guarantee improvement. See research/local/README.md for120-hour command.
- Actual two-cycle MPS smoke30960 exited0; series local-ab5d070977d449a19eb973b97497904f
  ended at cycle-limit, each cycle completed128/64 generated rounds, GPU fit,
  JavaScript parity and48 full matches; neither promoted. Parent carryover and
  source snapshot worked across both real cycles. Champion acceptance/rejection,
  fresh namespaces, disk/time/error/interrupt exits are covered by focused tests.
- Check/test/format/build64617 passed370 unit+122 UI (sandbox socket restriction
  on the first test attempt resolved with local-test permissions). Python full
  suite83131 passed340 with5 environment skips, Ruff/format/syntax; final focused
  suite passed10 including the added interrupt case. No120-hour training run or
  deployment has been launched. Production remains0.8.52.

## Local training CLI — November 30

- Added `npm run bot:train` and `research/local/README.md` (Korean). Fresh UUID
  TRAIN/validation/test populations, exported bundled starting model, source/lock
  snapshot, CPU actors, MPS/CPU warm-start, preservation loss, validation early
  stop, JS portability and fixed held-out full-match comparison. No LLM/API,
  historical private artifact or date cutoff required. Only ignored output files
  are written; no source activation/deployment. `--status` reads saved progress.
- Mixed/duo evaluation compares candidate and parent with the same teammates and
  opponent, using paired win-rate change rather than a misleading50% threshold.
  Smoke/quick profiles cannot recommend review. Full results are review candidates,
  not production approval; repeated-run selection needs new confirmation.
- Actual MPS end-to-end28677 exited0 (128 TRAIN/64 validation rounds,710/360 choices,
  JS parity and48 full matches). CPU fallback33003 exited0 (702/359 choices,
  same stage counts). Both smoke reports correctly declined promotion. No long
  training was launched. Current production remains0.8.52 unchanged.
- Check/test/format/build69272 passed370 unit+122 UI; Python70628 passed335 with
  five environment skips, Ruff/format/syntax. Final6048 passed all5 focused Python
  tests (including snapshot locks) and repository format; no runtime tests remain
  pending. Current runner targets macOS memory APIs;
  CUDA/Linux and interrupted optimizer resume are not implemented. Interrupted
  data/models remain preserved and reruns create a new directory. Future model
  research priorities: opponent diversity, legal action coverage, declarations
  and public-information belief modeling; these are not claimed implemented here.

## Completed one-day model improvement and production release — November 30

- **Goal completion evidence (Nov30,13:22 KST):**0.8.52 is live. Final selected
  policyneural-choice-c0d2b139ff363bf5-t5-v1 passed all fixed gates; no post-final
  tuning. Worker5939f9e9-3a5d-4edf-8c77-525a457e6bac from d5d4e2a; Pages
  8395091a-16de-4054-b3c8-1441675a0c66 from0475bdc61019e4cf5545437c09d0e2202c62c35d.
  Actual production smoke75675 passed bot progress, same-seat reconnect and
  owned-room cleanup. Pages verification13214 exited0: all4 JS/CSS assets on
  each public/canonical origin byte-match the local release, including lazy model.
  Browser displayedv0.8.52 and correct Korean release note; modal close restored
  focus, no observed console errors, temporary tab closed. Final health matches.
  Release CI Verify46352339679/Python46352339693/Pages46352338839 all succeeded;
  backend checkpoint CI also succeeded. No live state erased or paid service added.
  Full evidence: FINAL_RESULTS.md, final-confirmation-results.json,
  release-0.8.52-verification.json. Original failed compatibility run remains
  sealed; corrected same-deal replay and final61071 actually exited0. All learning
  and final actors finished. Keep final populations closed. No further automatic
  tuning planned. Physical-phone/human-team/production-load limits remain explicit.
  Future improvements need a fresh study; current production does not need a
  pending merge or deployment. Older entries below are chronological history.

- **Backend0.8.52 deployed and behavior verified:** deployment90733 exited0,
  Worker version5939f9e9-3a5d-4edf-8c77-525a457e6bac; startup50ms, upload682.33KiB
  gzip. Live uncached health reports0.8.52/neural-choice-c0d2b139ff363bf5-t5-v1.
  Owned-room smoke75675 exited0: one identity/five server bots, four progress
  snapshots/ten bot cards, same-seat reconnect, zero stale retries, cleanup passed.
  Existing room storage preserved; no production load test. Backend checkpoint
  d5d4e2abff22c99af0209763ce277ef61be485a4. Pages remains unverified until the
  following publication and live asset/UI checks. Original rollback Worker
  version3795eb9c-9bac-42dd-aacb-99638d2b566c retained. Goal still active.

- **0.8.52 release checks complete:**30781 check/release notes,368 unit/122 UI,
  format/build all exited0; actual Worker flow36784, idle63628, lounge77859
  exited0. Lounge covers100/101 identities,20/21 room races, seat/spoof/privacy,
  bot progress and full-capacity reconnect. Dependency audit:0 vulnerabilities.
  Exact release binding matches selected raw model, packed values, coefficients,
  threshold and policy ID. Practice chunk remains lazy (~649 KiB gzip); build's
  size warning retained. No production performance or physical-phone claim.
  Next: save skip release checkpoint, deploy backend and verify live bot/reconnect,
  then publish Pages and verify its canonical release assets/version.

- **Final confirmation passed (Nov30,13:12 KST):**61071 actually exited0;
  all27,648 full matches/13,824 mirrored pairs complete, frozen analysis passed.
  Exact replay of44 earlier chunks/11,264 matches passed before analysis.
  Both finalists eligible; direct comparison selects neuralc0d2b139…threshold5.
  Incumbent comparison8,192 matches:80.20% [79.30,81.08]97.5%, margin+308.61
  [301.34,315.77]. Mixed61.67%, duo73.34%; direct compact72.51%; legacy guard
  passed. Model/source/threshold unchanged. See FINAL_RESULTS.md, aggregate JSON
  and compatibility amendment. Final population closed; no further tuning.
  Preparing0.8.52 with model and practice loading changes. Next: release checks,
  fresh local Worker suites, skip checkpoint/backend deploy, actual bot/reconnect
  smoke, then Pages and live asset/version verification. Not yet deployed.

- **Final runner compatibility failure (Nov30,12:52 KST):** actual55631 exited1,
  frozen legacy opponent selected an illegal Dog recipient in first legacy chunk.
  Original runtime/output retained; failure receipt seals44 completed chunks,
  5,632 compact-vs-incumbent mirrored pairs. No scores/partial analysis inspected.
  Current engine/candidate models unchanged. Research-only legacy adapter changes
  only currently illegal Dog/Dragon recipient; baseline.js remains byte-identical.
  All-seat legality/purity test and24 separate synthetic full matches passed65833.
  See FINAL_COMPATIBILITY_AMENDMENT.md: same config/namespaces/counts/gates in a
  new frozen runtime/output, with mandatory exact replay of every completed chunk
  before analysis. Original failure is not a pass or an additional sample.
  Full checks: check passed; initial43601 hit a sandbox Unix-socket EPERM,
  corrected environment run29169 exited0 with368 unit/122 UI, format and build.

- **20-hour review / final launch prepared (Nov30,11:46 KST):** clean main
  9fb891598bbad8987b5957164409d2ead03800c6 frozen with737 tracked files.
  Verify46337531668/Python46337531722 passed. Private configuration-v2 SHA256
  e1befe0f47df390fee7ef52df43995d765bdd7a0aafacdcd8055b0e21190786d and all
  nested source/evidence hashes verified; fixed13,824 mirrored pairs/27,648
  matches. One-shot wrapper actual session55631/PID61665 is alive and waiting
  for03:46:55 UTC; heartbeat final-launch-status.json. It runs frozen confirmation
  with16 actors, then frozen analysis; never automatically activates or deploys.
  No final deals opened. Memory free89%, swap0; no artificial resource allocation
  while awaiting the registered window. Keep private runtime-final-confirmation
  immutable. Do not start a duplicate or reset final-confirmation output.
  Fresh provider read corrects an earlier ordering mistake: Worker deployments
  list is chronological, so current deployment is c96583cc-ba40-4183-b4e6-6348be357254,
  version3795eb9c-9bac-42dd-aacb-99638d2b566c at100% (Nov28,17:19 UTC), not the
  first Nov27 list entry. Pages remains466579f7-dd71-44b8-b01b-99ceeba91fc3 from
  9190e90f…v0.8.51. Health via curl returns ok/protocol6; Python urllib received403,
  so no outage or authentication failure inferred. Actual release still pending.

- **Finalist preparation (Nov30,10:52 KST):** compact b080c536… and neural
  c0d2b139…threshold5 remain the two development-qualified finalists. Final deals
  unopened; fixed cutoff12:46:55 KST and deadline15:46:55 unchanged. Source audit
  found four obsolete neural-related hashes in the older standalone compact
  preflight; compact policy itself was unchanged. Repeated the compact local DO
  preflight with all30 current sources: preparation25992/warm29246/restored25188
  actually exited0, both Workers6174/49130 stopped143.90 fixtures/2,148 requests
  passed, ordinary p95 1/1ms, dense5/5ms, overall max8/8ms (local elapsed only).
  New compact-final-freeze-preflight.json preserves both phases. Private
  finalist-configuration-v2.json changes only that preflight evidence reference;
  original config/evidence preserved. Neural preflight source hashes all match.
  Latest main1f7d248 Verify46334267198/Python46334267185 passed; Pages-skip is not
  a release. Next: clean main freeze, then original-window final confirmation.

- **Fresh-policy study closed without promotion (Nov30,10:39 KST):** supervisor3006
  actually exited0; all45 screen/15 replication cells, data/fit/portability and root
  artifacts sealed. Independent36,864 full matches+3,072 stress rounds: retained
  student5 team80.47%, selected81.15%, matched preservation81.02%. Selected paired
  margin+3.74 [−1.43,8.82]99%, win+0.684pp [−0.195,1.526]pp: both required positive
  lower bounds fail. Mixed61.18% vs61.47%, duo70.65% vs70.36%; preservation-specific
  benefit unestablished. No extra pairs, alternative model or threshold adjustment.
  Current student5 remains preferred neural finalist. See POLICY_ITERATION_RESULTS.md.
  Fixed development experiments are closed; do not open final deals before03:46:55
  UTC/12:46:55 KST. Next: freeze eligible compact+student5 and complete final
  confirmation/release within original06:46:55 UTC deadline. Production still0.8.51.

- **Fresh-policy screen closed; independent replication active:** all45 cells,
  18,432 full matches+4,608 diagnostic rounds complete. Registered margin ranking
  selectedindex1,rate3e-6/seed202612051/anchor0/epoch2. Team mean311.32 vs reference
  306.19; team win80.08% vs80.27%, mixed60.74% vs61.72%, duo72.66% vs74.02%.
  These screening outcomes establish no improvement. Fixed separate replication
  compares reference/selected/matched anchor1; no switching to another screen
  candidate if it fails. Threshold5, sample sizes and gates unchanged. Full report
  preserves all nine policies. Actual3006 still running, no adoption or final deals.
  Audit checkpoint33660 check/test/format/build exited0 (366 unit+122 UI); Python
  331 passed/5 environment skips. Main2cdb3a4 contains MPS fit evidence.

- **Cross-experiment initial-deal separation passed (Nov30,about10:17 KST):**69673
  actually exited0. Current65,536 TRAIN deals overlap0 with nine explicitly
  catalogued completed validation datasets totaling67,332 deals (including this
  run's8,192). Catalogue covers known program validation/engineering roots at
  dataset depth1/2; not a claim about every historical file or later game state.
  All compressed shard hashes, counts, unique IDs/deals and existing audit-manifest
  seals checked. No final population generated/read. Four negative/control tests
  cover old-validation leakage, same namespace, corrupt/unsealed data and duplicate
  deals. Full Python32285 exited0:331 passed/5 environment skips, Ruff/format/syntax
  passed. Actual game screen continues under3006; no extra candidate or changed gate.

- **Fresh-policy fit complete, game screen active (Nov30,10:04 KST):** validation
  8,192 rounds/44,893 choices/158,760 rows completed in508.238s and audited;
  combined TRAIN/validation73,728 rounds/405,771 choices/1,435,127 rows. Every
  shard/count/finite-row audit passed; exact initial-deal overlap rejected by fit
  loader, four complete source games per split replayed (not every game).
  MPS fit child exited0, all17 exports/2,176 JS/Python vectors passed. Useful
  tensor cache2.44 GiB, peak RSS3.59 GiB/MPS2.48 GiB (unified memory overlaps),
  no swap.16 snapshots completed; only eight epoch2 candidates enter fixed screen.
  Initial validation loss0.093034 vs best0.092993 is diagnostic, not win evidence
  or an adoption decision. Threshold remains5; diagnostic threshold outputs are
  not extra submitted candidates. CPU16-actor screen now active under3006; parent
  root phase still saysfit during evaluation, so inspect screen/status.json.
  Main3e8cdbb contains the completed hour/duplicate-suit evidence; no release.

- **One-hour local bot soak completed (Nov30,09:58 KST):**53134 actually exited0,
  Worker43600 stopped143;3,601.115 active seconds,100 identities/20 rooms/100 bots,
  125 rounds/6 matches,240 same-identity reconnects,4,800 observer reselections,
  4,120 submitted actions,106,755 snapshots,0 stale retries,min1,026 observed
  revisions/group. All190 frozen runtime/config/model sources unchanged and in
  checkpoint5cc110c; report+manifest hashes and actual exit receipt sealed.
  Public student5-bot-soak-results.json records full aggregates. Local engineering
  only, not production capacity/quota or strength proof. Validation generation
  reached4,160/8,192 while training3006 remains live; no new model ranking yet.

- **Fresh TRAIN audit complete (Nov30,09:55 KST):** supervisor3006 has completed
  65,536 training rounds in4,045.944s,360,878 choices/1,276,367 candidate rows;
  manifest/shard audit passed. Separate8,192-round validation generation is active.
  No full fit or new game-ranking result yet. Duplicate-suit checks76885 actually
  exited0:check,366 unit+122 UI,format/build passed. One-hour v3 soak still live;
  no completed report claimed. Main remains5cc110c before evidence checkpoint.

- **Duplicate-suit engineering coverage (Nov30,09:50 KST):**78988 actually exited0;
  144 legal18-card hands (six8-rank ranges×four suits×six seats, both physical
  copies plus Mahjong/Phoenix) reconstructed through real deal/exchange. Original
  frozen unoptimized calibration oracle and bundled student5 matched every action,
  state purity and legal act passed, all source hashes unchanged.105–115 enumerated
  legal options/hand; app p9534.19ms/max48.81ms under concurrent16-actor load,
  not Worker billing or match-strength evidence. Full report/receipt preserved.
  No additional tuning/selection and no product-source change.

- **18-hour review (Nov30,09:46 KST):** handles3006/53134 confirmed live throughout
  the44-minute monitored wait. Fresh TRAIN57,472/65,536 rounds at3,546s; validation
  still queued, no new model score yet. Generator uses1,514% CPU (16 actors),
  about1.74 GiB RSS; system free88%, swap0, disk617 GiB available. Budget remains
  viable; original12:46:55 training cutoff/15:46:55 release deadline unchanged.
  Local100-identity/100-bot soak has actually run48 minutes without reported error,
  but its exit/report still pending. No final deals or deployment. Best qualified
  neural remainsstudent5; wider study remains rejected. Main5cc110c pushed;
  Python46326366644 and Verify46326366653 passed (Pages-skip is not release).

- **Release smoke and preparation-test correction (Nov 30, about08:59 KST):**
  new single-owned-room check68289 actually exited0 on local Worker41028 (stopped143):
  four bot-progress snapshots/ten cards, same-seat reconnect, cleanup and version
  checks passed. Three endpoint/authorization guards reject before connection.
  Production smoke remains pending. Full66930 failed one existing lounge test:
  its "all pending humans" fixture actually used one human+five bots; alarm resolves
  preparation then permits a bot's valid Small call in play. Initial suspicion of
  human automatic wagering was incorrect; shared botAction never declares during
  exchange and dueAction disables voluntary play declarations. No product code
  changed. Fixture now really seats six humans, preserving the zero-call assertion.
  Targeted preparation/human-timeout tests passed; full75606 actually exited0:
  check,366 unit+122 UI,format and build passed.
  Paused v2 soak62599/Worker26033 for investigation, both actual143; no hour-pass
  claimed. All recorded application hashes unchanged. Fresh v3 hour53134 runs on
  Worker43600, new local persistence and source manifest. Training3006 unaffected.

- **Operational soak correction (Nov 30, about08:51 KST):** source review showed
  hibernation heartbeat does not renew the intentional30-minute user-idle clock.
  Stopped preliminary hour-run33557 and Worker28958, both actual143, before
  observer expiry; no pass claimed. Runner now models active spectators reselecting
  their room once/minute, skipping match recreation. Product idle policy unchanged.
  Revised one-hour62599 runs on dedicated Worker26033/fresh v2 persistence with
  frozen source manifest. Full16942 check/test/format/build passed366 unit+122 UI;
  revised script additionally passed ESLint/format. The local synthetic pilot
  remains valid only for its120-second scope. Main527c65a Verify46324453729 and
  Python46324453711 passed. Fresh-policy supervisor3006 continues unchanged.

- **Last fixed fresh-policy iteration started (Nov 30, 08:47 KST):** engineering
  47966 actually exited0;2,048 TRAIN/256 validation rounds audited, all five portable
  models passed640 parity vectors, MPS fit completed. Actual collection171.714s;
  registered1.3×forecast7,143.3024s plus5,400s evaluation reserve fit the03:16:55 UTC
  completion cap. Receipt sealed before launching full supervisor3006. Full run
  uses65,536/8,192 rounds, exact frozen94 sources, same student5 threshold5 reference,
  fixed eight final students and unchanged gates. No scope/budget relaxation.
  One-hour bot-heavy local soak33557 also started on dedicated Worker28958 with
  separate fresh persistence, source-hash manifest and100 server bots; still pending.
  Earlier pilot Worker34102 actually stopped143. Full JS checks16942 running.
  Replay/source documents will be checkpointed, no version change or deployment.

- **Exact student replay completed (Nov 30, 08:44 KST):**11741 actually exited0;
  12,288 full matches+1,024 diagnostic rounds,17,041,510 exact actions in482.92s,
  16 actors,2.35 GiB peak RSS. Report copied and exit receipt sealed; candidate
  application evidence now complete. No new strength data or final deals.
  Fresh-policy engineering47966 now generates2,048/256 rounds using frozen94-source
  runtime; full iteration still conditional on measured forecast. Local bot-heavy
  pilot98316 exited0:100 identities,20 rooms,100 server bots,120s,20 owner reconnects,
  172 action submissions,0 stale retries,4,370 snapshots,min38 revisions/room.
  No full round/match ended in this short pilot, so continuation requires a longer
  run. New local-only soak script validates projections, repeats rounds/matches and
  reconnects; do not claim the one-hour soak passed before actual completion.
  Wider rejection checkpoint527c65a pushed. Still0.8.51, no release.

- **Wider study closed without promotion (Nov 30, 08:34 KST):**12390 actually
  exited0; all45 screen/15 replication cells and both reports sealed. Selected
  distilled team80.74% vs retained79.58%; paired margin+18.22 [10.17,26.69]99%,
  win+1.16pp [−0.0123,+2.3193]pp fails the registered positive-win-bound gate.
  Matched outcome-only80.65%; distillation-specific win benefit unestablished.
  No rerolls, extra pairs or relaxed gates. See WIDE_DISTILLATION_RESULTS.md.
  Preferred neural remainsc0d2b139…threshold5. Actual pool closed; queued11741
  now replays existing calibrated matches using the exact application. Its actual
  exit is still required before fresh-policy engineering. Frozen iteration runtime
  has94 sources, sources.json SHA244c18e7…042ad;808569e pushed, Verify46322922619
  and Python46322922583 passed (b8ef106 CI also passed). All current app sources
  remain unchanged. Planned iteration reference/data/fit/gates are already fixed;
  no final deals, version bump or deployment. Training cutoff12:46:55 and final
  release deadline15:46:55 KST remain unchanged.

- **Fresh-policy iteration preregistered, not started (Nov 30, about 08:21 KST):**
  POLICY_ITERATION.md fixes one65,536/8,192-round continuation-data study using
  the strongest independently qualified reference after the wider study exits.
  A2,048/256 engineering forecast must leave90 minutes for fit/evaluation and
  the original final reserve. It also waits for queued replay11741 to actually
  exit; no overlapping16-actor pools. Matched preservation weights0/1, two rates,
  two seeds, only epoch2 enters fixed fresh screen/replication. No extra final
  deals or automatic deployment. Reused warm learner accepts explicit reference
  hash/threshold/schedule while its original defaults remain tested; closed
  study runtimes are untouched. Added evidence completeness/tamper, initial-deal
  overlap, schedule and budget guards. Python327 passed/5 environment skips after strengthening receipt checks.
  Tests caught a captured-default hash breaking old mocked populations; restored
  dynamic original-default resolution and reran all Python checks. Full31569 check/test/format/build
  passed366 unit+122 UI; no app-source change sinceb8ef106. Completed wider MPS fit
  aggregate is wide-distillation-fit-results.json (370,177 teacher parameters,
  144,129 student parameters; normalization brings portable values to144,931).
  Supervisor12390 still runs the independent replication; screen selected model8
  but that alone is not promotion. Mainb8ef106 is pushed, no production release.

- **Student5 application and practice recovery checkpoint (Nov 30, 08:06 KST):**
  source policy nowc0d2b139…threshold5, packed240118dc…134c;84 independent raw
  calibration goldens pass. Real warm57107/restored47898 exited0,2,148 requests;
  Workers79628/62127 stopped143. Full25735 passed366 unit+122 UI, format/build,
  actual Worker flow/idle; check85538 passed. Practice suspension preserves saved
  games across cancel/reload and prevents overriding online restoration; exact
  state/deadline and storage-failure regressions pass. Actual390×844 delayed-model
  cancel/reload/timeout/retry observed, no console errors; not a physical phone.
  Previews70861/15867 stopped143 and browser tab closed/viewport reset.
  **11741 queues12,288-match+1,024-round exact replay after wider-study closure**;
  preserve its sources/artifact until actual exit. No final deals or deployment.
  Wider supervisor12390 is active: MPS fit completed and all9 portable exports
  passed; useful tensor cache13,068,790,532 bytes, peak RSS16,949,985,280 bytes,
  MPS13,363,441,408 bytes (unified memory overlaps), free67%, swap0. Fixed8-epoch
  teacher selectedseed202612031; eight matched students now evaluated with16
  actors. Frozen91-source hash3c6b7972…6392. Both1985502 and5088fe2 Verify/Python
  CI passed. Deadline12:46:55/15:46:55 KST unchanged; production remains0.8.51.

- **16-hour review and bounded wider-teacher study (Nov 30, 07:51 KST):**
  preferred student5 remains independently replicated80.11% team/61.87% mixed;
  no final deals or deployment. Saved complete calibration and exact inference
  evidence as1985502 on main. Registered WIDE_DISTILLATION.md before new fits:
  widened teachers, matched outcome-only/distilled small students, fixed fresh
  screen/replication and unchanged final reserve. Engineering61685 actually
  exited0; five portable artifacts/640 vectors passed, function-preservation,
  symmetry-breaking gradients, detached targets and whole-pair/gate tests passed.
  MPS used168 MB on intentionally small engineering input, peak RSS785 MB,
  memory free87%, swap0. Full fit uses sealed expanded data and useful12 GiB cache.
  Full execution has not started; preserve verified student5 as fallback.

- **Calibration and exact optimized replay complete (Nov 30, 07:41 KST):**
  original calibration **19227 actually exited0**, all30 screen and15 replication
  cells; receipt sealed afterwards. New threshold5 student is promoted to the
  **preferred neural finalist**, not production: artifactc0d2b139…84d9d5,
  expanded modelr1-a0-202611305-02. Independent36,864 matches+3,072 stress rounds:
  team80.11%, mixed61.87%, duo69.19%; original parent74.46/59.08/66.31% on the
  same decks. Paired team margin+62.10 [52.41,71.36]99% versus parent and
  +46.03 [37.79,54.43] versus unchanged-student10; all registered gates passed.
  See CHOICE_CALIBRATION_RESULTS.md and both complete aggregate JSON reports.
  Parent prefix replay **11190 exited0**:4,096 matches+1,024 rounds,
  5,870,859 exact actions. No extra strength population opened. Updated prefix
  preflight evidence marks trace complete. Latest full49880 passed366 unit+119 UI;
  71801 check/format passed, earlier97014 build passed. Frozen study runtimes
  unchanged, no active Worker/preview. App source still has the previous parent;
  integrate/preflight the newly selected student only after this checkpoint.
  Canonical Pages read via existing auth:466579f7…91fc3, source9190e90f, version
  0.8.51. Skipped newer rows are not live. Actual current Worker rollback version
  28ce83c9…c419 saved privately; health lacks app/policy IDs. No release performed.

- **Exact-arithmetic inference optimization in validation (Nov 30, 07:31 KST):**
  a choice's122 own-hand features are unchanged across alternatives. Reuse only
  their first-layer accumulation prefix, in the original multiplication/addition
  order; do not separately sum/reassociate the suffix. Cross-hand prefix reuse
  fails explicitly. Actual original frozen predictor matched240 vectors bit for
  bit; corrected-median microbenchmark4226 exited0, paired ratio0.783. Earlier
  72664 reported an upper median0.803; retain both, no game-strength conclusion.
  Real paired original/optimized Workers **27672 exited0**,720 paired decisions
  all equal; mean11.646→9.792 ms (ratio0.841), p9536→32 ms under the same concurrent
  workload. Prior standalone timings are not a fair speed comparison.
  Actual optimized SQLite DO warm99916/restored72667 exited0,2,172 requests;
  both Workers10185/44886 and comparison baseline29853 actually stopped143.
  Full52621 passed365 unit+119 UI;97014 check/format/build passed. New benchmark
  scripts lint/format passed46552. All artifacts are engineering evidence only.
  **Queued11190** waits for choice-calibration result (closed actor pool), then
  runs16-actor exact replay of old completed parent matches. It rechecks source
  hashes before starting; **do not change those sources/artifact while queued**.
  Full trace parity is still pending: no final snapshot, promotion or deployment.
  Added clean-main whole-tracked-repository final freezer; focused21944 passed.
  Both34653df andbe425cb Verify/Python CI passed. Read-only deployment metadata
  saved privately; current live health exposes onlyok/protocol6, no release or
  policy identity yet. Pages' latest skipped rows areIdle, not live releases.
  Refresh rollback references and verify the actual canonical deployment near
  release. Final cutoff12:46:55/release15:46:55 KST remain unchanged.

- **Compact finalist preflight complete (Nov 30, about 07:12 KST):** independent
  compact family remains seed202611292 generation16 repaired mean, selected by
  the original wider-development ranking. Added inactive typed adapter around
  the exact evaluated JS chooser; no weights or application policy changed.
  **84 dense-fixture actions** passed exact oracle, legality, state purity,
  private-hand and declaration-permission checks. Actual SQLite DO90 fixtures:
  warm **56191 exited0**, Worker16608 stopped143; same-storage restarted
  **5440 exited0**, Worker78146 stopped143. **2,148 requests**, retry/cache/
  invalid-action/restart checks passed. Ordinary p95 **2/2 ms**, dense **10/6 ms**;
  elapsed local timing only. See COMPACT_FINALIST.md and aggregate JSON.
  Full **76966 exited0:364 unit +119 UI**, **65636 check**, **37434 format/build**
  passed. All owned preview/Workers stopped. Choice calibration19227 continues
  untouched with16 actors;64 GiB/16 CPU verified, swap0. No final population or
  release. Next major review07:46:55 KST; cutoff12:46:55/release15:46:55 unchanged.

- **Practice delivery optimization (Nov 30, about 07:08 KST):** source now loads
  neural weights only on practice entry/recovery; online initial JS is
  **117.88 kB gzip** (111.32 entry +6.56 shared game), compared with764.38 kB
  before splitting. First practice adds648.70 kB; no mobile compute claim.
  Pure timing module preserves the server clock facade and timeout policy.
  Localized loading/error/retry/cancel UI keeps saved games; 15-second timeout
  and attempt generations reject stale async completions. Practice no longer
  runs inference twice for the same scheduled action. **77164 exited0:
  361 unit +119 UI**; **20655 check/format/build exited0**; real Worker
  flow/idle **63815 exited0**. Sandbox socket EPERM and two old synchronous UI
  test assumptions were corrected/retested, not suppressed. Actual built browser
  declaration/exchange/refresh passed at390×844; no console errors, no physical
  phone/offline-network test. See SHIPPING_MODEL.md for exact scope.
  Choice calibration supervisor19227 remains running: screen complete,
  registered threshold5 selected for its independent replication, not promoted.
  Frozen calibration runtime untouched. **7b7ea18** checkpoint pushed to main.
  No final deals opened, no deployment, cutoff12:46:55/release15:46:55 KST remain.

- **Separate choice calibration started (Nov 30, 06:54:51 KST):** closed
  replication still retains parent16. New `CHOICE_CALIBRATION.md` preregisters
  student9 thresholds **0/5/20/40** against parent10 and unchanged-student10;
  only previously untested full-match threshold policies may advance. The
  hypothesis concerns how changed predictions translate into intervention, not
  proof of uniform score rescaling or a causal explanation for prior results.
  Screening **12,288 matches +3,072 stress rounds**, then at most one threshold
  independently replicated **36,864 matches +3,072 stress rounds**. Strict99%
  paired primary bounds must beat both controls; original mixed/final guards
  remain. No old failed policy gets another promotion attempt. Supervisor
  **19227 /PID45677**, actor **45685**, 16 workers/about1,550% CPU. Screening
  deadline **07:39:51 KST**; if eligible, the same supervisor automatically closes
  that pool and runs the registered90-minute replication. **Screen completion
  alone is not overall exit**: wait for actual19227 and root `result.json`.
  Frozen runtime **87 sources**, sources.json SHA
  **1d3ac821f6a70cb5fdf31229b207aafbfca58bba8ec908333ac0f10b13198ae4**.
  Exact previous input receipts/hashes checked; only reviewed inference-source
  difference is a comment. Full checks **74163/32545/86435 exited0**:
  **361 unit +113 UI**, check/format/build. Python **13898 exited0**:
  Ruff/format/syntax, **320 tests +5 optional skips**. No new dependency or model
  fit; CPU is the useful resource for actual JS match comparisons. **69e613f
  Verify/Python CI passed**. Operational bot unchanged, final deals unopened,
  final cutoff/release deadlines unchanged. While this immutable run proceeds,
  assess the measured frontend model-loading cost without changing its runtime.
- **Actual application candidate preflight (Nov 30, about 06:40 KST; NOT
  DEPLOYED):** current checkout now connects retained parent **4027ff…ff8c** via
  `src/bot-policy.ts`, policy **neural-choice-4027ff645df1fc5d-t10-v1**. This must
  remain a **[CF-Pages-Skip]** checkpoint until final confirmation/release; live
  production still uses the incumbent. See `research/day-program/SHIPPING_MODEL.md`.
  Packed numeric equality, settings and 84 independent golden actions passed,
  with hidden-hand read guards. Actual app replay **70395 exited 0**, **4,096
  matches +1,024 stress rounds /5,870,859 exact actions**, 16 actors, 212.59 s.
  No new strength data. Actual-policy 91-fixture SQLite DO warm **63679** and
  restored **86298** passed; p95 ordinary6/6 ms, dense24/23 ms, max28/27 ms.
  Workers actually stopped/restarted with same state and then cleaned up.
  Real protocol **61088**, flow **5834**, idle **39629** passed. Full tests
  **14914: 357 unit +113 UI**, check **92613**, format/build **6725** passed;
  retention test retained zero of 300 states/sockets/engines. Old stability
  baseline expectation was corrected to the configured app policy; independent
  raw goldens/traces preserve correctness coverage. Actual built browser practice
  and refresh recovery verified, including390×844; no physical phone benchmark.
  Main JS gzip grows115.85→764.38 kB; record this cost honestly. Model currently
  loads for online clients too. Preview and both owned local Workers stopped;
  all simulation jobs finished. Final deals unopened, no version bump/deploy.
  Next: review remaining delivery/performance tradeoffs, freeze final eligible
  candidates/preflight evidence before **12:46:55 KST**, execute final population
  only then, complete versioned backend/Pages release by **15:46:55 KST**.
- **Independent replication complete (Nov 30, 06:24 KST):** actual **26361
  exited 0**, frozen analyzer **41544 exited 0**, all **25 cells /20,480 full
  matches /5,120 stress rounds**. Receipt sealed after actual exit. See
  `research/day-program/DEVELOPMENT_REPLICATION_RESULTS.md` and aggregate JSON.
  Registered decision **selectedExpandedIndex16**, no eligible challengers.
  Retained parent wins **75.63% team /58.40% mixed /66.11% duo**; expanded9 has
  observed team margin change **+7.94 [−7.82,+23.49]**, so cannot replace it.
  Preserve failed/uncertain evidence; no more pairs or relaxed gates in this
  closed study. All replication processes finished; local resources available.
  **0451f69 Verify/Python CI both passed**. Next: exact retained-finalist
  application integration/preflight and, only if justified, separately registered
  bounded method work. Final populations unopened; training cutoff **12:46:55**,
  release deadline **15:46:55 KST** unchanged. No new production policy deployed.
- **Shipping adapter preparation (Nov 30, about 06:14 KST):** added inactive
  `src/create-neural-bot.ts`, an immutable bundled-policy factory using the exact
  evaluated portable inference implementation and strict packed-network decoder.
  Its TypeScript boundary is explicit; underlying inference remains tested JS.
  No HTTP/socket configuration or model fetching, no application policy change.
  Regression checks compare packed/raw actions through all 42 dense fixtures
  with both declaration permissions and both declaration configurations, apply
  actions through the real engine, check input immutability, captured config and
  permission-sensitive executor caching. Focused **27355 exited 0**; full
  **56353 exited 0: 355 unit +113 UI**. Initial sandbox run **57496** failed on
  local Unix-socket listen EPERM; unrestricted run passed. **55864 check**,
  **85350 format**, **45306 build** exited 0; documentation formatting passed.
  Final selected weights, actual Worker/practice integration and live release
  still require fresh exact-artifact preflight. Active replication **26361** is
  unchanged and running; no final population or new production policy opened.
- **Expanded comparison complete (Nov 30, about 06:10 KST):** actual learner
  **36296 exited 0**, all **100 cells /20,480 full matches /10,240 stress rounds**
  analyzed. See `research/day-program/EXPANDED_LEARNING_RESULTS.md` and the
  complete aggregate JSON. Lower validation loss did not establish better match
  play: 15/16 new snapshots have lower observed team margin and all have lower
  duo margin; most intervals span zero. Registered selection **[16,17,18,19,9]**
  began independent development replication under actual **26361 /PID23092**,
  actor **23107**, frozen 77-source runtime. About **1,540% CPU**, zero swap.
  Deadline **07:38:35 KST**. Initial launch failed before creating outputs/deals
  because receipt creation used a wrong status-field name; corrected to verify
  all 100 completed entries and sealed the receipt from the actual observed exit.
  No population reroll or runtime change. Wait for actual 26361 exit, analyze
  with frozen `replication-analysis.mjs`, apply unchanged registered selection
  gates, then prepare exact shipping-policy integration/preflight. Never rank
  incomplete results. Final populations unopened; no policy/version deployment.
  Next major review **07:46:55 KST**, cutoff/release deadlines unchanged.
- **Fourteen-hour review (Nov 30, 05:48 KST):** see
  `research/day-program/FOURTEEN_HOUR_REVIEW.md` and `fourteen-hour-progress.json`.
  **32634 actually exited 0**, all four phases passed. TRAIN **327,680 rounds
  /1,800,606 choices /6,374,283 rows**, validation **40,960 /224,935 /796,220**.
  Split audit **16137** and validation coverage **24951 exited 0**; zero shared
  exact initial-deal hashes. Both coverage reports and split evidence are saved;
  Large contexts remain sparse, with role counts/limits documented. Standard
  data exit receipt sealed only after all checks. Queued **36296** then fitted
  all **16 snapshots on MPS**, **12.17 GiB** cached tensors, peak RSS **15.79 GiB**,
  peak recorded MPS allocation **12.45 GiB**, zero swap. These memory measurements
  overlap on unified memory. Batch benchmark MPS **705,289 vs CPU 248,343 groups/s**;
  load **155.25 s**, update epochs **61.54 s**. Initial parameters exactly retained.
  All **17 portability checks /2,176 vectors** passed and log hashes match exports.
  Current actual learner **36296** is in full comparison, actor **14160** with
  16 workers /about 1,564% CPU; snapshot **7/100 cells**, later **16/100 at 05:52**.
  Deadline **07:41:43 KST**. No incomplete ranking. After actual learner exit 0,
  seal its receipt, run frozen expanded analysis and start registered independent
  replication from the 77-source runtime. No final/replication population opened.
  **3e4a71e** Verify/Python CI passed; local **353 unit +113 UI**, check/format/build
  passed. Cloudflare read-only auth **31465 exited 0**, valid login reported;
  no deployment. Next major review **07:46:55 KST**, original final deadlines
  unchanged. Application integration, final confirmation and verified release due.
- **Split-integrity follow-up (Nov 30, about 05:08 KST):** added the read-only
  `research/day-program/choice-split-audit.mjs TRAIN VAL REPORT` sidecar. It
  requires both complete audits bound to their manifests, rechecks shard hashes,
  unique game IDs/deals and all record totals, requires distinct namespaces and
  matching feature/teacher/sampling settings, and rejects any shared initial-deal
  hash. The exclusive report binds both audits/manifests and the auditor source.
  Scope is exact first-round physical-card permutations, not all later states,
  strategic equivalents, hand-space coverage or model strength. Synthetic tests
  reject overlap, same namespace, incomplete/repeated/modified/mismatched data
  and escaped shard paths. **353 unit +113 UI**, check, focused ESLint, format and
  build passed (**99751/36899/91132 exited 0**); the source-hash addition also
  passed focused tests. No runtime/policy/dependency changes to frozen jobs.
  Actual TRAIN audit/coverage already passed. Validation is running under child
  **91224**, observed **13,504 /40,960**; observer **90347** watches overall
  supervisor status plus real PID liveness until completion or 05:46 review.
  After actual **32634 exits 0**, inspect all four phases and run this sidecar
  against completed train/validation before writing the standard exit receipt.
  If it fails, investigate without starting the fit or altering fixed populations.
  Record both coverage reports after completion. Queued learner **36296** remains
  waiting; no full-data fit, final population, policy activation or deployment yet.
- **TRAIN completion (Nov 30, about 04:52–04:56 KST):** the original supervisor
  records **generate-train exit 0**, then **audit-train exit 0**. All **327,680
  TRAIN rounds /1,800,606 choices /6,374,283 rows** are sealed and audited, with
  manifest SHA256 **5dd1308fc4571678d1f97a21a728c3bff79e7c7deaf88bff3311b2ab19b66bb0**.
  The bounded observer **78201 exited 0** on the phase change. Original overall
  collection **32634** remains live and has moved to **generate-validation**;
  actual validation child **91224**, 16 actors /about 1,554% CPU. Queued learning
  **36296** is still waiting. **Do not write an overall exit receipt yet.**
  Separate 40,960 validation rounds and validation audit must finish first.
  Read-only full TRAIN coverage **41761 exited 0**; aggregate-only evidence is
  `research/day-program/expanded-train-coverage.json`. Four policy mixtures have
  448,996–451,189 choices each; categories include 497,901 bomb, 638,397 lead,
  640,972 response and 23,336 caller choices. Small-call role counts: own 3,466,
  teammate 8,171, opponent 11,138; Large: own 107, teammate 229, opponent 332.
  Role counts overlap and natural Large contexts remain rare. This is sampled
  choice coverage, not a percentage of all legal hands or proof of human-game
  strength. Preserve the registered forced-call diagnostics and learning gates;
  do not reinterpret hindsight outcome maxima as deployable performance.
  **a53a2fd** Verify/Python CI succeeded. No model/version activation or deployment.
  Next major review **05:46:55 KST**; full-goal deadlines unchanged.
- **Twelve-hour review (Nov 30, 03:47 KST):** see
  `research/day-program/TWELVE_HOUR_REVIEW.md` and `twelve-hour-progress.json`.
  Original **32634/36296** re-polled live. Observer **7197 exited 0** after about
  85 minutes of real PID checks and growth; no original-job restart. **270,656
  /327,680 TRAIN (82.6%)**, 1,487,381 choices /5,264,757 rows /731,942,093 moves;
  separate 40,960 validation plus audits still pending. **14.636 rounds/s**,
  **1,557.2% CPU /1.79 GiB RSS /zero swap /90% free RAM /619 GiB disk**; no
  recorded thermal/performance warning. Current rate +30% time +20m audits
  forecasts **06:32 KST**, 4h14m before the data cutoff; estimate only. All frozen
  **70/74/77** sources reverified. Main fetched twice, no additional remote work;
  **4bd17d5** Verify/Python CI succeeded. No new strength result or GPU full-data
  fit, no promotion/deployment. A completed TRAIN manifest is not a data-exit
  receipt: require all four phases and actual **32634 exit 0**, then seal final
  manifest/status hashes for the queued learner. Complete full learning and
  independent replication before final confirmation. Next major review
  **05:46:55 KST**; final training/release deadlines unchanged.
- **Ten-hour review (Nov 30, 01:47 KST):** see
  `research/day-program/TEN_HOUR_REVIEW.md` and `ten-hour-progress.json`.
  Actual handles **32634/36296** remain live. Observer **16824 exited 0** after
  28 minutes of actual PID checks and increasing counts; original jobs unchanged.
  **164,672 /327,680 TRAIN (50.3%)**, 904,911 choices /3,202,359 continuation rows
  /445,155,931 moves; separate 40,960 validation still pending. **14.589 rounds/s**,
  **1,571.4% CPU /1.79 GiB RSS /zero swap /90% free RAM /620 GiB disk**. Current
  rate +30% time +20m audits forecasts **07:10 KST**, 3h36m before the data cutoff;
  estimate only. Full GPU fit not started; no new strength outcome. Preserve
  parent initialization, fixed experiment and final gates. All **70/74/77** frozen
  source hashes reverified. Packaging checkpoint **e649727** Verify/Python CI
  succeeded; no policy activation or deployment. Await actual data exit receipt,
  complete expanded learning/comparisons and independent replication. Next major
  review **03:46:55 KST**; training cutoff **12:46:55**, release **15:46:55**.
  Final artifact/application parity and verified production release remain due.
- **Latest continuation (Nov 30, about 01:00 KST):** prepared lossless model
  packaging while the 16-actor collector runs. See
  `research/day-program/NETWORK_PACKAGING.md`. Stable MessagePack 3.1.3,
  strict bounded shared decoder and exclusive artifact builder preserve every
  original value (float64 fallback when float32 is not exact); metadata is omitted.
  Retained parent **4027ff64**, all **144,931** values exact. Vite ES2026 bundles
  including decoder gzip **1,365,165 →645,589 bytes (−52.71%)**; all 128 Node-run
  bundle predictions identical. This is not physical-phone startup testing.
  Original raw Node oracle vs packed actual SQLite DO: **91 fixtures /2,172
  requests /724 checks**, warm **29543** and restart **78250 exited 0**; ordinary
  p95 **15/14 ms**, dense **74/48 ms**, max **98/60 ms**, all local guards pass.
  Owned Workers **4184/16068** stopped (143). Dry-run Worker gzip **664.65 KiB**
  includes fixtures, not the final app. **351 unit +113 UI**, check/native+Vue
  types/format/build pass (**72289/52507/73054 exited 0**). Initial check **15314**
  hit sandbox local-listen EPERM; unrestricted identical retry passed. Dependency
  checkpoint **933b282** Verify/Python CI succeeded. No policy/version activation,
  no deployment, no changes to live frozen collection/learning runtimes or Python.
  Actual data **32634** continues TRAIN; learner **36296** waits for actual exit
  receipt. Continue existing collection →learning →independent replication gates;
  next major review **01:46:55 KST**, final three-hour confirmation/release reserve
  unchanged. Selected shipping weights must be rechecked after final selection.

- New explicit user goal: work for one day toward the best evidence-supported
  model, then deploy and verify production; do not overreach. Additional explicit
  requirement: maximize useful local CPU/GPU/RAM utilization. This is a new
  authorization; previous failed studies remain closed and their final sets
  cannot be reused. **The goal is active and production release is still due.**
- **Latest continuation (Nov 30, about 00:05 KST):** used the data-generation
  wait to validate current npm stable updates in an isolated detached checkout.
  Updated twelve existing direct packages and added native TypeScript 7.0.2 via
  `typescript-compiler`; `typescript` now aliases Microsoft's maintained
  `@typescript/typescript6` 6.0.2 package, exposing API 6.0.3 for Vue/ESLint.
  This resolves the actual old TypeScript PR peer conflict without force/legacy
  flags or unreleased native APIs. The `@typescript/native` alias collides with
  ESLint's optional 7.1 prerelease API peer, so use the separate compiler alias.
  Actual npm ci also links bare tsc to the compatibility dependency; server
  checking therefore invokes **node node_modules/typescript-compiler/bin/tsc**
  explicitly. Actual version **7.0.2**, API **6.0.3**, strict native server check
  **11213 exited 0**. Both stable checkers still list named targets only through
  ES2025; Vite remains ES2026 and no-emit checking ESNext. AGENTS, CONTRIBUTING
  and README explain the actual configuration, with the official migration link.
  Latest registry query `npm outdated --json` returned **{}**; clean npm ci,
  npm ls --all and audit passed, **0 vulnerabilities**. New direct versions are
  stable. Wrangler's vendor-pinned Miniflare beta is an existing development-only
  transitive emulator, not a production prerelease or a manually selected API.
  With Node **26.10.0**, actual checks **15060 /93985 /22276 /63233 exited 0**:
  **346 unit +113 UI**, release/lint/native+Vue types, format/build, real Worker
  idle/flow and 100/101 identity /20/21 room admission races, spectator/player
  hand isolation, authenticated reconnect, bots and preparation flow. Owned
  lounge Worker **53283 /PID 74230** was stopped afterward (143); other integration
  suites cleaned up their own Workers. No production load or deployment occurred.
  Python/torch locks and environment, fixed actors and immutable experiment
  snapshots remain unchanged. Keep actual data **32634** and queued learner
  **36296**; normal exit receipts, replication, final confirmation and release
  remain pending. Integrate this validated checkpoint on main and preserve the
  next major review at **01:46:55 KST**. No model/version promotion.
- **Approximately eight-hour review (Nov 29, 23:42 KST snapshot):** see
  `research/day-program/EIGHT_HOUR_REVIEW.md` and `eight-hour-progress.json`.
  Warm-start studies show promising selected means, but no confirmed anchor
  advantage; calibration retains mixed-team uncertainty. Preserve original parent
  while complete expanded data/learning and independent replication proceed.
  Actual data **32634** and waiting learner **36296** both re-polled live. Snapshot
  **54,368 /327,680 TRAIN**, 40,960 validation still pending; **14.446 rounds/s**,
  16 actors /1,541.9% CPU /1.75 GiB RSS /zero swap. A current-rate forecast with
  30% extra time +20m audits gives about **07:53 KST**, 2h53m before the data
  cutoff; estimate only. No candidate or final population opened early.
  **1488114** pushed on main; Verify and Python research CI succeeded. Shared
  application entry paths were inspected; selected shipping weights remain due,
  and no extra application refactor is needed while data runs. No new model is
  deployed. This review changes no code, populations, deadlines or adoption gates.
  Next major review at ten hours: **Nov 30 01:46:55 KST**. Keep the active goal,
  actual-exit receipt gates, final confirmation and verified release requirement.
- **Latest continuation (Nov 29, about 23:36 KST):** registered and implemented
  `DEVELOPMENT_REPLICATION.md` before expanded fitting/results. Fixed original
  parent (expanded index 16), prior warm candidates 17/18 and calibration 19;
  at most one expanded 0–15 snapshot, selected by positive observed team margin
  change and mixed/duo mean win rates ≥50%, greatest team mean with smaller-index
  tie break. No new calibration/weight combinations. Every policy gets fresh
  1,024 team /512 mixed /512 duo mirrored full-match pairs and 256 Small /256
  Large diagnostic pairs: **16,384–20,480 full matches +4,096–5,120 rounds**.
  Whole-pair 10,000 bootstrap /seed 20261131 /98.75% intervals; replacing the
  original parent requires positive paired team margin lower bound plus both
  mixed observed win rates ≥50% and paired win-rate-change bounds ≥−3/−5 pp.
  Otherwise retain the original parent. Final confirmation gates are unchanged.
  `replicate_day_development.py` requires the actual **36296** exit receipt and
  complete hash-bound expanded evidence; its analyzer checks every chunk, total,
  selected artifact and fixed population. Synthetic selection/failure tests use
  no actual deal population. Research only; no application policy/version change.
  **346 unit +113 UI /312 Python (5 optional skips)**, Ruff, check/typecheck,
  format/build passed. First sandboxed full test failed solely on local Unix
  socket EPERM; actual unrestricted retry **83069 exited 0**. Check/build
  **80043 exited 0**. Focused updated analyzer **27133 exited 0**.
  Frozen **runtime-development-replication/** contains **77 sources**, SHA256 of
  sources.json **bdae0b4d88657d42670590262aad1238c4514f16e265c483250af881e61c0898**.
  **Not started/queued**; do not open its first deals until expanded learner
  **36296 actually exits 0**. Then write expanded-learning/exit-receipt.json
  with verifiedSession 36296, exitCode 0, SHA256 of manifest.json/status.json;
  run the frozen `research/torch/replicate_day_development.py` with --runtime,
  --root day-program-20261129, --out development-replication, --actors 16.
  It requires at least two hours before the training cutoff and caps the entire
  run at 90 minutes, leaving 30 minutes for finalist preparation. If that window
  is missed, no partial-data promotion. After actual successful exit, use the
  frozen `replication-analysis.mjs <output> <runtime> <new-report.json>`.
  Actual data **32634** and queued learner **36296** re-polled live; no extra
  actor pool. Latest resource sample: **1,542.7% CPU /1.78 GiB generator RSS /
  zero swap /88% system free /620 GiB disk free**. Last data sample **42,336 /
  327,680 TRAIN**, validation still pending. Prior health checkpoint **b3179fa**
  is pushed to main, clean before this research change, production skipped.
  Next major review **23:46:55 KST**; goal and verified release remain pending.
- **Latest continuation (Nov 29, about 23:23 KST):** added a read-only release
  identity check. `/health` preserves protocol `version: 6` and adds `appVersion`
  from the package plus `botPolicyVersion` from the actual shared application
  entry point. It reads no storage, creates no DO and reads no secret. Strict
  server checking now resolves the JSON version import. New
  `scripts/check-deployed-version.mjs <server-origin>` rejects credentials/query/
  paths, cached responses and wrong app/policy/protocol identities. It is a
  necessary build check, not proof that live games or Pages finished deploying.
  CONTRIBUTING records that distinction; final owned-room bot/reconnect smoke
  remains mandatory. These fields are **not deployed yet**; do not expect them
  from current production health until the final backend release.
  Actual local Worker flow **35940 exited 0**, including the new exact identity
  assertion and existing preparation timeout, reconnect/clock, Dog/Mahjong,
  Dragon, private admission and internal-engine isolation checks. **343 unit +
  113 UI**, check/typecheck, format/build passed. Python remains unchanged from
  **307 passed / 5 optional skips**. Current policy/version is still incumbent /
  **0.8.51**; no model promotion or version bump. Active frozen data **32634** and
  queued learner **36296** remain untouched. Continue the receipt-gated pipeline,
  independent replication, final confirmation and full verified release. Next
  major review remains **23:46:55 KST**. No final population has been opened.
- **Latest continuation (Nov 29, about 23:13 KST):** registered `DENSE_PREFLIGHT.md`
  and added 42 dense-hand fixtures (seven constructions × six seats), reached
  only through legal dealing/declines/exchanges, **27–121 legal options**.
  The real SQLite DO probe now supports explicit `--dense`, per-case timing,
  separate dense/ordinary summaries and fixed latency guardrails. Default probe
  behavior remains supported; research-only changes, no application policy change.
  Actual preparation **18971 exited 0**, **91 fixtures / 22 source hashes**.
  Actual warm checker **91689 exited 0**, owned Worker **2640 / PID 49047**
  stopped (143); same SQLite store restarted, restored checker **38894 exited
  0**, Worker **60858 / PID 49906** stopped afterward (143). No probe Worker
  remains intentionally running. All **2,172 requests / 724 grouped checks /
  720 uncached decisions** passed exact action/state, permission invalidation,
  invalid-action atomicity, cold retry and randomized-deal persistence checks.
  Candidate ordinary p95 **15 / 12 ms**, dense p95 **39 / 104 ms**, overall max
  **65 / 118 ms**, below registered local guardrails. Background 16-actor data
  generation continued; restart phase also overlapped tests, so this is not an
  isolated speed comparison or production CPU/capacity evidence. Local dry run
  exited 0, **1,342.30 KiB gzip** including research fixtures; not a deployment.
  See `DENSE_PREFLIGHT_RESULTS.md` and `dense-do-results.json`. Preserve exact
  inference; rerun with the final selected weights/runtime before release.
  **341 unit + 113 UI**, check/typecheck, format/build passed. Python unchanged
  from the prior **307 passed / 5 optional skips**. Prior **1b5c3c7** Verify and
  Python CI succeeded. Data **32634 / 36987 / 36989** and queued learner
  **36296 / 43193** stay active, with their immutable snapshots unchanged.
  Follow the actual data-exit receipt instructions below; do not start a second
  actor pool or use partial data. Next major review **23:46:55 KST**. All final
  populations remain unopened and the full goal includes verified release.
- **Latest continuation (Nov 29, about 22:56 KST):** registered and implemented
  `EXPANDED_LEARNING.md`, memory-bounded expanded learner and complete pipeline.
  Rates **3e−6 / 3e−5**, anchors **0/1**, seeds **305/306**, snapshots **1/2**:
  16 candidates initialized from the exact strong parent. Expected useful arrays
  about 12 GiB; sealed-shape peak allocation gate **2× tensors + 4 GiB ≤40 GiB**,
  additional 8 GiB free/reclaimable headroom, chunked in-place normalization,
  ≤16 GiB useful MPS cache, swap/headroom checks, one-time detached teacher cache.
  All full-data fit/development remains unstarted pending complete data.
  Actual separate engineering **42200 exited 0**, checker **86553 exited 0**:
  eight arms + initial model, all **nine 128-row parities**, max point error
  **1.066e−13**; 0.153 GiB useful cached tensors, peak 0.721 GiB RSS / 0.158 GiB
  MPS. Eight update epochs 1.33s; current-load MPS kernel about 3.78× CPU.
  This is engineering only; see `EXPANDED_ENGINEERING_RESULTS.md` and full JSON.
  Actual hash-bound engineering receipt is present, and full pipeline verified
  the actual retained model/reference identities before queuing.
  **Data still live: 32634 / supervisor 36987 / generator 36989**, 16 actors,
  **expanded-parent-v2/** / **runtime-expanded-collection-v2/** unchanged.
  **Queued learner/comparison: 36296 / PID 43193**, immutable
  **runtime-expanded-learning/** (74 sources), output **expanded-learning/**,
  root **expanded-learning.log**; waits for the actual successful data receipt.
  Do not launch another actor pool. After actual data handle 32634 exits 0,
  verify four phases/audits, write **expanded-parent-v2/exit-receipt.json** with
  `verifiedSession:32634`, `exitCode:0`, SHA256 fields `manifest.json` and
  `status.json`. Never write this from a status flag alone. The queued pipeline
  then fits, checks all 17 exports and evaluates **all 100 cells / 20,480 full
  matches + 10,240 forced-call rounds**, with a two-hour cap and original cutoff.
  Only after actual 36296 exits 0, use its frozen `curriculum-analysis.mjs
<expanded-learning> <runtime-expanded-learning> <new-summary.json> expanded`.
  Preserve all outcomes and matched zero-anchor comparisons. Register the larger
  independent replication of any selected warm/calibration candidate before
  opening its deals. Final populations remain unopened and release is due.
  **340 unit + 113 UI / 307 Python (5 optional skips)**, Ruff, check/typecheck,
  format/build passed. No application/protocol implementation changed.
  Extended analyzer **8040 exited 0**, reproducing all 95 prior teacher cells
  and paired statistics exactly. Previous **37d9f92** Verify/Python CI succeeded;
  this checkpoint is also non-release.
  Next major review remains **23:46:55 KST**, not every queued-status poll.
- **Latest continuation (Nov 29, about 22:40 KST):** teacher comparison **77413
  exited 0**, frozen analyzer **39056 exited 0**. All **95 cells / 19,456 full
  matches + 9,728 stress rounds** validated. Sixteen of eighteen warm-start
  snapshots show positive observed team margin change, unlike the rejected
  from-scratch study. Best mean index 4 (anchor 0 / seed 304 / epoch 2) is
  **+22.32 [−0.43, +46.02]**; index 10 (anchor 1 / same seed/epoch) is
  **+20.74 [+1.11, +40.23]**, but its matched-zero-anchor difference is
  **−1.58 [−21.17, +18.67]**. These are selected, descriptive development
  comparisons, not confirmed improvement. Preserve all cells in
  `TEACHER_PRESERVATION_RESULTS.md` and aggregate JSON; retain original parent
  as the continuation reference. Actual exit receipt written only after both
  processes completed. No new model adopted, no final deals opened.
  Resource engineering **62294 exited 0**, exact **4,096/512 rounds**, both
  audits passed. Measured **12.8345 rounds/s**, peak **1.86 GiB RSS**; timing
  conservatively includes normal QA overlap. The registered 12-fold proposal
  actually failed its time gate (12.78h needed vs 12.14h available). Explicitly
  revised **before any learner data generation** to **327,680 TRAIN / 40,960
  validation**, fixed new **v2 namespaces**, same parent hash/t10. Budget now
  **10.71h**, including 30% slowdown + 20min audits, deadline **Nov 30 10:46:55
  KST**; keeps two further training/development hours plus the original separate
  three-hour final/release reserve. See `EXPANDED_PARENT_DATA.md` and
  `expanded-resource-results.json`. Benchmark is never training data.
  **Active expanded data session 32634**, supervisor **36987**, 16 actors,
  immutable **runtime-expanded-collection-v2/** (70 files), output
  **expanded-parent-v2/**, root **expanded-parent-v2.log**. Do not duplicate.
  Actual generator **36989** observed at **1,564.8% CPU**, about **1.8 GiB RSS**,
  zero swap and 89% system free memory; owned caffeinate assertion is active.
  The prior benchmark snapshot remains intact; only budget wrapper and plan
  differ, every generation/audit/engine/inference source hash must match.
  Next monitor counts/resources without opening partial data for learning;
  register/implement a memory-bounded expanded learner and its complete comparison
  before fitting. Expected padded tensors about 12 GiB; normalize in place,
  budget actual shapes before allocating, preserve the plan's 40 GiB allocation
  limit / 8 GiB reclaimable headroom. No expanded learner is implemented yet.
  After actual 32634 exits 0, verify all four phases and both complete audits,
  save a hash-bound exit receipt, then audit coverage. No truncation/relabeling
  of a timed-out dataset. Independent replication of warm-start/calibration
  candidates remains due before final selection; do not transfer calibration
  thresholds into a different model without testing the combined policy.
  **339 unit + 113 UI / 292 Python (5 optional skips)**, Ruff, check/typecheck,
  format/build passed. Initial sandboxed socket tests failed on EPERM and were
  rerun successfully with actual local IPC permissions; writable Wrangler log
  path avoids the unrelated log-directory warning. No application/protocol code
  changed. Main **208ac90** Verify/Python CI succeeded. Owned caffeinate
  **30905 / PID 28343** remains bounded to goal end. Next major review about
  **23:46:55 KST**; keep the full day goal active through final verified release.
- **Latest continuation (Nov 29, about 22:10 KST):** calibration **53036 exited
  0**, frozen analysis validated all 27 cells / 18,432 full matches. Large 3.5 /
  Small 7 has the best observed team margin change **+6.49 [+0.59, +12.60]**, but
  mixed **−5.29 [−13.81, +1.80]** and duo **+2.42 [−4.08, +8.52]** remain
  uncertain. Keep as an independent replication candidate, **not adopted**; see
  `DECLARATION_CALIBRATION_RESULTS.md` and all-cell JSON. Full reference parity
  **43202 exited 0**: all **2,048 matches / 2,852,404 actions**, call totals,
  scores and traces exactly match the original unwrapped policy on the same
  existing reference deals (no additional strength sample). Actual success
  receipt `declaration-calibration/exit-receipt.json` written after 53036 exit 0.
  Registered/implemented `TEACHER_PRESERVATION.md`: original weights and exact
  normalization, matched seeds 303/304, anchors 0/1/4, epochs 1/2/4, fixed t10.
  Actual MPS engineering **6587 exited 0**, separate 512/4-game data / seed 705;
  initial and fitted 80-row parities passed, exact initial numbers preserved.
  `TEACHER_FIT_RESULTS.md` and aggregate JSON preserve the full subsequent fit:
  all **19 parities** pass, 24 epochs 9.19s, 1.22 GiB cached tensors, peak
  1.24 GiB MPS / 4.33 GiB process RSS. Anchoring mechanically reduces drift;
  it is not yet actual-game improvement. **339 unit + 113 UI / 283 Python
  (5 optional skips)**, Ruff, check/typecheck, format/build passed. No production
  app implementation changed; final populations remain unopened.
  **Active teacher session 77413**, supervisor **24461**, bridge **24691**,
  16 actors, **runtime-teacher-preservation/** (67 hashed files), output
  `teacher-preservation/`, root `teacher-preservation.log`. This snapshot retains
  the exact original parent-collection core, adding the new learner/orchestrator/
  analyzer before hashing. Do not replace its engine with the optimization mid-run.
  After actual 77413 exits 0, analyze every **95 cells** with that frozen
  `curriculum-analysis.mjs <teacher-preservation> <runtime-teacher-preservation>
<new-summary.json> teacher`; retain original-parent and matched zero-anchor
  comparisons. No partial ranking. Next evaluate an expanded fresh data budget
  against measured throughput/memory and the remaining training window; no such
  larger collection or declaration replication is registered/launched yet.
  Independent final confirmation, exact application/DO checks and release due.
  Prior **80a9913** Verify/Python CI succeeded. Owned idle-sleep prevention
  **session 30905 / PID 28343** is confirmed by `pmset` and bounded to the goal
  deadline (Nov 30 15:46:55 KST); no permanent power settings changed. Stop only
  this owned process if the full goal finishes earlier, otherwise it expires.
- **Latest continuation (Nov 29, about 21:48 KST):** parent comparison **3902
  exited 0**, frozen analyzer validated all 65 cells: 13,312 full matches + 6,656
  stress rounds. **All twelve students rejected**: every paired full-team margin
  difference 95% interval is below zero. Retained parent team/mixed/duo wins
  76.95% / 57.42% / 67.97%; these are new deals, not new parent weights. See
  `PARENT_RESULTS.md`, all-cell JSON and `SIX_HOUR_REVIEW.md`. Final deals unopened.
  Registered/implemented natural declaration calibration fixes that parent and
  tests Large 3.5/5.5/7.5 × Small 5/7/9; original cell index 4. All 18,432 full
  matches / 27 cells required. Research-only wrapper preserves production defaults;
  actor specs and preflight/final config carry explicit validated calibration.
  Optional per-role call accounting is observational. Baseline full traces and
  hidden-eight/other-hand/permission guards pass. Actual retained-model engineering
  **85608 exited 0**: six matches / 8,505 actions exactly match the frozen runtime;
  three direct-versus-actor cases also match. New analyzer reproduces all 65 parent
  statistics exactly. Local DO fixture preparation passed (49 fixtures, 21 files);
  this is not a new actual DO execution test. **337 unit + 113 UI / 270 Python
  (5 optional skips)**, Ruff, check/typecheck, format/build passed. One test getter
  lint complaint was repaired; final check passed with a writable private Wrangler
  log path. No application/protocol implementation changed.
  Additional targeted Small tests preserve legal immediate finishes, no-response
  rejection and teammate-call caution (all five calibration tests passed).
  Prior checkpoint **7b7e017** Verify/Python CI succeeded.
  **Active calibration session 53036**, supervisor **14632**, bridge **14635**,
  16 actors; immutable **runtime-declaration-calibration/** (68 hashed files),
  `declaration-calibration/status.json`, root `declaration-calibration.log`.
  Its input receipt was written only after actual 3902 exit 0. Do not duplicate.
  After actual 53036 succeeds, run its frozen `curriculum-analysis.mjs` with
  `<declaration-calibration-output> <runtime-declaration-calibration>
<new-summary.json> calibration`, preserving every cell and natural call total.
  Next consider a separately registered teacher-preserving update from the failed
  student retrospective; no warm-start implementation exists yet. Final selection,
  exact application/DO preflight and end-of-day release remain due.
- **Latest continuation (Nov 29, about 21:34 KST):** parent data **1594 exited 0**;
  all four generate/audit phases succeeded. TRAIN 32,768 rounds / 179,755 choice
  groups / 636,472 branches; validation 4,096 / 22,534 / 79,806. Both four-round
  replay audits and complete hashed coverage scans passed. Only after actual
  successful exit, wrote the hash-bound `parent-data/exit-receipt.json`.
  **3902 consumed the receipt**, completed MPS fit and all six 128-row parities,
  and is now running the complete fixed comparison. `PARENT_FIT_RESULTS.md` plus
  aggregate data/fit JSON preserve every result. GPU cached tensors 1.21 GiB,
  peak MPS 1.24 GiB / process RSS 6.09 GiB; eight update epochs 2.84s, kernel
  benchmark 2.90× CPU throughput. Generation remains the dominant cost; CPU was
  measured at 1,569% with zero swap. Natural Large-call coverage remains scarce
  and proxy gains small; neither validates actual playing strength. No model
  selected from fit loss or partial comparison results. Active immutable runtime
  remains `runtime-parent-pipeline/`, status `parent/status.json`, log
  `parent-pipeline.log`, supervisor 88877. Next verify actual 3902 exit 0, analyze
  all 65 cells with its frozen analyzer in `parent` mode, then make the six-hour
  review (21:46:55 KST). Do not duplicate the actor pool or open final populations.
  Main **8b67597**, dc77d24 and fc29f12 Verify/Python CI succeeded. No source
  changed this checkpoint; prior 332 unit + 113 UI / 266 Python (5 optional skips),
  app checks/build and actual Worker flow checks remain applicable. The prior
  synthetic real-DO probe also compiled in a clean local dry run at 1,336.85 KiB
  gzip including fixtures; this is not a final application bundle or deployment.
  Final independent confirmation and verified production release remain due.
- **Latest continuation (Nov 29, about 21:18 KST):** measured legal-shape scan
  bottleneck optimized with per-call first-physical-card suit/rank indexes.
  No global cache or card/rule/option-order change. Frozen benchmark **69419
  exited 0**: 12,288 ordered option queries, 24 full matches + 24 call-stress
  rounds, 38,276 trace actions per engine, and all counterfactual rows/actions/
  outcomes matched exactly. ABBA generation measured **1.190× throughput**,
  about 15.9% less elapsed time under concurrent training. `SUIT_INDEX.md` and
  aggregate JSON retain evidence; candidate runtime differs only in `src/game.js`.
  **332 unit + 113 UI**, check/typecheck, format/build and real local Worker flow
  suite passed (preparation, reconnect/grace, deadlines, Dog/Dragon, private routes).
  Python unchanged. **1594 and 3902 re-polled live**, data about 26,560/32,768 TRAIN.
  Both active runtimes remain on the original frozen engine; do not restart them.
  Subsequent studies may use the optimization. Earlier real-DO preflight hashes
  refer to the original engine, so final selected artifact/application preflight
  must still be rerun. Next verify both data audits and actual 1594 exit 0, write
  its receipt, let queued 3902 finish every comparison, and analyze all cells.
  Final confirmation and production release remain due.
- **Latest continuation (Nov 29, about 21:05 KST):** actual local SQLite DO
  preflight passed for the retained natural model. `REAL_DO_PREFLIGHT.md` and
  aggregate JSON preserve 49 synthetic fixtures, 1,164 HTTP requests / 388 grouped
  checks / 384 uncached decisions. The real `GameExecutor`/`RoomEngine` matched
  Node actions and transitions, separated declaration-permission caches, rejected
  invalid actions without overwriting durable retries, and preserved randomized
  deals after an actual Worker stop/restart on the same storage. Both checkers
  exited 0; owned Worker sessions **83887/17883** were stopped (expected 143).
  Candidate elapsed inference mean about 5.1ms versus incumbent 0.8ms under load;
  not production CPU, capacity, full lounge/reconnect or physical-phone proof.
  Application default remains incumbent. Exact final artifact/application tests
  and independent final confirmation remain required. **331 unit + 113 UI**,
  check/typecheck, format/build passed; Python unchanged (266 + 5 optional skips).
  **1594 and queued 3902 both re-polled live**. TRAIN about 16,832/32,768 at last
  inspection; immutable data/pipeline runtimes unchanged. Main **a7f8592** Verify
  and Python CI succeeded. Next finish data/audits, verify actual 1594 exit 0,
  then write its hash-bound receipt; do not activate the waiting learner early.
  CPU profile **40018 exited 0**: eight separate engineering rounds / 22,857
  transitions, 7,264 samples. `parent-profile-results.json`: game engine 53.48%,
  neural inference 22.65%, structured-clone runtime 14.39% of sampled locations;
  not absolute CPU/throughput under concurrent load. Repeated suit/rank hand scans
  in legal-shape generation are a concrete next optimization hypothesis. Test a
  first-card index against the frozen engine and complete traces before adoption;
  do not alter active actors or weaken the fixed comparison. Release still due.
- **Latest continuation (Nov 29, about 20:53 KST):** parent data **1594 verified
  live**, generator **84854**, 16 actors, immutable runtime unchanged; continue
  without duplicating. Implemented the registered parent mode in the existing
  shared fit/comparison pipeline and analyzer: 7 phases, 65 comparisons, 78 actor
  requests; 13,312 full matches + 6,656 forced-call rounds. Synthetic orchestration
  tests verify counts, artifact identity, source/hash/exit gates and complete
  cleanup. Extended analyzer reproduces every existing residual statistic exactly.
  Actual engineering MPS fit **55764 exited 0**, separate 512/4-game engineering
  splits, seed 703/epoch 1; 80-row JS parity max error 8.53e-14. This is plumbing
  validation, not model-quality evidence. **330 unit + 113 UI / 266 Python
  (5 optional skips)**, check/typecheck, format/build and Ruff passed.
  **Queued parent pipeline 3902**, PID **88877**, verified waiting;
  `runtime-parent-pipeline/` (64 hashed files), `parent/status.json`, root
  `parent-pipeline.log`. It pins the reference now, waits for
  `parent-data/exit-receipt.json`, then fits two seeds/three snapshots on MPS,
  checks all six parities and evaluates all thirteen policies. **Do not create
  the receipt until actual data session 1594 exits 0.** Receipt format: exitCode 0
  plus SHA256s under outputs[train|validation][manifest.json|audit.json].
  After actual 3902 succeeds, run its frozen `curriculum-analysis.mjs` with
  `<parent-output> <runtime-parent-pipeline> <new-summary.json> parent`.
  Next prepare actual RoomEngine/DO preflight while data runs; the previous bare
  Worker probe and in-memory injection tests are insufficient production proof.
  Final confirmation population remains unopened; selection and release still due.
- **Latest continuation (Nov 29, about 20:44 KST):** residual **78297 exited 0**;
  all 85 comparisons/hash/count checks passed. `RESIDUAL_RESULTS.md` and all-cell
  JSON retain 17,408 full matches + 8,704 forced-call rounds. Every residual has
  lower paired team margin than the unchanged natural parent; all sixteen
  descriptive difference intervals are below zero. Retain parent (team 77.54%,
  mixed 58.20%, duo 63.28% on these fresh development decks). No residual selected.
  `PARENT_CONTINUATION.md` registers fresh stronger-parent continuations in the
  original guarded choice space, explicitly including the compact fallback among
  alternatives. Shared chooser exactly matches 152 frozen-policy actions; replay,
  hidden-state boundary and sealed-artifact tests pass. Actual-parent engineering
  **34508 exited 0**: 512 games in 46.235s, 2,790 groups / 9,905 branches,
  1.70 GiB peak RSS; audit **93462 exited 0**, four replays and Python loading pass.
  **Parent data session 1594 is live**, supervisor **84852**, generator **84854**,
  16 actors (~1543% CPU, zero swap). `runtime-parent-training-data/` is immutable
  (64 hashed files); `parent-data/status.json`, `parent-data/train/manifest.json`,
  root `parent-data.log`. Target 32,768 TRAIN + 4,096 validation, sequential audits,
  six-hour bound; do not duplicate. **329 unit + 113 UI / 264 Python (5 optional
  skips)**, check/typecheck, format/build and Ruff passed. Initial sandboxed test
  run could not open its existing Unix socket; the actual permitted full rerun
  passed. Next implement/test the registered 13-policy parent fit/comparison
  pipeline while generation runs; only write its receipt after actual 1594 exits 0.
  Final confirmation, exact application/DO preflight and end-of-day release remain due.
- **Latest continuation (Nov 29, about 20:21 KST):** data **68337 exited 0**;
  TRAIN 10,240 pairs / 74,031 choices, validation 1,280 pairs / 9,247 choices;
  both 18-pair replay audits passed. Coverage verifies actual rounds 1–8 and all
  own/teammate/opponent Small/Large roles; diagnostic data was not reused. Created
  the hash-bound successful-exit receipt only after actual session completion.
  **78297** consumed it, completed MPS fitting and all eight parity phases;
  fit child exited successfully. All 16 update epochs took 2.44s excluding other
  work, cached tensors 0.50 GiB, peak MPS 0.51 GiB / RSS 2.39 GiB. Benchmark MPS
  693,530 groups/s vs CPU 246,842 (2.81× kernel speed). `RESIDUAL_FIT_RESULTS.md`
  and two aggregate JSONs preserve coverage and every fit. Epoch 8 overfits again;
  early choice proxy gains are small, not actual-match evidence.
  **Residual 78297 remains live**, supervisor **68901**, actor bridge **73515**,
  16 actors, `residual/status.json`, root `.log`, immutable 62-file runtime.
  At last inspection 5/85 comparisons complete; no partial ranking/selection.
  Main **6068fc7** Verify/Python CI succeeded. Previous bare Worker probe still
  supports compact/neural only; residual production portability remains a gate.
  Next analyze all 85 comparisons after actual successful exit with the frozen
  analyzer and `residual` catalog flag. Final confirmation and release remain due.
- **Previous continuation (Nov 29, about 20:12 KST):** data **68337** has completed
  TRAIN generation (10,240 pairs / 74,031 choices) and is auditing before separate
  validation generation; this is **not** successful data-process exit yet. Keep
  **78297 waiting** and do not write the exit receipt early. Final config validation
  now supports a residual finalist by hashing **both** parent and residual weights;
  synthetic tests verify parent tampering and nonabsolute paths. Final time window,
  sample counts and statistical gates are unchanged; no final deals generated.
  **256 Python passed / 5 optional skips**, Ruff passed. Prior 327 unit + 113 UI,
  app checks/build remain applicable; no application behavior changed.
  **Portability reminder:** residual inference currently imports research
  `omitted-actions.mjs`, which uses Node assertions. Node actor parity is not a
  browser/actual-DO preflight. If a residual candidate qualifies, adapt/test the
  exact application runtime before production; the existing bare Worker probe
  supports compact/neural policies only. Common application policy entry remains
  on the incumbent. Final model selection, real DO validation and release due.
- **Previous continuation (Nov 29, about 20:06 KST):** data **68337 verified live**,
  TRAIN about 7,100/10,240 pairs, immutable 16-actor runtime unchanged. Implemented
  residual policy: preserve parent, public-input top omitted proposals only,
  20/40-point advantage thresholds; no random inference or declaration changes.
  Tests force legal overrides and verify hidden-hand-content invariance. Actual
  engineering MPS fit passed 128-row parity (7.82e-14 max error); direct/actor
  paths match on 20 mirrored outcomes across all five scenarios. Not quality proof.
  Implemented/tested the fixed 17-policy pipeline and shared complete analysis;
  old curriculum numbers reproduced exactly with the new analyzer. **327 unit +
  113 UI / 255 Python (5 optional skips)**, check/typecheck, format/build and Ruff
  passed. Synthetic pipeline covers 9 phases, 85 comparisons and 102 actor requests.
  **Queued residual session 78297**, PID **68901**, verified **waiting**;
  `runtime-residual-pipeline/` (62 files), `residual/status.json`, root `.log`.
  It pins the parent now and will not fit until the actual data session exits 0.
  **Next:** finish/poll actual **68337**, verify both audits, then atomically create
  `residual-data/exit-receipt.json` with `exitCode: 0` and
  `outputs[train|validation][manifest.json|audit.json]` SHA256s. Never create it
  merely from progress files. The queued job then performs MPS fit, eight parity
  checks and all 17,408 full matches + 8,704 stress rounds. Do not duplicate either
  job. After actual **78297** completes, run frozen `curriculum-analysis.mjs`
  with `<residual-output> <runtime> <new-summary.json> residual`.
  No production model changed. Final confirmation and end-of-day release remain due.
- **Previous continuation (Nov 29, about 19:56 KST):** omitted-action probe
  **68575 exited 0**, 768 pairs / 5,638 sampled decisions, six replay audits,
  44.05 seconds / 1.64 GiB peak RSS. `OMITTED_PROBE_RESULTS.md` records all strata:
  blanket teammate/bomb/finishing overrides generally harm team score, while
  hindsight opportunities do not establish public-information learnability.
  Prepared `RESIDUAL_CHOOSER.md`: fresh 80/10/10 natural/Small/Large pair mixture,
  real earlier-round score contexts, parent retained, conservative 20/40 thresholds.
  A new sealed loader reuses the tested MPS fitter; diagnostic data reuse is refused.
  Context tests caught startRound mutating a saved predecessor; cloning fixed it
  before any real new data generation. Direct/fast context parity now passes.
  Varied-context real-model smoke: 24 paired rounds, 172 choices, 12 full pair
  replays and Python own-hand/masking checks passed. **324 unit + 113 UI / 251
  Python (5 optional skips)**, check/typecheck, format, build and Ruff passed.
  **Residual data session 68337**, generator PID **64171**, 16 actors,
  `runtime-residual-data/` (59 hashed files), `residual-data/train/manifest.json`,
  root `residual-data.log`. Sequential TRAIN generation/audit then validation/audit;
  10,240 + 1,280 mirrored pairs, six-hour bounded data window. Do not duplicate.
  **Next implement/test the residual policy and fixed 17-policy development
  catalog/orchestration before real fitting**, and run actual-MPS smoke/JS parity.
  Data runs from immutable sources. No new bot deployed; final confirmation and
  end-of-day release remain due. Four-hour review retained the natural reference.
- **Previous continuation (Nov 29, about 19:44 KST):** curriculum **77375 exited 0**;
  all 135 comparisons and completeness/hash checks passed. See
  `CURRICULUM_RESULTS.md` and all-candidate JSON: 27,648 full matches + 13,824
  forced-call rounds. Matched replay did not establish an upgrade over retained
  natural seed 296/epoch 4/threshold 10 (team 75.59%, mixed 60.55%, duo 64.45%).
  Lower stress loss was insufficient; preserve references and all failed cells.
  Common application policy checkpoint **640d7b1** pushed to main; unchanged
  incumbent default, local Worker suites passed, owned Worker stopped.
  Prepared/froze the bounded omitted-action probe with exact reference replay,
  public-feature proposals and whole-pair statistics. All five action strata,
  engine legality, unchanged traces and fast/direct parity passed; real-model
  six-pair smoke and all six independent replay audits passed. **323 unit + 113
  UI**, check/typecheck, format and build passed. No Python implementation change.
  **Probe session 68575**, PID **58477**, 16 actors, immutable
  `runtime-omitted-probe/` (56 files), `omitted-probe/manifest.json`, root `.log`.
  Three scenarios × 256 mirrored round pairs; no final data. Do not duplicate.
  After successful exit run the frozen `omitted-analysis.mjs` with the output
  directory and a new summary JSON. Hindsight opportunity is not public-policy
  gain; freeze a separate learning/validation plan only if the evidence warrants.
  Final confirmation and end-of-day production release remain due.
- **Previous continuation (Nov 29, about 19:36 KST):** added a common immutable
  application policy entry point across isolated RoomEngine, fallback executor,
  practice, legacy rooms and deadline takeover. Policy identity now labels cached
  decisions and recordings consistently. Default remains the unchanged incumbent;
  no neural candidate has been selected or deployed. Human forced actions retain
  disabled declarations. Internal injection tests cover both execution paths,
  permission-sensitive caching, no state mutation and ignored request policy fields.
  **320 unit + 113 UI**, check/typecheck, format and build passed. Real local
  Worker capacity/protocol, idle and flow suites passed, including 100/101 users,
  20/21 room race, bot alarms, privacy, reconnect/grace, persisted deadlines and
  private invitations. The first local CLI launch rejected duplicate port flags;
  direct CLI invocation fixed it before all integration checks. No production
  traffic or state was used. Curriculum **77375** remains live; analyze its complete
  135 comparisons before selecting candidates. Final confirmation/release still due.
- **Previous continuation (Nov 29, about 19:21 KST):** curriculum **77375 verified
  live**, 16 actors, 23/135 comparisons complete; no partial ranking or selection.
  Audited the current chooser boundary on 96 fresh engineering rounds with the
  retained natural model. Natural sample: 613/2,164 play decisions reached a
  multi-option learned choice; 504 invoked choosers omitted a legal pass, 191
  automatic passes had legal card alternatives, and 41 invoked choosers omitted
  some legal bombs. Counts overlap and do not prove omitted actions are better.
  Existing heuristics gate these actions before neural scoring, so more chooser
  training alone cannot learn them. `ACTION_SPACE_AUDIT.md` and aggregate JSON
  record scope and evidence; no production guard changed. Tests verify accepted
  passes and unchanged authoritative traces under instrumentation.
  **318 unit + 113 UI**, check/typecheck, format and build passed. No Python change.
  After the complete curriculum analysis, consider a bounded paired-counterfactual
  probe of omitted actions before any expanded-action training; preserve engine
  rules and the retained good card policy. Final confirmation/release remain due.
- **Previous continuation (Nov 29, about 19:11 KST):** declaration data **43641
  exited 0**. TRAIN 32,768 games / 196,585 choices / 691,744 branches;
  stress validation 4,096 games / 24,573 choices / 86,412 branches. Both audits
  and 12 replays per split passed. Own-Large coverage is now 32,755 TRAIN and
  4,091 validation choices, deliberately shifted stress data, not human frequency.
  See `DECLARATION_DATA_RESULTS.md` and checksum-bound aggregates.
  Queued **77375** then started actual MPS fitting and completed both arms/seeds,
  all 16 update epochs and **24 parity checks**. Peak MPS allocation 3.81 GiB,
  process RSS 11.53 GiB, updates 17.33 seconds. Separate stress prediction loss
  improved but restricted choice advantage is not uniformly better than control;
  do not select from those proxies. `CURRICULUM_FIT_RESULTS.md` retains all fits.
  **77375 remains live**, supervisor **34505**, actor bridge **43220**, now
  **16 CPU actors** comparing every registered policy. `curriculum/status.json`
  and root `.log` remain authoritative; do not restart or duplicate. Next analyze
  all 135 comparisons only after completion with `curriculum-analysis.mjs` and
  `runtime-curriculum/`. Final confirmation, real DO checks and deployment remain due.
- **Previous continuation (Nov 29, about 18:55 KST):** both existing handles verified
  live: data **43641** generating with 16 actors, curriculum **77375** waiting for
  that actual process to exit successfully. Added `curriculum-analysis.mjs` for
  all 135 comparisons: exact paired IDs, chunk/aggregate/status arithmetic,
  source/input hashes, matched opposite-arm comparisons and retained references.
  It distinguishes full matches from forced-declaration rounds and preserves ties.
  Synthetic tests caught and fixed an index-label collision between matched arm
  and retained reference 24; no real result was analyzed with that error. Full
  **316 unit + 113 UI**, check/typecheck, format and build passed; no Python change
  (previous 248-pass suite remains applicable). Actual curriculum results are
  still unavailable; never summarize partial comparisons or infer promotion.
  Use `<curriculum-output> <runtime-curriculum> <new-summary.json>` after completion.
  Queued runtime is unchanged; the new analysis source hash is included in its
  eventual report. Final confirmation and deployment remain due.
- **Previous continuation (Nov 29, about 18:50 KST):** implemented/tested and queued
  the complete matched curriculum pipeline. **Session 77375**, supervisor
  **34505**, `curriculum/status.json`, root `curriculum.log`, immutable
  `runtime-curriculum/` (51 hashed files). Verified live in **waiting** state;
  no second actor pool or real curriculum fit has started. It requires successful
  completion AND actual exit of data supervisor **27493** (session **43641**).
  Data generation remains live with 16 actors, TRAIN 16,128/32,768 at last check.
  References are pinned at queue time. Then fit matched arms/seeds, run all 24
  natural/stress portability checks and compare every fixed snapshot/threshold
  plus three retained references: **27,648 normal full matches + 13,824 stress
  rounds**, 135 comparisons. The two stress scenarios are explicitly round-only;
  do not combine them into match win rates. Runtime and input hashes are checked
  before phases/chunks; failures stop downstream work. A synthetic orchestration
  test covered all 25 phases / 162 requests, completeness, changed inputs and
  failures without opening final deals. **314 unit + 113 UI / 248 Python
  (5 optional skips)**, check/typecheck, format, build and Ruff passed.
  Next: let the queued job run without duplication; inspect sealed role coverage,
  then complete matched-control/retained-reference analysis over all five scenarios.
  Final selection, real DO preflight and end-of-day production release remain due.
- **Previous continuation (Nov 29, about 18:44 KST):** declaration data session
  **43641 verified live**, still generating TRAIN with 16 actors from its unchanged
  frozen runtime. Prepared `CURRICULUM_FIT.md` and `train_day_curriculum.py`:
  matched control (natural only) / replay (.75 natural + .25 stress), seeds
  202611297/298, epochs 1/2/4; all natural batches/order/optimizer-step counts match.
  Train-only moments and all six split-overlap checks; separate natural/stress
  validation and portability fixtures. A synthetic-compute actual-MPS smoke of
  both arms passed all twelve JS parity checks; this is not gameplay evidence.
  Added separately labeled legal single-caller round diagnostics to research
  simulation. Direct/parallel/archive-pruned equality passed for all six caller
  seats and both kinds; retained real neural policy's normal full-match traces
  match the previous frozen runtime across team/mixed/duo. Production unchanged.
  **Next implement/test the fixed 27-policy comparison catalog and orchestrator,
  then freeze and queue real fitting after data generation/audits finish.** Do not
  launch fitting before that plan is executable, and do not duplicate data actors.
  **314 unit + 113 UI / 244 Python (5 optional skips)**, full check/typecheck,
  format, build and Ruff passed. The smoke artifacts remain private in the
  temporary `tichu6-curriculum-mps-smoke-f75xmp8a/fit` directory.
  Main 20f00a8 Verify/Python CI passed. Final confirmation/release still due.
- **Previous continuation (Nov 29, about 18:38 KST):** scale-development **69572
  exited 0**, all 23 policies / 17,664 full matches complete. See
  `SCALE_DEVELOPMENT_RESULTS.md` and full aggregate JSON. Natural-data reference
  retained: seed **202611296 / epoch 4 / threshold 10**, team **75.98%**, mixed
  **62.11%**. Paired improvement over selected compact is +20.90/+7.81 percentage
  points respectively; these are development results, not final/human proof.
  Both epoch-16 models collapse at threshold 10 despite lower training loss.
  Separate declaration curriculum is implemented, registered and now generating:
  **session 43641**, supervisor **27493**, child **27496**, 16 CPU actors,
  `declaration-data/status.json`, root `.log`, `runtime-declaration-data/` (48
  hashed files). TRAIN 32,768 / stress validation 4,096 groups; no automatic fit.
  Uses real legal calls, Large first-ten visibility and per-role reservoirs; no
  production changes. Freeze replay/fit/comparison before its training stage.
  Targeted engine/replay tests and real 24-game generator→12-game audit→coverage
  smoke passed. **313 unit + 113 UI / 240 Python (5 optional skips)**, full check,
  format/build and Ruff passed. CPU measured 1,470% on preceding 16-actor comparison,
  swap zero. Main 8eec4cb saved preceding scale-fit/coverage results. Final set and
  release remain due; keep this day goal active.
- **Previous continuation (Nov 29, about 18:30 KST):** expanded-data pipeline session
  **12161 exited 0**. TRAIN 65,536 games / 360,841 choices / 1,283,283 branches;
  validation 8,192 games / 45,200 choices / 160,605 branches. Both sealed audits
  and all ten 128-row portable-model parity checks passed. Actual MPS fit used
  2.43 GiB cached tensors, peak process RSS 11.75 GiB, 22.40 seconds of updates;
  simulation remains the bottleneck. Both seeds overfit by epoch 16; preserve
  every registered checkpoint in the comparison, not just the lowest MSE.
  **69572 remains live**, supervisor 8495 / bridge 20367, now 16 CPU actors and
  all 23 fixed policies. See `NEURAL_SCALE_RESULTS.md` and `SCALE_COVERAGE.md`.
  Coverage auditing found only 24 own-Large TRAIN choices and one own-Large
  validation choice: natural-data scale alone did not address declaration
  interaction. Next prepare a separate legal-declaration curriculum with natural
  replay and independent stress validation; do not change the running study or
  claim the action chooser learns when to declare. **311 unit + 113 UI**, full
  check/typecheck, format and build passed. Final population remains unopened;
  no production code/version/deployment changed. Goal and final release remain due.
- **Previous continuation (Nov 29, about 18:08 KST):** broader early-neural evaluation
  session **85444 exited 0**, all 12 comparisons / 9,216 full matches complete.
  `NEURAL_WIDE_RESULTS.md` and JSON retain every candidate and paired changes
  against both compact references. Seed **202611293 / epoch 8 / threshold 20**
  leads the registered development ranking: team **64.65%**, mixed **52.15%**.
  Team increment over selected compact is **+8.69 pp** (descriptive 95% CI
  5.47–12.01); mixed increment **−1.95 pp** (−6.05–1.95) remains uncertain.
  Retain this exact early artifact in the already-queued scale comparison; no
  final promotion or human-team benefit is established. The compact's 58.89%
  earlier and 55.96% here use identical weights on different populations, not
  evidence of training deterioration. Source/model comparisons were verified.
  **310 unit + 113 UI**, check/typecheck, format and build passed; no Python
  changes this continuation. Read-only Worker/Pages deployment preflight succeeded;
  private `deployment-preflight.json` records identifiers without author emails.
  Pages research checkpoints show Idle; listing metadata is not proof of a new
  release or application behavior. Current Worker version ID was captured only
  for later release/rollback checks. No deployment/configuration was changed.
- **Previous continuation (Nov 29, about 17:52 KST):** registered and queued
  `SCALE_DEVELOPMENT.md` before expanded-data fit results. It compares all ten
  saved networks at thresholds 10/20, two compact references, and at most one
  retained early neural reference selected by the prespecified completed-wide
  rule. Each policy gets 256 team / 128 mixed mirrored full-match pairs on fresh
  development decks. No MSE-only pruning or final-data access.
  Queued session **69572**, supervisor **8495**, `scale-development/status.json`
  and `.log`, immutable `runtime-scale-development/` (45 hashed files). It waits
  for actual termination AND complete status of **85128** and **89690**, then
  acquires 16 CPU actors with a three-hour stage cap/global-cutoff cap. Currently
  **waiting, no actor bridge created**; never launch a duplicate because it has
  no result shards yet. Tests cover the two dependency conditions, PID failures,
  all registered snapshots/thresholds, early-reference retention and artifact
  tampering. **309 unit + 113 UI / 236 Python (5 optional skips)**, check/typecheck,
  format, build and Ruff passed. Existing generation/evaluation continue unchanged.
- **Previous continuation (Nov 29, about 17:38 KST):** real local `workerd`
  compatibility/cost probe completed on 44 synthetic decisions from eight fresh
  engineering trajectories. All seven policies produced exact Node/workerd action
  parity and legal moves across 2,772 calls. Selected compact inference mean/p95
  was 1.14/3 ms; early neural policies 3.80–4.05/12–14 ms under concurrent training.
  These are local elapsed timings, not production CPU billing or DO capacity.
  `WORKER_PROBE.md` and `worker-probe-results.json` preserve results/source hashes
  and limitations. Local no-binding Wrangler session **41079** exited 130 after
  requested Ctrl-C; checker **64061** exited 0. No live service was touched.
  **309 unit + 113 UI**, check/typecheck, format and build passed. No Python code
  changed this continuation; previous 233-pass run remains applicable. Main
  2a8f7df Verify/Python CI passed. Scale TRAIN passed 32,960/65,536 games; both
  training handles below remain live. Final preflight must use the eventual exact
  selected artifact and real DO path, not extrapolate this engineering probe.
- **Previous continuation (Nov 29, about 17:32 KST):** implemented the registered
  final execution and statistical audit, without opening final evaluation deals.
  `confirm_day_final.py` enforces the time window, fixed comparison counts and
  immutable inputs; it journals 128-pair chunks and refuses changed/missing
  completed evidence on resume. `confirmation-analysis.mjs` verifies all chunks
  and aggregates, applies 97.5% paired intervals and every statistical gate, and
  keeps release authorization separate. Synthetic bridge fixtures verified full
  runner → JS analysis, interruption/resume, tampering rejection and clock guards.
  **308 unit + 113 UI / 233 Python (5 optional skips)**, check/typecheck, format,
  build and Ruff passed. Main bbfe2a0 Verify/Python CI both passed. Current live
  training/evaluation handles below remain running; no production policy changed.
- **Previous continuation (Nov 29, about 17:25 KST):** both compact-wide retry and
  initial neural full-match development finished successfully. Public aggregate
  results and retrospective are in `research/day-program/DEVELOPMENT_RESULTS.md`.
  Best eligible compact development candidate is repaired seed 202611292/gen16:
  team 58.89%, mixed 54.69%. These are selected DEVELOPMENT estimates, not final
  confirmation. Neural thresholds vary sharply; zero-threshold seed 202611294
  reached only 36.72% team wins. Neural gains over the compact reference remain
  uncertain on the initial small population. No production bot changed.
- Initial neural data/fit/parity
  pipeline completed, session 83265 exited 0. Two MPS seeds overfit after epoch 8;
  `NEURAL_PILOT_RESULTS.md` and JSON record all snapshots, not just the favorable
  ones. Validation contained 1,024 games / 5,665 choices / 20,137 action branches.
  All eight JS exports passed 128-row float64 parity. No model was promoted.
- **Current job records (supersedes older process bullets below):**
  - Broader neural development **completed**: session **85444** exited 0,
    `neural-wide/`, `neural-wide.log`, immutable `runtime-neural-wide/` (40 hashes).
    Do not restart this completed study. Its selected early reference is above.
  - Compact retry session **91583** and initial neural session **20186** exited 0;
    their complete outputs are preserved. Do not restart these completed studies.
  - Larger-data pipeline: session **12161**, supervisor **85128**,
    `neural-scale/status.json`, `.log`, `runtime-scale-validated/`. Dependency wait
    ended correctly; child **86647** is generating TRAIN with **14 actors**.
    At 17:21 KST, 18,240 / 65,536 games, 100,298 choices, 356,465 branches and
    49,752,905 moves were complete. Two live actor processes consumed ~15.5 CPU
    cores together; system swap was zero. Useful CPU utilization, not artificial
    RAM allocation, remains the resource target. `program.json` has live handles.
- `NEURAL_SCALE.md` freezes 65,536 fresh TRAIN / 8,192 validation game groups,
  same features/objective/network/reference, new seeds, at most 16 epochs with
  snapshots 1/2/4/8/16. Pipeline generates, audits, trains on MPS and checks every
  JS export. Stage deadline **Nov 29 19:46:55 KST**; global goal/cutoff unchanged.
- Profile: ~72% of later-round generation time copied old trick archives. The
  research-only `simulationAct` omits completed presentation archives, retaining
  current dedup entries and all gameplay/public observation state. Transition,
  full-match trace and counterfactual-row/outcome parity passed; alternating-order
  benchmark measured **2.31× speedup**. Production engine/history unchanged.
- Earlier checks: **305 unit + 113 UI**, plus the newly added candidate-seat
  rotation test passed in the targeted five-test suite; **226 Python (5 optional
  skips)**, check/typecheck, repository format, build and Ruff/format passed.
  Actual MPS cached learning and all exports were separately
  verified. Main 9ade970 Verify and Python CI both passed.
- `FINAL_CONFIRMATION.md` preregisters unopened final comparisons, both mixed
  teammate configurations, legacy regression, direct finalists and 97.5% intervals.
  Added tested absolute pair offsets and configurable interval confidence. The
  final runner/statistical audit is now implemented; actual candidate preflight,
  final execution, runtime tie-break if needed, production integration and release
  remain to be completed after development. Do not treat synthetic tests as final
  model-strength or actual Worker evidence.
- **Next:** poll expanded-data session 12161 and queued 69572. Review expanded-data
  fit and registered full-match comparisons against the now-retained early network
  before choosing any further change to training conditions. Keep
  frozen early candidates and independent final data. Final confirmation and actual
  production release remain due at the end of the day. Do not mark goal complete.
- Window: Nov 29 15:46:55 → Nov 30 15:46:55 KST (UTC 06:46:55). Reserve final
  three hours for confirmation/integration/release. `research/day-program/PLAN.md`
  records the complete scope, resource limits, neural plus compact-policy tracks,
  final comparisons and release requirements. Do not narrow the goal to this pilot.
- Fresh hardware reading: 16 cores, 64 GiB RAM, 621 GiB free disk, no swap I/O.
  Same-outcome concurrency benchmark: 8/12/14/16 actors achieved respectively
  138.84/180.48/175.05/209.19 rounds/sec. Selected **16 actors** for the CPU-only
  first pilot; all concurrency levels exactly reproduced the same trajectories.
  Aggregate: `research/day-program/resource-benchmark.json`.
- First compact-policy pilot **completed**, session 52573 exited 0: two seeds /
  32 generations / 231,661 rounds. All 768 sampled models passed bounds audit.
  `COMPACT_PILOT_RESULTS.md` and its JSON record development results, not final
  evidence. Detected raw genotype-mean export outside phenotype bounds; excluded
  every original raw-mean probe and reevaluated corrected means. Repair session
  34079 exited 0; `PILOT_MEAN_REPAIR.md` documents the unchanged original run.
- Private runtime (17 hash-bound files) and results:
  `.research-private/day-program-20261129/runtime-pilot/`, `cma-pilot/`, and
  `cma-pilot.log`. Program bounds and next step are in `program.json` alongside
  them. Running code is isolated from edits on main. Caffeinate prevents idle
  sleep only while the job runs. Optimizer/RNG checkpoints are written each
  completed generation; no automatic unverified restart.
- Pilot spec `PILOT.md`: maintained pycma 4.6.0, two seeds, population 24, up to
  16 generations/seed, 128 fresh mirrored round pairs per model, full-match
  development checks every eight generations. Nine policy coefficients learn
  the joint tradeoff between planning, high cards and bombs. This is development,
  not final performance evidence or a deployment gate. Best sampled checkpoint
  showed 58.20% team / 52.73% mixed development win rates on 256 matches each;
  these selected estimates do not establish improvement. Preserve early models.
- Neural choice stage: `NEURAL_PILOT.md`, pure 401-feature private/public boundary,
  paired actual-engine action continuations, 4 policy mixtures and later-round
  score contexts. 64-game engineering smoke / 1,213 branch rows passed replay,
  finite-data, poisoned-private-access and independent face/context checks.
- TRAIN generation **completed**, session 77087 exited 0: 4,096 game groups,
  22,512 choices / 80,100 action branches / 11,202,851 accepted moves in 574.2s.
  Immutable data runtime `runtime-neural-pilot/` has 24 source hashes.
- Earlier pipeline (now complete): exec session **83265**, supervisor PID **75549**, status
  `neural-pipeline.json`, logs `neural-pipeline.log` and phase-specific logs.
  It generated 1,024 separate validation games with 16 actors, audited/replayed
  both splits, fit both registered models and checked all eight JS exports.
  That process is terminal; use the current handles above for ongoing work.
- Pipeline runtime `runtime-neural-fit/` has 31 source hashes; it verifies the
  data-generating source files match the original TRAIN runtime. Learner updates
  add ≤4 GiB MPS tensor caching and export fixtures, not changed labels/features.
  Real cached-MPS update/evaluation smoke passed using generated data. Actual
  update benchmark: MPS ~668k vs CPU-two-thread ~225k groups/sec; this is kernel
  throughput, not total training throughput. Larger replay uses bounded batches.
- Prepared `COMPACT_VALIDATION.md`: eight audited compact candidates, fresh
  512 team / 256 mixed mirrored full-match pairs each. Run its Python driver with
  14 actors alongside the GPU learner **after validation generation ends**.
- New pool/optimizer bridge tests cover initializer parity, mirrored baseline,
  serial/parallel equivalence, real Python→Node interaction and checkpointability.
  Fixed a graceful-close pipe leak before launch; the repaired bridge exits 0.
  Checks passed: npm check, 295 unit + 113 UI tests, format check, build, locked uv
  metadata, Ruff and 222 Python tests (five existing opt-in GPU tests skipped).
  CMA manifest and uv.lock changed together. No gameplay default/version change.
- Current additional checkpoint checks passed: check/typecheck, **300 unit +
  113 UI tests**, format, build, Ruff/format and **225 Python tests** (five existing
  optional GPU tests skipped; new GPU paths separately ran on actual MPS).
  Initial unit-suite attempt hit sandbox Unix-socket EPERM; unchanged suite
  passed with local socket permission. Build succeeded; sandbox blocked only
  Wrangler's user-directory diagnostic log, not generated types/artifacts.
- **Next:** finish/audit neural pilot data, train two registered MPS networks,
  verify JS inference parity and full-match development performance. Reassess data
  size and bottlenecks before expanding. Evaluate valid compact checkpoints on a
  larger development population. Keep independent final population unopened,
  then complete final confirmation and actual release/live verification. A pilot
  checkpoint is not completion of the one-day goal. Main checkpoint 9a679d3's
  Verify and Python CI both passed; production default is unchanged.

## Bot application evaluation closed — November 29

- Completed the user's requested continuation through numerical portability,
  fresh actual-engine data generation, MPS training, full-match evaluation and
  regression checks. **A reliable bot-strength improvement was not achieved.**
  Do not describe research completion as a successful model release.
- Old neural candidate: 2,048 matches, team/mixed win rates 45.12%/46.39%, gates
  failed. Corrective actual-engine learner: 90,112 paired branch rounds, 4,864
  disjoint own-hand contexts, 32-context/768-branch replay audit, two MPS models;
  no eligible validation candidate and no final TEST generated. Duplicate-plan
  repair: 2,048 more matches, 48.05%/50.10%, superiority gate not met. These
  studies are closed; do not reuse their final deals, loosen gates or auto-resume.
- Results, source checkpoints and retrospectives are linked from
  `research/RESULTS.md`. Private trajectories, raw checkpoints, environments and
  credentials remain ignored. Only synthetic inference fixtures/weights and
  aggregate result manifests are tracked. No human records were used.
- Default policy remains `structure-gentle-declarations-v3`. No neural model or
  experimental remainder planner is imported into the default gameplay path.
  Internal strategy injection supports deterministic evaluation; the server
  never reads it from client messages. No version bump or Worker deployment;
  package remains 0.8.51. Use `[CF-Pages-Skip]` for these main checkpoints.
- Fixed the standard `format:check` command to enumerate tracked/unignored Git
  files instead of traversing millions of private research artifacts. It still
  checks new source files and respects Prettier ignore rules.
- Final local checks passed: `npm run check`, 292 unit + 113 UI tests,
  `npm run format:check`, build, Ruff/format and 219 Python tests (five existing
  opt-in GPU tests skipped). The new MPS→CPU transfer regression also passed on
  the actual GPU in the elevated training environment.
- Fresh real local Worker capacity/auth/reconnect/bot-flow, idle and full game
  flow suites all passed; Worker was stopped. No production load or physical
  device test. All study/training sessions finished; no new automation was made.
- Remaining research objective: demonstrate improvement against the actual
  incumbent in full matches. A future separately registered study should test
  better regularization/data design and joint plan/lead-control evaluation;
  the observed defects and failed candidates do not establish a winning policy.

## Bot completion work — November 29 (earlier running snapshot)

- Closed the old learned-model application check: 2,048 matches; candidate win
  rates 45.12% (three bots) and 46.39% (one with incumbent teammates). Both gates
  failed. Numerical parity was correct; no neural policy was activated. Evidence
  and retrospective: `research/declaration-integration/RESULTS.md`, source
  checkpoint `f6ef7c1`.
- A separately registered actual-engine corrective study generated 90,112 paired
  branch rounds / 14,452,247 accepted actions. Replay of 32 contexts / 768 branches
  and independent encoding of all 4,864 hands passed. Two MPS networks trained
  64 epochs; no checkpoint/threshold qualified. Later validation loss increased.
  A first-epoch MPS→CPU double conversion failure was repaired and GPU-tested
  before restarting unchanged seeds/data/hyperparameters. Closed evidence is in
  `research/declaration-current-engine/RESULTS.md`, checkpoint `540334f`. No final
  population was generated for that failed selector; do not rescue/tune it.
- Found a separate deterministic remainder-planning defect: initial legal groups
  were bound to particular physical card IDs, so playing the first straight hid
  the remaining duplicate straight. A regression reproduces unnecessary Queen
  bomb use. The single candidate rebinds legal patterns to remaining cards while
  respecting suits/specials, leaving costs and rules unchanged.
- Candidate source and fresh evaluation protocol:
  `research/duplicate-plan/PLAN.md`. Smoke (eight full matches) and reproducing
  tests passed. On 256 synthetic 18-card hands, planner mean 0.3825 ms, p95
  1.2877 ms, max 2.5520 ms (local CPU only). A fixed 2,048-match final is running
  under `.research-private/duplicate-plan-20261129/final/` (session 2619).
  Default production selector still uses the incumbent; internal strategy
  injection is never read from a client message. Do not ship before adoption
  gate, full regression and local Worker validation. No version bump/deployment.

## Portable declaration model preparation — November 29

- The user requested completing bot improvement after the closed research study.
  Added a separately registered application evaluation in
  `research/declaration-integration/PLAN.md`; old studies remain immutable.
- Exported only the two previously selected structured epoch-32 networks and
  normalization with pinned source/checkpoint hashes. Raw checkpoints and all
  gameplay/training records remain ignored. The portable JSON is a synthesized
  inference artifact, not a human gameplay export.
- All 182 features and predictions match original PyTorch on 96 fresh synthetic
  fixtures within 1e-9 points. Input validation/privacy and full-match evaluator
  tests passed. Local inference: 5,000 calls, mean 0.0154 ms, p95 0.0162 ms;
  this is a local CPU benchmark, not a Worker latency guarantee.
- Engineering smoke completed eight matches without action/integrity failures.
  The fixed final run evaluates 2,048 matches against the current-main heuristic,
  including mixed teammate configurations, using eight local workers. No interim
  performance selection. Results stay in ignored
  `.research-private/declaration-integration-20261129/final/`.
- Initial check, 284 unit + 113 UI tests, build, Ruff/format and 215 Python tests
  passed (five opt-in GPU tests skipped); two further evaluator tests passed.
  Model remains research-only until the registered adoption gates and application
  regression/Worker checks pass. No release or deployment yet.

## Trunk-based integration checkpoint — November 29

- The user requires all development to use `main` as the canonical trunk.
  Integrated checkpoint `d8440d2` and its research history with current main
  `a935033` in an isolated worktree. AGENTS and CONTRIBUTING now record this
  workflow; retain short-lived isolation only when needed for safe integration.
- Preserve main's 100-identity/20-room limits, current mobile UI/audio recovery,
  preparation/turn timing, corrected settlement, private rooms, per-room compute
  isolation and byte-accounting optimizations. Merge the rule-based bot
  declaration policy, authenticated spectator hand projection and completed-round
  training-record retention. The learned experimental model remains research-only.
- Declaration permission is carried through internal engine requests/cache keys;
  human timeout/disconnect fallback cannot declare on the player's behalf.
  Spectator projection exposes only dealt card fields (first ten during Large),
  never exchange choices/receipts or credentials; players receive only their hand.
  Byte-cap pruning retains completed/pending pools with linear removal and a
  cached-size fast path. Added integration regressions cover these boundaries.
- Node 26 validation passed: check, 281 unit + 113 UI tests, full format check,
  build and exact-byte/pruning tests. Explicit-GC ownership test retained zero
  states/sockets/engines after creating 300 each. Python Ruff/format/syntax,
  locked dependency validation and 215 tests passed; five opt-in GPU tests skipped.
- Real local Worker suites passed: capacity/authorization/reconnect/bots,
  idle expiration, preparation/turn/Dragon/Dog flow and private-room access.
  Initial flow/capacity runs were interrupted by source hot-reload/alarm
  cancellation; both passed after freezing code and starting fresh Workers.
  Local Workers were stopped. No production load or physical-device test.
- This is a saved integration checkpoint, not a release: package version stays
  0.8.51, use `[CF-Pages-Skip]`, and do not deploy the backend. Ignore rules still
  exclude private datasets, weights, environments and generated outputs. Both
  Python projects retain daily uv dependency updates. Closed studies stay frozen.

## User-requested WIP checkpoint — November 29

- Save the existing working tree on `feature/calc-offline`, including research
  history and unfinished UI/audio/strategy changes, as a backup checkpoint.
  This is not a main merge, version change, production release or renewed study.
- Respect `.gitignore`: private research artifacts/model weights, environment
  files, local dependencies, generated types/builds and caches stay local.
  Read-only review found no credential/private-record candidates in the 50
  changed/new files or 395 unique unpublished text blobs across 106 commits.
- Validation passed: `npm run check`, 233 unit + 72 UI tests, `npm run build`,
  `git diff --check`, and a real Worker integration run on isolated localhost
  port 18959/storage covering capacity races, spectator/player isolation,
  authorization, reconnect, bot fill, exchange and forfeit. Worker stopped.
- The initial sandbox test run could not create its local Unix socket; the
  complete test suite passed with local socket access. Repository-wide
  `npm run format:check` failed with `Too many properties to enumerate`.
  An explicit list of all 385 Git candidate files passed the same Prettier
  check with existing ignore rules, without traversing private research outputs.
- Resume from this branch's snapshot; reconcile with current main before any
  release. Closed experiments remain frozen and the research model is not
  connected to gameplay. The preceding research completion remains unchanged.

## Structure TEST passed; research program closed — November 29 07:20 KST

- Supervisor **73835 exited 0**. The registered invocation finished at
  **05:34:40 KST**: all 16 stages passed, **329,728 worlds / 659,456 branches**,
  109,027,506 accepted actions. Four MPS networks completed 2,048 updates.
- Independent TEST of **1,536 hands** gained **+2.927246 own-team points per
  hand**, 95% interval **[+1.777659, +4.084127]**, with **253 Small declarations**.
  Structured selected epoch 32; raw selected epoch 0 (never declare). Absolute
  and paired gates passed, but they are the same contrast against this zero
  fallback. This is not full-game win-rate or production-policy superiority.
- Independent read-only closure review verified four source phases, 47 fit files,
  4,608 TEST evidence files, model/decision/statistics bindings, all 24 runtime
  files, two dependencies and committed protocol. No discrepancy or new replay,
  inference, bootstrap, training, application change or deployment.
- See [final result and retrospective](../research/torch/STRUCTURE_FEATURE_RESULTS.md).
  Validation MSE still rose late; program-wide repeated-comparison error was not
  controlled. Fresh replication, actual declaration-policy comparison and mixed
  callers/human teams remain future work. Preserve all closed artifacts.
- No research jobs remain. The complete registered 12-hour launch window no
  longer fits before the unchanged **November 29 16:47 KST** cutoff. Close the
  current research program and automation 24; do not shorten limits, repeat TEST
  or start another attempt merely to fill the remaining time. No deployment.

## Structure validation data ready; models fitted — November 29 05:20 KST

- TRAIN and both VALIDATION data audits passed. All **317,440 worlds /
  634,880 paired branches** are ready: TRAIN 262,144; validation planning
  49,152 and independent evaluation 6,144. Validation contains **768 distinct
  own-hand contexts**; simulation worlds are not independent hand samples.
- Verified-input sealing completed **05:19:47 KST**. Four 6,401-parameter MPS
  models completed 32 epochs each / 2,048 total updates; fit stage ended
  **05:20:25 KST**. Bounded independent review verified three input files and
  all 47 fit artifacts. No replay, inference or statistical rerun was added.
- Structured epoch 32 provisionally gained **+3.044434 own-team points per
  hand**, validation interval **[+1.650391, +4.506897]**, 127/768 Small Tichu
  calls. Selector chose structured 32 and raw 0. This is checkpoint-selection
  validation, not final TEST or full-game improvement evidence.
- Sole supervisor **73835** continues stage 10, independent model audit.
  At this snapshot no model-audit completion, TEST context or failure exists.
  Keep the frozen conditional TEST workflow and 13:33 KST invocation deadline,
  within the original November 29 16:47 KST program cutoff. No deployment.

## Structure trial TRAIN generated; audit active — November 29 03:22 KST

- Sole supervisor **73835 remains running**. TRAIN generated **262,144 worlds /
  524,288 paired branches** from4,096own hands, with86,667,760accepted actions.
  Generation finished **03:02:19 KST** in **89.28 minutes**, then stage02 began
  the exclusive sixteen-worker independent audit.
- At03:22:34 there were **66,903 replay-start receipt directories (25.52%)**,
  zero fully published shards and no global audit completion. This live count
  describes replay starts, not verified data or whole-study completion.
- Bounded independent read-only review confirmed start/claim/context/manifests/
  generation/stage bindings,24runtime files,2dependencies and committed protocol.
  No discrepancy, parent/shard failure or fit directory. VALIDATION generation
  and actual gradient fitting remain pending; no new policy score exists yet.
  Keep the frozen invocation and13:33:02 deadline within the original16:47 cutoff.

## Fresh hand-structure comparison launched — November 29 01:34 KST

- Registered `research/torch/STRUCTURE_FEATURE_COMPARISON.md` in **93561d5**
  after independent method/protocol review. Raw118 already contains the known
  own-hand information; the new hypothesis is whether explicit natural-card
  interactions improve learning. Add64 rule facts versus64 zero-padded inputs:
  rank counts, pair/triple/exact-four availability and natural run lengths/ends.
  No strategic payoff or fixed action preference is imposed; Phoenix is not
  substituted in these derived features. Both arms retain all raw observations.
- Both arms use **182→32→16→1, 6,401 parameters**, MSE, identical fresh hands,
  matched seeds/initialization/shuffle and32epochs per seed. Four models would
  perform2,048updates. Nominal capacity is matched, active feature count is not;
  interpret this as one feature-addition recipe, not a general architecture claim.
- **184 manual tests** passed (source20, auditor/pool52, runner37, learner31,
  independent model/statistics44). Natural-run presence patterns were exhaustively
  checked on synthetic masks; separate MPS12checkpoint/NumPy288row checks and
  257-observation predictor batch checks passed. Six component approvals bind
  24runtime/review files and both Python dependency manifests before enrollment.
- Sole supervisor **73835** started **01:33:02 KST**, with690,368,008,192free
  bytes. All **4,864 TRAIN/VALIDATION contexts** are sealed. At01:34:10, TRAIN
  had2,073published world files and2,073receipts; these are unaudited live counts.
  No failure record or actual fitting yet. Maximum6,400hands/329,728worlds;
  eight source workers alternate with sixteen exclusive audit workers.
- Structured must pass unchanged VALIDATION mean>=1, lower95>0,32calls before
  any TEST. A single paired TEST requires absolute usefulness AND positive
  structured-minus-raw lower95. No TEST planning, retries, feature/threshold
  tuning, closed-data/weights reuse or deployment. All older studies are frozen.
- Invocation deadline **November29 13:33:02 KST**; global cutoff remains
  **November29 16:47 KST**. Private runtime `structure-feature-comparison/` is
  now frozen. Whole approval SHA
  `cfa2f9a0e4b159c20c4301956923cdfa1f2910518ca1251bae15f142a9d90798`.
  Continue existing two-hour read-only checks; never launch another job over it.

## Matched loss comparison closed; neither learner passed — November 29 01:20 KST

- Supervisor **45719 exited 0**, completed **November 28 23:25:40.858 KST**.
  All 11 executed stages passed integrity checks: **317,440 worlds / 634,880
  branches**, four 4,353-parameter MPS models, 32 epochs each and **2,048 updates**.
  Independent read-only review verified all 47 fit artifacts, model/source seals,
  runtime/dependency/protocol hashes and TEST absence; no recomputation or replay.
- Epoch-32 MSE gained **+0.132650**, 95% interval **[-0.909851, +1.202820]**,
  46/768 calls. Weighted BCE gained **+0.087077**, interval **[-0.392253, +0.541992]**,
  9/768 calls. Both made zero validation calls through epoch 16. Neither met the
  fixed +1/positive-lower-bound/32-call gate; both selected zero, no TEST opened.
  These validation observations do not establish an incremental loss benefit.
- Teacher policy gained **+3.460286**, interval **[+1.934408, +5.070048]**,148calls.
  Both learners reduced TRAIN loss while VALIDATION loss rose late. The larger
  old/new validation numbers come from different fresh hands; do not describe
  their difference as a measured degradation from training longer.
- Learner process **4.145 seconds**, parent fit **37.425 seconds**; generation
  **108.62 minutes**, audit **115.77 minutes**. Data work dominates elapsed time.
  Four fitted networks do not imply a deployed or improved bot. No deployment.
- This invocation and all earlier artifacts are closed/frozen. Active source/fit
  jobs are zero. A prospective review considers one distinct raw-versus-derived
  hand-structure representation test; no new data/fit/invocation yet. More epochs
  or simply enlarging the same network are not supported remedies. Preserve the
  original November 29 16:47 KST cutoff and all no-retry/no-retuning requirements.

## VALIDATION generated; final data audit active — November 28 23:22 KST

- Sole supervisor **45719 remains running**. TRAIN and VALIDATION planning
  audits passed: **262,144 + 49,152 worlds**. Independent evaluation generated
  all **6,144 worlds**; total generated is **317,440 worlds / 634,880 branches**.
  Its sixteen audit shards published successfully; the global final reread and
  completion barrier were still pending at this snapshot. No overall failure.
- TRAIN audit parent stage took **90.26 minutes** and completed 22:38:42 KST.
  VALIDATION planning generation/audit took **17.66 / 19.92 minutes**. Independent
  value generation took **2.03 minutes**; its audit began **23:18:22 KST**.
- Bounded independent review confirmed stages 01–06, cumulative budgets,
  completed verified-file hashes, decision/evaluation barrier and unchanged
  24-file runtime. No replay, model inference, statistical recalculation or
  runtime edits were performed. Actual fitting/model scores remain pending.
  Keep the sole coordinator, fixed deadlines and existing two-hour updates.

## TRAIN generated; independent audit active — November 28 21:15 KST

- Sole supervisor **45719 remains running**. TRAIN generation finished at
  **21:08:26 KST**: **262,144 worlds / 524,288 paired branches** from 4,096
  own hands, with 86,727,107 accepted actions. Generation stage took
  **88.93 minutes**; this is data generation, not neural training.
- Stage 02 began immediately and runs the sixteen-worker independent audit.
  At 21:15:14 there were **22,760 replay-start receipt directories (8.68%)**,
  zero published complete shards and no global audit completion. This live
  progress count is not certified data or an end-to-end completion percentage.
- A separate bounded read-only review confirmed context/generation/stage
  bindings, all 24 runtime files, two dependencies and the committed protocol.
  No discrepancy or failure record; no new replay, inference or statistics.
  VALIDATION generation and actual fitting remain pending. Preserve the frozen
  invocation, its November 29 07:39:30 deadline and the original program cutoff.

## Matched decision-loss comparison launched — November 28 19:40 KST

- Previous distillation is closed: VALIDATION generation/audit and fitting
  finished, but +0.852865 points missed the fixed +1 gate. No TEST was drawn.
  Its data/models remain immutable; the follow-up uses an entirely fresh
  namespace and tests a different learning objective without lowering gates.
- Registered `research/torch/DECISION_LOSS_COMPARISON.md` in **456d9f1**, with
  pre-draw per-hand overlap clarification in **0f1d51c**. Six independent
  component approvals bind 24 runtime/review files and both Python manifests.
  **163 manual tests** pass: source20, auditor/pool52, coordinator37, learner24,
  model/statistics30. Separate MPS fixtures passed 12-checkpoint and 288-row
  independent NumPy checks. Review fixed missing seal chronology validation.
- Sole supervisor **45719** started **19:39:30 KST**, with 709,456,265,216 free
  bytes. All **4,864 TRAIN/VALIDATION own-hand contexts** are sealed. At 19:40:13,
  TRAIN planning had 792 published world files and 792 receipts; these live
  counts are not verified data. No failure record or actual fit exists yet.
- Both MSE and score-loss-weighted BCE use identical fresh hands, matched
  initial weights/shuffles, 4,353-parameter models and 32 epochs per seed.
  Four models total would perform 2,048 updates. A non-futile BCE selection
  opens one paired TEST, requiring both absolute usefulness and improvement
  over MSE. No TEST planning, retries, threshold tuning or closed-data reuse.
- Maximum **6,400 own hands / 329,728 worlds / 659,456 branch rounds**; eight
  source workers alternate with sixteen audit workers. Invocation deadline is
  **November 29 07:39:30 KST**, within unchanged **November 29 16:47 KST** cutoff.
  Read saved receipts only; do not start a second generator, auditor or fit.
- Private runtime/output: `decision-loss-comparison/` under the existing
  adaptive-program directory. Whole approval SHA
  `8aab682167dfafe3bb85d6250ae5d4a32a73050f5522fb9e366eb42731cb45bf`.
  Runtime is now frozen. Continue the existing two-hour checks. No deployment,
  application/version changes or empirical performance claim for the new study.

## Neural distillation completed; practical gate missed — November 28 19:22 KST

- Supervisor **42798 exited 0**; the sole invocation completed at **18:03:11
  KST**. All 11 executed stages passed integrity checks: **317,440 worlds /
  634,880 paired branches**, including TRAIN and both VALIDATION phases. A
  bounded read-only review confirmed the completion/model-seal/selection/audit
  chain, all 26 fit-artifact hashes and absence of TEST contexts or inference.
- Two **4,353-parameter MPS models** actually trained for **32 epochs each**,
  **1,024 optimizer updates** total. The learner process recorded 3.216 seconds;
  the parent fit stage took 36.118 seconds. Generation took 149.77 minutes and
  all audit stages 115.32 minutes; this was not hours of continuous GPU training.
- Epoch 32 declared on **45/768** VALIDATION hands and gained **+0.852865 own-team
  points per hand**, 95% interval **[+0.027629, +1.724447]**. It satisfied call
  count and positive-lower-bound checks but missed the preregistered **+1-point
  mean gate**. Earlier checkpoints declared zero times. The audited selector
  chose epoch zero and stopped for futility **without any TEST**. Analytic zero
  for the fallback is not measured TEST performance; no model was deployed.
- The fresh planning teacher declared on 153/768 hands and gained **+4.038086**,
  interval **[+2.395813, +5.764221]**, on separate evaluation worlds. TRAIN MSE
  fell from 0.103355 at epoch 16 to 0.069677 at epoch 32, while VALIDATION MSE
  rose from 0.129659 to 0.135351. More epochs are not an established remedy.
- This study and its artifacts are now closed and frozen. Active research/
  fitting jobs: **zero**. A prospective independent review is examining whether
  a fresh, matched loss-objective comparison is useful; no new data or fitting
  is authorized by that proposal yet. Original November 29 16:47 KST cutoff,
  no-retry, no-deployment and no-retuning requirements remain unchanged.

## TRAIN verified; VALIDATION generation active — November 28 17:18 KST

- Sole supervisor **42798** generated **262,144 TRAIN worlds / 524,288 paired
  branches**, then passed the full independent 16-worker audit and final input
  reread at **17:16:26 KST**. Parent stage 02 also passed at **17:17:06 KST**.
  A separate read-only review confirmed counts, barrier/source bindings and the
  21,645,619-byte verified artifact hash without replay or model inference.
- Measured parent-stage times: generation **131.48 minutes**, audit **89.27
  minutes**. Current audit throughput is 48.94 worlds/second, versus 9.60 in
  the earlier serial planning study. This is a descriptive comparison across
  different datasets, not a matched whole-pipeline speedup benchmark.
- Stage 03 now generates **49,152 VALIDATION planning worlds** for the 768
  previously sealed hands. Its audit, teacher decision seal and 6,144 separate
  evaluation worlds must finish before fitting. **No actual neural fit yet**;
  no failure record. Keep the sole frozen invocation and all original deadlines.

## Scheduled read-only check — November 28 15:08 KST

- Sole supervisor **42798 remains running** in TRAIN planning generation.
  The live scan observed **150,258 / 262,144 world files (57.32%)** and
  150,260 receipts; these non-atomic publication counts are not audit results.
- No failure record or fit directory exists. Independent audit and actual
  neural fitting remain pending; no stage has completed and no performance
  claim or new timing extrapolation is warranted. Continue the frozen run.

## Fresh neural distillation launched with parallel audit — November 28 13:37 KST

- Registered `research/torch/NEURAL_DISTILLATION_STUDY.md` in **54aebb9** and
  independently approved the complete runtime before drawing any new hand.
  Six component approvals bind 24 runtime/review files and two Python dependency
  manifests. **144 manual tests** pass: source 20, coordinator 32, auditor/pool
  50, learner 17 and independent model/statistics 25. Separate actual-MPS
  synthetic fitting passed independent checks of six checkpoints and 144 NumPy
  forward rows; these engineering fixtures are not actual-study training.
- Integrated **eight source workers and sixteen exclusive audit workers**,
  preserving complete replay checks, durable receipts, input rereads and fixed
  task identities. Full-size metadata fixtures fit every fixed shard quota and
  the parent 128 MiB reservation. Review corrected bootstrap column placement,
  partial-write accounting and premature TEST access before any actual draw.
- One supervisor, exec **42798**, started **13:36:21 KST**, with
  729,334,407,168 free bytes. All **4,864 TRAIN/VALIDATION contexts** are sealed.
  At 13:37:16 KST, TRAIN planning had 197 world files and 197 receipt files;
  no failure record was present. Generation is active; the neural fit has not
  started. The 12-hour invocation deadline is **November 29 01:36:21 KST**,
  within the unchanged program cutoff **November 29 16:47 KST**.
- The fresh maximum is **6,400 hands / 428,032 worlds / 856,064 branch rounds**.
  The earlier proposal's aggregate arithmetic was wrong; allocations are
  unchanged. Two 4,353-parameter models learn 64-world teacher targets after
  input verification. VALIDATION/TEST use eight separate value worlds per hand;
  an unsuccessful validation gate ends before TEST, without a retry or retuning.
- Whole-runtime approval SHA
  `4f6136870b044bca9b12e305c9f0a2a73c834af5bd6578adbae67546a1da23cc`.
  Runtime and outputs in private `neural-distillation/` are now frozen. The
  existing two-hour check must read saved stage/phase receipts; never launch a
  second generator, auditor, fit or analysis. All prior studies remain closed.
  No deployment, application change or version bump. The measured 5.36× manual
  replay gain is not yet a measured whole-study speedup or model improvement.

## Local throughput improvement — November 28

- Verified 16 physical CPU cores (12 performance + four efficiency), 64 GiB
  RAM and no competing training process. The preceding study's serial auditor
  dominated elapsed time: 96.6 minutes auditing versus 18.4 minutes generation.
- Implemented a new private bounded worker pool and measured 512 manual world
  replays per setting, retaining full checks and durable receipts. One/four/
  eight/twelve/sixteen workers took **53.23 / 18.07 / 11.87 / 10.43 / 9.93 seconds**.
  All results matched; sixteen achieved **5.36×** serial throughput. The bounded
  benchmark completed in 148.51 seconds with 1.50 GiB sampled peak process RSS.
- Fifteen helper tests and syntax checks pass; independent source review found
  no blocking issue for the manual benchmark. No closed study was replayed.
  `research/torch/LOCAL_THROUGHPUT.md` records measured scope and integration gaps.
- Next fresh runtime should use an exclusive **16-worker audit stage** after
  eight-worker generation, preserving seeds, canonical merge, durability and
  whole-source final verification. Extra worker-data/heap and pre-write disk
  bounds need complete integration tests/review before new actual data. This
  transport is not yet the actual-study auditor; there are zero new neural jobs.
- The old nine-hour TRAIN estimate could become roughly three hours if this
  component gain transfers, before preparation/margin; it is not a measured ETA.
  The November 29 16:47 KST cutoff is unchanged. Continue prospective fresh
  distillation registration and integration, with the existing two-hour check.

## Planning screen passed / Neural next-step review — November 28 11:42 KST

- Supervisor **46196 exited 0** and completed at **11:22:48 KST**. All six
  stages passed: **55,296 worlds / 110,592 branch rounds** generated and
  independently verified. The actual planning policy declared on 170 of 768
  hands; across all hands its independently evaluated gain versus never
  declaring was **+4.33105 own-team points**, 95% interval
  **[+2.69204, +6.02952]**. The preregistered exploratory practical gate passed.
- A separate read-only review confirmed completion/statistics/decision-seal and
  verified-source hash bindings without new replay, inference or statistical
  computation. Always declaring averaged -34.07064 points; this descriptive
  baseline was not substituted for the registered policy.
- This is a simulator-policy result under one fixed caller and native
  continuations. **No neural model was fitted or deployed** in this screen.
  It does not establish neural distillation, human-team/full-match strength or
  program-wide multiple-testing control. The closed experiment's runtime and
  all data remain immutable; opened evaluation hands must not become training.
- Current research/training jobs are zero. The user's question about when
  neural learning can resume prompted a prospective independent review of
  fresh teacher-to-model distillation, using the positive screen as motivation.
  New data, model and evaluation contracts still need registration and runtime
  checks before fitting. Global cutoff: November 29 16:47 KST, unchanged.

## Two-hour check / Planning verified, evaluation active — November 28 11:09 KST

- Supervisor **46196** is still running without a failure record. Planning
  generation completed **49,152 worlds / 98,304 branch rounds**, with
  16,265,738 accepted actions and 1,077,339,921 world bytes. Generation used
  981.376 seconds; these are simulated branches, not complete matches.
- The independent planning audit **passed at 11:08:59 KST**, verifying all
  49,152 prefixes and 98,304 branches. Its parent stage also exited successfully;
  this is stronger than observing completed per-world receipts. The verified
  planning artifact is 3,854,535 bytes and passed the final bounded reread.
- All **768 decisions** were constructed, checked and sealed before evaluation.
  The decision-audit completion and parent stage are successful. Global seal SHA
  `d70fd13e2f411f4b5676802bd98a3191f19e6819b71b6eac96492a00a630eec9`.
  A separate read-only status review confirmed these phase transitions without
  another replay, whole-dataset rehash, analysis or test run.
- Evaluation generation began **11:09:34 KST**. Its 6,144 independent worlds,
  source audit and final statistics remain pending at this observation. No
  playing-strength result exists yet; models fitted/gradient updates remain
  zero. Keep the single invocation and frozen artifacts unchanged; its deadline
  remains 15:27:16 KST, with the program ending November 29 16:47 KST.

## Two-hour check / Conditional planning started — November 28 09:27 KST

- Registered the distinct, independently reviewed planning-policy screen in
  **b4e0328** (`CONDITIONAL_PLANNING_SCREEN.md`). It samples possible hidden
  hands at decision time rather than fitting another value predictor. There are
  768 fresh own-hand contexts, 64 planning worlds and eight disjoint evaluation
  worlds per context: **55,296 worlds / 110,592 paired branch rounds** maximum.
  Decisions use exact positive planning-gain sums and are globally sealed before
  evaluation. No old outcomes or favorable hands are reused; no neural fitting.
- Five independent component approvals and **93 manual/synthetic tests** pass:
  source 16, coordinator 28, independent auditor 28, Python statistics 21.
  Review fixed a planning-data wrapper mismatch before actual data and added
  cross-module 768-row evidence, nondegenerate bootstrap and cumulative-budget
  fixtures. Ruff, Python syntax and protocol formatting pass. Approval SHA
  `11022c0cb32c126a1938ec55bf1db221a7a6471859b7964e00373930c72a457b`
  binds 18 runtime/review files and two dependency manifests.
- One supervisor, exec **46196**, started **09:27:16 KST** after confirming
  733,184,000,000 free bytes. All 768 contexts are sealed; eight source actors
  are generating planning worlds. Initial observation found 661 published
  worlds and no failure. This invocation ends by **15:27:16 KST**; the global
  November 29 16:47 KST cutoff is unchanged. Models fitted/gradient updates: zero.
- Read existing phase/audit/stage receipts and completion/failure files in the
  new private `conditional-planning/full/`. Runtime and outputs are frozen;
  never launch a second producer, audit, analysis or fitting job. Any result is
  an exploratory single-caller screen, not proof of neural, human-team or live
  performance. No deployment, application change or version bump occurred.

## Progress summary / Replication completed — November 28 07:16 KST

- Supervisor **79696 exited 0**; the fresh technical replication completed at
  **06:51:16 KST**. All 5,120 TRAIN/VALIDATION contexts, 40,960 hidden worlds
  and **81,920 branch rounds** were generated and independently replayed.
  Source and model integrity checks passed; all five stage receipts succeeded.
- Two 16,385-parameter PyTorch models actually trained on MPS for 32 epochs
  each, **1,024 total optimizer updates**. The supervisor spent about 13.9
  minutes generating, 71.4 minutes auditing and 5.5 seconds in the fit process;
  this was not 85 minutes of continuous gradient training.
- No trained checkpoint passed the prespecified validation gate. Epoch 16
  called on 84/1,024 hands and gained -0.80383 team points per context, 95%
  interval [-1.82678, +0.17578]; epoch 32 called on 240/1,024 and gained
  **-4.97498**, interval [-6.74936, -3.22504]. Earlier saved checkpoints made
  zero validation calls. The audited selector therefore chose epoch zero and
  ended as planned **futility**. No TEST contexts or predictions were produced;
  unchanged-policy gain zero is analytic, not a measured TEST result.
- Read-only result review confirmed all 26 fit-artifact hashes and the
  completion/model-seal/selection/model-audit bindings without another replay,
  fit, forward pass or statistics run. All outputs remain frozen; do not retry
  or tune this population. The original metadata-failed pilot remains FAILED.
- Current research and training jobs are **zero**. No model was deployed and
  no application source or version changed. Remaining program time ends
  November 29 16:47 KST; the next step is evidence-based method review, not an
  automatic restart. Keep the existing two-hour check-in and all unrelated WIP.

## Fresh technical replication — November 28 05:25 KST

- Independent methodological review permits one explicitly disclosed technical
  replication of the same unanswered question, because the original metadata
  failure preceded all fitting/TEST and no outcome-tail inspection informed the
  change. **ddc29a0** records the broader-program amendment, original failure
  and `SELECTIVE_PRE_CALL_REPLICATION.md`. Scientific settings and the global
  cutoff are unchanged; all original failed outputs remain unusable and frozen.
- The new sibling `selective-pre-call-replication/` uses a fresh namespace and
  keeps each artifact's initial read cap bound to its hash. The real source-audit
  completion path is shared with the manual 4,096-entry manifest test, covering
  a successful >1 MiB read/recheck/completion and suppression on changed or
  oversized evidence. **108 runtime synthetic tests** and six independent
  component reviews pass; another 12 future-only reader fixtures also pass.
  Whole approval binds 21 files and two dependencies, SHA
  `bfb5a8a7420047ac9aa3a42b68b2469a6044c0a5681fbab5c77cf6aa7060e6c4`.
- One supervisor, exec **79696**, started **05:25:47 KST**, with
  739,059,822,592 free bytes and the MPS preflight passing. All 5,120
  TRAIN/VALIDATION contexts are sealed and eight source actors are running.
  This invocation ends by **13:25:47 KST**; the overall program still ends
  November 29 16:47 KST. No additional automatic retry is authorized.
- Fitted study models and TEST predictions are still **zero** at this handoff.
  Read existing receipts/stage/completion/failure files; do not invoke another
  producer, fit, audit or evaluation. New runtime, reviews and outputs are now
  frozen too. No measured performance gain, deployment or application change.

## Two-hour check / Selective pilot technical failure — November 28 05:12 KST

- Supervisor **25737 exited 1** at **04:43:03 KST**. Source generation completed
  all 5,120 TRAIN/VALIDATION contexts, **40,960 worlds / 81,920 branch rounds**
  in 835.102 seconds. These generated outcomes are not an approved training set.
- The independent TRAIN audit replayed all 32,768 prefixes and 65,536 branches,
  with 32,768 durable world receipts, but then **failed its final file recheck**.
  `splits/train/contexts-manifest.json` is 1,178,627 bytes. Its initial read uses
  the intended 8 MiB allowance; the final `get(name)` call drops that allowance
  and applies the default 1 MiB. The failure is an auditor implementation defect,
  not evidence about model quality, capacity or overfitting.
- The original full audit remains **FAILED**. There is no TRAIN completion,
  shared verified-input seal, VALIDATION audit, fit, model seal or TEST directory.
  Provisional `verified-train.json` and `verified-worlds-train.json` were written
  before the failing recheck and must not be fed to a learner. Existing phase
  receipts do not authorize a second audit or relabeling this attempt as passed.
- Running research jobs, fitted study models, gradient updates and TEST model
  predictions are **zero**. Freeze the original runtime, reviews and outputs;
  never resume or repair this population. Separate read-only postmortem and
  manual large-manifest regression work belongs in the new private sibling
  `adaptive-2026-11-26/selective-postmortem/`. A future study requires an explicit
  methodological decision and its own registration; no new invocation yet.

## Two-hour check / Selective pre-exchange learning — November 28 03:13 KST

- Independently reviewed and registered the separate selective-declaration
  protocol in **3e66819** (`SELECTIVE_PRE_CALL_PILOT.md`). It uses fresh own-hand
  contexts, eight conditional hidden worlds per hand, and paired pre-exchange
  Small/no-call outcomes under exact pinned-main `a187b82` continuations. No old
  TEST hands, weights or favorable diagnostic cases become training examples.
- Fixed maxima are 4,096 TRAIN / 1,024 VALIDATION / 2,048 TEST contexts and
  114,688 branch rounds. The neural policy learns equally weighted eight-world
  means. Whole-face-hand grouping prevents physical-copy or seat variants from
  crossing splits. Two 16,385-parameter PyTorch models retain an exactly zero
  initial policy; no qualifying validation checkpoint means planned futility
  before any TEST context, prediction or outcome, rather than another refit.
- The protocol explicitly fixes ridge normal equations, both models' upfront
  initialization, seed fitting order, raw-point ensemble arithmetic and one CPU
  inference thread. MPS remains required for fitting. These specifications and
  all selection criteria were fixed before any new registered source draw.
- All six independent component reviews pass in the new private
  `adaptive-2026-11-26/selective-pre-call/` directory. **104 distinct synthetic
  tests** pass: 14 source, 17 CPU learner + one explicit MPS fixture, 22 source
  auditor, 25 model/statistics and 25 coordinator. Reviews fixed missing review
  coverage, pre-write pool checks, child lifecycle/failure accounting and a
  one-ULP deadline arithmetic mismatch. These checks are engineering evidence,
  not measured playing strength. Whole-runtime approval binds exactly 21 files
  plus two dependency manifests; SHA
  `0018ab6b73c16856eaae6197aa9edf8d1f5ecf25b7360132c5e87e7c838d554e`.
- The final learner also passed root's separate actual-MPS manual fixture
  (two seeds, one optimizer step each); it used no registered study hands.
  Current checkout check, formatting, 233 unit + 72 UI tests and build pass.
  A sandbox-denied local Unix socket required rerunning the same tests outside
  the sandbox; that run passed. Build retains the nonfatal Wrangler preferences
  log warning. No application source or release version changed in this work.
- One actual supervisor, exec **25737**, started **November 28 03:32:46 KST**
  after its MPS/free-disk preflight (741,260,500,992 available bytes). All 5,120
  TRAIN/VALIDATION contexts and their shared barrier are sealed; eight actors
  are generating the paired world records. Read `full/stages`, split receipts
  and completion/failure files for current progress. Do not start another
  producer, fit or audit. Runtime, reviews, tests and original outputs are frozen.
- **Actual fitted study models and TEST predictions remain zero** at this
  handoff. Source verification precedes fitting; model verification precedes any
  TEST sampling, and audited epoch-zero selection ends before TEST. No measured
  new performance or research deployment yet. This invocation ends by November
  28 11:32:46 KST (eight-hour cap); the overall program's November 29 16:47 KST
  cutoff and two-hour reports remain unchanged.

## Two-hour check / Pre-exchange conditional worlds — November 27 23:05 KST

- Registered the distinct no-fit diagnostic **7267a66** after independent review.
  It holds 128 own-hand/first-ten contexts fixed, samples 32 remaining-deck worlds
  each, and compares pre-exchange Small, post-exchange Small and no declaration.
  All 128 contexts are sealed before any outcome. Native play remains exact
  pinned-main `a187b82`; earlier closed studies and application WIP are unchanged.
- Review caught fixed-seat allocation in uncertainty estimates: bootstrap now
  preserves 22/22/21/21/21/21 contexts by seat. Pooled cross-half covariance may
  include seat effects and is not proof of hand-only signal or profitable calls.
  The timing screen requires at least +5 own-team points, positive lower 95%
  bound and both fixed-half means positive; it is separate from repeatability.
- Five independent component approvals and **76 synthetic tests** pass:
  14 source, 25 coordinator, 22 statistics and 15 auditor. These include all 648
  non-triple settlements, triple/caller outcomes, 108-card/200-point conservation,
  real-engine manual traces through durable JS receipts into Python, and failure,
  time, byte and one-invocation controls. Whole-runtime approval binds 18 files
  plus two dependency manifests; SHA
  `b5002d0ec96d5fcf0e5338a92d66962abc2efd63b46c25e50e00c05b897d83c6`.
- One supervisor, exec **87441**, started **23:25:23 KST**. All **4,096 worlds /
  12,288 branch rounds** completed in **87.617 seconds**, with 2,018,431 accepted
  actions and 128,714,779 world bytes. All 128 contexts were sealed beforehand.
  The supervisor exited 0 at **23:37:00 KST**. Its sole independent audit passes
  all 4,096 common prefixes / 12,288 branch replays in **608.849 seconds**, with
  durable per-phase receipts and no failure. Do not invoke another producer,
  replay, statistics pass or audit; the runtime and original outputs stay frozen.
- The registered timing screen passes: pre-minus-post own-team points average
  **+30.63843**, 95% interval **[+24.39078, +36.97919]**; the fixed-half means are
  +26.34277 and +34.93408. Early-value cross-half covariance is **1,250.504**,
  interval **[859.774, 1,647.827]**, passing the separate repeatability screen.
  This pooled estimate includes possible seat effects; 4,096 worlds remain only
  128 original-hand contexts, not 4,096 independent hand observations.
- Calling on every hand still loses versus declining: pre-minus-decline
  **-31.33423** points, interval **[-38.49756, -24.19797]**; post-minus-decline
  **-61.97266**, interval **[-66.45020, -57.23990]**. The timing benefit therefore
  does not establish a profitable call policy or an improvement to a trained bot.
  Pre declaration-point differences improve relative to post by +39.30664 while
  card-point differences decrease by -8.66821; report both rather than only wins.
- A separate read-only review verified runtime/dependency/context/source hashes,
  every source/phase/world receipt and all aggregate bindings, without rerunning
  games, models or bootstrap. All artifacts total 156,393,022 bytes. Close this
  diagnostic population; a new, fresh-hand selective pre-Small question is under
  methodological review only. No chosen hand tails become new decision rules.
- The independent method review conditionally supports **preregistration
  preparation only** for the separate selective-learning proposal. Before any
  new data/fit, fix whole-hand overlap grouping, initialization/inference,
  validation selector and zero-policy futility, staged audit/sealing order, and
  cumulative time/byte budgets in a new committed protocol. The private proposal
  and `selective-learning-method-review.md/.json` record these concrete gates.
- **Running fits, model inferences and optimizer updates are zero**. This is a
  timing/conditional-uncertainty diagnostic, not a trained policy. Neither screen
  authorizes automatic learning or deployment. Global Nov 29 16:47 KST cutoff
  and two-hour reporting remain unchanged; the existing automation was updated
  to stop describing the already-closed Small-call audit as running.

## Two-hour check / Small-call outcome and overfitting — November 27 21:09 KST

- Supervisor **45164 exited 0** at **19:54:54 KST**. Its one independent audit
  passes in **953.234 seconds**: all 7,168 prefixes, 21,504 stored branches,
  six checkpoints/twelve model states and 4,096 TEST role decisions verified.
  All per-deal/model/decision receipts are durable. Completion/statistics/selected
  artifact hashes match; no producer or audit failure exists. Do not rerun them.
- The selected neural policy made **zero calls in 4,096 TEST opportunities**:
  own-team gain **0**, bootstrap interval **[0, 0]**, against always declining.
  All predictions were finite and negative (maximum -14.7724 points). This is
  exact behavioral equality on this sample, not proof of equality on every hand.
  Ridge called once and lost 100 points: mean **-0.024414**, interval
  **[-0.073242, 0]**. Neural-minus-ridge lower bound is zero, not positive.
  Integrity passes; the primary practical gate and neural incremental gate fail.
- Preserved checkpoints now expose an overfitting/generalization-gap pattern in
  both seeds and their ensemble. From epoch 4 to 64, TRAIN MSE falls
  **0.616228 → 0.046929**, while VALIDATION MSE rises **0.654458 → 0.951976**.
  VALIDATION policy gain falls **0 → -7.597656** own points per opportunity;
  TRAIN gain rises to +18.657227. The first observed reversal is checkpoint
  4→8; missing intermediate checkpoints prevent an exact onset claim.
- The fixed validation-MSE selector correctly retained epoch four, which already
  declined every TRAIN/VALIDATION opportunity. Its validation MSE was only
  0.000664 below the TRAIN-mean constant and 0.002818 above ridge. This supports
  closing the fixed pilot, not selecting another endpoint/threshold from TEST.
  The cause cannot be isolated to capacity, data volume or label noise from
  these records alone; no further fit or TEST inference was performed.
- Independent read-only reviews are `small-call-pilot/result-review.md/.json`
  and `learning-retrospective.md`. All raw artifacts/runtime remain immutable.
  **This post-exchange pilot is closed**, with zero running jobs/fits and no
  deployment. Independent triage is considering a distinct pre-exchange card
  transfer mechanism; no new dataset or fit is authorized without its own
  reviewed registration and concrete engineering checks.
- Only research documents/operational state changed. Application/audio WIP and
  the unrelated 95 unstaged STATUS lines remain preserved. Global Nov 29
  16:47 KST cutoff and the existing two-hour automation remain unchanged.

## Two-hour check / Small declaration learning — November 27 19:05 KST

- Fetched current main **a187b82** and independently compared its shared engine,
  native policy and authoritative server call paths with the frozen reference.
  Main is `structure-gentle-v1`; the old reference has different caller/bomb and
  Dog/Dragon behavior. The old +0.26855 score is not current-production evidence.
  Current-main deployment is documented as v0.8.42; this turn's read-only HTTP
  checks returned 403, so live Worker bytes were not independently verified.
- Main does not autonomously declare Small; earlier learners only chose play/pass
  after forced call scenarios. Independent review selected a distinct missing
  decision: whether one designated seat should call Small immediately after
  exchange, with every continuation fixed to exact current-main native play.
- Independently reviewed and registered **1e8a82d** (`SMALL_CALL_PILOT.md`):
  4,096 TRAIN / 1,024 VALIDATION / 2,048 TEST physical deals, two separate calling
  roles and one shared no-call control, 21,504 total branch rounds. Two fixed
  neural seeds and a linear benchmark use own 18 faces/public opening position;
  no hidden hands, seed, future outcomes or other exchanges enter inference.
  Models/checkpoints are fixed before any TEST outcomes. The whole-deal primary
  practical gate remains +1 own point and positive lower 95% confidence bound.
- Private engineering is in `adaptive-2026-11-26/small-call-pilot/`. All six
  independent protocol/component reviews and **70 synthetic checks** pass
  (40 JavaScript, 29 CPU Python, one separate actual-MPS fixture). Whole-runtime
  `code-review.json` binds 23 files, SHA
  `38aeb3f2ca767c5394ba7e2fa0bc62111e9cd05c2902310a06bf5fe344d5f7ad`.
- One actual supervisor started at **19:36:34 KST**, exec session **45164**,
  output `small-call-pilot/full`. All **7,168 deals / 21,504 branch rounds**
  completed in 143.382 cumulative generation seconds, with 216,682,370 source
  bytes. Hardware is 16 logical CPUs / 64 GiB; generation uses eight CPU workers.
  The fixed two-model MPS fit completed in 2.396 seconds, 1,024 optimizer steps
  per seed, retaining all six checkpoints. Validation MSE selected epoch four.
  This small 62-input declaration task is not a large general gameplay model.
- The selected artifact was sealed before TEST. All 2,048 TEST deals completed;
  its one independent source/model/statistics audit is **running automatically**
  under the same supervisor. Do not invoke another audit or repeat traces.
  Read existing `full/audit/receipts`, `completion.json` or `failure.json` on the
  next check. Raw outcomes and selected epoch do not establish playing strength.
  Running fits are zero; no final performance claim or model deployment yet.
- Current checkout check, format, 233 unit + 72 UI tests and build pass. Build
  retains its nonfatal Wrangler preferences-log EPERM warning. No application,
  deployment or release version changes; the 95 pre-existing unstaged STATUS
  additions and all unrelated WIP remain outside this research change.

## Two-hour check / paired actual team-score screen — November 27 15:09 KST

- Independently reviewed and registered `NATIVE_OUTCOME_SCREEN.md` in **ba70783**.
  A fresh fixed 512-deal population crosses A/B candidate roles and control versus
  one-shot intervention: 2,048 complete round executions, all using the frozen
  corrected-scoring native policy outside the single public endgame choice.
- The primary unit is actual own-team round points, averaged over both roles
  within each deal. A fixed 10,000-resample whole-deal bootstrap and prospective
  mean-at-least-one-point / lower-95%-bound-above-zero gate determine whether a
  separate full-match review is warranted. Old conditional regrets are not its
  expected effect, and no current-production strength or declaration benefit is
  implied. First-four/call outcomes and total-score parity must be audited.
- The policy retains an already-optimal native action, allows at most one attempt
  per round, and qualifies overrides within 250ms inclusive of public preparation
  and durable evidence. Late eligibility results consume the opportunity; an
  uncertified fallback uses the original special-capable native action. Shared
  state/edge/time/artifact caps make the whole study incomplete, never a favorable
  completed-prefix result. Exact runtime review preceded the actual invocation.
- Private `native-outcome` engineering and exact independent reviews pass with
  **72 synthetic tests** (48 JavaScript, 24 Python), including fixed manual full
  rounds through actual policy/observer/Writer interfaces and independent saved
  trace/graph replay. The whole runtime binds 28 code/dependency files and six
  review records. This is engineering evidence, not measured playing strength.
- The one registered producer completed all **512 deals / 2,048 rounds** in
  **293.511 seconds** at `native-outcome/full`: 290,462 states / 345,704 edges,
  1,559,111,107 bytes before completion. Completion hash matches; no failure file.
  Its numeric result remains provisional pending the separate independent audit.
- The one independent audit **passes**, session **39362**, in **237.301 seconds**:
  all 2,048 stored-source replays, 614 graph checks and 512 deal pairs verified.
  Every source/graph receipt is durable; there is no failure file. This new full
  audit does not retroactively repair the old native-regret audit's retention gap.
- Actual own-team gain is **+0.2685546875 points per registered round**, with
  whole-deal 95% interval **[+0.1025390625, +0.4736328125]**. Eleven deal clusters
  improved, 501 were unchanged, none worsened in this sample. The positive lower
  bound passes, but the mean fails the prospective **at least +1 point** floor.
  `integrityPassed: true` and `outcomeScreenPassed: false` remain separate.
- Of 1,024 intervention rounds: 410 had no opportunity, 505 retained an optimal
  native action, 16 changed action, and 93 used native fallback (87 search caps,
  four decision timeouts, two late final qualifications). All stayed in the
  primary denominator. Six of 527 complete solves were too late to use; all 87
  partial solves stayed unusable. No late override was applied.
- The read-only all-16-case retrospective is at private
  `native-outcome/outcome-retrospective.md`: 11 actual gains, five ties, no losses;
  seven successful responses over finished teammates' tops, four lead changes
  and five response-to-pass changes. One immediate finish was deliberately
  delayed for a better final score. These are specific outcomes, not new rules.
- This one-shot branch is **closed under its failed practical gate**: no added
  deals, looser caps, fitted case-derived heuristic, integration or full-match
  rescue. Frozen-native round improvement is not current-production, human-game,
  match-win or neural-model strength. No fitting job or deployment is running.
  Next is independent review of a genuinely distinct, higher-coverage question
  grounded in current code and prior failure mechanisms before any new data/fit.
- Current checkout checks pass: check, format, 233 unit plus 72 UI tests, and build.
  Tests used authorized local IPC; build has the same nonfatal Wrangler log-path
  warning. Application/audio WIP and all closed experiments remain unchanged.
  Global November 29 16:47 KST cutoff and two-hour reports remain unchanged.

## Two-hour check / public native comparison — November 27 13:03 KST

- The new private `adaptive-2026-11-26/native-regret/adapter.mjs` preserves the
  acting hand's real IDs/order and calls the frozen native policy with a new
  public-only allowlist state. Other hands expose lengths only; unknown exchanges
  and private captured bags never enter it. In the certified ordinary-card domain,
  native wish/target output is irrelevant to the meaningful play/pass action.
- Independent source/code review and **23 synthetic tests** pass, including
  180 paired witness/seat comparisons, copy/order ties, mandatory wishes,
  pass-only states, old special tops, negative piles and poison getters.
  No actual-record inference or source game was used for this adapter evidence.
- Registered `research/torch/NATIVE_REGRET_DIAGNOSTIC.md` as **ec43295** after
  independent design review. Fixed 256 fresh native rounds with an explicit
  seven-context declaration mixture; choose each round's first eligible state
  over all turns, seal its public input/native action, then finish all native
  source rounds before searching. The producer's 600s includes source generation;
  independent verification has a separate 600s bound and at most one replay of
  each saved source trace. Combined artifacts are bounded to 1GiB.
- Final exact runtime review and **63 synthetic tests** passed: adapter 23,
  source 12, runner 15 and auditor 13. The one producer completed 256 rounds in
  64.163s: 178 SOLVED, 78 NO_OPPORTUNITY, zero unknowns; 121,296 states and
  146,818 edges, 616,764,234 output bytes. The later graph-only verification below
  confirms five positive local regrets totaling 100.
- The original independent audit **failed** in `stored-graphs` after 40.007s:
  strict comparison distinguishes JSON `0` from computed B-team `-0`. All 256
  allowed stored-source replays completed before that phase, but their detailed
  result arrays were not durably saved. Preserve the original code/output/failure;
  no source may be replayed again. `source-phase-attestation.json/.md` records the
  original execution evidence and this limit, not a completed end-to-end PASS.
- Registered graph-only repair **8f61ce3**, independent exact-code review and ten
  synthetic tests precede the one continuation. It completed in **8.991s** and
  verified all unchanged 178 graphs, public bindings, native children, ties and
  summaries. Source replay/search/model calls added: **0**. Positive regrets are
  20/40/20/10/10; sum/256 is 0.390625 points of conditional minimax regret, not
  measured team-score improvement. Artifacts are `native-regret/graph-continuation`.
  `graphVerificationPassed: true` and `originalFullAuditPassed: false` deliberately
  remain separate; source-history evidence is the original counters/attestation,
  with no retained detailed per-source audit bundle. Do not rerun this study/audit.
- Checkout checks pass: `npm run check`, format, build, 233 unit and 72 UI tests.
  Local-IPC tests required an authorized rerun after sandbox EPERM; build finished
  despite a nonfatal Wrangler preferences-log permission warning. All prior
  studies and unrelated application/audio work remain unchanged. Running fits: 0.
- This asks whether native choices sacrifice guaranteed round margin in a narrow
  public domain. Positive regret is a local counterexample, not expected team
  gain or stronger match play. Capped/NOT_RUN regrets stay unknown; no automatic
  fit or deployment follows. Global November 29 16:47 KST cutoff remains fixed.
- The read-only five-case retrospective is complete at private
  `native-regret/decision-retrospective.md`: two optimal teammate overcalls and
  three optimal passes against opposing singles; no missed immediate hand exit.
  Fifth/sixth-place point transfers and negative captured totals matter, but these
  cases do not justify an unconditional pass/overcall rule. Next is independent
  design review for a fresh paired actual-team-score comparison, with a separate
  complete-match evaluation only if warranted; neither is registered or running.

## Two-hour check / restricted public endgame search — November 27 11:04 KST

- The registered protocol was clarified **before actual data** in **6b546dd**:
  research/input/provenance/graph/solution work remains deadline-bound; only
  bounded retained-metadata shutdown records may finish afterward within the
  existing 8MiB reserve. A payload that misses persistence qualification cannot
  be committed as SOLVED. A global cap remains an incomplete run.
- Final independent runtime review passes, with **68 synthetic tests**:
  quotient 28, search 16, coordinator 15 and separate graph verifier 9. The
  graph verifier received another independent code review. No application source
  or old model/experiment was changed.
- The one fixed actual-record pass finished in **10.626s**: 256 existing TRAIN
  groups / 1,024 decisions, **18 SOLVED in 18 groups**, 1,006 EXCLUDED and no
  UNSOLVED/NOT_RUN cases. First exclusion reasons are 977 not-two-active,
  27 more-than-eight and two special-remains. Search expanded **10,091 states /
  12,283 transitions**. Per-case median/max time was 0.0195s/0.651s; max states
  4,430, output 51,217,838 bytes. All registered resource bounds were respected.
- Output is private `adaptive-2026-11-26/public-endgame/full`.
  **Independent `full-audit.json` passes**: 6,503 frozen bindings, all artifact
  bytes/hashes, independently reconstructed public ledgers/exclusions and all
  18 graphs' physical-subset action completeness, transitions, separate minimax
  values and all optimal root ties. Audit added no source game, search rerun,
  predictor inference or gradient update.
- Coverage is **18/1,024 retained decisions (1.76%)**, not game-wide frequency:
  the inherited query reservoir omits pass-only states. This is exact restricted
  round-margin search feasibility, not superiority to a policy or match optimality.
  New complete source games, terminal source replays, predictor inference and
  gradient updates are all zero. Running fits remain **0**; no deployment.
- Next: review whether a narrowly grounded fresh policy comparison is warranted.
  Do not automatically generate labels,
  fit a model, widen the domain or repeat this completed pass. Preserve the
  November 29 16:47 KST global cutoff and requested two-hour reports.
- `public-endgame/next-method-review.md` and its independent review support a
  separate local-regret question conditionally. First prove a public-only frozen
  native play/pass adapter with preserved own card IDs/order and poison-field
  tests; do not call private `botWish` and merely discard its output. A future
  fixed 256-round probe needs all-turn first-eligible selection from six legitimate
  observers, action/certificate sealing before search, source-inclusive deadlines
  and separate unknown/capped denominators. It is **not registered or running**.
  A local regret is a counterexample, not expected-score or match-win improvement.

## Restricted public endgame feasibility — November 27 09:07 KST

- Implemented private `adaptive-2026-11-26/public-endgame/quotient.mjs` with an
  explicit public-state allowlist. Remaining hands must be certified, ordinary,
  structurally bomb-free and at most eight cards total. Reachable phases are
  two-active play, one/two-active trick, then one-active round termination.
  All six played flags are true; no Dragon/Dog is in the current top/pile.
  Existing Phoenix/Mahjong tops/piles and public wish state remain supported.
- Dependency analysis finds legality, projected transitions and terminal round
  delta depend on retained public fields and captured point totals in this domain.
  No private captured bags, native policy, hidden exchange IDs or invented cards
  enter the quotient. It enumerates all face submultisets plus accepted pass and
  forced collection; representative generators alone do not define its action set.
- Independent feasibility review passes, bound to the frozen three-file engine
  closure and exact helper/test hashes. **28 synthetic tests** cover 648 nontriple
  finish orders, paired full-deck states with different hidden bags/copy aliases,
  2,726 accepted engine transitions, negative Phoenix points, effective Phoenix
  tops, wishes, finished collectors, personal calls and the 1000:1000 tie.
  Unexpected engine exceptions cannot count as expected illegal actions.
  These are bounded differential tests plus source reasoning, not a universal
  formal proof or proof of every synthetic state's complete historical prefix.
- Registered `research/torch/PUBLIC_ENDGAME_SEARCH_DIAGNOSTIC.md` as **63d1d00**
  after independent protocol review. Next is one fixed pass over the same first
  256 TRAIN groups/all retained decisions. Coverage is conditional on the parent's
  non-pass/non-Dog-query reservoir, not frequency across all turns or games.
  Full-width team minimax, exact action sets and independent graph verification
  are required. Per-case limits: 20,000 states/200,000 edges/30s; total limits:
  1,000,000 states/10,000,000 edges/600s/1GiB, with UNSOLVED on a case cap and
  NOT_RUN after a total cap. No heuristic leaf or partial value counts as solved.
- Search runtime and synthetic tests are being prepared; **actual data search
  has not started**, and running fits remain **0**. Exact-code review must precede
  dispatch. No new source games, predictor inference, gradients, policy integration
  or deployment are part of this diagnostic. Preserve the November 29 16:47 KST
  global cutoff and requested two-hour reports.

## Exact public-accounting diagnostic — November 27 07:33 KST

- Registered `research/torch/PUBLIC_ACCOUNTING_DIAGNOSTIC.md` as **482d635**
  after independent protocol review. Pure face counts and conservative own-sent
  lower bounds certify only zero-free-slot or sole-free-slot target hands.
  Every other target stays UNKNOWN; physical copy IDs and hidden hands never
  construct certificates. The closed GRU gate remains failed.
- Independent concrete-code review passes; **17 JS + 11 Python synthetic tests**
  cover both exactness rules, duplicate ambiguity, poison isolation, Phoenix/bombs,
  actual CLI sealing and metric hierarchy. New private helpers are isolated in
  `adaptive-2026-11-26/public-accounting`; no application implementation changed.
- The single fixed read-only pass completed **256 existing TRAIN groups**,
  1,024 decisions / 1,719 queries / 8,595 target cells in **14.30s**. All public
  certificates were sealed before the separate witness-verification phase.
  Independent `independent-result-audit.json` passes: 6,490 bindings, all ledger
  derivations, 1,334 exact/finished labels, 6,876 bit-identical CPU probability rows
  and independent hierarchical metrics/strata. New games/gradients/heldout parses: 0.
- Of 7,350 active query-target cells, **89 (1.21%)** in 43 groups were exact;
  7,261 remain UNKNOWN. Finished 1,245 cells are separate. Sole-free-slot logic
  covers 84 exact cells; own exchange knowledge adds 5 in two groups.
  All certified faces/labels match the witness. Frozen-model classification errors
  on those 89 cells are 19/18 (control/memory seed184211) and 16/17 (seed152793).
- This exposes a narrow deterministic-information gap on reused TRAIN, not fresh
  predictive generalization or stronger game play. No automatic feature fit,
  action rule, policy integration, deployment or failed-gate rescue follows.
  Current running fits: **0**. Next review must account for the low coverage and
  distinguish knowing remaining hands from knowing all rule-relevant state.
  Read `public-accounting/next-method-review.md` and its independent review.
  Review supports only a next source/synthetic public-state sufficiency study:
  structural hereditary bomb absence, all-six-seat declaration ineligibility,
  public transition/reward equivalence without private captured bags, and complete
  face-submultiset/pass/forced-collect action checks. That proof is not implemented
  yet; no actual search, teacher labels or fitting follows before it and a separate
  bounded registration. Global November 29 16:47 KST cutoff and two-hour reports
  remain unchanged.

## Two-hour check / combination predictor result — November 27 07:06 KST

- The fixed pilot finished at **03:55 KST**, in 1,251.19s: 6,144 source rounds,
  four actual-MPS fits × 2,048 updates. The runner and caffeinate have exited.
  Source generation took 733.79s and fits 280.78s combined. Full output remains
  private `adaptive-2026-11-26/combination-prediction/full`; no retry or extension.
- Independent `full-audit.json` passes: 6,468 bindings, 1,003,071 source actions,
  matching initialization/sampling schedules, actual Adam counts and all endpoints
  sealed before heldout use. All 54,112 validation/test prediction rows reproduce
  exactly on CPU; independent NumPy hierarchical metrics/bootstrap agree.
  Audit added zero new source rounds or gradient updates.
- **Information gate fails.** All 1,024 test groups pass coverage, but average
  Brier is control 0.128093 versus memory 0.129356 (lower is better).
  Difference +0.001263, 95% +0.000868..+0.001652; seed effects
  +0.003121/-0.000595. The constant comparison improves (-0.119080), but cannot
  rescue the incremental-memory failure. No policy integration or deployment.
- Read-only first-256-TRAIN-group retrospective (1,024 decisions/1,719 queries)
  also finds mixed memory advantage. Both predictors learned, and the GRU branch
  is active; zeroing it harms its own model while chronology reversal is mixed.
  This is not evidence of useful memory beyond control or a unique failure cause.
  Only final checkpoint/progress survives, so a learning plateau or overfit onset
  cannot be inferred. Preserve immutable progress history in any future fitting
  design. See `endpoint-retrospective.md/.json` and `research/torch/RETROSPECTIVE.md`.
- Current running fits: **0**. This pilot is closed; do not add epochs, pick the
  favorable seed or expand its opened test. The next proposed bounded question
  is exact public-card accounting on existing TRAIN data, with no new source
  rounds or gradients. Require separate protocol/independent review before that
  diagnostic, and do not equate certified-subset prediction with team strength.
  Global November 29 16:47 KST cutoff and requested two-hour reports remain.

## Two-hour check / observable combination prediction — November 27 03:35 KST

- Registered `research/torch/COMBINATION_PREDICTION_PILOT.md` as **5d451d5**
  before fresh data/fitting. This separate information pilot asks whether public
  chronology plus own exchange memory improves another seat's beating-combination
  availability prediction. Passes remain probabilistic evidence, not absence.
  Hidden synthetic hands provide detached labels only. It does not predict actual
  responses or establish stronger team play; the failed legal-support gate remains
  closed. The user's teammate/opponent inference feedback motivates this question.
- Independent exact-code review passes. Verification: 20 JS data tests, 18 model/
  fitter CPU and actual-MPS synthetic tests, 8 evaluator tests and 39 coordinator
  tests; helper lint/syntax/format checks pass. No application implementation changed.
- Actual engineering smoke completed **48 source rounds and four 16-update MPS
  fits in 15.81s**. Independent `combination-prediction/smoke-audit.json` passes:
  257 hash bindings, 8,041 source actions, paired initializations/sample schedules,
  optimizer update counts and all endpoints sealed before heldout evaluation.
  CPU reproduced all 428 heldout prediction rows; independent NumPy recomputation
  matched hierarchical losses, diagnostics and joint group bootstrap. Audit used
  zero new source rounds/gradients. A second reviewer checked the audit helper and
  its five pure tests. Smoke efficacy was not used to select settings.
- Started the fixed full pilot at **03:34 KST** (runner PID 84982, caffeinate 84983):
  6,144 source rounds = 4,096 TRAIN / 1,024 validation / 1,024 sealed test;
  four sequential MPS fits, seeds 184211/152793 × memory/masked control,
  2,048 updates each, batch 128. Four actors are generating source data; counters
  are increasing and no full gradient fit has started at this status snapshot.
  See private `adaptive-2026-11-26/combination-prediction/launcher.json`,
  `full/status.json`, `full-console.log` and `program.json` for current state.
- The runner automatically merges data, fits TRAIN-only endpoints, seals them,
  audits saved features/labels and evaluates fixed endpoints. Whole pilot limit
  is four hours (November 27 07:34 KST); global November 29 16:47 KST cutoff
  remains unchanged. Do not duplicate launch, resume partial fits, replace failed
  cases, retune from smoke/test, or extend a failed gate. Independently audit full
  artifacts before interpreting results. A prediction pass permits only a fresh
  policy-integration proposal with separate team-outcome validation. No deployment.

## Two-hour check / observer-only hand inference — November 27 01:40 KST

- Implemented an immutable full observer record: chronological public actions,
  own first ten/original eighteen/current hand and own exchange memory. Raw
  opponent targets, hidden hands, future data and source identifiers are excluded.
  Public card order and pile are reconstructed from observable events. Ordinary
  passes do not assert missing combinations; mandatory wishes use the engine.
- `research/torch/LEGAL_SUPPORT_FEASIBILITY.md` was registered as 35ee88e,
  with boundary clarification bcd6073 before data. The independent proposal is
  q conditioned on full legal/public replay, not an opponent-policy posterior.
  Private implementation/artifacts are in `adaptive-2026-11-26/legal-support`.
- Independent code review and 41 JS / 24 Python tests pass, including tiny exact
  proposal counts, unavailable-data noninterference, source parity, CLI transport,
  fatal-error separation and artifact-binding guards. ESLint, syntax and formatting
  pass for the new helpers. Application code and unrelated WIP were untouched.
- Engineering smoke completed two cases / four source executions, 21 proposals /
  eight accepts in 1.24s; independent `smoke-audit.json` passes. Full fixed study
  completed 14 cases / 28 source executions, 658 proposals / 224 accepts and
  38,952 attempted prefix actions in 7.94s, with 1,850 inference requests.
- Independent `full-audit.json` passes: 158 bindings, every proposal reproduced,
  224 accepted worlds replayed, 2,482 score rows and 224 full-Q comparisons exact.
  Audit prefix replays are separate verification work, not independent games;
  there were zero extra complete source/terminal-counterfactual games or gradients.
- Final screen **fails**, unchanged: integrity and throughput pass, but case 6
  has one current card-face allocation; the other 13 have 7–16. This case has
  focal seat 3 with four cards and only teammate seat 5 with thirteen remaining.
  Public deck accounting fixes those thirteen cards: allocationWays=1, independently
  explaining the single current allocation. Sixteen latent exchange/first-ten
  worlds are not sixteen different current hands. Do not weaken the gate, replace
  this case, expand samples or proceed to the conditional-gap study from it.
- The record/legality tooling is verified, not a trained belief capability or
  evidence of stronger play. Running gradient jobs: **0**; no deployment.
  Next read-only comparison in `legal-support/next-method-review.md` recommends
  a separate supervised combination-availability pilot: hidden hands as labels
  only, full observable memory versus masked memory, whole-deal splits and an
  unopened prediction test. Independent review is complete and requires exact
  query/label semantics, finished-seat handling, masked-length privacy, matched
  model/budget, grouped splits/bootstrap and execution/time accounting before
  registration and any fresh collection or fitting;
  prediction gains would still need separate fresh team-outcome validation.
  Three-day cutoff November 29 16:47 KST and two-hour reports remain unchanged.

## User feedback / combination inference — November 26

- Added the user's team/opponent hand-inference objective to
  `research/torch/STRATEGY_OBJECTIVE.md`: use observed combinations, contextual
  passes and own exchange memory to investigate leads opponents cannot answer
  and teammates can use. Treat this as probabilistic strategic advice, not a
  hard rule; an ordinary pass does not prove a missing combination.
- Feasibility and independent review are complete. The actual private review
  path is `adaptive-2026-11-26/feasibility-review.md`. Before a new diagnostic,
  specify the exact proposal distribution, separate throughput/diversity gates
  and prove the full observer collector does not expose hidden or future data.
  Program/automation pointers include this feedback. No new sampling or fitting
  has occurred; this is a design direction, not implemented belief capability.

## Two-hour check / captured-score result — November 26 22:54 KST

- Captured-score input pilot completed at 21:36 KST (38m56s); both processes
  exited. Independent full audit passes: 70 frozen files, 39 artifacts,
  144,384 stored feature rows, 8,192 pairs / 64,000 anchors, four actual-MPS
  128-update fits and 4,096 evaluation games. All sources and outputs remain
  unchanged; audit is private `capture-input-pilot/independent-full-audit.json`.
- Outcome gates fail: capture minus initial +1.309 points (paired 95%
  -7.647..10.157), minus masked control -1.592 (-5.850..2.676).
  Lineage changes are +4.902 / -2.285; teacher-reference gap is -26.641.
  No replication, runtime extension, checkpoint replacement or deployment.
- Read-only endpoint review finds no collapse: anchors retain 98.69/99.09%
  ordering. New public inputs are present in about 87% of TRAIN states and P
  becomes nonzero, but its direct effect changes only two/one restricted-pair
  choices. Full policy argmax is not stored and cannot be inferred from pairs.
  The complete learned pair changes have mixed local outcomes across lineages.
  See `research/torch/RETROSPECTIVE.md` and private endpoint retrospective.
- Next bounded question: compare the first actual changed choice followed by
  incumbent continuation against applying the fitted policy throughout a round.
  `POLICY_COMPOSITION_DIAGNOSTIC.md` specifies first 56 existing TRAIN worlds
  per lineage, original source verification and five scored paths (672 replay
  executions total). Control contrasts are diagnostic; the primary screen
  requires supported first-change benefit and supported subsequent loss.
  No new fitting or independent performance samples. Protocol independently
  reviewed and committed as 0d2d7e5 before execution.
- Diagnostic runner/actor passed 49 Python and 11 JS pure tests, plus Ruff,
  syntax, format, independent source/model preparation and code review.
  Integration tests caught and resolved config-transport/object-key-order and
  verification-schema mismatches before any actual replay.
- Actual CPU smoke completes 14 source worlds / 84 executions in 10.66s.
  Independent `policy-composition/smoke-audit.json` verifies 135 bindings,
  original traces/retained states, 40 first-divergence records, 1,520 stored
  float32 scores, 30 unchanged paths, 10,484 inference requests and statistics.
  This is engineering evidence; smoke efficacy never selects settings.
- Full diagnostic completed at 23:21 KST in 64.18s; both processes exited.
  Independent `policy-composition/full-audit.json` passes for 112 TRAIN worlds /
  672 executions, 135 immutable bindings, 298 first-divergence records / 8,724
  scores, 262 unchanged paths and 77,418 inference requests. No fitting occurred.
- Mechanism screen fails: first change +15.179 points (95% -7.237..38.395),
  subsequent effect +5.179 (-10.357..23.042). Divergence counts 41/31 meet the
  count criterion, but no supported subsequent loss is observed. Do not infer
  compounding failure or launch policy-refresh fitting from this result.
- Next work is read-only information-reliability feasibility review, assigned to
  `preference_design`, recorded at private `information-reliability-feasibility.md`.
  Assess complete public history, own exchange knowledge and mandatory-wish
  constraints before proposing any hidden-world sampling. Legal support is not
  automatically a valid posterior. No gradient job is currently running; a new
  diagnostic needs a defensible design, preregistration and independent review.
  Private program state and automation24 record this next step; global deadline
  and two-hour reports remain unchanged.

## Continued learning / public captured-score input — November 26 20:10 KST

- The user withdrew an accidental background-sound question and requested
  continued learning. No audio/UI work was changed by this continuation.
- Corrected-scoring challenger pilot is complete, independently audited and
  closed: 8,192 pairs, 64,000 anchors, four 128-update MPS fits and 4,096
  evaluation games. Candidate minus initial +1.455 (95% -7.044..9.785), minus
  control -0.811 (-8.790..7.139). Gates fail; no expansion or deployment.
  Private `challenger-pilot/independent-full-audit.json` binds all results.
- Read-only retrospective shows limited policy change (roughly 3% of TRAIN
  argmax), about 37% tied challenger targets and about 49% identical alternatives.
  No initial minibatch's inherited-Adam direction increased outcome loss; reset
  would also multiply update size. Do not assume collapse, optimizer failure or
  insufficient runtime. See `research/torch/RETROSPECTIVE.md` and private
  `challenger-pilot/retrospective.md` for evidence and limitations.
- Public captured-score ownership is omitted from current frozen model inputs.
  Its relevance diagnostic was preregistered in
  `CAPTURE_CONTEXT_DIAGNOSTIC.md` (04f961b), then code/smoke/full audited.
  Private `capture-context/full` exactly replays 112 existing TRAIN rounds,
  448 states and 1,133 branches. Original traces/returns and all 51 parent
  sources remain unchanged. This is replay diagnosis, not fresh evaluation.
- Already-captured point contributions affect action gaps in 39/46 distinct
  source rounds, passing the predefined five-round-per-lineage relevance screen.
  `capture-context/independent-full-audit.json` binds the exact completion,
  manifest, events, report and screen. This supports a new information-input
  experiment, not a claim of improved play or proof of the earlier failure cause.
- Conditional next pilot preregistered as 3573355:
  `CAPTURE_INPUT_PILOT.md`. Private `capture-input-pilot` adds six seat-relative
  public point inputs through a zero-initialized projection; control masks them
  to zero in the same architecture. Both arms share fresh data, original
  MLP/Adam, fixed heads, 128 updates, anchors and evaluation conditions.
  Model/fitter synthetic CPU/MPS checks, adapter reviews and 39 coordinator
  guard tests pass. Global November 29 16:47 KST deadline is unchanged.
- Actual MPS engineering smoke completed in 27.06 seconds: two lineages each
  with 28 pairs, 256 anchors, two eight-update fits and 56 evaluation games.
  Independent audit verifies 70 frozen files, 39 artifacts, all 1,136 stored
  feature rows, initializer/Adam/head preservation and paired statistics.
- Separate initial-policy parity replays the same 28 tasks in both formats,
  56 executions total: 1,944 queries / 7,087 option rows have identical original
  inputs, full scores, choices and final results. It adds no independent
  performance samples. Independent parity addendum passes; all smoke efficacy
  remains excluded from setting selection.
- Full capture-input pilot launched November 26 20:57 KST, PID 30916 with
  caffeinate 30917. The exact audited source is frozen; process and growing
  data journal verified. Generation/update cap is November 27 00:57 KST;
  read-only evaluation may drain afterward within the global deadline.
  `capture-input-pilot/launcher.json` binds both audits and completion hashes.
  Private `program.json` and existing two-hour automation 24 now point here.
- Next: independently audit the full fixed endpoint and its 4,096 evaluation
  games before any replication. Failed gates close this pilot; no automatic
  extension or deployment. Application WIP remains untouched. Workspace checks,
  233 unit + 72 UI tests, format and build pass. One sandbox-blocked Unix-socket
  test passed when the same suite ran with the required local socket access.

## Two-hour check / corrected-scoring challenger pilot — November 26 18:40 KST

- Original four learners are complete, with zero recorded errors. Final counts:
  CPU 744,751 cycles, original GPU 697,651 rounds, enhanced 324,321 and calls
  348,067. Independent final audit verifies all 70,000 raw evaluation rounds,
  35 condition summaries/intervals, call-scenario reports, 57 frozen source
  hashes and selected-weight provenance. All promotion gates failed; no model
  was deployed. Every result is **legacy scoring**, not current-rule strength.
  Audit: private `monitor/independent-final-audit-2026-11-26-1840.json`.
- CPU selected warm-411 cycle 566,417; all three GPU teacher/student selections
  retained their initial bests. All 25 recorded processes exited and locks are
  absent. Do not restart these closed runs. GPU training checkpoints deliberately
  precede finalization; terminal status, final reports and raw coverage establish
  completion. The exact last gradient timestamp was not logged; the dispatch
  cutoff and already-issued-work drain are verified, not a hard 18:00 stop.
- Corrected-scoring coverage completed and passed independent audit: 112 source
  rounds, 448 retained decisions, 56 shared deal clusters, 2,224 distinct branches
  plus 16 separate repeat probes. All 49 source hashes, 3,426 feature rows,
  frozen scores/choices and stored summaries reproduced. Audit: private
  `adaptive-2026-11-26/coverage-scoring-v2/independent-full-audit.json`.
- Challenger B minus uniform C is conditionally +12.254 points, shared-deal
  cluster 95% interval 1.941..22.481; each lineage's interval includes zero.
  B still trails incumbent A by 15.737 points and has 83 strict sign reversals
  across continuations. This supports testing alternative sampling, not a
  strength claim or treating B as correct. Do not reuse inspected data for fit.
- Fresh one-factor fitting pilot preregistered in `CHALLENGER_PILOT_PLAN.md`,
  commits dc0126d/e716fcc: uniform versus highest-scored distinct challenger,
  actual corrected-rule terminal returns, matched initializers/anchors/updates.
  Two seeds, 4,096 pairs and 32,000 anchors each; 128 MPS updates per arm;
  256 mirrored evaluation pairs per seed. Team-margin gates use a fixed 50:50
  lineage-stratified bootstrap. Tactical frequencies are diagnostics only.
- Additive private code lives in `adaptive-2026-11-26/challenger-pilot` over
  the unchanged 49-file corrected-scoring source. Engineering review and a
  separate 28-pair / 256-anchor / eight-update MPS smoke precede full launch.
  Four-hour pilot cap and global November 29 16:47 KST cutoff apply.
  No production change or release is included in this research preparation.
- Retain three failed engineering attempts and their source snapshots: strict
  legacy initializer verification rejected the scoring migration before data;
  the next attempt finished one lineage but expected wrong evaluation filenames;
  the third generated seven source rounds that all hashed into one partition.
  Repairs preserve actual legacy ancestry with a scoped verifier, use the
  evaluator's real artifact contract, and preflight only planned source IDs for
  the small smoke split. No outcome-based tuning or full-pilot setting changed.
  Clarifications committed as e8e25b9, 81c11cf and b12c39a.
- Final coordinator/source checks: 68 synthetic tests, 23 Python and four JS
  data-adapter tests, Ruff/format/syntax and independent code/property reviews
  passed. `smoke-balanced-v4` completes in 26.61 seconds: two lineages each
  generate 28 pairs/256 anchors, four fits execute eight updates on actual MPS,
  and eight policy/lineage combinations complete 112 evaluation games. All
  completion artifacts are saved. Independent end-to-end audit passed at
  `challenger-pilot/independent-smoke-audit.json`: source/ancestry, raw choices,
  preserved heads/Adam, sampling, actual MPS cap metadata, raw games and
  stratified summaries reproduced. Smoke efficacy is not a selection signal.
- Full pilot launched **19:13:49 KST**, with generation/update cutoff
  **23:13:49 KST**. Read `challenger-pilot/launcher.json` and `full/status.json`;
  initial PID 82139 and caffeinate 82140 are live, first lineage data generation
  is progressing. Manifest confirms 4,096/32,000/128/256 and no smoke split
  preflight for the full run. Automation 24 retains the requested two-hour
  reports and the global November 29 cutoff, with current pointers and rules.
- Next check: audit complete new-rule data, fixed fitting contracts and all
  4,096 evaluation games before deciding replication eligibility. If gates fail,
  close and diagnose this method; do not silently extend it. Passing authorizes
  only separately registered replication, never automatic deployment.

## Corrected fifth/sixth scoring and research migration — November 26

- User identified the just-shipped scoring fix. Main commit 4444b66 / v0.8.32
  sends fifth-place captures to the first finisher's team and sixth-place
  captures plus hand points to the sixth player's opposing team. First–fourth
  captures, triple victory and individual declarations retain their rules.
- Independently ran the release worktree's game tests: 30 passed, including all
  648 non-triple finish orders and negative Phoenix captures. Earlier coverage
  used a seat order where old and new recipient teams happened to coincide.
- Ported only that scoring block and its permutation regression into this
  research checkout; preserve unrelated WIP. Current research engine game tests
  also pass 30/30. Do not copy the release's separate score-history code into
  this older engine or recalculate already completed rounds.
- All four active frozen learners and the completed first coverage diagnostic
  still use the old rule. Preserve them as legacy-scoring runs through their
  existing stop/finalization path, with no current-rule performance claim.
  Never mix their return labels/replay with new-rule training. Their weights
  can only serve as explicitly identified pretrained initializers.
- Earlier studies and the 512-match declaration comparison also used legacy
  scoring. Preserve their measured outcomes, but do not use them as evidence
  of corrected-rule playing strength. Legal-action and implementation checks
  remain distinct from those performance claims.
- The three-day deadline and two-hour cadence remain unchanged. The next
  diagnostic moves to private `adaptive-2026-11-26/coverage-scoring-v2`, using
  the exact scoring-only patch over study13's base snapshot. Verify original
  source hashes plus the one override, preserve all other bytes, run scoring
  regressions and a new smoke, then use fresh namespaces for new outcomes and
  evaluation. The old `coverage-pilot` and its outputs remain untouched.
- Research port/protocol commit: 440b4f3. `npm run check`, all 233 unit and
  72 UI tests, `format:check` and build passed. The first full test attempt hit
  sandbox socket EPERM; the same suite passed with local IPC enabled. Private
  derivative also passes 3,888 non-triple fixtures across 648 orders, negative
  points at all three transfer locations and declaration variants, plus 72
  triple-order parity checks. No new deployment was made by this research port.
- Corrected-scoring diagnostic is now running from
  `coverage-scoring-v2/launcher.json` (initial PID 38821/caffeinate 38822),
  output `full/`, with fresh namespaces and the unchanged 20-minute cap.
  Independent migration/code and smoke audits passed: 14 sources, 56 retained
  decisions, 290 distinct branches and two determinism probes. Effective engine
  hash is `47789f76bb488a6c0a25ef9ffeff8d381cc62ac6db0581b065f7a3b2ab4561b9`.
  No new weights have been fitted yet. Next check audits only the v2 diagnostic
  for further learning; old diagnostic effectiveness is no longer a selection
  basis. Original learners still finish their registered legacy run at 18:00.

## Three-day staged research program — November 26 16:47 KST

- The user requested three more days and then explicitly selected the proposed
  staged strategy. Program deadline: **November 29 16:47 KST**, epoch
  **1795938420**. Private control record:
  `.research-private/adaptive-2026-11-26/program.json`. Automation 24 now follows
  this program, preserving the requested two-hour reports and concise context.
- This authorizes a research budget, not an automatic extension of each run.
  The original four learners still stop new work today at **18:00 KST** and
  complete their registered final evaluations. No new deadline-extension script
  was run. Their frozen sources, bests and unopened final sets remain intact.
- Allocate 2–4 hours to a one-factor pilot, 6–12 hours to replication only if
  improvement is supported, and the remaining total 72-hour budget to verified
  methods. Preserve failures; no repeated checkpoint fishing or deployment.
- First preparation: a training-only competitive-action coverage diagnostic.
  Two frozen full223 initializers, 56 fresh source rounds each, at most four
  retained decisions per round. Compare incumbent choice, highest-scored
  feature-distinct alternative and uniform alternative under both incumbent and
  matched teacher continuations. This tests alternative coverage and conditional
  outcome sensitivity, not hidden-world uncertainty or playing strength.
- Reuse study13's frozen source helpers in private `coverage-pilot`; no current
  application changes enter this diagnostic. Bound generation to 20 minutes,
  2,688 unique branches plus 16 separate determinism checks. Code review and
  small smoke precede the full diagnostic. Subsequent fitting needs a separate
  frozen protocol and fresh namespaces; never fit on this inspected diagnostic.
- Protocol committed as 55e7891; 99bf6c8 clarifies shared initial deals across
  lineages before full generation. Original plan bytes and smoke plan hash are
  preserved in `coverage-pilot/plan-before-clarification.md` and
  `plan-clarification.json`; no sampling, code or statistical rule changed.
- Independent code and smoke audits passed. Smoke: 14 source rounds, 7 shared
  initial-deal clusters, 56 retained decisions, 268 distinct branches plus two
  determinism probes; 18.40 seconds. All 49 frozen source hashes, full223 model
  ancestry, old argmax parity, hidden-input checks and publication hashes passed.
  Stored summaries were independently reproduced. Smoke effectiveness was not
  used to select settings. Audit artifacts are under `coverage-pilot`.
- Full training-only diagnostic launched with reviewed unchanged scripts:
  `coverage-pilot/launcher.json`, PID 23143/caffeinate 23144, output `full/`.
  Read the current pointer and `completion.json`/`failure.json`; `progress.json`
  is only the last sampling snapshot and can still say running after completion.
  This is generation/diagnosis, not a newly fitted or improved policy.
- Next scheduled check: audit full coverage results, review original learners'
  independent finals separately, then preregister a fresh-data one-factor fitting
  comparison if coverage evidence justifies it. New tactical frequencies are
  explanatory only; require paired team-outcome evidence before longer stages.

## Two-hour check / approaching the training cutoff — November 26 16:36 KST

- Audit `monitor/2026-11-26-1635.json`: 29/29 processes healthy, 57 frozen
  source hashes and all checkpoint/best hashes valid, errors 0. RSS 9.12 GiB,
  swap 0, no thermal warning. All four deadlines remain 18:00 KST; final
  manifests are still unopened. No restarts, model changes or deployment.
- CPU 702,462 cycles/model; original GPU 661,417 rounds, enhanced 303,740,
  calls 326,969. Since 14:37: +59,765 CPU cycles/model and +110,572 GPU rounds.
- CPU validation 688,126: warm mean +2.20703 (previous -7.26563), random
  -1.92057 (previous +2.18099). Warm522/633 set new bests -1.01563/+6.83594.
  All six current individual paired intervals include zero. The family leading
  the last check now trails; no consistent superiority follows from this cycle.
- Latest GPU teacher/student: original -182.92969/-174.33594, enhanced
  -171.93359/-89.60938, calls -230.17578/-122.65625. Original and calls-student
  recover somewhat; enhanced declines. No GPU best changed from initialization.
- Keep the registered runs and all bests intact until the explicit cutoff.
  Previously audited failed studies remain closed. No further fitting experiment
  was launched. Review automatically selected, unopened final evaluations after
  18:00; generation/training must not be silently extended to obtain a gain.
- Frozen runners stop issuing new training work at 18:00, then finish the
  already-issued cycle/actor rounds and their associated updates before final
  evaluation. This is a graceful cutoff, not a claim of zero gradients at exactly
  18:00. Do not restart or extend dispatch. Preserve and report the actual last
  training timestamp and final-selection provenance at completion.
- Independent read-only endpoint audit passed: private
  `monitor/endpoint-readiness-2026-11-26-1635.json`. After final validation,
  CPU selects one best model for 10,000 final rounds; each GPU run evaluates
  its teacher/student bests for 20,000, totaling 70,000 rounds. These are
  no-gradient evaluations, with exclusive manifests and selected-weight hashes;
  resume after opening a final manifest is blocked. Evaluation may outlast 18:00.
  At the next check, expected process exit can make audit-hourly's ps call fail:
  allow an empty process list and inspect saved status, hashes, final completion
  and raw condition/index coverage instead. Never restart an opened final set.

## Two-hour check / anchor-cap study audited — November 26 14:40 KST

- Live audit `monitor/2026-11-26-1437.json`: 29/29 processes, 57 frozen source
  hashes and all checkpoint/best hashes valid; errors 0, RSS 8.27 GiB, swap 0,
  no thermal warning. All four deadlines remain 18:00 KST and finals unopened.
  CPU 642,697 cycles/model, original GPU 609,758 rounds, enhanced 274,373,
  calls 297,423. Since 12:28: +64,962 CPU cycles/model and +120,279 GPU rounds.
- CPU validation 627,238: warm mean -7.26563 (previous -0.97005), random
  +2.18099 (previous -9.70703). Random522/633 set bests +5.29297/+7.28516,
  but both individual paired intervals include zero. Warm411's previous best
  remains saved. This is mixed development evidence, not established strength.
- GPU teacher/student: original -185.31250/-181.19141, enhanced
  -171.28906/-82.73438, calls -227.94922/-138.43750. Enhanced improves since
  its preceding validation; original and calls-student decline. Initial GPU
  bests remain preferable. Round margins are not full-match win rates.
- Study13 full independent audit passed: both initializer lineages, actual MPS
  reference/zero initial gradients, fixed heads, 128-step schedules, 4,096 game
  records and original gates reproduced. Separate complete data audit covers
  160,768 stored rows (144,384 excluding repeated teacher inputs), mismatch 0.
  Private artifacts: `anchor-margin-2026-11-26/independent-audit.json` and
  `full-data-verification-1436.json`. Original study/source files unchanged.
- Candidate minus initial -4.03320, paired 95% -11.63159..3.65259; minus
  control +10.22461, -1.12305..21.73901; minus teacher reference -19.47266,
  -32.54907..-5.62378. Both seeds decline versus initial. Behavioral guards
  pass, performance gates fail: needs_revision, no confirmation or deployment.
- Retrospective: capped anchors preserve 98.96%/98.95% of training pair choices
  versus control 96.86%/96.71%, but heldout ordering barely changes and score
  does not improve. More preservation alone is not a supported next remedy.
  Label reliability and full-option coverage remain hypotheses to test before
  another intervention; this check launches no new fit or gameplay evaluation.
  Continue original learners through 18:00, review new validation at the next
  two-hour check, then verify sealed finals after training stops.

## User-authorized extension to18:00 / checks every two hours — November26 12:29 KST

- User explicitly extended training to November26 **18:00 KST**, epoch
  **1795683600**, and requested two-hour checks to reduce token use. This
  supersedes the previous13:46:24 stop instruction for the four ongoing learners
  and future work within this budget. Do not silently extend beyond18:00.
- The four learners were gracefully stopped after saving their current state.
  Original launcher/status/manifest/checkpoint and referenced model, Adam,
  replay and best payloads were backed up with verified hashes under private
  deadline-extension-2026-11-26. Only the checkpoint deadline was amended;
  enhanced's supervisor deadline was also updated. All other checkpoint fields
  remained identical. Same frozen sources/runtime/settings resumed with
  --resume; no model reset, opened final set or new game code was introduced.
- Independent extension-script review and syntax check passed. Amendment is
  recorded in deadline-extension-2026-11-26/amendment.json, verified-running.
  This is an explicit duration amendment after development observations, not
  an unchanged24-hour experiment. Original artifacts remain available.
- Current launcher pointers record CPU7900/caffeinate7901, originalGPU7902/7903,
  enhanced supervisor7904/7905 with learner7910, and calls7906/7907. Read the
  pointer files rather than relying on these historical PID values.
- Live audit monitor/2026-11-26-1228.json:29/29 processes,57 frozen source hashes,
  all checkpoint/best hashes valid, errors0 and all four finals unopened.
  Every live deadline is18:00. CPU577,267→577,735 cycles, originalGPU553,210→
  553,574 rounds, enhanced242,204→242,415, calls265,075→265,286 after resuming.
- The finite anchor-cap study13 completed needs_revision/development-complete
  while this change ran. Its registered source, budget and outputs were not
  rewritten; full result/data audits are the next scheduled research task.
  Do not restart it. Previously completed declaration evaluation remains final.
- Automation24 was updated and verified ACTIVE with two-hour checks, concise
  change-only reports and compact saved instructions. Preserve the same metrics/evaluation
  conditions. Further experiments must fit within18:00; final read-only
  verification may finish afterward. No release or production deployment.

## Hourly check / first anchor-cap seed audited — November26 12:19 KST

- monitor/2026-11-26-1215.json verifies29/29 original processes,57 frozen source
  hashes and all checkpoint/best hashes; errors0,RSS7.35GiB,swap0,no thermal
  warning. CPU570,885 cycles/model, originalGPU547,101 RL rounds,
  enhanced239,391,calls261,735. All original final sets remain unopened.
- CPU validation566,417 is complete for all six models. Warm411/522/633:
  +7.94922/-11.95313/+1.09375, mean-0.97005 (previous-5.16927). Random:
  -9.94141/-15.70313/-3.47656, mean-9.70703 (previous-10.70313). Warm411/633
  and random633 set per-model bests, but both522 models declined. Warm411's
  paired95% interval-2.81250..19.98047 still includes0; repeated development
  checkpoint selection is not independent superiority evidence.
- New calls validation257,548:teacher-231.97266/student-132.48047, changes
  -3.47656/-4.70703 since the prior validation. Initial bests remain unchanged.
  OriginalGPU and enhanced validations are unchanged since11:15. No consistent
  neural improvement or automatic production promotion is established.
- Study13 remains data-52793, with1,024 pair events and4,057 anchor events at
  12:17. The first seed84211 is fully published; do not fit partial second data
  or tune from first-seed performance. Original13:46:24 deadline unchanged.
- Independent first-seed audit passed49/46 source hashes, ancestry, complete
  data, actualMPS reference/cap/zero-gradient checks,128-step sampler, fixed heads
  and2,048 stored evaluation games. It reports partial:true without interpreting
  partial efficacy. Separate data verifier checked80,384 stored feature rows
  (72,192 excluding duplicated teacher inputs), mismatch0, and31 data hashes.
  Files: anchor-margin-2026-11-26/independent-partial-seed84211.json and
  partial-data-verification-1215.json. audit-full.py is ready for terminal state;
  neither source nor original outputs were changed.
- Next: after the second seed is completely published, verify its remaining
  80,384 rows and run the full independent audit. Interpret both seeds together
  under their registered gates, preserve failures, and use STRATEGY_OBJECTIVE.md
  only for separately registered future comparisons. Do not inject the new
  declaration helper into existing frozen runs. Continue hourly reporting and
  final-set review; no new experiment or deadline extension was launched here.

## Declaration comparison complete — November26 12:12 KST

- Commit30264fd adds voluntary bot calls and the strategy-advice distinction;
  381bd6b repairs the original GPU actor's future evaluation teacher lookup.
  Neither commit is pushed or deployed. Application/audio WIP remains unstaged.
- Fixed comparison completed256 mirrored pairs/512 full matches/4,453 rounds.
  Declaration-enabled team won260 and lost252:50.78125%, paired95%49.80469..
  51.95313. Mean final team score margin+5.27344,95%0.70313..10.21484.
  The score signal is favorable in this one setup; the win-rate interval includes
  50%, so do not claim established match-strength improvement or promotion.
- Small:67 calls,43 successes/24 failures, net declaration points+1,900.
  Large:only2 calls, both successful,+400; this sample cannot establish reliable
  Large-call strength. No threshold was tuned from these evaluation results.
- Initial5-minute engineering bound stopped at149 complete pairs/298 matches,
  illegal0, source hashes unchanged. Before reading performance, a separate
  independently reviewed continuation preserved that prefix and ran only the
  remaining214 matches with the same frozen policy/deals. The12-minute overall
  cap and original13:46:24 cutoff were respected. Original artifacts unchanged;
  combined status complete, sourceUnchanged/originalUnchanged true, errors0.
- Artifacts: .research-private/declaration-policy-2026-11-26/{evaluation,
  continuation}. Root independently recomputed512 unique raw match records,
  score/win/round/call totals and all256 paired deck prefixes. One fixed synthetic
  opponent and no human-team test limit interpretation; no auto deployment.
- Next: continue the existing frozen learning runs to their original deadline.
  Study13 had reached second-seed generation. New strategic research must follow
  STRATEGY_OBJECTIVE.md; learned declaration choice remains future work. The
  implemented declaration helper is a heuristic, not a trained probability head.

## Voluntary bot declarations — implemented locally, November26 12:03 KST

- User requires bots to call Small/Large Tichu when their hand supports a fast
  exit. Added pure src/bot-declaration.js and BOT_POLICY_VERSION
  structure-gentle-declarations-v3. Large evaluates only the visible first10;
  Small waits until exchange completes and the bot has not played. A currently
  legal whole-hand finish can trigger Small even without high-card controls.
  Calls persist; the next scheduler step plays without repeating the call.
- The provisional policy reuses research control weights5.5/7, disjoint bomb
  counting and an estimated hand partition. These are heuristic estimates, not
  trained probabilities, guaranteed independent controls or a proven improvement.
  A teammate declaration increases the score hurdle rather than legally banning
  another call. Existing own calls, prior plays and decided first-out block it.
- Only real bot seats create voluntary calls. Human timeout, idle/disconnected
  takeover and human-only legacy rooms pass allowDeclarations:false. The shared
  engine declaration signature was updated in game.d.ts. Existing language-pack
  log messages handle the visible declaration; no new UI strings or protocol.
- New tests cover first-ten privacy, hidden-hand access rejection, late/duplicate
  calls, immediate full-hand exit, declaration then play after serialization,
  persisted server calls and human takeover behavior. Card-score conservation
  now subtracts separately reported declaration points. Final npm check,
  232 unit tests+72 UI tests, format:check and build passed. Real local Worker
  flow checks passed disconnect/reconnect, timeout and collection behavior;
  declaration persistence itself was checked through the repository/service.
- Future research source manifests include the new helper. Five teacher
  play/pass label lookups explicitly suppress declarations so Small does not
  become a missing label. Related Python59/JS25 checks passed. Actual future
  ancillary/rollout policies can differ under a new source snapshot; review
  their protocol before launch. No running frozen training source was changed.
- Independent review also caught the original GPU actor's evaluation-only
  teacher lookup skipping strong hands when the teacher proposes Small. It now
  requests a play/pass choice explicitly;21 related actor/data regressions and
  scoped lint/format checks passed after that fix. This changes future research
  source only; active actors still use their original frozen snapshots.
- A fixed512-match comparison of declarations on/off is running in private
  declaration-policy-2026-11-26/evaluation with mirrored deals and source hashes.
  Do not claim effectiveness from implementation tests or partial scores. The
  research branch is based on older application code and contains unrelated
  work; release requires applying only this feature onto current main, required
  release notes and backend/frontend verification. No push or deployment yet.

## Strategy advice is not a game rule — November26 11:50 KST

- User explicitly permits rebuilding strategy for better score and clarifies
  that tactical advice is not a rule. Added research/torch/STRATEGY_OBJECTIVE.md
  and linked it from the training README. Only engine legality, scoring and
  information boundaries constrain play; preserving bombs/combinations,
  passing over teammates and immediate finishing remain testable hypotheses.
- Future protocols must select on independently measured team outcomes, report
  round score margins separately from full-match win rates and treat tactical
  frequencies/teacher agreement as diagnostics, not mandatory behavior. Keep
  already registered study gates/results intact; any new outcome-focused test
  needs a separate preregistration and fresh evaluation games.
- The four original learners and study13 remain unchanged. Study13's first-seed
  journal has1,024 pair events and7,385 anchor events at this check; these are
  generation progress counts, not completed fit/evaluation results. Original
  generation/update deadline remains13:46:24 KST; no new training or deployment
  is claimed by this documentation update. Preserve unrelated application WIP.
- Next: audit study13 when complete, then choose any further experiment by
  team-outcome evidence and remaining budget rather than imitation agreement.
  Verification for this change is documentation consistency/formatting only;
  no runtime behavior changed.

## Margin result / initial-gap anchor comparison — November26 11:18 KST

- Original-run audit `monitor/2026-11-26-1115.json`:29/29 processes,57 source
  hashes and all checkpoint/best hashes valid, errors0, RSS7.34GiB, swap0/no
  thermal warning. CPU541,048 cycles/model, originalGPU517,867 RL rounds,
  enhanced225,909, calls246,287. Original final sets remain unopened and the
  generation/update deadline remains November26 13:46:24 KST (1795668384.678).
- New originalGPU validation515,656:teacher-183.47656/student-178.08594,
  descriptive changes-1.99219/+5.83984 versus the prior validation. Enhanced
  validation220,598:teacher-175.07813/student-89.06250, changes-6.73828/-5.35156.
  CPU and calls validation remain as reported10:06. GPU bests stay initial;
  CPU bests remain intermediate. No consistent improvement is established.
- Study12 `margin-preservation-2026-11-26` completed10:30:31 `needs_revision`.
  Candidate vs initial+2.51953 (paired95% -9.78735..14.88281), seeds+8.69141/
  -3.65234; vs control+9.43359 (-0.71606..19.52295); vs teacher-29.51172
  (-42.49097..-15.94702). Missed-finish+2.14693pp in84211 exceeds the unchanged
  2pp guard. No confirmation/deployment; preserve completed outputs, no restart.
- Full independent audit reproduces48/46 source hashes, initial ancestry,
  shared target/anchor contracts,128-step RNG and fixed heads,144,384 unique
  derived rows and4,096 games. Separate full-data-verification.json covers
  all160,768 stored rows including duplicated labels; zero feature mismatches.
  Wider heldout gaps did not give consistent ordering gains, and the candidate
  heldout hinge loss exceeds initial in both seeds. Training-pair finish choices
  remain136/159 and128/150, so they cannot explain the gameplay guard causally.
- Training-only anchor diagnosis shows fixed0.1 margin pressure despite correct
  initial ordering on14,148/32,000 (44.2125%) and14,568/32,000 (45.525%) pairs.
  Mean anchor loss can fall while1,161/1,148 rankings reverse. Evidence:
  study12/anchor-margin-pressure.json and train-strategy-diagnostic.json.
  Private `margin-optimizer-diagnostic-2026-11-26/{summary,anchor-summary}.json`
  binds all-training CPU gradients and eight same-initial-state Adam probes.
  Weighted anchor/outcome norm ratios1.818/1.404; cosines-.07945/+.07082 are
  mostly orthogonal, not consistently conflicting. These are not MPS update
  trajectories or proof of failure causation. Adam reset lacks supporting
  evidence and is not applied; full reset could enlarge initial steps5-6times.
- New protocol `research/torch/ANCHOR_MARGIN_STUDY.md` committedc21a139 before
  generation. Only anchor target changes: fixed.1 versus min(.1, original full223
  gap), with identical relative-hinge outcome loss, coefficient.25, original
  Adam,128steps/batch256/sampler917 and fresh4096pairs/32000anchors per seed.
  Reduced penalty on low-gap pairs is intentional and may weaken retention;
  do not describe it as unchanged strength or guaranteed improvement.
- Implementation uses an independent frozen copy of the verified initializer
  before resumed weights load; it consumes no RNG and is outside the optimizer.
  Group current/reference gaps first for exact zero initial loss/gradients.
  No zero clamp or epsilon; report negative/tied reference gaps and enforce the
  existing order tolerance. Candidate reference metadata is independently bound
  to initializer, MLP, heads, data and device before matched-contract checks.
  Default fixed arithmetic/contracts remain unchanged. New CPU diagnostics
  distinguish fixed/capped training-anchor losses from MPS fitting telemetry.
- Validation:215Python passed+5 defaultMPSskips, explicitCPU/MPS focused33passed
  (zero gradients, immutable reference, exact resume, same sampling),211JS+
  72UI, npm check/build/format, Ruff/format/syntax and independent code review
  passed. Unrelated application/audio WIP remains preserved and unstaged.

- ActualMPS engineering smoke `anchor-margin-smoke-2026-11-26` completed with
  independent-audit.json and data-verification.json passing.49launcher/46study
  hashes,112pairs+112anchors per seed,four128-step fits,112games,1344 stored
  feature rows (896unique), actualMPS reference hashes/raw stats and exact0
  initial loss/gradient verified. No smoke-based tuning or efficacy claim.
- **Full study13 launched11:17:01:** private
  `anchor-margin-2026-11-26/{launcher.json,source,study/study.json}`;
  supervisor71359/caffeinate71360, phase data-84211. Independent16-check
  launch-verification.json confirms49/46 source hashes equal audited smoke,
  fresh namespace, complete initial ancestry, full4096/32000/256/1000 counts
  and original deadline. Retained journal188→208 pairs in five seconds; no
  actor errors. Source and settings are frozen. Do not restart completed runs.
- Next: audit complete datasets/fits and4,096 development rounds, including
  frozen-reference provenance, same sampling and both anchor losses. Only an
  unchanged all-gates-passing candidate receives fresh confirmation. Preserve
  original four bests/finals and other WIP. Automation24 remains ACTIVE for
  hourly reports and final review; no auto deployment or deadline extension.

## Hourly progress / second margin-study seed — November26 10:06 KST

- Audit `monitor/2026-11-26-1005.json`:29/29 original processes,57 source hashes
  and all checkpoint/best hashes valid, errors0, RSS7.45GiB, swap0/no thermal
  warning. CPU505,887 cycles/model, originalGPU483,636 RL rounds,
  enhanced210,325, calls227,416. All original final sets remain unopened;
  original November26 13:46:24 generation/update deadline unchanged.
- CPU validation505,733 completed across all six models: warm411/522/633
  -10.09766/-3.78906/-1.62109, mean-5.16927 versus previous-6.97917; random
  -15.48828/-13.08594/-3.53516, mean-10.70313 versus-4.32943. Warm and random633
  set new per-model validation bests, whose updated hashes were verified.
  Other bests stay unchanged. Mixed seed/family changes are not evidence of
  consistent improvement; these remain development checkpoint observations.
- Calls validation225,180 gives teacher/student-228.49609/-127.77344,
  descriptive changes+4.96094/+12.79297 from the preceding validation.
  Both remain below their preserved initial bests-76.01563/-62.42188.
  This partial recovery is not established improvement or release eligibility.
  OriginalGPU and enhanced validation/bests are unchanged since09:22.
- Margin-preservation study12 is healthy, supervisor28201/caffeinate28202,
  second generation actor40736, phase data-52793. Seed84211 completed all
  4,096 pairs and32,000 anchors (1,024+8,000 source rounds), two128-step fits
  and2,048 development rounds. Data generation took1,984.84 seconds.
- Independent `seed-84211-integrity-audit.json` passes39 checks:48launcher/
  46study hashes and smoke equality, complete ancestor/initial/Adam contracts,
  same incumbent target bytes and objective-only difference, full128-step RNG,
  fixed scalar heads, actual8-tensor MLP updates,72,192 unique derived-feature
  rows, heldout hinge arithmetic and2,048 raw game records to reports.
  Teacher targets were unused by fit and diagnostics. Whole-study selection
  and partial score interpretation remain deferred until both seeds finish.
- Root `progress-1004.json` confirms seed52793 has1,984/4,096 pairs across496
  source rounds, with anchors not yet started. Source and running settings stay
  frozen; this is expected serial generation, not a stall. Partial records do
  not enter fitting. Do not retune from first-seed scores or start another fit.
- Separate `progress-data-audit-1003.json` confirms80,384 stored derived rows
  for the first seed with zero mismatches (72,192 unique rows when duplicated
  teacher labels are counted once),31 data-source hashes per seed and target
  isolation. At10:05:02 second-seed journal reached2,144/4,096 pairs across536
  source rounds; schema/counters only were inspected, no partial-label analysis.
- Next: let the registered comparison finish, audit all second-seed data and
  both completed reports, then independently recompute every unchanged gate.
  Preserve rejected models and original bests. Continue hourly reporting and
  sealed final review; no deployment or deadline extension.

## Continued learning / sufficient-margin preservation — November26 09:23 KST

- Original-run audit `monitor/2026-11-26-0922.json`:29/29 processes,57 source
  hashes and all checkpoint/best hashes valid, errors0, RSS7.37GiB, swap0,
  no thermal warning. CPU483,856 cycles/model, originalGPU462,018 RL rounds,
  enhanced200,376, calls216,070. Original finals remain unopened; unchanged
  generation/update deadline November26 13:46:24 KST (1795668384.678).
- New originalGPU validation456,220:teacher-181.48438/student-183.92578,
  changes+14.06250/-1.42578 versus previous. Enhanced validation193,174:
  teacher-168.33984/student-83.71094, changes-1.69922/-9.19922. CPU latest
  warm/random means remain-6.97917/-4.32943 and three updated CPU bests remain
  preserved. Calls validation unchanged. These are development observations;
  all three GPU families still retain their initial best checkpoints.
- Full continuation study11 completed08:44 `needs_revision`:4,096 evaluation
  rounds; candidate vs initial-13.70117 (paired95% -25.26074..-2.76343), both
  seeds negative; vs teacher-continuation control+1.05469 (-7.51953..9.89258);
  vs teacher reference-42.36328 (-55.19629..-28.87402). Missed-finish increase
  +4.67 percentage points in84211 fails the2-point guard. No confirmation or
  deployment. Preserve `incumbent-continuation-2026-11-26`; do not restart.
- Independent audit reproduces source/data/model provenance,128-step RNG
  schedule, fixed heads,4096-game reports and selection. Derived-input audit
  verifies160,768 stored rows (144,384 unique excluding duplicated target
  labels), no mismatches. Common-heldout MSE falls but ordering does not improve
  consistently; lower fitting loss did not establish stronger gameplay.
- Training-only loss diagnosis is private
  `incumbent-loss-diagnostic-2026-11-26/summary-final.json`, with independently
  reproduced scalar counts at the completed study's `root-gap-crosscheck.json`.
  Exact ties29-31%, already sufficient non-tied margins20-23%; their squared-
  error contraction is a hypothesis to test, not a proven failure cause.
  Other strata also lose rankings; fixed-state finish choices barely change.
- Protocol `research/torch/MARGIN_PRESERVATION_STUDY.md` preregistered6a55ee5
  before new data. Reuse full223 bomb-reserve initializers84211/52793, fixed
  residual/reserve heads and original MLP/Adam. Both arms fit identical fresh
  incumbent.jsonl bytes and anchors; only relative MSE vs signed squared hinge
  differs. Hinge removes exact-tie/sufficient-margin outcome gradients with
  whole-batch normalization. Same128updates/batch256/anchor0.25/seed917.
  Teacher targets remain generated provenance, never fit or diagnostic input.
- Implementation preserves default221/continuation behavior, adds explicit
  full223 objective selection and single-target common-heldout hinge diagnostics.
  Validation:184Python+2 defaultMPSskips, explicitCPU/MPS4passed,211JS+72UI,
  npm check/build/format, Ruff/format/syntax passed. Unrelated application/audio
  changes remain unstaged; live research source retains the original engine.
- ActualMPS smoke `margin-preservation-smoke-2026-11-26` completed112pairs+
  112anchors/seed,four128-step fits,112games. Independent audit and full data
  audit pass:48launcher/46study hashes,1344 stored feature rows (896 unique),
  same dataset/samples/ancestors/fixed heads, hinge calculations and selection.
  Smoke scores are engineering evidence only; no tuning from those results.
- **Full comparison started09:21:36:** private
  `margin-preservation-2026-11-26/{launcher.json,source,study/study.json}`;
  supervisor28201/caffeinate28202/Node28216, phase data-84211. Independent
  `launch-verification.json` passes16checks: exact smoke source, full counts
  4096pairs/32000anchors/256evaluation/1000conditional confirmation per seed,
  source/ancestor hashes, original deadline and growing retained journal
  (328 to348 pairs in five seconds). No log errors. No setting changes.
- Next: audit completed data/fits/4096 development rounds and independently
  reproduce all initial/control/team-behavior/teacher-reference gates. Only
  all-pass candidates receive unchanged fresh confirmation; no auto deployment.
  Keep original four runs and failed studies intact. Automation24 remains
  ACTIVE for hourly progress and final review; do not extend the deadline.

## Hourly training review and method clarification — November26 08:06 KST

- Latest original-run audit `monitor/2026-11-26-0805.json`:29/29 processes,
  57 source hashes and every checkpoint/best hash valid, errors0, RSS7.34GiB,
  swap0/no thermal warning. CPU444,572 cycles/model, originalGPU424,522 RL,
  enhanced183,291, calls195,418. Original finals remain unopened;13:46:24 KST
  generation/update deadline unchanged.
- **New CPU validation444,233:** warm means -11.21094/-2.01172/-7.71484
  (411/522/633), average-6.97917 versus prior-8.18359. Random means
  -1.23047/-7.81250/-3.94531, average-4.32943 versus prior-10.84635.
  random522,warm522,random633 set new per-model validation bests, with valid
  updated best hashes. Other bests remain preserved. These are development
  checkpoint-selection observations, not sealed-test or superiority evidence.
- Correction: prior summaries saying all original runs remain below an initial
  best were too broad. The three GPU families retain initial bests; CPU bests
  were already intermediate checkpoints and three now improve again. Do not
  repeat the all-model initial-best claim. CPU warm411 regressed in this latest
  cycle, so the average recovery is not a consistent gain across all seeds.
- New calls validation192,835:teacher-233.45703/student-140.56641 versus prior
  -233.55469/-136.97266;changes+0.09766/-3.59375 are descriptive, not significant
  improvement. OriginalGPU-195.54688/-182.50 and enhanced-166.64063/-74.51172
  unchanged. All three GPU best checkpoints remain at their initial validation.
- Full continuation study remains healthy, supervisor87381/caffeinate87382,
  Node87398. `progress-audit-0803.json` verifies47 frozen and31 generation-source
  hashes, ancestor artifacts and journal schema/bounds. First seed completed
  all4,096 paired examples/1,024 source rounds;21,796/32,000 preservation anchors
  at08:03:46, then25,532/32,000 at08:05:38. Current phase remains data-84211
  until anchors, validation and publication finish. No fitting uses partials.
- Recent anchor throughput32.94/sec; first data roughly5minutes remaining at
  08:03:46, projected remaining two-seed data about38minutes excluding fitting/
  evaluation. This is a local-rate estimate, not a deadline guarantee. New
  process group uses~0.389GiB and~100% one-core-equivalent CPU, mainly Node83.9%.
  No evidence currently justifies changing frozen serial settings or restarting.
- Deadline review confirms generation checks on Node turns and Python I/O, and
  each fitting step checks wall time before starting. Bounded in-flight update
  completion/checkpoint and already prepared evaluation/read-only diagnostics
  may finish after deadline by explicit protocol. This is not a timeout defect.
- User asked whether the DeepMind method is implemented. Exact referenced work
  remains unspecified; clarification requested. Explained AlphaZero comparison:
  current DMC-inspired self-play/action-value learning and teacher distillation
  do not implement its policy/value-guided MCTS and search-policy training loop.
  The current counterfactual paired continuations are not MCTS. DeepNash's
  imperfect-information approach is relevant literature, not an implemented
  algorithm or proof of suitability for decentralized three-player teams.
- Next: retain running study unchanged, audit completed data/fits/development
  results and recompute all gates. Do not tune from partial outcomes. Follow the
  user's specific DeepMind reference when supplied; no new algorithm launch is
  implied by the question. Automation24 stays ACTIVE for hourly reports/finals.

## Continued learning / matched incumbent continuation — November26 07:35 KST

- User asked to continue training. Original four immutable runs remain active
  until November26 13:46:24 KST.07:26 audit verified29/29 processes,57 source
  hashes and all checkpoint/best hashes; errors0, RSS7.38GiB, swap0 and no thermal
  warning. CPU424,665 cycles/model, originalGPU405,087 RL rounds, enhanced174,304,
  calls185,272. All original final namespaces remain unopened.
- New originalGPU validation396,946: teacher/student-195.55/-182.50; enhanced
  validation165,777:-166.64/-74.51. CPU warm mean-8.18 and calls-233.55/-136.97
  unchanged. No original learner exceeds its preserved initial best. Partial
  recoveries and lower losses do not establish stronger gameplay.
- Read-only outcome audit complete:55 action pairs from28 source rounds and
  seven shared deal clusters per lineage;11 strict continuation preference
  reversals,26 including ties. Four identical-action repeats,55 hidden-input
  checks and64 wrapper parity checks pass. This establishes conditional label
  dependence, not learnability or a causal explanation of prior failures.
- Preserve failed NumPy summary serialization artifacts and identical technical
  recovery at private `outcome-signal-2026-11-26/recovery/`. Recovery journaled
  raw84 events before summaries; independent review recomputed all aggregates
  and verified source/ancestor hashes and original15-minute deadline. Replay
  adds no new independent samples and no pilot record enters fitting.
- New protocol committed687c9c5: `research/torch/INCUMBENT_CONTINUATION_STUDY.md`.
  Compare teacher vs frozen incumbent continuation on identical first moves,
  full223 inputs and matched4,096 fresh paired decisions per lineage84211/52793.
  Separate32,000 fresh incumbent anchors per seed; fixed0.25 preservation,
  128updates,256batch, original warmMLP Adam. Both learned scalar heads fixed.
  Four-policy256 mirrored pairs/seed; all old guards plus teacher-reference
  gate required before unchanged1,000-pair confirmation. No automatic release.
- Reused fitter has explicit full223 opt-in; default221 path exactly matches
  previous frozen fitter across17 state/numeric checks. Real CPU+MPS exact
  interruption/resume tests pass. Fresh anchors, lineage/ancestor/scalar hashes,
  canonical choices, source-round splits and matched sample draws are verified.
  Review fixed mislabeled model-seed acceptance and raw validation before
  float32 conversion. Raw synthetic evidence is fsynced before aggregation;
  incomplete outputs are preserved and cannot enter fitting.
- Validation:165Python tests+1 default MPS skip; explicitCPU/MPS resume2passed;
  211JS+72UI tests, npm check/build/format, Ruff/format/syntax passed. Preserve
  unrelated audio/UI/server WIP. Frozen source copies reuse the original game
  engine instead of incorporating concurrent application edits.
- Small actualMPS end-to-end run completed at private
  `incumbent-continuation-smoke-2026-11-26/{launcher.json,source,study}`:
  112paired decisions+112anchors per lineage, four128-step fits,112 evaluation
  rounds; terminal needs_revision. Smoke checks plumbing, not performance;
  no settings are changed from those scores. Independent54-check audit passed,
  47launcher/45study hashes and all model/data/evaluation contracts verified.
  Derived-feature audits found zero mismatches across1,344 stored rows (896
  unique pair/anchor rows when repeated labels are counted once).
- **Full study launched07:35:** private
  `incumbent-continuation-2026-11-26/{launcher.json,source,study/study.json}`;
  supervisor87381/caffeinate87382, phase data-84211. Verified running with
  retained completed source pairs and no log errors. `launch-verification.json`
  confirms fresh namespace, full4,096/32,000/256/1,000 counts, frozen47/45hashes,
  identical source to verified smoke, valid two model lineages and deadline.
  Automation24 updated and ACTIVE for hourly reporting and final review.
  Next: monitor generation/fit/evaluation from its frozen source, independently
  audit completed full outputs and reproduce selection. Preserve failed/partial
  artifacts and all old runs. Do not tune from smoke or interim game results.

## Continued learning / bomb reserve feature — November26 06:29 KST

- User asked to keep learning. Original four frozen runs remain healthy.06:28
  audit:29/29 processes,57 source hashes and all checkpoint/best hashes valid,
  errors0, RSS7.39GiB, swap0/no thermal warnings. CPU394,480 cycles/model, original
  GPU376,425 RL rounds, enhanced161,276, calls169,410. Latest validations and
  preserved bests unchanged from06:13; all original final sets remain unopened.
- Completed residual calibration is recorded in67fe414. Its learning-relative
  improvement is+25.52 (95%11.41..40.00), but teacher reference remains42.59 points
  better, so no confirmation/deployment. The next diagnosis used **training-only**
  source decisions; heldout summaries stayed separate. About69% of remaining
  teacher disagreements have identical residual-play phi and cannot be fixed
  by further rescaling that same coefficient.
- A specific bomb issue supports one bounded feature test: teacher retains a
  bomb while model loses it in208/210 decisions versus reverse4/5; teacher
  pass/model bomb105 per seed all outside opponent<=2-card urgency. Only32/28
  equal-phi errors are separated, so this is not a general fix.139 currently
  correct teacher-matching decisions also consume a bomb: no fixed prohibition
  or positive-sign constraint. Evidence is private calibration study's
  `residual-error-diagnostic.json`; protocol `research/torch/BOMB_RESERVE_STUDY.md`.
- **Completed new study:** `.research-private/bomb-reserve-2026-11-26/`,
  `launcher.json`, frozen `source`, output `study`, pointer `study/study.json`.
  Former supervisor57764/caffeinate57765; final `needs_revision`, no restart.
  Fresh4,096 groups/1,025 rounds,3,261 train/835 heldout and4,096 games completed.
  New scalars0.105572/0.100988; all prior weights and residual scalars unchanged.
  Original four long runs still continue until November26 13:46:24 KST.
- Freeze the complete previous222-input calibrated model, including its learned
  residual coefficient. Append one binary feature: any legal bomb in the own
  remaining hand (ordinary rank>=4 exact-four subset or five distinct same-suit
  consecutive ranks; no specials). Fit only new scalar with unchanged exact
  training-only expected hinge; zero-head matched control. No manual penalty,
  learning-rate choice or refit of old weights. All previous score/team/reference
  gates and independent confirmation requirements remain. This is initializer
  repair, not evidence that pure imitation exceeds its teacher.
- Generic fitter/driver/evaluator reuse explicit bomb modes, preserving prior
  defaults. Review caught an upstream-artifact revalidation gap; fixed and
  tested checks now bind previous report/completion/warm ancestor at entry,
  completed resume and before publication. Frozen application source copies
  exclude concurrent audio/UI/server changes; no production deployment.
- Validation:129 Python,207 JS+72 UI, Ruff/format/syntax and npm check/build/format
  passed. Local socket test needed permission and then passed. Actual MPS smoke
  at `bomb-reserve-smoke-2026-11-26/` completed112 groups/four fits/112 games;
  independent audit verified41 launcher/39 study hashes, all762 feature rows,
  whole prior tensors/coefficients and identical initial/control records.
- Read-only actual MPS parity at `bomb-parity-2026-11-26/actual-mps/summary.json`:
  old222/new223 zero-head policy match across28 games/1,818 decisions/6,728 rows,
  GPU scores/transcripts/results exactly. Nonzero formula probe error0. Previous
  full training21,743 coefficient terms and exact solver output also match the
  frozen predecessor. Probe coefficient is not a fitted candidate or tuning.
- Full candidate versus prior calibrated initial/control **+25.41 points**
  (paired95%14.67..36.20), seeds+33.87/+16.95. All behavior guards pass: partner
  overcall-0.23/-0.23pp, missed finish+0.17/+1.24pp, team first-out+2.73/+3.13pp.
  Learning gate passes, but teacher-reference change-18.18 (95%-31.13..-4.95),
  seeds-11.58/-24.79, fails the reference gate. **No confirmation or deployment**.
  Do not sum this gain with the preceding study's25.52 as a paired cumulative
  estimate: their game decks differ.
- Independent47-check full audit passed:41/39 source hashes, smoke identity,
  all31,086 phi/binary values, frozen ancestry/base/old scalar, publication/splits,
  1,024 identical initial/control records and exact selection reproduction.
  Evidence `independent-launch-audit.json`; results in BOMB_RESERVE_STUDY.md.
- Read-only `study/bomb-contribution-diagnostic.json`: train choice changes
  157/169, teacher corrections104/103 versus regressions23/29. Bomb use274→182/
  288→187 and last-bomb destruction96→32/29 fall; proper teacher bomb→pass
  regressions21/27 remain. Fixed-state immediate-finish choices do not change;
  this does not negate increased missed-finish rates on different game paths.
  Heldout improves2.75/1.80pp with4/7 regressions;202/216 and219/240 remaining
  errors have equal reserve bits, so this scalar cannot distinguish them.
  These are teacher-relative diagnostics, not a causal explanation of the gap.
- Next: review an outcome-based improvement from the stronger frozen initializer
  rather than indefinitely adding teacher rules or retuning opened coefficients.
  Existing outcome tooling is221-only and must not silently omit either learned
  head; verify full-policy continuation/adapter compatibility before a new
  registered comparison. No further experiment is launched yet. Preserve old
  failures, bests, final sets and concurrent WIP. Automation24 remains active
  through original finals; original four runs continue normally.

## Continued learning / frozen-base scalar calibration — November26 06:18 KST

- User asked to continue. Original four frozen learners remain healthy and
  unchanged.06:13 audit verified29 processes,57 source hashes and all checkpoint/
  best hashes, errors0, RSS7.28GiB, swap0/no thermal warning: CPU387,136 cycles/model,
  GPU369,441 RL rounds, enhanced158,053, calls165,573. Original deadline remains
  November26 13:46:24 KST; no extension or automatic deployment.
- **Completed study:** `.research-private/structure-calibration-2026-11-26/`,
  `launcher.json`, frozen `source`, output `study`, pointer `study/study.json`.
  Former supervisor46488/caffeinate46489. Final `needs_revision`; do not restart.
  Fresh4,096 groups/1,026 source rounds,3,288 train/808 heldout, all7 declaration
  contexts,31,646 feature rows independently recomputed with zero mismatches.
  Frozen warm bases84211/52793, scalar coefficients-1.064022/-1.079313 fitted by
  exact training-only expected-hinge minimization. No base-network updates.
- All4,096 development games completed. Candidate versus initial/control
  **+25.52 points (paired95%+11.41..+40.00)**, seeds+31.76/+19.28. Missed finishes
  improve6.14/3.75pp, team-first-out improves14.26/12.50pp; partner-overcall rises
  0.72/0.55pp within2pp guards. Learning gate passes. Initial/control1,024 records
  are exactly equal: duplicate integrity checks, not independent baselines.
- Same-adapter teacher reference remains **42.59 points better** (candidate
  minus reference95%-55.82..-28.91), both seeds negative. Reference gate fails:
  **no confirmation or deployment**. Heldout teacher-choice agreement improved
  59.16/58.91% to71.41/70.30%, but imitation gains do not prove teacher/human
  superiority. Preserve all original bests and completed failed studies.
- Independent44-check full audit verifies36 launcher/34 study source hashes,
  source splits, coefficients/base/weights/completion and reproduced selection.
  Solver oracle:1,000 random exact-rational cases plus analytic edges. Actual
  MPS smoke112games/four fits and separate28-game parity audit:2,238 decisions/
  7,930 candidate rows, initial/control and candidate-formula errors0. See
  `research/torch/STRUCTURE_CALIBRATION_STUDY.md` and `RETROSPECTIVE.md`.
- 109 Python,198 JS+72 UI tests, Ruff/syntax/format, npm check/build/format passed.
  Models/sources are frozen private copies; concurrent UI/audio/server WIP is
  preserved. Research source is not a service release or deployment candidate.
- Monitoring correction: compact stdout omitted CPU validations although JSON
  had them.04:36's unchanged-CPU statement was stale. Latest warm mean-8.18 at
  cycle382,184 versus immediate previous-11.67 at319,477; -21.57 was older256,724.
  Latest warm arms+0.41/-16.78/-8.18; these are descriptive, not significant wins.
  Private `audit-hourly.py` now prints per-model cycle/score and same-cycle means;
  mixed/incomplete cycles yield null means. Verified by
  `.research-private/monitor/cpu-stdout-fix-verification.json`. Read
  `runs.cpu.latestEvaluations` in timestamped audits. Frozen learners unchanged.
- Latest other validations: GPU teacher/student-188.22/-186.25, enhanced
  -168.81/-71.02, calls-233.55/-136.97. All remain below preserved initial bests;
  compare only within each protocol. Loss/volume/occupancy are not playing gains.
- Next: read-only remaining-choice diagnosis, separating training-only evidence
  from heldout diagnostics, for equal-phi alternatives, public tactical context
  and high-card/control preservation. Do not refit using opened game scores,
  weaken gates or extend evaluation until significant. A further experiment
  requires a supported single hypothesis, fresh namespace/data/decks and review.
  Original four runs continue; automation24 remains active until their finals
  and all active studies finish and are reviewed.

## Continued learning / residual-hand feature — November26 04:36 KST

- User asked to continue. Original four frozen learners remain healthy and
  unchanged.04:36 audit verified29 processes, all source/checkpoint/best hashes,
  errors0, swap0/no thermal warning: CPU336,367 cycles/model, GPU320,994 RL rounds,
  enhanced135,839, calls139,360. Latest validation scores are unchanged from the
  preceding04:00 review; preserved initial/best models have not been overwritten.
- Mean-negative study is now **complete**, `needs_revision`,3,072 games. Versus
  initial+11.93 (95%−1.49..25.83), versus random control+1.56 (−9.30..12.50).
  Missed-finish increases2.21/2.05 percentage points fail both guards. All hashes
  and selection were independently reproduced. Preserve it; no confirmation or
  deployment. Common heldout accuracy did not consistently improve. Late
  random-control training loss improved while heldout hinge slightly worsened;
  do not assume longer fitting fixes this or select a viewed earlier checkpoint.
- Fresh learner-state audits rejected the simple harder-on-own-states hypothesis:
  initial teacher agreement is about six percentage points higher on own states.
  Instead, same-card-count disagreements left0.902/0.921 more estimated residual
  plays,95%0.772..1.044/0.813..1.032.14 mirrored-deal clusters/205 and227 decisions;
  lead-only counts9/7 are too small. The metric is teacher-aligned, not causal
  game-performance evidence. Private `learner-structure-audit-2026-11-26/` holds
  source manifests, aggregate summaries and exact replay checks.
- **Completed new study:** `.research-private/structure-feature-2026-11-26/`,
  `launcher.json`, frozen `source`, output `study`, pointer `study/study.json`.
  Former supervisor9634/caffeinate9635, initial generator9641. All33
  launcher hashes match. `needs_revision`; do not restart. See
  `research/torch/STRUCTURE_FEATURE_STUDY.md` and the retrospective.
- All4,096 games completed. Candidate versus initial+13.78 (95%0.04..27.67),
  versus control−0.67 (−6.61..5.43), versus teacher reference−52.01
  (−65.69..−38.34). Per-seed initial changes−2.27/+29.82 fail consistency;
  behavior guards pass. No confirmed feature advantage, confirmation or deployment.
  Independent29-check audit reproduced all source/data/fit/sampler/selection
  contracts and all31,002 feature values (zero mismatches). Dataset3,227 train/
  869 heldout groups; candidate scalar≈−0.0337, control0. Existing four long
  runs continue under their frozen settings.
- Read-only `study/head-contribution-diagnostic.json`: removing the head from
  the same jointly trained base changes only6/869 heldout choices per seed
  (0.69%), correcting3/3 teacher choices and worsening0/1. Median head span
  0.00187 versus base top-two gaps0.08544/0.07415. About half the wrong-base
  choices have equal teacher/selected phi and cannot be resolved by this scalar.
  This is not a causal retraining ablation or proof the feature is useless.
  Next hypothesis, **not launched**: keep the warm base fixed and fit only the
  scalar using a fresh training-only convex hinge objective, deterministic1D
  minimization and minimum-|w| tie rule. Review/validate a separate protocol
  before execution; no manually chosen scaling or tuning on opened game/heldout
  results. Do not blindly lengthen whole-network training.
- Fresh4,096 teacher groups, same221 base rows/labels/whole-round split, two
  warm initializers/Adam,128 updates/batch256/random-negative hinge. The candidate
  receives one canonical greedy residual-play-count scalar through a learned
  zero-initialized head; identical control feeds zero. Existing rows already
  encode remaining cards; this tests computational/sample-efficiency assistance,
  not recovering missing information. No fixed strategy penalty or rule change.
- Development now includes initial/control/candidate and a frozen teacher-choice
  reference using the same target/wish adapter:256 fresh mirrored pairs per
  initial seed. All prior score/team guards remain, plus positive paired95%
  improvement versus the reference and nonnegative reference change per seed.
  Passing only the learner comparison is insufficient for stronger-than-reference
  claims or confirmation. All gates are required before unchanged-candidate
  1,000-pair/seed confirmation. The reference is not the native ancillary policy.
- 88 Python,198 JS+72 UI tests, Ruff/syntax, npm check/build/format passed. The
  socket actor regression required local socket permission; it then passed.
  Independent reviews passed. Actual MPS smoke: four4-update fits,112 games,
  common88 train/24 heldout groups, identical group/negative hashes. Actual
  8-update MPS audit: frozen legacy equals new base; zero-feature control base
  parameters/Adam equal exactly; candidate paused3/resumed8 equals uninterrupted
  weights, optimizer, RNG and diagnostics. Completed smoke/audit are not training
  runs to restart. Private base: `structure-feature-smoke-2026-11-26/`, subpaths
  `study/` and `mps-resume-check/`. Original and zero-feature actor trajectories match.
- Local200-decision benchmark: extra feature calculation mean1.062ms/p954.310ms;
  this is not production Worker latency. Explicit feature/mode/source hashes
  prevent loading a candidate without its extra head. Old221-anchor diagnostics
  are marked base-only compatibility, not full-feature strategy preservation.
- Continue hourly evidence-led improvements until the original November26
  13:46:24 KST deadline. No automatic deployment. Preserve all failures/final sets,
  concurrent UI/audio/server WIP and existing healthy runs. Automation24 remains
  active until original finals and all active studies are complete and reviewed.

## Hourly review / mean-negative estimator — November26 04:00 KST

- Original four learners remain healthy.03:59 audit verified29 processes and all
  source/checkpoint/best hashes, errors0, swap0/no thermal warning. CPU317,700
  cycles/model, original GPU303,045 RL rounds, enhanced127,512, calls129,522.
  Latest GPU teacher/student-194.92/-186.35, enhanced-160.66/-76.54: both declined
  further. Calls latest-223.24/-116.17: teacher worse, student partly recovered
  from-127.21 but still below initial-62.42. CPU has no newer completed score.
  Best artifacts remain intact; compare scores only within each frozen protocol.
- Hard-negative study completed3,072 games and failed: vs initial-14.87
  (95%-28.56..-0.26), vs random control-19.01 (-32.43..-5.68). Team-first-out
  declined3.13/3.71 percentage points, failing its guard. Independent audit
  reproduced source/data/weights/checkpoint/manifest/sampler hashes and selection.
  Preserve this run; no confirmation or deployment.
- Common871-group heldout: max hinge improved but expected random hinge and
  average pairwise ordering worsened in both seeds. Top1 did not improve
  consistently; immediate-finish choices were slightly better, not the cause of
  the score decline. This is an objective tradeoff, not universal value collapse.
  Private `hard-negative-2026-11-26/study/common-imitation-diagnostic.json` records
  strata and0..128-step trajectories. Random imitation had modest train/heldout
  gains, so duration conclusions from older counterfactual fitting do not transfer
  automatically to this protocol. Do not cherry-pick a viewed intermediate model.
- **Active:** `.research-private/mean-negative-2026-11-26/launcher.json`, frozen
  `source`, output `study`, pointer `study/study.json`. Supervisor97417,
  caffeinate97418, initial generator97435 in `childPid`. All28 launcher hashes
  verified; generation advancing without errors. `--comparison mean-negative`.
- Same fresh4,096 canonical full-option groups, two warm models/Adam,128 updates,
  batch256, same source splits/group draws/uniform-negative draws/all-row forwards.
  Compare one random alternative with the mean of every distinct non-teacher
  hinge, normalized by each state's candidate count minus one. This equals the
  random arm's expected objective, reducing conditional negative-sampling noise;
  it is not a new target or a guarantee of stronger play. No extra anchor loss.
  Mean negative hash uses a documented-1 sentinel, never an inference index.
- A training-only16-batch/eight-draw audit found random-gradient squared deviation
  relative to mean-gradient squared norm0.1918/0.1301. This supports testing the
  estimator but does not establish lower overall SGD noise or playing gains.
  See `research/torch/MEAN_NEGATIVE_STUDY.md`; game/behavior/confirmation gates
  and the original13:46:24 KST deadline remain unchanged.
- Suit augmentation remains deferred. A separate private audit found mapped
  actions/features legal/equivariant when preserving physical card order, but
  canonically sorting the transformed hands changed representative candidate
  sets16.81% and teacher choices7.79%. Do not claim exact live-teacher label
  equivariance. Aggregate: `hard-negative-2026-11-26/study/suit-invariance-audit.json`.
- Independent review passed.77 Python tests,188 JS+72 UI tests, Ruff/syntax,
  npm check/build and format:check passed. Both old random/hard modes match their
  frozen versions bitwise after8 CPU updates. Actual mean MPS smoke completed
  four4-update fits/84 games, common88 train/24 heldout groups, matching sample
  hashes and correctly distinct negative metadata. Actual MPS8-update run paused
  at3 resumed with parameter difference0 and identical sample/negative hashes.
- Continue hourly retrospective-led work before the original deadline, then
  finish pending evaluations. Keep all original finals/bests and failed studies,
  preserve concurrent UI/audio/server WIP, and do not deploy candidates automatically.
  Automation24 remains active until every original final and active study is reviewed.

## Hourly review / hard-negative imitation — November26 02:55 KST

- Original four learners are healthy:02:42 audit verified29 processes, all source,
  checkpoint and best hashes, errors0, swap0/no thermal warning. CPU277,179
  cycles/model; original GPU264,687 RL rounds, enhanced109,988, calls108,808.
  Latest CPU validation at256,724: warm mean-21.57 versus previous-16.53;
  individual-18.26/-29.34/-17.11. Random mean-16.74. These are descriptive
  three-seed averages, not independent algorithm trials. GPU latest evaluations
  unchanged since the previous review; best artifacts remain preserved.
- Data-scale study finished3,072 games: diverse vs initial+20.63 (95%8.93..32.52),
  vs control+0.20 (-10.04..10.61), both behavior guards pass, `needs_revision`.
  Independent audit reproduced hashes, selection, source splits and sampling.
  Actual unique rows increased3,288→12,020/12,026, but common heldout ranking
  barely changed (+0.022 percentage points, round-block95%-0.472..0.508).
  Lower MSE and a smaller train/heldout gap did not establish stronger play.
  Preserve this completed run; no confirmation or deployment.
- A training-only full-choice audit found527 usable decisions after collapsing
  indistinguishable feature rows. Initial teacher top-choice agreement62.62/60.72%,
  falling to38.52/35.56% for more than eight options. Random-negative hinge can
  be zero despite a wrong top choice in about4.8–6.2% of all states. This motivates
  an isolated full-choice imitation comparison, not a claim that the teacher is
  optimal. See `research/torch/RETROSPECTIVE.md` and `HARD_NEGATIVE_STUDY.md`.
- **Active:** `.research-private/hard-negative-2026-11-26/launcher.json`, frozen
  `source`, output `study`, pointer `study/study.json`. Supervisor73519,
  caffeinate73520, initial generator73524 in `childPid`. All28 launcher hashes
  verified, generation advancing with no errors. Old sources/runs remain intact.
- Fresh4,096 full-choice teacher groups; same warm initializers/Adam, source-round
  splits,128 updates/batch256 and all-option forward computation in both arms.
  Compare random distinct alternative versus highest-scored distinct alternative
  using0.1 margin hinge. Both consume the same group/uniform draws; actual selected
  negative hashes intentionally differ. No outcome-regression or extra anchor
  objective; this tests learning the teacher policy, not self-improvement beyond
  it. Deduplicate float32-equal rows, skip singleton groups, exclude teacher and
  padding from negatives. Existing play adapters and game rules are unchanged.
- Same fresh256 mirrored pairs/model/seed and score/team-behavior gates. Only
  qualifiers continue unchanged to1,000 fresh confirmation pairs/seed. Built-in
  fit reports give top1/margin/anchor diagnostics; shared-heldout candidate-count,
  expected random-hinge and finish-strata audits remain required retrospectively.
- Independent final review passed.73 Python tests,188 JS+72 UI tests, Ruff,
  syntax, npm check/build and format:check passed. Actual MPS smoke: four4-update
  fits/84 games, shared104 train/8 heldout groups, matching group/draw hashes and
  different negatives. Actual MPS8-update run interrupted after3 resumed with
  maximum parameter difference0 and identical sampling/negative hashes.
  Sandbox Wrangler log-write warnings did not prevent successful type/build checks.
- New training still stops November26 13:46:24 KST; finish pending evaluations.
  Continue hourly retrospective-led improvements before that deadline, preserve
  original final sets/bests, and do not deploy research candidates automatically.
  Automation24 stays active until all original finals and active studies are
  complete and reviewed. Preserve concurrent audio/UI/server WIP; research only.

## Continued training / data-diversity comparison — November26 02:00 KST

- User asked to continue training. Original four runs remain active and unchanged.
  Private audit `monitor/2026-11-26-0158.json` verified29 expected processes,
  all source/checkpoint/best hashes, errors0, swap0 and no thermal warning.
  CPU254,657 cycles/model, original GPU243,199 RL rounds, enhanced100,009,
  declarations97,030. Reported process RSS7.45GiB covers those original runs only.
- Latest original GPU validation at218,261 rounds: teacher-189.28/student-173.38,
  slightly less negative than before, still far behind preserved initial bests.
  Declaration validation at95,098: teacher-201.25/student-127.21; student worsened
  from-110.47. No original best was replaced by these worse latest weights.
- Pair-selection study completed3,072 games, independently verified hashes and
  selection. Focused vs initial+35.36 (95%22.40..48.66), vs control+5.59
  (-5.35..16.72), guards pass, `needs_revision`, no confirmation or deployment.
  Its absolute margin-37.95 is still below the evaluation opponents. See
  `research/torch/PAIR_SELECTION_STUDY.md` and private common-outcome-diagnostic.
- Common heldout ranking did not improve consistently. Focused seed52793
  step16→128 increased training accuracy56.93→57.88% but heldout fell54.02→52.61%;
  seed84211 plateaued. These are generalization concerns, not proof of classic
  overfitting. Do not select a favorable intermediate checkpoint retrospectively.
- **Active new comparison:** `.research-private/data-scale-2026-11-26/launcher.json`,
  frozen `source`, output `study`, pointer `study/study.json`. Supervisor51975,
  caffeinate51976, initial generator51982 in `childPids.teacher-random`.
  All25 frozen source hashes verified; generation is advancing without errors.
  Only generator/fit/study and the new protocol differ from the prior source.
- `--comparison data-scale`: generate a fresh master16,384 focused action pairs;
  small-data control uses the first quarter of complete source-round groups,
  larger candidate uses all training groups. Record actual row/group counts.
  Same full-master heldout is excluded from both. Keep128 updates, batch256,
  two warm initializers/Adam/32,000 anchors, relative MSE and anchor0.25 fixed.
  Match quantile draws and anchor hashes; actual row indices differ intentionally.
  Contract equality permits only the dataset prefix to differ. See
  `research/torch/DATA_SCALE_STUDY.md` for gates, limitations and preregistration.
- Independent code/design reviews found no remaining blocker. Actual MPS smoke
  completed four4-update fits and84 games: common28 heldout rows, training16 vs84
  rows, matched quantile/anchor hashes and different actual sample hashes.
  Actual MPS8-update interrupted-after3 resume matched uninterrupted weights
  exactly (maximum difference0). Old frozen/default legacy fitting was also
  compared directly: weights, schedule and diagnostics identical after8 CPU steps.
- Checks:62 Python tests, Ruff/compile/format, npm check,180 JS+71 UI tests,
  build and format:check passed. A sandbox Wrangler log-write warning did not
  prevent type generation or build. Research-only changes; no release or deploy.
  Preserve all concurrent audio/UI/server WIP and other STATUS sections.
- Continue hourly review of four originals plus active data-scale study. Failure
  triggers another evidence-led isolated intervention before the unchanged
  November26 13:46:24 KST deadline; no new training afterward, finish pending
  evaluations. Preserve all prior failures and final sets. Automation24 remains
  active until original finals and every active improvement study are reviewed.

## Hourly review / decision-pair comparison — November26 01:02 KST

- Anchor comparison completed all3,072 games, hashes verified independently.
  Weaker preservation failed: candidate minus control-14.82 (95% -27.25..-2.66),
  minus initial-1.88 (-14.70..11.05). Lower fit error and larger plays did not
  improve game score. Keep anchor0.25. Archived study is not restarted.
- A training-only audit of528 sampled source states found uniform pairs included
  the heuristic's choice in53.6%; with more than8 candidates, only19/153=12.4%.
  This supports testing pair selection, not a claim that focusing it will help.
  See `research/torch/PAIR_SELECTION_STUDY.md` and the private anchor diagnostics.
- **Active:** `.research-private/pair-selection-2026-11-26/launcher.json`, frozen
  `source`, output `study`, pointer `study/study.json`. Supervisor15968 and
  caffeinate15969; generation initially15973/15974 in `childPids` (a map).
  All25 source hashes and owned PIDs verified. Original four learners unchanged.
- `--comparison pair-selection` compares uniform pairs against heuristic choice
  plus a random alternative, retaining true outcomes/ties/negative effects. Same
  source namespace/states/splits, initial weights/Adam, relative MSE, anchor0.25,
  128 updates, batch256. Generate4,096 pairs per arm with two owned CPU workers.
  Match full state/history fingerprints, public context, special presence and
  source-round splits before fitting; match batch hashes. No hidden model inputs.
- Existing score/team-behavior gates remain:256 matched deck pairs/model/seed,
  qualifying fixed candidates get1,000 fresh pairs/seed. Compare both models on
  the same heldout rows for fit diagnostics; their own differing pair-distribution
  errors are not directly comparable. Dog/Mahjong ancillary policy differences
  from the heuristic remain identical in both arms and are an unresolved limit.
- Actual MPS smoke passed all four4-update arms and84 games.112 pairs/28 source
  rounds in each dataset matched full fingerprints, with common88/24 splits;
  weights used expected relative loss and anchor0.25, same sample hashes.
  Uniform generation exactly matched the old implementation in seven contexts.
- Checks:56 Python,180 JS and66 UI tests; Ruff, npm check and build pass.
  First full test hit an unrelated, concurrently edited audio-dialog unmount
  failure; its owner fixed it and the repeat passed. No audio/UI edits by this
  research task. Keep the sound section and other unrelated WIP intact.
  No release, push or production deployment.
- Original00:40 audit:29 processes, all source/checkpoint/best hashes pass,
  errors0, swap0/no thermal warning. CPU214,146 cycles/model; original205,020 RL,
  enhanced82,538, calls76,346. New CPU warm mean-26.34 to-16.53, individual
  -24.28/-6.86/-18.46: recovery, not established advantage over the comparator.
  GPU/calls latest unchanged then. Later enhanced validation at83,133 rounds
  declined to teacher-143.91/student-62.66; initial bests remain preserved.
  Audit `monitor/2026-11-26-0040.json` is private.
- Next: monitor active pair comparison, diagnose matched game results and common
  heldout ordering. If rejected before the original deadline, continue a new
  isolated, reviewed intervention. No tuning on opened confirmation/final sets.
  All new training stops November26 13:46:24 KST; pending evaluations finish.
  Automation24 continues hourly until every original final and active study is
  complete and reviewed. Preserve all prior failures and immutable best models.

## Sound settings and jazz-synth audio — November26 01:00 KST

- Implemented the requested upper-right speaker button and native sound modal:
  independent BGM/SFX switches and sliders, card preview, local persistence,
  Korean/English labels, Escape/backdrop/button dismissal and focus restoration.
- Added the approved straight-time jazz-synth lobby/game arrangements, with
  lower game-register content and a 1.45 kHz low-pass. Original local Web Audio
  synthesis; no external generation, credits, network audio assets or server
  changes. See `docs/AUDIO.md` for cue coverage and architecture.
- Public accepted snapshots drive prioritized effects; baselines/reconnects and
  revision gaps are silent. Deal cues allow randomized start seats. The five-second
  warning is local-turn-only, excluding spectators and reconnect grace. Hidden
  tabs suspend sound. Pending render tokens prevent muted or stale audio starting.
- Regression tests caught/fixed volume changes restarting music and a closed
  dialog cleanup call breaking practice tests. Checks passed: npm run check
  (including strict server types), 180 unit tests, final 66 UI tests, build and
  format:check. Wrangler could not write its external log under the sandbox;
  type generation/typechecks and builds still exited successfully.
- Local browser: desktop and 375/320px modal layout, controls, preview, saved
  values after reload, practice game-track label, repeated Escape/focus restoration
  and keyboard navigation; no browser errors observed. Physical iPhone Safari,
  device listening balance and production playback remain unverified.
- No version bump, commit, push or deployment. Existing research, game/UI and
  server WIP and active training remain untouched by this work. Next: listen on
  a real device and review the local sound implementation before release; follow
  the version/release-note checklist when shipping. No backend deploy needed for
  this audio-only change.

## Continued training / anchor comparison — November26 00:28 KST

- User asked to continue learning. Original four runs remain active and unchanged;
  audit `.research-private/monitor/2026-11-26-0021.json` verified all29 processes,
  source/checkpoint/best hashes, errors0, swap0 and no thermal/performance warning.
  CPU204,280 cycles/model; original GPU195,954 RL; enhanced78,305; calls71,320.
- New calls validation at63,185 rounds is worse: teacher-207.89, student-110.47
  versus previous-166.76/-70.45 and preserved initial-76.02/-62.42. Do not replace
  bests with latest. Original GPU/enhanced latest validation unchanged.
- Counterfactual `source-v2/study-v2` is complete, `needs_revision`: two seeds,
  3,072 evaluation games, all source/data/weight/manifest hashes independently
  verified. Relative candidate vs initial +7.54 (95% -5.57..21.66), vs absolute
  control -2.45 (-16.01..10.81). Both intervals include0; no confirmation or deploy.
- Its4,096 pairs include1,282 ties. Heldout non-tied ordering accuracy changed
  51.99/52.16% to51.64/51.81%, despite lower relative MSE. Cards per play declined
  in both seeds. Error reduction did not establish better choices or team play.
- Training-only16-batch gradient diagnostic: value/weighted-anchor norm means
  .02099/.04047 and .01643/.02506, cosine-.807/-.811. This shows opposing learning
  signals, not proof that weakening preservation improves performance. Evidence:
  `counterfactual-2026-11-25/study-v2/gradient-diagnostic.json` under private outputs.
- Launched the next single-factor comparison: retain relative MSE, reduce anchor
  coefficient0.25 to0.0625. Fresh4,096 pairs shared between arms, identical two
  warm initializers/Adam/32,000 anchors/128 updates/batch256/sample schedule.
  Read `research/torch/ANCHOR_STUDY.md`. No objective or optimizer change.
- **Active:** `.research-private/anchor-2026-11-26/launcher.json`, frozen `source`,
  output `study`, pointer `study/study.json`. Supervisor96640/caffeinate96641,
  initial generator96647. Latest verification: all25 source hashes match, both
  parent and child alive,456 pairs generated. Follow actual pointer afterward.
- Root driver adds `--comparison anchor-strength`; manifest records exact arms,
  fits use those coefficients, selection names control/candidate and `vsControl`.
  Independent review found no blocker. Same score and team-behavior gates,256
  mirrored pairs/model/seed; qualifying fixed candidates receive1,000 new pairs
  per seed. Nonzero anchor is not a guarantee that prior strategy is preserved.
- Actual MPS smoke completed four4-update arms and84 games; per-seed schedules
  match and reports show intended coefficients.54 Python tests,177 JS+57 UI,
  Ruff check/format, npm check, format:check and build passed.
  No transport change, release, push or deployment; unrelated WIP preserved.
- Automation24 now follows the active anchor study and reviews ordered-choice
  accuracy, gradient conflict, anchor agreement, game scores and team behavior.
  Earlier counterfactual/recovery studies and smoke are completed, not restarted.
  If the new candidate fails, continue a separate evidence-led intervention before
  the unchanged **November26 13:46:24 KST** deadline. Then stop new training and
  finish pending evaluations; delete automation only after all runs are reviewed.

## Recovery review and action-relative study — November26 00:03 KST

- Recovery comparison is complete: all six arms / two initial seeds reached
  2,048 RL rounds, errors0; `needs_revision`, no confirmation. Student quarter
  vs initial +40.98 (95%27.91..54.36), vs control +11.68 (-1.46..25.15);
  sixteenth +39.26 (26.78..51.47), vs control +9.96 (-2.85..22.48).
  Independent raw-score/hash review reproduced selection. Neither qualifies;
  teacher gains do not override the student endpoint. Recovery seed namespaces
  were verified distinct, so no repeated-deck CI correction is needed. Behavior
  guards pass but tactics are not uniformly better.
- Implemented the contingent fixed-rollout experiment. **Active supervisor79110,
  caffeinate79111, generator79115**. Exact launcher:
  `.research-private/counterfactual-2026-11-25/launcher.json`; frozen `source-v2`,
  output `study-v2`, pointer `study-v2/study.json`. Latest check: all24 source
  hashes match, parent/child alive,1,532 of4,096 pairs generated. Follow actual
  pointer; do not assume later stages still use that generator PID.
- Compare two legal actions from the same pre-action state with fixed heuristic
  continuation and true terminal team rewards. Public inputs only; no human
  records. Two warm initial seeds, absolute versus relative loss,128 updates,
  batch256, matched optimizer/anchors/data. See COUNTERFACTUAL_PLAN.md.
- Review fixes: separate evaluation decks per model seed, byte-preserving
  completed-fit resume, kernel supervisor lock, initializer seed/warm/model
  contract checks, all-seven scenario coverage, duplicate-report rejection.
  Evaluator persists indexed partial results, validates owned tasks and performs
  inference only. Declaration/exchange choices remain heuristic.
- Actual smoke caught a final-result/normal-exit polling race. A forced-timeout
  test then caught shutdown waiting for clients before closing them. Both are
  fixed and tested. First `source`/`study` was stopped during data generation,
  **before gradient updates**; partial data/source remain archived. Never resume
  it; see `launcher-before-timeout-fix.json` and `study/aborted-review.json`.
- Final frozen `source-v2` passed `smoke-v3`: four4-update MPS arms and84 games.
  A separate MPS test stopped at3/resumed to8 updates with exactly matching
  uninterrupted weights (max difference0) and batch hashes. Actual evaluator
  timeout stopped at26/256 games in2.13seconds, then resumed to256 preserving all
  prior results. Smoke performance is not strength evidence.
- Checks:53 Python,177 JS and57 UI tests pass; Ruff check/format, npm check,
  format:check and build pass. No protocol change or extra Worker integration.
  No version bump, push or deployment. Preserve unrelated UI/server/engine WIP;
  private outputs remain untracked.
- Original four runs at23:45 healthy/errors0: all29 expected processes and source,
  checkpoint/best hashes verified. CPU186,258 cycles/model; GPU179,174 RL /
  720,692 updates; enhanced70,482/285,924; calls62,428/253,708. New original GPU
  validation at162,410 rounds: teacher-199.14/student-184.59, much worse than
  preserved initial-25.04/-17.62. Enhanced/calls validation unchanged at that
  audit. Evidence: `.research-private/monitor/2026-11-25-2345.json`.
- Next: verify frozen data and arm hashes, matched schedules and256 paired game
  evaluations per model/seed. Only a candidate passing both score and behavior
  gates gets1,000 fresh confirmation pairs per seed. This is fresh-deck
  confirmation of the same two trained seeds, not a third training seed.
  If it needs revision before the original deadline, diagnose and implement
  another isolated, reviewed experiment. Never change active frozen sources or
  tune on final data. Automation24 has the new paths and recovery instructions.
- Deadline remains **November26 13:46:24 KST**. Stop new learning then and finish
  pending evaluations. Delete hourly automation24 only after all original finals
  and active improvements finish and are reviewed.

## Hourly learning / independent review — November25 22:45 KST

- Original four runs healthy/errors0. At22:38 CPU152,705 cycles/model, original
  GPU150,703 RL rounds /606,808 updates per network, enhanced57,408 /233,628,
  calls46,240 /188,956. All29 expected original processes, frozen-source,
  committed-checkpoint and best hashes passed. Private audit:
  .research-private/monitor/2026-11-25-2238.json. No recovery/restart/deployment.
- New CPU validation at133,808: random411/522/633=-18.52/-34.82/-36.31;
  warm411/522/633=-27.97/-22.38/-28.67. Warm mean -39.10→-26.34, random mean
  -43.38→-29.88, still below comparator. Original GPU latest unchanged
  -201.15/-191.17. New enhanced validation at57,967 rounds completed by22:44:
  teacher -139.49 (95% -150.47..-128.93), student -55.04 (-64.04..-46.19),
  worse point estimates than -113.73/-40.45. Best initial models preserved.
- Calls latest unchanged -166.76/-70.45. Seven training scenarios each6,605–6,606
  rounds, own-call decisions644,961, partner1,444,909. Enhanced/calls buffers
  remain opponent-balanced; anchors32,000 each. Update37.01/29.22ms,
  inference1.73/1.87ms, queue4.11/3.46ms; overlapping timings are not utilization.
  Original-process RSS8.47GiB excludes the new recovery family; swap0, no warning.
- Recovery supervisor23652 is healthy. Seed84211 control and quarter completed
  2,048 rounds each, no final sets opened. Control student -76.02→-43.13;
  quarter student -76.02→-26.60. Quarter vs initial paired+49.41 (95%31.99..66.82),
  vs control+16.52 (-3.73..36.27): superiority over control is NOT established.
  Quarter teacher -48.79→-35.21, vs control+48.48 (27.36..69.75).
  Quarter student team first-out34.77%→44.14%, missed finish14.20%→11.10%,
  nonfinishing partner overcall0%→0.056%. Initializer/weight/replay/best hashes
  verified; private review-2239.json and paired-quarter-84211-review.json.
- At22:44 the first-seed sixteenth arm(child36325) was validating at1,024 rounds.
  Second seed pending; no candidate chosen and no new experiment launched from
  partial results. Preserve original conditions/deadline and complete the study.
- Independent code review found no current invalidation, but a hard-crash window:
  report could exist before its completion checkpoint. Fixed ROOT recovery.py
  only: identical canonical report is reused without rewrite; changed content,
  types, extra fields or duplicate keys fail closed. Regressions simulate that
  exact window and confirm one completion, unchanged weights/no gradients/replay.
  Active frozen source remains unchanged; never silently patch it or delete its
  report to recover. Future source snapshots can use the tested correction.
- Added explicit independent final behavior audit requirement: screening guards
  do not certify the later score-selected confirmation checkpoint. Prepared
  COUNTERFACTUAL_PLAN.md for a matched fixed-rollout absolute-vs-relative target
  study ONLY IF completed recovery results require it. Proposed, not launched.
- Checks:29 Python tests,172 JS+57 UI; Ruff, formatting, ESLint/types and build
  pass. Wrangler sandbox log warning did not block types/build. No server protocol
  change or new Worker integration. Original November26 13:46:24 KST unchanged.

## Autonomous recovery study / review fixes — November25 22:14 KST

- User authorized autonomous model improvements until the original deadline,
  then requested review and feedback implementation. Added an isolated matched
  update-reuse study; existing four frozen learners remain untouched/running.
  Their source/checkpoint/best hashes all passed at22:14, errors0,29 expected
  original processes alive. Audit: .research-private/monitor/2026-11-25-2214.json.
- New supervisor PID23652, caffeinate23653; launcher/source/command in
  .research-private/recovery-2026-11-25/launcher.json. Active frozen source is
  source, output study, pointer study/study.json. First child23668, actors
  23676–23679; warm243/1,000 at22:14:33, errors0, all processes/source hashes
  verified. Always follow current pointer, not these initial PID assumptions.
- Compare4 updates/round,1/round,1/4 rounds, batch2,048, two model seeds, same
  per-seed warm initializer/optimizers/decks/conditions,2,048 RL rounds per arm.
  Development validation0/1,024/2,048 rounds,256 mirrored pairs/network, tactical
  counters and call scenarios. Exact protocol/gates: research/torch/RECOVERY.md.
  No new playing-strength result yet; successful smoke is not performance proof.
- Lower reuse must beat initial and control with paired evidence, avoid declines
  on either model seed and pass teammate-overcall/missed-finish/team-first-out
  guards. Only qualifying settings start a fresh third-seed independent long
  confirmation; no forced winner. Failed selection writes needs_revision, which
  automation24 is instructed to analyze and follow with another isolated tested
  improvement before the original November26 13:46:24 KST deadline. No automatic
  production deployment. Development evaluation never opens sealed final decks.
- Review/actual GPU test found a missing subclass actor acknowledgement return:
  worker receivednull and exited. Fixed and added zero-gradient/ack regression.
  Pinned Node26.10.0 for supervisor/actors and runtime-checked resume; protected
  sources, seeds, weights/results, exposure and duplicate-writer conditions.
  Initial failed source-smoke/smoke is preserved as engineering evidence only.
- Fixed source-smoke-v2/smoke-v2: all six actual MPS arms completed4 RL rounds,
  errors0 and identical per-seed initial validation. Resume check stopped at21,
  restored exactly to56 RL rounds, errors0,70 teacher/student updates each; all
  seven call scenarios present in warm/train/evaluation. Separate final-path
  smoke completed with behavior reports for all10 teacher/student configurations.
  Do not restart any completed smoke/diagnostic or interpret its scores as strength.
- Checks:24 Python tests,172 JS unit+57 UI; Ruff check/format, targeted syntax,
  ESLint/strict types/release checks, formatting and build passed. Build emitted
  a sandbox Wrangler log-file warning while types/build succeeded. No transport
  change, so no additional Worker integration needed. Prior unrelated UI/server/
  engine/locale changes remain unstaged. No release/version bump or deployment.
- Automation24 remains hourly but now explicitly performs retrospective-driven
  development, not just status polling. Preserve original four runs and any
  current recovery child; continue until deadline and pending evaluations finish.

## Performance trend / retrospective update — November25 21:56 KST

- User requested the time series and confirmation of substantive retrospectives.
  Re-read actual four run statuses and validation histories. All running/errors0;
  CPU131,531 cycles/model, original132,480 RL rounds, enhanced48,839, calls35,913.
- Declaration first post-RL validation completed21:48 at33,590 rounds: teacher
  -166.76 (95% -184.47..-149.09), student -70.45 (-88.13..-52.28), versus initial
  -76.02/-62.42. Student own-team Small successes24→27/148 and Large34→52/146,
  while opposing Large successes27→34/73. Overall score did not improve; individual
  call metrics are insufficient. Best initial teacher/student remain selected.
- Updated research/torch/RETROSPECTIVE.md with within-run time series, the CPU
  seed averages, new declaration outcome and explicit limits. Hourly status
  checks differ from roughly two-hour validation; no interpolated hourly scores.
  Retention/diversity and declaration coverage did not resolve teacher regression.
  Next proposed causal studies: update-to-new-data ratio, then credit assignment;
  these are not launched and no ongoing run was changed. No production deploy.
- Documentation-only update; Prettier and diff checks. Existing unrelated changes
  and the original November26 13:46:24 KST deadline are preserved.

## Hourly learning check — November25 21:47 KST

- All four learners remain active, errors0;29 expected processes present. All
  frozen-source, committed-checkpoint and best-model hashes passed. Status ages
  0–4s, checkpoints1–280s. No restart, source/condition/weight change, final-set
  opening or deployment. Original November26 13:46:24 KST deadline unchanged.
  Private audit: .research-private/monitor/2026-11-25-2146.json.
- CPU126,111 cycles/model (+41,312 since20:28), latest validation unchanged.
  Original GPU127,279 RL rounds /513,112 updates per network (+38,475 rounds).
  New256-pair validation at107,970 rounds: teacher -201.15 (95% -211.15..-191.21),
  student -191.17 (-200.86..-181.23). Previous -202.30/-197.32: small point-estimate
  recovery, not established improvement; initial best -25.04/-17.62 preserved.
- Enhanced46,415 RL rounds /189,656 updates each (+17,813 rounds). First post-RL
  validation at31,415: teacher -113.73 (-124.96..-102.66), student -40.45
  (-50.00..-30.98), versus initial -20.86/-20.04. Diversified replay plus frozen
  strategy anchors have not prevented deterioration. Heuristic action agreement
  67.46%→41.86% teacher,67.80%→63.12% student; disagreement alone is not an error.
  Best initial models remain intact. This reinforces, but does not isolate, the
  retention/credit-assignment concerns in RETROSPECTIVE.md; no single-cause claim.
- Calls33,590 RL rounds /138,356 updates each entered first post-RL validation
  at21:46;201/1,024 evaluation rounds completed at21:46:55. No complete new score
  yet. At the audit, seven scenarios each4,786–4,787 rounds; own-call neural
  decisions461,076, partner1,033,745. Checkpoint32,280 actual recent replay has
  524,288 rows: self100/20045,929/43,282; partner93,745/97,127;
  opponent86,045/85,609. Historical reservoir overlap excluded. Own/partner
  Small/Large contexts are present. Declaration choice itself remains heuristic.
- Enhanced/calls buffers each1,048,576 occupied slots and32,000 anchors; opponent
  sampling remains balanced. Mean update35.59/28.37ms, inference1.66/1.81ms,
  queue3.99/3.39ms. Actor wait91.5%/90.6% overlaps across workers and is not GPU
  utilization. Selected-process RSS7.34GiB, swap0, no thermal/performance warning.
- Completed human candidate remains separate, with no reliable strength gain.
  Retention fix46d866e still not deployed by this task. Continue hourly checks;
  no user action needed. Documentation-only update: diff/format checks, no
  application tests rerun or modification to ongoing training sources.

## Recent six-human game — captured and adapted (November25 21:36 KST)

- User explicitly requested recent human logs and confirmed a round had ended.
  Authenticated export at21:14 returned0 completed rounds. Bounded capture later
  obtained a newly completed six-human-seat round at21:35:45:94 records,92 human
  and2 automatic. Original earlier rounds were not recovered. Raw export is
  truncated; do not describe it as every round or a full-match replay.
- Private artifacts: .research-private/human-live-capture-2026-11-25/ contains
  captured.json, examples.json, model/training-report.json and evaluation-report.
  Capture PID96495 exited successfully. Tokens/raw hands/anonymous grouping IDs
  remain ignored and owner-only; no production rollback or room-state edits.
- Actual human training:41 legal choices,1 anonymous match/round,3 passes,
  18 Adam steps (1e-5). Excluded2 bot records,11 unsupported-stage decisions,
  1 out-of-turn play and39 forced choices. One legal human choice was added to
  representative candidates. All41 examples are truncated records; current-pile
  and public-history63 input columns are permanently disconnected in this
  separate projected student, not fabricated. Synthetic64,000-row prior anchor
  limits drift. Human validation/test partitions empty; no heldout strength claim.
- Training-set action agreement21/41→23/41, actual parameter change verified.
  Fresh matched synthetic audit completed1,536 rounds: no-call adapted margin
  -62.62 vs projected prior -63.28, paired change+0.66 (95% -11.99..13.09);
  declaration curriculum -88.98 vs -88.09, change-0.90 (-19.11..17.54).
  No reliable strength improvement. Retain candidate privately, do not deploy.
  This human round contains no own/partner Small/Large examples; existing frozen
  declaration learner continues. All four long learners remain separate.
- Retention bug reproduced: after126 moves, completed round87 retained records;
  next round's first action evicted the only completed export. Fixed locally by
  sharing unchanged80KiB bound between completed/pending pools. Same schema,
  expiry, consent and authentication. Not a complete replay store; truncation
  still possible. **Server fix is NOT deployed.** Files: server/training/records.ts,
  tests/training.test.js, scripts/check-training.mjs. Promote these separately
  onto current main if releasing; do not deploy this old research branch or its
  unrelated UI/rule/server edits. Current origin/main is v0.8.13/5d527f3.
- Checks:171 JS unit+57 UI,17 Python tests; ESLint/types, Ruff/syntax/format/build.
  Actual local Worker training test153 moves passed, including non-consent,
  spectator secrecy, authenticated export and retaining outcome after next deal.
  Synthetic pipeline smoke60 choices/24 updates and84 diagnostic rounds passed;
  explicitly tagged synthetic-smoke, distinct from the real human candidate.
  More evidence/commands/limitations: research/human/README.md.

## Hourly learning check — November25 20:28 KST

- All four learners remain active/errors0;29 expected learner/actor/supervisor/
  caffeinate processes present. Frozen-source, committed-checkpoint and best
  hashes passed for every run; no restart, condition change, or final set opened.
  Original November26 13:46:24 KST deadline unchanged. Audit snapshot:
  .research-private/monitor/2026-11-25-2026.json.
- CPU84,799 cycles/model (+34,502 since19:21). New256-pair validation at70,592:
  random411 -23.79, random522 -47.58, random633 -58.77; warm411 -45.47,
  warm522 -25.72, warm633 -46.11. All recovered from their previous validation
  means but remain negative; initial warm best -17.66/-22.17/-31.78 retained.
  Random-arm bests improved, not evidence of superiority over the comparator.
- Original GPU88,804 RL rounds /359,212 updates each (+34,865 rounds since19:21).
  No new validation; last teacher/student -202.30/-197.32, best -25.04/-17.62.
  Next validation scheduled21:06:35 KST. Enhanced28,602 RL rounds /118,404 updates
  each;1,048,576 replay slots now full,32,000 anchors. Still only initial validation
  -20.86/-20.04; next20:39:57. Do not treat full replay as unique experiences or
  claim retention solved the observed diagnostic decline.
- Calls11,763 RL rounds /51,048 updates each, including4,000 warm-up updates.
  Seven scenarios each1,680–1,681 rounds; neural decisions under own calls154,721,
  partner347,495. Actual checkpoint replay at11,405 rounds:284,078 recent rows,
  self100/200=24,269/22,373, partner100/200=49,728/52,061,
  opponent100/200=47,252/47,674; history overlap excluded. Coverage verified.
- Calls initial256-pair validation completed: teacher -76.02, student -62.42.
  Own-team Small success14/148 vs24/148; Large42/146 vs34/146, teacher/student.
  These include deliberately forced calls on weak hands; they are INITIAL values,
  not post-RL deterioration or a direct comparison with other experiments.
  First post-RL validation scheduled21:46:33 KST; scenario-specific score reports
  exist for all seven cases. Both best initial checkpoints preserved.
- Enhanced/calls mean update33.73/28.51ms, inference1.56/1.81ms, queue3.83/3.42ms.
  Actor wait91.2%/90.7% is summed overlapping round time, not GPU utilization.
  Selected process RSS7.46GiB, swap0, no thermal/performance warning. Continue
  hourly monitoring; no production deployment and no new user action needed.

## Score-decline retrospective / declaration curriculum — November25

- Completed a fresh read-only comparison of eight initial/latest frozen models:
  64 mirrored pairs each,1,024 rounds. Original teacher/student paired declines
  -158.52/-182.50 points; enhanced teacher -45.86, student +2.42 with CI crossing0.
  Original teacher nonfinishing partner-overcall rate0%→16.1%, team first-out
  28.1%→6.3%. These are behavioral findings, not a proven single causal mechanism.
  Detailed report/limits: research/torch/RETROSPECTIVE.md and committed aggregate
  research/diagnostics/retrospective-2026-11-25.json. Private snapshots under
  .research-private/retrospective-2026-11-25; no final-test namespaces opened.
- Audited65,536 original replay rows: own-call0, partner-call0, opponent-call1,033.
  Added optional seven-scenario curriculum for own/partner/opponent Small/Large
  calls and no forced call. Actor applies real legal declarations, uses public
  call features, scores actual caller-only ±100/±200, and reports scenario scores
  plus call success. Learns play/pass after calls, NOT whether to declare.
  Own/partner labels are relative to the first controlled seat; no-forced-call
  still allows natural opponent calls. See research/torch/CALL_SCENARIOS.md.
- Full actual MPS pipeline passed14 warm+28 RL rounds, all scenarios; separate
  interrupted/resumed execution saved at34 and completed exactly168 RL rounds,
  errors0. Actual recent replay audit837 retained rows: self100/200=73/72,
  partner100/200=143/143, opponent100/200=166/132. Reservoir overlap excluded.
  Evaluation cannot enter replay/anchors; new settings/initializers are guarded.
- New detached learner PID61101, caffeinate61102, four actors61124–61127.
  .research-private/calls-2026-11-25/launcher.json records exact command; frozen
  source-v2; output/status.json and checksummed checkpoint.json. The source
  directory named source is the completed first engineering smoke, NOT the live
  learner. Never restart it. New run uses1,000 warm rounds, combined replay/anchor,
  256 validation/1,000 final pairs and original November26 13:46:24 KST deadline.
  Current local rules/caller-support heuristic also differ from older frozen
  sources; this is not a single-factor causal comparison or evidence of strength.
- Latest new-run snapshot: validation, 1000 warm, 0 RL, errors0 (2026-11-25T10:45:12.277681+00:00). Continue initial validation and RL;
  preserve best weights. Automation24 now monitors all four active experiments
  hourly, including declaration coverage/scenario scores. Do not repeat final
  tests or stop the monitor until all four runs finish. Old CPU/GPU/enhanced
  source and best hashes verified; no existing learner was restarted or changed.
- Checks passed:168 JS unit+57 UI tests,15 Python tests, ESLint/strict types,
  Ruff/format/syntax, project formatting and build. No protocol/UI changes in
  this research patch; no additional Worker integration needed. No deployment.
  Preserve unrelated UI/server/rule/locale edits and research/strategy files.

## Hourly learning check — November25 19:21 KST

- All three learners and16 actors plus supervisors/caffeinate are alive (23
  expected processes present). Status timestamps fresh, errors0, no recovery.
  All frozen-source, committed-checkpoint and best-model hashes verified.
  No final sets opened; original November26 13:46:24 KST deadline unchanged.
- CPU cycle50,297/model, +32,759 since18:18 report. Latest validation unchanged;
  best warm model remains initial -17.66. Old GPU53,939 RL rounds /219,752 updates
  each, +38,904 rounds /155,616 updates since18:18. New256-pair validation at
  round45,165 deteriorated further: teacher -202.30 (95% -212.11..-193.20),
  student -197.32 (95% -206.92..-187.56); best initial -25.04/-17.62 preserved.
- Enhanced12,082 RL rounds /52,324 updates each (includes4,000 initial warm-up
  updates), +11,617 rounds since18:41 snapshot. Replay599,208 occupied slots;
  recent/history overlap, not599,208 unique experiences. Four opponent groups
  sampled nearly equally;32,000 anchors retained, current anchor loss0.000394.
  No post-RL validation yet; only initial -20.86/-20.04. Do not infer strength
  from low anchor loss, slot count or the earlier32-pair pilot.
- Enhanced timing averages: update30.66ms, inference batch1.40ms, queue3.58ms;
  actor wait90.7% of summed round time. Parallel waits overlap. Total selected
  process RSS5.82GiB; swap0 and no thermal/performance warning. No deployment,
  hyperparameter change or experiment restart. Continue hourly monitoring.

## Bomb timing / caller support — local fix, not deployed (2026-11-25)

- User emphasized team control, helping a calling teammate, and fewer plays to
  finish. Existing ten-point pile threshold explains the reported K→bomb path.
  Implemented `structure-gentle-caller-support-v2`: before first-out, an uncalled
  bot preserves response bombs for a calling teammate who has not passed;
  mandatory wishes, immediate finishing and opponents <=2 cards keep priority.
  Caller priority ends after passing or after first-out. General no-call
  decisions and the previously evaluated combination scorer are unchanged.
- Rejected two broader variants after full evaluation. Strict two-play/urgent
  variant: match margin -180.94, win26.6%. Opening-restraint variant: match margin
  -25.04 (95% -47.66..-2.54), win44.5%. Both used new seed namespaces and fixed
  conditions;8,540 total rounds across their round/match evaluations, errors0.
  Do not describe their results as measurements of the narrower final guard.
- Evidence, limits and reproduction: `research/bomb-timing/README.md` and evaluator.
  Final guard has no human-team win-rate evidence. No-call gentle-policy parity
  remains exact. Ten targeted regression tests include caller opportunity/pass,
  failed calls, teammate Dragon control, urgent defense, legal made-hand exit,
  wishes, finishing, ordinary responses and hidden-hand access rejection.
- Checks:164 unit+57 UI tests passed; ESLint/types, formatting, build and actual
  local Worker flow checks passed. Frozen CPU/GPU/extended training sources,
  deadlines and weights were not altered; this policy is not in those runs.
- Stage/commit only the bot-policy hunks in src/game.js. Its separate uncommitted
  wish-priority rule belongs to other work and must be preserved, as must the
  other UI/server/locale edits. No app version bump, push or deployment here.

## Experience diversity / strategy retention / profiling — running (2026-11-25)

- User authorized implementing all three improvements with more careful validation.
  See `research/torch/IMPROVEMENT.md` for exact profiles and limitations. Added
  1,048,576-slot opponent-balanced recent/reservoir replay, frozen warm-up pair
  ranking loss for teacher/student, and phase-scoped timing/coverage metrics.
  No private human records or production model changes.
- New schema2 handles complete replay/anchor/RNG/optimizer recovery. Thirteen
  Python tests passed. All four actual MPS smoke profiles completed; a separate
  combined stop/resume run restored at22 RL rounds and completed exactly24,
  errors0. Evaluation rows never enter replay/anchors (explicit regression test).
- New detached study parent PID26261, caffeinate26262. Launcher at
  `.research-private/enhanced-2026-11-25/launcher.json`; frozen `source-v2`;
  pointer `study/study.json` gives current child/profile/command. Four pilot arms
  share exact initial weights/optimizers/examples and deck namespace; 256 RL
  rounds/arm,32 validation pairs,8 final diagnostic pairs/configuration.
  Combined is predeclared primary, not picked from pilot scores. It then starts
  fresh replay under an independent namespace,256 validation/1000 final pairs,
  at the original November26 13:46:24 KST deadline. Do not restart active writers.
- All four pilot arms completed256 RL rounds/errors0. Verified identical initial
  validation and initializer hashes. Latest teacher/student mean margins:
  control -107.03/-35.00, diverse -128.12/-86.56, anchored -14.06/+14.84,
  combined +2.97/-13.59. Both anchored/combined confidence intervals include0;
  no established superiority. Short pilot does not fill the expanded buffer.
  Full intervals/provenance are in IMPROVEMENT.md and private pilot-summary.json.
- Extension child PID29652 started under `study/extended-combined` with32,000
  frozen anchor pairs and shared initial weights. At18:39 KST it is performing
  independent256-pair initial validation before further RL; errors0.
  Never treat its inherited4,000 warm-up updates as newly completed RL updates.
- Control timings: actor inference wait136.90s / summed actor round153.87s
  (~89%); synchronized updates20.24s/1024 batches, inference9.92s/7240 batches,
  replay sample/transfer enqueue0.88s. Parallel actor waits overlap; these
  totals cannot be summed to infer GPU utilization. Profile before tuning.
- Existing CPU/GPU frozen sources and deadline unchanged; automation24 now
  monitors all three runs hourly and stops only once all final reports complete.
  No swap use or thermal warning at18:36 KST. No process restart was needed.
- Application checks: npm check,154 unit+57 UI tests, formatting and build passed.
  Fixed only attribute ordering in concurrently edited GameControls.vue to clear
  its lint warning; preserve all other UI/server/locale/user changes. Research
  does not change transport; no new Worker integration was needed for this task.

## User tactical guidance — research candidate (2026-11-25)

- Added isolated `research/strategy/` policy/evaluator and six tactical/privacy
  regression tests. Covers exchange support, preserving combinations/control,
  weak public teammate evidence and avoiding Phoenix-over-K except necessary
  situations. See its README for assumptions and limitations.
- Initial fixed candidate loses to production on 256 mirrored pairs/512 rounds:
  mean round margin -70.04 (95% -80.31..-60.27), win rate24.61%; baseline margin
  -53.42. Do not promote or use as an unquestioned teacher. Evaluation complete:768 mirrored pairs/1,536 rounds, errors0; calls-opponent
  margin -67.73. Private report: `.research-private/user-strategy-2026-11-25/report.json`.
  No tuning on this run.
- Six new tests pass; check, formatting and build passed (Wrangler emitted a
  sandbox log-file warning but generated types successfully). Initial full tests had two dog/dragon UI failures while separate UI work was
  changing; a later full npm test passed (152 unit and55 UI tests). Preserve all
  unrelated UI/engine/locale changes; they are not part of this research change.
  No production deployment.
- Both frozen 24-hour training sources remain unchanged. Next: ablate tactical
  preferences on fresh seeds; validate before producing supervised/ranking data.
  A training anchor is proposed, not implemented in the running learners.

## CPU/GPU resource expansion — running (2026-11-25)

- User check-in November25 17:08 KST: CPU13,565 updates/model (81,390 total),
  GPU9,192 RL rounds,40,764 updates each for teacher/student; both running/errors0.
  Latest256-pair mixed-opponent validation deteriorated: teacher -25.04→-173.34,
  student -17.62→-158.87 mean round margin after8,770 RL rounds. Warm CPU arms
  also fell below their initial imitation checkpoints. Best checkpoints retained;
  lower loss is not improved playing strength. No parameter changes or deployment.
- User explicitly requested hourly reports. Heartbeat24 changed from two-hour
  to hourly, unmuted; report routine progress and score changes each hour, and
  delete the monitor once both final evaluations are complete. Deadline unchanged.

- Heartbeat24, November25 15:51 KST: CPU cycle8920 and GPU3,185 RL rounds /
  16,736 teacher+student updates; both running, errors0. Status timestamps fresh,
  checkpoint ages7s/20s; all checkpoint and frozen-source hashes verified.
  Both learners,12 GPU actors and caffeinate processes alive; no thermal warning.
  Final sets unopened; original deadline unchanged. No recovery or user action
  needed. Counters are progress, not playing-strength evidence.

- User explicitly requested maximum useful local compute, allowed Python/other
  libraries, then authorized a larger teacher with small-model distillation.
- Hardware: M4 Max,16 CPU cores (12P+4E),40 GPU cores,64GiB RAM. Original run
  used roughly one CPU core/350MB; no swap-out or thermal warning observed.
- **Do not restart the old serial PID80214/output/source.** Stopped cleanly at
  cycle2536 and preserved as an archive. Active CPU run is PID**87842**, with
  caffeinate PID87843, frozen `source-parallel`, `output-parallel`, and
  `launcher-parallel.json` under `.research-private/day-2026-11-25/`.
  Resume using `--resume --parallel` there. Six worker threads own six models;
  migration.json audits old checkpoint/hash and unchanged learning sources.
  Adam/weights match serial execution exactly in two-round regression test.
  Observed separate-interval throughput1.99→5.00 cycles/sec (~2.5×).
- **GPU teacher PID91365**, caffeinate91366,12 Node actors. Frozen source,
  output, process.log and launcher.json in `.research-private/teacher-2026-11-25/`.
  Full recovery command is in launcher.json; use that source plus `--resume`.
  Started November25 14:46:24 KST. Both runs retain the original deadline
  November26 13:46:24 KST; final evaluation follows. Neither is complete yet.
- PyTorch2.15.0/Python3.14.3, Metal GPU confirmed available. Teacher6,750,209
  parameters; student53,249. Large2048-row updates measured45.6ms CPU vs8.3ms
  MPS (~5.5× kernel speedup); small model favored CPU. GPU experiment uses a
  separate namespace, synthetic games only, bounded replay, validation-selected
  checkpoints, sealed final tests, no automatic production replacement.
- GPU smoke completed imitation, RL, real student gradients, separate teacher/
  student evaluation and TF.js student export; prediction parity error1.49e-8.
  Fixed orderly-stop socket shutdown ordering; subsequent interrupted-checkpoint
  smoke resumed through complete final evaluation/export. GPU runs save Adam,
  RNG, replay and unfinished tasks; async restart is not bitwise reproducible.
- Source/docs: research/day/README.md and research/torch/README.md. Python uv
  manifest/lock, Ruff/pytest/syntax CI and daily uv Dependabot entry added locally;
  configurations are not active on GitHub until merged. Frontend/Worker unchanged.
- Resource check after GPU launch:14 active training/actor processes, about
  3.55GiB summed RSS; machine-wide GPU utilization snapshot64%, MPS driver
  allocation about1.04GiB, no thermal warning. Snapshot is not sustained load.
  GPU warm-up advanced beyond820 rounds/3,280 updates for both teacher/student,
  CPU run beyond6,300 cycles, errors0 on both.
- Final checks:198 JS tests (144 unit+54 UI),5 Python tests, ESLint/types, Ruff,
  Python syntax, format and build passed. GPU full-pipeline and stop/resume
  smoke passed. No application deployment or model-strength claim.
- Heartbeat24 updated to inspect both active paths and never restart the old
  serial archive. Review final-report.json only after complete=true; compare
  teacher and distilled student strength separately, not training loss.

## 24-hour current-rule learning — running (2026-11-25)

- User requested 24 hours of learning after the rule fixes, then asked to use
  yesterday's human play as reference. This authorizes this new run; older
  notes saying no new training was authorized are superseded for this run only.
- Branch `research/day-training-current-rules`, base `6269cc2` (v0.8.11).
  Protocol and recovery instructions: `research/day/README.md`.
- Started **2026-11-25 13:46:24 KST**, training deadline
  **2026-11-26 13:46:24 KST** (24-hour budget includes warm-up/validation).
  Final validation and sealed evaluation continue afterward. Not completed.
- Detached low-priority Node PID **80214**; process-scoped caffeinate PID
  **80215**. Source frozen under `.research-private/day-2026-11-25/source`;
  output under `.research-private/day-2026-11-25/output`; process.log and
  launcher.json are in the parent directory. Use absolute paths when resuming.
  Do not modify frozen source or start another writer.
- Six DMC models (three seeds × random/warm arms), fresh namespaces and decks;
  warm-up uses 1,000 production-bot rounds. RL updates are paired across arms.
  256-pair validation, immutable best weights, 1,000 sealed pairs per final
  configuration; no model promotion or production deployment authorized here.
- Checkpoint includes Adam moments, weights, counters and hashes. Two atomic
  slots allow resume from the last committed generation at the original
  deadline. See README before recovery; an opened final test cannot be rerun.
- Confirmed warm-up advanced beyond 230 rounds, all three warm models changed
  weights, checkpoint generation 10, errors 0, RSS about 327 MB. Full smoke and
  interrupted-checkpoint resume both completed through final evaluation.
- Automated heartbeat **24**, every two hours, 13 occurrences; checks this run,
  can recover a stopped pre-deadline run after verifying source/checkpoint,
  and reports final results without deploying. Stop it once the run is done.
- Human export: 1 completed round, 69 human decisions; anonymous match-group
  split yielded train=69/validation=0/test=0. All 57 play/pass decisions legal;
  17/18 plays in representative model candidates. Small sample and absent
  pile/history inputs make it a reference only, not neural training data.
  Export has no timestamps: cannot assert all or only yesterday's games.
- Configured operator export authentication (previously absent) as required to
  retrieve requested records. Credential and raw files are owner-only in ignored
  `.research-private/`; never output or commit them. Secret-only Worker version
  `7bbfb946-06b5-4c28-bed3-3a7d5f6c0593` active; health OK, unauthenticated export
  returns403. Game code and v0.8.11 frontend unchanged.
- Checks: lint/types/release check, 197 tests (143 unit + 54 UI), format/build
  passed. Research-only source changes; no application protocol modifications.
- Next: inspect live status/heartbeat, preserve sealed evaluations, summarize
  final-report.json only after complete=true. Keep the machine powered on;
  idle sleep is prevented during this process, shutdown/reboot is not.

## Special-card confirmation, wished-bomb priority and spectator hands — local work

- User replaced the earlier automatic-bomb request: no new automatic submission. On the current player's turn, UI announces a required beating bomb containing the wish. Engine rejects out-of-turn interruptions while that legal response exists; missing/weaker wished bombs do not reserve priority. Rejection preserves state, and fulfillment clears the restriction. Existing turn/trick timeout behavior remains.
- Mahjong wish now uses a three-column button modal; Dog/Mahjong/Dragon play and Dragon recipient/collection require explicit confirmation. Cancel/Escape preserve choices, focus returns, and revision/phase/turn/selection changes invalidate pending confirmation.
- User explicitly changed spectator policy: authenticated room spectators receive six dealt hands through `spectatorHands`; grand shows only the first ten. Player snapshots do not contain opponents' hands. Exchange receipts/choices, credentials and identities remain private, and spectator actions remain forbidden. Updated AGENTS/README accordingly.
- Local real Worker18949 passed capacity, seat races, spectator hand exposure/player isolation, authorization, reconnect, bots, exchange and forfeit checks. Browser375x667 verified wish grid fits without overflow, selection closes, confirmation opens and cancellation restores focus. Actual iPhone/Samsung hardware not tested.
- No merge, version bump or deployment in this task. Preserve unrelated research/strategy changes and concurrent status entries. Final `npm run check`, all 211 tests (154 unit + 57 UI), `npm run format:check`, and `npm run build` passed.

## Approved clear turn chime — isolated release

- Exact approved 0.7-second MP3 replaces turn cue; own-turn transitions take
  priority over play/pass, including exchange and collection. Tests cover
  initial, duplicate and skipped snapshots and spectator exclusion.
- Isolated release checkout /private/tmp/tichu6-audio-release passed check,
  155 unit + 92 UI tests, format:check and build. Main commit2981406.
  v0.8.28 deployed: production HTML/JS/turn MP3 match tested build; Worker
  health ok/protocol6. Physical iPhone listening unverified.
- Copied only owned audio asset/event/test files here; unrelated work preserved.

## v0.8.51 — training pruning, deployed and verified (2026-11-29)

- User authorized implementation and deployment. Isolated `codex/training-linear-pruning` from main `f0728f2`; original research WIP preserved.
- Retain training-v1. Replace repeated remaining-session scans/array shifts with cached event subtraction and one prefix splice. No schema, writes, consent, expiry, atomicity or game changes.
- Differential 3,000 operations passed exact return/archive/export/cap equality. Five alternating repetitions: oversized restore median 77.019 →10.912 ms; normal append/storage proxy 115.777 →115.803 ms. Synthetic CPU only, not billing/Worker latency.
- Passed: 191 unit +112 UI tests, release/lint/frontend and server types, format and build. Local Worker capacity/privacy/bots, idle, preparation-flow and SQLite restart recovery passed. CI `46169589358` passed including audit and retention checks.
- PR #15 merged as `9190e90`. Worker `3795eb9c-9bac-42dd-aacb-99638d2b566c` verified at 100%, health ok. Pages automatic production deployment `466579f7-dd71-44b8-b01b-99ceeba91fc3`; live JS/CSS match local dist exactly and JS contains v0.8.51.
- Rollback: v0.8.50 Worker `9b502b7f-3a94-41ba-b0e8-380d0c83f455`, frontend v0.8.50 source `f0728f2`. No schema migration/reverse conversion needed. No production load or data inspection. No 2h/24h soak repeated for this bounded CPU-only change; no general latency or billing reduction claimed. See TRAINING_PRUNING.md.

## v0.8.50 follow-up — deployed and verified (2026-11-28)

- Post-release full-path benchmark exposed frozen-event JSON.stringify overhead in v0.8.49. Worker rolled back to v0.8.48 `f82051d7-efa7-4386-90b3-e27db90bd981`, preserving all data.
- Correction: cache immutable event JSON fragments and use exact assembly for repository comparison, preserving object storage/atomicity. Full-path proxy median 256.200 →117.787 ms; oracle checks pass. Test runner readiness timeout/early exit also fixed.
- PR #14 merged as `d91e476`; CI `46151210208` passed (301 tests, lint/types/format/build, local Worker integration). Corrected 100-user/20-room recording-on local run: 840 moves, >=33 per room, final twenty simultaneous reconnects passed. Initial attempt interrupted by dev-server reload, excluded. No controlled Worker latency claim.
- Worker `9b502b7f-3a94-41ba-b0e8-380d0c83f455` verified at 100%; Pages production `41be7f44` directly deployed. Live HTML/JS/CSS match dist, v0.8.50 and health ok verified. Preferred rollback remains v0.8.48 Worker `f82051d7-efa7-4386-90b3-e27db90bd981` / Pages `9cd73910-ec80-4627-994f-f263a99a41c8`, not the regressed v0.8.49 Worker.
- No schema migration or production load. All local load processes completed. Follow-ups: controlled seeded Worker latency and 2h/24h soak before any V2 decision; no further storage redesign justified yet. See TRAINING_BYTE_ACCOUNTING.md and training-worker-check.json.

## v0.8.49 — deployed (2026-11-28)

- User authorized release and follow-up verification. PR #13 merged as `57eb157`; CI `46149769344` passed, including 301 tests and local Worker integration.
- Worker `aa003614-068d-4260-9f97-659b050043ae` verified at 100% traffic; health returned ok. Pages direct deployment `b154a372` after Git build remained Idle. Live HTML, `index-BAxWlWX-.js`, `index-BwQ0sL1W.css` matched dist; v0.8.49 verified.
- Rollback: Worker `f82051d7-efa7-4386-90b3-e27db90bd981`, Pages `9cd73910-ec80-4627-994f-f263a99a41c8` (v0.8.48). No storage migration.
- Follow-up localhost-only 100-user benchmark and test-runner readiness improvements remain separate from this production release.

## Training byte accounting — Phase 1 (2026-11-28)

- Branch `codex/training-byte-accounting`, base `f9a2289` / v0.8.48. Original research checkout untouched. No merge, push, deployment or version bump.
- Replaced repeated byte-cap archive encoding with weak event-size cache, exact metadata accounting and pruning deltas. Decision graphs are frozen on first accounting; archive containers stay mutable. Storage schema, writes, retention and export unchanged.
- 3,000-step differential oracle passed; training mutation/loader serialized bytes reduced 97.07%. Five-repeat 2,000-append median 87.043 → 11.422 ms. These are local microbenchmarks, not billing or Worker latency.
- Passed: 189 unit +112 UI tests, ESLint/types, formatting and build; real local Worker restart, idle and flow suites. Initial sandboxed Worker startup timed out; authorized localhost rerun passed. No 2h/24h soak repeated. See [TRAINING_BYTE_ACCOUNTING.md](TRAINING_BYTE_ACCOUNTING.md) for methodology, limits and rollback.

## v0.8.48 release — deployed and verified (2026-11-28)

- User approved merge/deployment of PR #8. Release metadata and bilingual bug-fix note updated.
- Python analysis dependencies now have uv manifest/lock, daily Dependabot and CI checks. Server implementation remains the tested two-hour candidate.
- PR #8 squash-merged as `73b5261`; final CI run `46115907488` passed Python checks, release/lint/types/format, 186 unit +112 UI tests, retention, build, audit, local Worker integration, idle and flow checks.
- Worker `f82051d7-efa7-4386-90b3-e27db90bd981` deployed with 100% traffic; production `/health` returned HTTP 200 and `ok: true` (version 6 is protocol version).
- Pages production `9cd73910-ec80-4627-994f-f263a99a41c8` deployed directly after Git build remained Idle. Live `https://tichu6.pages.dev` HTML, `index-B2ccE_hn.js` and `index-BwQ0sL1W.css` match local dist byte-for-byte; JS contains v0.8.48.
- Rollback targets: Worker `911edd78-017d-474a-bff4-05454b81d4e4`, Pages `c3264939-56ab-4dd8-98a8-47698597a56c` (v0.8.47). Durable schema and retention policy unchanged.
- No production load tests or manual stored-data changes. Original research checkout preserved. Physical-device gameplay and multi-day production stability remain unverified.

## Long-run stability follow-up — locally validated, awaiting review (2026-11-28)

- Branch `codex/long-run-stability`, based on latest main `3245b51`; PR #5 and
  prior report reviewed. Original research checkout/work remains untouched.
- No production requests, data/config changes, main merge, deployment or version
  bump. Review commits use `[CF-Pages-Skip]`; Worker deployment remains separate.
- Four real local cases (baseline/candidate × recording off/on), each 100 users,
  20 rooms, 7,201 seconds: 42,022–42,284 accepted play/pass actions, 140 room
  replacements, 220 periodic +20 final simultaneous reconnects per case. No
  protocol/runtime/sampling errors; all identity and final cleanup checks passed.
  One planned reconnect sample briefly had 101 sockets for 100 identities.
- Corrected measurement-only actor-retaining timers/room-ID registry. In the
  old/new pilot, 40 vs zero engines remained after teardown. All four long cases
  finished with zero RoomEngine/native WebSocket objects after 45 seconds.
- Server: deterministic bot queries use a bounded volatile entry instead of a
  durable policy write; actual state/deal persistence and retry safety remain.
  Training rollback copies mutable containers, preserving exact archive content.
- Additional logical data-key writes/action reduction: 7.55% recording off,
  5.71% on. P95 remains ~63–64 ms; no further large alarm reduction claimed.
  Retry-value storage grows to ~4.9 MB across 162 keys (24h retention); this is
  an explicit tradeoff, not erased data. Rules/privacy/protocol are unchanged.
- 1h unprofiled 100-user control, 1,000 distinct identity churn/accelerated 24h
  expiry, 300-object-per-kind GC regression, and deterministic archive benchmark
  passed. 186 unit +112 UI tests; lint/types/format/build; real Worker admission,
  privacy/bots, idle/flow and SQLite restart checks passed.
- Report, graphs, normalized cost/free-limit scenarios, raw-measurement limits,
  rollback and prioritized follow-ups: [LONG_RUNNING_STABILITY.md](LONG_RUNNING_STABILITY.md).
  Raw heaps/SQLite stay in `/tmp/tichu-stability-results`; Git includes sanitized
  numeric evidence only. Workerd `external` is unavailable, not zero. Native RSS
  and 6h+/multi-day operation remain follow-up validation, not proven leak-free.
- Next: review this branch/Draft PR. Do not merge or deploy without user approval.

## v0.8.47 deployed — active-player label cleanup (2026-11-28)

- Removed the visible current-turn caption from player tiles and its unused CSS
  and locale keys. Active colors/border, aria-current and central turn guidance
  remain intact; no game behavior changes.
- Release check, lint/types, 182 unit +112 UI tests, format and build pass.
  PR #7 CI also passed Worker integration, idle and flow suites.
- Merged as `99a6066`; Pages production `c3264939-56ab-4dd8-98a8-47698597a56c`
  deployed from verified dist. Live HTML/JS/CSS match local build bytes and
  bundled version is v0.8.47. Assets: index-CytTi0a8.js, index-BwQ0sL1W.css.
- Frontend-only release: Worker remains `911edd78-017d-474a-bff4-05454b81d4e4`;
  health returned ok. No production game mutations or load tests performed.
- Rollback frontend to Pages `a9b75083-c3d5-469b-89ea-d77364cbf994` (v0.8.46).

## v0.8.46 deployed (2026-11-28)

- User authorized deployment of player Hand/Won totals and current-trick starter.
- Release metadata and bilingual player-facing note updated together.
- Final release check, lint, frontend/server types, 182 unit +112 UI tests,
  formatting and production build pass. Local Worker integration/flow and
  four responsive viewport checks are recorded below.
- PR #6 merged as `5ff8b809e6216735740abaf88282e5526e3b084e` after CI passed
  (including real local Worker integration, idle and full game-flow suites).
- Backend deployed first: Worker `911edd78-017d-474a-bff4-05454b81d4e4`,
  confirmed at 100% traffic; public health returned ok (version 6 is protocol).
- Cloudflare Git build remained Idle; verified dist deployed explicitly to Pages
  production `a9b75083-c3d5-469b-89ea-d77364cbf994` from the merge commit.
- Live tichu6.pages.dev HTML, JS `index-DWsSrC5w.js` and CSS
  `index-XyXl1Ql4.css` match local build bytes; JS includes v0.8.46.
- Production checks were read-only health/static requests, not live game or load
  tests. Stored rooms, capacity, game rules and privacy unchanged.
- Rollback: previous Worker `cc232b67-fc3b-4001-8a92-d1889513ad57` and Pages
  `a0e2dc69-fe61-411c-b422-3c73445f1d57` (v0.8.45). New optional state metadata
  remains backward-compatible; do not delete room storage.

## Player card counts and trick starter — implemented locally, not deployed (2026-11-28)

- Approved visual: name-adjacent Pass badge, side-by-side Hand/Won totals.
  Branch `codex/player-captured-counts` in `/private/tmp/tichu6-performance`.
- Added optional public `capturedCounts` to shared and server views, containing
  counts only, not card identities or scores. Unknown older-server counts show
  a dash. Counts follow actual captured piles, including Dragon donation, and
  reset each round. No rules, version or production changes.
- Bilingual labels, active/dark colors, retained bot/offline/declaration status.
  Real local Vue screenshots at390/1200/834/320px passed horizontal overflow checks,
  including English dark mode and108-card totals. Long names truncate with title.
  These are desktop browser viewport checks, not physical-phone verification.
- Check, format, build and182 unit +112 UI tests pass; real local Worker admission,
  privacy, counts, bots and reconnect integration passes.
- Approved starter badge added below counts, alongside bot/offline/call metadata.
  Pass remains beside the name. Persisted optional `trickStarter` records the first
  actual play, survives overcalls/bombs/pass/finishing/reconnect and clears on
  collection/round end. Dog transfer waits for the recipient's actual first play.
  Older saved rooms recover from the first current-trick log entry only when its
  player name resolves uniquely; unknown history is not guessed from current top.
- Starter regression tests cover serialized restoration, older-state fallback,
  passed/finished starters, bomb takeover, Dog, new tricks/rounds and bilingual UI.
  Actual Vue screenshots with simultaneous Led/Passed badges passed the same
  four viewport overflow checks, including dark mode. Source game rules unchanged;
  only public display metadata added. Final real local Worker flow suite passed
  (preparation, reconnect clocks, Dragon collection, Dog cancellation and privacy).
- Future release needs backend before frontend for the added public fields.

## v0.8.45 server optimization — deployed (2026-11-28)

- Owner approved release of PR #5; squash merged as `dba72ec`. Original research
  checkout and unrelated changes preserved. Version/lockfile/release notes and both
  locales updated together with the maintenance note. No rule/schema/capacity or
  paid-plan changes; no room reset or production load test.
- Final release check/lint/types, 178 unit +110 UI tests, format and build passed.
  PR Verify46099274387 and merged-main Verify46099569091 passed. Earlier real
  local Worker and capacity/soak results remain recorded below.
- Backend deployed first: `cc232b67-fc3b-4001-8a92-d1889513ad57` at100% via
  `npm run deploy:server`. Previous rollback version:
  `09f0a1d0-4f13-4e5e-9550-0505f52ddf62`. Existing immediate update policy retained.
- Cloudflare Pages production: `a0e2dc69-fe61-411c-b422-3c73445f1d57`, main source
  `dba72ec`. The automatic entry remained Idle and the public origin still served
  the old build, so the tested dist was deployed explicitly with Wrangler Pages.
  GitHub Pages run46099569048 is a separate service, not Cloudflare deploy evidence.
- Read-only live verification: tichu6.pages.dev HTML, JS and CSS match local dist
  bytes; JS contains0.8.45. Worker health200 with ok=true/protocol6. No production
  room creation or gameplay smoke mutations; actual-device testing not performed.
- `docs/PERFORMANCE_OPTIMIZATION.md` retains measured savings, missed targets,
  cost assumptions and memory/history follow-ups. Production billing/Duration
  remain unmeasured. Do not infer a free-quota guarantee from successful deployment.

## Server performance optimization — initial review evidence (2026-11-28)

- Isolated worktree `/private/tmp/tichu6-performance`, branch
  `codex/server-performance`, based on latest main `c4c43d5` (rechecked before PR).
  Original research checkout and unrelated uncommitted changes preserved.
- Implemented changed-key atomic persistence and separate training dirty tracking,
  deduplicated alarms with restart/failure handling, persisted engine expiry and
  ambiguous-commit retry repair, per-socket changed-only snapshots, shared weak bot
  decision caching and per-pass presence indexing. Rules/privacy/timers unchanged.
- Fresh local baseline and candidate: 20/50/100 identities, 120 seconds each, twice
  per variant. Separate consent-enabled 100-person and 20-person/100-bot cases
  passed before/after. Each case includes 20 simultaneous identity reconnects.
- Paired 100-person results per accepted human move: WS sends -88.9%, setAlarm
  -68.1%, bot calculations -97.1%, data-key writes -29.5% (40% target missed).
  Combined key/alarm proxy -45.2%; consent-enabled proxy -28.1% (also misses40%).
  P95 66.4–66.8ms → 42.1ms. These are local API measurements, not billed SQL rows.
- Candidate 100-person/20-room soak passed 1,800.94 seconds, 10,681 human moves,
  minimum466/room, all100 connections and20 simultaneous reconnects. P95 63.31ms.
  Process RSS increased811.9→890.3MiB, peak900.3MiB. This includes instrumentation
  and runtime overhead; heap profiling/history bounds remain P1, not proven fixed.
- Final `npm run check`, `npm test` (178 unit +110 UI), `npm run format:check`,
  `npm run build` passed. Audit found0 vulnerabilities. Real local Worker server,
  flow, idle and process-restart suites passed: capacity races, privacy, bots,
  reconnect/grace, special cards, expiry and SQLite state restoration.
- `docs/PERFORMANCE_OPTIMIZATION.md` records architecture, quantified results,
  official-pricing assumptions, Free/Paid scenarios, missed goals, risks and rollback.
  Sanitized machine results: `docs/performance-results.json`. Reproducible scripts:
  `scripts/performance/`. Raw synthetic logs remain `/tmp/tichu-perf-results`.
  Initial counter-eviction pilot and a setup stale-revision failure were excluded;
  setup retry verifies effect; gameplay errors remain fatal. All tests are local.
- The default UI enables training consent; consent-off forecasts are explicitly
  separated. At the measured 100-person consent-on workload, even2h/day exceeds
  the estimated Free write allowance. Duration assumptions are not measurements.
- Review-only commit uses `[CF-Pages-Skip]` to suppress Pages preview deployment;
  GitHub Verify contains no deploy step. No version bump, main merge, production
  access/data/config change, deployment or paid-plan upgrade. Task-owned servers
  stopped. Next: review Draft PR; obtain separate approval before any release.

## v0.8.44 100-person production capacity — deployed

- User requested a new domain and an initial 100-person production capacity.
  Isolated worktree `/private/tmp/tichu6-production-100` preserves research/UI WIP.
  Rebased onto deployed278ac07; retains v0.8.43 private invites and room engines.
- Server admits100 identities including spectators/hall,20 rooms,120 transport
  sockets including handshake/reconnect headroom. Existing throttles, deadlines,
  storage schema and credential handling preserved. Bilingual UI/error text,
  room-creation button, README and policy updated together.
- Broadcast computes directory once and reuses room presence across recipients;
  private hands/membership remain personalized. Regression checks cover private
  data, per-recipient mine flags, spectator counts and disconnect presence.
- Final check,171 unit+110 UI tests,format and build pass. Real local Worker
  100/101 admission,20/21 room race,full-capacity reconnect,bots,privacy,forfeit,
  private invite,clock/idle and internal engine route tests pass.
- Final v0.8.44 local load:100 sockets,20 active rooms,one bot per room,120seconds,
  807 accepted human moves,min34/room,20 concurrent reconnects,all100 remained
  connected. Response p50 43.34ms,p95 307.72ms,max332.24ms includes client polling.
  This is not production latency or a long soak/free-quota guarantee.
- Earlier test attempts caught test-client auto-collect/revision races and dev
  reload socket loss. Fixed client to await server collection and assert continuous
  socket presence; final test ran against unchanged source/fresh local storage.
- Chrome375px preview showed capacity text fitting; header/footer notes open and
  Escape dismisses. Existing favicon.ico404 observed; no app-runtime error seen.
  Initial UI preview preceded rebase; merged UI/component checks pass. Physical
  iPhone/Samsung verification not performed.
- Domain candidate tichu6.com RDAP404; Cloudflare published com registration and
  renewal$11.17/year,not a reserved domain/final checkout quote. Browser remains
  signed out; login and owner purchase approval required. No purchase/paid upgrade.
  docs/PRODUCTION.md records rollout,origin-bound guest credentials and rollback.
- Released34da3ae to main. Worker09f0a1d0-4f13-4e5e-9550-0505f52ddf62
  deployed; health ok/protocol6. Pages45994488567 and Verify45994489558
  passed, including latest private-flow/idle suites. Production HTML/JS/CSS match
  local tested bytes. Single live WebSocket admission verified; no live load test.
  Task-owned local servers stopped. Existing research/UI checkout left intact.
- Remaining blocker is domain ownership/login/purchase approval only. No custom
  origin enabled for an unowned domain; no paid-plan change.100-person admission
  is live on the existing Pages URL; sustained quota/real-device limits above remain.

## v0.8.43 private rooms and per-room engine execution — deployed

- Private creation, six-character cryptographic invites, code-entry native modal,
  and fragment-based invitation link copy/consume implemented. All room members
  may copy; outsiders/directory never receive codes. Server blocks private
  spectating and direct-ID bypass, retains global limits and identity-based resume.
  Durable per-identity code attempts prevent reconnect resetting the throttle.
- ROOM_ENGINES/v3 introduces one internal engine DO per room UUID for deal/action/
  bot execution and persisted idempotent results. Existing rooms are preserved.
  IMPORTANT: Lounge still owns sockets, clocks and authoritative snapshots; this
  is compute isolation, not full room-ownership sharding or a capacity increase.
  See docs/PRIVATE_ROOMS.md for remaining full-sharding requirements.
- 170 unit + 109 UI tests pass. Real local Worker capacity, idle and flow suites
  pass with the new binding; flow includes invite/privacy/reconnect/no-public-
  engine-route checks. Local Chrome 320/820px modal checked, no page overflow;
  native focus/clipboard/fragment tests pass. Physical phones unverified.
- User approved v0.8.43 release. check, 279 tests, format and build passed.
  Worker 2fc4369c-1159-49f8-b936-62ec265d2023 deployed with v3/ROOM_ENGINES;
  health ok/protocol6. Main a699769 released; Pages 45992494526 and Verify
  45992495188 succeeded including capacity/idle/private-flow integration.
  Production HTML/JS/CSS byte-match the tested v0.8.43 build. No production
  room deletion/migration or live capacity tests performed.

## v0.8.42 Phoenix sound and Dog recipient feedback — deployed

- Phoenix in a new played combination uses the existing Dragon effect; own-turn
  and round-end cue priority stays unchanged. No new audio assets.
- Accepted Dog plays persist a public dogTransfer marker for the selected teammate,
  even if their finished seat passes the next turn onward. Same five-second
  recipient flash as Dragon, with bilingual Dog label. Initial/resumed snapshots
  do not trigger it; cloned snapshots do not restart it.
- check, 167 unit + 106 UI tests, format and build passed. Added accepted marker,
  public privacy, Phoenix single/combination, and Dog animation regression coverage.
  Real local Worker flow suite passed. No physical-device verification.
  User-approved release 4a74198 is on main. v0.8.42 release checks passed.
- Worker 28ce83c9-17a4-49de-9cdc-83aa6f40c419 deployed; health ok/protocol6.
  Pages 45936580422 and Verify 45936580628 succeeded including Worker/idle/flow
  CI. Production HTML/JS/CSS byte-match the tested build.

## v0.8.41 music and opening-turn changes — deployed

- User approved wall-clock modulo playback. Independent sessionStorage anchors
  for lobby/game survive reloads. Music starts at elapsed seconds modulo decoded
  duration after loading; effects unchanged. Storage denial and invalid/future
  anchors fall back safely. Existing interruption/gesture recovery remains.
- check, 166 unit + 104 UI tests, format and build passed. Tests verify modulo
  wrap, mute/unmute, independent tracks, explicit output restart, store recreation
  (reload), future timestamps and blocked storage. Actual iPhone listening not
  verified. Includes pending opening-minute and timer placement changes below;
  v0.8.41 release checks passed; user-approved deployment completed.
- Main d432d0f released. Worker 25af2250-82f2-4f27-8e51-0c48641aada9
  deployed; health ok/protocol6. Pages 45841362726 and Verify 45841364414
  succeeded including local Worker/idle/flow integration. Production HTML, JS
  and CSS byte-match the tested v0.8.41 build. Actual iPhone listening remains
  unverified. No live-room mutation for testing.

## Turn clock placement and opening minute — included in v0.8.41

- Moved the main TurnClock into GameControls immediately before the turn message;
  retained extension, warning, reconnect display and modal timers.
- Shared clock gives the post-exchange Mahjong holder 60 seconds while nobody
  has played; ordinary subsequent turns remain 30 seconds. Pending Dog selection
  keeps its own 30 seconds, declaration/reconnect rules remain unchanged.
  Existing persisted deadlines are not restarted. Updated bilingual rules.
- check, 166 unit + 102 UI tests, format and build passed; local Worker flow
  passed. Tests cover initial minute, restore stability, later ordinary turns
  and DOM clock placement. Chrome fixtures at 390/1024px show the clock above
  the turn message without overflow. No physical-phone test; deployed in v0.8.41.

## v0.8.40 tablet action width — deployed

- Root cause: desktop horizontal .controls flex layout let the message consume
  width while the nested action row shrank. Hand controls now stack and stretch
  at every breakpoint; action labels cannot wrap. Tablet primary actions have
  56px minimum height and 20px text. Small Tichu remains below the hand.
- check, 266 tests, format and build passed. Local Chrome fixtures at widths
  390/768/820/1024/1180/1366 have full-row Pass and no horizontal overflow.
  At 1024px: Pass 960x56; selected-card Pass/Play 476x56 each. Inspected
  screenshot /tmp/tablet-pass-fixed.png. Not physical tablet verification.
- User approved release, including Small Tichu placement correction below.
  v0.8.40 check, 266 tests, format and build passed.
- Main f747f1f deployed. Pages 45838938830 and Verify 45838939281 succeeded,
  including local Worker/idle/flow CI. Production HTML/JS/CSS byte-match the build.
  Frontend only; Worker unchanged, health ok/protocol6.

## Small Tichu below hand — included in v0.8.40

- Keep primary actions above the cards; move only Small Tichu below HandCards
  for exchange/play/trick. One declaration control uses the existing confirmation
  handler via a DOM target; eligibility and pending lock remain unchanged.
- check, 165 unit + 101 UI tests, format and build passed. Regression checks
  exchange/play placement and disappearance after first play. Local Chrome at
  320px confirms button below the hand with no horizontal overflow. No real
  iPhone verification; released with v0.8.40 above.

## v0.8.39 hand-top actions — deployed

- Removed the redundant hand-count heading and moved GameControls above HandCards.
  Own turn with no selection shows full-width Pass; ordinary selection shows
  equal-width Pass/Play. Selected bombs show only full-width Play, including
  out-of-turn bombs. No normal Play button while waiting on another player.
- Existing confirmation, special-card dialogs and Small Tichu remain available.
- check, 165 unit + 100 UI tests, format:check and build passed. Regression covers
  selection/clear/turn/bomb transitions and controls-before-hand ordering.
  Local Chrome fixture: 390px ordinary action widths 181px each, 320px bomb
  action 300px with no Pass, 320/1280px no horizontal overflow. No real-phone
  test. User-approved v0.8.39 released in 79cd4e3.
- Pages 45836651334 and Verify 45836651785 succeeded, including Worker/idle/flow
  CI. Live HTML/JS/CSS byte-match the tested build. Backend unchanged at
  ec461e0c-536c-4b5f-bd76-470ad8566407; health ok/protocol6.

## v0.8.38 empty room expiry — deployed

- Persist emptySince when the last human player disconnects. Bots and spectators
  do not count; progress does not extend the ten-minute empty-room deadline.
  A player reconnect clears it, and a later disconnect starts a new interval.
- Alarm scheduling includes emptySince + 10 minutes. Expiry removes the room
  and returns spectators to the lounge; existing 30-minute stalled-room cap remains.
  Older stored rooms get a baseline on first presence refresh, not immediate deletion.
- 165 unit + 99 UI tests passed, including exact expiry boundary, spectator/bot
  exclusion, restored persistence and reconnect/reset. check, format and build
  passed; local Worker idle/flow passed.
- Main a7cd951 released. Worker ec461e0c-536c-4b5f-bd76-470ad8566407
  deployed successfully; health ok/protocol6. Pages 45808945068 and Verify
  45808945181 succeeded. Live HTML/JS/CSS match v0.8.38 build.
  No production clock manipulation or forced deletion; ten-minute expiry was
  verified locally, not by waiting on an occupied production room.

## v0.8.37 guide typography and special-card centering — deployed

- Shared semantic typography tokens: guide summary 18px, subsection 16px bold,
  body/list 16px with 1.7 line-height, caption 14px. Removed rule-only 14px
  paragraphs and scoring-only spacing; all guides inherit GuidePanel rhythm.
- Dragon/Phoenix keep their existing scale. CSS compensates asymmetric
  transparent sprite padding using alpha bounds measured in each 384px cell:
  Dragon x76..333/y33..355, Phoenix x65..313/y38..360.
- check, 163 unit + 99 UI tests, format:check and build passed.
  Actual local Chrome at 320/390/1280px confirmed guide body/list 16px,
  no horizontal page overflow at 320/1280; inspected mobile guide screenshot
  and a CSS card fixture. No physical iPhone test.
- Commit 5ce88ae released to main. v0.8.37 release:check/check, 262 tests,
  format:check and build passed. Pages 45806428324 and Verify 45806429264
  succeeded, including local Worker/idle/flow integration. Production HTML,
  JS and CSS byte-match the tested build. Worker health ok/protocol 6;
  frontend-only release, backend unchanged.

## v0.8.28 clear turn chime — deployed

- Uses the exact approved MP3 sample. The local turn alert takes priority over
  the preceding play/pass, including entry from exchange and trick collection.
  Other players retain action cues; initial/skipped snapshots remain silent.
- check, all 155 unit + 92 UI tests, format:check and build passed.
- Commit2981406 deployed to a72d8caa.tichu6.pages.dev. Production HTML, JS
  and turn MP3 byte-match the tested build. Worker health is ok/protocol6.
- No backend changes. Physical iPhone listening remains unverified.

## v0.8.27 pass swoosh and Safari resume — deployed

- User requests a short pass swoosh and reports silence after switching from
  another app back to iPhone Safari. Replaced pass.mp3 with a short filtered
  paper-swish edit of the original card recording; no runtime synthesis.
- Pass now takes priority over the own-turn cue, including the final pass into
  trick collection. Repeated/initial snapshots remain silent.
- Recovery now observes visibility, pageshow/pagehide, focus and AudioContext
  state changes. Foreground resume waits for a pending suspend, discards stale
  attempts and times out a stuck resume. A subsequent trusted touch/click can
  recreate an interrupted context; the modal exposes Resume sound when needed.
- Tests reproduce interruption without a visibility event, suspend/resume races,
  permanently pending resume and gesture recovery. This is not physical iPhone
  confirmation; real-device listening and app-switch testing remain required.
- Validation: check,155 unit +91 UI tests,format:check and build passed.
  Pass MP3 decodes cleanly with peak-15.01dBFS. Frontend only; backend unchanged.
  Real iPhone app-switch verification remains outstanding.
- Commit2fb1265 is on main. Cloudflare production1d55ea97.tichu6.pages.dev
  serves HTML/JS/CSS and pass MP3 identical to the tested build. Production
  browser shows0.8.27 and the modal/preview without errors. Worker health
  remains ok/protocol6; no server deploy or live-room changes.
- Verify45653380812 passed through local Worker and idle checks; final flow
  verification was still running at this documentation update.

## v0.8.26 audio files — deployed

- User reports crackling on iPhone and requests audio files rather than code
  synthesis. The exact device-specific cause is not established; no claim that
  file conversion alone proves an iPhone fix.
- Exported the approved arrangements and revised cues once on the development
  machine, encoded18 local MP3 assets at44.1kHz (2.91MB total). Original exported
  PCM has0 clipped samples. Removed all runtime oscillators/noise generation and
  OfflineAudioContext code. Files are fetched and decoded at the playback
  context's sample rate; per-source fades avoid abrupt interrupted waveforms.
- Web Audio remains only for file playback and independent gain controls. Uses
  playback latency hint; preserves mute, persistence, visibility and stale-load
  guards. Assets are original project audio, not new third-party recordings.
- v0.8.25 commit1562078 was deployed to Cloudflare341ea14b-9f64-432c-99dd-36cb6c2e7ba5;
  production HTML/JS/CSS matched, speaker modal and version verified in-browser.
  Verify45650682181 passed all integrations. Separate GitHub Pages45650681724
  failed with HTTP500; retry API also returned500. Actual Cloudflare site works.
- v0.8.26 check,155 unit +86 UI tests,format and build passed. All18 MP3s
  decode to finite samples; maximum peak-6.98dBFS with no clipping. Built-preview
  browser verified music/effect controls and practice track transition without
  console warnings/errors. Preserve backend version
  2d2f7696-95b4-4c8f-8f67-1b2a12a52933. Real iPhone listening remains required.
- Released aaa60fb to main. GitHub push-triggered runs did not appear during
  verification after the prior GitHub Pages HTTP500; used the identical tested
  dist for direct Cloudflare production deployment a81cc475.tichu6.pages.dev.
  Live HTML,JS,CSS and all18 MP3 files matched local bytes. Production browser
  shows0.8.26 and sound modal/preview without errors. Worker health remains
  ok/protocol6; no backend deployment or live-room mutation.
- GitHub CI for aaa60fb has not run yet; local checks above passed. Do not
  describe the earlier0.8.25 CI run as covering0.8.26. User must recheck on iPhone;
  crackling elimination is not claimed from desktop or waveform checks.

## v0.8.25 audio release — prepared

- Ported only the approved audio work onto main v0.8.24; unrelated research,
  spectator and game-rule WIP remains in the original checkout.
- Header speaker modal independently controls music and effects, persists local
  settings and supports preview, keyboard dismissal and focus restoration.
- Original straight-time jazz-synth lobby/game loops, mellow game register,
  prioritized public-state effect cues and own-turn warning ticks. No external
  audio service. Hidden tabs suspend audio; stale renders cannot play after mute.
- Added regression tests for settings, snapshot selection and asynchronous audio
  lifecycle; volume changes retain playback position. See docs/AUDIO.md.
- Node26 release validation passed: check (ESLint and frontend/server types),
  155 unit tests,86 UI tests,format:check,release:check and build. npm ci audit
  found0 vulnerabilities. Original pre-port UI was checked at320/375px; actual
  iPhone audio output remains unverified.
- Frontend-only release: backend unchanged; deployment list confirms active
  Worker2d2f7696-95b4-4c8f-8f67-1b2a12a52933 and health ok/protocol6.
  Pages deployment verification pending; do not infer deployment from this entry.

## v0.8.11 mobile labels and reconnect grace — deployed

- Exchange recipients now sit above fixed-size preview cards without overlap.
- Turn clock shows only remaining seconds and refreshes its clock on deadline
  changes to avoid briefly showing 31 seconds at turn start.
- Phoenix singles describe the underlying rank (A 위 봉황), including history;
  lead-strength Phoenix uses a plain single label. Rules and scoring unchanged.
- Pass badges follow the team label in a reserved 28×16px slot, preserving
  player height when badges appear. 390px browser exchange selection/reselection
  and separated name/card bounds verified; six uncalled seats measured 50px.
  Real iPhone Safari remains unverified.
- Validation: check, 190 tests (137 unit + 53 UI), format and build passed.
- Added persisted per-turn reconnect grace: disconnect time + 180 seconds,
  then 30 seconds to act. Early reconnection starts 30 seconds immediately;
  repeated disconnects in that turn cannot extend it. Normal disconnected human
  turns use timeout/pass rather than the old 45-second bot strategy takeover.
  Bots, forfeits and idle seats continue immediately; lobby/grand/exchange retain
  their existing 45-second policy. Trick collection still takes five seconds.
- Grace deadline is public; internal per-turn allowance stays server-only.
  Local Worker flow test covers disconnect, early return, flapping and timeout.
- Reconnect validation: check, 194 tests (140 unit + 54 UI), format and build
  passed; real local Worker flow and idle checks passed.
- Released `cb5f8df` to main on 2026-11-25. Pages deployment
  `079158d5-2172-4c67-8895-ef0a8fe7384b` is active; production JS/CSS match
  the tested build byte-for-byte. Worker version
  `7408be7c-0b1e-4da8-8b91-644af027f045` deployed; production health is OK.
- Pages build and Verify (including all Worker integration checks) succeeded.
  No pending deployment work. Verify run:
  https://github.com/donan92/tichu6/actions/runs/45537406900.
  Live games were not disturbed for testing.

## v0.8.10 game flow — deployed

- Branch `fix/game-flow-timers`. Individual Small/Large Tichu penalty arithmetic
  was already correct; added explicit per-caller results and regression tests
  for teammate-first finishes, including triple victories.
- User clarified 1B/2A/3A: exchange choices can be replaced until all players
  confirm; the final confirmation atomically transfers the latest saved choices.
  Unsaved edits do not replace a previous confirmation. Callers and passed seats
  are visible on the table. Played cards are rank-sorted.
- Current trick only during play, including server spectator projections.
  Archived tricks become available after the whole 1,000-point match ends.
  Old saved mixed logs are hidden because their trick boundaries are unknown.
- Active Hono/DO backend and practice use persisted 30-second turn deadlines
  and 5-second collection deadlines. Reconnect, calls and dragon-target changes
  do not extend them. Illegal passes (lead/mandatory wish) use a legal bot move.
  Dragon defaults to the next opposing seat unless the collector chooses one.
- Validation: check (strict frontend/server types and lint), 189 tests
  (137 unit + 52 UI), format check and build passed. Real local Worker capacity,
  authorization, reconnect, idle and flow integration checks passed. Added
  `npm run test:flow` to CI for deadline persistence and alarm-driven actions.
- Browser: practice exchange preview/reselection/confirmation, declaration,
  countdown and seat pass badges checked at 390px. Actual phones unverified.
- Released `dfa1271` to main on 2026-11-25. Pages deployment
  `624beb0a-bc54-447f-be67-153117c6f172` is active; production JS/CSS match
  the tested local build byte-for-byte. Worker deployment
  `e0618d4e-08e3-4419-9b64-fb27d3eae6de` succeeded; production health is OK.
- Final local check, 189 tests, format and build passed again before release.
  GitHub Verify passed, including local Worker, idle and flow integration:
  https://github.com/donan92/tichu6/actions/runs/45533359974.
  No pending deployment work. Live games were not disturbed for testing.

## v0.8.9 reconnect loading — deployed

- Saved sessions show a loading screen before the first render; welcome and
  directory messages do not dismiss it until authoritative hall/state arrives.
- Disconnected room sessions show the same screen; errors offer retry or return
  to start without deleting saved credentials or forfeiting the game.
- Added transport tests for initial restore, delayed state timeout, retry and
  safe cancellation. check, 179 tests (131 unit + 48 UI), format and build passed.
- Real local Worker capacity, spectator authorization, bots and reconnect checks
  passed. Loading component visually checked at 390px; real phones unverified.
- Released cdb52aa to main. Pages fdc0d73c-743e-4ec0-b460-bb2206ff93f1
  succeeded; production homepage and all asset hashes match the tested build.
- GitHub Verify passed (including Worker/idle checks):
  https://github.com/donan92/tichu6/actions/runs/45422193811.
- Frontend-only release; Worker unchanged, production health v6 passed.
  Task-owned preview/Worker processes stopped. No pending release work.

## v0.8.8 lounge-only recording switch — deployed

- Replaced two radio choices with a native button role=switch, aria-checked,
  visible on/off label and44px target. Updated English/Korean opt-out copy.
- TrainingConsent renders only when session.mode=hall. Home, room, game,
  spectator and practice screens omit it without changing saved preferences.
- Default-on and explicit saved opt-outs retained. Tests cover repeated toggle,
  remount persistence and hall-to-room/practice/home transitions and return.
- check,176 tests (131 unit+45 UI), format:check and build passed. Version,
  lockfile and localized patch note updated together. Frontend-only release;
  Worker unchanged, production health v6 passed.
- Released af937b1 to main. Pages0604342d-defc-4f58-bfb8-0ad4464b64e3 succeeded;
  homepage and all5 asset hashes match tested v0.8.8. GitHub Verify including
  local Worker/idle checks passed: https://github.com/donan92/tichu6/actions/runs/45417271450.
- Production browser restored the existing practice without changing it and
  showed no recording controls;390px viewport had no horizontal overflow.
  Hall-only visibility and toggle persistence covered by component tests.
  No real phone hardware test claimed. No pending release work.

## v0.8.7 recording preference visibility — deployed

- User requested recording on by default with a visible opt-out notice and
  radio buttons. Moved TrainingConsent directly below the header on all views.
  Status, notice and on/off options are always visible; data/retention details
  remain expandable. Native radio labels have44px targets and keyboard focus.
- Missing browser preference now defaults on; saved false remains false.
  Invalid/unreadable storage stays off, and failed writes preserve withdrawal
  in memory. Existing server authentication and old-client default-off remain.
- English/Korean packs updated. Tests cover initial default, explicit off across
  remount/reconnect, handshake propagation, storage failures and repeated choices.
- check,175 tests (131 unit+44 UI), format:check and build passed. Browser tested
  on/off, reload retention and arrow-key selection.340px/390px fit without
  horizontal overflow;320px still encounters the existing page340px minimum.
  Not real iPhone/Samsung hardware verification. Screenshot:
  /tmp/tichu6-recording-radio-mobile.jpg.
- Version/lockfile and localized release note updated to0.8.7. This follows
  the user's deployment request and UI feedback. Frontend-only release;
  Worker remains3cea4505-6a0e-40a7-be41-27a6acf64311, health v6 verified.
- Released UI commitf453f55 and test fixba4909d to main. Version bump exposed an
  old test requiring an expired note; fixed it to verify the newest5 localized
  entries. All175 tests and full checks passed afterwards, including remote CI.
- Pages deploymentad1b799c-effa-4fa8-959e-abd542bc3a4b succeeded forba4909d.
  Production homepage and all5 asset hashes match the tested v0.8.7 build.
  Verify https://github.com/donan92/tichu6/actions/runs/45415643385 and Pages
  https://github.com/donan92/tichu6/actions/runs/45415643121 succeeded. Local
  preview server5194 stopped after QA. No pending release work.

## v0.8.6 released — 2026-11-24

- Includes the evaluated gentle bot strategy, opt-in private human gameplay
  records, match-group dataset separation and reproducible research artifacts.
- Version, both lockfile root versions and English/Korean patch note updated.
- Release validation, ESLint/TypeScript,131 unit+42 UI tests, formatting, build
  and npm audit passed (0 vulnerabilities). Real Worker/idle suites passed on
  these runtime changes in the preceding checkpoint; only release metadata
  changed afterwards.
- Released commit684763a by fast-forwarding main. Worker
  3cea4505-6a0e-40a7-be41-27a6acf64311 verified at100% traffic. Pages production
  0186696e-924d-4491-ac17-8f30b6cffaff succeeded for the same commit.
- Production homepage and all5 asset SHA-256 hashes match the tested v0.8.6
  build. Browser verified v0.8.6/latest5 notes, Escape dismissal/focus return,
  restored practice and unchecked recording preference; no console errors.
  This is desktop browser QA, not real iPhone/Samsung hardware testing.
- Production health v6 and one authenticated lounge welcome passed; no room
  created or live game changed. Export route returns404 without operator secret.
- GitHub Verify including local Worker/idle suites passed:
  https://github.com/donan92/tichu6/actions/runs/45405722529.
  Pages build/deploy also passed:
  https://github.com/donan92/tichu6/actions/runs/45405720970.
- Existing credentials and free hosting retained. No new secret, paid service,
  permission expansion, neural runtime or live-state reset. No pending release work.

## Latest checkpoint — 2026-11-24 bot research complete, local only

- Read [research results](../research/RESULTS.md) first for the current decision.
  Historical release notes and intermediate running-job notes below are retained.
- Two-hour experiment finished normally:17,430 matches,144,176 rounds,0 errors.
  E0 completed74,613 updates; DMC completed5,061/5,061/5,060 updates. All original
  handles and final-evaluation handles94246/61602 exited0. No training remains live.
- All predeclared final evaluations completed: E0/rule comparisons9×1,000 pairs;
  DMC3×1,000 pairs. DMC primary failed its gate; stageB skipped as planned.
  Never rerun these final sets for tuning. No new training job is authorized by
  the next-experiment proposal alone.
- Applied the fixed gentle rule scorer to shared src/game.js:botAction; exact
  evaluated behavior is preserved with one score computation per option.
  BOT_POLICY_VERSION=structure-gentle-v1 tags offline takeover records.
  E0 is stronger than baseline but loses points to gentle/calling opponent;
  DMC is weaker than baseline. No neural inference or per-turn LLM in production.
- Rule candidate's frozen full-match confirmation:79.34% wins against baseline,
  95% interval78.20–80.44%. One-new-bot mixed team's improvement is uncertain;
  do not claim all team configurations or human collaboration are proven.
- After adoption: npm run check, npm test (131 unit+42 UI), format:check, build,
  real local Worker capacity/authorization/reconnect/bot-alarm checks, and
  separate real local idle/offline-takeover suite all passed. Diff whitespace clean.
  Consent/export schema2 integration also passed before the isolated bot change.
- Human records: opt-in only,80KiB/7-day bounded private archive; anonymous match
  grouping prevents within-match train/test leakage. Legacy ungrouped records
  are train-only. No real human export/training or production export secret.
- Branch remains refactor/server-modules, baseline aca4f19/v0.8.5. Changes are
  uncommitted, unmerged, undeployed. No version bump. A future release must add
  version/release notes and verify both Pages and Worker deployments.

Next research: controlled warm-start DMC ablation described in
docs/LLM_MODEL_DECISION.md; use new final seeds, adequate validation and independent
training seeds. Do not launch it automatically or claim it was run.

## Last released baseline

- v0.3.0, commit `6f60568`: authoritative Worker, SQLite Durable Objects, automatic reconnect, 45-second offline bots, 24-hour inactive-room retention.
- Frontend https://tichu6.pages.dev/
- Worker https://tichu6-server.kelp-swaths-7q.workers.dev
- 31 automated tests passed; six real WebSocket clients, capacity, host departure, same-hand reconnect, and real offline alarm verified.

## Current release — v0.4.0 complete

Released public lounge (30 total connected users including spectators), five rooms, automatic random titles, nicknames up to five characters, and public-state spectators, with server-side authorization and request limits.

Decisions approved by user:

- Thirty includes people playing and watching, not just idle lobby users.
- Room titles are generated automatically, no manual editing in this version.
- Preserve Cloudflare free-tier deployment.

Current checkpoint:

- Lounge implementation reviewed: stale client callbacks, module cache version, and spectator seat labels corrected.
- Final checks passed: 41 tests, syntax checks, build, diff whitespace, and production dependency audit (0 vulnerabilities).
- Fresh local Worker integration passed: 30/31 users, 5/6 room creation, six seats, spectator privacy/action denial, same-hand reconnect at full capacity, origin rejection.
- Browser smoke test passed: hall entry, watching without cards, returning to hall, random room creation, reload into the same seat.
- Worker deploy dry-run passed with both Durable Object classes and rate limiter.
- v0.3 rooms are not automatically imported into v0.4. Storage remains intact; old endpoints return 410. README documents refresh/new-room migration.

Release verification:

1. Worker deployed successfully: `ee8fb0bf-746c-4817-a477-48116e6d1f2b` (v4).
2. Pages production build command changed and verified in dashboard: `npm run build`, output `dist` (includes `_headers`).
3. Main implementation commit: `19faeb9`. Pages deployment: `c1b73f40-1137-4598-ad12-c12e728ca897`, active.
4. Production smoke test passed: frontend v0.4.0, CSP and nosniff response headers, backend health v4, actual WebSocket welcome and hall entry.
5. Working tree implementation is merged; no pending implementation work in this release.

## Dependency maintenance checkpoint

- User requested automatic latest stable Python/JavaScript library maintenance.
- Added daily npm and GitHub Actions Dependabot configuration (major updates included). Python automation must be added with the first Python dependency manifest.
- This documentation change includes `.github/dependabot.yml`; scheduled updates become active when it reaches the default branch. Automatic merge is not configured.
- Python has no dependencies yet. JavaScript manifests and lockfile are included in the lounge release.

## v0.5.0 — bilingual UI and nickname policy

- User correction: use maintained libraries and semantic keys; never map entire sentences or write a custom translation engine.
- i18next 27.2.4 + browser language detector 8.3.1; esbuild 0.28.2 produces self-contained static assets.
- Packs: `src/locales/en.json`, `src/locales/ko.json`; language registry: `src/locales/index.js`. English fallback, saved selection, browser-language detection.
- New errors/history use `{code, params}`; room names use adjective/noun codes. Old string history/titles remain readable in their original language. Existing room/session credentials are preserved.
- Nicknames: ASCII A-Z/a-z/0-9 only, 1–8 characters, no trimming or case changes. Old invalid nicknames must be replaced on reconnect.
- Passed: 47 tests, syntax checks, build; real isolated Worker capacity/privacy/reconnect integration. Browser verified bilingual entry, eight-character nickname, room creation, language persistence after reload, in-game controls/history and card accessibility labels.
- Worker deployed: `daf08d99-11fd-452e-92e9-476fc2daa182` (health v5). Pages deployed commit `9c96b50`: `48f337f5-d70b-4a48-a205-5399be1eab8f`. Production bundle hash matches the tested local build; CSP, health v5, valid eight-character nickname admission and invalid Korean nickname rejection passed. Full npm audit: 0 vulnerabilities.

## v0.5.1 language-picker patch

- User reported a picker remaining open after language changes. Desktop native selection did not reproduce the persistent popup; rendering replaced the native select on every update, a likely cause on other browsers.
- Header/select now remain attached; only header text and screen content update. Focus restoration skips already-focused elements and prevents scrolling.
- Passed: 47 tests, syntax, build, whitespace checks. Browser native click selection, keyboard selection, Escape cancellation, and 390px viewport all closed the picker after selection. Actual iPhone Safari remains unverified.
- Frontend-only patch; backend unchanged. Pages verification follows main push.

## v0.6.0 — Vue / Vite / TypeScript refactor (released)

- User requested Vue, Vite, TypeScript, mandatory ESLint, clean code, and ES2026. Pinia manages shared session/game state. i18next-vue provides library-based reactive localization.
- JavaScript output is ES2026; TypeScript 6.0.3 no-emit checking uses ESNext because ES2026 is not a supported compiler target yet. CSS targets are separate to avoid Lightning CSS rejecting an ECMAScript target.
- Server and shared rules engine remain JavaScript with unchanged behavior; declarations expose typed frontend contracts. No Durable Object storage/protocol migration. Orval omitted because there is no OpenAPI gameplay HTTP API.
- Replaced HTML string renderer and custom build/preview scripts with Vue components and Vite. Stable native form nodes, keyed cards, modal Escape/focus behavior, recipient defaults, and reconnection are covered.
- ESLint includes Vue/TypeScript and existing JavaScript. Prettier makes previously minified source readable. Added read-only GitHub verification workflow.
- API key review: no credential configuration added; public API URL/account ID are identifiers. Keep deployment OAuth outside repository. Raw player tokens remain local and handshake-only. Environment files are now ignored.
- Local checks so far: 47 existing tests + 16 UI/transport tests, lint, strict typecheck, ES2026 production build, and npm audit (0 vulnerabilities). Browser checked language picker dismissal, watching without hands/actions, room creation, reload into same seat, modal cancellation/focus restoration.
- Final local verification passed: 63 tests, zero-warning ESLint, strict vue-tsc, Prettier check, ES2026 build, whitespace checks, and npm audit (0 vulnerabilities). Isolated Worker integration passed all capacity/privacy/reconnect/origin cases.
- Browser verified 390×844 layout (no horizontal document overflow), keyboard language selection/dismissal, practice grand declaration → ordered two-card exchange → play, and no console errors. This is not an actual iPhone Safari test.
- Existing engine/server normalized JavaScript is identical before/after formatting; backend deployment is not needed. Production backend remains health v5.
- Source and generated assets have no matches in a focused credential-pattern scan; no private environment/credential configuration is tracked. This is not an exhaustive historical secret audit.
- Implementation pushed as `b54e6db`. Pages `7b149d62-6f19-4212-8aa7-cd4fed1f90e7` is active; JS/CSS SHA-256 match the tested local build. Production CSP/nosniff, backend v5, visible v0.6.0 and real lounge entry passed.
- Initial CI passed all lint/type/format/unit/UI/build/audit stages but exposed an existing integration-harness race: another user’s hall broadcast was mistaken for the response to a create request. The harness now waits for request-specific state/error predicates. Fix `ec08462` passed local integration and all GitHub CI stages: https://github.com/donan92/tichu6/actions/runs/45131213643.

- Release complete: frontend v0.6.0 live, existing backend v5 preserved, no required follow-up implementation. A future stable TypeScript compiler can replace the documented ESNext checker fallback with ES2026.

## v0.6.1 — discoverable bot practice

- Returning users automatically reach the lounge, which had no practice entry. Added a visible five-bot practice panel in the lounge and clarified the home button in both languages.
- Reuses the existing local practice engine and five bots; no backend/protocol changes. Practice remains available while the lounge connection is unavailable.
- Added a UI regression covering lounge button → five bots → grand decisions → exchange. All 64 tests, lint/typecheck, formatting and build passed. Browser verified automatic lounge entry, visible practice button, five bots and progression to exchange; 390px layout has no horizontal overflow. Actual iPhone Safari remains unverified.
- Released v0.6.1 (`e40d09e`): production JS/CSS hashes match the tested local build; backend health remains v5. GitHub Verify passed: https://github.com/donan92/tichu6/actions/runs/45132422769.

## v0.7.0 — mobile hand and original card artwork

- Compact mobile table and six-column, three-row hand expose all 18 cards without a horizontal scroller. Selection uses a stable border and ordered badge, preserving full card touch targets. Wider small screens use nine columns.
- Original SVG suit/court graphics and four generated transparent special-card illustrations; ~185 KiB WebP sprite served locally. Raw PNGs, exact prompts and reproducible Sharp build are in `src/assets/cards/README.md`.
- Added card-selection/localized-label and pip-count tests. No rule, server, protocol or private-state changes.
- Browser checked 375×667 first/last-card selection and repeated deselection, with all 18 cards visible at scrollY=0; 390×844 and 430×932 also fit, without horizontal overflow. Actual iPhone Safari remains unverified.
- Passed: zero-warning ESLint, strict frontend typecheck, 66 tests, Prettier and production build. Desktop 1280px card art also verified. Production verification is recorded below.

- Released `e4f90cc` on main: all four production assets (JS, CSS, SVG, WebP) match local SHA-256 hashes; backend remains health v5. Production v0.7.0, English 18-card hand and phoenix artwork verified at 375×667 with no console errors. GitHub Verify (including Worker integration) passed: https://github.com/donan92/tichu6/actions/runs/45137647847. npm audit: 0 vulnerabilities. No pending implementation work; actual iPhone Safari testing remains a device-specific limitation.

## v0.7.1 — standard playing-card correction

- User rejected the prior decorative suit/court design. Standard spades/clubs use blue-black #172535; diamonds/hearts share a red with a slight pink tint, #c92e4b. Numeric suit IDs and rules remain unchanged.
- J/Q/K now use three distinct generated double-ended human portraits. Special cards have no printed names/letters; mahjong carries 1. Screen-reader labels stay localized.
- Maintains the mobile 18-card grid. Passed ESLint/typecheck, 68 tests, formatting and build. Browser verified 375px and 1280px layouts, distinct J/Q/K art, shared red/black suit colors and court selection. Actual iPhone Safari remains unverified.
- Released `7c297ab`: production shows v0.7.1 and all seven JS/CSS/SVG/WebP assets match the tested local hashes. Backend health v5 unchanged. GitHub Verify including Worker integration passed: https://github.com/donan92/tichu6/actions/runs/45139079022. No pending implementation work.

## v0.7.2 — single centered suit

- Numeric cards and aces now show one centered suit symbol with corner ranks, removing repeated pip layouts and the duplicate corner symbol. Court portraits and special artwork stay intact. Mobile and desktop share the centered layout.
- Updated regression coverage for one symbol and readable ranks across 2–10/A. Passed 68 tests, ESLint/typecheck, formatting and build. Desktop browser visually verified centered single symbols.
- Released `0314225`: production index and JS/CSS SHA-256 match the tested build; backend health v5 unchanged. CI: https://github.com/donan92/tichu6/actions/runs/45200420321 (all check/test/build/audit/Worker integration stages passed).

## v0.8.0 — approved navy UI, balanced bots and revised calls

- User selected the second (navy) desktop concept, requested a mobile version, then explicitly approved the mobile 6×3 layout. Existing card art retained; navy/slate surfaces and amber actions apply to home, lounge, room and game. No external design runtime or service added. Official Anthropic frontend-design and Product Design ideation/image-to-code guidance used.
- Korean name is 티츄. Large/라지 티츄 ±200 follows ten initially visible cards; eight more follow all decisions. Small/스몰 티츄 ±100 remains before first play. Old persisted rounds retain their stored initial-card IDs; new rounds use ten.
- Server fills missing seats with durable bots at match start. Human counts differ by at most one across A/B; shuffle within that constraint uses the existing cryptographic unbiased shuffle. Identities/names move together, teams persist across rounds. Bots never count as connected identities or coordinators. No humans online pauses progression; TTL and reconnect behavior preserved.
- Added localized combination guide below game and on home. Protocol has additive public `bots` flags; no secrets or private bot hands exposed. Backend health increments to v6, no storage migration/reset.
- Local Worker integration passed capacity/privacy/reconnect/origin plus solo start → five bots → ten-to-eighteen-card transition. All 71 tests, ESLint/typecheck, formatting and build passed. Mobile 390×844, compact 375×667 and desktop 1280×900 visually checked; no console errors. Actual iPhone Safari remains unverified.
- Released `9042c81`: backend `e31ba695-64bf-4eb3-8801-55f8eb0de016`, health v6; Pages v0.8.0 index and seven shipped assets match local SHA-256. Real lounge reconnect succeeded, existing room visible. GitHub Verify including real Worker tests passed: https://github.com/donan92/tichu6/actions/runs/45205343530. Design QA: `design-qa.md`. No pending required implementation.

## Bot strategy improvements — released

- Branch: `improve-bot-strategy`. Shared practice/server strategy now prioritizes singleton exchanges, received-card mahjong wishes, low loose singles, ace retention, scoring-card conservation, and taking valuable tricks. Bombs are preserved during exchange/play and reserved for opposing valuable tricks or opponents near finishing; teammates' leads are generally respected.
- Declared partners receive phoenix → A → dragon → K → Q, excluding protected bomb cards. Caller allocation happens before ordinary partner allocation. No private-state/protocol/schema changes; existing private exchange IDs identify received cards, with an A fallback for missing/old exchange data. Public hand counts are used without inspecting other hands' card identities.
- Exceptions: mandatory wishes and immediately finishing a hand override normal play preferences. With fewer than two non-bomb cards, mandatory two-card exchange takes precedence; otherwise no protected bomb cards are exchanged. A declaration after an exchange was submitted cannot revise that exchange.
- Added strategy regressions, privacy-independence coverage and 12 complete simulated rounds. Checks: ESLint/strict frontend typecheck, unit/UI tests, formatting and production build. Real isolated local Worker integration passed identity/room races, spectator privacy/authorization, reconnect, origins, and one human plus five alarm-driven bots through ten-to-eighteen-card dealing.
- No measured win-rate claim. No UI changes or device-specific verification needed. Backend/shared JavaScript is linted/tested, not TypeScript-checked.
- Released `a1f0af3` on main: Worker version `ddbfbce3-ecc7-488b-934a-fd583173ea1f`; Pages production deployment `d65b97f4-a2a6-4562-b6ec-574d4ca5925e`. Production HTML and all seven asset SHA-256 hashes match an isolated build of the merged commit. Backend health v6 and an authenticated lounge WebSocket welcome passed. GitHub Verify and Pages deployment succeeded: https://github.com/donan92/tichu6/actions/runs/45207843877. All 84 local tests passed before release. No pending bot-strategy release work.

## Counterclockwise table progression — released

- Reversed the relative seat-to-screen mapping: the next engine seat now appears on the right, so play advances counterclockwise for all six player viewpoints and spectators. Seat IDs, teams, exchange recipients and authoritative turn order remain compatible with existing rounds.
- Added a component regression covering every viewpoint, all six active seats, and actual engine play/pass transitions. Existing desktop/mobile CSS positions are reused without changing controls.
- Passed `npm run check`, `npm test` (63 unit + 22 UI), `npm run format:check`, and `npm run build`. No protocol/transport changes. Browser viewport and real iPhone Safari visual checks have not been performed for this change.
- Released `d858f18` on main; Cloudflare Pages production deployment `82bc72ae-3ca2-4e6b-b9ce-29f471260ba6` is active. Production HTML and all seven asset SHA-256 hashes match the tested build. GitHub Verify (including local Worker integration) passed: https://github.com/donan92/tichu6/actions/runs/45208666747.
- Frontend-only change; existing Worker deployment `ddbfbce3-ecc7-488b-934a-fd583173ea1f` remains active and production health v6 passed. No pending release work.

## Thirty-minute idle logout — released

- Branch `idle-logout`: authoritative lounge idle deadline covers players, spectators and hall users. Accepted create/join/leave/game requests or explicit entry reset the clock; ping/pong, broadcasts, rejected requests, reload and automatic reconnect do not. Local-only card selection is not a server action.
- At 30 minutes the server revokes socket authorization, closes with 4009 and frees connected capacity. Waiting seats are removed; ongoing seats retain identity/hand/team and become bot-controlled immediately, bypassing the normal 45-second disconnect grace. All-idle rooms finish the current round with bots, then wait for a user to start the next round. Ordinary all-offline pause and 24-hour expiry are preserved.
- Client clears the displayed game and returns home with localized explanation; idle sessions do not automatically reconnect on reload. Explicit entry reuses the private credential to recover the original seat and remaining hand. Existing storage migrates additively; activity timestamps/idle flags remain private, and existing public bot flags indicate takeover. Stale activity records expire after 24 hours.
- Passed 93 tests (68 unit, 25 UI/transport), zero-warning ESLint, strict frontend typecheck, Prettier and build. Exact-deadline, rejected-action, hibernation upgrade, automatic-reconnect, state-clearing and same-seat-return regressions added.
- Real isolated Worker tests passed existing capacity/authorization/privacy/reconnect/origin and five-bot progression cases. New `npm run test:idle` passed actual auto-response pings → close 4009 → bot progression → capacity release → rejected automatic retry → manual same-seat return. CI runs it using a local-only clock-aging fixture excluded from the production entrypoint. No real 30-minute production timeout or device-specific Safari test was performed.
- Released `abf6ab2` on main. Worker version `2414d50e-1811-4c62-b9fc-7ce50fecd880`; Pages production deployment `30f5f6a8-58ba-4bc3-8a68-f7e5e286fbb8`. Production HTML and all seven asset SHA-256 hashes match an isolated build of the merged commit; health v6 and authenticated lounge WebSocket welcome passed. GitHub Verify including both real Worker suites and Pages deployment succeeded: https://github.com/donan92/tichu6/actions/runs/45210464136. Existing room storage retained. No pending release work.

## v0.8.1 — approved card design (released)

- Implemented the explicitly approved mobile mock and court sheet: twelve suit-specific upright J/Q/K illustrations, four clean special illustrations, one top-left rank and centered numeric suit. Heart/diamond indices share #c92e4b; spade/club indices #172535. Removed reversed bottom indices, yellow gradients and decorative frames.
- Preserved six-column mobile hand and compact short-screen fallback, added correct A/B badges, centered hand heading, flat amber selection, and collapsed combinations below controls. Existing counterclockwise seat mapping, private-state handling and server rules unchanged.
- Source PNGs, generated WebP atlases, exact generation prompts and approved references committed together; asset rebuild remains reproducible. No runtime image service. Temporary visual fixture removed before build.
- Passed 94 tests (68 unit + 26 UI), zero-warning ESLint, strict frontend typecheck, format and production build. Browser checked real practice declaration/exchange/play, first/last selection, repeated deselection, guide keyboard dismissal, English and 375/390px mobile plus 1280px desktop. Console errors none; actual iPhone Safari not tested. QA evidence and intentional runtime differences recorded in `design-qa.md`.
- Released `dec4653` on main. Pages production deployment `033edf9f-5ce8-4cfc-a321-f0751344e124` active; HTML and all five shipped assets match the tested build SHA-256. Production v0.8.1, authenticated lounge reconnect and practice 18-card artwork rendering passed, with no console errors. Screenshot: `docs/design/production-courts-mobile.jpg`.
- GitHub Verify (including local Worker integration) passed: https://github.com/donan92/tichu6/actions/runs/45212563253. Pages build/deploy succeeded. Frontend-only release; existing Worker `2414d50e-1811-4c62-b9fc-7ce50fecd880` remains active and health v6 passed. No pending deployment work.

## Game UX feedback — released

- Branch `game-ux-feedback`. Private exchange receipt maps each partner to sent/received cards. Only the sender's submitted cards appear before all exchanges complete; received cards appear after completion. Receipt clears on own first accepted play or first trick collection, persists correctly across reconnect, and is excluded from spectator snapshots. Additive private `exchangeReviewClosed` storage flag; old rounds use captured-card fallback.
- Active-game header offers Give up game with explicit warning, cancel/Escape and focus restoration. Confirmation uses authenticated `forfeit`, returns to the lounge and permanently replaces only that socket identity's seat with a bot. No score/declaration reset. Rejoin as player is denied; watching remains allowed. Last-human rooms follow existing cleanup. Practice confirmation ends the local game.
- Table labels now include team A/B, player name and team color. Ranked/ranged combinations appear on table, selection preview and new history entries; full house names use the triple rank and bombs distinguish four-of-a-kind from straight flush. Existing generic history still renders. All text is localized in Korean/English.
- Passed 99 tests (70 engine/server + 29 UI), zero-warning lint, strict frontend typecheck, formatting and build. Expanded real local Worker integration passed private receipt correctness, spectator redaction, forfeit-to-hall, bot takeover and rejected seat reclaim, plus existing capacity/privacy/reconnect/origin checks.
- Browser verified real practice exchange receipt, first-play removal, colored team label and `6 싱글`, repeated modal open/cancel/Escape, focus return and confirmed exit. Checked 375×812 (no horizontal document overflow) and desktop 1280×900; no console errors. Actual iPhone Safari remains untested. Screenshot `/tmp/tichu6-ux-forfeit.jpg` shows the practice warning.
- Released `ed6b8c3` on main. Worker version `8aac4040-15a0-4cf3-9f36-7e8e566a990a`; Pages production deployment `77078863-c5b2-48c3-8c02-21b682ee1b9c`. Production HTML and all five asset SHA-256 hashes match an isolated build of the merged commit. Backend health v6 and authenticated lounge WebSocket welcome passed; durable room state retained. GitHub Verify including exchange/forfeit and IDLE Worker integration passed: https://github.com/donan92/tichu6/actions/runs/45215634265. Pages deployment succeeded. No pending release work.

## Header version label

- Added a small muted version beside the 6T logo on every screen, sourced directly from package.json so future releases update automatically.
- Passed check, all 99 tests, format check and build. Checked 375px Korean practice header: version visible, no overlap with language picker or game exit. No server/protocol changes.
- Released `fe0b1c0`; Pages `67a6f633-6896-4d3d-a55c-d28e98742d3d` active. Production header visibly shows the package version; initial domain propagation delay resolved. GitHub Verify and Pages succeeded (Verify run 45216062572). No backend changes or deployment required.

## v0.8.2 — persistent bot practice (released)

- Save the complete practice engine state after initial deal and every accepted human/bot action; restore before automatic server-session reconnect. Same-browser localStorage key `tichu6-practice-v1` contains local practice only, no server credentials. Reload preserves scores, hands, calls, exchanges, turn and bot names; timers restart from restored state.
- Confirmed practice forfeit clears the save before exit; cancellation/disposal/reload preserves it. Versioned/bounded saves with structural/card checks; corrupt/incompatible or unavailable storage produces localized warnings, not a startup crash. No server/protocol/schema changes.
- Real local browser verified identical ten-card and eighteen-card hands after reload, continuation into exchange, confirmed forfeit followed by reload into home, and no console errors. Actual Samsung Internet/iPhone Safari not tested.
- Passed 106 tests (70 engine/server + 36 UI/storage), zero-warning ESLint, strict frontend typecheck, formatting and production build. Tests cover whole-round state roundtrips, bot resumption, server-session precedence, cancellation/forfeit, invalid versions and storage failures. Released `b20ae4a`: production HTML and all five asset SHA-256 hashes match the tested build; backend health v6 unchanged. Production browser verified same-hand reload and no restoration after confirmed forfeit. GitHub Verify 45221877262 and Pages deployment succeeded. No pending release work.

## v0.8.3 — button-based selection modals (released)

- Replaced language and dog/dragon recipient native selects with a shared Vue picker using native modal dialog focus containment. Options are touch buttons with selected indicators; selection closes and restores trigger focus. Cancel, Escape and backdrop dismiss without changes. Disabled/pending game state closes recipient pickers; server authorization remains unchanged.
- Selecting a recipient does not submit a move: existing play/collect buttons still confirm it. Existing valid default targets and automatic target correction are preserved. Mahjong/phoenix rank selects remain outside this request.
- Browser verified 375×812 language switching, repeated open/select/cancel/Escape, localized cancel text and focus restoration. Player selection and disabled-state behavior covered by component tests. Actual iPhone Safari/Samsung Internet remain untested. Preview: `/tmp/tichu6-language-modal.png`.
- Font requirement for follow-up: support Korean, English, Japanese, Simplified Chinese and Traditional Chinese with language-appropriate glyphs; do not choose a Korean-only font as the universal CJK solution. Font and card aspect-ratio changes are not included in this patch.
- Passed `npm run check`, `npm test` (70 engine/server + 36 UI), `npm run format:check`, `npm run build` and diff whitespace checks. Released `ec758b8` on main; Pages production `a167c7b4-13ce-4a92-9a01-b01338a76aa0` active. Production HTML and all five assets match local SHA-256. GitHub Verify 45223860359 (including Worker integration) and Pages succeeded. Production browser confirmed v0.8.3, Korean/English switching, dismissal/focus return and no console errors; mobile screenshot `/tmp/tichu6-v083-production.png`. Backend unchanged, health v6 passed. No pending release work.

## Court layout release — scoped frontend patch

- Backported only approved court portrait bounds, four suit inks, stacked rank/suit indices, bottom-right alignment and consistent hand-card ratio onto production main. Runtime refactor, protocol validation and dependency/font changes remain on the original branch. No Worker changes required.
- Passed check, 106 tests, format check and build. All twelve court portraits visually verified at 375px against the approved layout. Released together with the numeric pip update below.

## Numeric pip layouts — frontend release

- Replaced single numeric emblems with exact 2–10 pip counts using standard mirrored columns inspired by the official Balatro deck reference (https://www.fangamer.eu/products/balatro-playing-cards). Lower pips rotate 180 degrees; aces keep one large symbol. Existing vector suits and four inks retained.
- Regression covers counts, unique positions, horizontal symmetry, rank labels and SVG bounds. Passed check, 106 tests, format check and build. Desktop and 375px previews checked across all four suits; pointer selection and keyboard deselection passed. At 320px the existing 340px page minimum causes horizontal scrolling; individual pip bounds remain intact. Actual iPhone Safari not tested.
- Preview `/tmp/tichu6-pips-mobile.png`. Released `a3b0c06` on main; Pages production `ed19d3d1-ac2c-4090-895c-1d882e100c47`. Production index and all five assets match local SHA-256. Existing backend health v6 and authenticated lounge welcome passed; no Worker code deployed. GitHub Verify including Worker/idle integration succeeded: https://github.com/donan92/tichu6/actions/runs/45234721173. Production 375px practice visually verified with no console errors; screenshot `/tmp/tichu6-pips-production.png`.

## Card proportion correction

- Removed table-room overrides that forced 64px/78px card heights and disabled aspect ratio on short screens. Hand cards retain 7:10 at every viewport height. Scaled rank indices with card width and enlarged numeric pips from 19 to 22 SVG units with wider symmetric columns.
- Checked the real 18-card practice exchange screen at 375×667, 390×844 and desktop 1280px: measured ratio ~0.700, no horizontal overflow on mobile, pointer selection/Space deselection and focus retained. Preview `/tmp/tichu6-proportions-mobile.png`. Actual iPhone Safari remains unverified.
- Passed check, 106 tests, format check and build; numeric count/symmetry/bounds regression updated. Released `c837c46` on main. Pages deployment 45235815229 succeeded. Production HTML/all five asset hashes match the tested build; backend health v6 and lounge welcome passed. Production 375×667 18-card hand measures 7:10 with no horizontal overflow. Preview `/tmp/tichu6-proportions-production.png`. CI: https://github.com/donan92/tichu6/actions/runs/45235816433.

## More distinct suit inks — local preview

- Increased suit saturation and hue separation: spades #195dcc blue, clubs #00864b green, diamonds #c65a00 orange, hearts #d51f3a crimson. Ranks/pips/court indices inherit the inks; portrait assets unchanged.
- All four suits checked at 375px with numeric, ace and court cards. Preview `/tmp/tichu6-saturated-suits.png`. Not deployed.

## Mid-tone suit inks — released

- User rejected the bright preview. Set midpoint inks between the original and bright palettes: spades #17448b, clubs #0c6942, diamonds #ba5114, hearts #ba2835. Supersedes the preceding local preview. Released `e476d46` on main; Cloudflare Pages `7a505fcb-949f-465b-8202-608330eb8f22`. Production HTML/all five asset hashes match the tested build, all four computed suit colors match approved values, backend health v6 and lounge welcome passed. CI including Worker/idle integration passed: https://github.com/donan92/tichu6/actions/runs/45238459501. No Worker changes/deployment. Screenshot `/tmp/tichu6-mid-tone-production.png`.
- Visually checked all four suits at 375px. Preview `/tmp/tichu6-mid-tone-suits.png`. Check, tests, format and build passed.

## Room progress timeout — deployed

- Rooms expire 30 minutes after creation or the last accepted game action, including bot moves. Presence, join/watch, reconnect and pings do not extend the persisted lastProgress clock. All occupants detach to the hall and the room disappears from the directory; expired requests cannot revive it.
- Expiry is scheduled using Durable Object alarms and checked before gameplay/bot actions. Existing rooms receive one full window on first load; repeated hibernation preserves the baseline. No destructive schema migration or manual live-room reset.
- Passed check, 110 tests, format and build. Real isolated Worker idle suite passed online player/spectator room expiry, hall return and failed room resurrection. Full isolated Worker capacity/races/privacy/reconnect/bot/exchange/forfeit integration passed on port 18940. Released `98f8265` on main; Worker version `02f828d5-1bce-413a-9f49-109845815556` verified at 100% traffic, Pages `a4a39f49-12b4-44ec-8f9e-6ada0bc0c11c`. Production frontend index/all assets match local SHA-256, backend health v6 and authenticated lounge welcome passed. Existing rooms preserved and receive a one-time migration window. Production room-expiry time was not accelerated or tested against live players. CI including local room-expiry, capacity and idle integration passed: https://github.com/donan92/tichu6/actions/runs/45297364185.

## v0.8.4 — player-facing patch notes (deployed)

- Header and home-footer version buttons open an accessible native dialog showing the newest five releases, one short player-facing summary per version. Korean/English summaries cover actual v0.8.0–v0.8.4 changes; routine maintenance must use “버그 수정” / “Bug fixes.” Keep older history in `src/release-notes.json` while displaying only five.
- Added required release-note rules to AGENTS.md and CONTRIBUTING.md. `release:check` rejects version/lockfile mismatches, missing current notes/translations, duplicate or unordered versions and invalid summaries. It runs in check, prebuild (including Pages) and predeploy:server. Editorial accuracy remains part of release review.
- Passed check, all tests, format check and build. Component tests cover five-entry rendering, repeated opening, close/Escape/backdrop, focus restoration, separate trigger IDs and localization. Local browser at 375×667 verified all five short summaries, header/footer opening, keyboard reopening, dismissal and focus restoration without horizontal overflow. Screenshot: `/tmp/tichu6-patch-notes-mobile.jpg`. Actual iPhone Safari/Samsung Internet remain untested.
- Isolated branch `feat/patch-notes`, worktree `/tmp/tichu6-patch-notes`, based on production main `1a8a03d`; original refactor/card worktree untouched. No backend/protocol changes. Released `1489e00` on main; Pages production `1430c879-3bd6-4c9f-b308-aa01b6bcddc1`. Production homepage and all five asset SHA-256 hashes match the tested build. Production browser verified v0.8.4, all five summaries during restored practice, Escape dismissal/focus return and no console errors. Screenshot: `/tmp/tichu6-v084-production.jpg`. GitHub Verify including Worker/idle integration passed: https://github.com/donan92/tichu6/actions/runs/45301240790; Pages run 45301239610 succeeded. Worker unchanged at `02f828d5-1bce-413a-9f49-109845815556` (100% traffic), health v6 passed. No pending release work.

## NestJS backend feasibility review — no implementation or deployment

- User clarified the goal is a recognizable TypeScript framework with modules/services/controllers, not merely splitting JavaScript files. Keep Vue; evaluate NestJS for the backend. No runtime source, dependencies or deployment configuration changed. Branch `refactor/server-modules` currently contains review documentation only.
- Reviewed production-main sources: `server/lounge.js` owns admission, identity-based reconnect, global capacity, room membership, game actions, private/public snapshots, persistence, idle takeover and alarms. `server/worker.js` owns routing and retains the legacy GameRoom class required by the Durable Object binding. Shared `src/game.js` also runs in browser practice.
- NestJS modules/providers and a WebSocket gateway fit the desired application structure. A conventional Node.js NestJS service is the recommended target if framework conventions are the priority. Preserve the existing raw WebSocket wire format with a configured parser; Socket.IO is not a drop-in replacement for the browser client.
- Cloudflare Workers supports Node HTTP APIs but explicitly does not support the Node HTTP server `upgrade` event or direct underlying socket access. Therefore ordinary Nest WsAdapter wiring is not a drop-in replacement for Durable Object WebSockets. A custom adapter or standalone Nest application context inside Durable Objects is a research alternative, not verified compatibility; standalone context does not automatically apply request guards/pipes/interceptors.
- A Node deployment must replace Durable Object persistence, serialized admission/action handling, alarms and socket attachment recovery. Choose durable storage and a single-writer/multi-replica strategy before implementation; do not rely on process-local timers or memory alone. Preserve both 30-minute policies, 30 identities/five rooms, spectator privacy, bot takeover, token identity and saved games. Keep the existing JS engine initially behind a service, then migrate the shared implementation to TypeScript without maintaining divergent rule engines.
- Proposed feature modules: Session (identity/reconnect), Lounge (capacity/directory), Room (membership/forfeit), Game (rules/turns/bots), Persistence (storage/atomic updates), Lifecycle (idle/expiry), with a thin gateway and explicit public-state serializer. Validate with the existing unit and real transport tests, restart recovery, concurrent admissions, malformed messages and unauthorized actions before any cutover.
- Sources checked 2026-11-24: https://docs.nestjs.com/modules, https://docs.nestjs.com/websockets/adapter, https://docs.nestjs.com/standalone-applications, https://developers.cloudflare.com/workers/runtime-apis/nodejs/http/. Review only: no Nest prototype, startup/performance measurement, hosting selection or migration tested. Next decision is hosting/state-storage direction before implementation; production remains v0.8.4.

## v0.8.5 — Hono + TypeScript server services (deployed)

- Supersedes the NestJS proposal above: user chose to keep Vue, Cloudflare Workers and SQLite Durable Objects, adopting Hono and TypeScript services without a separate Node host/database. Updated AGENTS.md/CONTRIBUTING.md accordingly. No production resources or credentials changed.
- `server/worker.ts` is the Hono HTTP entrypoint; `server/lounge.ts` wires session, room, game, snapshot, lifecycle, transport and persistence services. The Durable Object adapter owns the concurrency gate and persist-before-ack ordering. Validated network commands discard identity/seat fields; snapshots remain explicit allowlists. Existing class names, public-v1 identity, storage keys, raw WebSocket protocol, two idle policies and migrations remain intact.
- Active server code is strict TypeScript with separately generated Cloudflare runtime types (`tsconfig.server.json`). Check/build and the server-deploy prehook enforce it. Tests directly execute erasable TS on Node 22.18+. Shared `src/game.js` and the isolated `server/legacy-game-room.js` remain JavaScript with declaration boundaries, not implementation type checking. Legacy GameRoom is retained for stored objects and remains unreachable through public routing.
- Added HTTP origin/preflight/rate-limit/forwarding regressions, malformed command and identity-field filtering tests, persist-before-ack coverage, and compile-time contract rejection cases. Existing game, privacy, capacity, reconnect, bot and timeout tests remain green. Local Worker integration on port 18940 passed 30/31 identity and 5/6 room races, spectator privacy/action denial, reconnect, bots, exchange and forfeit. Isolated idle integration passed room expiry and ping-resistant idle logout/takeover/manual return.
- A separate old-to-new local Worker test used the previous JavaScript implementation, saved a started game, restarted with Hono/TypeScript against the same SQLite storage and verified identical room/seat/names/hand/round/scores plus an accepted authenticated action. One-off runner: `/tmp/tichu6-hono-migration.mjs` (baseline c2f0e68). No live room state touched.
- Passed check, 120 tests (82 unit + 38 UI), format check, production frontend build, Worker dry-run bundle (118.90 KiB / 29.67 KiB gzip) and npm audit (0 findings). Version/lockfile and localized v0.8.5 note updated together; maintenance summary is only “버그 수정” / “Bug fixes.” No UI control changes; no new device-specific QA claim.
- Released `39a4368` on main. Worker `3e3deb1d-fb09-410b-9de1-f6fb751997ff` verified at 100% traffic; Pages production `41d14597-2f48-41d5-b2c8-c19e02ac621b`. Production homepage and all five asset SHA-256 hashes match the tested v0.8.5 build. Health v6 and a single authenticated production lounge welcome passed; no live game state was reset or load-tested. Deployment prehooks passed. GitHub Verify including local Worker/idle suites succeeded: https://github.com/donan92/tichu6/actions/runs/45312032944. Pages run 45312032211 succeeded. No pending release work.

## Active goal — bot research and reusable gameplay records

- User requested collaborative cheap-model strategy research, at most 100 games,
  stronger bots, and server-side human gameplay data for later training.
- Current authoritative baseline is v0.8.5, commit aca4f19 on
  refactor/server-modules; clean before this task. Do not use the older deleted
  runtime-boundaries branch as baseline.
- Frozen current strategy in research/bots/baseline.js and recorded experiment
  method/budget in research/bots/README.md. No research games executed yet.
- Full npm test already contains 32 complete rounds (20 engine + 12 bot); reserve
  those within the 100-round ceiling. Research allocation 60, contingency 8.
- Two low-cost gpt-5.6-luna agents are reviewing strategy and experiment design,
  read-only; root owns all game runs and budget. Actual turn simulation will be
  local, not require model calls in production.
- Next: implement paired seeded runner, compare candidates, integrate winner and
  bounded private training records, add notice/export/retention documentation,
  run required checks plus local Worker integration. No release or data
  collection has been enabled, and no checks have been run in this goal yet.

### Bot experiment checkpoint

- Executed 60 research rounds; exact reservations, seeds, actions-valid-through-engine
  results and timing are in research/bots/ledger.json. No full test suite run yet;
  32 test rounds plus 8 contingency slots remain within the total cap of 100.
- Low-cost reviewers completed strategy/experiment review. Tested structure,
  calls and lead-only hybrid on matched deals; selected structure for unseen
  confirmation. Its development +42 point margin became −4.67 on 30 held-out
  rounds (paired SE 10.46). Do not claim score improvement or deploy that policy.
  Baseline remains selected; report.mjs regenerates summary without more games.
- Research files pass ESLint; full project check/test/build still pending.
- experiment_design agent is implementing only new server/training/records.ts
  and tests/training.test.js (pure bounded perspective records, no full games).
  Root still needs consent/notice, accepted-action/repository integration,
  operator-only export, retention, server tests and Worker integration.

### Two-hour simulation authorized and running — supersedes 100-round cap

- User explicitly replaced the 100-game limit with roughly two continuous hours
  of simulation. Historical 60-round ledger remains intact; do not enforce its
  old budget on the new endurance run.
- Started 2026-11-24 11:07:21 UTC (20:07 KST), planned end 13:07:21 UTC (22:07 KST).
- LIVE exec session 83765, OS PID 94773. Command:
  `node research/bots/endurance.mjs 120 > /tmp/tichu6-endurance.log 2>&1`.
  Poll this exact handle/process; do not restart from a stale status file.
- Runner now plays full matches to 1000 points. Ten parameterized policies vs
  frozen baseline, mirrored team assignments, SHA-256 seeded rejection-sampled
  Fisher–Yates decks. First 90 minutes development; final 30 minutes freeze best
  conservative development candidate and evaluate on disjoint holdout seeds.
- Atomic progress: research/bots/endurance/status.json; per-pair replay seeds,
  scores and decision latency: results.jsonl. Completion status is written only
  after loop actually ends. Existing status file prevents accidental duplicate
  launch. First observed checkpoint: 22 matches / 184 rounds, no errors.
- Research scripts pass ESLint. Candidate defaults retain earlier behavior;
  new optional parameters support endurance comparison. No production changes.
- Next: monitor live run while integrating completed training-record helpers;
  then inspect final holdout confidence, preserve baseline unless improvement is
  supported, run project checks and report both result and recording status.

### Training integration checkpoint (local, unreleased)

- Added opt-in footer/hello preference; authenticated trainingConsent updates
  member preferences. Server records accepted human/consented offline-bot actions
  only. Own grand hand restricted to ten cards; public top allowlisted.
- Separate private training-v1 key persists atomically with lounge using multi-key
  put. Archive <=80KiB, <=100 sessions, <=2000 events/session, seven days from
  creation (updates do not extend retention); lifecycle alarms prune idle data.
- Operator-only /training/export disabled absent optional TRAINING_EXPORT_TOKEN
  > =32 chars. Constant-work SHA256 comparison; no public/spectator data exposure.
  > scripts/export-training.mjs and prepare-training.mjs export private files and
  > split human examples by round, not event. docs/TRAINING.md describes bounds.
- Check, full test suite (92 unit + 40 UI), formatting and build passed. Then
  tightened retention to creation time; all eight training tests passed again.
  Use WRANGLER_LOG_PATH=/tmp/tichu6-wrangler.log to avoid home log permissions.
- Live local Worker session 42286 on localhost:18945, inspector19445, persistence
  /tmp/tichu6-training-worker. First sandbox startup failed to bind; escalated
  startup running. NEXT: verify this process, run TEST_API=http://localhost:18945
  npm run test:server, add real recording/export/restart integration and UI flow
  checks; operator secret is NOT configured in production. No deployment yet.
- Two-hour simulation remains live in session83765, pid94773; observed 596 full
  matches /4878 rounds, zero errors at elapsed231s. Do not restart. Completion
  planned 2026-11-24 13:07:21 UTC; poll handle and atomic status for actual end.

### Real training path and UI verification

- Existing real Worker integration passed on 18945: capacity races, spectator
  privacy/authorization, reconnect, alarm-driven bots, exchange and forfeit.
- New scripts/check-training.mjs passed against isolated local Worker on18946
  (session94371, inspector19446, persist/tmp/tichu6-training-export-worker).
  Uses explicitly local-only dummy secret via --var; no production secret.
  Six synthetic clients finished172 accepted decisions;105 retained perspective
  examples exported with outcome and truncated=true. Nonconsenting player absent,
  spectator redaction and anonymous export fields verified, unauth export denied.
- Synthetic export at /tmp/tichu6-synthetic-training-export.json; converter emitted
  105 human-labeled synthetic examples into /tmp/tichu6-synthetic-dataset (all in
  one round/train split, validation/test empty as expected). Not real user data.
- Browser CUA verified local5176 footer expand, opt-in, reload retaining checked,
  opt-out,390px no horizontal overflow. Actual phone browser remains untested.
  UI dev session95213; did not disturb existing5173. Browser task completed.
- Fixed withdrawal when localStorage setItem throws: current-tab override is
  honored by transport. Three focused consent tests passed after this fix.
- Endurance audit by low-cost reviewer found no hidden-hand access or pairing
  error. A/B roles use same deck stream, but variants use independent seed samples.
  Report final margin per MATCH (not per round); compute paired win/tie/loss from
  results.jsonl. Initial60-round LCG experiment is not directly comparable to
  full matches with SHA decks. All current standings remain development-only.
- Next: actual restart/recovery of archive, transport consent regression,
  prepare-training validation/synthetic-export tests, final check/build as needed,
  monitor session83765 until deadline13:07:21UTC without restarting. No deployment.

### Deep learning and literature-based design (user steering)

- User requested actual deep learned weights, overfitting safeguards, then a
  literature-backed detailed design. Added exact devDependency @tensorflow/tfjs
  4.22.0 (registry latest checked); npm audit0. Production is not using it.
- LIVE deep training session46575, research/deep/train.mjs, logs
  /tmp/tichu6-deep-training.log. 62→64→64→32→1 network, REINFORCE,32 sampled
  decisions/round,50% self-play/50% baseline opponent, CPU backend. Checkpoints
  research/deep/run/. Hash change and1920 gradientupdates verified; no strength
  claim. Ends at original13:07:21UTC deadline; last15min latest-model holdout.
- LIVE validation monitor session31738, research/deep/validate.mjs, log
  /tmp/tichu6-deep-validation.log. Validation-only seeds600000000..600000015,
  checkpoints every10min, saves best-validation-model.json. This16-pair set is
  a wiring pilot, not release evidence. Do not confuse latest-model holdout with
  final testing of the validation-selected checkpoint; latter still needs fresh
  reserved seeds after freeze. Both new processes reject/avoid accidental state
  replacement; poll live handles, do not restart because of a stale file.
- User-facing design saved docs/BOT_LEARNING_PLAN.md in Korean. Reviewed DouZero,
  ETH Tichu thesis, Other-Play, Hanabi, ReBeL and statistical evaluation paper via
  official primary sources,20 Exa result items across4workstreams. Recommends
  DMC action-value model with suit-aware observations/history, all-stage actions,
  independent seeds, partner cross-play and fixed release gates. E0 exploratory
  prototype differs from this proposal (no suits/history/call learning etc).
- Corrected per-round outcome winner to use delta instead of cumulative scores.
  Added archive load validation helper from reviewer, wired repository to it;
  missing first10 projection skips record, malformed persisted archives failclosed.
  Previous tests/build precede latest repository/winner changes; recheck needed.
- Actual local Worker restart preserved exact exported synthetic training records.
  Current export Worker session27093 (replaces94371) on18946 samepersist path.
  Added handshake-withdrawal sync regression:10 transport tests passed; archive
  helper10 tests passed on agent. Next validate complete diff, finish running
  E0 jobs, report actual results and propose/implement next gated experiment.

### Literature-plan verification checkpoint

- Added research-only suit-aware exhaustive action oracle and immutable observation
  adapter. Observation retains only public history types, caps 128 events, strips
  card IDs, hides future eight cards and stale exchange evidence. These are E1
  helpers; live E0 training still uses its original policy and has not changed.
- Combined deep-policy/action/observation tests:13 passed. Complete npm test:
  107 unit +42 UI passed; npm run check, format:check and build passed. Excluded
  continuously generated checkpoint/result directories from Prettier, without
  rewriting running models. No deployment or production bot replacement.
- At 11:38UTC endurance had4604 matches/38152 rounds, zero errors. Deep E0 had
  10460 updates; validation checkpoint11:35UTC improved from-300 to+25.3125 mean
  round margin on16 mirrored pairs. This is small reused development validation,
  not final generalization evidence. No final heldout result yet.
- Existing sessions83765,46575,31738 remain running toward13:07:21UTC deadline.
  Do not restart or alter policy mid-run. Finalize results only after actual
  completion, separately test validation-selected model on fresh reserved seeds,
  and preserve baseline unless strength/runtime/privacy gates pass.

### Final evaluation tooling prepared while jobs run

- Re-polled live handles83765/46575/31738; all still running. Previous turn made
  concrete progress with literature plan, E1 helpers and complete checks.
- Added paired-statistics helper with deterministic whole-pair bootstrap;
  two tests verify within-pair dependence, ties and invalid data. Targeted tests
  and ESLint passed. No individual moves counted as independent observations.
- endurance-report.mjs requires successful terminal state and cross-checks every
  pair/outcome against aggregate counts before reporting full-match margins.
- deep/final-evaluate.mjs requires all E0 jobs complete, verifies validation-best
  checkpoint hash, freezes model and source/seed manifest, and refuses overwrite.
  Reserved700000000..700000999 in deep-final-v1 namespace;1000 paired rounds per
  four opponent/mixed-team conditions. Not run yet; both tools' early-run rejection
  verified with no final artifacts created. Deep output is round scoring only.
- Next: finish live jobs at13:07:21UTC, run both final tools once, inspect results,
  then decide whether a candidate merits further independent-seed/full-match and
  runtime validation. Do not claim final-test or production improvement yet.

### Dataset integrity and persistence review

- Fixed persisted-record parser rejecting phoenix single half-point power. Cards
  now validate against engine deck metadata; malformed action IDs are rejected,
  not filtered/truncated into a different action. Event/public revisions and round
  numbers must match; seat lists and outcome winner/delta are checked. Dropped
  archive events mark the remaining session truncated.
- Exported shared decision/outcome parsers for scripts/training-dataset.mjs.
  Offline converter validates before creating output, rejects duplicate sessions,
  records/revisions and missing delta, excludes takeover bots, preserves complete
  round splits and creates new0700 directory/0600 files without overwrite.
- Synthetic105-example Worker export still loads identically after local server
  reload with stricter parser; local18946 readback deep-equal to prior export.
  No production human data used. Three converter tests cover private fields,
  partition integrity, malformed records and filesystem behavior.
- Complete checks passed:113 unit +42 UI tests, check, format:check and build.
  Both experiment handles83765/46575 re-polled live; validation monitor31738 also
  live. At11:45UTC latest validation fell to-19.375 while best checkpoint remained
  +25.3125 on16 pairs; preserve best separately, do not equate latest with best.
  Next remains completion/final evaluation at original13:07:21UTC deadline.

### Local inference compatibility evidence

- Added separate research/deep Worker benchmark without game bindings or external
  credentials. Dry-run bundling only, no deployment:2099KiB raw/411KiB gzip.
- Local workerd session71119 on18947 successfully ran TensorFlow.js CPU inference
  without nodejs_compat. check-worker-benchmark matched Node scores exactly on
  synthetic batches1/16/64/256/512; retained tensors stayed8 (41,220 bytes).
- Amortized local request wall medians:64 rows1.0ms,512 rows7.1ms. Not production
  CPU accounting, total heap, full-action latency or a multi-room capacity proof.
  Fixed initial model used, not a selected model or extra heldout game evaluation.
- Closed only task-owned benchmark Wrangler PIDs41667/41665/41642 after checks;
  keep original training/endurance jobs running. Artifacts remain under
  research/deep/run/worker-benchmark.json and /tmp/tichu6-model-bundle.log.

### Opponent-coverage audit before final evaluation

- Current baseline never declares Large/Small Tichu; calls-* candidates also
  change card selection, so their scores cannot isolate declaration benefits.
  Added those limitations to endurance README/report (running policies unchanged).
- Expanded not-yet-run final evaluator to nine predeclared conditions: neural
  vs baseline/selected/caller; neural1/2 mixed; selected vs baseline/caller;
  selected1/2 mixed. Same fresh1000 pairs per condition. Caller fixed thresholds
  5.5/7, strength unproven; save calls/delta/finish per game to check coverage.
  This supersedes the earlier four-condition note. ESLint/format passed.
- At ~51min,7570 full matches; validation monitor live with4 checkpoints, latest
  +9.375 and best+25.3125 on16 pairs. Still development, not final evidence.

### One-hour verified wait checkpoint

- Live handles83765 and46575 repeatedly polled, still running; no restart or
  policy changes. At~60min endurance8906 matches, errors0. Deep training was
  already34370 updates at previous poll with26 retained tensors, errors0.
- Validation has5 checkpoints; latest+17.1875, best+25.3125. Small reused16-pair
  validation remains exploratory. Next phase transitions: endurance freezes at
  12:37:21UTC; deep training/validation freeze at12:52:21UTC; full deadline
  13:07:21UTC. Final evaluator must wait for successful terminal statuses.

### User steering: model suitability and LLM adoption

- User explicitly requested analysis and application if LLM/model changes help.
  Read primary2026 Hanabi LLM, PokerBench, R3D2, DouZero and current Cloudflare
  limits/pricing. Decision saved docs/LLM_MODEL_DECISION.md: dedicated RL inference
  first; LLM research/strategy critique only, no per-turn external API or LLM
  finetuning. No paid plan, API credential or human-data transfer added.
- Implemented NEW research/dmc policy/runner with cheap reviewers.221 features:
  own/remaining suit counts, public played-card/pass history, last controller,
  pile points, action descriptors, counts/calls/finish/passed;53,249 parameters.
  MSE actual team delta/1000 unclipped, three independent seeds/deck/RNG/optimizers.
  Still play/pass-only, representative legalPlays, no GRU/off-turn bombs and no
  full typed observation boundary. Calls/exchange/collect remain baseline.
- Fixed history normalization before launch. Smoke session2055 completed in
  /tmp/tichu6-dmc-smoke-v1:3 rounds per model, all actual weight hashes changed,
  errors0.8 DMC tests passed including hidden-hand invariance, suit/history,
  gradient direction, checkpoint parity, other-model independence and stable
  per-update tensors. Complete check/test/format passed after changes.
- LIVE DMC session67593, PID72454, started12:26:55UTC, training stop12:52:21UTC
  (original deadline minus15min), plus final validation. Output research/dmc/run/,
  log /tmp/tichu6-dmc-training.log. Early68/68/67 updates, errors0. Do not restart.
  Every25 rounds latest artifacts; every500 validation32 mirrored pairs permodel;
  per-model validationBest includes exact artifact hash. Optimizer/RNG not saved,
  so exact resume unavailable. New model receives less time than E0, not an equal
  compute-budget algorithm comparison.
- Existing83765/46575/31738 remain untouched. After successful terminal status,
  E0 final evaluator covers9 conditions; DMC still needs its own fresh final test
  of all3 frozen validation-best models before any strength/release claim.

### Frozen-candidate transition and DMC final-test gate

- Endurance handle83765 confirmed live after90min. Phase nowholdout; selected
  gentle = structure with structureWeight15. Initial35 holdout pairs/70matches
  recorded, but do not conclude from this partial confirmation. Candidate will
  stay frozen through13:07:21UTC. Original cached policies were not edited.
- Added research/dmc/final-evaluate.mjs (not run). Requires successful terminal
  DMC/E0/endurance; verifies and freezes all3 artifacts, selects primary by
  validationBest.mean (tie lowerseed) before opening new final seeds. StageA:
  1000 paired rounds/model vsbaseline, dmc-final-v1 seeds820000000..820000999.
  Primary gate mean>=10/lower95>0. Onfailure skip StageB, never switch based on
  final scores. Onpass four secondary opponent/mixed-team conditions with a new
  dmc-final-secondary-v1 namespace. Recorded in manifest; actual final script
  source hashes included. Local-only synthetic game testing.
- Root reviewed evaluator, added finite/unique seed validation and explicit
  per-round units. Syntax/ESLint/Prettier pass; early launch guard rejected still
  running prerequisites with no final output directory. Do not run until jobs end.

### DMC runtime probe (no policy change)

- Froze one copied DMC checkpoint into run/runtime-probe-model.json without
  touching training weights. Extracted reusable local benchmark runtime; both
  E0/DMC entries use it. Actual workerd DMC predictions exactly matched Node;
  retained8 tensors/212,996 bytes. Feature count221,53,249 parameters.
- Local amortized request wall medians64 rows3.8ms,512 rows29.7ms. Synthetic only;
  not production CPU accounting/full-action/multi-room guarantees. Dry-run bundle
  2323KiB raw/578KiB gzip. No deployment. Benchmark session83123 closed with143
  after terminating only owned Wrangler PIDs88981/88980/88960.
- Separate10,000 synthetic18-card hand sample, runtime-shapes-v1 SHA/rejection
  shuffle, no games or final-test seeds: representative lead-candidate counts
  median41/p95 88/max114. Not a worst-case completeness bound. Saved in
  research/dmc/run/candidate-counts.json; model probe worker-benchmark.json.

### Anonymous match grouping and completed development checks

- Export schema2 now includes a random match group shared across rounds and
  reconnects; a new lobby-to-match start gets a fresh group. Public snapshots
  exclude it. Existing archived rounds remain readable with null group.
- Dataset converter splits80/10/10 by match group, not round. Legacy schema1/null
  groups are training-only; never use unknown match boundaries for evaluation.
  This prevents within-match leakage, but does not establish player independence.
- Full npm run check, npm test, npm run format:check and npm run build passed
  after grouping changes. Local Worker18946 recording integration passed158
  accepted moves/95 retained synthetic examples, with private export, consent
  exclusion and spectator redaction. No real human data or production deployment.
- DMC training handle67593 exited0, statuscomplete/errors0: seeds101/202/303
  trained5061/5061/5060 rounds; best32-pair validation means -62.65625/-99.53125/
  -80.625. Final primary remains seed101 by predeclared validation selection.
- E0 validation handle31738 exited0, selected checkpoint mean44.375 on16 reused
  validation pairs. E0 training froze74613 rounds and is inholdout; original
  endurance alsoinholdout, both still wait until13:07:21UTC. No strength claim
  based on these development results. Run prepared final evaluators once only
  after successful terminal statuses; do not restart either live job.

### Two-hour run completed; final evaluations launched once

- Original handles83765/46575 exited0. Endurance complete/errors0, elapsed
  7200.544s,17430 matches/144176 rounds/27136503 moves. No restart occurred.
  E0 complete/errors0,74613 gradient updates,9087 frozen-latest holdout pairs.
- Endurance ledger/report consistency checks passed. Frozen gentle holdout:
  2122 mirrored pairs/4244 full matches, win rate79.3355% (pair-bootstrap95%
  78.2045–80.4430%), mean final match margin294.656 (95%285.921–303.742).
  This is against frozen baseline only, not human performance or round margin.
- Launched prepared final tools only after terminal success: E0 session94246,
  PID16110, log /tmp/tichu6-deep-final.log; DMC session61602, PID16111, log
  /tmp/tichu6-dmc-final.log. Both running, no training/weight updates. E0 nine
  configurations1000 pairs each; DMC stageA three seeds1000 pairs each, primary
  seed101 preselected by validation, stageB only if predeclared primary gatepass.
  Do not restart, overwrite output directories or tune using final-test results.

### Final cleanup

- Closed only task-owned local Worker18945/18946 and Vite5176 after passing
  checks. Model benchmark servers were already closed. User's other servers
  were not targeted. Research artifacts and local synthetic test records remain.
- Final model/strategy decision and exact comparison intervals are in
  research/RESULTS.md. No further training, merge or deployment performed.

## Special-card confirmation, wished-bomb priority and spectator hands — release preparation

- User replaced the earlier automatic-bomb request: no new automatic submission. On the current player's turn, UI announces a required beating bomb containing the wish. Engine rejects out-of-turn interruptions while that legal response exists; missing/weaker wished bombs do not reserve priority. Rejection preserves state, and fulfillment clears the restriction. Existing turn/trick timeout behavior remains.
- Mahjong wish now uses a three-column button modal; Dog/Mahjong/Dragon play and Dragon recipient/collection require explicit confirmation. Cancel/Escape preserve choices, focus returns, and revision/phase/turn/selection changes invalidate pending confirmation.
- User explicitly changed spectator policy: authenticated room spectators receive six dealt hands through `spectatorHands`; grand shows only the first ten. Player snapshots do not contain opponents' hands. Exchange receipts/choices, credentials and identities remain private, and spectator actions remain forbidden. Updated AGENTS/README accordingly.
- Local real Worker18949 passed capacity, seat races, spectator hand exposure/player isolation, authorization, reconnect, bots, exchange and forfeit checks. Browser375x667 verified wish grid fits without overflow, selection closes, confirmation opens and cancellation restores focus. Actual iPhone/Samsung hardware not tested.
- No merge, version bump or deployment in this task. Preserve unrelated research/strategy changes and concurrent status entries. Final `npm run check`, all 211 tests (154 unit + 57 UI), `npm run format:check`, and `npm run build` passed.

- Scoped release prepared on current main, excluding unrelated research commits and untracked strategy work. Version 0.8.12 with Korean/English release notes.

## v0.8.12 release verified — 2026-11-25

- Scoped main commit `b4b4637` releases special-card confirmation, wished-bomb priority and spectator dealt hands. Unrelated research work remains on its original branch/worktree.
- Release checks passed: check, 201 tests (144 unit + 57 UI), format, build and isolated Worker18950 integration. CI45585046484 succeeded including Worker/idle/flow checks. Pages45585045657 succeeded.
- Worker `e70a926b-1c57-4a1b-b741-3bdab26ff471` is at100%; health returnedok/version6. Production HTML/JS/CSS exactly match the v0.8.12 local build; production lounge welcome passed. No storage migration/reset. Temporary local Worker stopped. Actual iPhone/Samsung hardware remains unverified.

## Play-first special-card selection — local follow-up

- Implemented on `fix/play-first-special-choice` in `/tmp/tichu-special-release` from the deployed v0.8.12 baseline; original research workspace is preserved.
- Removed pre-play Dog/Mahjong selectors and the separate Dragon recipient selector. Play opens a button-choice confirmation for Dog/Mahjong; Give trick opens opponent choice for Dragon. No default is silently submitted: choose a button then confirm, or cancel without submitting. Dragon play retains its confirmation; recipient choice occurs when awarding its won trick.
- Modal choice and submission now occur in one dialog; no intermediate dragonTarget request. Selection/revision/phase/turn changes dismiss stale pending actions. Existing game clocks and server rules are unchanged.
- Required check, all201 tests (144 unit/57 UI), format and build passed. Tests cover all three choice flows, no pre-action controls, disabled confirmation before choosing, cancellation/focus restoration, repeated opening and stale revision dismissal. Real phone visual verification not performed for this follow-up. Not deployed.

## v0.8.13 deployment verified — 2026-11-25

- Main `f756ab9` includes play-first special choices (`8d53742`) and localized release notes. Check, 201 tests, formatting and build passed; CI45596595168 succeeded including local Worker, idle and flow integration.
- Pages45596594227 succeeded. Production HTML, JavaScript and CSS match the local v0.8.13 build byte-for-byte. Existing Worker remains at100% version `e70a926b-1c57-4a1b-b741-3bdab26ff471`, healthok/version6; no backend change or redeploy required.
- Earlier not-deployed note for this follow-up is superseded. Original research workspace remains untouched. Real iPhone/Samsung verification remains pending.

## Turn feedback, timing, privacy and responsive cards — local implementation

- Branch `feat/turn-feedback-and-timing` in `/tmp/tichu-special-release`, based on released v0.8.13. Original research worktree untouched. No version bump, merge or deployment yet.
- User reversed spectator visibility: removed spectatorHands from server snapshots/types/UI; players and spectators receive only their authorized hand/public board. Exchange details and credentials remain private. AGENTS/README and real Worker tests reflect the reversal.
- Added five-second declaration dialog, persisted two-minute ordinary-turn allowance on Small Tichu, progress/last-five-second red warning, one server-authorized +30s request during final10s, and a persisted Dog-selection stage with its own30s. Dragon collection now allows30s. No paid services or schema reset.
- Finished Dog/Dragon recipients excluded. Dog may target either finished partner only if both finished, then next active seat leads. If every opponent finished, Dragon trick enters a separate team-owned card pool and scores directly for that team; it cannot be transferred with the last player's captured cards. Older saves without that pool remain compatible.
- Moved pass to hand heading on own turn; confirms a pass when legal plays exist. Play confirms combination/count. Enlarged board1.3x and replaced desktop centered horizontal hand flex with responsive grid; played cards wrap. Removed340px body minimum.
- Browser checked18 cards at320/375/768/1024/1440px: document width equals viewport, every card is inside horizontal bounds. Verified pass confirmation/cancel/focus restoration at375px. Screenshot `/tmp/tichu-ux-mobile.png`. Actual iPhone/Samsung hardware not tested.
- Check, unit/UI tests, format and build passed; final totals:149 unit +59 UI =208 passing tests. Local Worker flow also passed early-extension rejection and duplicate-request single-use enforcement. Local flow verifies30s Dragon and reconnect behavior; lounge suite verifies spectator privacy/capacity. Never report this as deployed until both frontend and Worker are released.

## Manual teams and declaration confirmation — local follow-up

- Implemented in `/tmp/tichu-special-release` on `feat/turn-feedback-and-timing`; not merged or deployed. Original research workspace remains untouched.
- Host selects random or manual teams. Manual starts all six participant slots in waiting; occupied seats reject competing arrivals, waiting counts toward six-player capacity, spectators are separate. Six online seated players trigger a persisted ten-second automatic start; returning to waiting cancels it. Start shuffles identities only within selected teams. Stale seat mappings are cleared before member-slot reuse.
- Small/Large Tichu now require confirmation. Opening confirmation adds ten seconds to an existing running clock once per player per round; cancel does not declare. Confirmed Small Tichu grants at least two minutes for the current ordinary timed turn. Large Tichu preparation has no running deadline, unchanged.
- Supersedes the earlier Dragon auto-team-pool decision: if every opponent finished, the winner explicitly chooses a finished opponent to receive the trick. Removed the unpublished team-owned pool implementation.
- Required check, 214 tests (152 unit +62 UI), formatting and build passed. Real local Worker check (`TEST_API=http://localhost:18952 node scripts/check-lobby.mjs`) passed seventh-player rejection, manual waiting/seat assignment, countdown cancellation, automatic start, within-team shuffle and identity pairing. Previous local flow/lounge checks cover the earlier timing/privacy batch.
- Browser fixture at375px confirms manual lobby fits without horizontal overflow; fixed participant counter wrapping. Temporary fixture removed. Actual iPhone/Samsung hardware remains unverified. Next release requires version/locale release notes and both Pages and Worker deployment verification; no deployment claimed.

## v0.8.14 deployment verified — 2026-11-25

- Main `c0f65ba` releases the turn-feedback/privacy batch `662de08` and manual teams/declaration confirmation `1d8e0f4`, with bilingual release notes. No unrelated research changes included.
- Required check,214 tests,format,build and local Worker flow passed. CI45630069309 succeeded including real Worker capacity/auth/idle/flow checks. Pages45630068204 succeeded; Cloudflare Pages production deployment `0fe28aa9-b670-4b4a-b624-2c73264ea102` points to this commit.
- Worker `9f4985b1-a55a-4696-b528-5991e02ca880` is deployed at100%; health returnedok/version6. Production Pages HTML/JS/CSS match the v0.8.14 local build byte-for-byte. One production lounge welcome succeeded and its socket was closed. No live-game mutation, storage reset or migration required.
- Supersedes the earlier not-deployed notes for this batch. Actual iPhone/Samsung device verification remains pending.

## v0.8.15 lobby start compatibility hotfix

- User reported five empty seats when alone. Bots are filled on explicit random-mode start, not on room entry; manual mode still requires six seated humans per the approved rule.
- Observed an existing browser lobby missing teamMode/isHost fields: its coordinator had no start button. Reload restored a separate saved practice game, so the report's exact original transport cause is not proven. Added a narrow fallback to authenticated snapshot leader only when isHost is absent; explicit false and spectator remain denied. Server start authorization is unchanged.
- Start button now explicitly says it fills empty seats with bots. Regression test covers missing field, emitted start action, and explicit non-host denial. Check,215 tests (152 unit +63 UI),format and build passed. Frontend-only release; Worker remains v0.8.14 implementation.

## v0.8.16 preparation deadline and responsive board

- User requested one three-minute budget covering initial ten cards, remaining eight and exchange. Added persisted round preparation clock shared by grand/exchange, unchanged on phase transition/reconnect. Old saves initialize a three-minute grace on their next clock sync. Preparation confirmation cannot extend this total cap; ordinary-play confirmation still adds10s.
- At expiry, pending Large declarations default to no call and bots complete pending exchanges, including connected humans. Server resolves all pending preparation decisions in one alarm, persists before broadcast; practice also uses the shared due-action logic. UI shows remaining preparation time/progress. No new declaration is automatically made.
- Increased mobile center minimum104→125px (short screens78→94px), scaling with viewport width; desktop board390→minimum468px and up to600px on wide displays. Browser375px measured center125.25px;1440px measured table547.2px. Neither document overflowed horizontally. Actual phone hardware not tested.
- User explicitly retained happy/garden/057 after public directory showed one player and one spectator; did not delete or mutate it. Latest public state at inspection was exchange round1.
- Check,217 tests (154 unit +63 UI),format and build passed. Real Worker flow passed new shared preparation timeout plus existing reconnect/turn/Dragon checks. Version0.8.16 with bilingual release note. Deployment verification pending.

## v0.8.16 release verification and v0.8.17 follow-up

- v0.8.16 commit7c9c1aa deployed: Worker7137b213-5e9b-4782-96d9-686f98671f18 at100%, Pages e3b4e85a-1c64-4e02-b5e8-027663cf426b; production HTML/JS/CSS matched local build. CI45632351950 passed. User then clarified that played cards should grow, not the board itself.
- v0.8.17 restores prior board dimensions and sizes played cards to available center width/height and combination length. Mobile minimum53px cards, desktop up to120px subject to fit; long combinations wrap without negative margins. Hand card sizes unchanged. Browser375px/18cards had no clipping or horizontal overflow;1440px single card117.8×168.3 and18cards fit center vertically. Mobile manual-lobby controls also fit375px. Temporary fixtures removed; no actual device verification.
- Manual team host can add/remove bots, bounded by six total human/bot membership slots. Waiting humans count toward this limit. New humans replace bots in displayed-seat order, enter waiting, and cancel countdown until seated; room list keeps entry enabled while bots can be replaced. Bot membership survives lobby alarms; bots are removed when switching modes. Six occupied seats with online humans and bots start after10s and preserve chosen teams, shuffling seats within teams. UI explicitly explains teams fixed/seats random.
- Check,218 tests (155 unit +63 UI),format,build passed. Real Worker18954 check-lobby passed adding/removing five bots, sequential human replacement, full human capacity rejection, waiting/seat claims/countdown cancellation/automatic start/team identity pairing. No production rooms deleted; user retained happy/garden/057. Release deployment verification pending.

## v0.8.18 confirmation stability, readable indices and deployment skew

- User identified disappearing PASS confirmation. PassAction watched a getter returning a new array on every game snapshot; unchanged broadcasts therefore closed the dialog. GameControls also watched object identity for top. Replaced with multi-source semantic-value watchers. Harmless snapshots/revisions/pending changes preserve dialogs and choices; real phase/turn/top/hand/wish changes invalidate them. Confirm clicks now keep dialogs pending until the resulting state changes; errors allow retry rather than losing selection. Regression tests cover equivalent cloned broadcasts, pending changes, pass acceptance/turn change and all three special choice flows.
- Played-card rank/suit now scale with card inline container size. Desktop117.8px card measured26.6px rank/18.5px suit; mobile53px card measured13px/10px. Browser preview confirmed visible K and suit; no phone hardware claim. Temporary fixtures removed.
- v0.8.17 CI45634240422 and Pages45634239553 succeeded; live assets matched build. However real production setBot returned invalidAction despite current deployed Worker. Cloudflare changed DO default code update strategy to deferred300s (official docs: https://developers.cloudflare.com/durable-objects/deployments/durable-objects-code-updates/). Applied existing version0daaac64-c1b6-43f2-81fa-19f96801f365 with explicit immediate strategy; production test room then successfully added and removed a bot. Test room left/cleaned; no existing player room changed. Record immediate strategy in wrangler config to avoid frontend/backend skew on future releases.
- Check,218 tests,format and build passed. Version0.8.18 with bilingual patch note; deployment verification pending.

## v0.8.18 deployment verified

- Mainbf8b47e deployed; CI45636111714 and Pages45636110454 succeeded. Cloudflare Pagesfa273f59-d78f-4bf4-b605-ae8e7161bfea serves assets byte-identical to localv0.8.18 build.
- Workerf109ff69-c7e0-491d-bb93-00f69bab28f8 deployed at100% with immediate strategy; healthok/version6. Production bot addition/removal was verified after forcing the preceding identical action implementation to update immediately; test room left afterwards. No live room reset or deletion.
- Supersedes pending deployment note above. Temporary local font-preview server stopped. Real iPhone/Samsung confirmation behavior remains a device QA limitation; cloned-snapshot regressions pass in component tests.

## v0.8.19 active player contrast

- Current-turn player keeps orange border and gains off-white background/dark-blue name, readable secondary text and dark own-player badge. Team badge colors remain unchanged; existing active-turn condition controls highlighting.
- Check,218 tests,format and build passed. Browser preview verified computed active colors and visible contrast; viewport override did not apply (observed1280px), so no narrow-device verification claim. Temporary fixture removed. Frontend-only release; Worker implementation unchanged. Deployment pending.

## v0.8.20 immediate bomb submission

- User requested bombs bypass confirmation. GameControls now submits an already-classified legal bomb directly from Play; normal combinations and special-card choices retain confirmation. Existing strength/turn/wish validation remains server-authoritative.
- Added four UI regressions covering rank bombs and straight-flush bombs on own/other turns, exact single submission and no dialog. Check,222 tests (155 unit +67 UI),format and build passed. Frontend-only; no Worker code change.
- Priorv0.8.19 live HTML/JS/CSS matched its local build. Current deployment verification pending.

## v0.8.21 Phoenix combination position

- Played-table cards now sort Phoenix using the engine-accepted phoenixRank, placing it next to the represented rank rather than always at the far right. Hand sorting and card identity/rank remain untouched; singles or metadata-free legacy combinations retain ordinary ordering.
- Four regression cases cover interior straight position, explicitly selected full-house role, pair sequence and pair, including input/card immutability. Check,226 tests (155 unit +71 UI),format and build passed. Frontend-only release; backend unchanged. Includes preceding immediate-bomb/current-player contrast releases. Deployment verification pending.

## v0.8.22 hand ordering and dark-mode turn visibility

- HandCards uses vue-draggable-plus 0.6.1 for mouse dragging and touch long-press reordering, with upper-right reset and Alt+Left/Right keyboard support. Manual order survives equivalent snapshots, prunes played cards, appends new cards and resets each round; selection and authoritative hand data are unchanged. Manual order is local to the mounted game view, not persisted across reloads.
- Current-turn player retains orange outline and gains an explicit localized label. Dark-mode media styling uses warm light amber with dark navy text rather than white inversion. Actual iPhone/Samsung dark-mode behavior remains unverified.
- Added regression coverage for reorder/reset, snapshot reconciliation, round reset, keyboard movement and accidental click suppression after dragging. Browser drag and reset verified; reset button disabled after restoring automatic order. Final checks and frontend deployment pending. Backend unchanged.
- Final check,228 tests (155 unit +73 UI),format and production build passed. No protocol/backend change, so existing Worker remains in place. Desktop browser verified drag without selecting cards and reset to automatic order; phone hardware remains a QA limitation.

## v0.8.22 deployment verified

- Main7a5cfb9 deployed. Pages45640736374 and Verify45640738743 succeeded, including local Worker integration, idle and flow checks. Live Pages HTML/JS/CSS matched the local0.8.22 build byte-for-byte; existing Worker health returned ok/protocol6. Frontend-only release; Worker version remains f109ff69-c7e0-491d-bb93-00f69bab28f8 from0.8.18.
- Preceding0.8.21 Verify45638874626 and Pages45638874179 also succeeded;0.8.22 includes Phoenix role ordering and direct bomb submission. Local preview stopped and temporary browser tab closed. No production room state modified for this release.

## Dragon recipient feedback (implemented, not deployed)

- Accepted Dragon collection records a public round/trick/recipient marker, explicitly included in server snapshots. GameView highlights the recipient name for five seconds, once per new marker; initial/reconnect snapshots do not replay old transfers. Equivalent broadcasts do not restart the timer. New rounds/unmount clear it. Reduced-motion preference uses static emphasis, with bilingual received-Dragon text.
- Check,230 tests (155 unit +75 UI),format and build passed. Real local Worker test:flow passed. Regression tests cover final-trick Dragon donation, recipient identity, repeated snapshots, expiry, subsequent donations and initial historical state. Actual mobile animation not visually verified. No version bump or production deployment in this change; next release requires both Worker and Pages because the event marker is server-authoritative.

## v0.8.23 release preparation

- Includes confirmed Dragon recipient feedback plus score-button dialog showing each completed round's team deltas and cumulative totals. Engine persists scoreHistory on round completion; public snapshots explicitly allow it. Existing rooms without earlier records show a missing-history notice instead of fabricated scores. Records survive subsequent rounds and normal durable/practice persistence.
- Score dialog supports close button, Escape, backdrop and trigger focus restoration; live updates preserve the open dialog. Responsive three-column table uses viewport-bounded modal and vertical scrolling. No actual phone visual verification.
- Check,231 tests (155 unit +76 UI),format and build passed. Real local Worker test:flow passed. Engine tests verify final round score and next-round retention; UI tests cover signed scores, live update, repeated opening, Escape/close and focus. Both server and frontend deployment pending.

## v0.8.23 verified; v0.8.24 mobile drag follow-up

- v0.8.23 Worker2d2f7696-95b4-4c8f-8f67-1b2a12a52933 deployed at100%; health ok/protocol6. Pages45642743272 succeeded and live HTML/JS/CSS matched the local build. Verify45642744625 exposed an existing random idle-seat test assumption (bot may already have led one card);9ed2977 corrected that assumption while preserving exact restored-hand comparison. Verify45643175298 passed including Worker, idle and flow integration checks.
- v0.8.24 disables native selection/callouts/image dragging on hand cards and descendants, cancels selectstart/contextmenu, replaces the long-press title tooltip with accessible description and uses Sortable fallback dragging. No global touchmove prevention or page-wide selection restriction. Normal taps and post-drag click suppression retained.
- Check,232 tests (155 unit +77 UI),format and build passed; new event regression verifies native menu/selection cancellation and ordinary tap selection. Real iPhone Safari/Samsung magnifier behavior remains unverified on hardware. Frontend-only follow-up; server remains v0.8.23 implementation. Deployment verification pending.

## v0.8.24 deployment verified

- Main54a3226 deployed. Pages45643749191 and Verify45643749435 succeeded, including local Worker, idle and full-flow integrations. Production HTML/JS/CSS matched local0.8.24 build. Backend remains verified2d2f7696-95b4-4c8f-8f67-1b2a12a52933 (v0.8.23 score history and Dragon transfer marker).
- Supersedes pending release notes above. No production room reset or deletion. Actual mobile long-press magnifier behavior still requires iPhone/Samsung hardware confirmation.

## Diamond ink distinction (not deployed)

- Changed diamond rank/suit ink from burnt orange #ba5114 to brighter golden orange #c18108, including the base stylesheet fallback. Heart ink and portrait artwork remain unchanged. Shared card styling applies to hands and played cards at every viewport size.
- Check,232 tests (155 unit +77 UI),format check and production build passed. No version bump or deployment; actual phone color appearance not verified.

## v0.8.29 diamond color release

- Rebased the approved golden-orange diamond ink onto latest main v0.8.28, preserving audio features. Version/locale release notes updated. Check,247 tests (155 unit +92 UI),format check and build passed. Frontend-only; Worker implementation unchanged. Deployment verification pending.

## v0.8.29 deployment verified

- Main9865290 deployed. Pages45767176849 and Verify45767177068 succeeded, including local Worker, idle and game-flow integration checks. Production HTML/JS/CSS match the local v0.8.29 build byte-for-byte; health ok/protocol6. This frontend-only release keeps the existing Worker implementation. Approved golden-orange diamond ink is live; actual phone hardware appearance remains unverified.

## Unique nicknames and single active room (not deployed)

- Server checks nickname uniqueness case-insensitively across connected identities and persisted human room members, excluding the same authenticated identity. Applies before hello replacement, create or join mutation, within the existing Durable Object gate. Offline members reserve their names while their membership exists; bots do not reserve user nicknames.
- Active game membership now blocks joining or watching another room, creating a room and plain leave. Explicit forfeit remains the exit path. Hello restores authoritative membership even with missing/foreign room hints, preferring active games; same-token reconnect remains supported. Waiting-room moves still remove the previous waiting membership.
- Added admission-race, rename/create atomicity, offline name reservation, reconnect and forfeit-before-switch regressions. Updated fixtures to distinct names and added real WebSocket nickname/other-room-watch rejection checks. Check,251 tests (159 unit +92 UI),format and build passed. Fresh local Worker integration passed including 30/31 identities, 5/6 room race, privacy, bots, reconnect and forfeit. One earlier run was interrupted by development server reload; final unchanged-code run passed. Local Worker stopped. No version bump, commit or production deployment yet; both Worker and frontend need release together for localized errors.
- Identity is the existing browser token, not a verified account/person: a separate browser/profile with a different token and nickname cannot be identified as the same human by this change.

## v0.8.30 release preparation

- Includes server-enforced unique nicknames and single active room, automatic membership recovery, localized errors and release notes. Check,251 tests,format and build passed again with release metadata; prior fresh local Worker integration passed for this implementation. Worker/Pages deployment verification pending.

## v0.8.30 deployment verified

- Main698c1b8 deployed. Pages45777613746 and Verify45777614556 succeeded, including local Worker, idle and full game-flow integrations. Production HTML/JS/CSS matched the local v0.8.30 build byte-for-byte.
- Worker57948b7b-94fd-45c1-a4df-358ea25aaf4e is deployed at100% (deployment f0f03699-2927-4b1a-b62e-c0c7bb4f61b1); health ok/protocol6. Existing immediate Durable Object update strategy retained. No production room reset or load testing. Supersedes pending implementation/deployment notes above.

## Bot pass and Dragon timing (not deployed)

- Bot pass waits until five seconds after the current turn begins. A persisted deadlineStartedAt anchors thinking time independently of human deadline extensions and repeated broadcasts. Existing ordinary-play pacing remains unchanged.
- Bot/idle takeover now handles trick collection directly after five seconds, including choosing a valid Dragon recipient, instead of waiting for the human thirty-second selection deadline. Human Dragon selection retains thirty seconds. Shared delay helper also applies to local practice.
- Check,253 tests (161 unit +92 UI),format and build passed. Regressions verify no pass/Dragon collection before five seconds, collection at five seconds, and pass timing unaffected by deadline extension. Real local Worker test:flow passed (preparation, disconnect/reconnect, ordinary timeout and human Dragon selection). No version bump or production deployment.

## Cancel Dog selection before playing another card (not deployed)

- Root cause: modal cancel only cleared UI while authoritative dogPending continued to lock every non-Dog play. Added authenticated cancelDog action and wired dialog cancel/Escape/backdrop through it. Cancelling restores the original turn clock, allowing Mahjong wish selection or another legal play.
- Preserve the first Dog-selection expiry across cancellation/reopening to prevent repeated thirty-second grants. New turns clear saved Dog clock metadata; server-owned timing is never accepted from request fields. Earlier bot timing work remains included and uncommitted.
- Check,255 tests (162 unit +93 UI),format and build passed. UI regression covers Dog modal cancel then Mahjong wish dialog; engine covers unauthorized cancellation, original clock restoration, no repeated extension and Mahjong submission with Dog retained. Real local Worker test:flow passed including new cancelDog wire action followed by Mahjong wish. No version bump or deployment; next release must deploy Worker and Pages together.

## v0.8.31 release preparation

- Packages and bilingual release note updated for Dog cancellation and five-second bot pass/Dragon handling. Check,255 tests,format and production build passed with release metadata. Local Worker flow integration previously passed for this implementation including cancelDog then Mahjong. Worker and Pages deployment verification pending.

## v0.8.31 deployment verified

- Maine47fca9 deployed. Pages45779988512 and Verify45779989286 succeeded including local Worker, idle and flow integration. Production HTML/JS/CSS matched local v0.8.31 byte-for-byte. Worker315f65c4-1816-48b1-9a9b-5f8988d352d8 is at100%; health ok/protocol6. No room reset or production load tests.
- During deployment the user asked about fifth/sixth scoring. Verified current finishRound: fifth finisher keeps captures for own team; sixth player's captures go to first finisher, remaining hand points to sixth player's opposing team (triple victory separate). This differs from the user's described fifth-to-first/sixth-to-opponent rule. No scoring change authorized or included; reported discrepancy for clarification.

## Revised fifth/sixth scoring (not deployed)

- User explicitly changed ordinary round scoring: fifth finisher's captured points go to the first finisher's team; sixth player's captured points and remaining hand go to the sixth player's opposing team. First through fourth retain captures for their team. Triple victory and declaration scoring remain unchanged. Captured piles preserve ownership; allocation happens in the team delta calculation, then cumulative score/history.
- Added all648 non-triple finish-order permutations, including negative Phoenix captures, and checked allocation, total conservation, scores and history. Existing scoring/Dragon/triple/call regressions pass. Shared engine applies to server and practice. Historical completed round scores are not recalculated. README updated.
- Check,256 tests,format and build passed before audio follow-up; real local Worker test:flow passed, including reconnect/timers and Dog cancellation. No version bump or deployment.

## Audio return suspend race (not deployed)

- Found a reproducible race: a trusted foreground tap could accept a still-running context while its background suspend was pending, then the late suspend silenced it. Track the pending context; a trusted tap replaces it and detaches stale callbacks. Bound automatic waiting for background suspension to1.5s instead of hanging forever; next trusted tap can recover a stalled context. Preserve saved music/effects/volume choices.
- Added pending-suspend/tap/late-completion and never-resolving-suspend tests. Combined check,258 tests (163 unit +95 UI),format and build passed. Physical iPhone/Samsung verification remains unavailable. Asked whether report involves foreground return or complete browser restart; no response yet. Exact device cause is not established. No production deployment.

## v0.8.32 release preparation

- User confirmed audio issue occurs when returning from another app/tab to the existing game. Release includes revised fifth/sixth scoring and audio suspend-race recovery. Existing finished round scores are not rewritten. Physical phone recovery remains unverified.
- Version and bilingual release note updated. Check,258 tests,format and build passed again. Local Worker flow previously passed for the scoring implementation. Worker/Pages deployment verification pending.

## v0.8.32 deployment verified

- Main4444b66 deployed; Verify45781657286 succeeded including local Worker, idle and flow checks. Pages run45781656884 succeeded (its GitHub metadata references preceding docs commit); importantly live production HTML/JS/CSS matched the actual local v0.8.32 build byte-for-byte, independently confirming deployed frontend content.
- Worker6587f7b6-8c1f-4d65-a643-7afc7deaa276 is at100%; health ok/protocol6. New round completions use the revised fifth/sixth scoring; historical completed records remain unchanged. No production room reset or load tests. Audio return race fixes are live; physical iPhone/Samsung return behavior remains unverified.

## Collapsible scoring guide (not deployed)

- Added ScoringGuide after trick history at the very bottom of GameView, collapsed by default using native details/summary like the combination guide. Covers card values/200 total, ordinary rank transfers and Dragon ownership, triple victory, personal Small/Large declarations and match-end/tie rules.
- All content uses semantic scoringGuide keys in both Korean/English packs; no inline translated strings. Scoped wrapping and single-column lists keep long text readable. Isolated HTML rendering of the component structure/styles/English locale inspected at320px content width (headless Chrome's minimum viewport required explicit preview body width); not a real phone test.
- Check,258 tests,format and build passed. No engine/server change, version bump or production deployment.

## v0.8.33 release preparation

- Version and bilingual note updated for the bottom-of-game scoring guide. Check,258 tests,format and build passed again. Frontend-only; existing v0.8.32 Worker implementation retained. Deployment verification pending.

## v0.8.33 deployment verified

- Mainaa7b572 deployed. Pages45784914592 and Verify45784914312 succeeded, including local Worker, idle and flow integration. Production HTML/JS/CSS match the local v0.8.33 build byte-for-byte. Scoring guide is live at the bottom of gameplay in both locales.
- Frontend-only release; server remains v0.8.32 implementation (Worker6587f7b6-8c1f-4d65-a643-7afc7deaa276); production health ok/protocol6. No production room changes.

## Unified guide panels and Small Tichu action (not deployed)

- Added shared game-guides.css treatment to combinations, rules, current/match trick history and scoring disclosures: same border/background/radius,16px heading,56px minimum row,spacing,chevron and keyboard focus styling. Removed last-log summary preview so collapsed history matches other panels.
- Small Tichu uses a full-width52px green action matching Play dimensions; positioned below primary action. Both exchange/play controls hide it after first play or any existing declaration; spectators have no action. Temporary request locks still disable rather than flicker the eligible action away.
- Check,259 tests (163 unit +96 UI),format and build passed. Added eligibility regression covering first play,both declaration values,exchange and spectator. Isolated shared-CSS Korean previews inspected at390px and1000px content widths; not full live-game or physical phone validation. No version bump or deployment.

## v0.8.34 release preparation

- Updated version and bilingual release note for unified game disclosures and prominent eligible-only Small Tichu action. Check,259 tests,format and build passed again. Frontend-only; existing Worker implementation retained. Deployment verification pending.

## v0.8.34 deployment verified

- Mainc91b8e4 deployed. Pages45787399989 and Verify45787401623 succeeded including local Worker, idle and game-flow checks. Live production HTML/JS/CSS matched local v0.8.34 byte-for-byte. Unified disclosure panels and eligible-only green Small Tichu button are live.
- Frontend-only; existing Worker v0.8.32 implementation retained and health ok/protocol6. No production room state changes. Physical mobile interaction remains unverified; isolated mobile/desktop style previews and eligibility regression passed.

## Cross-screen UI consistency audit (not deployed)

- Reproduced home/hall/room guide mismatch: prior shared styles were scoped to .game and layered over old component/global rules. Added GuidePanel.vue with its own scoped disclosure layout and used it for combinations,rules,history and scoring; removed obsolete .rules/.activity/.combination-guide CSS. Native details/summary retained.
- Matched home entry/practice actions at48px and equal responsive widths; grouped footer version/caption. Added16px adjacent lounge panel gap and24px room subsection spacing. Gameplay Small Tichu styling retained. No game rules/protocol changes.
- Actual local-app screenshots inspected for home,language/sound dialogs,practice game and fixture-driven hall/manual room at390px, plus320px English home and1280px home/game. Guide headings all56px and home buttons both320×48px at390px viewport; checked no horizontal overflow. Native Space toggle/repeated click and language-dialog close/focus restoration verified. Full live multiplayer/all modals/device-specific accessibility not claimed.
- Check,260 tests (163 unit +97 UI),format and build passed. Added shared-guide regression for structure and open-state/node preservation across language changes. Evidence/report at /tmp/tichu-ui-style-audit.md and /tmp/audit-*.png. No version bump or deployment.

## v0.8.35 release preparation

- Version and bilingual note updated for shared GuidePanel across routes, home action/footer layout and lounge/room spacing. Check,260 tests,format and build passed again. Frontend-only; existing Worker implementation retained. Deployment verification pending.

## v0.8.35 deployment verified

- Maind0420f9 deployed. Pages45790272023 and Verify45790272823 succeeded, including local Worker, idle and game-flow integration. Live production HTML/JS/CSS matched local v0.8.35 byte-for-byte. Shared cross-screen guide panels and entry/spacing fixes are live.
- Frontend-only; existing v0.8.32 Worker implementation retained; production health ok/protocol6. No production room changes. Prior local actual-app screenshots cover320/390/1280px; physical phone validation remains outstanding.

## iPhone silent output after return (not deployed)

- User confirmed both music/effects silent on iPhone after app/tab return; toggling settings restores them. Previous recovery trusted running state and could retain a silent context. Exact device root cause remains unconfirmed.
- Mark interruption/background transitions and rebuild output once on next trusted gesture even if automatic resume reports running. Normal subsequent taps reuse context; automatic recovery reapplies saved gain settings. Always expose explicit Resume sound for supported browsers and force context reconstruction without changing preferences.
- Added regression for successful-looking automatic resume followed by one-time gesture recreation and both music/effects start, repeated taps avoiding more recreations, and explicit restart preserving disabled preferences. Updated modal test to require retry even when needsResume is false.
- Check,262 tests (163 unit +99 UI),format and build passed. No physical iPhone listening test and no production deployment/version bump. Server unchanged.

## v0.8.36 release preparation

- Version and bilingual release note updated for one-time foreground gesture output rebuild and always-available Resume sound. Check,262 tests,format and build passed again. Frontend-only; existing Worker retained. Production deployment verification pending; physical iPhone listening still required.

## v0.8.36 deployment verified

- Main519c5da deployed. Pages45799759477 and Verify45799760274 succeeded including Worker, idle and game-flow integration. Live HTML/JS/CSS match local v0.8.36 byte-for-byte. Audio interruption recovery and always-available Resume sound are live.
- Frontend-only; existing v0.8.32 Worker implementation retained; health ok/protocol6. No production room changes. Device listening remains unverified: user should confirm iPhone app/tab return and first-tap recovery, with explicit sound-settings restart available.
