import test from 'node:test';
import assert from 'node:assert/strict';
import { Lounge, nickname, publicView } from '../server/lounge.ts';
import { syncDeadline } from '../src/game-clock.ts';
import { newGame, startRound } from '../src/game.js';
globalThis.WebSocketRequestResponsePair = class {};
function socket() {
  return {
    readyState: 1,
    a: { created: Date.now(), window: Date.now(), requests: 0 },
    messages: [],
    deserializeAttachment() {
      return structuredClone(this.a);
    },
    serializeAttachment(a) {
      this.a = structuredClone(a);
    },
    send(s) {
      this.messages.push(JSON.parse(s));
    },
    close(code) {
      this.readyState = 3;
      this.code = code;
    },
  };
}
async function setup() {
  const values = new Map();
  const sockets = [];
  let queue = Promise.resolve();
  const storage = {
    async get(key) {
      return structuredClone(values.get(key));
    },
    async put(key, value) {
      if (typeof key === 'string') values.set(key, structuredClone(value));
      else
        for (const [k, v] of Object.entries(key))
          values.set(k, structuredClone(v));
    },
    async getAlarm() {
      return null;
    },
    async setAlarm() {},
    async deleteAlarm() {},
  };
  const ctx = {
    storage,
    getWebSockets: () => sockets,
    setWebSocketAutoResponse() {},
    blockConcurrencyWhile(fn) {
      const p = queue.then(fn);
      queue = p.catch(() => {});
      return p;
    },
  };
  const hub = new Lounge(ctx);
  await queue;
  return { hub, sockets, ctx, ready: () => queue };
}
async function user(f, i, name = `User${i}`) {
  const ws = socket();
  f.sockets.push(ws);
  const token = i.toString(16).padStart(64, '0');
  await f.hub.webSocketMessage(
    ws,
    JSON.stringify({ type: 'hello', name, token }),
  );
  return ws;
}
const msg = (hub, ws, message) =>
  hub.webSocketMessage(ws, JSON.stringify(message));
