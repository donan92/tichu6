import test from 'node:test';
import assert from 'node:assert/strict';
import { deck, legalPlays } from '../src/game.js';
import { chooseStructureOption } from '../src/bot-structure.js';
import {
  chooseCopyAwareOption,
  estimateRemainingTurns,
} from '../research/duplicate-plan/strategy.js';

const cards = deck();
const duplicateRuns = () =>
  cards.filter(
    (card) => card.rank >= 3 && card.rank <= 7 && card.suit === card.rank % 4,
  );

test('remainder recognizes a second straight after the first physical copies are played', () => {
  const hand = duplicateRuns();
  const used = hand
    .filter((card) => card.id.startsWith('0-'))
    .map((card) => card.id);
  assert.equal(hand.length, 10);
  assert.equal(estimateRemainingTurns(hand, legalPlays(hand), used), 1.125);
});

test('all eight rank copies remain two disjoint exactly-four bombs', () => {
  const hand = cards.filter((card) => card.rank === 14);
  const shapes = legalPlays(hand);
  assert.equal(estimateRemainingTurns(hand, shapes, []), 2);
  assert.equal(
    estimateRemainingTurns(
      hand,
      shapes,
      hand.slice(0, 4).map((card) => card.id),
    ),
    1,
  );
});

test('a consumed Phoenix cannot stand in for a missing natural card in a later group', () => {
  const natural = duplicateRuns().filter((card) => card.id.startsWith('0-'));
  const hand = [...natural, cards.find((card) => card.special === 'phoenix')];
  const used = ['phoenix', natural.find((card) => card.rank === 3).id];
  const expected = natural
    .filter((card) => card.rank !== 3)
    .reduce((sum, card) => sum + 1 + (12 - card.rank) * 0.035, 0);
  assert.ok(
    Math.abs(estimateRemainingTurns(hand, legalPlays(hand), used) - expected) <
      1e-12,
  );
});

test('a duplicate straight can answer without spending a high bomb to escape a fictitious fragmented hand', () => {
  const hand = [
    ...duplicateRuns(),
    ...cards.filter((card) => card.rank === 12).slice(0, 4),
  ];
  const shapes = legalPlays(hand);
  const options = legalPlays(hand, {
    kind: 'straight',
    power: 6,
    size: 5,
    bomb: 0,
  });
  const context = { hasTop: true, pilePoints: 10 };
  assert.equal(
    chooseStructureOption(hand, shapes, options, context).play.bomb,
    1,
  );
  assert.equal(
    chooseCopyAwareOption(hand, shapes, options, context).play.bomb,
    0,
  );
  assert.equal(
    chooseCopyAwareOption(hand, shapes, options, context).play.kind,
    'straight',
  );
});
