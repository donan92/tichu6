import { decode } from '@msgpack/msgpack';

export const NETWORK_FORMAT = 'tichu6-network-msgpack-v1';
export const NETWORK_SHAPE = [401, 256, 128, 64, 1] as const;
export const NETWORK_FEATURE_VERSION = 'day-choice-public-v1';

export type PortableNetwork = {
  featureVersion: string;
  mean: number[];
  scale: number[];
  layers: { weight: number[][]; bias: number[] }[];
};

export type PackedNetwork = {
  format: typeof NETWORK_FORMAT;
  data: string;
};

function record(value: unknown): asserts value is Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value))
    throw new TypeError('Invalid network object');
}

function keys(value: Record<string, unknown>, expected: string[]) {
  if (
    Object.keys(value).length !== expected.length ||
    !expected.every((key) => Object.hasOwn(value, key))
  )
    throw new TypeError('Unexpected network fields');
}

function vector(value: unknown, size: number): asserts value is number[] {
  if (!Array.isArray(value) || value.length !== size)
    throw new TypeError('Invalid network vector');
  for (const number of value)
    if (!Number.isFinite(number)) throw new TypeError('Invalid network vector');
}

/** Validate the existing evaluated network contract, without changing its numbers. */
export function validateNetwork(value: unknown): PortableNetwork {
  record(value);
  keys(value, ['featureVersion', 'mean', 'scale', 'layers']);
  if (value.featureVersion !== NETWORK_FEATURE_VERSION)
    throw new TypeError('Unsupported network features');
  vector(value.mean, NETWORK_SHAPE[0]);
  vector(value.scale, NETWORK_SHAPE[0]);
  if (value.scale.some((scale) => scale < 0.05 - 1e-8))
    throw new TypeError('Invalid network scale');
  if (!Array.isArray(value.layers) || value.layers.length !== 4)
    throw new TypeError('Invalid network layers');
  const layers = [...value.layers].map((layer: unknown, index) => {
    record(layer);
    keys(layer, ['weight', 'bias']);
    const input = NETWORK_SHAPE[index]!,
      output = NETWORK_SHAPE[index + 1]!;
    vector(layer.bias, output);
    if (!Array.isArray(layer.weight) || layer.weight.length !== output)
      throw new TypeError('Invalid network matrix');
    const weight = [...layer.weight].map((row: unknown) => {
      vector(row, input);
      return row;
    });
    return { weight, bias: layer.bias };
  });
  return {
    featureVersion: value.featureVersion,
    mean: value.mean,
    scale: value.scale,
    layers,
  };
}

/** Decode a bundled artifact; never fetch a model or accept one from a player. */
export function decodePackedNetwork(value: unknown): PortableNetwork {
  record(value);
  keys(value, ['format', 'data']);
  if (
    value.format !== NETWORK_FORMAT ||
    typeof value.data !== 'string' ||
    value.data.length < 4 ||
    value.data.length > 2_000_000 ||
    value.data.length % 4 !== 0 ||
    !/^[A-Za-z0-9+/]*={0,2}$/.test(value.data)
  )
    throw new TypeError('Invalid packed network');
  const binary = atob(value.data);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index++)
    bytes[index] = binary.charCodeAt(index);
  return validateNetwork(
    decode(bytes, {
      maxStrLength: 64,
      maxBinLength: 0,
      maxArrayLength: NETWORK_SHAPE[0],
      maxMapLength: 4,
      maxExtLength: 0,
    }),
  );
}
