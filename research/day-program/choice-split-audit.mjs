import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { gunzipSync } from 'node:zlib';

const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');

function auditedSplit(directory) {
  const root = resolve(directory),
    manifestBytes = readFileSync(resolve(root, 'manifest.json')),
    auditBytes = readFileSync(resolve(root, 'audit.json')),
    manifest = JSON.parse(manifestBytes),
    audit = JSON.parse(auditBytes);
  assert.equal(manifest.status, 'complete');
  assert.equal(manifest.featureVersion, 'day-choice-public-v1');
  assert.equal(manifest.featureCount, 401);
  assert.ok(
    typeof manifest.namespace === 'string' && manifest.namespace.length,
  );
  assert.ok(Number.isSafeInteger(manifest.games) && manifest.games > 0);
  assert.equal(audit.passed, true);
  assert.equal(audit.manifestSHA256, hash(manifestBytes));
  for (const key of ['games', 'samples', 'rows'])
    assert.equal(audit[key], manifest[key]);
  const ids = new Set(),
    deals = new Set();
  let samples = 0,
    rows = 0;
  for (const shard of manifest.shards) {
    const filename = resolve(root, shard.filename);
    assert.ok(filename.startsWith(root + sep), 'Shard must stay inside split');
    const bytes = readFileSync(filename);
    assert.equal(hash(bytes), shard.sha256);
    const games = JSON.parse(gunzipSync(bytes));
    assert.equal(games.length, shard.count);
    for (const game of games) {
      assert.ok(
        Number.isSafeInteger(game.game) &&
          game.game >= 0 &&
          game.game < manifest.games &&
          !ids.has(game.game),
      );
      assert.match(game.dealSHA256, /^[a-f0-9]{64}$/);
      assert.ok(
        !deals.has(game.dealSHA256),
        'Repeated initial deal within split',
      );
      ids.add(game.game);
      deals.add(game.dealSHA256);
      samples += game.samples.length;
      for (const sample of game.samples) rows += sample.rows.length;
    }
  }
  assert.equal(ids.size, manifest.games);
  assert.equal(samples, manifest.samples);
  assert.equal(rows, manifest.rows);
  return {
    manifest,
    deals,
    summary: {
      namespace: manifest.namespace,
      games: ids.size,
      samples,
      rows,
      manifestSHA256: hash(manifestBytes),
      auditSHA256: hash(auditBytes),
    },
  };
}

/** Sidecar integrity check; it neither fits a model nor reads a final population. */
export function auditChoiceSplits(trainDirectory, validationDirectory) {
  const train = auditedSplit(trainDirectory),
    validation = auditedSplit(validationDirectory);
  assert.notEqual(train.manifest.namespace, validation.manifest.namespace);
  for (const key of [
    'parameters',
    'modelSHA256',
    'parentSHA256',
    'parentThreshold',
    'curriculum',
    'continuation',
    'fastHistory',
  ])
    assert.deepEqual(train.manifest[key], validation.manifest[key]);
  for (const deal of validation.deals)
    assert.ok(
      !train.deals.has(deal),
      'TRAIN and validation share an initial deal',
    );
  return {
    purpose:
      'Audited TRAIN/validation initial-deal separation, not strength evidence',
    auditorSHA256: hash(readFileSync(fileURLToPath(import.meta.url))),
    train: train.summary,
    validation: validation.summary,
    disjointInitialDeals: true,
    limitation:
      'This compares exact first-round physical-card permutations; later states or related hands are not asserted unique.',
  };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  assert.equal(
    process.argv.length,
    5,
    'Usage: choice-split-audit TRAIN VAL REPORT',
  );
  const report = auditChoiceSplits(process.argv[2], process.argv[3]);
  writeFileSync(process.argv[4], JSON.stringify(report, null, 2) + '\n', {
    flag: 'wx',
  });
  console.log(JSON.stringify(report));
}
