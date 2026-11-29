import test from 'node:test';
import assert from 'node:assert/strict';
import {
  playPair,
  summarize,
} from '../research/declaration-integration/evaluate.mjs';

test('application evaluator completes mirrored matches with real declarations and identical round streams', () => {
  const pair = playPair({
    namespace: 'unit-integration-engine-v1',
    pair: 0,
    scenario: 'mixed',
  });
  assert.equal(pair.matches.length, 2);
  for (const match of pair.matches) {
    assert.ok(Math.max(...match.scores) >= 1000);
    assert.ok(match.moves > 0);
    assert.equal(match.decks.length, match.rounds);
    assert.equal(
      match.margin,
      match.scores[match.candidateTeam] - match.scores[1 - match.candidateTeam],
    );
    assert.ok(
      match.calls.every(
        (call) => call.delta === (call.success ? call.call : -call.call),
      ),
    );
    assert.ok(
      match.calls
        .filter((call) => call.learned)
        .every((call) => call.candidateTeam && call.call === 100),
    );
  }
  const count = Math.min(...pair.matches.map((match) => match.rounds));
  assert.deepEqual(
    pair.matches[0].decks.slice(0, count),
    pair.matches[1].decks.slice(0, count),
  );
});

test('strength summary counts full matches and keeps neural and heuristic declarations separate', () => {
  const matches = [
    {
      margin: 50,
      moves: 300,
      rounds: 3,
      calls: [
        {
          learned: true,
          candidateTeam: true,
          success: true,
          call: 100,
          delta: 100,
        },
      ],
    },
    {
      margin: -20,
      moves: 200,
      rounds: 2,
      calls: [
        {
          learned: false,
          candidateTeam: true,
          success: false,
          call: 200,
          delta: -200,
        },
        {
          learned: false,
          candidateTeam: false,
          success: true,
          call: 100,
          delta: 100,
        },
      ],
    },
  ];
  const result = summarize(
    ['team', 'mixed'].flatMap((scenario) =>
      [0, 1].map((pair) => ({ scenario, pair, matches })),
    ),
  );
  for (const row of Object.values(result)) {
    assert.equal(row.paired.games, 4);
    assert.equal(row.paired.gameWinRate, 0.5);
    assert.equal(row.paired.meanMargin, 15);
    assert.equal(row.declarations.learned.count, 2);
    assert.equal(row.declarations.candidateHeuristic.large, 2);
    assert.equal(row.declarations.incumbent.adjustment, 200);
  }
});
