import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { BASELINE } from '../research/day-program/policy.js';

test('parent continuation artifact is sealed and independently replayed by CLI', () => {
  const root = mkdtempSync(resolve(tmpdir(), 'tichu-choice-parent-'));
  try {
    const sizes = [401, 256, 128, 64, 1];
    const model = {
      featureVersion: 'day-choice-public-v1',
      mean: Array(401).fill(0),
      scale: Array(401).fill(1),
      layers: sizes.slice(1).map((size, i) => ({
        bias: Array(size).fill(0),
        weight: Array.from({ length: size }, () => Array(sizes[i]).fill(0)),
      })),
    };
    // Prefer larger actions; this is deliberately not a neutral network.
    model.layers[0].weight[0][254] = 1;
    for (const layer of model.layers.slice(1)) layer.weight[0][0] = 1;
    const parent = resolve(root, 'source.json'),
      reference = resolve(root, 'reference.json');
    writeFileSync(parent, JSON.stringify(model));
    writeFileSync(reference, JSON.stringify({ parameters: BASELINE }));
    const out = resolve(root, 'data');
    const run = (args) =>
      spawnSync(process.execPath, args, { encoding: 'utf8', timeout: 60000 });
    const generated = run([
      'research/day-program/choice-generator.mjs',
      '--out',
      out,
      '--model',
      reference,
      '--parent',
      parent,
      '--namespace',
      'unit-parent-cli',
      '--games',
      '4',
      '--actors',
      '1',
      '--deadline',
      String(Date.now() / 1000 + 60),
      '--fast-history',
    ]);
    assert.equal(generated.status, 0, generated.stderr);
    const manifest = JSON.parse(readFileSync(resolve(out, 'manifest.json')));
    assert.equal(manifest.continuation, 'neural-parent-v1');
    assert.equal(manifest.parentThreshold, 10);
    assert.equal(
      manifest.parentSHA256,
      createHash('sha256').update(readFileSync(parent)).digest('hex'),
    );
    const audited = run(['research/day-program/choice-audit.mjs', out]);
    assert.equal(audited.status, 0, audited.stderr);
    assert.equal(
      JSON.parse(readFileSync(resolve(out, 'audit.json'))).replayed,
      4,
    );
    writeFileSync(resolve(out, 'parent.json'), '{}');
    assert.notEqual(
      run(['research/day-program/choice-audit.mjs', out]).status,
      0,
    );
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
