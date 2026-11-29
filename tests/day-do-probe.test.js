import test from 'node:test';
import assert from 'node:assert/strict';
import { createRoomEngineProbe } from '../research/day-program/do-probe-runtime.mjs';
import { BASELINE } from '../research/day-program/policy.js';
import { deck, newGame, startRound } from '../src/game.js';
import { packNetwork } from '../scripts/pack-bot-network.mjs';

function specification() {
  const sizes = [401, 256, 128, 64, 1];
  return {
    id: 'probe-test',
    parameters: BASELINE,
    threshold: 10,
    model: {
      featureVersion: 'day-choice-public-v1',
      mean: Array(401).fill(0),
      scale: Array(401).fill(1),
      layers: sizes.slice(1).map((size, i) => ({
        bias: Array(size).fill(0),
        weight: Array.from({ length: size }, () => Array(sizes[i]).fill(0)),
      })),
    },
  };
}
function binding(Engine) {
  const stores = new Map(),
    instances = new Map();
  return {
    restart: () => instances.clear(),
    idFromName: (id) => id,
    get(id) {
      if (!instances.has(id)) {
        const values = stores.get(id) ?? new Map();
        stores.set(id, values);
        const storage = {
          get: async (key) => structuredClone(values.get(key)),
          put: async (key, value) => values.set(key, structuredClone(value)),
          getAlarm: async () => null,
          setAlarm: async () => {},
          deleteAll: async () => values.clear(),
        };
        instances.set(
          id,
          new Engine({ storage, blockConcurrencyWhile: (fn) => fn() }),
        );
      }
      return {
        fetch: (url, init) => instances.get(id).fetch(new Request(url, init)),
      };
    },
  };
}

for (const representation of ['plain', 'packed', 'compact'])
  test(`real-engine ${representation} probe observes permission caches and restart retries without writing its own state`, async () => {
    const strength = (card) =>
      card.special === 'dragon'
        ? 100
        : card.special === 'phoenix'
          ? 99
          : card.rank;
    const grand = startRound(
      newGame(),
      deck().toSorted((a, b) => strength(b) - strength(a)),
    );
    const fixtures = [
      { state: grand, seat: 0 },
      { state: newGame(), seat: 0 },
    ];
    const before = structuredClone(fixtures);
    const spec = specification();
    if (representation === 'compact') {
      delete spec.model;
      delete spec.threshold;
      spec.kind = 'compact';
    }
    if (representation === 'packed') {
      spec.packed = packNetwork(spec.model).artifact;
      assert.throws(() => createRoomEngineProbe(fixtures, spec), /Exactly one/);
      delete spec.model;
    }
    const probe = createRoomEngineProbe(fixtures, spec);
    const env = {
      CANDIDATE: binding(probe.CandidateEngine),
      INCUMBENT: binding(probe.IncumbentEngine),
    };
    const request = async (operation, allow = true, fixture = 0) => {
      const response = await probe.worker.fetch(
        new Request(
          `http://localhost/?fixture=${fixture}&policy=candidate&operation=${operation}&allow=${allow}`,
        ),
        env,
      );
      assert.equal(response.status, 200);
      return response.json();
    };
    assert.equal(
      (await probe.worker.fetch(new Request('https://example.com/'), env))
        .status,
      403,
    );
    assert.equal(
      (
        await probe.worker.fetch(
          new Request('http://localhost/?fixture=999'),
          env,
        )
      ).status,
      400,
    );
    const first = await request('transition');
    assert.equal(first.action.call, true);
    assert.equal(first.observations[0].cold, true);
    assert.equal(first.observations[0].inferenceCalls, 1);
    const repeat = await request('transition');
    assert.deepEqual(repeat.state, first.state);
    assert.ok(
      repeat.observations.every(
        (o) => !o.cold && o.inferenceCalls === 0 && o.before === o.after,
      ),
    );
    const declined = await request('transition', false);
    assert.equal(declined.action.call, false);
    assert.equal(declined.observations[0].inferenceCalls, 1);
    const invalid = await request('invalid');
    assert.ok(invalid.error);
    assert.equal(invalid.observations[0].before, invalid.observations[0].after);
    const deal = await request('start', false, 1);
    assert.equal(deal.state.phase, 'grand');
    env.CANDIDATE.restart();
    const restored = await request('transition', false);
    assert.deepEqual(restored.state, declined.state);
    assert.equal(restored.observations[0].cold, true);
    assert.ok(
      restored.observations.every((o) => o.before && o.before === o.after),
    );
    const redeal = await request('start', false, 1);
    assert.deepEqual(redeal.state, deal.state);
    assert.equal(redeal.observations[0].cold, true);
    assert.equal(redeal.observations[0].before, redeal.observations[0].after);
    assert.deepEqual(fixtures, before);
  });
