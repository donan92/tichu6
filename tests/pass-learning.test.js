import test from 'node:test';
import assert from 'node:assert/strict';
import { act, botAction } from '../src/game.js';
import { BASELINE } from '../research/day-program/policy.js';
import { simulatePair } from '../research/day-program/simulation.mjs';
import { passChoice, passPolicy } from '../research/local/pass-policy.mjs';
import { generatePassChoices } from '../research/local/pass-data.mjs';

function network(passBias = false) {
  const sizes = [401, 256, 128, 64, 1];
  const model = {
    featureVersion: 'day-choice-public-v1',
    mean: Array(401).fill(0),
    scale: Array(401).fill(1),
    layers: sizes.slice(1).map((n, i) => ({
      bias: Array(n).fill(0),
      weight: Array.from({ length: n }, () => Array(sizes[i]).fill(0)),
    })),
  };
  if (passBias) {
    model.layers[0].weight[0][252] = 1;
    for (const layer of model.layers.slice(1)) layer.weight[0][0] = 1;
  }
  return model;
}

test('learned pass preference changes actual action but obeys engine constraints', () => {
  const policy = passPolicy(network(true), network(), BASELINE, 5);
  let changes = 0,
    unavailable = 0;
  const result = simulatePair({
    namespace: 'unit-pass-actions',
    pair: 0,
    fastHistory: true,
    actionForCandidate(s, seat, options) {
      const before = botAction(s, seat, options),
        action = policy(s, seat, options);
      act(s, seat, action);
      if (action.type === 'pass' && before.type === 'play') {
        changes++;
        assert.ok(passChoice(s, seat, before));
      } else if (!passChoice(s, seat, before)) {
        unavailable++;
        assert.deepEqual(action, before);
      }
      return action;
    },
  });
  assert.equal(result.results.length, 2);
  assert.ok(changes > 0 && unavailable > 0);
});

test('neutral pass scores preserve complete baseline trajectory', () => {
  const spec = { namespace: 'unit-pass-neutral', pair: 1, fastHistory: true };
  const actual = simulatePair({
    ...spec,
    actionForCandidate: passPolicy(network(), network(), BASELINE, 5),
  });
  assert.deepEqual(
    actual,
    simulatePair({ ...spec, actionForCandidate: botAction }),
  );
});

test('paired pass data is deterministic, includes unchanged-hand pass features, legal actions and stress calls', () => {
  for (const game of [0, 6, 12, 18, 36, 54]) {
    const args = {
      namespace: 'unit-pass-data',
      game,
      parameters: BASELINE,
      cardBase: network(),
      threshold: 5,
      audit: true,
      fastHistory: true,
    };
    const data = generatePassChoices(args);
    assert.deepEqual(data, generatePassChoices(args));
    assert.equal(data.passContext.caller, game % 6);
    if (game === 54) assert.ok(data.prefixMoves > 0);
    for (const sample of data.samples) {
      assert.equal(sample.rows.length, 2);
      assert.equal(sample.actions[1].type, 'pass');
      assert.equal(sample.rows[1][252], 1);
      assert.deepEqual(
        sample.rows[1].slice(0, 56),
        sample.rows[1].slice(122, 178),
      );
      for (const action of sample.actions)
        act(sample.state, sample.seat, action);
    }
  }
});

test('policy and features ignore hidden card identities and obey wish-pass prohibition', () => {
  const policy = passPolicy(network(true), network(), BASELINE, 5);
  let inspected = 0;
  simulatePair({
    namespace: 'unit-pass-privacy',
    pair: 0,
    fastHistory: true,
    actionForCandidate(s, seat, options) {
      const base = botAction(s, seat, options),
        choice = passChoice(s, seat, base);
      if (choice) {
        const hidden = {
          ...s,
          hands: s.hands.map((hand, i) =>
            i === seat
              ? hand
              : new Proxy(hand, {
                  get(target, key) {
                    if (key === 'length') return target.length;
                    throw Error('Hidden hand read');
                  },
                }),
          ),
        };
        assert.deepEqual(passChoice(hidden, seat, base), choice);
        assert.deepEqual(
          policy(hidden, seat, options),
          policy(s, seat, options),
        );
        // Every offered pass must be accepted by the authoritative engine.
        act(s, seat, { type: 'pass' });
        inspected++;
      }
      return base;
    },
  });
  assert.ok(inspected > 0);
});

test('a fulfillable wish cannot be overridden by a pass-preferring network', () => {
  const policy = passPolicy(network(true), network(), BASELINE, 5);
  let checked = false;
  simulatePair({
    namespace: 'unit-pass-wish',
    pair: 1,
    fastHistory: true,
    actionForCandidate(state, seat, options) {
      const base = botAction(state, seat, options);
      if (!checked && passChoice(state, seat, base)) {
        const card = state.hands[seat].find(
          (c) => base.ids.includes(c.id) && !c.special,
        );
        if (card) {
          const wished = { ...state, wish: card.rank };
          assert.equal(passChoice(wished, seat, base), null);
          const action = policy(wished, seat, options);
          assert.notEqual(action.type, 'pass');
          act(wished, seat, action);
          checked = true;
        }
      }
      return base;
    },
  });
  assert.ok(checked);
});
