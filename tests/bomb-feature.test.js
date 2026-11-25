import test from 'node:test';
import assert from 'node:assert/strict';
import { deck, legalPlays } from '../src/game.js';
import { features } from '../research/dmc/policy.mjs';
import { observation } from '../research/day/experiment.mjs';
import {
  appendBomb,
  remainingBomb,
  BOMB_FEATURE_COUNT,
  BOMB_SCHEMA,
} from '../research/torch/bomb-feature.mjs';
import {
  appendStructure,
  remainingHand,
} from '../research/torch/structure-feature.mjs';
import { generateStructureDataset } from '../research/torch/structure-data.mjs';
import {
  generateBombDataset,
  generateBombRound,
} from '../research/torch/bomb-data.mjs';

const cards = deck();
const rank = (value, n) =>
  cards.filter((card) => !card.special && card.rank === value).slice(0, n);
const flush = (ranks, suit = 0) =>
  ranks.map((value) => cards.find((c) => c.rank === value && c.suit === suit));
const special = (name) => cards.find((c) => c.special === name);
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
function row(hand, played = []) {
  return features(observation(state(hand), 0), 0, {
    cards: played,
    play: {
      kind: played.length ? 'single' : 'pass',
      power: 0,
      size: played.length,
      bomb: 0,
    },
  });
}

test('rank reserve means an exact-four subset, including five through eight copies', () => {
  for (let n = 0; n <= 8; n++)
    assert.equal(remainingBomb(row(rank(7, n))), Number(n >= 4));
  const hand = rank(7, 8);
  assert.equal(remainingBomb(row(hand, hand.slice(0, 4))), 1);
  assert.equal(remainingBomb(row(hand, hand.slice(0, 5))), 0);
  assert.equal(remainingBomb(row(hand, hand)), 0);
  assert.equal(remainingBomb(row([...rank(7, 3), special('phoenix')])), 0);
});

test('flush reserve requires five distinct consecutive ordinary ranks of one suit', () => {
  for (const suit of [0, 1, 2, 3]) {
    assert.equal(remainingBomb(row(flush([2, 3, 4, 5, 6], suit))), 1);
    assert.equal(remainingBomb(row(flush([10, 11, 12, 13, 14], suit))), 1);
    assert.equal(remainingBomb(row(flush([2, 3, 4, 6, 7], suit))), 0);
    assert.equal(remainingBomb(row(flush([2, 3, 4, 5], suit))), 0);
  }
  const four = flush([2, 3, 4, 5]);
  assert.equal(remainingBomb(row([...four, special('mahjong')])), 0);
  assert.equal(remainingBomb(row([...four, special('phoenix')])), 0);
  assert.equal(remainingBomb(row([...four, flush([6], 1)[0]])), 0);
  const duplicate = cards.find((c) => c.id === '1-0-3');
  assert.equal(remainingBomb(row([...four, duplicate])), 0);
  assert.equal(remainingBomb(row(cards.filter((c) => c.special))), 0);
});

test('pass, partial consumption, finishing and multiple bombs preserve correct presence', () => {
  const hand = [...rank(7, 4), ...flush([10, 11, 12, 13, 14])];
  assert.equal(remainingBomb(row(hand)), 1);
  assert.equal(remainingBomb(row(hand, rank(7, 4))), 1);
  assert.equal(remainingBomb(row(hand, [hand[0], hand[4]])), 0);
  assert.equal(remainingBomb(row(hand, hand)), 0);
});

test('physical aliases, card order and private opponent fields cannot affect reserve', () => {
  const hand = [...flush([2, 3, 4, 5, 6]), cards.find((c) => c.id === '1-0-2')];
  const a = row(hand, [hand[0]]),
    b = row([...hand].reverse(), [hand.at(-1)]);
  assert.deepEqual(a, b);
  const old = appendStructure([a, b]);
  const original = structuredClone(old);
  const augmented = appendBomb(old);
  assert.deepEqual(augmented[0], augmented[1]);
  assert.equal(augmented[0].length, BOMB_FEATURE_COUNT);
  assert.equal(augmented[0][222], 1);
  assert.deepEqual(augmented[0].slice(0, 222), old[0]);
  assert.deepEqual(old, original);
  const left = state(hand),
    right = structuredClone(left);
  left.hands[1] = rank(8, 3);
  right.hands[1] = rank(14, 3);
  right.exchanges = [{ private: 'not an input' }];
  const option = legalPlays(hand)[0];
  const lr = features(observation(left, 0), 0, option),
    rr = features(observation(right, 0), 0, option);
  assert.deepEqual(lr, rr);
  assert.equal(remainingBomb(lr), remainingBomb(rr));
});

test('invalid input never silently drops phi or supplies a missing column', () => {
  const good = appendStructure([row(rank(7, 4))])[0];
  for (const bad of [[], good.slice(1), [...good, 1], null])
    assert.throws(() => appendBomb([bad]));
  for (const [index, value] of [
    [52, 0.25],
    [52, 1.5],
    [104, 0.5],
    [0, Infinity],
    [221, NaN],
    [221, -0.01],
    [221, 1.000000001],
  ]) {
    const bad = [...good];
    bad[index] = value;
    assert.throws(() => appendBomb([good, bad]));
  }
  const huge = Array(222).fill(0);
  huge.fill(1, 52, 62);
  assert.throws(() => remainingBomb(huge), /card bound/);
  assert.throws(() => appendBomb([]));
  assert.throws(() => appendBomb(Array(4097).fill(good)));
});

test('bomb dataset preserves source states, labels, rows and phi; matches engine bomb existence', () => {
  const config = { namespace: 'bomb-data-regression', groups: 28, seed: 0 };
  const baseline = [],
    augmented = [];
  const before = generateStructureDataset(config, (group) =>
    baseline.push(group),
  );
  const after = generateBombDataset(config, (group) => augmented.push(group));
  assert.deepEqual(
    {
      ...after,
      featureCount: before.featureCount,
      featureSchema: before.featureSchema,
    },
    before,
  );
  assert.equal(after.featureCount, BOMB_FEATURE_COUNT);
  assert.equal(after.featureSchema, BOMB_SCHEMA);
  for (const [i, group] of augmented.entries()) {
    assert.deepEqual(
      { ...group, rows: group.rows.map((r) => r.slice(0, 222)) },
      baseline[i],
    );
    for (const r of group.rows) {
      assert.equal(r[222], remainingBomb(r.slice(0, 222)));
      const hand = remainingHand(r.slice(0, 221));
      assert.equal(r[222], Number(legalPlays(hand).some((o) => o.play.bomb)));
    }
  }
  const sampled = generateBombRound({ namespace: config.namespace, seed: 0 });
  for (const group of sampled.groups)
    for (const r of group.rows) assert.equal(r.length, 223);
  assert.throws(() => generateBombDataset(config), /emitter/);
  assert.throws(() =>
    generateBombDataset({ ...config, deadline: 1 }, () => {}),
  );
});
