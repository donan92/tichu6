# Initial neural full-match development check

Both 64-epoch pilot runs completed on MPS, with matching JavaScript inference
on 128 fixtures per snapshot. Training loss fell while held-out loss rose after
epoch 8; all epoch-16/32/64 snapshots had negative restricted-choice advantage.
Exclude those late snapshots from further selection. This is evidence of
overfitting, not a reason to run the same small dataset for longer.

Freeze the two epoch-8 networks, each at thresholds 0, 10 and 20 points relative
to the fixed compact data-reference action. Evaluate the six candidates on
128 mirrored full-match pairs with three neural bots, then 64 pairs with one
neural bot plus two incumbent teammates. Fresh namespaces:
`day-neural-pilot-development-20261129:team` / `:mixed`.

Run the fixed compact reference on those exact decks as a comparator. A neural
candidate should improve on the compact reference, not merely inherit its gain
over the incumbent. This is DEVELOPMENT only. Keep the original pilot data and
all late failing checkpoints. No final set is opened and no threshold is tuned
on final outcomes. Actual Worker limits and further independent confirmation
remain mandatory before any deployment.

Measure local CPU inference and reject illegal/nonfinite predictions. The
optional archive-pruning simulator must first show exactly matching actions,
features and outcomes. It only removes old presentation history during research;
the authoritative production engine and public histories are unchanged.
