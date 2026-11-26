import test from 'node:test';
import assert from 'node:assert/strict';
import { deck, legalPlays } from '../src/game.js';
import { assessTichuHand, shouldDeclareTichu } from '../src/bot-declaration.js';

const cards = deck();
const rank = (value, count = 1) =>
  cards.filter((card) => !card.special && card.rank === value).slice(0, count);
const special = (name) => cards.find((card) => card.special === name);
const strongTen = () => [
  ...rank(14, 4),
  ...rank(13, 4),
  special('dragon'),
  special('phoenix'),
];
const strongEighteen = () => [
  ...rank(14, 4),
  ...rank(13, 4),
  ...rank(12, 4),
  ...rank(11, 4),
  special('dragon'),
  special('phoenix'),
];
const advice = (hand, kind, extra = {}) =>
  shouldDeclareTichu(hand, { kind, legalPlays, ...extra });

test('strong visible ten and complete eighteen justify their respective calls', () => {
  assert.equal(advice(strongTen(), 'large'), true);
  assert.equal(advice(strongEighteen(), 'small'), true);
  assert.equal(advice(strongTen(), 'small'), false);
  assert.equal(advice(strongEighteen(), 'large'), false);
});

test('weak low hands and fragmented high-card hands do not justify a call', () => {
  const weak = [...rank(2, 3), ...rank(4, 3), ...rank(6, 3), special('dog')];
  assert.equal(advice(weak, 'large'), false);
  const fragmented = [
    ...rank(14, 3),
    special('dragon'),
    special('phoenix'),
    ...[2, 4, 6, 8, 10].flatMap((value) => rank(value)),
  ];
  const score = assessTichuHand(fragmented, { kind: 'large', legalPlays });
  assert.equal(score.controls, 5.5);
  assert.ok(score.weightedPlays > score.controls + 1);
  assert.equal(score.recommended, false);
});

test('an almost-made Small hand can call through its combinations and controls', () => {
  const hand = [
    ...Array.from({ length: 8 }, (_, i) =>
      cards.filter(
        (card) =>
          card.rank === i + 2 &&
          card.id.startsWith('0-') &&
          [i % 4, (i + 1) % 4].includes(card.suit),
      ),
    ).flat(),
    special('dragon'),
    special('phoenix'),
  ];
  const score = assessTichuHand(hand, { kind: 'small', legalPlays });
  assert.equal(score.estimatedPlays, 3);
  assert.equal(score.controls, 2.5);
  assert.equal(score.recommended, true);
  assert.equal(advice(hand, 'small', { partnerCalled: true }), false);
  assert.equal(
    advice(strongEighteen(), 'small', { partnerCalled: true }),
    true,
  );
  assert.equal(advice([...hand.slice(0, -1), special('dog')], 'small'), false);
});

test('duplicate physical copies form separate bombs without overlapping inflation', () => {
  const hand = [...rank(14, 8), special('dragon'), special('phoenix')];
  const score = assessTichuHand(hand, { kind: 'large', legalPlays });
  assert.equal(score.independentBombs, 2);
  assert.equal(score.controls, 6.5);
  assert.equal(score.estimatedPlays, 4);
  assert.equal(score.recommended, true);
  const repeatedId = [...hand.slice(0, -1), hand[0]];
  assert.equal(
    assessTichuHand(repeatedId, { kind: 'large', legalPlays }),
    null,
  );
});

test('overlapping flush bombs count only the one disjoint lead they provide', () => {
  const hand = cards.filter(
    (card) => card.suit === 0 && card.id.startsWith('0-'),
  );
  const ten = hand.filter((card) => card.rank <= 11);
  assert.ok(legalPlays(ten).filter((option) => option.play.bomb).length > 1);
  const score = assessTichuHand(ten, { kind: 'large', legalPlays });
  assert.equal(score.independentBombs, 1);
  assert.equal(score.controls, 2);
  assert.equal(score.recommended, false);
});

test('Phoenix improves flexible strength but cannot manufacture a rank bomb', () => {
  const hand = [
    ...rank(14, 3),
    special('phoenix'),
    ...rank(6, 3),
    ...rank(9, 3),
  ];
  const score = assessTichuHand(hand, { kind: 'large', legalPlays });
  assert.equal(score.independentBombs, 0);
  assert.equal(score.controls, 4.5);
  assert.equal(score.recommended, false);
});

test('timing guards reject duplicate, late, unfinished exchange and impossible wagers', () => {
  for (const extra of [
    { ownCall: 100 },
    { ownCall: 200 },
    { hasPlayed: true },
    { firstOutDecided: true },
    { phase: 'exchange' },
    { phase: 'trick' },
    { phase: 'roundEnd' },
  ])
    assert.equal(advice(strongEighteen(), 'small', extra), false);
  assert.equal(advice(strongTen(), 'large', { ready: true }), false);
  assert.equal(advice(strongTen(), 'large', { phase: 'play' }), false);
  // A prior pass is not a prior play and does not remove eligibility.
  assert.equal(advice(strongEighteen(), 'small', { hasPlayed: false }), true);
});

test('Large refuses an unfiltered hand without inspecting the hidden eight', () => {
  const unseen = new Proxy(
    {},
    {
      get() {
        assert.fail('A hidden card was inspected');
      },
    },
  );
  const full = [...strongTen(), ...Array(8).fill(unseen)];
  assert.equal(advice(full, 'large'), false);
  assert.equal(advice(full.slice(0, 10), 'large'), true);
});

test('assessment is pure and invariant to hand order and physical copy identity', () => {
  const hand = strongEighteen().map((card) => Object.freeze({ ...card }));
  Object.freeze(hand);
  const original = structuredClone(hand);
  const expected = assessTichuHand(hand, { kind: 'small', legalPlays });
  assert.deepEqual(
    assessTichuHand([...hand].reverse(), { kind: 'small', legalPlays }),
    expected,
  );
  assert.deepEqual(
    assessTichuHand(
      hand.map((card) => ({ ...card, id: `copy-${card.id}` })),
      { kind: 'small', legalPlays },
    ),
    expected,
  );
  assert.deepEqual(hand, original);
});
