import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, dirname, isAbsolute } from 'node:path';
import { createHash } from 'node:crypto';
import { deck, newGame, startRound, botAction } from '../../src/game.js';
import { generateChoices } from './choice-data.mjs';
import { createChooser } from './policy.js';
import { createCompactPolicy } from '../../src/create-compact-bot.ts';
import { neuralChooser, neuralPolicy } from './neural-policy.js';
import { denseChoiceFixtures } from './dense-choice-fixtures.mjs';
import { packNetwork } from '../../scripts/pack-bot-network.mjs';
import codec from '@msgpack/msgpack/package.json' with { type: 'json' };
import { botPolicy, botPolicySpecification } from '../../src/bot-policy.ts';

const flags = process.argv.slice(4);
assert.ok(
  flags.every((flag) =>
    ['--dense', '--packed', '--application'].includes(flag),
  ) && new Set(flags).size === flags.length,
);
const dense = flags.includes('--dense'),
  packed = flags.includes('--packed'),
  applicationPolicy = flags.includes('--application');
assert.ok(
  !applicationPolicy || packed,
  'Application preflight requires packed model',
);
const sourceFiles = [
  'package.json',
  'package-lock.json',
  'src/bot-network.ts',
  'src/create-neural-bot.ts',
  'src/create-compact-bot.ts',
  'research/day-program/policy.d.ts',
  'src/bot-model-network.json',
  'scripts/pack-bot-network.mjs',
  'src/game.js',
  'src/messages.js',
  'src/bot-structure.js',
  'src/bot-declaration.js',
  'src/bot-policy.ts',
  'src/types.ts',
  'server/types.ts',
  'server/game/executor.ts',
  'server/game/room-engine.ts',
  'server/persistence/alarm.ts',
  'research/duplicate-plan/strategy.js',
  'research/day-program/policy.js',
  'research/day-program/neural-policy.js',
  'research/day-program/declaration-policy.js',
  'research/day-program/neural-features.js',
  'research/day-program/do-probe-runtime.mjs',
  'research/day-program/choice-data.mjs',
  'research/day-program/simulation-act.js',
  'research/bots/verify-declarations.mjs',
  'research/day-program/prepare-do-probe.mjs',
  'research/day-program/check-do-probe.mjs',
  'research/day-program/dense-choice-fixtures.mjs',
];
const hash = (raw) => createHash('sha256').update(raw).digest('hex');
const specPath = resolve(process.argv[2]),
  out = resolve(process.argv[3]);
const specBytes = readFileSync(specPath),
  spec = JSON.parse(specBytes);
assert.ok(['compact', 'neural'].includes(spec.kind));
const compact = spec.kind === 'compact';
assert.ok(
  !compact || (!packed && !applicationPolicy),
  'Compact preflight cannot request neural packing or activation',
);
if (!compact) assert.ok(isAbsolute(spec.path));
const modelBytes = compact
    ? Buffer.from(JSON.stringify(spec.parameters))
    : readFileSync(spec.path),
  model = compact ? null : JSON.parse(modelBytes);
if (applicationPolicy) {
  assert.deepEqual(botPolicySpecification.packed, packNetwork(model).artifact);
  assert.deepEqual(botPolicySpecification.parameters, spec.parameters);
  assert.equal(botPolicySpecification.threshold, spec.threshold);
  assert.deepEqual(botPolicySpecification.declarations, spec.declarations);
}
if (compact) createCompactPolicy('compact-preflight', spec.parameters);
else neuralPolicy(model, spec.parameters, spec.threshold, spec.declarations);
const chooserFactory = compact
  ? () => createChooser(spec.parameters)
  : neuralChooser(model, spec.parameters, spec.threshold);
mkdirSync(out, { recursive: false });
const write = (name, object) =>
  writeFileSync(resolve(out, name), JSON.stringify(object), { flag: 'wx' });
const sources = {};
for (const name of sourceFiles) {
  const raw = readFileSync(resolve(name)),
    target = resolve(out, 'runtime', name);
  mkdirSync(dirname(target), { recursive: true });
  writeFileSync(target, raw, { flag: 'wx' });
  sources[name] = hash(raw);
}
const namespace = 'day-real-do-engineering-20261129-v1',
  fixtures = [];
