# Native-regret verification: signed-zero graph continuation

November 27, 2026. This narrowly bounded repair follows the single registered
`ec43295` producer and its failed independent audit. It does not change the source
sample, policy, game rules, search, native actions, outcome definition or decision
criterion. Register and independently review the new verifier before execution.

## Failure and evidence preserved

The producer completed its fixed 256 rounds and 178 selected searches. The original
audit completed 256 stored-source replays and entered `stored-graphs`, then failed
after approximately 40 seconds. The error compares JSON-stored `0` with `-0` from
the B-team expression `-1 * (V(root) - V(native child))` when the two values tie.
Both represent the same zero regret, but strict assertion uses signed-zero identity.

Keep the original producer, original audit code/tests/reviews and original
`full-audit/failure.json` byte-identical. The failure remains a failure; do not
replace it with PASS. Its counters record 256 attempts/executions/completions and
phase `stored-graphs`. Per-source audit result arrays existed in memory but were
not persisted. The original auditor must record a hash-bound source-phase
attestation stating the executed code, command, producer manifest/completion and
failure hashes, the checks before the phase transition, and this retention limit.
That is evidence of the earlier execution, not a new source verification.

## One graph-only continuation

Use a new separately reviewed helper and fresh output directory. It may import
the original unchanged stored-graph and independent graph-verification functions,
but may not call the original whole-audit function, source collector, source
replayer, `act`, `newGame` or `startRound`. No new deal, source round, source replay,
search rollout, learned-model inference or optimizer update is allowed.

Verify original failure/attestation bindings and all producer code/review/artifact
hashes before and after. Read the same sealed public selections, their public
ledgers/certificates, native physical-ID/face mapping and quotient inputs. Public
prefix parsing for these bindings is permitted; replaying source game actions is
not. Check all 178 stored graphs in their original order, with no outcome-based
subset or replacement. Some graph-prefix checks from the interrupted audit may be
repeated because their per-graph results were also not persisted; count this as
verification work, never new searches or independent samples.

The only mathematical correction is canonicalization of a computed regret that
is exactly zero: if `regret === 0`, use positive zero for serialized comparison.
All nonzero values and integer/nonnegative requirements remain unchanged. Do not
round, clamp, tolerate a negative value or weaken any nonzero comparison. Include
synthetic positive/negative team-zero and JSON-roundtrip cases plus rejection of
nonzero regret tampering before the actual continuation.

Use the existing independent physical-subset action completeness, transition and
acyclic graph dynamic programming checks. Verify every root tie, sealed native
child, source/selection/solution references, graph counters and aggregate status/
regret denominators. Do not call the producer's solver or trust its returned value.
Cross-check the 78 NO_OPPORTUNITY records and all 256 identities from sealed
artifacts and the earlier source-phase attestation; do not present those as freshly
replayed source conclusions.

The continuation has one 600-second wall-clock limit, bounded by the unchanged
November 29 16:47 KST global deadline. It includes all reads, hashes, graph checks
and durable result publication. No additional attempt or budget extension follows
failure. Original audit output, attestation, repair review metadata and continuation
output together must fit the original 4MiB verification allowance; combined with
producer artifacts they must remain within 1GiB. Charge partial writes, qualify a
successful marker only after durable output and a final deadline check, and permit
only bounded failure bookkeeping after a limit. Keep one graph resident.

## Conclusions allowed

A passing continuation may certify the stored graphs' exact native-action regret
and their numerical summaries. Report `graphVerificationPassed` separately from
`originalFullAuditPassed: false`. Source-history/first-selection verification rests
on the original failure's completed-stage counters and the auditor's explicit
attestation, without a retained per-source audit-result bundle. State that limit
in the report and retrospective rather than implying a newly completed end-to-end
source audit or unqualified reproduction.

This repair cannot establish stronger expected native-opponent scores, match wins
or a useful learned model. It does not authorize training, policy integration,
new sampling or deployment. Any observed positive local regret retains the original
meaning: a concrete stored-state counterexample that can motivate a separately
reviewed next question. All older failed studies and the failed audit stay intact.
