# Public card-accounting capability diagnostic

Draft November 27, 2026. Commit and independently review the concrete implementation
before calculation. This is a development-only diagnostic on already opened TRAIN
data, not another test of the closed combination-prediction pilot. Its failed
primary gate remains failed. No source game, terminal branch, optimizer update,
new policy, or production change is authorized here.

## Question and fixed scope

Can conservative, face-only public card accounting exactly determine another
seat's current hand, and do the four frozen predictors preserve the resulting
structural availability facts? This separates a verifiable capability from an
unsupported claim that a larger GRU or longer training will improve team play.

Use exactly the first **256 TRAIN groups**, global indices **0–255**, from the
completed `combination-prediction/full` manifest. Include all their retained
at-time decisions, selected queries, and five relative targets. This is the same
subset used by the endpoint retrospective; it is not independent confirmation.
The existing subset has 1,024 decisions and 1,719 queries. Do not replace sparse,
uncertifiable, or difficult cases, select by predictions, or read validation/test
examples, predictions, or labels. All four endpoints are fixed: control and
memory, seeds184211 and152793; never select the better seed.

Maximum work is 256 stored groups, 1,024 decisions, 2,048 queries, and 10,240 target
slots. Cap the complete invocation at **10 minutes**, additionally bounded by
November29 16:47 KST, epoch1795938420. Exceeding any bound preserves an incomplete
result; no extension or replacement. Model inference is CPU-only with two
threads, the existing float32 model and 128-query batch convention. There are
zero new source executions, world proposals, terminal rollouts, and gradients.

## Information boundary and conservative ledger

A trusted projection first removes all physical-copy identifiers and exposes
only focal seat, its current card-face multiset, public current counts, the full
at-time public play ledger (actor and card faces), the focal player's outgoing
exchange edges (recipient and card face), and each stored query's effective
shape. Event order/group IDs are joins only. Never inspect hidden hands, source
RNG/seed, trace hashes, original unknown hands/exchanges, future events, terminal
outcomes, or labels to construct or select a certificate. The predictor receives
only its original public229 row and, for memory, its original180-coordinate
sequence. In particular, no witness or certificate enters its inference input.

Faces are 52 ordinary suit/rank types with multiplicity two plus the four unique
specials. Let D[f] be the full108-card face counts, P[s,f] all public cards played
by seat s, O[f] the focal current hand, and n[s] the public remaining count.
Captured cards are already in the played ledger; do not subtract them twice.

For every other seat s, form only the guaranteed lower bound

`K[s,f] = max(0, sentFromFocal[s,f] - P[s,f])`.

The two focal outgoing exchange cards are known to have reached their recipients
before any play. Subtract every subsequent play of that face by its recipient,
even if it might have been the other physical copy. This deliberately forgets
some information; it never assumes an indistinguishable copy is still held.
Incoming exchange cards are already represented in the focal hand/played cards;
they are not extra deductions. Ignore ordinary passes as absence evidence.
There is no ownership transfer between current hands after exchange.

Compute the remaining other-seat pool and residual capacities:

- `U[f] = D[f] - sum_s P[s,f] - O[f]`.
- `R[s] = n[s] - sum_f K[s,f]` for the five other seats.
- `V[f] = U[f] - sum_s K[s,f]`, and `T = sum_f V[f] = sum_s R[s]`.

Require integral nonnegative counts, valid face multiplicities, focal count
agreement, `sum_f U[f] = sum_other n[s]`, and residual mass equality. Any violation
is an integrity failure, not an unknown case or negative label.

Use exactly two certification rules, evaluated without labels:

1. If target `R[s] == 0`, its exact current hand is `K[s,*]`.
2. If exactly one of the five other seats has positive R, that seat's exact
   current hand is `K[s,*] + V[*]`; every zero-R seat remains covered by rule1.

Require each certified hand's face counts to sum to n[s]. In all other cases,
mark that target UNKNOWN, even if a more elaborate solver could identify it.
Do not expand to generic transport-cell bounds or feasible-world enumeration.
The residual constraints deliberately omit wish, action-likelihood, first-ten
and other latent constraints; the actual allocation still satisfies the
conservative lower bounds. Rule1 exhausts that seat's capacity, and rule2 leaves
only one possible recipient for every remaining face. UNKNOWN does not prove
multiple full-game-compatible worlds and is not a probability or posterior.

