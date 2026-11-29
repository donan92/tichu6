import { chooseStructureOption } from '../../src/bot-structure.js';
import { estimateRemainingTurns } from '../duplicate-plan/strategy.js';

export const BASELINE = [0.5, 0.5, -1, 100, 20, 35, 0.5, -20, 0];
export const PARAMETER_NAMES = [
  'leadPower',
  'responsePower',
  'urgentPower',
  'breakBomb',
  'leadBomb',
  'responseBomb',
  'dragonPile',
  'leadDog',
  'copyPlanBlend',
];

export function createChooser(parameters) {
  if (
    !Array.isArray(parameters) ||
    parameters.length !== 9 ||
    !parameters.every(Number.isFinite) ||
    parameters[8] < 0 ||
    parameters[8] > 1
  )
    throw new TypeError('Invalid nine-parameter scoring model');
  const weights = [...parameters];
  if (weights.every((value, i) => value === BASELINE[i]))
    return chooseStructureOption;
  return (
    hand,
    shapes,
    options,
    { hasTop = false, urgent = false, pilePoints = 0 } = {},
  ) => {
    const masks = new Map(hand.map((card, i) => [card.id, 1 << i]));
    const maskOf = (cards) =>
      cards.reduce((mask, card) => mask | masks.get(card.id), 0);
    const all = (1 << hand.length) - 1;
    const groups = shapes
      .filter((option) => option.cards.length > 1)
      .map((option) => ({
        mask: maskOf(option.cards),
        size: option.cards.length,
        power: option.play.power,
      }))
      .sort((a, b) => b.size - a.size || a.power - b.power);
    const bombs = shapes
      .filter((option) => option.play.bomb)
      .map((option) => maskOf(option.cards));
    const costs = new Map();
    const remainder = (used) => {
      if (costs.has(used)) return costs.get(used);
      let rest = all ^ used,
        original = 0;
      for (const group of groups)
        if ((rest & group.mask) === group.mask) {
          rest ^= group.mask;
          original += 1 + Math.max(0, 12 - group.power) * 0.025;
        }
      for (let i = 0; i < hand.length; i++)
        if (rest & (1 << i))
          original += 1 + Math.max(0, 12 - hand[i].rank) * 0.035;
      const rebound = weights[8]
        ? estimateRemainingTurns(
            hand,
            shapes,
            hand.filter((_, i) => used & (1 << i)).map((card) => card.id),
          )
        : original;
      const result = (1 - weights[8]) * original + weights[8] * rebound;
      costs.set(used, result);
      return result;
    };
    let best,
      lowest = Infinity;
    for (const option of options) {
      const mask = maskOf(option.cards);
      let score =
        15 * remainder(mask) +
        option.play.power * weights[hasTop ? (urgent ? 2 : 1) : 0];
      if (
        !option.play.bomb &&
        bombs.some((bomb) => bomb & mask && (bomb & mask) !== bomb)
      )
        score += weights[3];
      if (option.play.bomb) score += weights[hasTop ? 5 : 4];
      if (hasTop && option.cards.some((card) => card.special === 'dragon'))
        score += Math.max(0, pilePoints) * weights[6];
      if (!hasTop && option.cards[0]?.special === 'dog') score += weights[7];
      if (score < lowest) {
        lowest = score;
        best = option;
      }
    }
    return best;
  };
}
