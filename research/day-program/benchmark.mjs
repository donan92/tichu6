import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { ActorPool } from './pool.mjs';
import { BASELINE } from './policy.js';

const output = resolve(process.argv[2]);
mkdirSync(output, { recursive: false });
const models = [BASELINE, [...BASELINE.slice(0, 8), 0.5]];
const rows = [];
let reference;
for (const actors of [8, 12, 14, 16]) {
  const pool = new ActorPool(actors);
  try {
    await pool.evaluate({
      namespace: 'day-resource-warmup-20261129',
      models,
      pairs: 16,
    });
    for (let repeat = 0; repeat < 3; repeat++) {
      const result = await pool.evaluate({
        namespace: `day-resource-benchmark-20261129:${repeat}`,
        models,
        pairs: 128,
      });
      const evidence = result.models;
      if (actors === 8) {
        reference ||= [];
        reference[repeat] = evidence;
      } else
        assert.deepEqual(
          evidence,
          reference[repeat],
          'Concurrency changed outcomes',
        );
      const rounds = evidence
        .flat()
        .flatMap((pair) => pair.results)
        .reduce((sum, match) => sum + match.rounds, 0);
      rows.push({
        actors,
        repeat,
        rounds,
        elapsedMs: result.elapsedMs,
        roundsPerSecond: (rounds * 1000) / result.elapsedMs,
        peakRss: result.peakRss,
      });
      console.log(JSON.stringify(rows.at(-1)));
    }
  } finally {
    await pool.close();
  }
}
writeFileSync(
  resolve(output, 'result.json'),
  JSON.stringify({ rows, outcomeParity: true }, null, 2) + '\n',
  { flag: 'wx' },
);
