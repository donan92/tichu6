import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { act, botAction, deck, newGame, startRound } from '../src/game.js';
import { prepareTrainingDecision } from '../server/training/records.ts';
import { DISABLED_COLUMNS, humanExamples } from '../research/human/dataset.mjs';

function group(bucket) {
  for (let i = 0; ; i++) {
    const name = `human-fixture-${i}`;
    if (
      createHash('sha256').update(name).digest().readUInt32BE(0) % 10 ===
      bucket
    )
      return name;
  }
}
function fixture(bucket = 0) {
  let s = startRound(newGame(), deck());
  const events = [];
  while (!['roundEnd', 'matchEnd'].includes(s.phase)) {
    assert.ok(events.length < 2000);
    const seat =
      s.phase === 'grand'
        ? s.ready.findIndex((x) => !x)
        : s.phase === 'exchange'
          ? s.exchanges.findIndex((x) => !x)
          : s.phase === 'trick'
            ? s.last
            : s.turn;
    const a = botAction(s, seat);
    events.push(prepareTrainingDecision(s, seat, a, 'human'));
    s = act(s, seat, a);
  }
  return {
    schema: 2,
    sessions: [
      {
        id: 'synthetic-six-seat-round',
        groupId: group(bucket),
        events,
        truncated: false,
        outcome: {
          scores: s.scores,
          delta: s.delta,
          finish: s.finish,
          winner: 0,
        },
      },
    ],
  };
}

test('human adapter learns only training partition and disconnects missing inputs', () => {
  const data = fixture();
  const result = humanExamples(data);
  assert.ok(result.examples.length > 10);
  assert.equal(result.stats.invalid, 0);
  for (const example of result.examples) {
    assert.ok(example.choice >= 0 && example.choice < example.rows.length);
    assert.ok(
      example.rows.every(
        (row) =>
          row.length === 221 && DISABLED_COLUMNS.every((i) => row[i] === 0),
      ),
    );
  }
  for (const bucket of [8, 9])
    assert.equal(humanExamples(fixture(bucket)).examples.length, 0);
  for (const event of data.sessions[0].events) {
    event.publicState.hiddenHands = ['must never be model inputs'];
    event.publicState.names = ['private identity'];
    event.publicState.history = [{ type: 'play', cards: event.ownHand }];
  }
  assert.deepEqual(humanExamples(data).examples, result.examples);
});

test('human adapter uses consenting human rows even when some seats are absent', () => {
  const data = fixture();
  for (const event of data.sessions[0].events)
    if (event.seat === 5) event.source = 'bot';
  const result = humanExamples(data);
  assert.ok(result.examples.length > 0);
  assert.equal(result.stats.sixSeatRounds, 0);
  assert.ok(result.stats.ignoredBots > 0);
});
