// One owned room only. Explicit opt-in is required for the production origin.
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { writeFileSync } from 'node:fs';
import WebSocket from 'ws';
import { legalPlays } from '../src/game.js';
import { verifyServerVersion } from './check-deployed-version.mjs';

const base = process.env.TEST_API || 'http://localhost:8795';
const local = /^http:\/\/(localhost|127\.0\.0\.1):\d+$/.test(base);
assert.ok(
  local ||
    (base === 'https://tichu6-server.kelp-swaths-7q.workers.dev' &&
      process.env.ALLOW_PRODUCTION_SMOKE === 'true'),
  'Explicit production smoke opt-in required',
);
assert.ok(process.env.SMOKE_REPORT, 'Specify an aggregate SMOKE_REPORT path');
const origin = local ? 'http://localhost:5173' : 'https://tichu6.pages.dev';
const name = `Sm${randomBytes(3).toString('hex')}`;
const token = randomBytes(32).toString('hex');
const sockets = [];
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let current;
let ownedRoom;
let cleanup = false;
let failure;
let closing = false;
let heartbeat;
const report = {
  scope:
    'One owned room, one identity, five server bots. Not a load or strength test.',
  botProgressSnapshots: 0,
  botCardsPlayed: 0,
  staleRetries: 0,
  reconnected: false,
};

async function until(fn, label, timeout = 30000, tolerateError = false) {
  const end = Date.now() + timeout;
  while (!fn()) {
    if (!tolerateError && current?.error) throw Error(current.error);
    assert.ok(Date.now() < end, `Timed out: ${label}`);
    await pause(50);
  }
}
async function connect(roomId) {
  const c = { stale: 0 };
  c.ws = new WebSocket(base.replace(/^http/, 'ws') + '/lounge', { origin });
  sockets.push(c.ws);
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
        const next = m.value;
        assert.ok(
          !('hands' in next) && !('spectatorHands' in next),
          'Player projection leaked hands',
        );
        if (
          c.state?.roomId === next.roomId &&
          c.state.round === next.round &&
          ['play', 'trick'].includes(c.state.phase)
        ) {
          const removed = next.bots.reduce(
            (sum, bot, seat) =>
              sum +
              (bot ? Math.max(0, c.state.counts[seat] - next.counts[seat]) : 0),
            0,
          );
          if (removed) {
            report.botProgressSnapshots++;
            report.botCardsPlayed += removed;
          }
        }
        c.state = next;
      }
      if (m.type === 'error') {
        if (m.code === 'error.staleState') {
          c.stale++;
          report.staleRetries++;
        } else c.error = m.code;
      }
    } catch (error) {
      c.error = error.message;
    }
  });
  await new Promise((resolve, reject) => {
    const timer = setTimeout(
      () => reject(Error('Socket opening timeout')),
      15000,
    );
    c.ws.once('open', () => {
      clearTimeout(timer);
      resolve();
    });
    c.ws.once('error', (error) => {
      clearTimeout(timer);
      reject(error);
    });
  });
  c.ws.send(
    JSON.stringify({
      type: 'hello',
      name,
      token,
      trainingConsent: false,
      ...(roomId ? { roomId } : {}),
    }),
  );
  current = c;
  await until(
    () => c.welcome && c.directory && (!roomId || c.state),
    'admission',
  );
  return c;
}
async function action(move) {
  const c = current,
    revision = c.state.revision,
    stale = c.stale;
  c.ws.send(JSON.stringify({ type: 'action', revision, action: move }));
  await until(
    () => c.state.revision > revision || c.stale > stale,
    'action progress',
  );
  await pause(200);
}
function move(s) {
  const target = (offsets) => {
    const seats = offsets.map((offset) => (s.seat + offset) % 6);
    return seats.find((seat) => s.counts[seat] > 0) ?? seats[0];
  };
  if (s.phase === 'grand' && !s.ready[s.seat])
    return { type: 'grand', call: false };
  if (s.phase === 'exchange' && !s.exchangeReady[s.seat])
    return { type: 'exchange', ids: s.hand.slice(0, 2).map((c) => c.id) };
  if (s.phase === 'trick' && s.last === s.seat)
    return { type: 'collect', target: target([1, 3, 5]) };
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
        target: target([2, 4]),
        wish: 14,
        ...(chosen.play.phoenixRank == null
          ? {}
          : { phoenixRank: chosen.play.phoenixRank }),
      }
    : { type: 'pass' };
}
try {
  report.health = await verifyServerVersion(base);
  await connect();
  heartbeat = setInterval(() => {
    if (current.ws.readyState === WebSocket.OPEN) current.ws.send('ping');
  }, 15000);
  current.ws.send(JSON.stringify({ type: 'create', name }));
  await until(() => current.state?.phase === 'lobby', 'owned room');
  ownedRoom = current.state.roomId;
  await action({ type: 'start' });
  await until(() => current.state.phase === 'grand', 'initial deal');
  assert.equal(current.state.hand.length, 10);
  assert.equal(current.state.bots.filter(Boolean).length, 5);
  const end = Date.now() + 180000;
  while (report.botProgressSnapshots < 4 || !report.reconnected) {
    assert.ok(Date.now() < end, 'Live bot progress timeout');
    if (current.error) throw Error(current.error);
    const s = current.state;
    if (report.botProgressSnapshots >= 2 && !report.reconnected) {
      current.replacing = true;
      const restored = await connect(ownedRoom);
      assert.equal(restored.state.roomId, ownedRoom);
      assert.equal(restored.state.seat, s.seat);
      assert.ok(restored.state.revision >= s.revision);
      report.reconnected = true;
    } else {
      const next = move(s);
      if (next) await action(next);
    }
    await pause(250);
  }
  if (current.error) throw Error(current.error);
  assert.deepEqual(await verifyServerVersion(base), report.health);
} catch (error) {
  failure = error;
} finally {
  clearInterval(heartbeat);
  if (ownedRoom && current?.ws.readyState === WebSocket.OPEN) {
    try {
      current.ws.send(
        JSON.stringify({
          type: ['lobby', 'matchEnd'].includes(current.state.phase)
            ? 'leave'
            : 'forfeit',
        }),
      );
      await until(
        () => !current.directory.rooms.some((r) => r.id === ownedRoom),
        'owned room cleanup',
        15000,
        true,
      );
      cleanup = true;
    } catch {
      failure ??= Error('Owned room cleanup not confirmed');
    }
  }
  closing = true;
  for (const ws of sockets) ws.terminate();
  report.cleanedUp = cleanup;
  report.passed = !failure && cleanup;
  if (failure) report.error = failure.message;
  writeFileSync(
    process.env.SMOKE_REPORT,
    JSON.stringify(report, null, 2) + '\n',
  );
}
console.log(JSON.stringify(report));
if (failure) throw failure;
assert.ok(report.passed);
