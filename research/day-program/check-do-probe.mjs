import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import codec from '@msgpack/msgpack/package.json' with { type: 'json' };

const root = resolve(process.argv[2]),
  endpoint = new URL(process.argv[3]),
  phase = process.argv[4];
assert.ok(
  endpoint.protocol === 'http:' &&
    ['localhost', '127.0.0.1'].includes(endpoint.hostname),
);
assert.ok(['warm', 'restored'].includes(phase));
const output = resolve(root, `result-${phase}.json`);
assert.ok(!existsSync(output), 'Never overwrite earlier probe evidence');
const read = (name) => JSON.parse(readFileSync(resolve(root, name)));
const hash = (name) =>
  createHash('sha256')
    .update(readFileSync(resolve(root, name)))
    .digest('hex');
const manifest = read('manifest.json');
assert.equal(hash('fixtures.json'), manifest.fixturesSHA256);
assert.equal(hash('policy.json'), manifest.policySHA256);
if (manifest.dependencies)
  assert.equal(manifest.dependencies[codec.name], codec.version);
for (const [name, expected] of Object.entries(manifest.sources))
  assert.equal(hash(`runtime/${name}`), expected);
const { act, deck, botAction } = await import(
  pathToFileURL(resolve(root, 'runtime/src/game.js'))
);
const { neuralPolicy } = await import(
  pathToFileURL(resolve(root, 'runtime/research/day-program/neural-policy.js'))
);
const { createChooser } = await import(
  pathToFileURL(resolve(root, 'runtime/research/day-program/policy.js'))
);
const bundled = read('policy.json');
if (manifest.packed) {
  assert.equal(hash('reference-policy.json'), manifest.referencePolicySHA256);
  assert.equal(hash('encoding.json'), manifest.encodingSHA256);
  assert.equal(bundled.model, undefined);
  assert.ok(bundled.packed);
}
const spec = manifest.packed ? read('reference-policy.json') : bundled,
  fixtures = read('fixtures.json');
if (manifest.packed) {
  const { model: _model, ...referenceSettings } = spec;
  const { packed: _packed, ...bundledSettings } = bundled;
  assert.deepEqual(bundledSettings, referenceSettings);
}
const chooseOption =
  spec.kind === 'compact' ? createChooser(spec.parameters) : null;
const policies = {
  candidate:
    spec.kind === 'compact'
      ? (state, seat, options) =>
          botAction(state, seat, { ...options, chooseOption })
      : neuralPolicy(
          spec.model,
          spec.parameters,
          spec.threshold,
          spec.declarations,
        ),
  incumbent: botAction,
};
const warm = phase === 'restored' ? read('result-warm.json') : null;
if (warm) assert.equal(warm.manifestSHA256, hash('manifest.json'));
const rows = [],
  randomDeals = {},
  timings = { candidate: [], incumbent: [] };
