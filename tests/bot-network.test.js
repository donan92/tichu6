import test from 'node:test';
import assert from 'node:assert/strict';
import { encode } from '@msgpack/msgpack';
import { packNetwork } from '../scripts/pack-bot-network.mjs';
import {
  NETWORK_SHAPE,
  NETWORK_FORMAT,
  NETWORK_FEATURE_VERSION,
  validateNetwork,
  decodePackedNetwork,
} from '../src/bot-network.ts';
import { predictor } from '../research/day-program/neural-policy.js';

function network() {
  return {
    featureVersion: NETWORK_FEATURE_VERSION,
    mean: Array(401).fill(0),
    scale: Array(401).fill(1),
    layers: NETWORK_SHAPE.slice(1).map((size, layer) => ({
      weight: Array.from({ length: size }, (_, i) =>
        Array.from({ length: NETWORK_SHAPE[layer] }, (_, j) =>
          Math.fround((((i * 13 + j * 7) % 17) - 8) / 1024),
        ),
      ),
      bias: Array.from({ length: size }, (_, i) =>
        Math.fround(((i % 11) - 5) / 32),
      ),
    })),
  };
}
const packed = (value) => ({
  format: NETWORK_FORMAT,
  data: Buffer.from(encode(value)).toString('base64'),
});

test('packed float32 network retains every number and exact inference, omitting metadata', () => {
  const original = network();
  original.mean[0] = -0;
  const { artifact, report } = packNetwork({
    ...original,
    privatePath: '/not-for-shipping',
    training: { private: true },
  });
  const restored = decodePackedNetwork(artifact);
  assert.deepEqual(restored, original);
  assert.equal(Object.is(restored.mean[0], -0), true);
  assert.equal(report.precision, 'float32-exact');
  assert.equal(report.productionActivated, false);
  assert.ok(report.artifactGzipBytes < report.plainGzipBytes);
  const reference = predictor(original),
    actual = predictor(restored);
  for (let seed = 0; seed < 16; seed++) {
    const row = Array.from(
      { length: 401 },
      (_, i) => ((i * 17 + seed * 19) % 31) / 31,
    );
    assert.equal(actual(row), reference(row));
  }
});

test('non-float32 weights retain float64 precision rather than silently quantizing', () => {
  const original = network();
  original.layers[3].bias[0] = 1 / 3;
  const { artifact, report } = packNetwork(original);
  assert.equal(report.precision, 'float64-exact');
  assert.deepEqual(decodePackedNetwork(artifact), original);
});

test('invalid dimensions, features, nonfinite values and hidden extra fields fail closed', () => {
  const changes = [
    (m) => {
      m.featureVersion = 'other';
    },
    (m) => {
      m.mean.pop();
    },
    (m) => {
      m.scale[1] = 0;
    },
    (m) => {
      m.layers[0].bias[0] = Infinity;
    },
    (m) => {
      m.layers[0].weight[0].pop();
    },
    (m) => {
      m.layers[0].weight.pop();
    },
    (m) => {
      m.layers.pop();
    },
    (m) => {
      m.layers[0].secret = 'hidden';
    },
    (m) => {
      m.mean[0] = '0';
    },
    (m) => {
      delete m.mean[0];
    },
    (m) => {
      delete m.layers[0];
    },
    (m) => {
      delete m.layers[0].weight[0];
    },
  ];
  for (const change of changes) {
    const value = network();
    change(value);
    assert.throws(() => validateNetwork(value));
    assert.throws(() => packNetwork(value));
    assert.throws(() => decodePackedNetwork(packed(value)));
  }
  assert.throws(() => validateNetwork({ ...network(), secret: true }));
});

test('bounded artifact decoding rejects malformed, oversized and trailing content', () => {
  for (const value of [
    null,
    [],
    {},
    { format: 'other', data: 'AAAA' },
    { format: NETWORK_FORMAT, data: '' },
    { format: NETWORK_FORMAT, data: ' '.repeat(4) },
    { format: NETWORK_FORMAT, data: 'A'.repeat(2_000_004) },
    { format: NETWORK_FORMAT, data: 'AAAA', extra: true },
    packed(Array(402).fill(0)),
    packed({ featureVersion: 'x'.repeat(65) }),
    packed(new Uint8Array([1])),
    packed({ a: 1, b: 2, c: 3, d: 4, e: 5 }),
  ])
    assert.throws(() => decodePackedNetwork(value));
  const value = packNetwork(network()).artifact;
  value.data = Buffer.concat([
    Buffer.from(value.data, 'base64'),
    Buffer.from([0]),
  ]).toString('base64');
  assert.throws(() => decodePackedNetwork(value));
});
