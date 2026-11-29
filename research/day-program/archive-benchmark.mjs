import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { generateChoices } from './choice-data.mjs';

const { parameters } = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const games = Array.from({ length: 16 }, (_, i) => (i * 17) % 128);
const expected = new Map(),
  runs = [];
for (const fastHistory of [false, true, true, false]) {
  const started = performance.now();
  let moves = 0,
    branches = 0;
  for (const game of games) {
    const result = generateChoices({
      namespace: 'engineering-day-archive-benchmark',
      game,
      parameters,
      fastHistory,
    });
    const hash = createHash('sha256')
      .update(JSON.stringify(result))
      .digest('hex');
    if (!expected.has(game)) expected.set(game, hash);
    else assert.equal(hash, expected.get(game), `Game ${game} changed`);
    moves += result.moves + result.prefixMoves + result.branchMoves;
    branches += result.branches;
  }
  runs.push({
    fastHistory,
    games: games.length,
    elapsedMs: performance.now() - started,
    moves,
    branches,
  });
}
const mean = (fast) =>
  runs
    .filter((run) => run.fastHistory === fast)
    .reduce((sum, run) => sum + run.elapsedMs, 0) / 2;
const report = {
  passed: true,
  exactRowsActionsOutcomes: true,
  gameIds: games,
  runs,
  speedup: mean(false) / mean(true),
  expectedSHA256: Object.fromEntries(expected),
};
writeFileSync(process.argv[3], JSON.stringify(report, null, 2) + '\n', {
  flag: 'wx',
});
console.log(JSON.stringify({ passed: true, speedup: report.speedup, runs }));
