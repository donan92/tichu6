import test from 'node:test';
import assert from 'node:assert/strict';
import { BASELINE, createChooser } from '../research/day-program/policy.js';
import { chooseStructureOption } from '../src/bot-structure.js';
import { simulatePair } from '../research/day-program/simulation.mjs';
import { ActorPool } from '../research/day-program/pool.mjs';

test('the exact initializer retains the actual incumbent selector and rejects invalid models', () => {
  assert.equal(createChooser(BASELINE), chooseStructureOption);
  for (const model of [
    [],
    BASELINE.map(() => NaN),
    [...BASELINE.slice(0, 8), -0.1],
    [...BASELINE.slice(0, 8), 1.1],
  ])
    assert.throws(() => createChooser(model), TypeError);
});

test('baseline mirrored rounds have zero advantage, including both team configurations', () => {
  for (const scenario of ['team', 'mixed']) {
    const pair = simulatePair({
      namespace: 'unit-day-program',
      pair: 1,
      parameters: BASELINE,
      scenario,
    });
    assert.equal(pair.results[0].margin + pair.results[1].margin, 0);
    assert.equal(pair.results[0].traceSHA256, pair.results[1].traceSHA256);
  }
});

test('parallel actors reproduce direct authoritative engine results', async () => {
  const pool = new ActorPool(2);
  try {
    const request = {
      namespace: 'unit-day-program-pool',
      models: [BASELINE, [...BASELINE.slice(0, 8), 0.5]],
      pairs: 2,
    };
    const result = await pool.evaluate(request);
    for (let model = 0; model < 2; model++)
      for (let pair = 0; pair < 2; pair++)
        assert.deepEqual(
          result.models[model][pair],
          simulatePair({
            namespace: request.namespace,
            parameters: request.models[model],
            pair,
          }),
        );
    assert.ok(result.peakRss > 0 && result.elapsedMs > 0);
  } finally {
    await pool.close();
  }
});
