import test from 'node:test';
import assert from 'node:assert/strict';
import { act, botAction, newGame, startRound } from '../src/game.js';
import { deal, observation } from '../research/day/experiment.mjs';
import { features, optionsFor } from '../research/dmc/policy.mjs';
import {
  CALL_SCENARIOS,
  callScenario,
  scenarioDeclaration,
  callRole,
} from '../research/torch/call-scenarios.mjs';

test('declaration curriculum covers both team orientations and mixed partners', () => {
  for (const side of [0, 1]) {
    assert.equal(
      new Set(
        Array.from({ length: 7 }, (_, seed) => callScenario(seed, side).name),
      ).size,
      7,
    );
    for (let seed = 1; seed < 7; seed++) {
      const scenario = callScenario(seed, side);
      assert.equal(
        scenario.points,
        scenario.name.endsWith('large') ? 200 : 100,
      );
      assert.equal(
        scenario.caller,
        scenario.name.startsWith('self')
          ? side
          : scenario.name.startsWith('partner')
            ? side + 4
            : 1 - side,
      );
    }
  }
  assert.throws(() => callScenario(-1));
  assert.throws(() => callScenario(1, 2));
});

test('declaration decisions never inspect the hidden final eight or another hand', () => {
  const state = new Proxy(
    {
      phase: 'grand',
      calls: [0, 0, 0, 0, 0, 0],
      played: [false, false, false, false, false, false],
    },
    {
      get(target, key) {
        assert.ok(
          ['phase', 'calls', 'played'].includes(key),
          `Private field read: ${String(key)}`,
        );
        return target[key];
      },
    },
  );
  assert.deepEqual(scenarioDeclaration(state, 0, callScenario(3, 0)), {
    type: 'grand',
    call: true,
  });
  assert.deepEqual(scenarioDeclaration(state, 0, callScenario(1, 0)), {
    type: 'grand',
    call: false,
  });
  assert.equal(scenarioDeclaration(state, 2, callScenario(3, 0)), null);
});

test('Small is only forced before the first play and Large only in initial phase', () => {
  const s = {
    phase: 'play',
    calls: Array(6).fill(0),
    played: Array(6).fill(false),
  };
  const small = callScenario(1, 0),
    large = callScenario(3, 0);
  assert.deepEqual(scenarioDeclaration(s, 0, small), { type: 'tichu' });
  assert.equal(scenarioDeclaration(s, 0, large), null);
  s.played[0] = true;
  assert.equal(scenarioDeclaration(s, 0, small), null);
  s.played[0] = false;
  s.calls[0] = 200;
  assert.equal(scenarioDeclaration(s, 0, small), null);
});

test('all call scenarios finish real rounds with visible role/amount and caller-only success', () => {
  const roles = new Set(),
    amounts = new Set();
  for (const side of [0, 1])
    for (let seed = 0; seed < CALL_SCENARIOS.length; seed++) {
      const scenario = callScenario(seed, side);
      let s = startRound(newGame(), deal('unit-call-curriculum', seed));
      let moves = 0;
      while (!['roundEnd', 'matchEnd'].includes(s.phase)) {
        assert.ok(++moves < 2000);
        const seat =
          s.phase === 'grand'
            ? s.ready.findIndex((x) => !x)
            : s.phase === 'exchange'
              ? s.exchanges.findIndex((x) => !x)
              : s.phase === 'trick'
                ? s.last
                : s.turn;
        const forced = scenarioDeclaration(s, seat, scenario);
        if (s.phase === 'play' && !forced) {
          roles.add(callRole(s, seat));
          const visible = observation(s, seat);
          assert.ok(
            visible.hands.every(
              (hand, i) => i === seat || hand.every((card) => card === null),
            ),
          );
          const row = features(visible, seat, optionsFor(visible, seat)[0]);
          assert.deepEqual(
            row.slice(114, 120),
            Array.from({ length: 6 }, (_, i) => s.calls[(seat + i) % 6] / 200),
          );
          for (const value of row.slice(114, 120)) amounts.add(value);
        }
        s = act(s, seat, forced ?? botAction(s, seat));
      }
      if (scenario.name === 'none') assert.deepEqual(s.callResults, []);
      else {
        assert.equal(s.callResults.length, 1);
        const outcome = s.callResults[0];
        assert.equal(outcome.seat, scenario.caller);
        assert.equal(outcome.call, scenario.points);
        assert.equal(outcome.success, s.finish[0] === scenario.caller);
        assert.equal(
          outcome.delta,
          (outcome.success ? 1 : -1) * scenario.points,
        );
      }
    }
  assert.deepEqual(roles, new Set(['none', 'self', 'partner', 'opponent']));
  assert.deepEqual(amounts, new Set([0, 0.5, 1]));
});