Do not infer availability from a lower-hand witness or an upper-hand universe.
Only an exactly certified full target hand is passed to frozen `legalPlays`.
Thus no monotonicity assumption about its representative generator is needed.

## Freeze certificates before oracle verification

Use the existing engine SHA256
`47789f76bb488a6c0a25ef9ffeff8d381cc62ac6db0581b065f7a3b2ab4561b9`.
For each exact, nonempty target, reconstruct a canonical face-equivalent hand
using valid deck cards and compute exactly the registered target:
`Number(legalPlays(certifiedHand, query.play, null).length > 0)`.
Preserve effective Phoenix power, kind, size and bomb tier from the selected
public query. This is structural availability, not immediate wish/turn legality
or willingness to respond. Finished-seat zeroes are reported separately and
excluded from informative certificate coverage.

Persist/hash the complete artifact of all256 groups' public derivations,
EXACT/UNKNOWN decisions and derived labels before a separate verification stage
reads any selected private TRAIN witness or stored label. Per-decision
certificate/oracle interleaving is excluded. For all targets verify that the witness face counts contain K and satisfy the
residual count/mass constraints. For exact targets require complete hand-face equality and
exact agreement with both stored labels and a fresh frozen-engine calculation
on the saved witness. Preserve and report any mismatch; do not discard it or
weaken the certificate. Oracle values cannot revise the certificate.

Verify original manifests, source/model/data hashes and the completed independent
full audit before and after this read-only pass. Ancestry verification may hash heldout file
bytes; never parse or score heldout records in this diagnostic. Stream only the selected TRAIN
groups and keep raw witnesses private. Save new exclusive artifacts; never edit
the parent data, endpoints, protocol, audits, or outcomes.

## Reports, tests and stopping rule

Report every group's exact/unknown/finished target counts, source-group coverage,
certificate types, and certificate-label balance. Report by lead/response,
teammate/opponent and public other-nonempty count, as descriptions only. Denote
which cells became exact after the conservative exchange lower bounds. No
post-hoc stratum, coverage cutoff or additional case becomes a success gate.

For all four unchanged predictors, report certified-cell Brier and log loss (probabilities clipped to1e-6 for
logs only) and
classification errors (`probability >= .5` predicts1), with denominators and
source-group counts. Use the existing hierarchy: active certified targets within
query, queries within decision, decisions within group; empty levels are missing,
not zero loss. Keep finished targets separate. These in-sample capability scores
are not new performance or calibration evidence. A probability merely short of
0 or1 is not an erroneous hand certificate or evidence of numerical collapse.

Before data access, test: duplicate ordinary faces and valid global same-face physical-copy
permutation invariance; the same-face played-copy ambiguity; sent/received accounting;
nonnegative mass/capacity checks; zero/one/multiple unresolved seats; the two exactness rules against **tiny synthetic** allocations and UNKNOWN
preservation for all other cases; actual allocation containment; hidden/future-field poison isolation; certificate-before-witness
access; and exact-hand labels for effective Phoenix, rank bombs, straight flushes
and empty hands. No complete source game is needed for these unit fixtures. Synthetic end-to-end
and independent code review must pass before the single real TRAIN pass. There
is no separate data smoke or observed-data-based settings adjustment.

The diagnostic is complete only if all fixed cases are processed within the cap
and every certificate and invariant is sound. Zero certificate coverage is a
valid uninformative outcome. A mismatch is a failed certifier and blocks use.
Sound certificates with correct frozen predictions show no demonstrated gap for
this capability. Sound certificates with model classification errors establish
only an existing deterministic-information capability gap on TRAIN. They may
justify a **separate** reviewed proposal that exposes exact public accounting;
they do not automatically authorize a feature fit, hard action rule, policy
integration, or deployment. No result overturns the failed GRU comparison.

Any later predictor needs fresh independent information evaluation; any later
action integration needs preregistered team-score and full-match evidence. If
this bounded diagnostic identifies no concrete sound capability gap, stop this
inference branch rather than extending or shopping among surrogate models.
