import assert from 'node:assert/strict';

export function scenarioSizes(config) {
  const sizes =
    config.scenarioPairs ??
    Object.fromEntries(
      ['natural', 'small', 'large'].map((name) => [name, config.pairs]),
    );
  assert.deepEqual(Object.keys(sizes).sort(), ['large', 'natural', 'small']);
  assert.ok(
    Object.values(sizes).every(
      (n) => Number.isInteger(n) && n >= 2 && n <= 32768,
    ),
  );
  assert.ok(
    config.variedContext === undefined ||
      typeof config.variedContext === 'boolean',
  );
  assert.ok(
    config.purpose === undefined ||
      ['diagnostic', 'training', 'validation'].includes(config.purpose),
  );
  return sizes;
}

// Caller seat cycles every six pairs; context cycles only after all caller seats.
export const warmupForPair = (config, pair) =>
  config.variedContext ? Math.floor(pair / 6) % 8 : 0;
export const auditPair = (config, pair) =>
  pair < 2 || (config.variedContext && [6, 7, 42, 43].includes(pair));
