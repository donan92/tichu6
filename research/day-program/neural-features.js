import { deck, partners, points, team } from '../../src/game.js';
import { estimateRemainingTurns } from '../duplicate-plan/strategy.js';

export const FEATURE_COUNT = 401;
// Own-hand features precede every action-dependent field in this feature contract.
export const OWN_FEATURE_COUNT = 122;
export const FEATURE_VERSION = 'day-choice-public-v1';
const SPECIALS = ['mahjong', 'dog', 'phoenix', 'dragon'];
const KINDS = [
  'single',
  'pair',
  'triple',
  'fullhouse',
  'straight',
  'pairs',
  'bomb',
  'dog',
  'pass',
];
const CARDS = new Map(deck().map((card) => [card.id, card]));

export function faceCounts(cards) {
  const counts = Array(56).fill(0);
  for (const card of cards) {
    const index = card.special
      ? 52 + SPECIALS.indexOf(card.special)
      : card.suit * 13 + card.rank - 2;
    if (index < 0 || index >= 56) throw Error('Unknown card face');
    counts[index] += index < 52 ? 0.5 : 1;
  }
  return counts;
}

function longest(counts, threshold) {
  let best = 0,
    length = 0;
  for (const count of counts) {
    length = count >= threshold ? length + 1 : 0;
    best = Math.max(best, length);
  }
  return best / 14;
}

function structure(cards) {
  const ranks = Array(15).fill(0),
    suits = Array.from({ length: 4 }, () => Array(15).fill(0));
  for (const card of cards) {
    if (!card.special) {
      ranks[card.rank]++;
      suits[card.suit][card.rank]++;
    } else if (card.special === 'mahjong') ranks[1]++;
  }
  return [
    ...ranks.slice(2).map((count) => count / 8),
    ...[2, 3, 4].flatMap((n) =>
      ranks.slice(2).map((count) => Number(count >= n)),
    ),
    longest(ranks.slice(1), 1),
    longest(ranks.slice(2), 2),
    ...suits.flatMap((counts) => [
      longest(counts.slice(2), 1),
      longest(counts.slice(2), 2),
    ]),
    cards.length / 18,
    points(cards) / 200,
  ];
}

function shapeFeatures(play) {
  return [
    ...KINDS.map((kind) => Number(play?.kind === kind)),
    (play?.power ?? 0) / 16,
    (play?.size ?? 0) / 18,
    (play?.bomb ?? 0) / 2,
  ];
}

function originalTurns(hand, shapes, usedIds) {
  const rest = new Set(
    hand.filter((card) => !usedIds.has(card.id)).map((card) => card.id),
  );
  let cost = 0;
  const groups = shapes
    .filter((option) => option.cards.length > 1)
    .toSorted(
      (a, b) => b.cards.length - a.cards.length || a.play.power - b.play.power,
    );
  for (const option of groups)
    if (option.cards.every((card) => rest.has(card.id))) {
      for (const card of option.cards) rest.delete(card.id);
      cost += 1 + Math.max(0, 12 - option.play.power) * 0.025;
    }
  for (const card of hand)
    if (rest.has(card.id)) cost += 1 + Math.max(0, 12 - card.rank) * 0.035;
  return cost;
}

/** Own hand and historically public played cards only. Never inspect another hand's elements. */
export function featureBuilder(state, seat, shapes) {
  if (state.phase !== 'play') throw Error('Choice features require play phase');
  const hand = state.hands[seat];
  const seats = Array.from({ length: 6 }, (_, offset) => (seat + offset) % 6);
  const handFeatures = (remaining, ids) => [
    ...faceCounts(remaining),
    ...structure(remaining),
    originalTurns(hand, shapes, new Set(ids)) / 18,
    estimateRemainingTurns(hand, shapes, ids) / 18,
  ];
  const own = handFeatures(hand, []);
  if (own.length !== OWN_FEATURE_COUNT)
    throw Error('Invalid own-hand feature prefix');
  const knownSent = partners(seat).flatMap((_, index) => {
    // Only this actor's exchange IDs. Card metadata is constant deck data.
    const card = CARDS.get(state.exchanges?.[seat]?.[index]);
    return [
      ...Array.from({ length: 13 }, (_, i) =>
        Number(Boolean(card && !card.special && card.rank === i + 2)),
      ),
      ...SPECIALS.map((special) => Number(card?.special === special)),
      ...Array.from({ length: 4 }, (_, i) =>
        Number(Boolean(card && !card.special && card.suit === i)),
      ),
    ];
  });
  const publicFeatures = [
    ...seats.map((i) => state.hands[i].length / 18),
    ...seats.map((i) => (state.calls[i] || 0) / 200),
    ...seats.map((i) =>
      state.finish.includes(i) ? 1 / (state.finish.indexOf(i) + 1) : 0,
    ),
    ...seats.map((i) => Number(state.passed.includes(i))),
    ...seats.map((i) => Number(state.last === i)),
    ...shapeFeatures(state.top),
    (state.wish ?? 0) / 14,
    (state.scores[team(seat)] - state.scores[1 - team(seat)]) / 1000,
    state.last == null ? 0 : team(state.last) === team(seat) ? 1 : -1,
    points(state.pile) / 200,
    // collect() moves previously played pile cards here; no hidden remainder is added.
    ...faceCounts([...state.captured.flat(), ...state.pile]),
    ...knownSent,
  ];
  return (option) => {
    const used = new Set(option.cards.map((card) => card.id));
    const row = [
      ...own,
      ...handFeatures(
        hand.filter((card) => !used.has(card.id)),
        [...used],
      ),
      ...shapeFeatures(option.play),
      (option.play.phoenixRank ?? 0) / 14,
      ...publicFeatures,
    ];
    if (row.length !== FEATURE_COUNT || !row.every(Number.isFinite))
      throw Error('Invalid neural choice features');
    return row;
  };
}
