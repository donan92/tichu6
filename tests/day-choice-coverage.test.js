import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import { spawnSync } from 'node:child_process';

test('coverage counts declaration roles and sampled alternatives without treating them as independent games', () => {
  const root = mkdtempSync(join(tmpdir(), 'tichu-choice-coverage-'));
  const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
  const write = (name, value) => writeFileSync(join(root, name), value);
  const row = (kind, hand, calls) => {
    const values = Array(401).fill(0);
    values[244 + kind] = 1;
    values[257] = hand / 18;
    calls.forEach((value, index) => {
      values[263 + index] = value;
    });
    return values;
  };
  try {
    const declared = [1, 1, 0.5, 0.5, 0, 0];
    const games = [
      {
        samples: [
          {
            round: 3,
            mixture: 1,
            category: 'caller',
            rows: [row(3, 9, declared), row(6, 9, declared)],
            outcomes: [{ margin: 100 }, { margin: 150 }],
          },
        ],
      },
      {
        samples: [
          {
            round: 1,
            mixture: 0,
            category: 'response',
            rows: [
              row(0, 2, [0, 0, 0, 0, 0, 0]),
              row(1, 2, [0, 0, 0, 0, 0, 0]),
            ],
            outcomes: [{ margin: 0 }, { margin: 0 }],
          },
        ],
      },
    ];
    const bytes = gzipSync(JSON.stringify(games));
    write('shard.gz', bytes);
    const manifest = JSON.stringify({
      status: 'complete',
      featureVersion: 'day-choice-public-v1',
      featureCount: 401,
      games: 2,
      samples: 2,
      rows: 4,
      shards: [{ filename: 'shard.gz', sha256: hash(bytes) }],
    });
    write('manifest.json', manifest);
    write(
      'audit.json',
      JSON.stringify({ passed: true, manifestSHA256: hash(manifest) }),
    );
    const run = (name) =>
      spawnSync(
        process.execPath,
        ['research/day-program/choice-coverage.mjs', root, join(root, name)],
        { encoding: 'utf8' },
      );
    const completed = run('report.json');
    assert.equal(completed.status, 0, completed.stderr);
    const report = JSON.parse(readFileSync(join(root, 'report.json'), 'utf8'));
    assert.equal(report.games, 2);
    assert.equal(report.rows, 4);
    assert.deepEqual(report.calls, {
      'own.large': 1,
      'teammate.small': 1,
      'opponent.small': 1,
      'opponent.large': 1,
      none: 1,
    });
    assert.deepEqual(report.handSizes, { 2: 1, 9: 1 });
    assert.equal(report.choiceHasAction.bomb, 1);
    assert.deepEqual(report.outcomes, {
      allTied: 1,
      alternativeBetter: 1,
      alternativeWorse: 0,
    });
    assert.equal(report.sampledOracleRoundMargin, 25);
    write('shard.gz', gzipSync(JSON.stringify([])));
    assert.notEqual(run('tampered.json').status, 0);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
