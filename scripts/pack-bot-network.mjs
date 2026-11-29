import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { gzipSync } from 'node:zlib';
import { encode } from '@msgpack/msgpack';
import codec from '@msgpack/msgpack/package.json' with { type: 'json' };
import {
  NETWORK_FORMAT,
  decodePackedNetwork,
  validateNetwork,
} from '../src/bot-network.ts';

const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');

/** Select inference fields only; training metadata/private paths never enter the artifact. */
export function packNetwork(source) {
  assert.ok(source && typeof source === 'object' && !Array.isArray(source));
  const network = validateNetwork(
    Object.fromEntries(
      ['featureVersion', 'mean', 'scale', 'layers'].map((key) => [
        key,
        source[key],
      ]),
    ),
  );
  const vectors = [
    network.mean,
    network.scale,
    ...network.layers.flatMap((layer) => [layer.bias, ...layer.weight]),
  ];
  const float32Exact = vectors.every((values) =>
    values.every((value) => Object.is(Math.fround(value), value)),
  );
  const bytes = encode(network, {
    forceFloat32: float32Exact,
    forceIntegerToFloat: true,
    maxDepth: 8,
  });
  const artifact = {
    format: NETWORK_FORMAT,
    data: Buffer.from(
      bytes.buffer,
      bytes.byteOffset,
      bytes.byteLength,
    ).toString('base64'),
  };
  assert.deepEqual(
    decodePackedNetwork(artifact),
    network,
    'Network packing changed a numeric value',
  );
  const plain = JSON.stringify(network),
    packed = JSON.stringify(artifact);
  return {
    artifact,
    report: {
      format: NETWORK_FORMAT,
      codec: { name: codec.name, version: codec.version },
      precision: float32Exact ? 'float32-exact' : 'float64-exact',
      numericValues: vectors.reduce((sum, values) => sum + values.length, 0),
      inferenceSHA256: hash(plain),
      artifactSHA256: hash(packed),
      exactRoundTrip: true,
      plainBytes: Buffer.byteLength(plain),
      plainGzipBytes: gzipSync(plain).length,
      artifactBytes: Buffer.byteLength(packed),
      artifactGzipBytes: gzipSync(packed).length,
      messagePackBytes: bytes.length,
      productionActivated: false,
    },
  };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  assert.equal(
    process.argv.length,
    5,
    'Usage: pack-bot-network.mjs input.json output.json report.json',
  );
  const [input, output, reportPath] = process.argv.slice(2);
  const source = readFileSync(input);
  const { artifact, report } = packNetwork(JSON.parse(source));
  writeFileSync(output, JSON.stringify(artifact), { flag: 'wx' });
  writeFileSync(
    reportPath,
    JSON.stringify({ ...report, sourceSHA256: hash(source) }, null, 2) + '\n',
    { flag: 'wx' },
  );
  console.log(JSON.stringify(report));
}
