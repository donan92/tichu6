import test from 'node:test';
import assert from 'node:assert/strict';
import { BASELINE, createChooser } from '../research/day-program/policy.js';
import { chooseStructureOption } from '../src/bot-structure.js';
import { botAction } from '../src/game.js';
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

test('baseline mirrored rounds have zero advantage in every teammate configuration', () => {
  for (const scenario of ['team', 'mixed', 'duo']) {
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

test('mixed and duo matches rotate the intended candidate seats across mirrored teams', () => {
  for (const pair of [0, 1, 2]) {
    for (const scenario of ['team', 'mixed', 'duo']) {
      const calledSeats = [];
      simulatePair({
        namespace: 'unit-day-program-seats',
        pair,
        scenario,
        actionForCandidate(state, seat) {
          if (state.phase === 'grand') calledSeats.push(seat);
          return botAction(state, seat);
        },
      });
      const individualSeats = [2 * pair, 2 * pair + 1];
      const expected = [0, 1, 2, 3, 4, 5].filter((seat) =>
        scenario === 'team'
          ? true
          : scenario === 'mixed'
            ? individualSeats.includes(seat)
            : !individualSeats.includes(seat),
      );
      assert.deepEqual(calledSeats.sort(), expected);
    }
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

test('bounded evaluation chunks preserve global deck IDs and exact paired outcomes', async () => {
  const pool = new ActorPool(2);
  const request = {
    namespace: 'unit-day-program-offset',
    models: [BASELINE],
    pairs: 2,
    pairStart: 9,
    fastHistory: true,
  };
  try {
    const result = await pool.evaluate(request);
    assert.deepEqual(
      result.models[0].map((row) => row.pair),
      [9, 10],
    );
    for (const row of result.models[0])
      assert.deepEqual(
        row,
        simulatePair({
          namespace: request.namespace,
          pair: row.pair,
          parameters: BASELINE,
          fastHistory: true,
        }),
      );
    await assert.rejects(pool.evaluate({ ...request, pairStart: -1 }));
  } finally {
    await pool.close();
  }
});

test('legal declaration stress is mirrored, caller-balanced and separately identified', async () => {
  const pool = new ActorPool(2);
  try {
    for (const declaration of ['small', 'large']) {
      const request = {
        namespace: `unit-call-stress-${declaration}`,
        models: [BASELINE],
        pairs: 6,
        declaration,
        fastHistory: true,
      };
      const result = await pool.evaluate(request);
      for (const row of result.models[0]) {
        const direct = simulatePair({
          namespace: request.namespace,
          pair: row.pair,
          parameters: BASELINE,
          declaration,
        });
        assert.deepEqual(row, direct);
        assert.equal(row.results[0].margin + row.results[1].margin, 0);
        assert.equal(row.results[0].traceSHA256, row.results[1].traceSHA256);
        assert.equal(row.results[0].declaration.seat, row.pair % 6);
        assert.notEqual(
          row.results[0].declaration.callerOnCandidateTeam,
          row.results[1].declaration.callerOnCandidateTeam,
        );
      }
    }
    await assert.rejects(
      pool.evaluate({
        namespace: 'bad',
        models: [BASELINE],
        pairs: 1,
        mode: 'match',
        declaration: 'large',
      }),
    );
    assert.throws(() =>
      simulatePair({
        namespace: 'bad',
        pair: 0,
        parameters: BASELINE,
        declaration: 'unknown',
      }),
    );
    assert.throws(() =>
      simulatePair({
        namespace: 'ignores-declarations',
        pair: 0,
        declaration: 'large',
        actionForCandidate: () => ({ type: 'tichu' }),
      }),
    );
  } finally {
    await pool.close();
  }
});
