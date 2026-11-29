import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { act } from '../../src/game.js';
import { neuralPolicy } from './neural-policy.js';

const model = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const { parameters } = JSON.parse(readFileSync(process.argv[3], 'utf8'));
const samples = JSON.parse(gunzipSync(readFileSync(process.argv[4]))).flatMap(
  (game) => game.samples.filter((sample) => sample.state),
);
const policy = neuralPolicy(model, parameters);
for (const sample of samples)
  act(sample.state, sample.seat, policy(sample.state, sample.seat));
const times = [];
for (let repeat = 0; repeat < 3; repeat++)
  for (const sample of samples) {
    const start = performance.now();
    policy(sample.state, sample.seat);
    times.push(performance.now() - start);
  }
times.sort((a, b) => a - b);
const result = {
  samples: samples.length,
  calls: times.length,
  meanMs: times.reduce((sum, value) => sum + value, 0) / times.length,
  p95Ms: times[Math.floor(times.length * 0.95)],
  maxMs: times.at(-1),
  legality: 'passed',
  scope: 'local CPU; not Cloudflare Worker timing',
};
writeFileSync(process.argv[5], JSON.stringify(result, null, 2) + '\n', {
  flag: 'wx',
});
console.log(JSON.stringify(result));