let requests = 0;
async function request(index, policy, operation, allow) {
  const url = new URL(endpoint);
  for (const [key, value] of Object.entries({
    fixture: index,
    policy,
    operation,
    allow,
  }))
    url.searchParams.set(key, String(value));
  const response = await fetch(url, { signal: AbortSignal.timeout(30000) });
  assert.equal(response.status, 200, await response.clone().text());
  const data = await response.json();
  requests++;
  for (const observation of data.observations) {
    assert.ok(
      Number.isFinite(observation.inferenceMs) && observation.inferenceMs >= 0,
    );
    if (observation.inferenceCalls)
      timings[policy].push(observation.inferenceMs);
  }
  return data;
}
for (const [index, fixture] of fixtures.entries()) {
  for (const [name, policy] of Object.entries(policies)) {
    const randomized = fixture.state.phase === 'lobby';
    const allowances = randomized
      ? [false]
      : phase === 'warm'
        ? [true, false]
        : [false, true];
    for (const [position, allow] of allowances.entries()) {
      const operation = randomized ? 'start' : 'transition';
      const first = await request(index, name, operation, allow);
      assert.equal(first.error, undefined);
      assert.equal(
        first.observations[0].cold,
        position === 0,
        'Expected fresh object/isolate',
      );
      if (position === 0) {
        assert.equal(
          Boolean(first.observations[0].before),
          phase === 'restored',
        );
        if (phase === 'restored') {
          const transition = first.observations.at(-1);
          assert.equal(
            transition.before,
            transition.after,
            'Persisted identical transition retry must survive restart',
          );
        }
      }
      if (randomized) {
        assert.equal(first.state.phase, 'grand');
        assert.ok(first.state.hands.every((hand) => hand.length === 18));
        assert.ok(first.state.first.every((hand) => hand.length === 10));
        assert.deepEqual(
          first.state.hands
            .flat()
            .map((card) => card.id)
            .sort(),
          deck()
            .map((card) => card.id)
            .sort(),
        );
        if (warm)
          assert.deepEqual(
            first.state,
            warm.randomDeals[name],
            'Restart must not redeal randomized cards',
          );
        randomDeals[name] = first.state;
      } else {
        const action = policy(fixture.state, fixture.seat, {
          allowDeclarations: allow,
        });
        assert.deepEqual(first.action, action);
        assert.deepEqual(first.state, act(fixture.state, fixture.seat, action));
        assert.equal(
          first.observations[0].inferenceCalls,
          1,
          'Permission change must invalidate decision cache',
        );
        if (!allow)
          assert.ok(
            action.type !== 'tichu' &&
              !(action.type === 'grand' && action.call),
          );
      }
      const repeat = await request(index, name, operation, allow);
      assert.equal(repeat.error, undefined);
      assert.deepEqual(repeat.state, first.state);
      assert.deepEqual(repeat.action, first.action);
      for (const observation of repeat.observations) {
        assert.equal(observation.cold, false);
        assert.equal(observation.before, first.observations.at(-1).after);
        assert.equal(observation.after, observation.before);
        assert.equal(observation.inferenceCalls, 0);
      }
      const invalid = await request(index, name, 'invalid', allow);
      assert.ok(invalid.error && invalid.error !== 'unexpected-probe-error');
      assert.equal(invalid.observations.length, 1);
      assert.equal(
        invalid.observations[0].before,
        invalid.observations[0].after,
        'Rejected action must not overwrite durable retry',
      );
      rows.push({
        fixture: fixture.id,
        category: fixture.category,
        inferenceElapsedMs: first.observations.reduce(
          (sum, row) => sum + row.inferenceMs,
          0,
        ),
        name,
        allow,
        randomized,
        restored: phase === 'restored',
        exactActionAndState: true,
        cachedRepeat: true,
        invalidPreserved: true,
      });
    }
  }
}
const summarize = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  return {
    count: sorted.length,
    mean: sorted.length
      ? sorted.reduce((a, b) => a + b, 0) / sorted.length
      : null,
    p95: sorted[Math.floor(sorted.length * 0.95)] ?? null,
    max: sorted.at(-1) ?? null,
  };
};
const result = {
  scope:
    'Actual local RoomEngine via GameExecutor/SQLite DO; elapsed timings under concurrent training, not production CPU or capacity',
  manifestSHA256: hash('manifest.json'),
  phase,
  fixtures: fixtures.length,
  requests,
  rows,
  inferenceElapsedMs: Object.fromEntries(
    Object.entries(timings).map(([name, values]) => [name, summarize(values)]),
  ),
  ordinaryElapsedMs: Object.fromEntries(
    Object.keys(policies).map((name) => [
      name,
      summarize(
        rows
          .filter(
            (row) =>
              row.name === name &&
              !row.randomized &&
              !row.category.startsWith('dense-') &&
              !row.allow,
          )
          .map((row) => row.inferenceElapsedMs),
      ),
    ]),
  ),
  denseElapsedMs: Object.fromEntries(
    Object.keys(policies).map((name) => [
      name,
      summarize(
        rows
          .filter(
            (row) =>
              row.name === name &&
              row.category.startsWith('dense-') &&
              !row.allow,
          )
          .map((row) => row.inferenceElapsedMs),
      ),
    ]),
  ),
  randomDeals,
};
assert.equal(
  result.denseElapsedMs.candidate.count,
  manifest.denseFixtures ?? 0,
);
result.latencyTargets = { ordinaryP95Ms: 100, denseP95Ms: 250, maxMs: 1000 };
result.latencyPassed =
  result.ordinaryElapsedMs.candidate.p95 < 100 &&
  (!result.denseElapsedMs.candidate.count ||
    result.denseElapsedMs.candidate.p95 < 250) &&
  result.inferenceElapsedMs.candidate.max < 1000;
writeFileSync(output, JSON.stringify(result, null, 2) + '\n', { flag: 'wx' });
console.log(
  JSON.stringify({
    phase,
    fixtures: fixtures.length,
    requests,
    checks: rows.length,
    inferenceElapsedMs: result.inferenceElapsedMs,
    ordinaryElapsedMs: result.ordinaryElapsedMs,
    denseElapsedMs: result.denseElapsedMs,
    latencyPassed: result.latencyPassed,
  }),
);

assert.ok(
  result.latencyPassed,
  'Local engineering latency guardrail missed; evidence preserved',
);
