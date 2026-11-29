import test from 'node:test';
import assert from 'node:assert/strict';
import { createBundledNeuralPolicy } from '../src/create-neural-bot.ts';
import { packNetwork } from '../scripts/pack-bot-network.mjs';
import { neuralPolicy } from '../research/day-program/neural-policy.js';
import { BASELINE } from '../research/day-program/policy.js';
import { denseChoiceFixtures } from '../research/day-program/dense-choice-fixtures.mjs';
import { deck, newGame, startRound, act } from '../src/game.js';
import { GameExecutor } from '../server/game/executor.ts';

function network() {
  const sizes = [401, 256, 128, 64, 1];
  return {
    featureVersion: 'day-choice-public-v1',
    mean: Array(401).fill(0),
    scale: Array(401).fill(1),
    layers: sizes.slice(1).map((size, layer) => ({
      bias: Array.from({ length: size }, (_, i) => (i % 7) / 64),
      weight: Array.from({ length: size }, (_, i) =>
        Array.from(
          { length: sizes[layer] },
          (_, j) => (((i * 13 + j * 7) % 17) - 8) / 1024,
        ),
      ),
    })),
  };
}

test('bundled adapter preserves raw-policy decisions, legality and caller permissions', () => {
  const model = network();
  for (const declarations of [undefined, { large: 3.5, small: 7 }]) {
    const reference = neuralPolicy(model, BASELINE, 10, declarations);
    const policy = createBundledNeuralPolicy({
      version: 'adapter-engineering-v1',
      packed: packNetwork(model).artifact,
      parameters: BASELINE,
      threshold: 10,
      declarations,
    });
    assert.ok(Object.isFrozen(policy));
    const fixtures = denseChoiceFixtures();
    fixtures.push({ state: startRound(newGame(), deck()), seat: 0 });
    for (const { state, seat } of fixtures) {
      const before = structuredClone(state);
      for (const allowDeclarations of [false, true]) {
        const action = policy.action(state, seat, { allowDeclarations });
        assert.deepEqual(action, reference(state, seat, { allowDeclarations }));
        assert.doesNotThrow(() => act(structuredClone(state), seat, action));
        if (!allowDeclarations) {
          assert.notEqual(action.type, 'tichu');
          if (action.type === 'grand') assert.equal(action.call, false);
        }
      }
      assert.deepEqual(state, before);
    }
  }
});

test('bundled configuration is captured and executor caches retain declaration permissions', async () => {
  const specification = {
    version: 'adapter-engineering-v2',
    packed: packNetwork(network()).artifact,
    parameters: [...BASELINE],
    threshold: 10,
    declarations: { large: 0, small: 0 },
  };
  const policy = createBundledNeuralPolicy(specification);
  const strength = (c) =>
    c.special === 'dragon' ? 100 : c.special === 'phoenix' ? 99 : c.rank;
  const state = startRound(
    newGame(),
    deck().toSorted((a, b) => strength(b) - strength(a)),
  );
  const original = policy.action(state, 0);
  assert.deepEqual(original, { type: 'grand', call: true });
  specification.version = 'changed';
  specification.packed.data = '';
  specification.parameters.fill(NaN);
  specification.declarations.large = 20;
  assert.equal(policy.version, 'adapter-engineering-v2');
  assert.deepEqual(policy.action(state, 0), original);
  const executor = new GameExecutor(undefined, policy);
  assert.deepEqual(await executor.bot('adapter', state, 0), original);
  assert.deepEqual(
    await executor.bot('adapter', state, 0, { allowDeclarations: false }),
    { type: 'grand', call: false },
  );
  assert.deepEqual(await executor.bot('adapter', state, 0), original);
  assert.throws(
    () =>
      createBundledNeuralPolicy({
        ...specification,
        version: 'unsafe version',
      }),
    /version/,
  );
});
