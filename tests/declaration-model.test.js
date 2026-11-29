import test from 'node:test';
import assert from 'node:assert/strict';
import fixtures from '../research/declaration-integration/parity.json' with { type: 'json' };
import artifact from '../research/declaration-integration/model.json' with { type: 'json' };
import {
  declarationFeatures,
  predictSmallDeclaration,
  learnedSmallAction,
} from '../research/declaration-integration/model.js';
import { deck, newGame, startRound, act } from '../src/game.js';

test('portable declaration ensemble matches the frozen PyTorch encoder and float64 inference', () => {
  assert.equal(artifact.networks.length, 2);
  for (const network of artifact.networks) {
    let width = 182,
      parameters = 0;
    for (const [index, height] of [32, 16, 1].entries()) {
      assert.equal(network[index].weight.length, height);
      assert.equal(network[index].bias.length, height);
      for (const row of network[index].weight) {
        assert.equal(row.length, width);
        assert.ok(row.every(Number.isFinite));
      }
      assert.ok(network[index].bias.every(Number.isFinite));
      parameters += (width + 1) * height;
      width = height;
    }
    assert.equal(parameters, 6401);
  }
  assert.equal(artifact.mean.length, 182);
  assert.equal(artifact.std.length, 182);
  assert.ok(artifact.std.every((x) => Number.isFinite(x) && x > 0));
  for (const { observation, features, prediction } of fixtures) {
    assert.deepEqual(declarationFeatures(observation), features);
    const actual = predictSmallDeclaration(observation);
    assert.ok(
      Math.abs(actual - prediction) < 1e-9,
      `${actual} != ${prediction}`,
    );
    assert.equal(actual > 0, prediction > 0);
    assert.equal(
      predictSmallDeclaration({
        ...observation,
        ownIds: [...observation.ownIds].reverse(),
      }),
      actual,
    );
  }
});

test('model input rejects unknown, repeated, incomplete and unrevealed card sets', () => {
  const { observation } = fixtures[0];
  for (const replacement of [
    { focalSeat: 6 },
    { focalSeat: 0.5 },
    { ownIds: observation.ownIds.slice(0, 10) },
    { ownIds: Array(18).fill(observation.ownIds[0]) },
    { firstTenIds: Array(10).fill('hidden') },
    {
      firstTenIds: deck()
        .filter((c) => !observation.ownIds.includes(c.id))
        .slice(0, 10)
        .map((c) => c.id),
    },
  ])
    assert.throws(
      () => predictSmallDeclaration({ ...observation, ...replacement }),
      TypeError,
    );
});

test('candidate respects timing and calls and does not read other hands or exchange contents', () => {
  const fixture = fixtures.find((row) => row.prediction > 0);
  assert.ok(fixture);
  const { ownIds, firstTenIds, focalSeat: seat } = fixture.observation;
  const own = new Set(ownIds),
    first = new Set(firstTenIds);
  let state = startRound(newGame(), deck());
  for (let i = 0; i < 6; i++)
    state = act(state, i, { type: 'grand', call: false });
  state.hands[seat] = deck().filter((c) => own.has(c.id));
  state.first[seat] = [...first];
  assert.deepEqual(learnedSmallAction(state, seat), { type: 'tichu' });
  for (let i = 0; i < 6; i++)
    if (i !== seat) {
      Object.defineProperty(state.hands, i, {
        get() {
          throw Error('Hidden hand access');
        },
      });
      Object.defineProperty(state.exchanges, i, {
        get() {
          throw Error('Hidden exchange access');
        },
      });
    }
  assert.deepEqual(learnedSmallAction(state, seat), { type: 'tichu' });
  for (const phase of ['grand', 'play', 'trick', 'roundEnd', 'matchEnd'])
    assert.equal(learnedSmallAction({ ...state, phase }, seat), null);
  state.calls[(seat + 1) % 6] = 200;
  assert.equal(learnedSmallAction(state, seat), null);
  state.calls[(seat + 1) % 6] = 0;
  state.exchanges[seat] = ['sent'];
  assert.equal(learnedSmallAction(state, seat), null);
});
