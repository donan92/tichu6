// Synthetic research only: whether the visible residual hand can form a bomb.
import {
  BASE_FEATURE_COUNT,
  STRUCTURE_FEATURE_COUNT,
  remainingHand,
} from './structure-feature.mjs';

export const BOMB_FEATURE_COUNT = STRUCTURE_FEATURE_COUNT + 1;
export const BOMB_SCHEMA = 'canonical-residual-bomb-presence-v1';

/** Rank counts above four contain an exact-four bomb; specials never contribute. */
export function remainingBomb(row) {
  if (
    !Array.isArray(row) ||
    ![BASE_FEATURE_COUNT, STRUCTURE_FEATURE_COUNT].includes(row.length) ||
    !row.every(Number.isFinite) ||
    (row.length === STRUCTURE_FEATURE_COUNT &&
      (row[BASE_FEATURE_COUNT] < 0 || row[BASE_FEATURE_COUNT] > 1))
  )
    throw Error('Invalid bomb feature row');
  const hand = remainingHand(row.slice(0, BASE_FEATURE_COUNT));
  const counts = Array(13).fill(0);
  const suits = Array.from({ length: 4 }, () => new Set());
  for (const card of hand) {
    if (card.special) continue;
    counts[card.rank - 2]++;
    suits[card.suit].add(card.rank);
  }
  if (counts.some((count) => count >= 4)) return 1;
  for (const ranks of suits) {
    let run = 0;
    for (let rank = 2; rank <= 14; rank++) {
      run = ranks.has(rank) ? run + 1 : 0;
      if (run >= 5) return 1;
    }
  }
  return 0;
}

/** Preserve the complete calibrated-model input, physical aliases and ordering. */
export function appendBomb(rows) {
  if (!Array.isArray(rows) || rows.length < 1 || rows.length > 4096)
    throw Error('Invalid bomb option group');
  return rows.map((row) => {
    if (!Array.isArray(row) || row.length !== STRUCTURE_FEATURE_COUNT)
      throw Error('Expected unchanged structure feature rows');
    return [...row, remainingBomb(row)];
  });
}
