// Engineering microbenchmark, never match-strength or final-confirmation data.
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { performance } from 'node:perf_hooks';
import { predictor } from './neural-policy.js';
import { FEATURE_COUNT, OWN_FEATURE_COUNT } from './neural-features.js';
import { decodePackedNetwork } from '../../src/bot-network.ts';
import { botPolicySpecification } from '../../src/bot-policy.ts';

assert.equal(
  process.argv.length,
  4,
  'Usage: prefix-benchmark.mjs frozen-runtime output',
);
const runtime = resolve(process.argv[2]);
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');
const scriptSHA256 = hash('research/day-program/prefix-benchmark.mjs');
const inferenceSHA256 = hash('research/day-program/neural-policy.js');
const frozen = JSON.parse(readFileSync(resolve(runtime, 'sources.json')));
for (const [name, expected] of Object.entries(frozen))
  assert.equal(hash(resolve(runtime, name)), expected);
const { predictor: originalPredictor } = await import(
  pathToFileURL(resolve(runtime, 'research/day-program/neural-policy.js'))
);
const network = decodePackedNetwork(botPolicySpecification.packed);
const original = originalPredictor(network),
  optimized = predictor(network);
let seed = 20261130;
const random = () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 2 ** 32;
};
const groups = [2, 4, 8, 16].flatMap((count) =>
  Array.from({ length: 8 }, () => {
    const prefix = Array.from(
      { length: OWN_FEATURE_COUNT },
      () => random() * 2 - 1,
    );
    return Array.from({ length: count }, () => [
      ...prefix,
      ...Array.from(
        { length: FEATURE_COUNT - OWN_FEATURE_COUNT },
        () => random() * 2 - 1,
      ),
    ]);
  }),
);
let verified = 0;
for (const rows of groups) {
  const prepared = optimized.withPrefix(rows[0], OWN_FEATURE_COUNT);
  for (const row of rows) {
    assert.ok(
      Object.is(original(row), optimized(row)),
      'Ordinary predictor changed arithmetic',
    );
    assert.ok(
      Object.is(original(row), prepared(row)),
      'Prepared predictor changed arithmetic',
    );
    verified++;
  }
}
const elapsed = (prepared) => {
  let checksum = 0;
  const start = performance.now();
  for (let repeat = 0; repeat < 4; repeat++)
    for (const rows of groups) {
      const predict = prepared
        ? optimized.withPrefix(rows[0], OWN_FEATURE_COUNT)
        : original;
      for (const row of rows) checksum += predict(row);
    }
  return { ms: performance.now() - start, checksum };
};
elapsed(false);
elapsed(true);
const measurements = [];
for (let round = 0; round < 16; round++) {
  let before, after;
  if (round % 2) {
    after = elapsed(true);
    before = elapsed(false);
  } else {
    before = elapsed(false);
    after = elapsed(true);
  }
  assert.ok(Object.is(before.checksum, after.checksum));
  measurements.push({
    round,
    originalMs: before.ms,
    preparedMs: after.ms,
    ratio: after.ms / before.ms,
  });
}
for (const [name, expected] of Object.entries(frozen))
  assert.equal(hash(resolve(runtime, name)), expected);
assert.equal(hash('research/day-program/neural-policy.js'), inferenceSHA256);
assert.equal(hash('research/day-program/prefix-benchmark.mjs'), scriptSHA256);
const ratios = measurements.map((row) => row.ratio).sort((a, b) => a - b);
const result = {
  scriptSHA256,
  seed: 20261130,
  scope:
    'Paired synthetic-vector microbenchmark including per-choice prefix setup; not production or mobile latency',
  policy: botPolicySpecification.version,
  artifactSHA256: hash('src/bot-model-network.json'),
  sourceSHA256: inferenceSHA256,
  originalSourceSHA256: frozen['research/day-program/neural-policy.js'],
  prefix: OWN_FEATURE_COUNT,
  groups: groups.length,
  bitExactVectors: verified,
  measurements,
  medianRatio: (ratios[7] + ratios[8]) / 2,
};
writeFileSync(process.argv[3], JSON.stringify(result, null, 2) + '\n', {
  flag: 'wx',
});
console.log(
  JSON.stringify({
    bitExactVectors: verified,
    medianRatio: result.medianRatio,
  }),
);
