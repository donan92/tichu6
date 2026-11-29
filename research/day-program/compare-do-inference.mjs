// Compare identical frozen policies' implementation cost, never model strength.
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';

assert.equal(
  process.argv.length,
  7,
  'Usage: compare-do-inference.mjs old-root new-root old-url new-url output',
);
const [beforeRoot, afterRoot, beforeUrl, afterUrl, output] =
  process.argv.slice(2);
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');
const scriptSHA256 = hash('research/day-program/compare-do-inference.mjs');
const read = (root, name) => JSON.parse(readFileSync(resolve(root, name)));
const manifests = [
  read(beforeRoot, 'manifest.json'),
  read(afterRoot, 'manifest.json'),
];
const urls = [beforeUrl, afterUrl].map((value) => {
  const url = new URL(value);
  assert.ok(
    url.protocol === 'http:' &&
      ['localhost', '127.0.0.1'].includes(url.hostname),
  );
  return url;
});
const roots = [beforeRoot, afterRoot];
function verify() {
  roots.forEach((root, index) => {
    const manifest = manifests[index];
    assert.equal(hash(resolve(root, 'fixtures.json')), manifest.fixturesSHA256);
    assert.equal(hash(resolve(root, 'policy.json')), manifest.policySHA256);
    for (const [name, expected] of Object.entries(manifest.sources))
      assert.equal(hash(resolve(root, 'runtime', name)), expected);
  });
}
verify();
assert.equal(manifests[0].fixturesSHA256, manifests[1].fixturesSHA256);
assert.equal(manifests[0].policySHA256, manifests[1].policySHA256);
const policy = read(beforeRoot, 'policy.json').id;
const fixtures = read(beforeRoot, 'fixtures.json');
const indices = fixtures.flatMap((fixture, index) =>
  fixture.category === 'lobby' ? [] : [index],
);
async function decision(which, fixture, allow) {
  const url = new URL(urls[which]);
  for (const [key, value] of Object.entries({
    fixture,
    policy: 'candidate',
    operation: 'decision',
    allow,
  }))
    url.searchParams.set(key, String(value));
  const response = await fetch(url, { signal: AbortSignal.timeout(30000) });
  assert.equal(response.status, 200);
  const data = await response.json();
  assert.equal(data.error, undefined);
  assert.equal(data.policy, policy);
  assert.equal(data.observations.length, 1);
  const observation = data.observations[0];
  assert.equal(
    observation.before,
    observation.after,
    'Pure decisions must not write game state',
  );
  assert.ok(
    Number.isFinite(observation.inferenceMs) && observation.inferenceMs >= 0,
  );
  return {
    action: data.action,
    calls: observation.inferenceCalls,
    ms: observation.inferenceMs,
  };
}
// Clear each warm cache to the same permission state before paired timing.
for (const fixture of indices)
  for (const which of [0, 1]) {
    await decision(which, fixture, true);
    await decision(which, fixture, false);
  }
const rows = [];
for (let round = 0; round < 8; round++) {
  const allow = round % 2 === 0;
  for (const fixture of indices) {
    const results = [];
    for (const which of round % 2 ? [1, 0] : [0, 1])
      results[which] = await decision(which, fixture, allow);
    assert.equal(results[0].calls, 1);
    assert.equal(results[1].calls, 1);
    assert.deepEqual(results[0].action, results[1].action);
    rows.push({
      round,
      fixture,
      category: fixtures[fixture].category,
      beforeMs: results[0].ms,
      afterMs: results[1].ms,
    });
  }
}
verify();
assert.equal(
  hash('research/day-program/compare-do-inference.mjs'),
  scriptSHA256,
);
const summarize = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  return {
    count: values.length,
    mean: values.reduce((a, b) => a + b, 0) / values.length,
    p95: sorted[Math.ceil(values.length * 0.95) - 1],
    max: sorted.at(-1),
  };
};
const before = summarize(rows.map((row) => row.beforeMs));
const after = summarize(rows.map((row) => row.afterMs));
const report = {
  scope:
    'Paired local Worker inference elapsed time, alternating order and permissions, same fixtures/artifact, concurrent evaluation load; not production CPU or mobile latency',
  policy,
  scriptSHA256,
  manifests: roots.map((root) => hash(resolve(root, 'manifest.json'))),
  fixtures: indices.length,
  pairedDecisions: rows.length,
  before,
  after,
  meanRatio: after.mean / before.mean,
  rows,
};
writeFileSync(output, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
console.log(
  JSON.stringify({
    pairs: rows.length,
    before,
    after,
    meanRatio: report.meanRatio,
  }),
);
