import test from 'node:test';
import assert from 'node:assert/strict';
import { createCompactPolicy } from '../src/create-compact-bot.ts';
import { createChooser } from '../research/day-program/policy.js';
import { act, botAction } from '../src/game.js';
import { denseChoiceFixtures } from '../research/day-program/dense-choice-fixtures.mjs';
import results from '../research/day-program/compact-wide-results.json' with { type: 'json' };

const selected = results.scenarios.team.find(
  ({ candidate }) =>
    candidate.kind === 'repaired-phenotype-mean' &&
    candidate.seed === 202611292 &&
    candidate.generation === 16,
).candidate;

test('compact finalist adapter preserves exact decisions, captured weights and private-hand boundaries', () => {
  const weights = [...selected.parameters];
  const policy = createCompactPolicy('compact-finalist-test', weights);
  const chooseOption = createChooser(selected.parameters);
  weights.fill(0);
  assert.ok(Object.isFrozen(policy));
  for (const { state, seat } of denseChoiceFixtures()) {
    const before = structuredClone(state);
    for (const allowDeclarations of [false, true]) {
      const expected = botAction(state, seat, {
        chooseOption,
        allowDeclarations,
      });
      assert.deepEqual(
        policy.action(state, seat, { allowDeclarations }),
        expected,
      );
      assert.doesNotThrow(() => act(state, seat, expected));
      assert.deepEqual(state, before);
      const guarded = structuredClone(state);
      guarded.hands = guarded.hands.map((hand, other) =>
        other === seat
          ? hand
          : new Proxy(hand, {
              get(target, key) {
                if (key === 'length') return target.length;
                throw Error('Private hand read');
              },
            }),
      );
      assert.deepEqual(
        policy.action(guarded, seat, { allowDeclarations }),
        expected,
      );
    }
  }
});

test('compact adapter rejects malformed bundled versions and coefficients', () => {
  for (const version of ['', 'bad version', 'x'.repeat(97)])
    assert.throws(
      () => createCompactPolicy(version, selected.parameters),
      TypeError,
    );
  for (const parameters of [
    [],
    Array(9).fill(NaN),
    [...selected.parameters.slice(0, 8), -0.1],
    [...selected.parameters.slice(0, 8), 1.1],
  ])
    assert.throws(() => createCompactPolicy('valid', parameters), TypeError);
});
