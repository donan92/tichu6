import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, relative } from 'node:path';
import { createHash } from 'node:crypto';
import { generateChoices } from './choice-data.mjs';
import { BASELINE } from './policy.js';

const root = resolve(process.argv[2]);
const out = resolve(process.argv[3]);
const read = (path) => JSON.parse(readFileSync(resolve(root, path), 'utf8'));
const reference = read('neural-reference.json').parameters;
const comparison = read('neural-wide/manifest.json');
const specifications = [
  { id: 'incumbent', kind: 'compact', parameters: BASELINE },
  { id: 'compact-reference', kind: 'compact', parameters: reference },
  {
    id: 'compact-wide-selected',
    kind: 'compact',
    parameters: comparison.models.at(-1),
  },
  ...comparison.models
    .filter((model) => model.kind === 'neural')
    .map((model, index) => ({
      id: `neural-wide-${index}`,
      kind: 'neural',
      parameters: model.parameters,
      threshold: model.threshold,
      model: JSON.parse(readFileSync(model.path, 'utf8')),
    })),
];
mkdirSync(out, { recursive: false });
const namespace = 'day-worker-engineering-probe-20261129';
const fixtures = [];
for (const game of [0, 17, 34, 51, 68, 85, 102, 119]) {
  const data = generateChoices({
    namespace,
    game,
    parameters: reference,
    audit: true,
    fastHistory: true,
  });
  for (const [index, sample] of data.samples.entries())
    fixtures.push({
      id: `${game}:${index}`,
      state: sample.state,
      seat: sample.seat,
      category: sample.category,
    });
}
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
const write = (name, value) =>
  writeFileSync(resolve(out, name), JSON.stringify(value), { flag: 'wx' });
write('fixtures.json', fixtures);
write('policies.json', specifications);
write('manifest.json', {
  purpose:
    'LOCAL workerd compatibility and cost; not strength evaluation or production CPU accounting',
  namespace,
  fixtures: fixtures.length,
  fixturesSHA256: hash(readFileSync(resolve(out, 'fixtures.json'))),
  policiesSHA256: hash(readFileSync(resolve(out, 'policies.json'))),
  policies: specifications.map(
    ({ id, kind, parameters, threshold, model }) => ({
      id,
      kind,
      parameters,
      threshold,
      ...(model ? { modelSHA256: hash(JSON.stringify(model)) } : {}),
    }),
  ),
});
const runtimeImport = relative(
  out,
  resolve('research/day-program/worker-probe-runtime.mjs'),
);
writeFileSync(
  resolve(out, 'worker.mjs'),
  `import fixtures from './fixtures.json';\nimport policies from './policies.json';\nimport { createWorkerProbe } from '${runtimeImport.startsWith('.') ? runtimeImport : './' + runtimeImport}';\nexport default createWorkerProbe(fixtures, policies);\n`,
  { flag: 'wx' },
);
write('wrangler.jsonc', {
  name: 'tichu6-local-day-probe',
  main: 'worker.mjs',
  compatibility_date: '2026-11-01',
  workers_dev: false,
});
console.log(
  JSON.stringify({
    out,
    fixtures: fixtures.length,
    policies: specifications.length,
  }),
);
