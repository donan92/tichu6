// Local-only sustained transport exercise; never a strength benchmark.
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { writeFileSync } from 'node:fs';
import WebSocket from 'ws';
import { legalPlays } from '../src/game.js';
import { botPolicy } from '../src/bot-policy.ts';
import pkg from '../package.json' with { type: 'json' };

const base = process.env.TEST_API || 'http://localhost:8787';
assert.match(base, /^http:\/\/(localhost|127\.0\.0\.1):\d+$/);
const seconds = Number(process.env.SOAK_SECONDS || 3600);
assert.ok(Number.isInteger(seconds) && seconds >= 120 && seconds <= 3600);
const output = process.env.SOAK_REPORT;
assert.ok(output, 'Specify SOAK_REPORT for durable aggregate evidence');
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const clients = [];
const groups = [];
const stats = {
  submittedActions: 0,
  staleRetries: 0,
  snapshots: 0,
  reconnects: 0,
  spectatorReselections: 0,
  completedMatches: 0,
  completedRounds: 0,
};
let closing = false;
async function health() {
  const response = await fetch(`${base}/health`, { cache: 'no-store' });
  assert.equal(response.status, 200);
  const value = await response.json();
  assert.equal(value.appVersion, pkg.version);
  assert.equal(value.botPolicyVersion, botPolicy.version);
  return value;
}
function check() {
  const failed = clients.find((c) => c.error);
  assert.ok(!failed, failed?.error);
}
async function until(fn, label) {
  const end = Date.now() + 30000;
  while (!fn()) {
    check();
    assert.ok(Date.now() < end, `Timed out: ${label}`);
    await pause(25);
  }
  check();
}
function validate(s) {
  for (const key of ['hands', 'exchanges', 'first', 'token', 'hash', 'members'])
    assert.equal(key in s, false, `Private field: ${key}`);
  if (s.spectator) {
    assert.deepEqual(s.hand, []);
    assert.equal('exchangeReview' in s, false);
    if (s.phase === 'grand')
      assert.ok(s.spectatorHands.every((hand) => hand.length === 10));
  } else assert.equal('spectatorHands' in s, false);
}
async function connect(index, previous) {
  const c = {
    name: `Soak${index}`,
    token: previous?.token || randomBytes(32).toString('hex'),
    stale: 0,
  };
  if (previous) previous.replacing = true;
  c.ws = new WebSocket(base.replace('http', 'ws') + '/lounge', {
    origin: 'http://localhost:5173',
  });
  clients.push(c);
  c.ws.on('error', (error) => {
    c.error = error.message;
  });
  c.ws.on('close', (code) => {
    if (!closing && !c.replacing) c.error = `Unexpected socket close ${code}`;
  });
  c.ws.on('message', (raw) => {
    try {
      if (raw.toString() === 'pong') return;
      const m = JSON.parse(raw);
      if (m.type === 'welcome') c.welcome = true;
      if (m.type === 'directory') c.directory = m;
      if (m.type === 'state') {
        validate(m.value);
        c.state = m.value;
        stats.snapshots++;
      }
      if (m.type === 'error') {
        if (m.code === 'error.staleState') {
          c.stale++;
          stats.staleRetries++;
        } else c.error = m.code;
      }
    } catch (error) {
      c.error = error.message;
    }
  });
  await new Promise((resolve, reject) => {
    c.ws.once('open', resolve);
    c.ws.once('error', reject);
  });
  c.ws.send(
    JSON.stringify({
      type: 'hello',
      name: c.name,
      token: c.token,
      trainingConsent: false,
      ...(previous ? { roomId: previous.state.roomId } : {}),
    }),
  );
  await until(
    () => c.welcome && c.directory && (!previous || c.state),
    'admit',
  );
  return c;
}
async function send(c, message, verify) {
  c.ws.send(JSON.stringify(message));
  await until(verify, message.type);
}
async function action(c, move) {
  const revision = c.state.revision;
  const stale = c.stale;
  stats.submittedActions++;
  await send(
    c,
    { type: 'action', revision, action: move },
    () => c.state.revision > revision || c.stale > stale,
  );
  // A broadcast may precede acceptance. Report submissions, not accepted moves.
  await pause(150);
}
async function start(group) {
  group.restarting = true;
  const c = group.people[0];
  const old = c.state?.roomId;
  await send(
    c,
    { type: 'create', name: c.name },
    () => c.state?.phase === 'lobby' && c.state.roomId !== old,
  );
  for (const spectator of group.people.slice(1))
    await send(
      spectator,
      {
        type: 'join',
        roomId: c.state.roomId,
        name: spectator.name,
        watch: true,
      },
      () => spectator.state?.roomId === c.state.roomId,
    );
  await action(c, { type: 'start' });
  await until(() => c.state.phase === 'grand', 'start');
  assert.equal(c.state.bots.filter(Boolean).length, 5);
  group.lastProgress = Date.now();
  group.lastRevision = c.state.revision;
  group.completed = new Set();
  group.restarting = false;
}
function target(s, offsets) {
  const seats = offsets.map((offset) => (s.seat + offset) % 6);
  return seats.find((seat) => s.counts[seat] > 0) ?? seats[0];
}
function moveFor(s) {
  if (s.phase === 'grand' && !s.ready[s.seat])
    return { type: 'grand', call: false };
  if (s.phase === 'exchange' && !s.exchangeReady[s.seat])
    return { type: 'exchange', ids: s.hand.slice(0, 2).map((c) => c.id) };
  if (s.phase === 'roundEnd') return { type: 'next' };
  if (s.phase === 'trick' && s.last === s.seat)
    return { type: 'collect', target: target(s, [1, 3, 5]) };
  if (s.phase !== 'play' || s.turn !== s.seat) return null;
  const wished = s.wish ? legalPlays(s.hand, s.top, s.wish) : [];
  const options = wished.length ? wished : legalPlays(s.hand, s.top);
  const chosen = options.sort(
    (a, b) => b.cards.length - a.cards.length || a.play.power - b.play.power,
  )[0];
  return chosen
    ? {
        type: 'play',
        ids: chosen.cards.map((c) => c.id),
        target: target(s, [2, 4]),
        wish: 14,
        ...(chosen.play.phoenixRank == null
          ? {}
          : { phoenixRank: chosen.play.phoenixRank }),
      }
    : { type: 'pass' };
}
let heartbeat;
let spectatorActivity;
const begun = Date.now();
try {
  const initialHealth = await health();
  const people = await Promise.all(
    Array.from({ length: 100 }, (_, i) => connect(i)),
  );
  await until(() => people.every((c) => c.directory.count === 100), 'capacity');
  assert.equal(
    people[0].directory.rooms.length,
    0,
    'Use fresh local persistence',
  );
  heartbeat = setInterval(() => {
    for (const c of clients)
      if (!c.replacing && c.ws.readyState === WebSocket.OPEN) c.ws.send('ping');
  }, 15000);
  for (let i = 0; i < 20; i++)
    groups.push({
      index: i,
      people: people.slice(i * 5, i * 5 + 5),
      progress: 0,
    });
  await Promise.all(groups.map(start));
  // Hibernation ping/pong intentionally does not reset the 30-minute user-idle
  // clock. Model active observers reselecting their current room separately.
  spectatorActivity = setInterval(() => {
    for (const group of groups) {
      if (group.restarting) continue;
      for (const c of group.people.slice(1))
        if (c.state?.roomId && c.ws.readyState === WebSocket.OPEN) {
          c.ws.send(
            JSON.stringify({
              type: 'join',
              roomId: group.people[0].state.roomId,
              name: c.name,
              watch: true,
            }),
          );
          stats.spectatorReselections++;
        }
    }
  }, 60000);
  const activeStart = Date.now();
  const end = activeStart + seconds * 1000;
  await Promise.all(
    groups.map(async (group) => {
      let reconnectAt = activeStart + Math.min(60000, seconds * 500);
      while (Date.now() < end) {
        check();
        const c = group.people[0];
        const s = c.state;
        if (s.revision !== group.lastRevision) {
          group.progress++;
          group.lastProgress = Date.now();
          group.lastRevision = s.revision;
        }
        assert.ok(
          Date.now() - group.lastProgress < 240000,
          'Room stalled four minutes',
        );
        if (
          ['roundEnd', 'matchEnd'].includes(s.phase) &&
          !group.completed.has(s.round)
        ) {
          group.completed.add(s.round);
          stats.completedRounds++;
        }
        if (s.phase === 'matchEnd') {
          group.restarting = true;
          stats.completedMatches++;
          for (const p of group.people)
            p.ws.send(JSON.stringify({ type: 'leave' }));
          await until(
            () => !c.directory.rooms.some((r) => r.id === s.roomId),
            'finished cleanup',
          );
          await start(group);
        } else if (Date.now() >= reconnectAt) {
          const restored = await connect(group.index * 5, c);
          assert.equal(restored.state.roomId, s.roomId);
          assert.equal(restored.state.seat, s.seat);
          assert.ok(restored.state.revision >= s.revision);
          assert.equal(restored.directory.count, 100);
          group.people[0] = restored;
          stats.reconnects++;
          reconnectAt = Date.now() + 300000;
        } else {
          const move = moveFor(s);
          if (move) await action(c, move);
        }
        await pause(250);
      }
    }),
  );
  check();
  assert.ok(
    groups.every((g) => g.progress >= 10),
    'Insufficient room progress',
  );
  assert.ok(stats.reconnects >= 20);
  await until(
    () => groups.every((g) => g.people.every((c) => c.directory.count === 100)),
    'final capacity',
  );
  assert.deepEqual(await health(), initialHealth);
  const report = {
    result: 'PASS',
    version: pkg.version,
    policyVersion: botPolicy.version,
    identities: 100,
    rooms: 20,
    botsPerRoom: 5,
    activeSeconds: (Date.now() - activeStart) / 1000,
    ...stats,
    minObservedRevisionsPerRoom: Math.min(...groups.map((g) => g.progress)),
    elapsedSeconds: (Date.now() - begun) / 1000,
    scope:
      'Local real Worker only. Concurrent broadcasts are not per-action acknowledgements. No production capacity or game strength claim.',
  };
  writeFileSync(output, JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report));
} finally {
  closing = true;
  clearInterval(heartbeat);
  clearInterval(spectatorActivity);
  for (const c of clients) c.ws.terminate();
}
