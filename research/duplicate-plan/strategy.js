// Rebind legal rank patterns to remaining physical copies. The original scorer
// treated every enumerated combination as tied to its first physical card IDs.
function planner(hand, shapes) {
  const patterns = shapes
    .filter((option) => option.cards.length > 1)
    .map((option) => ({
      cards: option.cards,
      power: option.play.power,
      suited: option.play.bomb === 2,
    }))
    .sort((a, b) => b.cards.length - a.cards.length || a.power - b.power);
  const all = (1 << hand.length) - 1;
  const bind = (pattern, rest) => {
    let taken = 0;
    for (const card of pattern.cards) {
      const available = (index) =>
        rest & (1 << index) && !(taken & (1 << index));
      let index = hand.findIndex(
        (other, i) => available(i) && other.id === card.id,
      );
      if (index < 0)
        index = hand.findIndex(
          (other, i) =>
            available(i) &&
            other.rank === card.rank &&
            other.special === card.special &&
            (!pattern.suited || other.suit === card.suit),
        );
      if (index < 0) return 0;
      taken |= 1 << index;
    }
    return taken;
  };
  return (used) => {
    let rest = all ^ used,
      turns = 0;
    for (const pattern of patterns) {
      let bound;
      while ((bound = bind(pattern, rest))) {
        rest ^= bound;
        turns += 1 + Math.max(0, 12 - pattern.power) * 0.025;
      }
    }
    for (let i = 0; i < hand.length; i++)
      if (rest & (1 << i)) turns += 1 + Math.max(0, 12 - hand[i].rank) * 0.035;
    return turns;
  };
}

export function estimateRemainingTurns(hand, shapes, usedIds) {
  const used = new Set(usedIds);
  return planner(
    hand,
    shapes,
  )(hand.reduce((mask, card, i) => mask | (used.has(card.id) ? 1 << i : 0), 0));
}

export function chooseCopyAwareOption(
  hand,
  shapes,
  options,
  { hasTop = false, urgent = false, pilePoints = 0 } = {},
) {
  const masks = new Map(hand.map((card, index) => [card.id, 1 << index]));
  const maskOf = (cards) =>
    cards.reduce((mask, card) => mask | masks.get(card.id), 0);
  const remainder = planner(hand, shapes);
  const bombs = shapes
    .filter((option) => option.play.bomb)
    .map((option) => maskOf(option.cards));
  let best,
    lowest = Infinity;
  for (const option of options) {
    const mask = maskOf(option.cards);
    let value =
      remainder(mask) * 15 + option.play.power * (urgent && hasTop ? -1 : 0.5);
    if (
      !option.play.bomb &&
      bombs.some((bomb) => bomb & mask && (bomb & mask) !== bomb)
    )
      value += 100;
    if (option.play.bomb) value += hasTop ? 35 : 20;
    if (hasTop && option.cards.some((card) => card.special === 'dragon'))
      value += Math.max(0, pilePoints) * 0.5;
    if (!hasTop && option.cards[0]?.special === 'dog') value -= 20;
    if (value < lowest) {
      lowest = value;
      best = option;
    }
  }
  return best;
}
