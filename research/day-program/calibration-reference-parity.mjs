import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';

// Re-run only the reference on identical development deals, without the wrapper.
// No new policy selection or final population is involved.
const root = resolve(process.argv[2]),
  runtime = resolve(process.argv[3]);
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');
const read = (path) => JSON.parse(readFileSync(path));
const manifest = read(resolve(root, 'manifest.json'));
assert.equal(read(resolve(root, 'status.json')).status, 'complete');
for (const [name, expected] of Object.entries(manifest.sources))
  assert.equal(hash(resolve(runtime, name)), expected);
for (const [path, expected] of Object.entries(manifest.artifacts))
  assert.equal(hash(path), expected);
const specification = manifest.models[4];
assert.deepEqual(specification.declarations, { large: 5.5, small: 7 });
const { declarations: _declarations, ...original } = specification;
const { ActorPool } = await import(
  pathToFileURL(resolve(runtime, 'research/day-program/pool.mjs'))
);
const pool = new ActorPool(16);
const timeout = setTimeout(
  () => {
    void pool.close();
  },
  10 * 60 * 1000,
);
const report = {
  purpose:
    'Complete reference-cell trace/call parity, not a new strength comparison',
  manifestSHA256: hash(resolve(root, 'manifest.json')),
  checkerSHA256: hash(new URL(import.meta.url)),
  modelSHA256: hash(original.path),
  scenarios: [],
  matches: 0,
  actions: 0,
};
try {
  for (const [scenario, [pairs, mode]] of Object.entries(manifest.scenarios)) {
    assert.ok(['team', 'mixed', 'duo'].includes(scenario));
    assert.equal(mode, 'match');
    const expected = read(resolve(root, `${scenario}-4.json`));
    assert.deepEqual(expected.model, specification);
    const started = performance.now();
    const actual = await pool.evaluate({
      namespace: `day-declaration-calibration-20261129-v1:${scenario}`,
      models: [original],
      pairs,
      mode,
      scenario,
      fastHistory: true,
      trackCalls: true,
    });
    assert.deepEqual(
      actual.models[0],
      expected.pairs,
      'Reference wrapper changed gameplay',
    );
    const actions = expected.pairs
      .flatMap((pair) => pair.results)
      .reduce((sum, result) => sum + result.moves, 0);
    report.scenarios.push({
      scenario,
      pairs,
      actions,
      elapsedMs: performance.now() - started,
      peakRss: actual.peakRss,
    });
    report.matches += pairs * 2;
    report.actions += actions;
    console.log(JSON.stringify({ scenario, pairs, passed: true }));
  }
  report.passed = true;
  writeFileSync(process.argv[4], JSON.stringify(report, null, 2) + '\n', {
    flag: 'wx',
  });
} finally {
  clearTimeout(timeout);
  await pool.close();
}
