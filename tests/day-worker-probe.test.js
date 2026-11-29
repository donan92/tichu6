import test from 'node:test';
import assert from 'node:assert/strict';
import { botAction, newGame, startRound, act } from '../src/game.js';
import { BASELINE } from '../research/day-program/policy.js';
import { createWorkerProbe } from '../research/day-program/worker-probe-runtime.mjs';

test('local-only Worker probe returns exact legal actions without mutating fixtures', async () => {
  const state = startRound(newGame());
  const before = structuredClone(state);
  const probe = createWorkerProbe(
    [{ id: 'synthetic', state, seat: 0 }],
    [{ kind: 'compact', parameters: BASELINE }],
  );
  assert.equal(
    probe.fetch(new Request('https://example.com/?policy=0')).status,
    403,
  );
  for (const policy of ['-1', '1', 'NaN', '0.5'])
    assert.equal(
      probe.fetch(new Request(`http://localhost/?policy=${policy}`)).status,
      400,
    );
  for (let repeat = 0; repeat < 2; repeat++) {
    const response = probe.fetch(new Request('http://127.0.0.1/?policy=0'));
    assert.equal(response.status, 200);
    const result = await response.json();
    assert.equal(result.cold, repeat === 0);
    assert.deepEqual(result.rows[0].action, botAction(state, 0));
    assert.ok(result.rows[0].elapsedMs >= 0);
    assert.doesNotThrow(() => act(state, 0, result.rows[0].action));
    assert.deepEqual(state, before);
  }
});
