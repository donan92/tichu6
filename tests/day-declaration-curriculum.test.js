import test from 'node:test';
import assert from 'node:assert/strict';
import { act, botAction, team } from '../src/game.js';
import { BASELINE } from '../research/day-program/policy.js';
import {
  generateChoices,
  nextSeat,
} from '../research/day-program/choice-data.mjs';

const request = {
  namespace: 'unit-declaration-curriculum',
  parameters: BASELINE,
  audit: true,
  curriculum: 'declaration-v1',
};

test('declaration stress games use one legal caller and balance all six roles', () => {
  const categories = new Set();
  for (let game = 0; game < 12; game++) {
    const result = generateChoices({ ...request, game });
    const call = result.declaration;
    assert.equal(call.seat, game % 6);
    assert.equal(call.kind, game < 6 ? 'small' : 'large');
    assert.equal(call.played, false);
    assert.equal(call.phase, game < 6 ? 'exchange' : 'grand');
    assert.equal(new Set(call.visibleIds).size, game < 6 ? 18 : 10);
    assert.ok(result.samples.length > 0 && result.samples.length <= 6);
    for (const sample of result.samples) {
      categories.add(sample.category);
      assert.equal(sample.state.calls.filter(Boolean).length, 1);
      assert.equal(sample.state.calls[call.seat], game < 6 ? 100 : 200);
      const relative =
        sample.seat === call.seat
          ? 'own'
          : team(sample.seat) === team(call.seat)
            ? 'teammate'
            : 'opponent';
      assert.equal(sample.category, `${call.kind}-${relative}`);
      if (game >= 6)
        assert.deepEqual(call.visibleIds, sample.state.first[call.seat]);
    }
    if (game === 0 || game === 6) {
      assert.deepEqual(
        JSON.parse(
          JSON.stringify(
            generateChoices({ ...request, game, fastHistory: true }),
            (key, value) => (key === 'trickHistory' ? undefined : value),
          ),
        ),
        JSON.parse(
          JSON.stringify(result, (key, value) =>
            key === 'trickHistory' ? undefined : value,
          ),
        ),
      );
      // Re-run all alternatives in an independently driven real-engine continuation.
      const sample = result.samples[0];
      for (let i = 0; i < sample.actions.length; i++) {
        let state = act(sample.state, sample.seat, sample.actions[i]);
        while (!['roundEnd', 'matchEnd'].includes(state.phase)) {
          const seat = nextSeat(state);
          state = act(
            state,
            seat,
            botAction(state, seat, { allowDeclarations: false }),
          );
        }
        assert.equal(
          sample.outcomes[i].margin,
          state.delta[team(sample.seat)] - state.delta[1 - team(sample.seat)],
        );
      }
    }
  }
  assert.equal(categories.size, 6);
});

test('curriculum preserves real later-round score context and rejects unknown modes', () => {
  const result = generateChoices({ ...request, game: 198 });
  assert.ok(result.prefixMoves > 0);
  assert.ok(result.samples.every((sample) => sample.round === 2));
  assert.throws(() =>
    generateChoices({ ...request, game: 0, curriculum: 'unknown' }),
  );
});
