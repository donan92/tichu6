import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, isAbsolute } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { neuralPolicy } from './neural-policy.js';
import { simulatePair } from './simulation.mjs';
import { ActorPool } from './pool.mjs';

const read = (path) => JSON.parse(readFileSync(path));
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');
const spec = read(process.argv[2]),
  frozen = resolve(process.argv[3]);
assert.equal(spec.kind, 'neural');
assert.ok(isAbsolute(spec.path));
assert.equal(spec.threshold, 10);
assert.equal(spec.declarations, undefined);
assert.equal(
  hash(spec.path),
  '4027ff645df1fc5dab3ec530c8853697433560e4bf8ec445c7b9ae5fc496ff8c',
);
const sources = read(resolve(frozen, 'sources.json'));
for (const [name, expected] of Object.entries(sources))
  assert.equal(hash(resolve(frozen, name)), expected);
const beforePolicy = await import(
  pathToFileURL(resolve(frozen, 'research/day-program/neural-policy.js'))
);
const beforeSimulation = await import(
  pathToFileURL(resolve(frozen, 'research/day-program/simulation.mjs'))
);
const model = read(spec.path);
const declarations = { large: 5.5, small: 7 };
const before = beforePolicy.neuralPolicy(
  model,
  spec.parameters,
  spec.threshold,
);
const after = neuralPolicy(
  model,
  spec.parameters,
  spec.threshold,
  declarations,
);
const report = {
  purpose:
    'Separate engineering full-trace/actor parity; not strength evidence',
  modelSHA256: hash(spec.path),
  priorSourceHashes: sources,
  currentSources: Object.fromEntries(
    [
      'src/game.js',
      'src/bot-declaration.js',
      'research/day-program/neural-policy.js',
      'research/day-program/declaration-policy.js',
      'research/day-program/simulation.mjs',
      'research/day-program/pool.mjs',
      'research/day-program/worker.mjs',
      'research/day-program/calibration-smoke.mjs',
    ].map((name) => [name, hash(name)]),
  ),
  matches: 0,
  actions: 0,
  results: [],
};
for (const scenario of ['team', 'mixed', 'duo']) {
  const options = {
    namespace: 'day-calibration-engineering-20261129-v1',
    pair: 7,
    mode: 'match',
    scenario,
    fastHistory: true,
  };
  const expected = beforeSimulation.simulatePair({
    ...options,
    actionForCandidate: before,
  });
  const actual = simulatePair({
    ...options,
    actionForCandidate: after,
    trackCalls: true,
  });
  assert.deepEqual(
    actual.results.map(({ calls: _calls, ...rest }) => rest),
    expected.results,
  );
  report.matches += 2;
  report.actions += actual.results.reduce(
    (sum, result) => sum + result.moves,
    0,
  );
  report.results.push({
    scenario,
    pair: actual.pair,
    traces: actual.results.map((r) => r.traceSHA256),
  });
}
const pool = new ActorPool(1);
try {
  for (const calls of [
    { large: 3.5, small: 5 },
    declarations,
    { large: 7.5, small: 9 },
  ]) {
    const options = {
      namespace: 'day-calibration-actor-engineering-20261129-v1',
      pair: 5,
      mode: 'round',
      scenario: 'mixed',
      fastHistory: true,
      trackCalls: true,
    };
    const action = neuralPolicy(model, spec.parameters, spec.threshold, calls);
    const expected = simulatePair({ ...options, actionForCandidate: action });
    const actual = await pool.evaluate({
      ...options,
      pairStart: 5,
      pairs: 1,
      models: [{ ...spec, declarations: calls }],
    });
    assert.deepEqual(actual.models[0], [expected]);
  }
} finally {
  await pool.close();
}
report.actorCases = 3;
report.passed = true;
writeFileSync(process.argv[4], JSON.stringify(report, null, 2) + '\n', {
  flag: 'wx',
});
console.log(
  JSON.stringify({
    passed: true,
    matches: report.matches,
    actions: report.actions,
    actorCases: report.actorCases,
  }),
);
