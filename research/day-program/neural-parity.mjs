import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { predictor } from './neural-policy.js';

const bytes = readFileSync(process.argv[2]);
const fixtures = JSON.parse(readFileSync(process.argv[3], 'utf8'));
assert.equal(
  createHash('sha256').update(bytes).digest('hex'),
  fixtures.modelSHA256,
);
assert.ok(fixtures.rows.length >= 16);
assert.equal(fixtures.rows.length, fixtures.expected.length);
const predict = predictor(JSON.parse(bytes));
let maxError = 0;
for (let i = 0; i < fixtures.rows.length; i++) {
  const error = Math.abs(predict(fixtures.rows[i]) - fixtures.expected[i]);
  maxError = Math.max(maxError, error);
  assert.ok(error < 1e-9, `Prediction ${i} differs by ${error}`);
}
console.log(
  JSON.stringify({
    passed: true,
    rows: fixtures.rows.length,
    maxError,
    modelSHA256: fixtures.modelSHA256,
  }),
);