const last = (ws, type) => ws.messages.filter((m) => m.type === type).at(-1);
test('nicknames accept only 1 to 8 ASCII letters and digits, preserving case', () => {
  for (const s of ['a', 'Z', '0', 'Ab12Cd34', '12345678'])
    assert.equal(nickname(s), s);
  for (const s of [
    '',
    'Ab1234569',
    '한글',
    'é',
    'Ａ',
    '１',
    'hello!',
    'a_b',
    'a b',
    ' a',
    'a ',
    'a\n',
    '😀',
    null,
    123,
  ])
    assert.throws(() => nickname(s));
});
test('101 simultaneous identities yield exactly 100 admissions; reconnect takes no extra slot', async () => {
  const f = await setup();
  const users = await Promise.all(
    Array.from({ length: 101 }, (_, i) => user(f, i + 1)),
  );
  assert.equal(f.hub.users().length, 100);
  assert.equal(users.filter((w) => last(w, 'welcome')).length, 100);
  const replacement = await user(f, 1);
  assert.ok(last(replacement, 'welcome'));
  assert.equal(f.hub.users().length, 100);
  assert.equal(users[0].code, 4001);
});
test('simultaneous room creation cannot exceed twenty and server supplies nonempty titles', async () => {
  const f = await setup();
  const users = await Promise.all(
    Array.from({ length: 21 }, (_, i) => user(f, i + 1)),
  );
  await Promise.all(
    users.map((w, i) => msg(f.hub, w, { type: 'create', name: `Star${i}` })),
  );
  assert.equal(Object.keys(f.hub.data.rooms).length, 20);
  for (const r of Object.values(f.hub.data.rooms))
    assert.ok(r.title.adjective && r.title.noun && r.title.number);
  assert.equal(last(users[20], 'error').code, 'error.roomsFull');
});
test('broadcast reuses directory calculation but preserves per-user membership and private hands', async () => {
  const f = await setup();
  const first = await user(f, 1);
  const second = await user(f, 2);
  const watcher = await user(f, 3);
  await msg(f.hub, first, { type: 'create', name: 'First' });
  await msg(f.hub, second, { type: 'create', name: 'Second' });
  const roomId = last(first, 'state').value.roomId;
  await msg(f.hub, watcher, {
    type: 'join',
    name: 'Watch',
    roomId,
    watch: true,
  });
  await msg(f.hub, first, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  let calls = 0;
  const directory = f.hub.snapshots.directory.bind(f.hub.snapshots);
  f.hub.snapshots.directory = (...args) => {
    calls++;
    return directory(...args);
  };
  f.hub.broadcast();
  assert.equal(calls, 1);
  for (const ws of [first, second]) {
    const rooms = last(ws, 'directory').rooms;
    assert.equal(rooms.filter((r) => r.mine).length, 1);
    assert.equal(rooms.find((r) => r.mine).id, last(ws, 'state').value.roomId);
    assert.equal(JSON.stringify(rooms).includes('hash'), false);
  }
  assert.ok(last(watcher, 'directory').rooms.every((r) => !r.mine));
  assert.equal(
    last(watcher, 'directory').rooms.find((r) => r.id === roomId).spectators,
    1,
  );
  assert.equal(last(first, 'state').value.hand.length, 10);
  assert.deepEqual(last(watcher, 'state').value.hand, []);
  first.close(1000);
  f.hub.broadcast();
  assert.equal(
    last(watcher, 'directory').rooms.find((r) => r.id === roomId).online,
    0,
  );
});
test('spectators see dealt hands, cannot act or spoof a seat, and count globally', async () => {
  const f = await setup();
  const users = await Promise.all(
    Array.from({ length: 7 }, (_, i) => user(f, i + 1)),
  );
  await msg(f.hub, users[0], { type: 'create', name: 'Host' });
  const id = Object.keys(f.hub.data.rooms)[0];
  for (let i = 1; i < 6; i++)
    await msg(f.hub, users[i], {
      type: 'join',
      roomId: id,
      watch: false,
      name: `Friend${i}`,
    });
  await msg(f.hub, users[6], {
    type: 'join',
    roomId: id,
    watch: true,
    name: 'Watcher',
  });
  await msg(f.hub, users[0], {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  const snapshot = last(users[6], 'state').value;
  assert.equal(snapshot.seat, -1);
  assert.deepEqual(snapshot.hand, []);
  assert.deepEqual(
    snapshot.spectatorHands.map((hand) => hand.length),
    [10, 10, 10, 10, 10, 10],
  );
  assert.equal('spectatorHands' in last(users[0], 'state').value, false);
  for (const key of ['hands', 'first', 'exchanges', 'members'])
    assert.equal(key in snapshot, false);
  assert.equal(last(users[0], 'state').value.hand.length, 10);
  assert.equal(last(users[6], 'directory').count, 7);
  await msg(f.hub, users[6], {
    type: 'action',
    seat: 0,
    revision: 1,
    action: { type: 'grand', call: true },
  });
  assert.equal(last(users[6], 'error').code, 'error.spectator');
  assert.equal(f.hub.data.rooms[id].state.revision, 1);
  assert.equal(f.hub.data.rooms[id].state.ready[0], false);
  const room = f.hub.data.rooms[id];
  room.state.hands[0][0].privateMarker = 'must-not-leak';
  for (const ws of users.slice(0, 6)) {
    await msg(f.hub, ws, {
      type: 'action',
      revision: room.state.revision,
      action: { type: 'grand', call: false },
    });
  }
  const dealt = last(users[6], 'state').value;
  assert.deepEqual(
    dealt.spectatorHands.map((hand) => hand.length),
    [18, 18, 18, 18, 18, 18],
  );
  assert.equal('exchangeReview' in dealt, false);
  assert.equal(JSON.stringify(dealt).includes('must-not-leak'), false);
  for (const ws of users.slice(0, 6)) {
    const value = last(ws, 'state').value;
    assert.equal(value.hand.length, 18);
    assert.equal('spectatorHands' in value, false);
    assert.equal(JSON.stringify(value.hand).includes('must-not-leak'), false);
  }
});
test('leaving waiting room frees seat and deletes empty room without leaking identity', async () => {
  const f = await setup(),
    a = await user(f, 1);
  await msg(f.hub, a, { type: 'create', name: 'Name' });
  assert.equal(Object.keys(f.hub.data.rooms).length, 1);
  const directory = last(a, 'directory');
  assert.equal(JSON.stringify(directory).includes('hash'), false);
  await msg(f.hub, a, { type: 'leave' });
  assert.equal(Object.keys(f.hub.data.rooms).length, 0);
});
test('saved games survive reconstruction, reconnect authenticates original seat', async () => {
  const f = await setup(),
    a = await user(f, 1);
  await msg(f.hub, a, { type: 'create', name: 'Name' });
  const id = Object.keys(f.hub.data.rooms)[0];
  f.hub.data.rooms[id].state = startRound(newGame());
  await f.hub.persist();
  const hand = f.hub.data.rooms[id].state.hands[0];
  a.readyState = 3;
  await f.hub.disconnected(a);
  const restored = new Lounge(f.ctx);
  await f.ready();
  f.hub = restored;
  const b = socket();
  f.sockets.push(b);
  await msg(restored, b, {
    type: 'hello',
    token: '1'.padStart(64, '0'),
    name: 'Return',
    roomId: id,
  });
  assert.equal(last(b, 'state').value.seat, 0);
  assert.deepEqual(restored.data.rooms[id].state.hands[0], hand);
});
test('oversized and unauthenticated requests are rejected; flooding closes a connection', async () => {
  const f = await setup();
  const a = socket();
  f.sockets.push(a);
  await msg(f.hub, a, { type: 'create', name: 'Name' });
  assert.equal(a.code, 4003);
  const b = await user(f, 2);
  await f.hub.webSocketMessage(b, 'x'.repeat(4097));
  assert.equal(last(b, 'error').code, 'error.payload');
  assert.equal(b.code, 1009);
  const c = await user(f, 3);
  for (let i = 0; i < 31; i++) await msg(f.hub, c, { type: 'unknown' });
  assert.equal(c.code, 4008);
  assert.equal(Object.keys(f.hub.data.rooms).length, 0);
});
test('public view excludes private storage even when engine gains extra properties', () => {
  const s = startRound(newGame());
  s.futureSecret = 'secret';
  assert.equal('futureSecret' in publicView(s), false);
});

test('offline player advances after grace; all-offline rooms pause and expire', async () => {
  const f = await setup(),
    a = await user(f, 1),
    b = await user(f, 2);
  await msg(f.hub, a, { type: 'create', name: 'Check' });
  const id = Object.keys(f.hub.data.rooms)[0];
  await msg(f.hub, b, {
    type: 'join',
    roomId: id,
    watch: false,
    name: 'Friend',
  });
  const r = f.hub.data.rooms[id];
  r.state = startRound(newGame());
  a.readyState = 3;
  await f.hub.disconnected(a);
  r.members[0].offlineSince = Date.now() - 46000;
  await f.hub.alarm();
  assert.equal(r.state.ready[0], true);
  b.readyState = 3;
  await f.hub.disconnected(b);
  r.members[1].offlineSince = Date.now() - 46000;
  const revision = r.state.revision;
  await f.hub.alarm();
  assert.equal(r.state.revision, revision);
  r.lastActive = Date.now() - 86400001;
  await f.hub.alarm();
  assert.equal(f.hub.data.rooms[id], undefined);
});
test('invalid actions and stale revisions never change game state', async () => {
  const f = await setup(),
    a = await user(f, 1);
  await msg(f.hub, a, { type: 'create', name: 'Check' });
  const r = Object.values(f.hub.data.rooms)[0];
  r.state = startRound(newGame());
  syncDeadline(r.state);
  const before = structuredClone(r.state);
  for (const action of [
    { type: 'grand', call: 'yes' },
    { type: 'play', ids: [{}] },
    { type: 'start' },
  ]) {
    await msg(f.hub, a, { type: 'action', revision: r.state.revision, action });
    assert.deepEqual(r.state, before);
  }
  await msg(f.hub, a, {
    type: 'action',
    revision: 0,
    action: { type: 'grand', call: false },
  });
  assert.deepEqual(r.state, before);
});

test('one human starts with five persistent bots, advances, reconnects and pauses when alone offline', async () => {
  const f = await setup(),
    owner = await user(f, 101, 'Solo');
  await msg(f.hub, owner, { type: 'create', name: 'Solo' });
  const r = Object.values(f.hub.data.rooms)[0];
  await msg(f.hub, owner, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  let snapshot = last(owner, 'state').value;
  const seat = snapshot.seat;
  assert.equal(snapshot.names[seat], 'Solo');
  assert.equal(snapshot.bots.filter(Boolean).length, 5);
  assert.equal(snapshot.hand.length, 10);
  assert.equal(f.hub.users().length, 1);
  assert.equal(r.members.filter((m) => m.bot).length, 5);
  for (let i = 0; i < 5; i++) await f.hub.alarm();
  assert.equal(r.state.ready.filter(Boolean).length, 5);
  await msg(f.hub, owner, {
    type: 'action',
    revision: r.state.revision,
    action: { type: 'grand', call: false },
  });
  assert.equal(last(owner, 'state').value.hand.length, 18);
  for (let i = 0; i < 5; i++) await f.hub.alarm();
  assert.equal(r.state.exchanges.filter(Boolean).length, 5);
  const saved = structuredClone(r);
  const restoredHub = new Lounge(f.ctx);
  await f.ready();
  assert.deepEqual(restoredHub.data.rooms[r.id].members, saved.members);
  owner.readyState = 3;
  await f.hub.disconnected(owner);
  const revision = r.state.revision;
  await f.hub.alarm();
  assert.equal(r.state.revision, revision);
  const back = await user(f, 101, 'Solo');
  await msg(f.hub, back, {
    type: 'join',
    roomId: r.id,
    watch: false,
    name: 'Solo',
  });
  snapshot = last(back, 'state').value;
  assert.equal(snapshot.seat, seat);
  assert.equal(snapshot.bots.filter(Boolean).length, 5);
});

test('randomized membership preserves identity/name pairs and teams through following rounds', async () => {
  const f = await setup(),
    users = await Promise.all(
      [1, 2, 3].map((i) => user(f, 200 + i, `User${i}`)),
    );
  await msg(f.hub, users[0], { type: 'create', name: 'User1' });
  const r = Object.values(f.hub.data.rooms)[0];
  for (let i = 1; i < 3; i++)
    await msg(f.hub, users[i], {
      type: 'join',
      roomId: r.id,
      watch: false,
      name: `User${i + 1}`,
    });
  await msg(f.hub, users[1], {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  assert.equal(last(users[1], 'error').code, 'error.coordinator');
  assert.equal(r.state.phase, 'lobby');
  await msg(f.hub, users[0], {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  const members = structuredClone(r.members),
    names = [...r.state.names];
  for (let i = 0; i < 3; i++) {
    const s = last(users[i], 'state').value;
    assert.equal(s.names[s.seat], `User${i + 1}`);
    assert.equal(r.members[s.seat].hash, users[i].a.hash);
    assert.equal(s.hand.length, 10);
  }
  r.state.phase = 'roundEnd';
  const leader = users.find((u) => u.a.hash === r.hostHash);
  await msg(f.hub, leader, {
    type: 'action',
    revision: r.state.revision,
    action: { type: 'next' },
  });
  assert.deepEqual(r.members, members);
  assert.deepEqual(r.state.names, names);
  assert.equal(r.state.round, 2);
});

test('one through six humans are balanced between teams, including odd counts', async () => {
  for (let count = 1; count <= 6; count++) {
    const f = await setup();
    const users = await Promise.all(
      Array.from({ length: count }, (_, i) => user(f, 300 + i)),
    );
    await msg(f.hub, users[0], { type: 'create', name: 'Human0' });
    const r = Object.values(f.hub.data.rooms)[0];
    for (let i = 1; i < count; i++)
      await msg(f.hub, users[i], {
        type: 'join',
        roomId: r.id,
        watch: false,
        name: `Human${i}`,
      });
    await msg(f.hub, users[0], {
      type: 'action',
      revision: 0,
      action: { type: 'start' },
    });
    const humans = [0, 1].map(
      (team) => r.members.filter((m, i) => i % 2 === team && !m.bot).length,
    );
    assert.equal(humans[0] + humans[1], count);
    assert.ok(Math.abs(humans[0] - humans[1]) <= 1);
    assert.equal(r.members.filter((m) => m.bot).length, 6 - count);
  }
});
const IDLE = 30 * 60 * 1000;
test('idle deadline logs out hall users and spectators and frees capacity', async (t) => {
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const f = await setup();
  const owner = await user(f, 1);
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const roomId = owner.a.room;
  const watcher = await user(f, 2);
  await msg(f.hub, watcher, {
    type: 'join',
    roomId,
    watch: true,
    name: 'Watcher',
  });
  const hall = await user(f, 3);
  now += IDLE - 1;
  await f.hub.alarm();
  assert.equal(watcher.readyState, 1);
  assert.equal(hall.readyState, 1);
  now++;
  await f.hub.alarm();
  for (const ws of [owner, watcher, hall]) {
    assert.equal(ws.code, 4009);
    assert.equal(ws.a.hash, undefined);
  }
  assert.equal(f.hub.users().length, 0);
  assert.equal(Object.keys(f.hub.data.rooms).length, 0);
  assert.ok(last(await user(f, 4), 'welcome'));
});
test('only accepted user requests refresh inactivity; broadcasts and invalid actions do not', async (t) => {
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const f = await setup(),
    ws = await user(f, 1);
  const hash = ws.a.hash;
  now += IDLE - 1000;
  await msg(f.hub, ws, { type: 'create', name: 'Owner' });
  const at = f.hub.data.activity[hash];
  now += 500;
  await msg(f.hub, ws, {
    type: 'action',
    revision: -1,
    action: { type: 'start' },
  });
  f.hub.broadcast();
  await f.hub.alarm();
  assert.equal(f.hub.data.activity[hash], at);
  now = at + IDLE;
  const revision = f.hub.data.rooms[ws.a.room].state.revision;
  await msg(f.hub, ws, { type: 'action', revision, action: { type: 'start' } });
  assert.equal(ws.code, 4009);
  assert.equal(f.hub.users().length, 0);
});
test('idle takeover survives hibernation, advances without grace and allows explicit same-seat return', async (t) => {
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const f = await setup(),
    ws = await user(f, 1);
  await msg(f.hub, ws, { type: 'create', name: 'Owner' });
  const roomId = ws.a.room;
  await msg(f.hub, ws, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  let r = f.hub.data.rooms[roomId];
  const seat = r.members.findIndex((m) => m?.hash === ws.a.hash);
  // Bot progress midway through the user idle window keeps the room alive.
  now += IDLE / 2;
  r.lastProgress = now;
  // Already completed bot decisions, leaving the human as the only blocker.
  r.state.ready = r.members.map((m) => !!m.bot);
  await f.hub.persist();
  f.hub = new Lounge(f.ctx);
  await f.ready();
  now += IDLE / 2;
  await f.hub.alarm();
  r = f.hub.data.rooms[roomId];
  assert.equal(ws.code, 4009);
  assert.equal(r.members[seat].idle, true);
  assert.equal(r.state.phase, 'play');
  const hand = structuredClone(r.state.hands[seat]);
  // The idle seat may already have led a card after the preparation timeout.
  assert.ok(hand.length > 0 && hand.length <= 18);
  assert.equal(f.hub.users().length, 0);
  const retry = await user(f, 1);
  assert.equal(retry.code, 4009);
  const manual = socket();
  f.sockets.push(manual);
  await msg(f.hub, manual, {
    type: 'hello',
    token: '1'.padStart(64, '0'),
    name: 'Owner',
    roomId,
    manual: true,
  });
  assert.ok(last(manual, 'welcome'));
  assert.equal(last(manual, 'state').value.seat, seat);
  assert.deepEqual(last(manual, 'state').value.hand, hand);
  assert.equal(r.members[seat].idle, false);
});
test('automatic reconnect keeps the existing idle deadline', async (t) => {
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const f = await setup(),
    ws = await user(f, 1);
  const hash = ws.a.hash,
    at = f.hub.data.activity[hash];
  now += IDLE - 1;
  ws.close(1006);
  await f.hub.webSocketClose(ws, 1006);
  const retry = await user(f, 1);
  assert.equal(f.hub.data.activity[hash], at);
  now++;
  await f.hub.alarm();
  assert.equal(retry.code, 4009);
});
test('upgrade persists old socket idle baselines across repeated hibernation', async (t) => {
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const f = await setup(),
    ws = await user(f, 1);
  const hash = ws.a.hash;
  delete f.hub.data.activity;
  await f.hub.persist();
  f.hub = new Lounge(f.ctx);
  await f.ready();
  const at = f.hub.data.activity[hash];
  now += IDLE - 1;
  f.hub = new Lounge(f.ctx);
  await f.ready();
  assert.equal(f.hub.data.activity[hash], at);
  await f.hub.alarm();
  assert.equal(ws.readyState, 1);
  now++;
  await f.hub.alarm();
  assert.equal(ws.code, 4009);
});
test('forfeit is authenticated, hands the seat to a bot immediately and prevents reclaim', async () => {
  const f = await setup(),
    owner = await user(f, 1),
    other = await user(f, 2),
    watcher = await user(f, 3);
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const id = owner.a.room;
  await msg(f.hub, other, {
    type: 'join',
    roomId: id,
    name: 'Other',
    watch: false,
  });
  await msg(f.hub, watcher, {
    type: 'join',
    roomId: id,
    name: 'Watcher',
    watch: true,
  });
  await msg(f.hub, owner, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  const r = f.hub.data.rooms[id];
  const seat = r.members.findIndex((m) => m?.hash === owner.a.hash);
  const before = structuredClone(r);
  await msg(f.hub, watcher, { type: 'forfeit', seat });
  assert.equal(last(watcher, 'error').code, 'error.cannotForfeit');
  assert.deepEqual(r, before);
  r.state.ready = Array(6).fill(true);
  r.state.ready[seat] = false;
  await msg(f.hub, owner, { type: 'forfeit', seat: (seat + 1) % 6 });
  assert.equal(r.members[seat].bot, true);
  assert.equal(r.members[seat].hash, undefined);
  assert.ok(last(owner, 'hall'));
  await f.hub.alarm();
  assert.equal(r.state.phase, 'exchange');
  await msg(f.hub, owner, {
    type: 'join',
    roomId: id,
    name: 'Owner',
    watch: false,
  });
  assert.equal(last(owner, 'error').code, 'error.watchOnly');
  await msg(f.hub, owner, {
    type: 'join',
    roomId: id,
    name: 'Owner',
    watch: true,
  });
  assert.equal(last(owner, 'state').value.spectator, true);
  assert.equal('exchangeReview' in last(owner, 'state').value, false);
  assert.equal('exchangeReview' in last(watcher, 'state').value, false);
});

test('room progress expires at 30 minutes despite presence and spectators', async () => {
  const f = await setup();
  const owner = await user(f, 1001);
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const id = owner.a.room;
  const watcher = await user(f, 1002);
  await msg(f.hub, watcher, {
    type: 'join',
    roomId: id,
    watch: true,
    name: 'Watch',
  });
  const room = f.hub.data.rooms[id];
  const deadline = room.lastProgress + 30 * 60 * 1000;
  f.hub.refreshPresence();
  assert.equal(f.hub.expireStalledRooms(deadline - 1), false);
  assert.equal(f.hub.expireStalledRooms(deadline), true);
  assert.equal(f.hub.data.rooms[id], undefined);
  for (const ws of [owner, watcher]) {
    assert.equal(ws.a.room, null);
    assert.equal(ws.a.watch, false);
    assert.equal(ws.readyState, 1);
  }
  await f.hub.persist();
  const restored = new Lounge(f.ctx);
  await f.ready();
  assert.equal(restored.data.rooms[id], undefined);
});

test('only accepted game actions extend room progress and expired actions cannot revive it', async () => {
  const f = await setup();
  const owner = await user(f, 1003);
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const id = owner.a.room;
  const room = f.hub.data.rooms[id];
  room.lastProgress = Date.now() - 60000;
  const before = room.lastProgress;
  await msg(f.hub, owner, {
    type: 'action',
    revision: -1,
    action: { type: 'start' },
  });
  assert.equal(room.lastProgress, before);
  await msg(f.hub, owner, {
    type: 'action',
    revision: room.state.revision,
    action: { type: 'start' },
  });
  assert.ok(room.lastProgress > before);
  room.lastProgress = Date.now() - 30 * 60 * 1000;
  await msg(f.hub, owner, {
    type: 'action',
    revision: room.state.revision,
    action: { type: 'grand', call: false },
  });
  assert.equal(f.hub.data.rooms[id], undefined);
  assert.equal(owner.a.room, null);
  assert.equal(last(owner, 'hall').type, 'hall');
});

test('bot progress extends the room deadline but cannot revive an expired room', async () => {
  const f = await setup();
  const owner = await user(f, 1004);
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const id = owner.a.room;
  const room = f.hub.data.rooms[id];
  await msg(f.hub, owner, {
    type: 'action',
    revision: room.state.revision,
    action: { type: 'start' },
  });
  room.lastProgress = Date.now() - 60000;
  const before = room.lastProgress;
  await f.hub.alarm();
  assert.ok(room.lastProgress > before);
  room.lastProgress = Date.now() - 30 * 60 * 1000;
  await f.hub.alarm();
  assert.equal(f.hub.data.rooms[id], undefined);
});

test('room progress migration grants one window and survives repeated hibernation', async (t) => {
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const f = await setup();
  const owner = await user(f, 1005);
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const id = owner.a.room;
  delete f.hub.data.rooms[id].lastProgress;
  await f.hub.persist();
  f.hub = new Lounge(f.ctx);
  await f.ready();
  const baseline = f.hub.data.rooms[id].lastProgress;
  assert.equal(baseline, now);
  now += 60000;
  f.hub = new Lounge(f.ctx);
  await f.ready();
  assert.equal(f.hub.data.rooms[id].lastProgress, baseline);
});
test('accepted actions are persisted before state acknowledgement after service extraction', async () => {
  const f = await setup();
  const ws = await user(f, 1);
  await msg(f.hub, ws, { type: 'create', name: 'Host' });
  const room = Object.values(f.hub.data.rooms)[0];
  let persistedRevision = room.state.revision;
  const put = f.ctx.storage.put.bind(f.ctx.storage);
  f.ctx.storage.put = async (key, value) => {
    await put(key, value);
    persistedRevision = (typeof key === 'string' ? value : key.lounge).rooms[
      room.id
    ].state.revision;
  };
  const send = ws.send.bind(ws);
  ws.send = (raw) => {
    const message = JSON.parse(raw);
    if (message.type === 'state')
      assert.equal(message.value.revision, persistedRevision);
    send(raw);
  };
  await msg(f.hub, ws, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  assert.equal(persistedRevision, 1);
  assert.equal(last(ws, 'state').value.phase, 'grand');
});

test('training is opt-in, records accepted own-perspective actions, persists and stops on withdrawal', async () => {
  const f = await setup();
  const ws = await user(f, 1);
  await msg(f.hub, ws, { type: 'create', name: 'Human' });
  await msg(f.hub, ws, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  const room = Object.values(f.hub.data.rooms)[0];
  const seat = room.members.findIndex((m) => m && !m.bot);
  assert.equal(f.hub.repository.training.sessions.length, 0);
  await msg(f.hub, ws, {
    type: 'trainingConsent',
    enabled: true,
    seat: (seat + 1) % 6,
  });
  assert.equal(room.members[seat].trainingConsent, true);
  assert.equal(room.members[(seat + 1) % 6].trainingConsent, undefined);
  await msg(f.hub, ws, {
    type: 'action',
    revision: room.state.revision,
    action: { type: 'grand', call: false },
  });
  const archive = f.hub.repository.training;
  assert.equal(archive.sessions.length, 1);
  const record = archive.sessions[0].events[0];
  assert.equal(record.seat, seat);
  assert.equal(record.ownHand.length, 10);
  assert.equal(record.source, 'human');
  assert.equal(JSON.stringify(archive).includes('Human'), false);
  assert.equal(JSON.stringify(last(ws, 'state')).includes('recordId'), false);
  await msg(f.hub, ws, {
    type: 'action',
    revision: -1,
    action: { type: 'pass' },
  });
  assert.equal(archive.sessions[0].events.length, 1);
  await msg(f.hub, ws, { type: 'trainingConsent', enabled: false });
  assert.equal(room.members[seat].trainingConsent, false);
  f.hub = new Lounge(f.ctx);
  await f.ready();
  assert.equal(f.hub.repository.training.sessions[0].events.length, 1);
  assert.equal(
    Object.values(f.hub.data.rooms)[0].members[seat].trainingConsent,
    false,
  );
});

test('training match grouping survives next round and reconnect, and changes for a new match', async () => {
  const f = await setup();
  const owner = await user(f, 901, 'Group');
  await msg(f.hub, owner, { type: 'create', name: 'Group' });
  const room = Object.values(f.hub.data.rooms)[0];
  await msg(f.hub, owner, {
    type: 'action',
    revision: room.state.revision,
    action: { type: 'start' },
  });
  const firstMatch = room.trainingMatch;
  assert.match(firstMatch, /^[0-9a-f-]{36}$/);
  assert.equal(
    JSON.stringify(last(owner, 'state').value).includes('trainingMatch'),
    false,
  );

  room.state.phase = 'roundEnd';
  room.state.delta = [0, 0];
  await msg(f.hub, owner, {
    type: 'action',
    revision: room.state.revision,
    action: { type: 'next' },
  });
  assert.equal(room.trainingMatch, firstMatch);

  owner.readyState = 3;
  await f.hub.disconnected(owner);
  const returned = await user(f, 901, 'Group');
  await msg(f.hub, returned, {
    type: 'join',
    roomId: room.id,
    watch: false,
    name: 'Group',
  });
  assert.equal(room.trainingMatch, firstMatch);

  const other = await user(f, 902, 'Other');
  await msg(f.hub, other, { type: 'create', name: 'Other' });
  const otherRoom = Object.values(f.hub.data.rooms).find(
    (value) => value.id !== room.id,
  );
  await msg(f.hub, other, {
    type: 'action',
    revision: otherRoom.state.revision,
    action: { type: 'start' },
  });
  assert.notEqual(otherRoom.trainingMatch, firstMatch);
});

test('manual lobby reserves six participants, serializes seat claims, cancels countdown and keeps chosen teams', async () => {
  const f = await setup();
  const users = [];
  for (let i = 0; i < 7; i++) users.push(await user(f, 600 + i, `Seat${i}`));
  await msg(f.hub, users[0], { type: 'create', name: 'Seat0' });
  const id = last(users[0], 'state').value.roomId;
  for (let i = 1; i < 6; i++)
    await msg(f.hub, users[i], {
      type: 'join',
      roomId: id,
      watch: false,
      name: `Seat${i}`,
    });
  const r = f.hub.data.rooms[id];
  await msg(f.hub, users[1], {
    type: 'action',
    revision: r.state.revision,
    action: { type: 'teamMode', mode: 'manual' },
  });
  assert.equal(last(users[1], 'error').code, 'error.coordinator');
  await msg(f.hub, users[0], {
    type: 'action',
    revision: r.state.revision,
    action: { type: 'teamMode', mode: 'manual' },
  });
  assert.equal(last(users[0], 'state').value.waitingPlayers.length, 6);
  assert.deepEqual(last(users[0], 'state').value.names, Array(6).fill(''));
  await msg(f.hub, users[6], {
    type: 'join',
    roomId: id,
    watch: false,
    name: 'Seat6',
  });
  assert.equal(last(users[6], 'error').code, 'error.seatsFull');
  const revision = r.state.revision;
  await Promise.all(
    [0, 1].map((i) =>
      msg(f.hub, users[i], {
        type: 'action',
        revision,
        action: { type: 'chooseSeat', target: 0 },
      }),
    ),
  );
  assert.equal(r.seatMap.filter((i) => i != null).length, 1);
  await msg(f.hub, users[1], {
    type: 'action',
    revision: r.state.revision,
    action: { type: 'chooseSeat', target: 0 },
  });
  assert.equal(last(users[1], 'error').code, 'error.seatOccupied');
  for (let i = 1; i < 6; i++)
    await msg(f.hub, users[i], {
      type: 'action',
      revision: r.state.revision,
      action: { type: 'chooseSeat', target: i },
    });
  assert.ok(r.autoStartAt >= Date.now() + 9000);
  await msg(f.hub, users[0], {
    type: 'action',
    revision: r.state.revision,
    action: { type: 'chooseSeat', target: -1 },
  });
  assert.equal(r.autoStartAt, null);
  assert.equal(r.members.filter(Boolean).length, 6);
  await msg(f.hub, users[0], {
    type: 'action',
    revision: r.state.revision,
    action: { type: 'chooseSeat', target: 0 },
  });
  const teams = r.members.map((m, i) => ({ hash: m.hash, team: i % 2 }));
  r.autoStartAt = Date.now() - 1;
  await f.hub.alarm();
  assert.equal(r.state.phase, 'grand');
  for (const entry of teams)
    assert.equal(
      r.members.findIndex((m) => m.hash === entry.hash) % 2,
      entry.team,
    );
  assert.equal(r.members.filter(Boolean).length, 6);
});

test('preparation timeout resolves all pending humans in one persisted alarm', async () => {
  const f = await setup();
  const owner = await user(f, 5001, 'Prepare');
  await msg(f.hub, owner, { type: 'create', name: 'Prepare' });
  const r = Object.values(f.hub.data.rooms)[0];
  // This tests forced human preparation, not a bot's valid Small declaration
  // on the first play immediately after preparation finishes in the same alarm.
  for (let i = 1; i < 6; i++) {
    const name = `Prep${i}`;
    const guest = await user(f, 5001 + i, name);
    await msg(f.hub, guest, { type: 'join', roomId: r.id, name, watch: false });
  }
  await msg(f.hub, owner, {
    type: 'action',
    revision: r.state.revision,
    action: { type: 'start' },
  });
  r.state.deadline = Date.now() - 1;
  await f.hub.alarm();
  assert.equal(r.state.phase, 'play');
  assert.ok(r.members.every((member) => !member.bot));
  assert.ok(r.state.calls.every((call) => call === 0));
  assert.ok(r.state.exchanges.every(Boolean));
  assert.equal(last(owner, 'state').value.phase, 'play');
});

test('manual lobby bots are host-controlled, bounded, replaceable in seat order and survive alarms', async () => {
  const f = await setup();
  const owner = await user(f, 6001, 'Host');
  await msg(f.hub, owner, { type: 'create', name: 'Host' });
  const r = Object.values(f.hub.data.rooms)[0];
  const action = async (ws, a) =>
    msg(f.hub, ws, { type: 'action', revision: r.state.revision, action: a });
  await action(owner, { type: 'teamMode', mode: 'manual' });
  await action(owner, { type: 'chooseSeat', target: 0 });
  for (const target of [5, 3, 1, 4, 2])
    await action(owner, { type: 'setBot', target, enabled: true });
  assert.equal(r.members.filter((m) => m?.bot).length, 5);
  assert.equal(
    last(owner, 'directory').rooms.find((room) => room.id === r.id).canJoin,
    true,
  );
  assert.ok(r.autoStartAt > Date.now());
  await f.hub.alarm();
  assert.equal(r.members.filter((m) => m?.bot).length, 5);
  const guest = await user(f, 6002, 'Guest');
  await msg(f.hub, guest, {
    type: 'join',
    roomId: r.id,
    watch: false,
    name: 'Guest',
  });
  assert.equal(r.members.filter((m) => m?.bot).length, 4);
  assert.equal(r.seatMap[1], null);
  assert.ok(r.members[r.seatMap[2]].bot);
  assert.equal(r.autoStartAt, null);
  const revision = r.state.revision;
  await action(guest, { type: 'setBot', target: 2, enabled: false });
  assert.equal(r.state.revision, revision);
  await action(owner, { type: 'setBot', target: 1, enabled: true });
  assert.equal(r.members.filter(Boolean).length, 6);
  assert.equal(r.seatMap[1], null);
  await action(owner, { type: 'setBot', target: 5, enabled: false });
  assert.equal(r.members.filter((m) => m?.bot).length, 3);
  await action(owner, { type: 'setBot', target: 5, enabled: true });
  await action(guest, { type: 'chooseSeat', target: 1 });
  assert.ok(r.autoStartAt > Date.now());
  r.autoStartAt = Date.now() - 1;
  await f.hub.alarm();
  assert.equal(r.state.phase, 'grand');
  assert.equal(r.members.filter((m) => m?.bot).length, 4);
});

test('nickname admission is case-insensitive and serialized across concurrent arrivals', async () => {
  const f = await setup();
  const arrivals = await Promise.all([
    user(f, 801, 'Alice'),
    user(f, 802, 'aLICE'),
  ]);
  assert.equal(arrivals.filter((ws) => last(ws, 'welcome')).length, 1);
  const rejected = arrivals.find((ws) => last(ws, 'error'));
  assert.equal(last(rejected, 'error').code, 'error.nicknameTaken');
});

test('room nickname changes reject collisions before creating or mutating a room', async () => {
  const f = await setup();
  const a = await user(f, 801, 'Alice');
  const b = await user(f, 802, 'Bob');
  await msg(f.hub, a, { type: 'create', name: 'Alice' });
  const id = a.a.room;
  const before = structuredClone(f.hub.data.rooms);
  await msg(f.hub, b, { type: 'create', name: 'ALICE' });
  assert.equal(last(b, 'error').code, 'error.nicknameTaken');
  assert.deepEqual(f.hub.data.rooms, before);
  await msg(f.hub, b, { type: 'join', roomId: id, watch: true, name: 'alice' });
  assert.equal(last(b, 'error').code, 'error.nicknameTaken');
  assert.deepEqual(f.hub.data.rooms, before);
  assert.equal(b.a.room, null);
});

test('disconnected members reserve nicknames and reconnect to their room without a room hint', async () => {
  const f = await setup();
  const a = await user(f, 801, 'Alice');
  await msg(f.hub, a, { type: 'create', name: 'Alice' });
  const id = a.a.room;
  a.close(1000);
  const duplicate = await user(f, 802, 'alice');
  assert.equal(last(duplicate, 'error').code, 'error.nicknameTaken');
  const restored = await user(f, 801, 'Alice');
  assert.ok(last(restored, 'welcome'));
  assert.equal(restored.a.room, id);
});

test('active membership blocks other rooms including spectators and leave until forfeit', async () => {
  const f = await setup();
  const a = await user(f, 801, 'Alice');
  const b = await user(f, 802, 'Bob');
  await msg(f.hub, a, { type: 'create', name: 'Alice' });
  await msg(f.hub, b, { type: 'create', name: 'Bob' });
  const first = a.a.room,
    second = b.a.room;
  await msg(f.hub, a, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  for (const action of [
    { type: 'join', roomId: second, watch: false, name: 'Alice' },
    { type: 'join', roomId: second, watch: true, name: 'Alice' },
    { type: 'create', name: 'Alice' },
    { type: 'leave' },
  ]) {
    await msg(f.hub, a, action);
    assert.equal(last(a, 'error').code, 'error.activeGame');
    assert.equal(a.a.room, first);
  }
  a.close(1000);
  const restored = socket();
  f.sockets.push(restored);
  await msg(f.hub, restored, {
    type: 'hello',
    token: (801).toString(16).padStart(64, '0'),
    name: 'Alice',
    roomId: second,
    watch: true,
  });
  assert.equal(restored.a.room, first);
  assert.equal(restored.a.watch, false);
  await msg(f.hub, restored, { type: 'forfeit' });
  await msg(f.hub, restored, {
    type: 'join',
    roomId: second,
    watch: false,
    name: 'Alice',
  });
  assert.equal(restored.a.room, second);
  assert.equal(
    Object.values(f.hub.data.rooms).filter((room) =>
      room.members.some((m) => m?.hash === restored.a.hash),
    ).length,
    1,
  );
});

test('bot passes wait five seconds from the turn start even after a deadline extension', async () => {
  const f = await setup();
  const owner = await user(f, 901, 'Owner');
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const r = f.hub.data.rooms[owner.a.room];
  r.members[1] = { bot: true };
  r.state = startRound(newGame(['Owner', 'Bot', 'C', 'D', 'E', 'F']));
  const s = r.state;
  s.phase = 'play';
  s.turn = 1;
  s.last = 0;
  s.top = {
    type: 'single',
    power: 14,
    cards: [{ id: 'ace', rank: 14, suit: 0 }],
  };
  s.hands[1] = [{ id: 'two', rank: 2, suit: 0 }];
  s.passed = [];
  syncDeadline(s, 10000);
  s.deadline += 120000;
  await f.hub.game.advanceBots(14999);
  assert.equal(r.state.turn, 1);
  await f.hub.game.advanceBots(15000);
  assert.ok(r.state.passed.includes(1));
});

test('bot Dragon winner collects after five seconds instead of waiting thirty', async () => {
  const f = await setup();
  const owner = await user(f, 901, 'Owner');
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const r = f.hub.data.rooms[owner.a.room];
  r.members[1] = { bot: true };
  r.state = startRound(newGame(['Owner', 'Bot', 'C', 'D', 'E', 'F']));
  const s = r.state;
  s.phase = 'trick';
  s.turn = null;
  s.last = 1;
  const dragon = { id: 'dragon', special: 'dragon' };
  s.top = { type: 'single', power: 15, cards: [dragon] };
  s.pile = [dragon];
  syncDeadline(s, 10000);
  assert.equal(s.deadline, 40000);
  await f.hub.game.advanceBots(14999);
  assert.equal(r.state.phase, 'trick');
  await f.hub.game.advanceBots(15000);
  assert.equal(r.state.phase, 'play');
  assert.equal(r.state.dragonTransfer.recipient % 2, 0);
});

test('empty room expires after ten minutes despite bots and spectators, across reload', async () => {
  const f = await setup();
  const owner = await user(f, 2101);
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const id = owner.a.room;
  await msg(f.hub, owner, { type: 'action', action: { type: 'start' } });
  const watcher = await user(f, 2102);
  await msg(f.hub, watcher, {
    type: 'join',
    roomId: id,
    watch: true,
    name: 'Watch',
  });
  owner.close();
  f.hub.refreshPresence();
  const room = f.hub.data.rooms[id];
  const baseline = room.emptySince;
  assert.equal(typeof baseline, 'number');
  f.hub.refreshPresence();
  assert.equal(room.emptySince, baseline);
  await f.hub.persist();
  const restored = new Lounge(f.ctx);
  await f.ready();
  assert.equal(restored.data.rooms[id].emptySince, baseline);
  restored.data.rooms[id].lastProgress = baseline + 599999;
  assert.equal(restored.expireStalledRooms(baseline + 599999), false);
  assert.equal(restored.expireStalledRooms(baseline + 600000), true);
  assert.equal(watcher.a.room, null);
  assert.equal(restored.data.rooms[id], undefined);
});

test('player reconnect cancels empty expiry and next disconnect starts a new interval', async () => {
  const f = await setup();
  const owner = await user(f, 2103);
  await msg(f.hub, owner, { type: 'create', name: 'Owner' });
  const id = owner.a.room;
  await msg(f.hub, owner, { type: 'action', action: { type: 'start' } });
  owner.close();
  f.hub.refreshPresence();
  f.hub.data.rooms[id].emptySince = Date.now() - 500000;
  const returning = await user(f, 2103, 'Owner');
  f.hub.refreshPresence();
  assert.equal(f.hub.data.rooms[id].emptySince, null);
  returning.close();
  const before = Date.now();
  f.hub.refreshPresence();
  assert.ok(f.hub.data.rooms[id].emptySince >= before);
});

test('private rooms require codes, forbid watching and expose invites to members only', async () => {
  const f = await setup();
  const owner = await user(f, 3001);
  await msg(f.hub, owner, { type: 'create', name: 'Owner', privateRoom: true });
  const id = owner.a.room;
  const code = last(owner, 'state').value.inviteCode;
  assert.match(code, /^[A-Z0-9]{6}$/);
  const outsider = await user(f, 3002);
  assert.equal(last(outsider, 'directory').rooms[0].privateRoom, true);
  assert.equal(
    JSON.stringify(last(outsider, 'directory')).includes(code),
    false,
  );
  await msg(f.hub, outsider, {
    type: 'join',
    roomId: id,
    name: 'Guest',
    watch: false,
  });
  assert.equal(last(outsider, 'error').code, 'error.invalidInviteCode');
  await msg(f.hub, outsider, {
    type: 'join',
    roomId: id,
    name: 'Guest',
    watch: true,
  });
  assert.equal(last(outsider, 'error').code, 'error.privateSpectator');
  await msg(f.hub, outsider, { type: 'joinCode', code, name: 'Guest' });
  assert.equal(outsider.a.room, id);
  assert.equal(last(outsider, 'state').value.inviteCode, code);
  await msg(f.hub, outsider, {
    type: 'join',
    roomId: id,
    name: 'Guest',
    watch: true,
  });
  assert.equal(last(outsider, 'error').code, 'error.privateSpectator');
  outsider.close();
  const returned = await user(f, 3002, 'Guest');
  assert.equal(returned.a.room, id);
  const spy = await user(f, 3003);
  await msg(f.hub, spy, { type: 'joinCode', code: '!!!!!!', name: 'Spy' });
  assert.equal(last(spy, 'error').code, 'error.invalidInviteCode');
  assert.equal(spy.a.room, null);
  assert.equal(f.hub.data.rooms[id].members.filter(Boolean).length, 2);
});

test('private room code attempts are bounded and hello cannot bypass spectator rejection', async () => {
  const f = await setup();
  const owner = await user(f, 3011);
  await msg(f.hub, owner, { type: 'create', name: 'Owner', privateRoom: true });
  const id = owner.a.room;
  const stranger = await user(f, 3012);
  for (let i = 0; i < 6; i++)
    await msg(f.hub, stranger, {
      type: 'joinCode',
      code: '!!!!!!',
      name: 'Guest',
    });
  assert.equal(last(stranger, 'error').code, 'error.inviteRateLimit');
  stranger.close();
  const retry = await user(f, 3012);
  await msg(f.hub, retry, {
    type: 'joinCode',
    code: f.hub.data.rooms[id].inviteCode,
    name: 'Guest',
  });
  assert.equal(last(retry, 'error').code, 'error.inviteRateLimit');

  const ws = socket();
  f.sockets.push(ws);
  await msg(f.hub, ws, {
    type: 'hello',
    name: 'Spy',
    token: 'c'.repeat(64),
    roomId: id,
    watch: true,
  });
  assert.equal(last(ws, 'error').code, 'error.privateSpectator');
  assert.equal(ws.a.room, null);
  assert.equal(
    ws.messages.some((m) => m.type === 'state'),
    false,
  );
});

test('unchanged broadcasts are silent; changed rooms, personal membership and restart remain synchronized', async () => {
  const f = await setup(),
    first = await user(f, 91),
    second = await user(f, 92),
    watcher = await user(f, 93);
  await msg(f.hub, first, { type: 'create', name: 'First', privateRoom: true });
  await msg(f.hub, second, { type: 'create', name: 'Second' });
  const id = last(second, 'state').value.roomId;
  await msg(f.hub, watcher, {
    type: 'join',
    roomId: id,
    watch: true,
    name: 'Watch',
  });
  for (const ws of [first, second, watcher]) ws.messages.length = 0;
  f.hub.broadcast();
  assert.ok([first, second, watcher].every((ws) => ws.messages.length === 0));
  await msg(f.hub, second, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  for (const ws of [first, second, watcher]) ws.messages.length = 0;
  const room = f.hub.data.rooms[id];
  await msg(f.hub, second, {
    type: 'action',
    revision: room.state.revision,
    action: { type: 'grand', call: false },
  });
  assert.equal(
    first.messages.length,
    0,
    'other room and unchanged directory must stay silent',
  );
  assert.equal(second.messages.filter((m) => m.type === 'state').length, 1);
  assert.equal(watcher.messages.filter((m) => m.type === 'state').length, 1);
  assert.deepEqual(last(watcher, 'state').value.hand, []);
  assert.equal('inviteCode' in last(watcher, 'state').value, false);
  for (const ws of [first, second, watcher]) ws.messages.length = 0;
  // Deadline-only changes must not be hidden by unchanged game revision.
  room.state.deadline += 1000;
  f.hub.broadcast();
  assert.equal(last(second, 'state').value.deadline, room.state.deadline);
  assert.equal(first.messages.length, 0);
  const send = second.send;
  second.send = () => {
    throw Error('temporary socket failure');
  };
  room.state.deadline += 1000;
  second.messages.length = 0;
  f.hub.broadcast();
  assert.equal(second.messages.length, 0);
  second.send = send;
  f.hub.broadcast();
  assert.equal(last(second, 'state').value.deadline, room.state.deadline);
  assert.equal(
    second.messages.length,
    1,
    'failed delivery must remain retryable',
  );
  const rebuilt = new Lounge(f.ctx);
  await f.ready();
  rebuilt.broadcast();
  assert.ok(last(first, 'directory'));
  assert.ok(last(first, 'state').value.inviteCode);
  assert.equal(last(second, 'state').value.hand.length, 10);
  assert.deepEqual(last(watcher, 'state').value.hand, []);
});

test('failed persistence never acknowledges a move and retains pending state for retry', async () => {
  const f = await setup(),
    ws = await user(f, 94);
  await msg(f.hub, ws, { type: 'create', name: 'Tester' });
  const put = f.ctx.storage.put;
  let fail = true;
  f.ctx.storage.put = async (...args) => {
    if (fail) {
      fail = false;
      throw Error('storage unavailable');
    }
    return put(...args);
  };
  ws.messages.length = 0;
  await msg(f.hub, ws, {
    type: 'action',
    revision: 0,
    action: { type: 'start' },
  });
  assert.equal(
    ws.messages.some((m) => m.type === 'state'),
    false,
  );
  assert.ok(last(ws, 'error'));
  await f.hub.persist();
  const stored = await f.ctx.storage.get('lounge');
  assert.equal(Object.values(stored.rooms)[0].state.phase, 'grand');
});

test('disconnected activity expires after 24 hours and stays removed after reconstruction', async (t) => {
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const f = await setup();
  const ws = await user(f, 1);
  const hash = ws.a.hash;
  const at = f.hub.data.activity[hash];
  ws.close(1000);
  await f.hub.webSocketClose(ws, 1000);
  now = at + 86_400_000 - 1;
  await f.hub.alarm();
  assert.equal(f.hub.data.activity[hash], at);
  f.hub = new Lounge(f.ctx);
  await f.ready();
  now++;
  await f.hub.alarm();
  assert.equal(f.hub.data.activity[hash], undefined);
  f.hub = new Lounge(f.ctx);
  await f.ready();
  assert.equal(f.hub.data.activity[hash], undefined);
  assert.equal(f.hub.users().length, 0);
});
