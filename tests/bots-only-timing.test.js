import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, startRound } from '../src/game.js';
import { syncDeadline, botDelay, onlyBotsRemain } from '../src/game-timing.ts';
import { syncReconnectClock } from '../server/game/reconnect-clock.ts';

test('finished humans shorten bot collection including Dragon, but active offline humans do not', () => {
  for (const dragon of [false, true]) {
    const s = startRound(newGame());
    s.phase = 'trick';
    s.last = 1;
    s.top = { cards: [{ id: 'top', special: dragon ? 'dragon' : undefined }] };
    const bots = [false, true, true, true, true, true];
    assert.equal(onlyBotsRemain(s, bots), false);
    syncDeadline(s, 1000);
    assert.equal(s.deadline, dragon ? 31000 : 6000);
    assert.equal(botDelay(s, { type: 'collect' }, 5999), 1);
    s.hands[0] = [];
    s.deadlineKey = null;
    const room = { state: s, members: bots.map((bot) => ({ bot })) };
    syncReconnectClock(room, Array(6).fill(false), 1000);
    assert.equal(s.deadline, 2000);
    assert.equal(botDelay(s, { type: 'collect' }, 1999, 0, true), 1);
    assert.equal(botDelay(s, { type: 'collect' }, 2000, 0, true), 0);
    s.phase = 'play';
    assert.equal(botDelay(s, { type: 'play' }, 1000, 2000, true), 1000);
    assert.equal(botDelay(s, { type: 'play' }, 1500, 2000, true), 500);
    assert.equal(botDelay(s, { type: 'play' }, 2000, 0, true), 0);
    assert.equal(botDelay(s, { type: 'play' }, 1000, 2000, false), 2000);
  }
});
