# Beginner guide

The shared GameRules component retains the quick combination reference and replaces
its old rules/connection accordion with an entry to an eighteen-card beginner guide.
The fullscreen native dialog is lazy loaded; it provides contents, previous/next,
horizontal touch swipes, Escape dismissal and focus restoration. Actual PlayingCard
assets are reused. All titles and explanations are in the English/Korean packs.

Topics: teams, goal, deal, declarations, exchange, ranks/suits, single, pair,
triple, full house, straight, consecutive pairs, bombs, passing/tricks,
Mahjong/Dog, Dragon/Phoenix, scoring and practice preparation. This is introductory
help, not an exhaustive specification of wish/bomb interruptions or server timers.
Rules and authoritative enforcement are unchanged.

Browser checks use a desktop browser with a narrow viewport; they do not establish
physical iOS or Android touch behavior. Illustrations are static and game buttons
are not embedded in the guide, so opening help does not submit game actions.
