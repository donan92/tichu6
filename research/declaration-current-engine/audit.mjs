import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { generateContext } from './generate.mjs';

const out = resolve(process.argv[2]);
const hash = (value) => createHash('sha256').update(value).digest('hex');
const manifest = JSON.parse(readFileSync(resolve(out, 'manifest.json')));
const seal = JSON.parse(readFileSync(resolve(out, 'seal.json')));
assert.equal(seal.smoke, false);
assert.deepEqual(manifest.source, seal.source);
for (const [path, expected] of Object.entries(seal.source))
  assert.equal(hash(readFileSync(path)), expected);
let replayed = 0;
for (const split of ['train', 'validation']) {
  const data = readFileSync(resolve(out, `${split}.jsonl`));
  assert.equal(hash(data), seal.files[`${split}.jsonl`]);
  const rows = data
    .toString()
    .trim()
    .split('\n')
    .map(JSON.parse)
    .sort((a, b) => a.index - b.index);
  assert.equal(rows.length, split === 'train' ? 4096 : 768);
  // Fixed evenly spaced sample, independent of gain/prediction/outcome quality.
  for (let i = 0; i < 16; i++) {
    const row = rows[Math.floor((i * rows.length) / 16)];
    const replay = generateContext({
      namespace: manifest.namespace,
      split,
      index: row.index,
      worlds: split === 'train' ? 8 : 16,
    });
    assert.deepEqual(replay, row);
    replayed++;
  }
}
writeFileSync(
  resolve(out, 'audit.json'),
  JSON.stringify(
    {
      passed: true,
      files: seal.files,
      replayedContexts: replayed,
      replayedBranches: 768,
      auditedAt: new Date().toISOString(),
    },
    null,
    2,
  ) + '\n',
  { flag: 'wx' },
);
console.log(JSON.stringify({ passed: true, replayedContexts: replayed }));
