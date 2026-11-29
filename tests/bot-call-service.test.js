import test from 'node:test';
import assert from 'node:assert/strict';
import { GameService } from '../server/game/game.service.ts';
import { RoomRepository } from '../server/persistence/room.repository.ts';
import { GameRoom } from '../server/legacy-game-room.js';
import { GameExecutor } from '../server/game/executor.ts';
import { RoomEngine } from '../server/game/room-engine.ts';
import { deck, newGame, startRound } from '../src/game.js';

function strongState(phase = 'play') {
  const cards = deck();
  const rank = (value) =>
    cards.filter((c) => !c.special && c.rank === value).slice(0, 4);
  const hand = [
    ...rank(14),
    ...rank(13),
    cards.find((c) => c.special === 'dragon'),
    cards.find((c) => c.special === 'phoenix'),
    ...rank(12),
    ...rank(11),
  ];
  const ids = new Set(hand.map((c) => c.id));
  const state = startRound(newGame(), [
    ...hand,
    ...cards.filter((c) => !ids.has(c.id)),
  ]);
  if (phase === 'play') {
    state.phase = 'play';
    state.ready.fill(true);
    state.exchanges = state.hands.map((h) => h.slice(0, 2).map((c) => c.id));
    state.turn = 0;
  }
  return state;
}

function memoryStorage() {
  const values = new Map();
  return {
    async get(key) {
      return structuredClone(values.get(key));
    },
    async put(key, value) {
      for (const [k, v] of Object.entries(
        typeof key === 'string' ? { [key]: value } : key,
      ))
        values.set(k, structuredClone(v));
    },
    async setAlarm() {},
    async getAlarm() {
      return null;
    },
    async deleteAll() {
      values.clear();
    },
  };
}

function serviceFixture(member, phase = 'play', executor) {
  const now = Date.now();
  const repository = new RoomRepository(memoryStorage());
  const room = {
    id: 'test-room',
    title: 'test',
    state: strongState(phase),
    members: [member, ...Array.from({ length: 5 }, () => ({ hash: 'human' }))],
    lastActive: now,
    lastProgress: now,
  };
  repository.data.rooms[room.id] = room;
  const connections = { online: () => [false, true, true, true, true, true] };
  return {
    now,
    room,
    repository,
    connections,
    service: new GameService(repository, connections, executor),
  };
}

test('isolated engine queries cache declaration permission separately and protect human takeovers', async () => {
  const actor = new RoomEngine({
    storage: memoryStorage(),
    blockConcurrencyWhile: async (fn) => fn(),
  });
  let requests = 0;
  const executor = new GameExecutor({
    idFromName: (id) => id,
    get: () => ({
      fetch: async (url, init) => {
        requests++;
        return actor.fetch(new Request(url, init));
      },
    }),
  });
  const state = strongState();
  assert.equal((await executor.bot('same', state, 0)).type, 'tichu');
  assert.equal((await executor.bot('same', state, 0)).type, 'tichu');
  assert.equal(requests, 1);
  assert.equal(
    (await executor.bot('same', state, 0, { allowDeclarations: false })).type,
    'play',
  );
  assert.equal(requests, 2);
  assert.equal(
    (await executor.bot('same', state, 0, { allowDeclarations: true })).type,
    'tichu',
  );
  assert.equal(requests, 3);
  for (const member of [{ bot: true }, { hash: 'human', idle: true }]) {
    const f = serviceFixture(member, 'play', executor);
    await f.service.advanceBots(f.now);
    assert.equal(f.room.state.calls[0], member.bot ? 100 : 0);
  }
  const rejected = await (
    await actor.fetch(
      new Request('https://room-engine/transition', {
        method: 'POST',
        body: JSON.stringify({
          operation: 'bot',
          state,
          seat: 0,
          allowDeclarations: 'false',
        }),
      }),
    )
  ).json();
  assert.equal(rejected.error.code, 'error.invalidRequest');
});

test('a real bot persists a small call and plays on its following scheduler step', async () => {
  const f = serviceFixture({ bot: true });
  const before = structuredClone(f.room.state);
  await f.service.advanceBots(f.now);
  const declared = f.room.state;
  assert.equal(declared.calls[0], 100);
  assert.equal(declared.played[0], false);
  assert.equal(declared.turn, 0);
  assert.deepEqual(declared.hands, before.hands);
  assert.equal(declared.revision, before.revision + 1);
  assert.equal(
    declared.log.filter((entry) => entry.code === 'log.tichu').length,
    1,
  );

  await f.repository.save();
  const restored = new RoomRepository(f.repository.storage);
  await restored.load(f.now);
  const room = restored.data.rooms[f.room.id];
  assert.equal(room.state.calls[0], 100);
  assert.deepEqual(room.state.log, declared.log);
  await new GameService(restored, f.connections).advanceBots(f.now + 2000);
  assert.equal(room.state.calls[0], 100);
  assert.equal(room.state.played[0], true);
  assert.ok(room.state.hands[0].length < 18);
  assert.equal(room.state.revision, declared.revision + 1);
  assert.equal(
    room.state.log.filter((entry) => entry.code === 'log.tichu').length,
    1,
  );
});

test('an idle human takeover plays a strong hand without making a small wager', async () => {
  const f = serviceFixture({ hash: 'human', idle: true });
  await f.service.advanceBots(f.now);
  assert.equal(f.room.state.calls[0], 0);
  assert.equal(f.room.state.played[0], true);
  assert.ok(f.room.state.hands[0].length < 18);
  assert.equal(
    f.room.state.log.some((entry) => entry.code === 'log.tichu'),
    false,
  );
});

test('large declarations are reserved for real bots, not idle or disconnected humans', async () => {
  for (const member of [
    { bot: true },
    { hash: 'idle', idle: true },
    { hash: 'offline', offlineSince: Date.now() - 60_000 },
  ]) {
    const f = serviceFixture(member, 'grand');
    await f.service.advanceBots(f.now);
    assert.equal(f.room.state.ready[0], true);
    assert.equal(f.room.state.calls[0], member.bot ? 200 : 0);
    assert.equal(
      f.room.state.log.some((entry) => entry.code === 'log.grand'),
      Boolean(member.bot),
    );
  }
});

test('legacy human-only rooms never create a declaration during offline takeover', async () => {
  globalThis.WebSocketRequestResponsePair = class {};
  for (const phase of ['grand', 'play']) {
    const storage = memoryStorage();
    await storage.put('room', {
      code: 'LEGACYROOM',
      state: strongState(phase),
      members: Array.from({ length: 6 }, (_, i) => ({
        hash: String(i),
        offlineSince: i === 0 ? Date.now() - 60_000 : null,
      })),
      updated: Date.now(),
    });
    const socket = {
      readyState: 1,
      deserializeAttachment: () => ({ seat: 1 }),
      send() {},
    };
    const ctx = {
      storage,
      getWebSockets: () => [socket],
      setWebSocketAutoResponse() {},
      blockConcurrencyWhile(fn) {
        return (this.ready = fn());
      },
    };
    const legacy = new GameRoom(ctx);
    await ctx.ready;
    await legacy.alarm();
    assert.equal(legacy.data.state.calls[0], 0);
    assert.equal(
      phase === 'grand'
        ? legacy.data.state.ready[0]
        : legacy.data.state.played[0],
      true,
    );
    assert.equal((await storage.get('room')).state.calls[0], 0);
  }
});
