import test from 'node:test';
import assert from 'node:assert/strict';
import { botPolicy } from '../src/bot-policy.ts';
import {
  newGame,
  startRound,
  deck,
  botAction,
  BOT_POLICY_VERSION,
} from '../src/game.js';
import { GameExecutor } from '../server/game/executor.ts';
import { RoomEngine } from '../server/game/room-engine.ts';

test('application policy preserves declaration decisions and disabled human declarations', () => {
  assert.equal(botPolicy.version, 'neural-choice-4027ff645df1fc5d-t10-v1');
  assert.notEqual(botPolicy.version, BOT_POLICY_VERSION);
  assert.ok(Object.isFrozen(botPolicy));
  const state = startRound(newGame(), deck());
  for (const allowDeclarations of [true, false])
    for (let seat = 0; seat < 6; seat++)
      assert.deepEqual(
        botPolicy.action(state, seat, { allowDeclarations }),
        botAction(state, seat, { allowDeclarations }),
      );
});

test('internal policy injection reaches isolated and fallback execution with permission-sensitive caches', async () => {
  for (const remote of [false, true]) {
    let decisions = 0,
      writes = 0;
    const policy = Object.freeze({
      version: 'integration-candidate-v1',
      action(_state, seat, options) {
        decisions++;
        return {
          type: 'grand',
          call: seat === 0 && options.allowDeclarations !== false,
        };
      },
    });
    const actor = new RoomEngine(
      {
        blockConcurrencyWhile: async (fn) => fn(),
        storage: {
          get: async () => undefined,
          put: async () => {
            writes++;
          },
          getAlarm: async () => null,
          setAlarm: async () => {},
        },
      },
      undefined,
      policy,
    );
    const namespace = {
      idFromName: (x) => x,
      get: () => ({
        fetch: (url, init) => actor.fetch(new Request(url, init)),
      }),
    };
    const executor = new GameExecutor(remote ? namespace : undefined, policy);
    const state = startRound(newGame(), deck());
    const original = structuredClone(state);
    assert.deepEqual(await executor.bot('a', state, 0), {
      type: 'grand',
      call: true,
    });
    assert.deepEqual(await executor.bot('a', state, 0), {
      type: 'grand',
      call: true,
    });
    assert.equal(decisions, 1);
    assert.deepEqual(
      await executor.bot('a', state, 0, { allowDeclarations: false }),
      { type: 'grand', call: false },
    );
    assert.equal(decisions, 2);
    assert.equal(
      writes,
      0,
      'pure policy queries must not overwrite durable transition retries',
    );
    assert.deepEqual(state, original);
    assert.equal(executor.policy.version, policy.version);
    if (remote) {
      const response = await actor.fetch(
        new Request('https://internal/bot', {
          method: 'POST',
          body: JSON.stringify({
            operation: 'bot',
            state,
            seat: 0,
            allowDeclarations: false,
            policy: { version: 'untrusted', action: 'declare' },
          }),
        }),
      );
      assert.deepEqual(await response.json(), {
        action: { type: 'grand', call: false },
      });
    }
  }
});
