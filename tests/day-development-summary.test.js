import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';

test('development comparisons preserve pair alignment against each compact reference', () => {
  const root = mkdtempSync(join(tmpdir(), 'tichu-summary-'));
  const write = (name, value) =>
    writeFileSync(join(root, name), JSON.stringify(value));
  const run = (references, name = 'result.json') =>
    spawnSync(
      process.execPath,
      [
        'research/day-program/summarize-development.mjs',
        root,
        'neural',
        join(root, name),
        references,
      ],
      { encoding: 'utf8' },
    );
  try {
    write('status.json', { status: 'complete' });
    write('manifest.json', { models: [[0], [1]] });
    for (const scenario of ['team', 'mixed']) {
      for (const index of [0, 1])
        write(`${scenario}-${index}.json`, {
          pairs: [0, 1].map((pair) => ({
            pair,
            results: [{ margin: index ? 20 : 10 }, { margin: index ? 5 : -5 }],
          })),
        });
    }
    const result = run('0,1');
    assert.equal(result.status, 0, result.stderr);
    const data = JSON.parse(readFileSync(join(root, 'result.json'), 'utf8'));
    const refs = data.scenarios.team[1].relativeToCandidates;
    assert.equal(refs[0].meanMarginChange, 10);
    assert.equal(refs[0].winRateChange, 0.5);
    assert.deepEqual(refs[1].marginChange95, [0, 0]);
    assert.deepEqual(refs[1].winRateChange95, [0, 0]);
    assert.notEqual(run('2', 'bad-reference.json').status, 0);
    const changed = JSON.parse(readFileSync(join(root, 'team-1.json'), 'utf8'));
    changed.pairs.reverse();
    write('team-1.json', changed);
    assert.notEqual(run('0,1', 'misaligned.json').status, 0);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
