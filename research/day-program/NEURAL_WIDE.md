# Broader initial-neural development comparison

The registered initial full-match stage completed. Zero-threshold neural changes
were inconsistent: one seed's team win rate was 36.72% despite a positive
restricted-four-option validation proxy. Thresholds 10/20 were much more stable,
but the first mixed-team comparison had only 128 matches. This is direct evidence
that small-sample proxy selection and recursive full-action play can disagree.

Freeze six policies before this stage:

1. The initial compact data reference.
2. Both epoch-8 networks at thresholds 10 and 20 (four policies).
3. The best compact candidate by the already-registered larger-development
   ranking: maximal team mean margin among mixed win rates ≥50%. This is the
   repaired phenotype mean, second seed generation 16, from completed
   `compact-wide-retry/`; preserve its exact parameters and source hash.

Each gets 512 mirrored full-match team pairs and 256 mixed pairs on fresh
namespaces `day-neural-wide-development-20261129:team` / `:mixed`. Run identical
global pair IDs in durable chunks of 128 to stay below bridge deadlines. Sharding
must reproduce unsharded deck IDs and trajectories. Use two CPU actors while the
larger-data generator owns fourteen. This is still **DEVELOPMENT**, not final
confirmation. Do not adapt counts or rerun selected decks after seeing outcomes.

Compare networks against both compact references, and keep seed/threshold
failures visible. Rank mean team margin subject to mixed mean win rate ≥50%;
intervals here are descriptive and unadjusted for selection. No deployment gate
is satisfied by this study alone. At most two frozen finalists may enter the
program's separate 97.5%-interval confirmation after development is finished.

After successful completion, `summarize-development.mjs <private-output> neural
<new-summary.json> 0,5` records paired score/win changes against both the original
compact data reference (index 0) and the wider-selected compact policy (index 5).
Keep the same mirrored pair IDs; independent unpaired intervals cannot establish
the neural increment over either reference.
