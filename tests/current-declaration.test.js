import test from 'node:test';
import assert from 'node:assert/strict';
import artifact from '../research/declaration-integration/model.json' with { type: 'json' };
import fixtures from '../research/declaration-integration/parity.json' with { type: 'json' };
import { createDeclarationPolicy } from '../research/declaration-current-engine/runtime.js';
import { generateContext } from '../research/declaration-current-engine/generate.mjs';

test('configurable inference preserves the independently checked ensemble arithmetic', () => {
  const policy = createDeclarationPolicy({ ...artifact, threshold: 0 });
  for (const row of fixtures)
    assert.ok(
      Math.abs(policy.predict(row.observation) - row.prediction) < 1e-9,
    );
  for (const invalid of [
    { threshold: NaN },
    { targetScale: 0 },
    { std: Array(182).fill(0) },
    { networks: [] },
    { mean: Array(182).fill(Infinity) },
  ])
    assert.throws(
      () => createDeclarationPolicy({ ...artifact, threshold: 0, ...invalid }),
      TypeError,
    );
});

test('counterfactual generator fixes own information across hidden worlds and uses actual complete-round margins', () => {
  const row = generateContext({
    namespace: 'unit-current-declaration-data',
    split: 'train',
    index: 4,
    worlds: 2,
  });
  assert.equal(row.observation.focalSeat, 4);
  assert.equal(row.observation.ownIds.length, 18);
  assert.equal(row.observation.firstTenIds.length, 10);
  assert.equal(row.features.length, 182);
  assert.equal(row.worlds.length, 2);
  assert.notEqual(row.worlds[0].deckSHA256, row.worlds[1].deckSHA256);
  for (const world of row.worlds) {
    assert.equal(world.call.focalCall, 100);
    assert.equal(world.gain, world.call.margin - world.baseline.margin);
    assert.equal(
      world.call.margin,
      world.call.scores[0] - world.call.scores[1],
    );
    assert.equal(
      world.baseline.margin,
      world.baseline.scores[0] - world.baseline.scores[1],
    );
    assert.ok(world.call.moves > 0 && world.baseline.moves > 0);
  }
  assert.equal(
    row.target,
    row.worlds.reduce((sum, world) => sum + world.gain, 0) / 2,
  );
});