for (const game of [0, 17, 34, 51, 68, 85, 102, 119]) {
  const result = generateChoices({
    namespace,
    game,
    parameters: spec.parameters,
    chooserFactory,
    audit: true,
    fastHistory: true,
  });
  for (const [index, sample] of result.samples.entries())
    fixtures.push({
      id: `${game}:${index}`,
      state: sample.state,
      seat: sample.seat,
      category: sample.category,
    });
}
if (dense) fixtures.push(...denseChoiceFixtures());
const strength = (card) =>
  card.special === 'dragon' ? 100 : card.special === 'phoenix' ? 99 : card.rank;
const grand = startRound(
  newGame(),
  deck().toSorted((a, b) => strength(b) - strength(a)),
);
assert.equal(botAction(grand, 0).call, true);
fixtures.push({
  id: 'large-call-permission',
  state: grand,
  seat: 0,
  category: 'grand',
});
fixtures.push({
  id: 'randomized-deal-retry',
  state: newGame(),
  seat: 0,
  category: 'lobby',
});
const specification = compact
  ? {
      kind: 'compact',
      id: `compact-${hash(modelBytes).slice(0, 16)}-v1`,
      parameters: spec.parameters,
    }
  : {
      id: applicationPolicy
        ? botPolicy.version
        : `neural-${hash(modelBytes).slice(0, 16)}-t${spec.threshold}${spec.declarations === undefined ? '' : `-c${hash(JSON.stringify(spec.declarations)).slice(0, 12)}`}`,
      ...(applicationPolicy ? { applicationPolicy: true } : {}),
      model,
      parameters: spec.parameters,
      threshold: spec.threshold,
      ...(spec.declarations === undefined
        ? {}
        : { declarations: spec.declarations }),
    };
write('fixtures.json', fixtures);
const encoding = packed ? packNetwork(model) : null;
if (packed) {
  write('reference-policy.json', specification);
  const { model: _model, ...rest } = specification;
  write('policy.json', { ...rest, packed: encoding.artifact });
  write('encoding.json', encoding.report);
} else write('policy.json', specification);
write('manifest.json', {
  purpose:
    'LOCAL real RoomEngine/SQLite DO compatibility; not strength or production CPU accounting',
  namespace,
  denseFixtures: dense ? 42 : 0,
  packed,
  kind: spec.kind,
  applicationPolicy,
  dependencies: { [codec.name]: codec.version },
  ...(packed
    ? {
        referencePolicySHA256: hash(
          readFileSync(resolve(out, 'reference-policy.json')),
        ),
        encodingSHA256: hash(readFileSync(resolve(out, 'encoding.json'))),
      }
    : {}),
  fixtures: fixtures.length,
  sources,
  specificationSHA256: hash(specBytes),
  modelSHA256: hash(modelBytes),
  fixturesSHA256: hash(readFileSync(resolve(out, 'fixtures.json'))),
  policySHA256: hash(readFileSync(resolve(out, 'policy.json'))),
});
writeFileSync(
  resolve(out, 'worker.mjs'),
  `import fixtures from './fixtures.json';
import specification from './policy.json';
import { createRoomEngineProbe } from './runtime/research/day-program/do-probe-runtime.mjs';
const probe = createRoomEngineProbe(fixtures, specification);
export const ProbeCandidate = probe.CandidateEngine;
export const ProbeIncumbent = probe.IncumbentEngine;
export default probe.worker;
`,
  { flag: 'wx' },
);
write('wrangler.jsonc', {
  name: 'tichu6-local-do-probe',
  main: 'worker.mjs',
  compatibility_date: '2026-11-01',
  workers_dev: false,
  durable_objects: {
    bindings: [
      { name: 'CANDIDATE', class_name: 'ProbeCandidate' },
      { name: 'INCUMBENT', class_name: 'ProbeIncumbent' },
    ],
  },
  migrations: [
    { tag: 'v1', new_sqlite_classes: ['ProbeCandidate', 'ProbeIncumbent'] },
  ],
});
console.log(
  JSON.stringify({
    out,
    fixtures: fixtures.length,
    policies: 2,
    sources: sourceFiles.length,
  }),
);
