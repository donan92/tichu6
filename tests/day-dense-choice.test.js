import test from 'node:test';
import assert from 'node:assert/strict';
import { denseChoiceFixtures } from '../research/day-program/dense-choice-fixtures.mjs';
import { act, botAction, deck, legalPlays } from '../src/game.js';

test('dense hands are reached by real exchanges, cover all seats and accept real bot actions', () => {
  const fixtures = denseChoiceFixtures();
  assert.equal(fixtures.length, 42);
  assert.deepEqual(fixtures, denseChoiceFixtures());
  assert.equal(new Set(fixtures.map((f) => f.id)).size, 42);
  assert.equal(new Set(fixtures.map((f) => f.category)).size, 7);
  for (const fixture of fixtures) {
    const { state, seat } = fixture;
    assert.equal(state.turn, seat);
    assert.equal(state.phase, 'play');
    assert.ok(state.calls.every((c) => c === 0));
    assert.ok(state.exchanges.every((ids) => ids.length === 2));
    assert.ok(state.hands.every((hand) => hand.length === 18));
    assert.deepEqual(
      state.hands
        .flat()
        .map((c) => c.id)
        .sort(),
      deck()
        .map((c) => c.id)
        .sort(),
    );
    assert.equal(fixture.legalOptions, legalPlays(state.hands[seat]).length);
    const action = botAction(state, seat, { allowDeclarations: false });
    assert.equal(action.type, 'play');
    assert.doesNotThrow(() => act(state, seat, action));
  }
  assert.ok(Math.max(...fixtures.map((f) => f.legalOptions)) >= 100);
});
