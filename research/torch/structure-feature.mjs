// Synthetic research only: a deterministic function of the existing public row.
import { legalPlays, sortCards } from '../../src/game.js';
import { FEATURE_COUNT } from '../dmc/policy.mjs';

export const BASE_FEATURE_COUNT = FEATURE_COUNT;
export const STRUCTURE_FEATURE_COUNT = FEATURE_COUNT + 1;
export const STRUCTURE_SCHEMA = 'canonical-greedy-residual-v1';
const SPECIALS = [
  ['mahjong', 1],
  ['dog', 0],
  ['phoenix', 15],
  ['dragon', 16],
];

export function remainingHand(row) {
  if (
    !Array.isArray(row) ||
    row.length !== BASE_FEATURE_COUNT ||
    !row.every(Number.isFinite)
  )
    throw Error('Invalid base feature row');
  const hand = [];
  for (let suit = 0; suit < 4; suit++)
    for (let rank = 2; rank <= 14; rank++) {
      const count = row[52 + suit * 13 + rank - 2] * 2;
      if (!Number.isInteger(count) || count < 0 || count > 2)
        throw Error('Invalid residual card count');
      for (let copy = 0; copy < count; copy++)
        hand.push({ id: `residual-${copy}-${suit}-${rank}`, suit, rank });
    }
  for (const [index, [special, rank]] of SPECIALS.entries()) {
    const value = row[104 + index];
    if (![0, 1, 1.5].includes(value))
      throw Error('Invalid residual special flag');
    if (value >= 1.5) hand.push({ id: special, special, rank, suit: -1 });
  }
  if (hand.length > 18) throw Error('Residual hand exceeds card bound');
  return sortCards(hand);
}

/** A canonical greedy cover estimate, not an exact minimum-play solver. */
export function residualPlayCount(row) {
  const hand = remainingHand(row);
  if (!hand.length) return 0;
  const masks = new Map(hand.map((card, index) => [card.id, 1 << index]));
  const groups = legalPlays(hand)
    .filter((option) => option.cards.length > 1)
    .map((option, index) => ({
      mask: option.cards.reduce((mask, card) => mask | masks.get(card.id), 0),
      size: option.cards.length,
      power: option.play.power,
      index,
    }))
    .sort((a, b) => b.size - a.size || a.power - b.power || a.index - b.index);
  let remaining = (1 << hand.length) - 1,
    plays = 0;
  for (const group of groups)
    if ((remaining & group.mask) === group.mask) {
      remaining ^= group.mask;
      plays++;
    }
  for (let index = 0; index < hand.length; index++)
    if (remaining & (1 << index)) plays++;
  return plays;
}

export function structureValue(row) {
  return residualPlayCount(row) / 18;
}

/** Preserve all base values and option ordering; cache only within this decision. */
export function appendStructure(rows) {
  if (!Array.isArray(rows) || rows.length < 1 || rows.length > 4096)
    throw Error('Invalid structure option group');
  const cache = new Map();
  return rows.map((row) => {
    // Validate even a cache hit, so malformed non-residual columns are rejected.
    if (
      !Array.isArray(row) ||
      row.length !== BASE_FEATURE_COUNT ||
      !row.every(Number.isFinite)
    )
      throw Error('Invalid base feature row');
    const key = JSON.stringify(row.slice(52, 108));
    if (!cache.has(key)) cache.set(key, structureValue(row));
    const value = cache.get(key);
    if (!Number.isFinite(value) || value < 0 || value > 1)
      throw Error('Invalid residual structure value');
    return [...row, value];
  });
}
