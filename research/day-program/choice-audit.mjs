import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';
import { generateChoices } from './choice-data.mjs';
import { generatePassChoices } from '../local/pass-data.mjs';
import { neuralChooser } from './neural-policy.js';

const root = resolve(process.argv[2]);
const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const manifestBytes = readFileSync(resolve(root, 'manifest.json'));
const manifest = JSON.parse(manifestBytes);
assert.equal(manifest.status, 'complete');
assert.ok(!manifest.curriculum || manifest.curriculum === 'declaration-v1');
assert.ok(
  !manifest.continuation ||
    ['neural-parent-v1', 'pass-base-v1'].includes(manifest.continuation),
);
const passMode = manifest.actionSpace === 'pass-v1';
assert.ok(!manifest.actionSpace || passMode);
assert.equal(manifest.continuation === 'pass-base-v1', passMode);
const cardBaseBytes = passMode
  ? readFileSync(resolve(root, 'card-base.json'))
  : null;
if (passMode) assert.equal(digest(cardBaseBytes), manifest.cardBaseSHA256);
let chooserFactory = null;
if (manifest.continuation) {
  const bytes = readFileSync(resolve(root, 'parent.json'));
  assert.equal(digest(bytes), manifest.parentSHA256);
  chooserFactory = neuralChooser(
    JSON.parse(bytes),
    manifest.parameters,
    manifest.parentThreshold,
  );
}
const replayGames = passMode ? 54 : manifest.curriculum ? 12 : 4;
const ids = new Set(),
  deals = new Set();
let samples = 0,
  rows = 0,
  replayed = 0;
for (const shard of manifest.shards) {
  const bytes = readFileSync(resolve(root, shard.filename));
  assert.equal(digest(bytes), shard.sha256);
  const games = JSON.parse(gunzipSync(bytes));
  assert.equal(games.length, shard.count);
  for (const game of games) {
    assert.ok(!ids.has(game.game) && !deals.has(game.dealSHA256));
    ids.add(game.game);
    deals.add(game.dealSHA256);
    if (manifest.curriculum) {
      const declaration = game.declaration;
      assert.equal(declaration.seat, game.game % 6);
      assert.equal(
        declaration.kind,
        Math.floor(game.game / 6) % 2 ? 'large' : 'small',
      );
      assert.equal(declaration.played, false);
      assert.equal(
        declaration.phase,
        declaration.kind === 'large' ? 'grand' : 'exchange',
      );
      assert.equal(
        new Set(declaration.visibleIds).size,
        declaration.kind === 'large' ? 10 : 18,
      );
      for (const sample of game.samples) {
        const callerOffset = (declaration.seat - sample.seat + 6) % 6;
        const expected = Array(6).fill(0);
        expected[callerOffset] = declaration.kind === 'large' ? 1 : 0.5;
        for (const row of sample.rows)
          assert.deepEqual(row.slice(263, 269), expected);
      }
    }
    samples += game.samples.length;
    for (const sample of game.samples) {
      rows += sample.rows.length;
      assert.ok(sample.rows.length >= 2 && sample.rows.length <= 4);
      assert.equal(sample.rows.length, sample.outcomes.length);
      if (passMode) {
        assert.equal(sample.rows.length, 2);
        assert.equal(sample.rows[0][252], 0);
        assert.equal(sample.rows[1][252], 1);
        assert.deepEqual(
          sample.rows[1].slice(122, 178),
          sample.rows[1].slice(0, 56),
        );
      }
      for (const row of sample.rows) {
        assert.equal(row.length, manifest.featureCount);
        assert.ok(row.every(Number.isFinite));
      }
      for (const outcome of sample.outcomes)
        assert.ok(Number.isFinite(outcome.margin));
    }
    if (game.game < replayGames) {
      assert.deepEqual(
        game,
        (passMode ? generatePassChoices : generateChoices)({
          namespace: manifest.namespace,
          game: game.game,
          parameters: manifest.parameters,
          audit: true,
          fastHistory: manifest.fastHistory === true,
          curriculum: manifest.curriculum ?? null,
          chooserFactory,
          cardBase: cardBaseBytes ? JSON.parse(cardBaseBytes) : null,
          threshold: manifest.parentThreshold,
        }),
      );
      replayed++;
    }
  }
}
assert.equal(ids.size, manifest.games);
assert.deepEqual(
  [...ids].sort((a, b) => a - b),
  Array.from({ length: manifest.games }, (_, i) => i),
);
assert.equal(samples, manifest.samples);
assert.equal(rows, manifest.rows);
assert.equal(replayed, Math.min(replayGames, manifest.games));
const report = {
  passed: true,
  manifestSHA256: digest(manifestBytes),
  games: ids.size,
  samples,
  rows,
  replayed,
};
writeFileSync(
  resolve(root, 'audit.json'),
  JSON.stringify(report, null, 2) + '\n',
  { flag: 'wx' },
);
console.log(JSON.stringify(report));
