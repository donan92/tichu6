import test from 'node:test';
import assert from 'node:assert/strict';
import { deck, legalPlays } from '../src/game.js';
import { features } from '../research/dmc/policy.mjs';
import { observation } from '../research/day/experiment.mjs';
import {
  appendStructure,
  residualPlayCount,
  structureValue,
  STRUCTURE_FEATURE_COUNT,
} from '../research/torch/structure-feature.mjs';

const card = (rank, suit = 0, copy = 0) => ({
  id: `${copy}-${suit}-${rank}`,
  rank,
  suit,
});
const special = (name) => deck().find((c) => c.special === name);
function state(hand) {
  return {
    phase: 'play',
    hands: [hand, [], [], [], [], []],
    calls: [0, 0, 0, 0, 0, 0],
    scores: [0, 0],
    turn: 0,
    top: null,
    last: null,
    finish: [],
    passed: [],
    pile: [],
    wish: null,
  };
}
function row(hand, cards = []) {
  return features(observation(state(hand), 0), 0, {
    cards,
    play: {
      kind: cards.length ? 'single' : 'pass',
      power: 0,
      size: cards.length,
      bomb: 0,
    },
  });
}

test('canonical residual covers combos and singles without a minimum-solver claim', () => {
  assert.equal(residualPlayCount(row([])), 0);
  assert.equal(residualPlayCount(row([card(2)])), 1);
  assert.equal(
    residualPlayCount(row([card(2), card(5, 1), card(9, 2), card(13, 3)])),
    4,
  );
  assert.equal(residualPlayCount(row([card(2), card(2, 1)])), 1);
  assert.equal(
    residualPlayCount(
      row([card(2), card(2, 1), card(2, 2), card(5), card(5, 1)]),
    ),
    1,
  );
  const straight = [card(2), card(3, 1), card(4, 2), card(5, 3), card(6)];
  assert.equal(residualPlayCount(row(straight)), 1);
  assert.equal(residualPlayCount(row([...straight, card(14, 2)])), 2);
  assert.equal(structureValue(row(straight)), 1 / 18);
});

test('special flags distinguish retained specials from already played cards', () => {
  const dog = special('dog'),
    phoenix = special('phoenix');
  assert.equal(residualPlayCount(row([dog])), 1);
  assert.equal(residualPlayCount(row([dog], [dog])), 0);
  assert.equal(residualPlayCount(row([card(7), phoenix])), 1);
  assert.equal(residualPlayCount(row([card(7), phoenix], [phoenix])), 1);
  assert.equal(residualPlayCount(row([special('dragon'), dog])), 2);
});

test('physical copies and card ordering cannot change identical base-row structure', () => {
  const hand = [card(2), card(2, 0, 1), card(3), card(4), card(5), card(6)];
  const a = row(hand, [hand[0]]),
    b = row([...hand].reverse(), [hand[1]]);
  assert.deepEqual(a, b);
  assert.equal(residualPlayCount(a), 1);
  assert.equal(residualPlayCount(b), 1);
  const augmented = appendStructure([a, b]);
  assert.deepEqual(augmented[0], augmented[1]);
  assert.equal(augmented[0].length, STRUCTURE_FEATURE_COUNT);
  assert.deepEqual(augmented[0].slice(0, 221), a);
  assert.equal(augmented[0][221], 1 / 18);
});

test('hidden cards and exchange data never change visible-row feature', () => {
  const a = state([card(2), card(2, 1), special('dragon')]);
  a.hands[1] = [card(5), card(7)];
  a.hands[2] = [card(9)];
  a.exchanges = [['secret-a'], ['secret-b']];
  const b = structuredClone(a);
  b.hands[1] = [card(10), special('phoenix')];
  b.hands[2] = [card(12)];
  b.exchanges = [['different-private-data']];
  const option = legalPlays(a.hands[0]).find((o) => o.cards.length === 2);
  const ar = features(observation(a, 0), 0, option),
    br = features(observation(b, 0), 0, option);
  assert.deepEqual(ar, br);
  assert.equal(structureValue(ar), structureValue(br));
  assert.equal(structureValue(ar), 1 / 18);
});

test('invalid, oversized or corrupted residual rows fail before scoring', () => {
  for (const bad of [[], [0], [...Array(221).fill(0), 0]])
    assert.throws(() => residualPlayCount(bad));
  for (const [index, value] of [
    [52, 0.25],
    [52, 1.5],
    [104, 0.5],
    [0, NaN],
  ]) {
    const bad = Array(221).fill(0);
    bad[index] = value;
    assert.throws(() => structureValue(bad));
  }
  const tooMany = Array(221).fill(0);
  tooMany.fill(1, 52, 62);
  assert.throws(() => structureValue(tooMany), /card bound/);
  const invalidHit = row([card(2)]);
  invalidHit[0] = Infinity;
  assert.throws(() => appendStructure([row([card(2)]), invalidHit]));
});
