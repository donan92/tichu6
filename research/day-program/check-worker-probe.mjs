import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { createWorkerProbe } from './worker-probe-runtime.mjs';

const root = resolve(process.argv[2]);
const endpoint = new URL(process.argv[3]);
assert.ok(
  endpoint.protocol === 'http:' &&
    ['localhost', '127.0.0.1'].includes(endpoint.hostname),
);
const read = (file) => JSON.parse(readFileSync(resolve(root, file), 'utf8'));
const manifest = read('manifest.json');
const hash = (file) =>
  createHash('sha256')
    .update(readFileSync(resolve(root, file)))
    .digest('hex');
assert.equal(hash('fixtures.json'), manifest.fixturesSHA256);
assert.equal(hash('policies.json'), manifest.policiesSHA256);
const fixtures = read('fixtures.json');
const policies = read('policies.json');
const local = createWorkerProbe(fixtures, policies);
const reports = [];
const summarize = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  return {
    count: values.length,
    mean: values.reduce((a, b) => a + b, 0) / values.length,
    median: sorted[Math.floor(sorted.length / 2)],
    p95: sorted[Math.floor(sorted.length * 0.95)],
    max: sorted.at(-1),
  };
};
const expected = await Promise.all(
  policies.map(async (_, policy) => {
    const result = await local
      .fetch(new Request(`http://localhost/?policy=${policy}`))
      .json();
    return result.rows.map(({ id, action }) => ({ id, action }));
  }),
);
const measurements = policies.map(() => ({ timings: [], wall: [], cold: [] }));
// Reverse the order on alternating repetitions to reduce systematic warmup/order effects.
for (let repetition = 0; repetition < 9; repetition++) {
  const order = policies.map((_, i) => i);
  if (repetition % 2) order.reverse();
  for (const policy of order) {
    const url = new URL(endpoint);
    url.searchParams.set('policy', policy);
    const start = performance.now();
    const response = await fetch(url, { signal: AbortSignal.timeout(30000) });
    assert.equal(response.status, 200, await response.clone().text());
    const result = await response.json();
    const wallMs = performance.now() - start;
    assert.deepEqual(
      result.rows.map(({ id, action }) => ({ id, action })),
      expected[policy],
    );
    assert.ok(
      result.rows.every(
        (row) => Number.isFinite(row.elapsedMs) && row.elapsedMs >= 0,
      ),
    );
    if (repetition === 0)
      measurements[policy].cold.push({
        initializationMs: result.initializationMs,
        wallMs,
        cold: result.cold,
      });
    else {
      measurements[policy].timings.push(
        ...result.rows.map((row) => row.elapsedMs),
      );
      measurements[policy].wall.push(wallMs);
    }
  }
}
for (const [index, { timings, wall, cold }] of measurements.entries())
  reports.push({
    policy: policies[index].id,
    calls: timings.length,
    inferenceElapsedMs: summarize(timings),
    fullRequestWallMs: summarize(wall),
    firstRequest: cold[0],
    exactNodeActionParity: true,
    acceptedByEngine: true,
  });
const result = {
  scope:
    'Local workerd, real synthetic game decisions; not production CPU accounting or service capacity',
  limitations: [
    'Concurrent 14 data + 2 evaluation actors can inflate elapsed times',
    'No Durable Object persistence/transport measured',
    'Engineering states do not establish rare-case maximum cost',
  ],
  manifestSHA256: hash('manifest.json'),
  fixtures: fixtures.length,
  reports,
};
assert.ok(
  reports.some((r) => r.inferenceElapsedMs.max > 0),
  'Local timer did not advance',
);
writeFileSync(
  resolve(root, 'result.json'),
  JSON.stringify(result, null, 2) + '\n',
  { flag: 'wx' },
);
console.log(JSON.stringify(result, null, 2));
