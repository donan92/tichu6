import test from 'node:test';
import assert from 'node:assert/strict';
import { act, botAction } from '../src/game.js';
import { simulatePair } from '../research/day-program/simulation.mjs';
import {
  alternatives,
  declarationForPair,
  explorePair,
  finishBranch,
  summarize,
} from '../research/local/action-opportunity.mjs';

test('alternative enumeration preserves trajectory and engine legality', () => {
  const spec = {
    namespace: 'test-opportunity-legality',
    pair: 2,
    fastHistory: true,
  };
  const expected = simulatePair({ ...spec, actionForCandidate: botAction });
  let checked = 0;
  const actual = simulatePair({
    ...spec,
    actionForCandidate(state, seat, options) {
      const baseline = botAction(state, seat, options);
      const snapshot = JSON.stringify(state);
      for (const choice of alternatives(state, seat, baseline, options)) {
        act(state, seat, choice.action);
        checked++;
      }
      assert.equal(JSON.stringify(state), snapshot);
      return baseline;
    },
  });
  assert.deepEqual(actual, expected);
  assert.ok(checked > 0);
});

test('bounded deterministic rollouts keep declaration strata separate', () => {
  const rows = [0, 6, 12].map((pair) =>
    explorePair({
      namespace: 'test-opportunity-rollouts',
      pair,
      policy: botAction,
    }),
  );
  assert.deepEqual(
    rows[0],
    explorePair({
      namespace: 'test-opportunity-rollouts',
      pair: 0,
      policy: botAction,
    }),
  );
  for (const row of rows) {
    assert.ok(row.rows.length <= 4);
    for (const sample of row.rows) {
      assert.equal(
        sample.delta,
        sample.alternative.margin - sample.reference.margin,
      );
      assert.ok(Number.isFinite(sample.delta));
    }
  }
  const report = summarize(rows);
  assert.equal(report.sourceRounds, 6);
  assert.equal(Object.keys(report.groups).length, 6);
  assert.equal(report.deploymentAuthorized, false);
  assert.throws(
    () =>
      explorePair({
        namespace: 'expired',
        pair: 0,
        policy: botAction,
        deadline: 0,
      }),
    /deadline/,
  );
});

test('identical counterfactual actions return identical team outcomes', () => {
  let captured;
  simulatePair({
    namespace: 'test-identical-branches',
    pair: 0,
    fastHistory: true,
    actionForCandidate(s, seat, options) {
      const action = botAction(s, seat, options);
      if (!captured && s.phase === 'play') captured = { s, seat, action };
      return action;
    },
  });
  const { s, seat, action } = captured;
  assert.deepEqual(
    finishBranch(s, seat, action, botAction),
    finishBranch(s, seat, action, botAction),
  );
});

test('declaration stress crosses every caller seat rather than confounding seats', () => {
  for (const kind of ['small', 'large']) {
    const seats = new Set();
    for (let pair = 0; pair < 18; pair++) {
      if (declarationForPair(pair) === kind) seats.add(pair % 6);
    }
    assert.deepEqual([...seats], [0, 1, 2, 3, 4, 5]);
  }
});

test('alternative enumeration does not depend on other players card identities', () => {
  let checked = false;
  simulatePair({
    namespace: 'test-opportunity-hidden-invariance',
    pair: 0,
    fastHistory: true,
    actionForCandidate(state, seat, options) {
      const baseline = botAction(state, seat, options);
      if (
        !checked &&
        state.phase === 'play' &&
        alternatives(state, seat, baseline, options).length
      ) {
        const changed = structuredClone(state);
        const cards = changed.hands
          .flatMap((h, i) => (i === seat ? [] : h))
          .reverse();
        let cursor = 0;
        changed.hands = changed.hands.map((h, i) => {
          if (i === seat) return h;
          const result = cards.slice(cursor, cursor + h.length);
          cursor += h.length;
          return result;
        });
        assert.deepEqual(
          alternatives(changed, seat, baseline, options),
          alternatives(state, seat, baseline, options),
        );
        checked = true;
      }
      return baseline;
    },
  });
  assert.ok(checked);
});
