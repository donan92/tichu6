import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { botPolicy, botPolicySpecification } from '../src/bot-policy.ts';
import { denseChoiceFixtures } from '../research/day-program/dense-choice-fixtures.mjs';
import expected from './fixtures/shipping-neural-actions.json' with { type: 'json' };
import { act } from '../src/game.js';

test('shipping artifact and chooser settings match the independently replicated student', () => {
  assert.equal(
    createHash('sha256')
      .update(JSON.stringify(botPolicySpecification.packed))
      .digest('hex'),
    '240118dc36af81214a86e021cd6e3c50a784819fec74b58ca8ecc1eed329134c',
  );
  assert.deepEqual(botPolicySpecification.parameters, expected.parameters);
  assert.equal(botPolicySpecification.threshold, expected.threshold);
  assert.equal(botPolicySpecification.declarations, undefined);
  assert.ok(Object.isFrozen(botPolicySpecification));
  assert.ok(Object.isFrozen(botPolicySpecification.parameters));
});

test('application decisions match frozen raw-student goldens without hidden-hand reads', () => {
  const fixtures = denseChoiceFixtures();
  assert.equal(fixtures.length, expected.rows.length);
  for (const [index, { id, state, seat }] of fixtures.entries()) {
    const golden = expected.rows[index];
    assert.equal(id, golden.id);
    for (const [permissionIndex, allowDeclarations] of [
      false,
      true,
    ].entries()) {
      const before = structuredClone(state);
      const action = botPolicy.action(state, seat, { allowDeclarations });
      assert.deepEqual(action, golden.actions[permissionIndex]);
      assert.doesNotThrow(() => act(structuredClone(state), seat, action));
      assert.deepEqual(state, before);
      // A policy may use public hand sizes, never another player's card values.
      const guarded = structuredClone(state);
      guarded.hands = guarded.hands.map((hand, other) =>
        other === seat
          ? hand
          : new Proxy(hand, {
              get(target, key) {
                if (key === 'length') return target.length;
                throw new Error('Private hand read');
              },
            }),
      );
      assert.deepEqual(
        botPolicy.action(guarded, seat, { allowDeclarations }),
        action,
      );
    }
  }
});
