import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';
import { auditChoiceSplits } from '../research/day-program/choice-split-audit.mjs';

const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
function split(root, name, labels, overrides = {}) {
  const directory = join(root, name);
  mkdirSync(directory);
  const games = labels.map((label, game) => ({
    game,
    dealSHA256: hash(label),
    samples: [{ rows: [[], []] }],
  }));
  const bytes = gzipSync(JSON.stringify(games));
  writeFileSync(join(directory, 'games.json.gz'), bytes);
  const manifest = {
    status: 'complete',
    namespace: name,
    featureVersion: 'day-choice-public-v1',
    featureCount: 401,
    games: games.length,
    samples: games.length,
    rows: games.length * 2,
    parentSHA256: hash('parent'),
    shards: [
      { filename: 'games.json.gz', count: games.length, sha256: hash(bytes) },
    ],
    ...overrides,
  };
  const raw = JSON.stringify(manifest);
  writeFileSync(join(directory, 'manifest.json'), raw);
  writeFileSync(
    join(directory, 'audit.json'),
    JSON.stringify({
      passed: true,
      manifestSHA256: hash(raw),
      games: manifest.games,
      samples: manifest.samples,
      rows: manifest.rows,
    }),
  );
  return directory;
}

test('audited splits have distinct namespaces and exact initial permutations', (t) => {
  const root = mkdtempSync(join(tmpdir(), 'tichu-split-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const train = split(root, 'train', ['a', 'b']),
    validation = split(root, 'validation', ['c']);
  const report = auditChoiceSplits(train, validation);
  assert.match(report.auditorSHA256, /^[a-f0-9]{64}$/);
  assert.equal(report.disjointInitialDeals, true);
  assert.equal(report.train.games, 2);
  assert.equal(report.validation.rows, 2);
  assert.throws(() => auditChoiceSplits(train, train));
  const overlap = split(root, 'overlap', ['b']);
  assert.throws(
    () => auditChoiceSplits(train, overlap),
    /share an initial deal/,
  );
});

test('incomplete, repeated, changed and mismatched splits cannot pass', (t) => {
  const root = mkdtempSync(join(tmpdir(), 'tichu-split-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const train = split(root, 'train', ['a']);
  for (const [name, labels, override] of [
    ['incomplete', ['c'], { status: 'running' }],
    ['duplicates', ['c', 'c'], {}],
    ['wrong-parent', ['c'], { parentSHA256: hash('other') }],
    ['wrong-count', ['c'], { samples: 2 }],
    ['escape', ['c'], { shards: [{ filename: '../outside.gz' }] }],
  ])
    assert.throws(() =>
      auditChoiceSplits(train, split(root, name, labels, override)),
    );
  const changed = split(root, 'changed', ['d']);
  writeFileSync(join(changed, 'games.json.gz'), gzipSync('[]'));
  assert.throws(() => auditChoiceSplits(train, changed));
  const unsealed = split(root, 'unsealed', ['e']);
  writeFileSync(
    join(unsealed, 'audit.json'),
    JSON.stringify({ passed: false }),
  );
  assert.throws(() => auditChoiceSplits(train, unsealed));
});
